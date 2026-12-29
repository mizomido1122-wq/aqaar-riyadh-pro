'use strict';

const crypto = require('node:crypto');
const { put } = require('@vercel/blob');

const DISCORD_API = 'https://discord.com/api/v10';
const IMAGE_MARKER = /\\s*\\[AQAR_WELCOME_IMAGE=https:\\/\\/[^\\]\\s]+\\]\\s*/g;

function authorized(req) {
  const expected = String(process.env.DASHBOARD_PASSWORD || '');
  const supplied = String(req.headers.authorization || '').replace(/^Bearer\\s+/i, '');
  if (!expected || !supplied) return false;
  const a = Buffer.from(expected);
  const b = Buffer.from(supplied);
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}

function send(res, status, body) {
  res.setHeader('Cache-Control', 'no-store, max-age=0');
  res.setHeader('X-Content-Type-Options', 'nosniff');
  return res.status(status).json(body);
}

async function discordRequest(path, token, method = 'GET', body) {
  const response = await fetch(DISCORD_API + path, {
    method,
    headers: {
      Authorization: 'Bot ' + token,
      ...(body !== undefined ? { 'Content-Type': 'application/json' } : {})
    },
    ...(body !== undefined ? { body: JSON.stringify(body) } : {})
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.message || ('Discord API ' + response.status));
    error.status = response.status;
    error.code = data.code;
    throw error;
  }
  return data;
}

function imageDetails(dataUrl) {
  if (!dataUrl) return null;
  const match = String(dataUrl).match(/^data:(image\\/(?:png|jpeg|webp|gif));base64,([A-Za-z0-9+/=]+)$/i);
  if (!match) throw new Error('الصورة يجب أن تكون PNG أو JPG أو WEBP أو GIF.');
  const mime = match[1].toLowerCase();
  const bytes = Buffer.from(match[2], 'base64');
  if (!bytes.length || bytes.length > 3 * 1024 * 1024) {
    throw new Error('حجم الصورة يجب ألا يتجاوز 3 ميجابايت.');
  }
  return {
    mime,
    bytes,
    extension: mime === 'image/jpeg' ? 'jpg' : mime.split('/')[1]
  };
}

function existingImageUrl(topic) {
  const match = String(topic || '').match(/\\[AQAR_WELCOME_IMAGE=(https:\\/\\/[^\\]\\s]+)\\]/);
  return match ? match[1] : '';
}

function withImageMarker(topic, imageUrl) {
  const clean = String(topic || '').replace(IMAGE_MARKER, ' ').replace(/\\s{2,}/g, ' ').trim();
  if (!imageUrl) return clean.slice(0, 1024);
  const marker = '[AQAR_WELCOME_IMAGE=' + imageUrl + ']';
  return (clean ? clean + ' ' : '') + marker;
}

module.exports = async function welcomeArt(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return send(res, 405, { ok: false, error: 'POST فقط.' });
  }
  if (!authorized(req)) {
    return send(res, 401, { ok: false, error: 'سجّل دخول الإدارة أولاً.' });
  }

  const token = String(process.env.DISCORD_BOT_TOKEN || '').trim();
  if (!token) return send(res, 503, { ok: false, error: 'إعداد DISCORD_BOT_TOKEN غير موجود في Vercel.' });

  try {
    const body = typeof req.body === 'string' ? JSON.parse(req.body) : (req.body || {});
    const guildId = String(body.guildId || '');
    const channelId = String(body.channelId || '');
    if (!/^\\d{17,20}$/.test(guildId) || !/^\\d{17,20}$/.test(channelId)) {
      return send(res, 400, { ok: false, error: 'اختر سيرفراً وقناة نصية صحيحة.' });
    }

    const image = imageDetails(body.image);
    const [guild, channels] = await Promise.all([
      discordRequest('/guilds/' + guildId, token),
      discordRequest('/guilds/' + guildId + '/channels', token)
    ]);
    const selected = channels.find(channel =>
      channel.id === channelId && channel.guild_id === guildId && [0, 5].includes(channel.type)
    );
    if (!selected) return send(res, 400, { ok: false, error: 'القناة المحددة ليست قناة نصية في هذا السيرفر.' });

    const oldChannel = channels.find(channel => channel.id === guild.system_channel_id);
    let imageUrl = image ? '' : existingImageUrl(selected.topic) ||
      existingImageUrl(oldChannel && oldChannel.topic);

    if (image) {
      const blobToken = String(process.env.BLOB_READ_WRITE_TOKEN || '').trim();
      if (!blobToken) {
        return send(res, 503, { ok: false, error: 'إعداد BLOB_READ_WRITE_TOKEN غير موجود لرفع صورة الترحيب.' });
      }
      const upload = await put(
        'aqar-welcome/' + guildId + '/' + Date.now() + '.' + image.extension,
        image.bytes,
        {
          access: 'public',
          addRandomSuffix: true,
          contentType: image.mime,
          token: blobToken
        }
      );
      imageUrl = upload.url;
    }

    const newTopic = withImageMarker(selected.topic, imageUrl);
    if (newTopic.length > 1024) {
      return send(res, 400, { ok: false, error: 'وصف القناة طويل جداً ولا يتسع لرابط صورة الترحيب.' });
    }

    if (selected.topic !== newTopic) {
      await discordRequest('/channels/' + channelId, token, 'PATCH', { topic: newTopic || null });
    }
    await discordRequest('/guilds/' + guildId, token, 'PATCH', {
      system_channel_id: channelId,
      system_channel_flags: 0
    });

    if (oldChannel && oldChannel.id !== channelId) {
      const oldTopic = String(oldChannel.topic || '').replace(IMAGE_MARKER, ' ').replace(/\\s{2,}/g, ' ').trim();
      if (oldTopic !== String(oldChannel.topic || '')) {
        await discordRequest('/channels/' + oldChannel.id, token, 'PATCH', {
          topic: oldTopic.slice(0, 1024) || null
        }).catch(error => console.warn('Could not remove the previous REX welcome image marker:', error.message));
      }
    }

    return send(res, 200, {
      ok: true,
      guildId,
      channelId,
      imageUrl: imageUrl || null,
      imageUpdated: Boolean(image),
      message: image
        ? 'تم تفعيل قناة الترحيب ورفع صورتك. ستظهر كخلفية متحركة مع صورة واسم كل عضو جديد.'
        : imageUrl
          ? 'تم تفعيل قناة الترحيب والاحتفاظ بصورة الخلفية الحالية.'
          : 'تم تفعيل قناة الترحيب بنجاح.'
    });
  } catch (error) {
    console.error('AQAR welcome image configuration failed:', error?.message || error);
    const status = error.status === 429 ? 429 : error.status >= 400 && error.status < 500 ? error.status : 502;
    return send(res, status, {
      ok: false,
      error: error?.message || 'تعذر حفظ إعدادات الترحيب.'
    });
  }
};

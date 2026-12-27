'use strict';

const crypto = require('node:crypto');

const DISCORD_API = 'https://discord.com/api/v10';
const BACKEND_URL = 'https://discord-ai-manager-qjj6uqoot-omarward2050-8936.vercel.app';
const MANAGE_CHANNELS = 1n << 4n;
const MANAGE_ROLES = 1n << 28n;

const TEMPLATES = {
  gaming: [
    { name: 'معلومات السيرفر', channels: [['القوانين', 0], ['الإعلانات', 0], ['الترحيب', 0]] },
    { name: 'المجتمع', channels: [['الدردشة', 0], ['الصور والمقاطع', 0], ['الاقتراحات', 0], ['جلسة عامة', 2]] },
    { name: 'الألعاب', channels: [['البحث عن لاعبين', 0], ['نتائج المباريات', 0], ['صوت الألعاب', 2]] }
  ],
  roblox: [
    { name: 'معلومات روبلوكس', channels: [['القوانين', 0], ['إعلانات روبلوكس', 0], ['التحديثات', 0]] },
    { name: 'مجتمع روبلوكس', channels: [['دردشة روبلوكس', 0], ['تبادل الألعاب', 0], ['اقتراحات الماب', 0]] },
    { name: 'اللعب الجماعي', channels: [['البحث عن فريق', 0], ['روبلوكس صوتي', 2]] }
  ],
  minecraft: [
    { name: 'معلومات ماينكرافت', channels: [['القوانين', 0], ['إعلانات السيرفر', 0], ['حالة السيرفر', 0]] },
    { name: 'المجتمع', channels: [['دردشة ماينكرافت', 0], ['صور البناء', 0], ['اقتراحات', 0]] },
    { name: 'اللعب', channels: [['البحث عن لاعبين', 0], ['صوت اللاعبين', 2]] }
  ],
  community: [
    { name: 'ابدأ من هنا', channels: [['القوانين', 0], ['الإعلانات', 0], ['الترحيب', 0], ['الأسئلة الشائعة', 0]] },
    { name: 'المجتمع', channels: [['الدردشة العامة', 0], ['الوسائط', 0], ['الاقتراحات', 0], ['جلسة صوتية', 2]] }
  ],
  store: [
    { name: 'المتجر', channels: [['القوانين', 0], ['المنتجات', 0], ['الأسعار', 0], ['العروض', 0]] },
    { name: 'خدمة العملاء', channels: [['فتح تذكرة', 0], ['الأسئلة', 0], ['التقييمات', 0], ['دعم صوتي', 2]] },
    { name: 'الإدارة', channels: [['سجل الطلبات', 0], ['ملاحظات الإدارة', 0]] }
  ]
};

async function rawBody(req) {
  if (typeof req.rawBody === 'string') return req.rawBody;
  if (Buffer.isBuffer(req.rawBody)) return req.rawBody.toString('utf8');
  if (Buffer.isBuffer(req.body)) return req.body.toString('utf8');
  if (typeof req.body === 'string') return req.body;

  const chunks = [];
  for await (const chunk of req) chunks.push(Buffer.from(chunk));
  return Buffer.concat(chunks).toString('utf8');
}

function verifySignature(timestamp, body, signature, publicKey) {
  if (!timestamp || !body || !signature || !/^[a-f0-9]{128}$/i.test(signature)) return false;
  if (!/^[a-f0-9]{64}$/i.test(publicKey || '')) return false;

  const prefix = Buffer.from('302a300506032b6570032100', 'hex');
  const key = crypto.createPublicKey({
    key: Buffer.concat([prefix, Buffer.from(publicKey, 'hex')]),
    format: 'der',
    type: 'spki'
  });

  return crypto.verify(
    null,
    Buffer.from(timestamp + body, 'utf8'),
    key,
    Buffer.from(signature, 'hex')
  );
}

async function discordApi(path, token, options = {}) {
  const headers = { Authorization: 'Bot ' + token, ...(options.headers || {}) };
  if (options.body && !headers['Content-Type']) headers['Content-Type'] = 'application/json';

  const response = await fetch(DISCORD_API + path, {
    ...options,
    headers,
    body: options.body && typeof options.body !== 'string' ? JSON.stringify(options.body) : options.body
  });

  const raw = await response.text();
  let data = {};
  try { data = raw ? JSON.parse(raw) : {}; } catch { data = { message: raw }; }

  if (!response.ok) {
    const error = new Error(data.message || ('Discord API ' + response.status));
    error.status = response.status;
    error.retryAfter = data.retry_after;
    throw error;
  }

  return data;
}

async function followup(applicationId, interactionToken, content) {
  const response = await fetch(
    DISCORD_API + '/webhooks/' + encodeURIComponent(applicationId) + '/' + encodeURIComponent(interactionToken),
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content, allowed_mentions: { parse: [] } })
    }
  );

  if (!response.ok) {
    const message = await response.text();
    throw new Error('تعذر إرسال نتيجة الأمر إلى Discord: ' + message.slice(0, 160));
  }
}

function option(interaction, name, fallback) {
  const list = interaction.data?.options || [];
  const item = list.find(value => value.name === name);
  return item?.value ?? fallback;
}

async function assertOwner(guildId, userId, token) {
  if (!/^\d{17,20}$/.test(String(guildId || ''))) throw new Error('هذا الأمر يعمل داخل السيرفر فقط.');
  if (!/^\d{17,20}$/.test(String(userId || ''))) throw new Error('تعذر تحديد صاحب الأمر.');

  const guild = await discordApi('/guilds/' + guildId, token);
  if (guild.owner_id !== userId) throw new Error('هذا الأمر مخصص لمالك السيرفر فقط.');
  return guild;
}

async function assertBotPermissions(guildId, token) {
  const [bot, member, roles] = await Promise.all([
    discordApi('/users/@me', token),
    null,
    discordApi('/guilds/' + guildId + '/roles', token)
  ]);
  const botMember = await discordApi('/guilds/' + guildId + '/members/' + bot.id, token);
  const roleIds = new Set([guildId, ...(botMember.roles || [])]);
  let permissions = 0n;

  for (const role of roles) {
    if (roleIds.has(role.id)) permissions |= BigInt(role.permissions || '0');
  }

  const required = MANAGE_CHANNELS | MANAGE_ROLES;
  if ((permissions & required) !== required) {
    throw new Error('البوت يحتاج صلاحية Manage Channels وManage Roles لإنشاء القالب.');
  }
}

async function createTemplate(guildId, templateName, token) {
  const template = TEMPLATES[templateName] || TEMPLATES.gaming;
  await assertBotPermissions(guildId, token);

  const [existingChannels, existingRoles] = await Promise.all([
    discordApi('/guilds/' + guildId + '/channels', token),
    discordApi('/guilds/' + guildId + '/roles', token)
  ]);

  let rolesCreated = 0;
  for (const name of ['مدير', 'مشرف', 'عضو', 'بوت']) {
    if (existingRoles.some(role => role.name === name)) continue;
    await discordApi('/guilds/' + guildId + '/roles', token, {
      method: 'POST',
      body: { name, permissions: '0', color: name === 'مدير' ? 0x8b5cf6 : name === 'مشرف' ? 0x38bdf8 : 0x64748b, hoist: false, mentionable: false }
    });
    rolesCreated++;
  }

  let channelsCreated = 0;
  for (const section of template) {
    let category = existingChannels.find(channel => channel.type === 4 && channel.name === section.name);
    if (!category) {
      category = await discordApi('/guilds/' + guildId + '/channels', token, {
        method: 'POST',
        body: { name: section.name, type: 4 }
      });
      existingChannels.push(category);
      channelsCreated++;
    }

    for (const [name, type] of section.channels) {
      const alreadyExists = existingChannels.some(channel =>
        channel.name === name && channel.type === type && (channel.parent_id || null) === category.id
      );
      if (alreadyExists) continue;

      const channel = await discordApi('/guilds/' + guildId + '/channels', token, {
        method: 'POST',
        body: { name, type, parent_id: category.id }
      });
      existingChannels.push(channel);
      channelsCreated++;
    }
  }

  return 'تم تجهيز قالب ' + templateName + ' في السيرفر. أُنشئت ' + channelsCreated +
    ' قناة/قسم و' + rolesCreated + ' رتبة جديدة. لم يتم حذف أي محتوى موجود.';
}

async function previewWipe(guildId, token) {
  const [channels, roles, emojis, stickers] = await Promise.all([
    discordApi('/guilds/' + guildId + '/channels', token),
    discordApi('/guilds/' + guildId + '/roles', token),
    discordApi('/guilds/' + guildId + '/emojis', token).catch(() => []),
    discordApi('/guilds/' + guildId + '/stickers', token).catch(() => [])
  ]);

  const roleCount = roles.filter(role => role.id !== guildId && !role.managed).length;
  return 'معاينة السيرفر فقط: ' + channels.length + ' قناة/قسم، و' + roleCount +
    ' رتبة قابلة للإدارة، و' + emojis.length + ' إيموجي، و' + stickers.length +
    ' ملصق. لم يُحذف أي شيء. الحذف الشامل غير مفعّل.';
}

async function runOwnerCommand(interaction, commandName) {
  const token = process.env.DISCORD_BOT_TOKEN;
  const applicationId = process.env.DISCORD_APPLICATION_ID || interaction.application_id;
  if (!token || !applicationId) throw new Error('إعدادات البوت غير مكتملة في Vercel.');

  const guildId = interaction.guild_id;
  const userId = interaction.member?.user?.id || interaction.user?.id;
  await assertOwner(guildId, userId, token);

  let message;
  if (commandName === 'server-create') {
    const template = String(option(interaction, 'template', 'gaming'));
    if (!Object.prototype.hasOwnProperty.call(TEMPLATES, template)) throw new Error('القالب غير معروف.');
    message = await createTemplate(guildId, template, token);
  } else {
    message = await previewWipe(guildId, token);
  }

  await followup(applicationId, interaction.token, message);
}

async function forwardInteraction(raw, signature, timestamp) {
  return fetch(BACKEND_URL + '/api/interactions', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Signature-Ed25519': signature,
      'X-Signature-Timestamp': timestamp
    },
    body: raw
  });
}

async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('X-Content-Type-Options', 'nosniff');

  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).send('POST only');
  }

  let raw;
  try { raw = await rawBody(req); }
  catch { return res.status(400).json({ error: 'تعذر قراءة الطلب.' }); }

  const signature = String(req.headers['x-signature-ed25519'] || '');
  const timestamp = String(req.headers['x-signature-timestamp'] || '');
  const publicKey = process.env.DISCORD_PUBLIC_KEY || '';

  try {
    if (!verifySignature(timestamp, raw, signature, publicKey)) {
      return res.status(401).json({ error: 'توقيع Discord غير صالح.' });
    }
  } catch {
    return res.status(401).json({ error: 'تعذر التحقق من توقيع Discord.' });
  }

  let interaction;
  try { interaction = JSON.parse(raw); }
  catch { return res.status(400).json({ error: 'بيانات Discord غير صالحة.' }); }

  if (interaction.type === 1) return res.status(200).json({ type: 1 });

  const commandName = interaction.data?.name;
  if (commandName !== 'server-create' && commandName !== 'server-wipe') {
    try {
      const upstream = await forwardInteraction(raw, signature, timestamp);
      const body = await upstream.text();
      const contentType = upstream.headers.get('content-type');
      if (contentType) res.setHeader('Content-Type', contentType);
      return res.status(upstream.status).send(body);
    } catch {
      return res.status(502).json({ error: 'تعذر الاتصال بمحرك أوامر البوت.' });
    }
  }

  res.status(200).json({ type: 5, data: { flags: 64 } });

  try {
    await runOwnerCommand(interaction, commandName);
  } catch (error) {
    const appId = process.env.DISCORD_APPLICATION_ID || interaction.application_id;
    try {
      await followup(appId, interaction.token, 'تعذر تنفيذ الأمر: ' + String(error.message || 'خطأ غير معروف').slice(0, 1700));
    } catch (followupError) {
      console.error('Discord interaction follow-up failed', followupError);
    }
  }
}

module.exports = handler;
module.exports.config = { api: { bodyParser: false } };

'use strict';

const crypto = require('node:crypto');

const DISCORD_API = 'https://discord.com/api/v10';
const BACKEND_URL = 'https://discord-ai-manager-qjj6uqoot-omarward2050-8936.vercel.app';

const PERM = {
  ADMINISTRATOR: 8n,
  KICK_MEMBERS: 2n,
  MANAGE_CHANNELS: 16n,
  MANAGE_GUILD: 32n,
  ADD_REACTIONS: 64n,
  VIEW_CHANNEL: 1024n,
  SEND_MESSAGES: 2048n,
  MANAGE_MESSAGES: 8192n,
  READ_MESSAGE_HISTORY: 65536n,
  MANAGE_ROLES: 268435456n,
  MODERATE_MEMBERS: 1099511627776n
};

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

const LOCAL_COMMANDS = new Set([
  'server-create', 'server-wipe', 'server-info', 'member-info', 'help',
  'announce', 'poll', 'clear', 'slowmode', 'channel-lock',
  'timeout', 'kick'
]);

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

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

  const signedAt = Number(timestamp) * 1000;
  if (!Number.isFinite(signedAt) || Math.abs(Date.now() - signedAt) > 5 * 60 * 1000) return false;

  const prefix = Buffer.from('302a300506032b6570032100', 'hex');
  const key = crypto.createPublicKey({
    key: Buffer.concat([prefix, Buffer.from(publicKey, 'hex')]),
    format: 'der',
    type: 'spki'
  });

  return crypto.verify(null, Buffer.from(timestamp + body, 'utf8'), key, Buffer.from(signature, 'hex'));
}

async function discordApi(path, token, options = {}) {
  const headers = { Authorization: 'Bot ' + token, ...(options.headers || {}) };
  if (options.body !== undefined && !headers['Content-Type']) headers['Content-Type'] = 'application/json';

  for (let attempt = 0; attempt < 4; attempt++) {
    const response = await fetch(DISCORD_API + path, {
      ...options,
      headers,
      body: options.body && typeof options.body !== 'string' ? JSON.stringify(options.body) : options.body
    });

    const raw = await response.text();
    let data = {};
    try { data = raw ? JSON.parse(raw) : {}; } catch { data = { message: raw }; }

    if (response.status === 429) {
      const retry = Number(data.retry_after || response.headers.get('retry-after') || 1);
      if (attempt < 3 && Number.isFinite(retry) && retry <= 3) {
        await sleep(Math.max(250, Math.ceil(retry * 1000) + 150));
        continue;
      }
      const rateError = new Error('Discord يقيّد الطلبات مؤقتاً. أعد المحاولة بعد قليل.');
      rateError.status = 429;
      throw rateError;
    }

    if (response.status >= 500 && attempt < 2) {
      await sleep(300 * (attempt + 1));
      continue;
    }

    if (!response.ok) {
      const error = new Error(data.message || ('Discord API ' + response.status));
      error.status = response.status;
      error.code = data.code;
      throw error;
    }

    return data;
  }

  throw new Error('تعذر الاتصال بـ Discord بعد عدة محاولات.');
}

function actorPermissions(interaction) {
  try { return BigInt(interaction.member?.permissions || '0'); }
  catch { return 0n; }
}

function appPermissions(interaction) {
  try { return BigInt(interaction.app_permissions || '0'); }
  catch { return 0n; }
}

function hasPermissions(current, required) {
  return (current & PERM.ADMINISTRATOR) === PERM.ADMINISTRATOR ||
    (current & required) === required;
}

function requireActor(interaction, required, message) {
  if (!hasPermissions(actorPermissions(interaction), required)) throw new Error(message);
}

function requireBot(interaction, required, message) {
  if ((appPermissions(interaction) & required) !== required) throw new Error(message);
}

function option(interaction, name, fallback) {
  const item = (interaction.data?.options || []).find(value => value.name === name);
  return item?.value ?? fallback;
}

function guildIdOf(interaction) {
  const id = String(interaction.guild_id || '');
  if (!/^\d{17,20}$/.test(id)) throw new Error('هذا الأمر يعمل داخل السيرفر فقط.');
  return id;
}

function botToken() {
  const token = String(process.env.DISCORD_BOT_TOKEN || '').trim();
  if (!token) throw new Error('توكن البوت غير مضبوط في إعدادات Vercel.');
  return token;
}

async function followup(applicationId, interactionToken, content) {
  const response = await fetch(
    DISCORD_API + '/webhooks/' + encodeURIComponent(applicationId) + '/' + encodeURIComponent(interactionToken),
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        content: String(content || 'تم تنفيذ الأمر.').slice(0, 1900),
        flags: 64,
        allowed_mentions: { parse: [] }
      })
    }
  );

  if (!response.ok) {
    const message = await response.text();
    throw new Error('تعذر إرسال نتيجة الأمر إلى Discord: ' + message.slice(0, 160));
  }
}

async function assertOwner(guildId, userId, token) {
  const guild = await discordApi('/guilds/' + guildId, token);
  if (guild.owner_id !== userId) throw new Error('هذا الأمر مخصص لمالك السيرفر فقط.');
  return guild;
}

async function createTemplate(guildId, templateName, token, interaction) {
  const template = TEMPLATES[templateName];
  if (!template) throw new Error('القالب غير معروف. اختر قالباً من القائمة.');
  requireBot(
    interaction,
    PERM.MANAGE_CHANNELS | PERM.MANAGE_ROLES,
    'البوت يحتاج صلاحية Manage Channels وManage Roles حتى ينشئ القالب.'
  );

  const [existingChannels, existingRoles] = await Promise.all([
    discordApi('/guilds/' + guildId + '/channels', token),
    discordApi('/guilds/' + guildId + '/roles', token)
  ]);

  let rolesCreated = 0;
  for (const name of ['مدير', 'مشرف', 'عضو', 'بوت']) {
    if (existingRoles.some(role => role.name === name)) continue;
    await discordApi('/guilds/' + guildId + '/roles', token, {
      method: 'POST',
      body: {
        name,
        permissions: '0',
        color: name === 'مدير' ? 0x8b5cf6 : name === 'مشرف' ? 0x38bdf8 : 0x64748b,
        hoist: false,
        mentionable: false
      }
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
      const exists = existingChannels.some(channel =>
        channel.name === name && channel.type === type && (channel.parent_id || null) === category.id
      );
      if (exists) continue;

      const channel = await discordApi('/guilds/' + guildId + '/channels', token, {
        method: 'POST',
        body: { name, type, parent_id: category.id }
      });
      existingChannels.push(channel);
      channelsCreated++;
    }
  }

  return 'تم تجهيز قالب ' + templateName + '. أُنشئت ' + channelsCreated +
    ' قناة/قسم و' + rolesCreated + ' رتبة جديدة. لم يتم حذف أي محتوى.';
}

async function previewWipe(guildId, token) {
  const [channels, roles, emojis, stickers] = await Promise.all([
    discordApi('/guilds/' + guildId + '/channels', token),
    discordApi('/guilds/' + guildId + '/roles', token),
    discordApi('/guilds/' + guildId + '/emojis', token).catch(() => []),
    discordApi('/guilds/' + guildId + '/stickers', token).catch(() => [])
  ]);

  const roleCount = roles.filter(role => role.id !== guildId && !role.managed).length;
  return 'معاينة فقط: ' + channels.length + ' قناة/قسم، و' + roleCount +
    ' رتبة قابلة للإدارة، و' + emojis.length + ' إيموجي، و' + stickers.length +
    ' ملصق. لم يُحذف أي شيء.';
}

async function serverInfo(guildId, token) {
  const [guild, channels, roles] = await Promise.all([
    discordApi('/guilds/' + guildId + '?with_counts=true', token),
    discordApi('/guilds/' + guildId + '/channels', token),
    discordApi('/guilds/' + guildId + '/roles', token)
  ]);
  const textChannels = channels.filter(channel => channel.type === 0 || channel.type === 5).length;
  const voiceChannels = channels.filter(channel => channel.type === 2 || channel.type === 13).length;
  return [
    '**' + (guild.name || 'السيرفر') + '**',
    'الأعضاء التقريبيون: ' + (guild.approximate_member_count ?? 'غير متاح'),
    'القنوات النصية: ' + textChannels,
    'القنوات الصوتية: ' + voiceChannels,
    'الرتب: ' + Math.max(0, roles.length - 1),
    'مستوى التعزيز: ' + (guild.premium_tier ?? 0)
  ].join('\n');
}

async function memberInfo(guildId, userId, token) {
  if (!/^\d{17,20}$/.test(String(userId || ''))) throw new Error('اختر عضواً صحيحاً.');
  const [member, roles] = await Promise.all([
    discordApi('/guilds/' + guildId + '/members/' + userId, token),
    discordApi('/guilds/' + guildId + '/roles', token)
  ]);
  const roleMap = new Map(roles.map(role => [role.id, role.name]));
  const names = (member.roles || []).map(id => roleMap.get(id)).filter(Boolean);
  const user = member.user || {};
  const joined = member.joined_at ? new Date(member.joined_at).toLocaleDateString('ar-SA') : 'غير متاح';
  return [
    '**معلومات العضو**',
    'الاسم: ' + (member.nick || user.global_name || user.username || userId),
    'المعرّف: ' + userId,
    'تاريخ الانضمام: ' + joined,
    'عدد الرتب: ' + names.length,
    'الرتب: ' + (names.slice(0, 12).join('، ') || 'لا توجد رتب إضافية')
  ].join('\n');
}

async function announce(guildId, channelId, content, token, interaction) {
  requireActor(interaction, PERM.MANAGE_GUILD, 'تحتاج صلاحية Manage Server لإرسال إعلان.');
  requireBot(
    interaction,
    PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES,
    'البوت يحتاج صلاحية View Channel وSend Messages في هذه القناة.'
  );
  const message = String(content || '').trim();
  if (message.length < 2 || message.length > 1800) throw new Error('نص الإعلان يجب أن يكون من 2 إلى 1800 حرف.');
  const posted = await discordApi('/channels/' + channelId + '/messages', token, {
    method: 'POST',
    body: { content: '📢 **إعلان السيرفر**\n' + message, allowed_mentions: { parse: [] } }
  });
  return 'تم نشر الإعلان بنجاح. رقم الرسالة: ' + posted.id;
}

async function createPoll(channelId, question, first, second, token, interaction) {
  requireBot(
    interaction,
    PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES | PERM.ADD_REACTIONS,
    'البوت يحتاج View Channel وSend Messages وAdd Reactions لنشر التصويت.'
  );
  const q = String(question || '').trim().slice(0, 220);
  const a = String(first || '').trim().slice(0, 70);
  const b = String(second || '').trim().slice(0, 70);
  if (!q || !a || !b) throw new Error('اكتب سؤال التصويت وخيارين.');
  const posted = await discordApi('/channels/' + channelId + '/messages', token, {
    method: 'POST',
    body: {
      content: '📊 **تصويت جديد**\n' + q + '\n\n👍 ' + a + '\n👎 ' + b,
      allowed_mentions: { parse: [] }
    }
  });
  try {
    await discordApi('/channels/' + channelId + '/messages/' + posted.id + '/reactions/' + encodeURIComponent('👍') + '/@me', token, { method: 'PUT' });
    await discordApi('/channels/' + channelId + '/messages/' + posted.id + '/reactions/' + encodeURIComponent('👎') + '/@me', token, { method: 'PUT' });
    return 'تم نشر التصويت وإضافة التفاعلات. رقم الرسالة: ' + posted.id;
  } catch {
    return 'تم نشر التصويت، لكن تعذرت إضافة التفاعلات. تحقق من صلاحية Add Reactions.';
  }
}

async function clearMessages(channelId, amount, token, interaction) {
  requireActor(interaction, PERM.MANAGE_MESSAGES, 'تحتاج صلاحية Manage Messages لتنظيف القناة.');
  requireBot(
    interaction,
    PERM.VIEW_CHANNEL | PERM.READ_MESSAGE_HISTORY | PERM.MANAGE_MESSAGES,
    'البوت يحتاج View Channel وRead Message History وManage Messages.'
  );
  const count = Number(amount);
  if (!Number.isInteger(count) || count < 2 || count > 50) throw new Error('اختر عدداً بين 2 و50 رسالة.');
  const messages = await discordApi('/channels/' + channelId + '/messages?limit=' + count, token);
  const cutoff = Date.now() - 14 * 24 * 60 * 60 * 1000;
  const recent = messages.filter(message => new Date(message.timestamp).getTime() > cutoff);
  const skipped = messages.length - recent.length;

  if (recent.length >= 2) {
    await discordApi('/channels/' + channelId + '/messages/bulk-delete', token, {
      method: 'POST',
      body: { messages: recent.map(message => message.id) }
    });
  } else if (recent.length === 1) {
    await discordApi('/channels/' + channelId + '/messages/' + recent[0].id, token, { method: 'DELETE' });
  }

  return 'تم حذف ' + recent.length + ' رسالة. تم تجاوز ' + skipped +
    ' رسالة أقدم من 14 يوماً لأن Discord لا يسمح بالحذف الجماعي لها.';
}

async function setSlowmode(channelId, seconds, token, interaction) {
  requireActor(interaction, PERM.MANAGE_CHANNELS, 'تحتاج صلاحية Manage Channels لتغيير الوضع البطيء.');
  requireBot(interaction, PERM.MANAGE_CHANNELS, 'البوت يحتاج صلاحية Manage Channels.');
  const value = Number(seconds);
  if (!Number.isInteger(value) || value < 0 || value > 21600) {
    throw new Error('المدة يجب أن تكون بين 0 و21600 ثانية.');
  }
  await discordApi('/channels/' + channelId, token, { method: 'PATCH', body: { rate_limit_per_user: value } });
  return value === 0 ? 'تم إيقاف الوضع البطيء.' : 'تم ضبط الوضع البطيء على ' + value + ' ثانية.';
}

async function lockChannel(channelId, guildId, locked, token, interaction) {
  requireActor(interaction, PERM.MANAGE_CHANNELS | PERM.MANAGE_ROLES, 'تحتاج صلاحية Manage Channels وManage Roles لقفل القناة.');
  requireBot(
    interaction,
    PERM.MANAGE_CHANNELS | PERM.MANAGE_ROLES,
    'البوت يحتاج Manage Channels وManage Roles لتعديل صلاحيات القناة.'
  );
  const channel = await discordApi('/channels/' + channelId, token);
  if (![0, 5].includes(channel.type)) throw new Error('القفل متاح للقنوات النصية فقط.');
  const current = (channel.permission_overwrites || []).find(overwrite =>
    overwrite.id === guildId && overwrite.type === 0
  );

  if (!current && !locked) return 'القناة مفتوحة بالفعل.';
  const sendBit = PERM.SEND_MESSAGES;
  const allow = BigInt(current?.allow || '0');
  const deny = BigInt(current?.deny || '0');

  if (locked && (deny & sendBit) === sendBit) return 'القناة مقفلة بالفعل.';
  if (!locked && (deny & sendBit) === 0n) return 'القناة مفتوحة بالفعل.';

  const nextAllow = locked ? (allow & ~sendBit) : allow;
  const nextDeny = locked ? (deny | sendBit) : (deny & ~sendBit);

  if (nextAllow === 0n && nextDeny === 0n) {
    await discordApi('/channels/' + channelId + '/permissions/' + guildId, token, { method: 'DELETE' });
  } else {
    await discordApi('/channels/' + channelId + '/permissions/' + guildId, token, {
      method: 'PUT',
      body: { type: 0, allow: String(nextAllow), deny: String(nextDeny) }
    });
  }

  return locked ? 'تم قفل القناة أمام الأعضاء.' : 'تم فتح القناة للأعضاء.';
}

async function timeoutMember(guildId, userId, minutes, reason, token, interaction) {
  requireActor(interaction, PERM.MODERATE_MEMBERS, 'تحتاج صلاحية Moderate Members لاستخدام المهلة.');
  requireBot(interaction, PERM.MODERATE_MEMBERS, 'البوت يحتاج صلاحية Moderate Members.');
  if (!/^\d{17,20}$/.test(String(userId || ''))) throw new Error('اختر عضواً صحيحاً.');
  const duration = Number(minutes);
  if (!Number.isInteger(duration) || duration < 1 || duration > 40320) {
    throw new Error('مدة المهلة يجب أن تكون بين دقيقة و28 يوماً.');
  }
  const until = new Date(Date.now() + duration * 60 * 1000).toISOString();
  const query = reason ? '?reason=' + encodeURIComponent(String(reason).slice(0, 400)) : '';
  await discordApi('/guilds/' + guildId + '/members/' + userId + query, token, {
    method: 'PATCH',
    body: { communication_disabled_until: until }
  });
  return 'تم وضع المهلة على العضو لمدة ' + duration + ' دقيقة.';
}

async function kickMember(guildId, userId, reason, token, interaction) {
  requireActor(interaction, PERM.KICK_MEMBERS, 'تحتاج صلاحية Kick Members لطرد عضو.');
  requireBot(interaction, PERM.KICK_MEMBERS, 'البوت يحتاج صلاحية Kick Members.');
  if (!/^\d{17,20}$/.test(String(userId || ''))) throw new Error('اختر عضواً صحيحاً.');
  const query = reason ? '?reason=' + encodeURIComponent(String(reason).slice(0, 400)) : '';
  await discordApi('/guilds/' + guildId + '/members/' + userId + query, token, { method: 'DELETE' });
  return 'تم طرد العضو من السيرفر.';
}

async function runLocalCommand(interaction, commandName) {
  const token = botToken();
  const guildId = guildIdOf(interaction);
  const channelId = String(interaction.channel_id || '');
  if (!/^\d{17,20}$/.test(channelId)) throw new Error('تعذر تحديد القناة الحالية.');

  switch (commandName) {
    case 'help':
      return [
        '**أوامر AQAR Discord**',
        '/server-info معلومات السيرفر',
        '/member-info user معلومات عضو ورتبه',
        '/announce message إعلان في القناة الحالية (إدارة السيرفر)',
        '/poll question option_a option_b تصويت بخيارين',
        '/clear amount تنظيف 2 إلى 50 رسالة حديثة (إدارة الرسائل)',
        '/slowmode seconds تحديد الوضع البطيء (إدارة القنوات)',
        '/channel-lock locked قفل أو فتح القناة (إدارة القنوات والرتب)',
        '/timeout user minutes reason مهلة عضو (Moderate Members)',
        '/kick user reason طرد عضو (Kick Members)',
        '/server-create template إنشاء قالب داخل السيرفر، لمالك السيرفر فقط',
        '/server-wipe معاينة فقط دون حذف، لمالك السيرفر فقط',
        '',
        'الأوامر التي تعدّل السيرفر تتحقق من صلاحياتك وصلاحيات البوت قبل التنفيذ.'
      ].join('\\n');
    case 'server-create': {
      const userId = interaction.member?.user?.id || interaction.user?.id;
      await assertOwner(guildId, userId, token);
      return createTemplate(guildId, String(option(interaction, 'template', 'gaming')), token, interaction);
    }
    case 'server-wipe': {
      const userId = interaction.member?.user?.id || interaction.user?.id;
      await assertOwner(guildId, userId, token);
      return previewWipe(guildId, token);
    }
    case 'server-info':
      return serverInfo(guildId, token);
    case 'member-info':
      return memberInfo(guildId, String(option(interaction, 'user', '')), token);
    case 'announce':
      return announce(guildId, channelId, String(option(interaction, 'message', '')), token, interaction);
    case 'poll':
      return createPoll(
        channelId,
        String(option(interaction, 'question', '')),
        String(option(interaction, 'option_a', '')),
        String(option(interaction, 'option_b', '')),
        token,
        interaction
      );
    case 'clear':
      return clearMessages(channelId, option(interaction, 'amount', 10), token, interaction);
    case 'slowmode':
      return setSlowmode(channelId, option(interaction, 'seconds', 0), token, interaction);
    case 'channel-lock':
      return lockChannel(channelId, guildId, Boolean(option(interaction, 'locked', true)), token, interaction);
    case 'timeout':
      return timeoutMember(
        guildId,
        String(option(interaction, 'user', '')),
        option(interaction, 'minutes', 10),
        String(option(interaction, 'reason', '')),
        token,
        interaction
      );
    case 'kick':
      return kickMember(
        guildId,
        String(option(interaction, 'user', '')),
        String(option(interaction, 'reason', '')),
        token,
        interaction
      );
    default:
      throw new Error('هذا الأمر غير مدعوم في المحرك المحلي.');
  }
}

async function forwardInteraction(raw, signature, timestamp) {
  const response = await fetch(BACKEND_URL + '/api/interactions', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Signature-Ed25519': signature,
      'X-Signature-Timestamp': timestamp
    },
    body: raw
  });
  return response;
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
  catch { return res.status(400).json({ error: 'تعذر قراءة طلب Discord.' }); }

  const signature = String(req.headers['x-signature-ed25519'] || '');
  const timestamp = String(req.headers['x-signature-timestamp'] || '');
  const publicKey = process.env.DISCORD_PUBLIC_KEY || '';

  try {
    if (!verifySignature(timestamp, raw, signature, publicKey)) {
      return res.status(401).json({ error: 'توقيع Discord غير صالح أو انتهت صلاحيته.' });
    }
  } catch {
    return res.status(401).json({ error: 'تعذر التحقق من توقيع Discord.' });
  }

  let interaction;
  try { interaction = JSON.parse(raw); }
  catch { return res.status(400).json({ error: 'بيانات Discord غير صالحة.' }); }

  if (interaction.type === 1) return res.status(200).json({ type: 1 });

  const commandName = interaction.data?.name;
  if (!LOCAL_COMMANDS.has(commandName)) {
    try {
      const upstream = await forwardInteraction(raw, signature, timestamp);
      const body = await upstream.text();
      const contentType = upstream.headers.get('content-type');
      if (contentType) res.setHeader('Content-Type', contentType);
      return res.status(upstream.status).send(body);
    } catch {
      return res.status(502).json({ error: 'تعذر الاتصال بمحرك الأوامر القديم.' });
    }
  }

  res.status(200).json({ type: 5, data: { flags: 64 } });

  try {
    const result = await runLocalCommand(interaction, commandName);
    const applicationId = process.env.DISCORD_APPLICATION_ID || interaction.application_id;
    await followup(applicationId, interaction.token, result);
  } catch (error) {
    const applicationId = process.env.DISCORD_APPLICATION_ID || interaction.application_id;
    const message = String(error?.message || 'خطأ غير معروف').slice(0, 1700);
    try {
      await followup(applicationId, interaction.token, 'تعذر تنفيذ الأمر: ' + message);
    } catch (followupError) {
      console.error('Discord interaction follow-up failed', followupError);
    }
  }
}

module.exports = handler;
module.exports.config = { api: { bodyParser: false } };

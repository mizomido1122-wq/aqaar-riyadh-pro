'use strict';

const crypto = require('node:crypto');

const DISCORD_API = 'https://discord.com/api/v10';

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
  'announce', 'poll', 'clear', 'slowmode', 'channel-lock', 'channel-create', 'role-create',
  'timeout', 'kick', 'ask', 'questionnaire', 'questionnaire-create', 'questionnaire-results', 'ticket-panel', 'ticket-close', 'ticket-add', 'ticket-remove'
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
  const payload = typeof content === 'string'
    ? { content: String(content || 'تم تنفيذ الأمر.').slice(0, 1900), flags: 64 }
    : { ...content };
  if (!payload.allowed_mentions) payload.allowed_mentions = { parse: [] };

  const response = await fetch(
    DISCORD_API + '/webhooks/' + encodeURIComponent(applicationId) + '/' + encodeURIComponent(interactionToken),
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    }
  );

  if (!response.ok) {
    const message = await response.text();
    throw new Error('تعذر إرسال نتيجة الأمر إلى Discord: ' + message.slice(0, 160));
  }
}

async function editOriginal(applicationId, interactionToken, payload) {
  const response = await fetch(
    DISCORD_API + '/webhooks/' + encodeURIComponent(applicationId) + '/' +
      encodeURIComponent(interactionToken) + '/messages/@original',
    {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...payload, allowed_mentions: { parse: [] } })
    }
  );
  if (!response.ok) {
    const message = await response.text();
    throw new Error('تعذر تحديث شاشة الاستبيان: ' + message.slice(0, 160));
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


async function createTextChannel(guildId, name, topic, token, interaction) {
  requireActor(interaction, PERM.MANAGE_CHANNELS, 'تحتاج صلاحية Manage Channels لإنشاء قناة.');
  requireBot(interaction, PERM.MANAGE_CHANNELS, 'البوت يحتاج صلاحية Manage Channels لإنشاء قناة.');
  const cleanName = String(name || '').trim().replace(/\\s+/g, '-').slice(0, 90);
  if (cleanName.length < 2) throw new Error('اكتب اسم قناة من حرفين على الأقل.');
  const cleanTopic = String(topic || '').trim().slice(0, 1024);
  const channel = await discordApi('/guilds/' + guildId + '/channels', token, {
    method: 'POST',
    body: { name: cleanName, type: 0, ...(cleanTopic ? { topic: cleanTopic } : {}) }
  });
  return 'تم إنشاء القناة <#' + channel.id + '> بنجاح.';
}

async function createSafeRole(guildId, name, token, interaction) {
  requireActor(interaction, PERM.MANAGE_ROLES, 'تحتاج صلاحية Manage Roles لإنشاء رتبة.');
  requireBot(interaction, PERM.MANAGE_ROLES, 'البوت يحتاج صلاحية Manage Roles لإنشاء رتبة.');
  const cleanName = String(name || '').trim().slice(0, 100);
  if (cleanName.length < 2) throw new Error('اكتب اسم رتبة من حرفين على الأقل.');
  const role = await discordApi('/guilds/' + guildId + '/roles', token, {
    method: 'POST',
    body: { name: cleanName, permissions: '0', mentionable: false, hoist: false }
  });
  return 'تم إنشاء الرتبة **' + role.name + '** بدون صلاحيات إدارية.';
}


function parseTicketTopic(topic) {
  const match = String(topic || '').match(/^aq-ticket:(\d{17,20}):(\d{17,20}|0):(open|closed)$/);
  if (!match) return null;
  return { ownerId: match[1], supportRoleId: match[2] === '0' ? '' : match[2], status: match[3] };
}

function ticketActorId(interaction) {
  return String(interaction.member?.user?.id || interaction.user?.id || '');
}

function canManageTicket(interaction, ticket) {
  if (ticketActorId(interaction) === ticket.ownerId) return true;
  if (hasPermissions(actorPermissions(interaction), PERM.MANAGE_CHANNELS) ||
      hasPermissions(actorPermissions(interaction), PERM.MANAGE_GUILD)) return true;
  const roles = Array.isArray(interaction.member?.roles) ? interaction.member.roles.map(String) : [];
  return Boolean(ticket.supportRoleId && roles.includes(ticket.supportRoleId));
}

function requireTicketManager(interaction, ticket) {
  if (!canManageTicket(interaction, ticket)) {
    throw new Error('إغلاق التذكرة أو إدارة أعضائها متاح لصاحب التذكرة وفريق الدعم وإدارة السيرفر فقط.');
  }
}

function ticketUserName(interaction) {
  const raw = String(
    interaction.member?.user?.username ||
    interaction.user?.username ||
    interaction.member?.nick ||
    'member'
  );
  const clean = raw.toLowerCase().normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9-]/g, '-')
    .replace(/-+/g, '-')
    .replace(/^-|-$/g, '')
    .slice(0, 42);
  return clean || 'member';
}

async function createTicketPanel(guildId, channelId, interaction) {
  requireActor(interaction, PERM.MANAGE_CHANNELS, 'تحتاج صلاحية Manage Channels لإنشاء لوحة التذاكر.');
  requireBot(
    interaction,
    PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES | PERM.MANAGE_CHANNELS,
    'البوت يحتاج View Channel وSend Messages وManage Channels لإنشاء نظام التذاكر.'
  );

  const title = String(option(interaction, 'title', 'الدعم الفني')).trim().slice(0, 90);
  const description = String(option(interaction, 'description', 'اضغط الزر بالأسفل لفتح تذكرة خاصة مع فريق الدعم.')).trim().slice(0, 900);
  const categoryId = String(option(interaction, 'category', '') || '');
  const supportRoleId = String(option(interaction, 'support_role', '') || '');

  if (!title) throw new Error('اكتب عنواناً للوحة التذاكر.');
  if (categoryId && !/^\d{17,20}$/.test(categoryId)) throw new Error('اختر فئة قنوات صحيحة.');
  if (supportRoleId && !/^\d{17,20}$/.test(supportRoleId)) throw new Error('اختر رتبة دعم صحيحة.');

  if (categoryId || supportRoleId) {
    const [channels, roles] = await Promise.all([
      categoryId ? discordApi('/guilds/' + guildId + '/channels', botToken()) : Promise.resolve([]),
      supportRoleId ? discordApi('/guilds/' + guildId + '/roles', botToken()) : Promise.resolve([])
    ]);
    if (categoryId && !channels.some(channel => channel.id === categoryId && channel.type === 4)) {
      throw new Error('الفئة المحددة غير موجودة في هذا السيرفر.');
    }
    if (supportRoleId && !roles.some(role => role.id === supportRoleId)) {
      throw new Error('رتبة الدعم المحددة غير موجودة في هذا السيرفر.');
    }
  }

  const customId = 'aq:t:open:' + (categoryId || '0') + ':' + (supportRoleId || '0');
  if (customId.length > 100) throw new Error('إعدادات لوحة التذاكر أطول من الحد المسموح.');
  const posted = await discordApi('/channels/' + channelId + '/messages', botToken(), {
    method: 'POST',
    body: {
      content: '🎫 **' + title + '**\n' + description + '\n\nاضغط **فتح تذكرة** لفتح قناة خاصة لا يراها إلا أنت وفريق الدعم.',
      components: [{
        type: 1,
        components: [{ type: 2, style: 1, label: 'فتح تذكرة', emoji: { name: '🎫' }, custom_id: customId }]
      }],
      allowed_mentions: { parse: [] }
    }
  });
  return 'تم نشر لوحة التذاكر بنجاح. رقم الرسالة: ' + posted.id +
    (categoryId ? '\nسيتم وضع التذاكر داخل الفئة المحددة.' : '\nسيتم إنشاء التذاكر بدون فئة محددة.') +
    (supportRoleId ? '\nتم ربط رتبة فريق الدعم.' : '\nلم يتم تحديد رتبة دعم، ويمكن للإدارة متابعة التذاكر.');
}

async function openTicket(interaction, categoryId, supportRoleId) {
  const guildId = guildIdOf(interaction);
  const userId = ticketActorId(interaction);
  if (!/^\d{17,20}$/.test(userId)) throw new Error('تعذر تحديد حسابك في Discord.');
  const token = botToken();
  const channels = await discordApi('/guilds/' + guildId + '/channels', token);
  const active = channels.find(channel => {
    const ticket = parseTicketTopic(channel.topic);
    return channel.type === 0 && ticket && ticket.ownerId === userId && ticket.status === 'open';
  });
  if (active) return 'لديك تذكرة مفتوحة بالفعل: <#' + active.id + '>';

  const everyone = PERM.VIEW_CHANNEL;
  const memberPermissions = PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES |
    PERM.READ_MESSAGE_HISTORY | 16384n | 32768n;
  const botPermissions = memberPermissions | PERM.MANAGE_CHANNELS;
  const overwrites = [
    { id: guildId, type: 0, allow: '0', deny: String(everyone) },
    { id: userId, type: 1, allow: String(memberPermissions), deny: '0' }
  ];
  if (supportRoleId) {
    overwrites.push({ id: supportRoleId, type: 0, allow: String(memberPermissions), deny: '0' });
  }
  if (interaction.application_id) {
    overwrites.push({ id: String(interaction.application_id), type: 1, allow: String(botPermissions), deny: '0' });
  }

  const body = {
    name: 'ticket-' + ticketUserName(interaction),
    type: 0,
    topic: 'aq-ticket:' + userId + ':' + (supportRoleId || '0') + ':open',
    permission_overwrites: overwrites
  };
  if (categoryId) body.parent_id = categoryId;

  const channel = await discordApi('/guilds/' + guildId + '/channels', token, {
    method: 'POST',
    body
  });
  const welcome = [
    '🎫 **تم فتح تذكرتك**',
    'أهلاً بك <@' + userId + '>، اكتب تفاصيل طلبك هنا وسيصلك فريق الدعم.',
    supportRoleId ? 'فريق الدعم: <@&' + supportRoleId + '>' : 'سيقوم أحد أعضاء الإدارة بمتابعة طلبك.',
    'عند الانتهاء اضغط زر إغلاق التذكرة أدناه.'
  ].join('\n');
  await discordApi('/channels/' + channel.id + '/messages', token, {
    method: 'POST',
    body: {
      content: welcome,
      components: [{
        type: 1,
        components: [{ type: 2, style: 4, label: 'إغلاق التذكرة', emoji: { name: '🔒' }, custom_id: 'aq:t:close' }]
      }],
      allowed_mentions: { users: [userId], roles: [] }
    }
  });
  return 'تم فتح تذكرتك: <#' + channel.id + '>';
}

async function getTicketChannel(channelId, token) {
  const channel = await discordApi('/channels/' + channelId, token);
  const ticket = parseTicketTopic(channel.topic);
  if (!ticket) throw new Error('هذا الأمر يعمل داخل قناة تذكرة أنشأها نظام AQAR فقط.');
  return { channel, ticket };
}

async function closeTicket(channelId, interaction) {
  const token = botToken();
  const { channel, ticket } = await getTicketChannel(channelId, token);
  if (ticket.status === 'closed') throw new Error('هذه التذكرة مغلقة بالفعل.');
  requireTicketManager(interaction, ticket);

  const ownerPermissions = PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES;
  await discordApi('/channels/' + channelId + '/permissions/' + ticket.ownerId, token, {
    method: 'PUT',
    body: { type: 1, allow: '0', deny: String(ownerPermissions) }
  });
  const closedName = ('closed-' + String(channel.name || 'ticket').replace(/^closed-/, '')).slice(0, 100);
  await discordApi('/channels/' + channelId, token, {
    method: 'PATCH',
    body: {
      name: closedName,
      topic: 'aq-ticket:' + ticket.ownerId + ':' + (ticket.supportRoleId || '0') + ':closed'
    }
  });
  await discordApi('/channels/' + channelId + '/messages', token, {
    method: 'POST',
    body: {
      content: '🔒 تم إغلاق التذكرة بواسطة <@' + ticketActorId(interaction) + '>. أصبحت القناة للقراءة فقط لفريق الدعم.',
      allowed_mentions: { parse: [] }
    }
  });
  return 'تم إغلاق التذكرة وأرشفتها. لم يتم حذف المحادثة.';
}

async function changeTicketMember(channelId, targetUserId, interaction, add) {
  if (!/^\d{17,20}$/.test(String(targetUserId || ''))) throw new Error('اختر عضواً صحيحاً.');
  const token = botToken();
  const { channel, ticket } = await getTicketChannel(channelId, token);
  if (ticket.status !== 'open') throw new Error('لا يمكن تعديل أعضاء تذكرة مغلقة.');
  requireTicketManager(interaction, ticket);
  if (!add && String(targetUserId) === ticket.ownerId) {
    throw new Error('لا يمكن إزالة صاحب التذكرة. استخدم زر الإغلاق بدلاً من ذلك.');
  }
  if (add) {
    const perms = PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES | PERM.READ_MESSAGE_HISTORY | 16384n | 32768n;
    await discordApi('/channels/' + channelId + '/permissions/' + targetUserId, token, {
      method: 'PUT',
      body: { type: 1, allow: String(perms), deny: '0' }
    });
    return 'تمت إضافة <@' + targetUserId + '> إلى التذكرة.';
  }
  await discordApi('/channels/' + channelId + '/permissions/' + targetUserId, token, { method: 'DELETE' });
  return 'تمت إزالة <@' + targetUserId + '> من التذكرة.';
}

async function handleTicketComponent(interaction, res) {
  const customId = String(interaction.data?.custom_id || '');
  const applicationId = process.env.DISCORD_APPLICATION_ID || interaction.application_id;
  const openMatch = customId.match(/^aq:t:open:(\d{17,20}|0):(\d{17,20}|0)$/);
  const isClose = customId === 'aq:t:close';
  if (!openMatch && !isClose) {
    return res.status(200).json({ type: 4, data: { content: 'زر التذكرة غير معروف أو انتهت صلاحيته.', flags: 64 } });
  }

  res.status(200).json({ type: 5, data: { flags: 64 } });
  try {
    const result = openMatch
      ? await openTicket(interaction, openMatch[1] === '0' ? '' : openMatch[1], openMatch[2] === '0' ? '' : openMatch[2])
      : await closeTicket(String(interaction.channel_id || ''), interaction);
    await followup(applicationId, interaction.token, result);
  } catch (error) {
    try {
      await followup(applicationId, interaction.token, 'تعذر تنفيذ طلب التذكرة: ' + String(error?.message || 'خطأ غير معروف').slice(0, 900));
    } catch (followupError) {
      console.error('Ticket component follow-up failed:', followupError?.message || followupError);
    }
  }
}

async function askAI(question, context) {
  const key = String(process.env.OPENAI_API_KEY || '').trim();
  if (!key) throw new Error('مفتاح OpenAI غير مضبوط في Vercel.');
  const prompt = String(question || '').trim();
  if (prompt.length < 2 || prompt.length > 1500) throw new Error('اكتب طلباً من 2 إلى 1500 حرف.');

  const tools = [
    {
      type: 'function',
      function: {
        name: 'get_server_info',
        description: 'عرض معلومات وإحصائيات السيرفر الحالي.',
        parameters: { type: 'object', properties: {}, additionalProperties: false }
      }
    },
    {
      type: 'function',
      function: {
        name: 'create_text_channel',
        description: 'إنشاء قناة نصية جديدة في السيرفر الحالي.',
        parameters: {
          type: 'object',
          properties: {
            name: { type: 'string', description: 'اسم القناة' },
            topic: { type: 'string', description: 'وصف القناة، اختياري' }
          },
          required: ['name'],
          additionalProperties: false
        }
      }
    },
    {
      type: 'function',
      function: {
        name: 'create_role',
        description: 'إنشاء رتبة جديدة بلا صلاحيات إدارية.',
        parameters: {
          type: 'object',
          properties: { name: { type: 'string', description: 'اسم الرتبة' } },
          required: ['name'],
          additionalProperties: false
        }
      }
    },
    {
      type: 'function',
      function: {
        name: 'create_server_template',
        description: 'إنشاء قالب قنوات ورتب جاهز. لا يحذف أي محتوى. يتطلب أن يكون المستخدم مالك السيرفر.',
        parameters: {
          type: 'object',
          properties: {
            template: { type: 'string', enum: ['gaming', 'roblox', 'minecraft', 'community', 'store'] }
          },
          required: ['template'],
          additionalProperties: false
        }
      }
    },
    {
      type: 'function',
      function: {
        name: 'post_announcement',
        description: 'نشر إعلان يكتبه المستخدم في القناة الحالية.',
        parameters: {
          type: 'object',
          properties: { message: { type: 'string', description: 'نص الإعلان' } },
          required: ['message'],
          additionalProperties: false
        }
      }
    },
    {
      type: 'function',
      function: {
        name: 'create_poll',
        description: 'نشر تصويت بخيارين في القناة الحالية.',
        parameters: {
          type: 'object',
          properties: {
            question: { type: 'string' },
            option_a: { type: 'string' },
            option_b: { type: 'string' }
          },
          required: ['question', 'option_a', 'option_b'],
          additionalProperties: false
        }
      }
    },
    {
      type: 'function',
      function: {
        name: 'set_channel_lock',
        description: 'قفل القناة النصية الحالية أو فتحها للأعضاء.',
        parameters: {
          type: 'object',
          properties: { locked: { type: 'boolean', description: 'true للقفل وfalse للفتح' } },
          required: ['locked'],
          additionalProperties: false
        }
      }
    },
    {
      type: 'function',
      function: {
        name: 'set_slowmode',
        description: 'ضبط الوضع البطيء للقناة الحالية بالثواني. استخدم 0 لإيقافه.',
        parameters: {
          type: 'object',
          properties: { seconds: { type: 'integer', minimum: 0, maximum: 21600 } },
          required: ['seconds'],
          additionalProperties: false
        }
      }
    },
    {
      type: 'function',
      function: {
        name: 'create_questionnaire',
        description: 'إنشاء استبيان تفاعلي متعدد الأسئلة يظهر سؤالاً تلو الآخر مع أزرار اختيار. يتطلب صلاحية إدارة السيرفر.',
        parameters: {
          type: 'object',
          properties: {
            title: { type: 'string', description: 'عنوان الاستبيان' },
            questions: { type: 'string', description: 'كل سؤال في سطر أو افصل الأسئلة بـ ;;. الصيغة: السؤال | خيار :: وصف | خيار 2' }
          },
          required: ['title', 'questions'],
          additionalProperties: false
        }
      }
    }
  ];

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8500);
  let message;
  try {
    const response = await fetch('https://api.openai.com/v1/chat/completions', {
      method: 'POST',
      signal: controller.signal,
      headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: 'gpt-4o-mini',
        messages: [
          {
            role: 'system',
            content: 'أنت مساعد إدارة سيرفر Discord. افهم طلب المستخدم بلغته. إذا طلب إجراءً واضحاً داخل السيرفر فاستخدم أداة مناسبة واحدة فقط لتنفيذه فعلياً. لا تقل إنك نفذت شيئاً قبل أن تنجح الأداة. لا تنفذ الحذف أو الطرد أو المهلة أو أي إجراء تدميري من هذا المساعد؛ وجّه المستخدم إلى الأمر الصريح المخصص لذلك. إذا كان الطلب سؤالاً عادياً فأجب عنه دون أداة. لا تخترع بيانات أو نتائج. أجب بالعربية عند استخدام العربية.'
          },
          { role: 'user', content: prompt }
        ],
        tools,
        tool_choice: 'auto',
        max_tokens: 700,
        temperature: 0.2
      })
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error?.message || 'خدمة الذكاء الاصطناعي غير متاحة حالياً.');
    message = data.choices?.[0]?.message || {};
  } catch (error) {
    if (controller.signal.aborted) throw new Error('تأخر رد المساعد الذكي. حاول مرة ثانية بعد قليل.');
    throw error;
  } finally {
    clearTimeout(timer);
  }

  const toolCall = Array.isArray(message.tool_calls) ? message.tool_calls[0] : null;
  if (!toolCall) return String(message.content || 'لم يصل رد من المساعد الذكي.').slice(0, 1850);

  let args;
  try { args = JSON.parse(toolCall.function?.arguments || '{}'); }
  catch { throw new Error('تعذر فهم تفاصيل الطلب. أعد كتابته بطريقة أوضح.'); }

  const { guildId, channelId, token, interaction } = context;
  switch (toolCall.function?.name) {
    case 'get_server_info':
      return serverInfo(guildId, token);
    case 'create_text_channel':
      return createTextChannel(guildId, args.name, args.topic, token, interaction);
    case 'create_role':
      return createSafeRole(guildId, args.name, token, interaction);
    case 'create_server_template': {
      const userId = interaction.member?.user?.id || interaction.user?.id;
      await assertOwner(guildId, userId, token);
      return createTemplate(guildId, String(args.template || ''), token, interaction);
    }
    case 'post_announcement':
      return announce(guildId, channelId, String(args.message || ''), token, interaction);
    case 'create_poll':
      return createPoll(channelId, args.question, args.option_a, args.option_b, token, interaction);
    case 'set_channel_lock':
      return lockChannel(channelId, guildId, Boolean(args.locked), token, interaction);
    case 'set_slowmode':
      return setSlowmode(channelId, args.seconds, token, interaction);
    case 'create_questionnaire':
      return createQuestionnaire(guildId, channelId, String(args.title || ''), String(args.questions || ''), interaction);
    default:
      throw new Error('هذا الإجراء غير متاح حالياً. استخدم /help لمعرفة الوظائف المدعومة.');
  }
}

async function blobApi() {
  try {
    const api = await import('@vercel/blob');
    if (!api || typeof api.get !== 'function' || typeof api.put !== 'function') throw new Error('missing blob methods');
    return api;
  } catch (error) {
    console.error('Vercel Blob SDK unavailable:', error?.message || error);
    throw new Error('تخزين الاستبيانات غير جاهز. تحقق من ربط Vercel Blob بالمشروع.');
  }
}

async function readBlobJSON(path) {
  const { get } = await blobApi();
  const blob = await get(path, { access: 'private' });
  if (!blob || blob.statusCode === 404) return null;
  const text = await new Response(blob.stream).text();
  try { return JSON.parse(text); }
  catch { throw new Error('تعذر قراءة بيانات الاستبيان المحفوظة.'); }
}

async function writeBlobJSON(path, value) {
  const { put } = await blobApi();
  await put(path, JSON.stringify(value), {
    access: 'private',
    addRandomSuffix: false,
    allowOverwrite: true,
    contentType: 'application/json'
  });
}

function surveyPath(id) {
  return 'aq-questionnaires/' + id + '.json';
}

function sessionPath(id) {
  return 'aq-questionnaire-sessions/' + id + '.json';
}

function responsePath(surveyId, userId) {
  return 'aq-questionnaire-responses/' + surveyId + '/' + userId + '.json';
}

function parseSurveyQuestions(raw) {
  const lines = String(raw || '').split(/\s*;;\s*|\r?\n/).map(line => line.trim()).filter(Boolean);
  if (!lines.length || lines.length > 8) throw new Error('اكتب من سؤال واحد إلى 8 أسئلة، كل سؤال في سطر مستقل.');
  return lines.map((line, index) => {
    const parts = line.replace(/｜/g, '|').split('|').map(part => part.trim()).filter(Boolean);
    const question = parts.shift();
    const options = parts;
    if (!question || question.length > 180) throw new Error('نص السؤال رقم ' + (index + 1) + ' يجب ألا يتجاوز 180 حرفاً.');
    if (options.length < 2 || options.length > 4) {
      throw new Error('السؤال رقم ' + (index + 1) + ' يحتاج خيارين إلى 4 خيارات. اكتب: السؤال | خيار 1 | خيار 2');
    }
    if (options.some(value => value.length > 70)) throw new Error('كل خيار يجب ألا يتجاوز 70 حرفاً.');
    return { question, options };
  });
}

async function createQuestionnaire(guildId, channelId, title, rawQuestions, interaction) {
  requireActor(interaction, PERM.MANAGE_GUILD, 'تحتاج صلاحية Manage Server لإنشاء استبيان.');
  requireBot(interaction, PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES, 'البوت يحتاج View Channel وSend Messages في القناة الحالية.');
  const cleanTitle = String(title || '').trim();
  if (!cleanTitle || cleanTitle.length > 90) throw new Error('عنوان الاستبيان يجب أن يكون من 1 إلى 90 حرفاً.');
  const questions = parseSurveyQuestions(rawQuestions);
  const id = crypto.randomBytes(6).toString('hex');
  const survey = {
    id,
    guildId,
    channelId,
    createdBy: interaction.member?.user?.id || interaction.user?.id || '',
    title: cleanTitle,
    questions,
    createdAt: new Date().toISOString()
  };
  await writeBlobJSON(surveyPath(id), survey);
  return {
    content: '📋 **' + cleanTitle + '**\n' +
      'عدد الأسئلة: ' + questions.length + '\n' +
      'معرّف الاستبيان: `' + id + '`\n' +
      'عرض النتائج: `/questionnaire-results id:' + id + '`\n' +
      'اضغط الزر وشارك إجاباتك. يمكنك اختيار أكثر من خيار في كل سؤال.',
    components: [{
      type: 1,
      components: [{
        type: 2,
        style: 1,
        label: 'ابدأ الاستبيان',
        custom_id: 'aq:q:start:' + id
      }]
    }],
    allowed_mentions: { parse: [] }
  };
}

function questionnaireView(survey, session, notice) {
  const index = session.index;
  const question = survey.questions[index];
  const selected = new Set(session.answers[index] || []);

  const parsedOptions = question.options.map((raw, optionIndex) => {
    const parts = String(raw).split('::');
    const label = String(parts.shift() || '').trim().slice(0, 70) || ('Option ' + (optionIndex + 1));
    const description = parts.join('::').trim().slice(0, 70);
    return { label, description, optionIndex };
  });

  const optionCards = parsedOptions.map(option => {
    const chosen = selected.has(option.optionIndex);
    return (chosen ? '☑️ ' : '▫️ ') + '**' + option.label + '**' +
      (option.description ? '\n' + option.description : '');
  }).join('\n\n');

  const rows = parsedOptions.map(option => ({
    type: 1,
    components: [{
      type: 2,
      style: selected.has(option.optionIndex) ? 3 : 2,
      label: (selected.has(option.optionIndex) ? '✓ ' : '') + option.label,
      custom_id: 'aq:q:opt:' + session.id + ':' + option.optionIndex
    }]
  }));

  const navigation = [];
  if (index > 0) {
    navigation.push({ type: 2, style: 2, label: 'Previous', custom_id: 'aq:q:back:' + session.id });
  }
  navigation.push({
    type: 2,
    style: 1,
    label: index === survey.questions.length - 1 ? 'Submit' : 'Next',
    custom_id: 'aq:q:next:' + session.id
  });
  navigation.push({ type: 2, style: 4, label: 'Cancel', custom_id: 'aq:q:cancel:' + session.id });
  rows.push({ type: 1, components: navigation });

  return {
    content: '📋 **' + survey.title + '**\n' +
      'Question ' + (index + 1) + ' of ' + survey.questions.length + '\n\n' +
      '**' + question.question + '**\n\n' + optionCards +
      '\n\nChoose all that apply.' +
      (notice ? '\n\n⚠️ ' + notice : ''),
    components: rows,
    allowed_mentions: { parse: [] }
  };
}
async function startQuestionnaire(interaction, surveyId) {
  const survey = await readBlobJSON(surveyPath(surveyId));
  if (!survey || survey.guildId !== String(interaction.guild_id || '')) {
    return { type: 4, data: { content: 'هذا الاستبيان غير موجود أو لم يعد متاحاً.', flags: 64 } };
  }
  const userId = interaction.member?.user?.id || interaction.user?.id || '';
  const sessionId = crypto.randomBytes(12).toString('hex');
  const session = {
    id: sessionId,
    surveyId,
    guildId: survey.guildId,
    userId,
    index: 0,
    answers: {},
    createdAt: new Date().toISOString()
  };
  await writeBlobJSON(sessionPath(sessionId), session);
  return { type: 4, data: { ...questionnaireView(survey, session), flags: 64 } };
}

async function updateQuestionnaire(interaction, sessionId, action, optionIndex) {
  const applicationId = process.env.DISCORD_APPLICATION_ID || interaction.application_id;
  const session = await readBlobJSON(sessionPath(sessionId));
  const userId = interaction.member?.user?.id || interaction.user?.id || '';
  if (!session || session.userId !== userId) {
    await editOriginal(applicationId, interaction.token, {
      content: 'انتهت جلسة الاستبيان أو أنها ليست خاصة بحسابك.',
      components: []
    });
    return;
  }
  const survey = await readBlobJSON(surveyPath(session.surveyId));
  if (!survey || session.completed) {
    await editOriginal(applicationId, interaction.token, { content: 'هذا الاستبيان مكتمل أو لم يعد متاحاً.', components: [] });
    return;
  }

  if (action === 'cancel') {
    session.completed = true;
    await writeBlobJSON(sessionPath(sessionId), session);
    await editOriginal(applicationId, interaction.token, { content: 'تم إلغاء الاستبيان.', components: [] });
    return;
  }

  if (action === 'opt') {
    const options = survey.questions[session.index].options;
    const selected = new Set(session.answers[session.index] || []);
    if (!Number.isInteger(optionIndex) || optionIndex < 0 || optionIndex >= options.length) {
      await editOriginal(applicationId, interaction.token, questionnaireView(survey, session, 'الخيار غير صالح.'));
      return;
    }
    if (selected.has(optionIndex)) selected.delete(optionIndex);
    else selected.add(optionIndex);
    session.answers[session.index] = Array.from(selected);
  } else if (action === 'back') {
    session.index = Math.max(0, session.index - 1);
  } else if (action === 'next') {
    const selected = session.answers[session.index] || [];
    if (!selected.length) {
      await editOriginal(applicationId, interaction.token, questionnaireView(survey, session, 'اختر خياراً واحداً على الأقل قبل المتابعة.'));
      return;
    }
    if (session.index < survey.questions.length - 1) {
      session.index++;
    } else {
      const answers = survey.questions.map((question, index) =>
        (session.answers[index] || []).map(i => question.options[i]).filter(Boolean)
      );
      const response = {
        surveyId: survey.id,
        title: survey.title,
        guildId: survey.guildId,
        userId,
        answers,
        submittedAt: new Date().toISOString()
      };
      await writeBlobJSON(responsePath(survey.id, userId), response);
      session.completed = true;
      session.submittedAt = response.submittedAt;
      await writeBlobJSON(sessionPath(sessionId), session);
      await editOriginal(applicationId, interaction.token, {
        content: '✅ **تم تسجيل إجاباتك بنجاح.** شكراً لمشاركتك في «' + survey.title + '».',
        components: []
      });
      return;
    }
  }

  await writeBlobJSON(sessionPath(sessionId), session);
  await editOriginal(applicationId, interaction.token, questionnaireView(survey, session));
}

async function handleQuestionnaireComponent(interaction, res) {
  const customId = String(interaction.data?.custom_id || '');
  const appId = process.env.DISCORD_APPLICATION_ID || interaction.application_id;
  const startMatch = customId.match(/^aq:q:start:([a-f0-9]{12})$/);
  if (startMatch) {
    try {
      const response = await startQuestionnaire(interaction, startMatch[1]);
      return res.status(200).json(response);
    } catch (error) {
      return res.status(200).json({
        type: 4,
        data: { content: 'تعذر فتح الاستبيان: ' + String(error?.message || 'خطأ غير معروف').slice(0, 700), flags: 64 }
      });
    }
  }

  const match = customId.match(/^aq:q:(opt|next|back|cancel):([a-f0-9]{24})(?::(\d+))?$/);
  if (!match) {
    return res.status(200).json({ type: 4, data: { content: 'هذا الزر غير معروف أو انتهت صلاحيته.', flags: 64 } });
  }
  res.status(200).json({ type: 6 });
  try {
    await updateQuestionnaire(interaction, match[2], match[1], match[3] === undefined ? -1 : Number(match[3]));
  } catch (error) {
    try {
      await editOriginal(appId, interaction.token, {
        content: 'تعذر تحديث الاستبيان: ' + String(error?.message || 'خطأ غير معروف').slice(0, 700),
        components: []
      });
    } catch (followupError) {
      console.error('Questionnaire component update failed:', followupError?.message || followupError);
    }
  }
}

async function questionnaireResults(guildId, surveyId, interaction) {
  requireActor(interaction, PERM.MANAGE_GUILD, 'تحتاج صلاحية Manage Server لعرض نتائج الاستبيان.');
  const survey = await readBlobJSON(surveyPath(surveyId));
  if (!survey || survey.guildId !== guildId) throw new Error('لم أجد هذا الاستبيان في السيرفر الحالي.');
  const { list } = await blobApi();
  if (typeof list !== 'function') throw new Error('خدمة قراءة النتائج غير متاحة حالياً.');
  const result = await list({ prefix: 'aq-questionnaire-responses/' + surveyId + '/', limit: 1000 });
  const responses = [];
  for (const blob of result.blobs || []) {
    const response = await readBlobJSON(blob.pathname);
    if (response) responses.push(response);
  }
  const lines = ['**نتائج: ' + survey.title + '**', 'عدد المشاركين: ' + responses.length];
  survey.questions.forEach((question, index) => {
    lines.push('', '**' + (index + 1) + '. ' + question.question + '**');
    for (const optionText of question.options) {
      const count = responses.filter(response => (response.answers?.[index] || []).includes(optionText)).length;
      lines.push('• ' + optionText + ': ' + count);
    }
  });
  const output = lines.join('\n');
  return output.length > 1850 ? output.slice(0, 1845) + '\n…' : output;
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
        '/channel-create name topic إنشاء قناة نصية جديدة (Manage Channels)',
        '/role-create name إنشاء رتبة جديدة بلا صلاحيات إدارية (Manage Roles)',
        '/announce message إعلان في القناة الحالية (إدارة السيرفر)',
        '/poll question option_a option_b تصويت بخيارين',
        '/clear amount تنظيف 2 إلى 50 رسالة حديثة (إدارة الرسائل)',
        '/slowmode seconds تحديد الوضع البطيء (إدارة القنوات)',
        '/channel-lock locked قفل أو فتح القناة (إدارة القنوات والرتب)',
        '/timeout user minutes reason مهلة عضو (Moderate Members)',
        '/kick user reason طرد عضو (Kick Members)',
        '/ask question اسأل المساعد أو اطلب منه تنفيذ إجراء مدعوم داخل السيرفر',
        '/questionnaire title questions إنشاء استبيان تفاعلي مثل شاشة الصورة',
        '/questionnaire-create title questions الاسم القديم للاستبيان',
        '/questionnaire-results id عرض نتائج الاستبيان (إدارة السيرفر)',
        '/ticket-panel title description category support_role إنشاء لوحة تذاكر بأزرار وقنوات خاصة',
        '/ticket-close إغلاق وأرشفة التذكرة الحالية',
        '/ticket-add user إضافة عضو إلى التذكرة الحالية',
        '/ticket-remove user إزالة عضو من التذكرة الحالية',
        'صيغة الأسئلة: ما اللغة؟ | Arabic :: للتحدث بالعربية | English :: للتحدث بالإنجليزية ;; السؤال التالي | خيار 1 | خيار 2',
        '/server-create template إنشاء قالب داخل السيرفر، لمالك السيرفر فقط',
        '/server-wipe معاينة فقط دون حذف، لمالك السيرفر فقط',
        '',
        'الأوامر التي تعدّل السيرفر تتحقق من صلاحياتك وصلاحيات البوت قبل التنفيذ.'
      ].join('\n');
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
    case 'channel-create':
      return createTextChannel(guildId, String(option(interaction, 'name', '')), String(option(interaction, 'topic', '')), token, interaction);
    case 'role-create':
      return createSafeRole(guildId, String(option(interaction, 'name', '')), token, interaction);
    case 'ask':
      return askAI(String(option(interaction, 'question', '')), { guildId, channelId, token, interaction });
    case 'questionnaire':
    case 'questionnaire-create':
      return createQuestionnaire(
        guildId,
        channelId,
        String(option(interaction, 'title', '')),
        String(option(interaction, 'questions', '')),
        interaction
      );
    case 'questionnaire-results':
      return questionnaireResults(guildId, String(option(interaction, 'id', '')), interaction);
    case 'ticket-panel':
      return createTicketPanel(guildId, channelId, interaction);
    case 'ticket-close':
      return closeTicket(channelId, interaction);
    case 'ticket-add':
      return changeTicketMember(channelId, String(option(interaction, 'user', '')), interaction, true);
    case 'ticket-remove':
      return changeTicketMember(channelId, String(option(interaction, 'user', '')), interaction, false);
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
  if (interaction.type === 3) {
    const customId = String(interaction.data?.custom_id || '');
    if (customId.startsWith('aq:q:')) return handleQuestionnaireComponent(interaction, res);
    if (customId.startsWith('aq:t:')) return handleTicketComponent(interaction, res);
    return res.status(200).json({ type: 4, data: { content: 'هذا الزر غير معروف أو انتهت صلاحيته.', flags: 64 } });
  }

  const commandName = interaction.data?.name;
  if (!LOCAL_COMMANDS.has(commandName)) {
    return res.status(200).json({
      type: 4,
      data: {
        content: 'هذا الأمر قديم أو غير مدعوم. افتح استوديو AQAR واضغط «تحديث أوامر البوت» لمزامنة الأوامر الحالية.',
        flags: 64
      }
    });
  }

  if (commandName === 'questionnaire-create') {
    res.status(200).json({ type: 5 });
  } else {
    res.status(200).json({ type: 5, data: { flags: 64 } });
  }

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

'use strict';

const crypto = require('node:crypto');

const DISCORD_API = 'https://discord.com/api/v10';

const PERM = {
  ADMINISTRATOR: 8n,
  KICK_MEMBERS: 2n,
  BAN_MEMBERS: 4n,
  MANAGE_CHANNELS: 16n,
  MANAGE_GUILD: 32n,
  ADD_REACTIONS: 64n,
  VIEW_CHANNEL: 1024n,
  SEND_MESSAGES: 2048n,
  MANAGE_MESSAGES: 8192n,
  READ_MESSAGE_HISTORY: 65536n,
  MANAGE_ROLES: 268435456n,
  MANAGE_NICKNAMES: 134217728n,
  EMBED_LINKS: 16384n,
  ATTACH_FILES: 32768n,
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

  study: [
    { name: 'ابدأ من هنا', channels: [['القوانين', 0], ['الإعلانات الدراسية', 0], ['الجدول', 0]] },
    { name: 'المواد الدراسية', channels: [['الرياضيات', 0], ['العلوم', 0], ['اللغة العربية', 0], ['اللغة الإنجليزية', 0]] },
    { name: 'المذاكرة', channels: [['الأسئلة والمساعدة', 0], ['الملخصات', 0], ['مجموعة مذاكرة', 2]] }
  ],
  anime: [
    { name: 'معلومات الأنمي', channels: [['القوانين', 0], ['الأخبار', 0], ['المواعيد', 0]] },
    { name: 'المجتمع', channels: [['النقاشات', 0], ['الترشيحات', 0], ['الصور والفنون', 0], ['نظريات المتابعين', 0]] },
    { name: 'المشاهدة', channels: [['البحث عن رفقاء مشاهدة', 0], ['جلسة مشاهدة', 2]] }
  ],
  sports: [
    { name: 'مركز الرياضة', channels: [['القوانين', 0], ['الأخبار الرياضية', 0], ['مواعيد المباريات', 0]] },
    { name: 'المشجعون', channels: [['النقاش العام', 0], ['تحليل المباريات', 0], ['التوقعات', 0]] },
    { name: 'المنافسات', channels: [['البحث عن فريق', 0], ['استراحة صوتية', 2]] }
  ],
  support: [
    { name: 'مركز المساعدة', channels: [['القوانين', 0], ['طريقة الاستخدام', 0], ['الإعلانات', 0]] },
    { name: 'خدمة العملاء', channels: [['الأسئلة الشائعة', 0], ['فتح طلب دعم', 0], ['الاقتراحات', 0]] },
    { name: 'فريق العمل', channels: [['تنسيق الدعم', 0], ['اجتماع الفريق', 2]] }
  ],
  creator: [
    { name: 'واجهة المجتمع', channels: [['القوانين', 0], ['الإعلانات', 0], ['مواعيد البث', 0]] },
    { name: 'المحتوى', channels: [['المقاطع الجديدة', 0], ['الكواليس', 0], ['اقتراحات المحتوى', 0], ['التعاونات', 0]] },
    { name: 'التواصل', channels: [['دردشة المتابعين', 0], ['غرفة المجتمع', 2]] }
  ]
};

const LOCAL_COMMANDS = new Set([
  'dashboard', 'server-create', 'server-wipe', 'server-info', 'server-icon', 'welcome-channel', 'member-info', 'help',
  'announce', 'poll', 'clear', 'slowmode', 'channel-lock', 'channel-create', 'role-create',
  'timeout', 'kick', 'ban', 'unban', 'warn', 'warnings', 'role-add', 'role-remove', 'nickname', 'server-rename', 'ask', 'ai-room', 'ai-room-stop', 'game', 'game-score', 'admin', 'do', 'do-help', 'questionnaire', 'questionnaire-create', 'questionnaire-results', 'ticket-panel', 'ticket-close', 'ticket-claim', 'ticket-reopen', 'ticket-add', 'ticket-remove'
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



const GAME_QUIZ = [
  { q: "ما أكبر كوكب في المجموعة الشمسية؟", options: ["المشتري", "زحل", "الأرض", "المريخ"], answer: 0, fact: "المشتري هو أكبر كواكب المجموعة الشمسية." },
  { q: "من كتب رواية البؤساء؟", options: ["تشارلز ديكنز", "فيكتور هوغو", "ليو تولستوي", "مارك توين"], answer: 1, fact: "فيكتور هوغو كاتب فرنسي، ونُشرت الرواية عام 1862." },
  { q: "ما عاصمة اليابان؟", options: ["كيوتو", "أوساكا", "طوكيو", "هيروشيما"], answer: 2, fact: "طوكيو هي عاصمة اليابان." },
  { q: "أي حيوان يُعرف بلقب سفينة الصحراء؟", options: ["الحصان", "الجمل", "الفيل", "الغزال"], answer: 1, fact: "الجمل متكيف مع الحياة في البيئات الصحراوية." },
  { q: "من أدى شخصية جاك سبارو في سلسلة Pirates of the Caribbean؟", options: ["توم كروز", "ليوناردو دي كابريو", "جوني ديب", "براد بيت"], answer: 2, fact: "جوني ديب أدى شخصية جاك سبارو." },
  { q: "كم عدد ألوان قوس قزح التقليدي؟", options: ["خمسة", "ستة", "سبعة", "ثمانية"], answer: 2, fact: "يُقسم قوس قزح تقليدياً إلى سبعة ألوان." },
  { q: "ما العنصر الكيميائي الذي رمزه O؟", options: ["الذهب", "الأكسجين", "الفضة", "الهيدروجين"], answer: 1, fact: "الرمز O يشير إلى عنصر الأكسجين." },
  { q: "في أي رياضة تُستخدم بطولة ويمبلدون؟", options: ["كرة القدم", "التنس", "الغولف", "الكريكيت"], answer: 1, fact: "ويمبلدون من أشهر بطولات التنس." }
];

const GAME_RIDDLES = [
  { q: "شيء كلما أخذت منه كبر، فما هو؟", options: ["الحفرة", "العمر", "الظل", "البحر"], answer: 0, fact: "الحفرة تكبر كلما أزلت منها التراب." },
  { q: "له أسنان ولا يعض، فما هو؟", options: ["التمساح", "المشط", "المنشار", "الذئب"], answer: 1, fact: "المشط له أسنان لكنه لا يعض." },
  { q: "يمشي بلا قدمين ويبكي بلا عينين، فما هو؟", options: ["السحاب", "الساعة", "النهر", "الريح"], answer: 0, fact: "السحاب يتحرك وقد يهطل منه المطر." },
  { q: "ما الشيء الذي يكتب ولا يقرأ؟", options: ["الكتاب", "القلم", "الطالب", "الحاسوب"], answer: 1, fact: "القلم يكتب، لكنه لا يقرأ." }
];

const GAME_CHOICES = [
  { value: "حجر", emoji: "🪨" },
  { value: "ورقة", emoji: "📄" },
  { value: "مقص", emoji: "✂️" }
];

function gamePath(id) {
  return "aq-games/" + id + ".json";
}

function gameScorePath(guildId, userId) {
  return "aq-game-scores/" + guildId + "/" + userId + ".json";
}

function gameRandomButtons(id, kind, labels) {
  return [{
    type: 1,
    components: labels.map((label, index) => ({
      type: 2,
      style: 2,
      label: String(label).slice(0, 80),
      custom_id: "aq:g:" + kind + ":" + id + ":" + index
    }))
  }];
}

async function startMiniGame(guildId, channelId, mode) {
  const id = crypto.randomBytes(6).toString("hex");
  const game = {
    id, guildId, channelId, mode,
    plays: {},
    createdAt: new Date().toISOString(),
    expiresAt: new Date(Date.now() + 10 * 60 * 1000).toISOString()
  };
  let content = "";
  let components = [];

  if (mode === "quiz" || mode === "riddle") {
    const pool = mode === "quiz" ? GAME_QUIZ : GAME_RIDDLES;
    const item = pool[crypto.randomInt(0, pool.length)];
    game.question = item.q;
    game.options = item.options;
    game.answerIndex = item.answer;
    game.fact = item.fact;
    content = (mode === "quiz" ? "🧠 **تحدي المعلومات العامة**" : "🧩 **فزورة سريعة**") +
      "\n" + item.q + "\n\n" +
      "اضغط إجابتك. كل عضو يلعب مرة واحدة خلال الجولة، والنتيجة تظهر له بشكل خاص.";
    components = gameRandomButtons(id, "a", item.options);
  } else if (mode === "guess") {
    game.target = crypto.randomInt(1, 6);
    content = "🎯 **تحدي الرقم المخفي**\nخمنت رقم من 1 إلى 5. اختر رقمك، ولك محاولة واحدة.";
    components = gameRandomButtons(id, "n", ["1", "2", "3", "4", "5"]);
  } else if (mode === "rps") {
    content = "⚔️ **حجر ورقة مقص**\nاختر حركتك لتلعب ضد البوت. لك جولة واحدة في هذه الرسالة.";
    components = gameRandomButtons(id, "r", GAME_CHOICES.map(item => item.emoji + " " + item.value));
  } else {
    throw new Error("نوع اللعبة غير معروف. اختر quiz أو riddle أو guess أو rps.");
  }

  await writeBlobJSON(gamePath(id), game);
  return {
    content: content + "\n\nتنتهي الجولة بعد 10 دقائق.",
    components,
    allowed_mentions: { parse: [] }
  };
}

async function recordGameScore(guildId, userId, points) {
  if (!points) return 0;
  const path = gameScorePath(guildId, userId);
  let score = null;
  try { score = await readBlobJSON(path); } catch {}
  const total = Math.max(0, Number(score?.total || 0)) + points;
  await writeBlobJSON(path, {
    guildId, userId, total,
    updatedAt: new Date().toISOString()
  });
  return total;
}

async function getGameScore(guildId, userId) {
  const score = await readBlobJSON(gameScorePath(guildId, userId));
  return Math.max(0, Number(score?.total || 0));
}

async function handleGameComponent(interaction, res) {
  const customId = String(interaction.data?.custom_id || "");
  const match = customId.match(/^aq:g:(a|n|r):([a-f0-9]{12}):([0-4])$/);
  if (!match) {
    return res.status(200).json({
      type: 4,
      data: { content: "هذا التحدي غير معروف أو انتهت صلاحيته.", flags: 64 }
    });
  }

  res.status(200).json({ type: 5, data: { flags: 64 } });
  const appId = process.env.DISCORD_APPLICATION_ID || interaction.application_id;
  const [kind, id, rawChoice] = [match[1], match[2], match[3]];
  const userId = String(interaction.member?.user?.id || interaction.user?.id || "");
  const guildId = String(interaction.guild_id || "");
  const channelId = String(interaction.channel_id || "");

  try {
    const game = await readBlobJSON(gamePath(id));
    let reply = "";
    if (!game || game.guildId !== guildId || game.channelId !== channelId) {
      reply = "هذه الجولة غير موجودة في هذا السيرفر أو القناة.";
    } else if (Date.now() > new Date(game.expiresAt).getTime()) {
      reply = "انتهت مدة هذه الجولة. ابدأ جولة جديدة بالأمر /game.";
    } else if (game.plays?.[userId]) {
      reply = "لقد شاركت في هذه الجولة بالفعل. انتظر الجولة التالية.";
    } else {
      const choice = Number(rawChoice);
      let points = 0;

      if (kind === "a" && (game.mode === "quiz" || game.mode === "riddle")) {
        if (!Number.isInteger(choice) || choice < 0 || choice >= game.options.length) {
          throw new Error("الإجابة المختارة غير صالحة.");
        }
        const correct = choice === game.answerIndex;
        points = correct ? 5 : 0;
        reply = (correct ? "✅ إجابة صحيحة! +5 نقاط." : "❌ ليست الإجابة الصحيحة.") +
          "\nالإجابة: **" + game.options[game.answerIndex] + "**\n" + String(game.fact || "");
      } else if (kind === "n" && game.mode === "guess") {
        if (!Number.isInteger(choice) || choice < 0 || choice > 4) {
          throw new Error("الرقم المختار غير صالح.");
        }
        const guess = choice + 1;
        const correct = guess === game.target;
        points = correct ? 4 : 0;
        reply = (correct ? "🎉 أصبت الرقم! +4 نقاط." : "لم تصبه هذه المرة.") +
          "\nالرقم المخفي كان **" + game.target + "**.";
      } else if (kind === "r" && game.mode === "rps") {
        if (!Number.isInteger(choice) || choice < 0 || choice > 2) {
          throw new Error("الحركة المختارة غير صالحة.");
        }
        const botChoice = crypto.randomInt(0, 3);
        const delta = (choice - botChoice + 3) % 3;
        const result = delta === 0 ? "تعادل" : delta === 1 ? "فزت" : "خسرت";
        points = delta === 1 ? 3 : delta === 0 ? 1 : 0;
        reply = (delta === 1 ? "🏆 فزت! +3 نقاط." : delta === 0 ? "🤝 تعادل! +1 نقطة." : "😅 فاز البوت هذه المرة.") +
          "\nاختيارك: **" + GAME_CHOICES[choice].value + "**" +
          "\nاختيار البوت: **" + GAME_CHOICES[botChoice].value + "**";
      } else {
        throw new Error("هذا الزر لا يناسب نوع الجولة.");
      }

      game.plays = game.plays || {};
      game.plays[userId] = { choice, points, playedAt: new Date().toISOString() };
      await writeBlobJSON(gamePath(id), game);
      const total = await recordGameScore(guildId, userId, points);
      reply += "\nرصيد نقاطك: **" + total + "**.";
    }

    await followup(appId, interaction.token, {
      content: reply.slice(0, 1800),
      flags: 64,
      allowed_mentions: { parse: [] }
    });
  } catch (error) {
    try {
      await followup(appId, interaction.token, {
        content: "تعذر تسجيل مشاركتك: " + String(error?.message || "خطأ غير معروف").slice(0, 700),
        flags: 64,
        allowed_mentions: { parse: [] }
      });
    } catch (followupError) {
      console.error("Game component follow-up failed:", followupError?.message || followupError);
    }
  }
}

async function aiRoomCommand(guildId, token, interaction, enabled = true) {
  requireActor(interaction, PERM.MANAGE_CHANNELS, "تحتاج صلاحية Manage Channels لإعداد غرفة المساعد الذكي.");
  requireBot(interaction, PERM.MANAGE_CHANNELS, "البوت يحتاج صلاحية Manage Channels لإنشاء غرفة المساعد الذكي.");
  const requestedId = String(option(interaction, "channel", "") || "");
  const channels = await discordApi("/guilds/" + guildId + "/channels", token);
  let channel = requestedId
    ? channels.find(item => item.id === requestedId && [0, 5].includes(item.type))
    : channels.find(item => [0, 5].includes(item.type) && String(item.topic || "").includes("AQAR_AI_ROOM"));

  if (requestedId && !channel) throw new Error("القناة المحددة غير موجودة أو ليست قناة نصية.");
  if (enabled && !channel) {
    channel = channels.find(item => [0, 5].includes(item.type) && item.name === "اسأل-الذكاء");
    if (!channel) {
      channel = await discordApi("/guilds/" + guildId + "/channels", token, {
        method: "POST",
        body: {
          name: "اسأل-الذكاء",
          type: 0,
          topic: "AQAR_AI_ROOM | اسأل عن المعلومات العامة والمشاهير وتعلّم وتناقش مع المساعد الذكي.",
          rate_limit_per_user: 3
        }
      });
    }
  }
  if (!channel) throw new Error("لم أجد غرفة مفعّلة. استخدم /ai-room لإنشائها أولاً.");
  const oldTopic = String(channel.topic || "");
  const topic = enabled
    ? (oldTopic.includes("AQAR_AI_ROOM") ? oldTopic : (oldTopic ? oldTopic + " | " : "") + "AQAR_AI_ROOM")
    : oldTopic.split("|").map(part => part.trim()).filter(part => part !== "AQAR_AI_ROOM").join(" | ");

  await discordApi("/channels/" + channel.id, token, {
    method: "PATCH",
    body: { topic: topic.slice(0, 1024), rate_limit_per_user: enabled ? 3 : 0 }
  });
  return enabled
    ? "✅ تم تفعيل غرفة المساعد الذكي: <#" + channel.id + ">.\nيمكن للأعضاء الكتابة فيها مباشرة دون منشن البوت. تشمل الأسئلة العامة والمشاهير والمعلومات، وتبقى أوامر الإدارة محمية بصلاحياتها."
    : "تم إيقاف الرد التلقائي في <#" + channel.id + ">، وأصبحت قناة عادية.";
}

async function gameScoreCommand(guildId, interaction) {
  const requested = String(option(interaction, "user", "") || "");
  const userId = requested || String(interaction.member?.user?.id || interaction.user?.id || "");
  if (!/^\d{17,20}$/.test(userId)) throw new Error("تعذر تحديد العضو المطلوب.");
  const total = await getGameScore(guildId, userId);
  return "**نقاط الألعاب**\nالعضو: <@" + userId + ">\nمجموع النقاط: **" + total + "**.";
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


async function banMember(guildId, userId, reason, deleteDays, token, interaction) {
  requireActor(interaction, PERM.BAN_MEMBERS, 'تحتاج صلاحية Ban Members لحظر عضو.');
  requireBot(interaction, PERM.BAN_MEMBERS, 'البوت يحتاج صلاحية Ban Members.');
  if (!/^\d{17,20}$/.test(String(userId || ''))) throw new Error('اختر عضواً صحيحاً.');
  const days = Number(deleteDays ?? 0);
  if (!Number.isInteger(days) || days < 0 || days > 7) throw new Error('مدة حذف الرسائل يجب أن تكون بين 0 و7 أيام.');
  const query = reason ? '?reason=' + encodeURIComponent(String(reason).slice(0, 400)) : '';
  await discordApi('/guilds/' + guildId + '/bans/' + userId + query, token, {
    method: 'PUT',
    body: { delete_message_seconds: days * 86400 }
  });
  return 'تم حظر العضو من السيرفر.';
}

async function unbanMember(guildId, userId, reason, token, interaction) {
  requireActor(interaction, PERM.BAN_MEMBERS, 'تحتاج صلاحية Ban Members لفك الحظر.');
  requireBot(interaction, PERM.BAN_MEMBERS, 'البوت يحتاج صلاحية Ban Members.');
  if (!/^\d{17,20}$/.test(String(userId || ''))) throw new Error('اكتب Discord ID صحيحاً للعضو.');
  const query = reason ? '?reason=' + encodeURIComponent(String(reason).slice(0, 400)) : '';
  await discordApi('/guilds/' + guildId + '/bans/' + userId + query, token, { method: 'DELETE' });
  return 'تم فك الحظر عن العضو.';
}

async function changeMemberRole(guildId, userId, roleId, token, interaction, add) {
  requireActor(interaction, PERM.MANAGE_ROLES, 'تحتاج صلاحية Manage Roles لإدارة رتب الأعضاء.');
  requireBot(interaction, PERM.MANAGE_ROLES, 'البوت يحتاج صلاحية Manage Roles لإدارة الرتب.');
  const rawUser = String(userId || '').trim();
  const userMatch = rawUser.match(/^(?:<@!?(\d{17,20})>|(\d{17,20}))$/);
  const cleanUserId = userMatch ? (userMatch[1] || userMatch[2]) : '';
  const rawRole = String(roleId || '').trim();
  const roleMention = rawRole.match(/^<@&(\d{17,20})>$/);
  const roleReference = roleMention ? roleMention[1] : rawRole;
  if (!cleanUserId || !roleReference) throw new Error('حدد العضو بمنشن أو ID، وحدد الرتبة باسمها أو ID.');
  const roles = await discordApi('/guilds/' + guildId + '/roles', token);
  const role = roles.find(item => item.id === roleReference || item.name.toLocaleLowerCase() === roleReference.toLocaleLowerCase());
  if (!role || role.id === guildId || role.managed) throw new Error('الرتبة غير موجودة أو يديرها تكامل آخر.');
  await discordApi('/guilds/' + guildId + '/members/' + cleanUserId + '/roles/' + role.id, token, {
    method: add ? 'PUT' : 'DELETE'
  });
  return add
    ? 'تمت إضافة الرتبة **' + role.name + '** إلى العضو.'
    : 'تمت إزالة الرتبة **' + role.name + '** من العضو.';
}

async function changeMemberNickname(guildId, userId, nickname, token, interaction) {
  requireActor(interaction, PERM.MANAGE_NICKNAMES, 'تحتاج صلاحية Manage Nicknames لتغيير الألقاب.');
  requireBot(interaction, PERM.MANAGE_NICKNAMES, 'البوت يحتاج صلاحية Manage Nicknames.');
  if (!/^\d{17,20}$/.test(String(userId || ''))) throw new Error('اختر عضواً صحيحاً.');
  const clean = nickname === null || nickname === undefined || String(nickname).trim() === ''
    ? null
    : String(nickname).trim().slice(0, 32);
  await discordApi('/guilds/' + guildId + '/members/' + userId, token, {
    method: 'PATCH',
    body: { nick: clean }
  });
  return clean ? 'تم تغيير لقب العضو إلى **' + clean + '**.' : 'تمت إعادة لقب العضو إلى اسمه الأصلي.';
}

async function warnMember(guildId, userId, reason, token, interaction) {
  requireActor(interaction, PERM.MODERATE_MEMBERS, 'تحتاج صلاحية Moderate Members لإرسال تحذير إداري.');
  if (!/^\d{17,20}$/.test(String(userId || ''))) throw new Error('اختر عضواً صحيحاً.');
  const cleanReason = String(reason || '').trim().slice(0, 800);
  if (cleanReason.length < 2) throw new Error('اكتب سبب التحذير.');
  const path = warningPath(guildId, userId);
  const record = await readBlobJSON(path) || { guildId, userId, warnings: [] };
  const warning = {
    id: crypto.randomBytes(4).toString('hex'),
    reason: cleanReason,
    moderatorId: String(interaction.member?.user?.id || interaction.user?.id || ''),
    createdAt: new Date().toISOString()
  };
  const warnings = Array.isArray(record.warnings) ? record.warnings : [];
  record.warnings = [...warnings, warning].slice(-100);
  await writeBlobJSON(path, record);

  let dmSent = true;
  try {
    const dm = await discordApi('/users/@me/channels', token, {
      method: 'POST',
      body: { recipient_id: userId }
    });
    await discordApi('/channels/' + dm.id + '/messages', token, {
      method: 'POST',
      body: {
        content: '⚠️ **تحذير إداري من سيرفر ' + String(interaction.guild?.name || 'السيرفر') + '**\nالسبب: ' + cleanReason,
        allowed_mentions: { parse: [] }
      }
    });
  } catch {
    dmSent = false;
  }

  return 'تم تسجيل التحذير رقم ' + warning.id + ' وحفظه في سجل العضو. إجمالي التحذيرات المحفوظة: ' +
    record.warnings.length + '. ' + (dmSent ? 'تم إرسال نسخة للعضو في الخاص.' : 'تعذر إرسال الخاص، لكن التحذير محفوظ في السجل.');
}

async function listWarnings(guildId, userId, interaction) {
  requireActor(interaction, PERM.MODERATE_MEMBERS, 'تحتاج صلاحية Moderate Members لعرض سجل التحذيرات.');
  if (!/^\d{17,20}$/.test(String(userId || ''))) throw new Error('اختر عضواً صحيحاً.');
  const record = await readBlobJSON(warningPath(guildId, userId));
  const warnings = Array.isArray(record?.warnings) ? record.warnings : [];
  if (!warnings.length) return 'لا توجد تحذيرات محفوظة لهذا العضو.';
  const lines = warnings.slice(-10).reverse().map((item, index) =>
    (index + 1) + '. [' + item.id + '] | ' +
    new Date(item.createdAt).toLocaleString('ar-SA') + '\n' +
    'السبب: ' + String(item.reason || '').slice(0, 400) + '\n' +
    'بواسطة: <@' + item.moderatorId + '>'
  );
  return '**سجل التحذيرات** للعضو <@' + userId + '>\n' +
    'إجمالي التحذيرات: ' + warnings.length +
    '\n\n' + lines.join('\n\n') +
    (warnings.length > 10 ? '\n\nيتم عرض آخر 10 تحذيرات فقط.' : '');
}

async function renameServer(guildId, name, token, interaction) {
  requireActor(interaction, PERM.MANAGE_GUILD, 'تحتاج صلاحية Manage Server لتغيير اسم السيرفر.');
  requireBot(interaction, PERM.MANAGE_GUILD, 'البوت يحتاج صلاحية Manage Server لتغيير اسم السيرفر.');
  const cleanName = String(name || '').trim().slice(0, 100);
  if (cleanName.length < 2) throw new Error('اسم السيرفر يجب أن يحتوي على حرفين على الأقل.');
  const guild = await discordApi('/guilds/' + guildId, token, {
    method: 'PATCH',
    body: { name: cleanName }
  });
  return 'تم تغيير اسم السيرفر إلى **' + guild.name + '**.';
}

async function createTextChannel(guildId, name, topic, token, interaction) {
  requireActor(interaction, PERM.MANAGE_CHANNELS, 'تحتاج صلاحية Manage Channels لإنشاء قناة.');
  requireBot(interaction, PERM.MANAGE_CHANNELS, 'البوت يحتاج صلاحية Manage Channels لإنشاء قناة.');
  const cleanName = String(name || '').trim().replace(/\s+/g, '-').slice(0, 90);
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



async function setWelcomeChannel(guildId, channelId, token, interaction) {
  requireActor(interaction, PERM.MANAGE_GUILD, 'تحتاج صلاحية Manage Server لتحديد قناة الترحيب.');
  requireBot(interaction, PERM.MANAGE_GUILD, 'البوت يحتاج صلاحية Manage Server لتحديد قناة الترحيب.');
  if (!/^\\d{17,20}$/.test(String(channelId || ''))) throw new Error('اختر قناة نصية صحيحة.');
  const channels = await discordApi('/guilds/' + guildId + '/channels', token);
  const channel = channels.find(item => item.id === channelId && [0, 5].includes(item.type));
  if (!channel) throw new Error('القناة المحددة غير موجودة أو ليست قناة نصية.');
  await discordApi('/guilds/' + guildId, token, {
    method: 'PATCH',
    body: { system_channel_id: channel.id, system_channel_flags: 1 }
  });
  return 'تم تعيين قناة الترحيب الرسمية إلى <#' + channel.id + '>. سيستخدم البوت بطاقة الترحيب المتحركة بدلاً من رسالة Discord الافتراضية المكررة.';
}

function parseTicketTopic(topic) {
  const match = String(topic || '').match(/^aq-ticket:(\d{17,20}):(\d{17,20}|0):(open|closed)(?::(\d{17,20}|0):([a-z]+):(\d{17,20}|0))?(?::(\d{17,20}|0))?$/);
  if (!match) return null;
  return {
    ownerId: match[1],
    supportRoleId: match[2] === '0' ? '' : match[2],
    status: match[3],
    logChannelId: !match[4] || match[4] === '0' ? '' : match[4],
    type: match[5] || 'general',
    claimedBy: !match[6] || match[6] === '0' ? '' : match[6]
  };
}

function ticketTopic(ticket, status) {
  return 'aq-ticket:' + ticket.ownerId + ':' + (ticket.supportRoleId || '0') + ':' +
    (status || ticket.status) + ':' + (ticket.logChannelId || '0') + ':' +
    (ticket.type || 'general') + ':' + (ticket.claimedBy || '0');
}

function ticketActorId(interaction) {
  return String(interaction.member?.user?.id || interaction.user?.id || '');
}

function isTicketStaff(interaction, ticket) {
  const permissions = actorPermissions(interaction);
  if (hasPermissions(permissions, PERM.MANAGE_CHANNELS) ||
      hasPermissions(permissions, PERM.MANAGE_GUILD) ||
      hasPermissions(permissions, PERM.ADMINISTRATOR)) return true;
  const roles = Array.isArray(interaction.member?.roles) ? interaction.member.roles.map(String) : [];
  return Boolean(ticket.supportRoleId && roles.includes(ticket.supportRoleId));
}

function canManageTicket(interaction, ticket) {
  return ticketActorId(interaction) === ticket.ownerId || isTicketStaff(interaction, ticket);
}

function requireTicketManager(interaction, ticket) {
  if (!canManageTicket(interaction, ticket)) {
    throw new Error('إدارة التذكرة متاحة لصاحبها وفريق الدعم والإدارة فقط.');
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
    .slice(0, 38);
  return clean || 'member';
}

const TICKET_TYPES = {
  general: { label: 'استفسار عام', prefix: 'general' },
  technical: { label: 'مشكلة تقنية', prefix: 'technical' },
  billing: { label: 'الشراء والفواتير', prefix: 'billing' },
  complaint: { label: 'شكوى أو بلاغ', prefix: 'complaint' },
  other: { label: 'طلب آخر', prefix: 'other' }
};

function ticketConfigId(categoryId, supportRoleId, logChannelId) {
  const value = 'aq:t:select:' + (categoryId || '0') + ':' + (supportRoleId || '0') + ':' + (logChannelId || '0');
  if (value.length > 100) throw new Error('إعداد لوحة التذاكر أطول من الحد المسموح.');
  return value;
}

async function createTicketPanel(guildId, channelId, interaction) {
  requireActor(interaction, PERM.MANAGE_CHANNELS, 'تحتاج صلاحية Manage Channels لإنشاء لوحة التذاكر.');
  requireBot(
    interaction,
    PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES | PERM.MANAGE_CHANNELS,
    'البوت يحتاج View Channel وSend Messages وManage Channels لإنشاء نظام التذاكر.'
  );

  const title = String(option(interaction, 'title', 'مركز الدعم الفني')).trim().slice(0, 90);
  const description = String(option(interaction, 'description', 'اختر نوع طلبك من القائمة، ثم أجب عن الأسئلة لفتح قناة خاصة مع فريق الدعم.')).trim().slice(0, 900);
  const categoryId = String(option(interaction, 'category', '') || '');
  const supportRoleId = String(option(interaction, 'support_role', '') || '');
  const logChannelId = String(option(interaction, 'logs_channel', '') || '');

  if (!title) throw new Error('اكتب عنواناً للوحة التذاكر.');
  if (categoryId && !/^\d{17,20}$/.test(categoryId)) throw new Error('اختر فئة قنوات صحيحة.');
  if (supportRoleId && !/^\d{17,20}$/.test(supportRoleId)) throw new Error('اختر رتبة دعم صحيحة.');
  if (logChannelId && !/^\d{17,20}$/.test(logChannelId)) throw new Error('اختر قناة سجلات صحيحة.');

  const token = botToken();
  const channels = await discordApi('/guilds/' + guildId + '/channels', token);
  const roles = supportRoleId
    ? await discordApi('/guilds/' + guildId + '/roles', token)
    : [];
  if (categoryId && !channels.some(channel => channel.id === categoryId && channel.type === 4)) {
    throw new Error('الفئة المحددة غير موجودة في هذا السيرفر.');
  }
  if (logChannelId && !channels.some(channel => channel.id === logChannelId && [0, 5].includes(channel.type))) {
    throw new Error('قناة السجلات يجب أن تكون قناة نصية موجودة في السيرفر.');
  }
  if (supportRoleId && !roles.some(role => role.id === supportRoleId)) {
    throw new Error('رتبة الدعم المحددة غير موجودة في هذا السيرفر.');
  }

  const customId = ticketConfigId(categoryId, supportRoleId, logChannelId);
  const posted = await discordApi('/channels/' + channelId + '/messages', token, {
    method: 'POST',
    body: {
      content: '🎫 **' + title + '**\n' + description +
        '\n\n**طريقة فتح التذكرة**\n1. اختر نوع الطلب.\n2. اكتب عنوان الطلب والتفاصيل.\n3. ستُنشأ لك قناة خاصة لا يراها إلا أنت وفريق الدعم.',
      components: [{
        type: 1,
        components: [{
          type: 3,
          custom_id: customId,
          placeholder: 'اختر نوع التذكرة...',
          min_values: 1,
          max_values: 1,
          options: [
            { label: 'استفسار عام', value: 'general', description: 'للاستفسارات والأسئلة العامة', emoji: { name: '💬' } },
            { label: 'مشكلة تقنية', value: 'technical', description: 'للمشاكل الفنية والتقنية', emoji: { name: '🛠️' } },
            { label: 'الشراء والفواتير', value: 'billing', description: 'للطلبات والمدفوعات والفواتير', emoji: { name: '🧾' } },
            { label: 'شكوى أو بلاغ', value: 'complaint', description: 'للشكاوى والبلاغات', emoji: { name: '⚠️' } },
            { label: 'طلب آخر', value: 'other', description: 'لأي طلب لا يناسب التصنيفات الأخرى', emoji: { name: '📩' } }
          ]
        }]
      }],
      allowed_mentions: { parse: [] }
    }
  });
  return 'تم نشر لوحة التذاكر الاحترافية.\nرقم الرسالة: ' + posted.id +
    '\nالتصنيفات: 5\n' +
    (categoryId ? 'فئة القنوات: تم ربطها.\n' : 'فئة القنوات: غير محددة.\n') +
    (supportRoleId ? 'رتبة الدعم: تم ربطها.\n' : 'رتبة الدعم: الإدارة فقط.\n') +
    (logChannelId ? 'سجلات المحادثات: مفعلة.' : 'سجلات المحادثات: لم يتم تحديد قناة لها.');
}

function modalField(interaction, customId) {
  for (const row of interaction.data?.components || []) {
    for (const component of row.components || []) {
      if (component.custom_id === customId) return String(component.value || '').trim();
    }
  }
  return '';
}

function ticketModal(categoryId, supportRoleId, logChannelId, type) {
  const customId = 'aq:t:submit:' + (categoryId || '0') + ':' +
    (supportRoleId || '0') + ':' + (logChannelId || '0') + ':' + type;
  if (customId.length > 100) throw new Error('إعدادات نموذج التذكرة أطول من الحد المسموح.');
  return {
    type: 9,
    data: {
      custom_id: customId,
      title: 'فتح تذكرة جديدة',
      components: [
        {
          type: 1,
          components: [{
            type: 4,
            custom_id: 'subject',
            label: 'عنوان الطلب',
            style: 1,
            min_length: 3,
            max_length: 100,
            placeholder: 'اكتب عنواناً مختصراً لطلبك',
            required: true
          }]
        },
        {
          type: 1,
          components: [{
            type: 4,
            custom_id: 'details',
            label: 'اشرح المشكلة أو طلبك بالتفصيل',
            style: 2,
            min_length: 10,
            max_length: 1500,
            placeholder: 'أضف كل المعلومات التي يحتاجها فريق الدعم...',
            required: true
          }]
        }
      ]
    }
  };
}

async function openTicket(interaction, categoryId, supportRoleId, logChannelId, type, subject, details) {
  const guildId = guildIdOf(interaction);
  const userId = ticketActorId(interaction);
  if (!/^\d{17,20}$/.test(userId)) throw new Error('تعذر تحديد حسابك في Discord.');
  const token = botToken();
  const cleanSubject = String(subject || 'طلب دعم').trim().slice(0, 100);
  const cleanDetails = String(details || 'لم تتم إضافة تفاصيل.').trim().slice(0, 1500);
  const category = TICKET_TYPES[type] || TICKET_TYPES.general;
  const channels = await discordApi('/guilds/' + guildId + '/channels', token);
  const active = channels.find(channel => {
    const ticket = parseTicketTopic(channel.topic);
    return channel.type === 0 && ticket && ticket.ownerId === userId && ticket.status === 'open';
  });
  if (active) return 'لديك تذكرة مفتوحة بالفعل: <#' + active.id + '>';

  const memberPermissions = PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES |
    PERM.READ_MESSAGE_HISTORY | 16384n | 32768n;
  const botPermissions = memberPermissions | PERM.MANAGE_CHANNELS;
  const overwrites = [
    { id: guildId, type: 0, allow: '0', deny: String(PERM.VIEW_CHANNEL) },
    { id: userId, type: 1, allow: String(memberPermissions), deny: '0' }
  ];
  if (supportRoleId) {
    overwrites.push({ id: supportRoleId, type: 0, allow: String(memberPermissions), deny: '0' });
  }
  if (interaction.application_id) {
    overwrites.push({ id: String(interaction.application_id), type: 1, allow: String(botPermissions), deny: '0' });
  }

  const name = ('ticket-' + category.prefix + '-' + ticketUserName(interaction)).slice(0, 95);
  const ticket = {
    ownerId: userId,
    supportRoleId: supportRoleId || '',
    logChannelId: logChannelId || '',
    type,
    claimedBy: '',
    status: 'open'
  };
  const body = {
    name,
    type: 0,
    topic: ticketTopic(ticket),
    permission_overwrites: overwrites
  };
  if (categoryId) body.parent_id = categoryId;
  const channel = await discordApi('/guilds/' + guildId + '/channels', token, { method: 'POST', body });

  const welcome = [
    '🎫 **' + category.label + ' | تذكرة جديدة**',
    'مرحباً <@' + userId + '>، تم فتح تذكرتك بنجاح.',
    '',
    '**عنوان الطلب:** ' + cleanSubject,
    '**التفاصيل:**',
    cleanDetails,
    '',
    supportRoleId ? 'فريق الدعم: <@&' + supportRoleId + '>' : 'سيقوم أحد أعضاء الإدارة بمتابعة طلبك.',
    'يمكنك إغلاق التذكرة عند انتهاء طلبك. ويمكن لفريق الدعم استلامها.'
  ].join('\n');

  await discordApi('/channels/' + channel.id + '/messages', token, {
    method: 'POST',
    body: {
      content: welcome,
      components: [{
        type: 1,
        components: [
          { type: 2, style: 3, label: 'استلام التذكرة', emoji: { name: '🙋' }, custom_id: 'aq:t:claim' },
          { type: 2, style: 4, label: 'إغلاق التذكرة', emoji: { name: '🔒' }, custom_id: 'aq:t:close' }
        ]
      }],
      allowed_mentions: { users: [userId], roles: supportRoleId ? [supportRoleId] : [] }
    }
  });
  return 'تم فتح تذكرتك: <#' + channel.id + '>\nالتصنيف: ' + category.label;
}

async function getTicketChannel(channelId, token) {
  const channel = await discordApi('/channels/' + channelId, token);
  const ticket = parseTicketTopic(channel.topic);
  if (!ticket) throw new Error('هذا الأمر يعمل داخل قناة تذكرة أنشأها نظام AQAR فقط.');
  return { channel, ticket };
}

async function fetchTicketTranscript(channelId, token) {
  const messages = [];
  let before = '';
  for (let page = 0; page < 5; page++) {
    const query = '?limit=100' + (before ? '&before=' + encodeURIComponent(before) : '');
    const batch = await discordApi('/channels/' + channelId + '/messages' + query, token);
    if (!Array.isArray(batch) || !batch.length) break;
    messages.push(...batch);
    before = batch[batch.length - 1].id;
    if (batch.length < 100) break;
  }
  messages.sort((a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime());
  const lines = ['AQAR TICKET TRANSCRIPT', 'Channel: ' + channelId, 'Messages exported: ' + messages.length, ''];
  for (const message of messages) {
    const author = message.author?.global_name || message.author?.username || 'Unknown';
    lines.push('[' + String(message.timestamp || '') + '] ' + author + ' (' + String(message.author?.id || '') + '):');
    if (message.content) lines.push(String(message.content));
    for (const attachment of message.attachments || []) lines.push('[Attachment] ' + (attachment.url || attachment.filename || 'file'));
    for (const embed of message.embeds || []) {
      if (embed.title) lines.push('[Embed] ' + embed.title);
      if (embed.description) lines.push(String(embed.description).slice(0, 1000));
    }
    lines.push('');
  }
  return { messages, text: lines.join('\n').slice(0, 900000) };
}

async function uploadTicketTranscript(logChannelId, channel, ticket, transcript, token) {
  if (!logChannelId) return false;
  const category = TICKET_TYPES[ticket.type] || TICKET_TYPES.general;
  const form = new FormData();
  form.set('payload_json', JSON.stringify({
    content: '📁 **أرشيف تذكرة مغلقة**\n' +
      'القناة: #' + channel.name + '\n' +
      'صاحب التذكرة: <@' + ticket.ownerId + '>\n' +
      'التصنيف: ' + category.label + '\n' +
      'عدد الرسائل المصدّرة: ' + transcript.messages.length,
    allowed_mentions: { parse: [] }
  }));
  form.set('files[0]', new Blob([transcript.text], { type: 'text/plain;charset=utf-8' }),
    'ticket-' + channel.id + '-transcript.txt');
  const response = await fetch(DISCORD_API + '/channels/' + logChannelId + '/messages', {
    method: 'POST',
    headers: { Authorization: 'Bot ' + token },
    body: form
  });
  const raw = await response.text();
  if (!response.ok) {
    let data = {};
    try { data = raw ? JSON.parse(raw) : {}; } catch {}
    throw new Error(data.message || 'تعذر رفع ملف المحادثة إلى قناة السجلات.');
  }
  return true;
}

async function closeTicket(channelId, interaction, reason) {
  const token = botToken();
  const { channel, ticket } = await getTicketChannel(channelId, token);
  if (ticket.status === 'closed') throw new Error('هذه التذكرة مغلقة بالفعل.');
  requireTicketManager(interaction, ticket);

  const closeReason = String(reason || 'لم يتم تحديد سبب.').trim().slice(0, 500);
  await discordApi('/channels/' + channelId + '/messages', token, {
    method: 'POST',
    body: {
      content: '🔒 **جاري إغلاق التذكرة**\nبواسطة: <@' + ticketActorId(interaction) + '>\nالسبب: ' + closeReason,
      allowed_mentions: { parse: [] }
    }
  });

  let transcriptNote = '';
  if (ticket.logChannelId) {
    try {
      const transcript = await fetchTicketTranscript(channelId, token);
      await uploadTicketTranscript(ticket.logChannelId, channel, ticket, transcript, token);
      transcriptNote = '\nتم إرسال ملف المحادثة إلى قناة السجلات.';
    } catch (error) {
      transcriptNote = '\nتعذر تصدير ملف المحادثة: ' + String(error?.message || 'خطأ غير معروف').slice(0, 250);
    }
  } else {
    transcriptNote = '\nلم يتم تحديد قناة سجلات، وتم الاحتفاظ بالقناة للقراءة فقط.';
  }

  await discordApi('/channels/' + channelId + '/permissions/' + ticket.ownerId, token, {
    method: 'PUT',
    body: { type: 1, allow: String(PERM.VIEW_CHANNEL | PERM.READ_MESSAGE_HISTORY), deny: String(PERM.SEND_MESSAGES) }
  });
  const closedName = ('closed-' + String(channel.name || 'ticket').replace(/^closed-/, '')).slice(0, 100);
  ticket.status = 'closed';
  await discordApi('/channels/' + channelId, token, {
    method: 'PATCH',
    body: { name: closedName, topic: ticketTopic(ticket, 'closed') }
  });
  return 'تم إغلاق التذكرة وأرشفتها دون حذف المحادثة.' + transcriptNote;
}

async function claimTicket(channelId, interaction) {
  const token = botToken();
  const { channel, ticket } = await getTicketChannel(channelId, token);
  if (ticket.status !== 'open') throw new Error('لا يمكن استلام تذكرة مغلقة.');
  if (!isTicketStaff(interaction, ticket)) throw new Error('استلام التذاكر مخصص لفريق الدعم والإدارة.');
  const userId = ticketActorId(interaction);
  if (ticket.claimedBy && ticket.claimedBy !== userId) {
    throw new Error('تم استلام هذه التذكرة مسبقاً بواسطة <@' + ticket.claimedBy + '>.');
  }
  if (ticket.claimedBy === userId) return 'هذه التذكرة مسجلة باسمك بالفعل.';
  ticket.claimedBy = userId;
  await discordApi('/channels/' + channelId, token, {
    method: 'PATCH',
    body: { topic: ticketTopic(ticket) }
  });
  await discordApi('/channels/' + channelId + '/messages', token, {
    method: 'POST',
    body: {
      content: '🙋 تم استلام التذكرة بواسطة <@' + userId + '>.',
      allowed_mentions: { parse: [] }
    }
  });
  return 'تم استلام التذكرة بنجاح.';
}

async function reopenTicket(channelId, interaction) {
  const token = botToken();
  const { channel, ticket } = await getTicketChannel(channelId, token);
  if (ticket.status !== 'closed') throw new Error('هذه التذكرة مفتوحة بالفعل.');
  requireTicketManager(interaction, ticket);
  await discordApi('/channels/' + channelId + '/permissions/' + ticket.ownerId, token, {
    method: 'PUT',
    body: { type: 1, allow: String(PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES | PERM.READ_MESSAGE_HISTORY), deny: '0' }
  });
  ticket.status = 'open';
  await discordApi('/channels/' + channelId, token, {
    method: 'PATCH',
    body: {
      name: String(channel.name || '').replace(/^closed-/, '').slice(0, 100),
      topic: ticketTopic(ticket, 'open')
    }
  });
  await discordApi('/channels/' + channelId + '/messages', token, {
    method: 'POST',
    body: { content: '🔓 تمت إعادة فتح التذكرة بواسطة <@' + ticketActorId(interaction) + '>.', allowed_mentions: { parse: [] } }
  });
  return 'تمت إعادة فتح التذكرة.';
}

async function changeTicketMember(channelId, targetUserId, interaction, add) {
  if (!/^\d{17,20}$/.test(String(targetUserId || ''))) throw new Error('اختر عضواً صحيحاً.');
  const token = botToken();
  const { ticket } = await getTicketChannel(channelId, token);
  if (ticket.status !== 'open') throw new Error('لا يمكن تعديل أعضاء تذكرة مغلقة.');
  requireTicketManager(interaction, ticket);
  if (!add && String(targetUserId) === ticket.ownerId) throw new Error('لا يمكن إزالة صاحب التذكرة.');
  if (add && String(targetUserId) === ticket.ownerId) throw new Error('هذا العضو هو صاحب التذكرة بالفعل.');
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

async function handleTicketModalSubmit(interaction, res) {
  const customId = String(interaction.data?.custom_id || '');
  const match = customId.match(/^aq:t:submit:(\d{17,20}|0):(\d{17,20}|0):(\d{17,20}|0):(general|technical|billing|complaint|other)$/);
  if (!match) return res.status(200).json({ type: 4, data: { content: 'نموذج التذكرة غير معروف أو انتهت صلاحيته.', flags: 64 } });
  const subject = modalField(interaction, 'subject');
  const details = modalField(interaction, 'details');
  if (subject.length < 3 || details.length < 10) {
    return res.status(200).json({ type: 4, data: { content: 'اكتب عنواناً من 3 أحرف وتفاصيل من 10 أحرف على الأقل.', flags: 64 } });
  }

  const categoryId = match[1] === '0' ? '' : match[1];
  const supportRoleId = match[2] === '0' ? '' : match[2];
  const logChannelId = match[3] === '0' ? '' : match[3];
  res.status(200).json({ type: 5, data: { flags: 64 } });
  try {
    const result = await openTicket(interaction, categoryId, supportRoleId, logChannelId, match[4], subject, details);
    await followup(process.env.DISCORD_APPLICATION_ID || interaction.application_id, interaction.token, result);
  } catch (error) {
    try {
      await followup(process.env.DISCORD_APPLICATION_ID || interaction.application_id, interaction.token,
        'تعذر فتح التذكرة: ' + String(error?.message || 'خطأ غير معروف').slice(0, 900));
    } catch (followupError) {
      console.error('Ticket modal follow-up failed:', followupError?.message || followupError);
    }
  }
}

async function handleTicketComponent(interaction, res) {
  const customId = String(interaction.data?.custom_id || '');
  const applicationId = process.env.DISCORD_APPLICATION_ID || interaction.application_id;
  const selectMatch = customId.match(/^aq:t:select:(\d{17,20}|0):(\d{17,20}|0):(\d{17,20}|0)$/);
  if (selectMatch) {
    const type = String(interaction.data?.values?.[0] || '');
    if (!TICKET_TYPES[type]) {
      return res.status(200).json({ type: 4, data: { content: 'اختر تصنيفاً صحيحاً للتذكرة.', flags: 64 } });
    }
    return res.status(200).json(ticketModal(
      selectMatch[1] === '0' ? '' : selectMatch[1],
      selectMatch[2] === '0' ? '' : selectMatch[2],
      selectMatch[3] === '0' ? '' : selectMatch[3],
      type
    ));
  }

  const legacyOpen = customId.match(/^aq:t:open:(\d{17,20}|0):(\d{17,20}|0)$/);
  const isClose = customId === 'aq:t:close';
  const isClaim = customId === 'aq:t:claim';
  if (!legacyOpen && !isClose && !isClaim) {
    return res.status(200).json({ type: 4, data: { content: 'زر التذكرة غير معروف أو انتهت صلاحيته.', flags: 64 } });
  }

  res.status(200).json({ type: 5, data: { flags: 64 } });
  try {
    let result;
    if (legacyOpen) {
      result = await openTicket(interaction,
        legacyOpen[1] === '0' ? '' : legacyOpen[1],
        legacyOpen[2] === '0' ? '' : legacyOpen[2],
        '', 'general', 'طلب دعم', 'تم فتح التذكرة من اللوحة القديمة.');
    } else if (isClaim) {
      result = await claimTicket(String(interaction.channel_id || ''), interaction);
    } else {
      result = await closeTicket(String(interaction.channel_id || ''), interaction, '');
    }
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
    },
    {
      type: 'function',
      function: {
        name: 'add_role_to_member',
        description: 'إضافة رتبة موجودة إلى عضو محدد عند طلب المستخدم ذلك بوضوح.',
        parameters: {
          type: 'object',
          properties: {
            user_id: { type: 'string', description: 'معرّف عضو Discord' },
            role_name_or_id: { type: 'string', description: 'اسم الرتبة أو معرّفها' }
          },
          required: ['user_id', 'role_name_or_id'],
          additionalProperties: false
        }
      }
    },
    {
      type: 'function',
      function: {
        name: 'remove_role_from_member',
        description: 'إزالة رتبة موجودة من عضو محدد عند طلب المستخدم ذلك بوضوح.',
        parameters: {
          type: 'object',
          properties: {
            user_id: { type: 'string', description: 'معرّف عضو Discord' },
            role_name_or_id: { type: 'string', description: 'اسم الرتبة أو معرّفها' }
          },
          required: ['user_id', 'role_name_or_id'],
          additionalProperties: false
        }
      }
    },
    {
      type: 'function',
      function: {
        name: 'change_member_nickname',
        description: 'تغيير لقب عضو أو إعادة اسمه الأصلي إذا كان nickname فارغاً.',
        parameters: {
          type: 'object',
          properties: {
            user_id: { type: 'string', description: 'معرّف عضو Discord' },
            nickname: { type: 'string', description: 'اللقب الجديد أو نص فارغ لإعادة الاسم الأصلي' }
          },
          required: ['user_id', 'nickname'],
          additionalProperties: false
        }
      }
    },
    {
      type: 'function',
      function: {
        name: 'rename_server',
        description: 'تغيير اسم السيرفر الحالي.',
        parameters: {
          type: 'object',
          properties: { name: { type: 'string', description: 'اسم السيرفر الجديد' } },
          required: ['name'],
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
            content: 'أنت مدير مساعد لسيرفر Discord. افهم طلب المستخدم بلغته. نفذ الإجراء الواضح فقط إذا كانت له أداة مناسبة، واستخدم أداة واحدة فقط في الطلب الواحد. لا تقل إنك نفذت شيئاً قبل نجاح الأداة. لا تحظر أو تطرد أو تعطي مهلة أو تحذف قنوات أو رسائل أو رتب من خلال المساعد؛ وجّه المستخدم إلى الأمر الإداري الصريح لهذه الإجراءات. يمكنك إنشاء القنوات والرتب الآمنة، ونشر الإعلانات والتصويت، وضبط القناة، وإدارة رتب الأعضاء وألقابهم وتغيير اسم السيرفر إذا كانت صلاحيات المنفذ والبوت تسمح. لا تخمن معرف عضو أو رتبة، واطلب المعرف أو استخدام الأمر المباشر عند نقصه. لا تخترع بيانات أو نتائج. أجب بالعربية عند استخدام العربية.'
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
    case 'add_role_to_member':
      return changeMemberRole(guildId, String(args.user_id || ''), String(args.role_name_or_id || ''), token, interaction, true);
    case 'remove_role_from_member':
      return changeMemberRole(guildId, String(args.user_id || ''), String(args.role_name_or_id || ''), token, interaction, false);
    case 'change_member_nickname':
      return changeMemberNickname(guildId, String(args.user_id || ''), String(args.nickname ?? ''), token, interaction);
    case 'rename_server':
      return renameServer(guildId, String(args.name || ''), token, interaction);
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

function warningPath(guildId, userId) {
  return 'aq-warnings/' + guildId + '/' + userId + '.json';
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


function doNormalizeName(value) {
  return String(value || '').trim().toLowerCase().replace(/\s+/g, '-')
    .replace(/[^a-z0-9\u0600-\u06ff_-]/g, '-').replace(/-+/g, '-')
    .replace(/^-|-$/g, '').slice(0, 90) || 'new-room';
}
function doBotPermissions() {
  return PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES | PERM.READ_MESSAGE_HISTORY;
}
async function ensureDoBotAccess(channelId, botId, token) {
  await discordApi('/channels/' + channelId + '/permissions/' + botId, token, {
    method: 'PUT', body: { type: 1, allow: String(doBotPermissions()), deny: '0' }
  });
}
async function createDoRole(guildId, action, token, roles, interaction) {
  requireActor(interaction, PERM.MANAGE_ROLES, 'إنشاء الرتب يحتاج صلاحية Manage Roles.');
  requireBot(interaction, PERM.MANAGE_ROLES, 'البوت يحتاج Manage Roles لإنشاء الرتب.');
  const name = String(action.name || '').trim().slice(0, 90);
  if (name.length < 2) throw new Error('اسم الرتبة قصير جداً.');
  const found = roles.find(role => doNormalizeName(role.name) === doNormalizeName(name) && !role.managed);
  if (found) return found;
  const profiles = {
    member: 0n, vip: 0n, support: PERM.MANAGE_MESSAGES,
    moderator: PERM.MANAGE_MESSAGES | PERM.MODERATE_MEMBERS
  };
  const profile = String(action.profile || 'member').toLowerCase();
  if (!Object.prototype.hasOwnProperty.call(profiles, profile)) {
    throw new Error('نوع الرتبة غير مسموح. استخدم member أو vip أو support أو moderator.');
  }
  const color = Number.isInteger(Number(action.color)) ? Math.max(0, Math.min(0xFFFFFF, Number(action.color))) : 0x5865F2;
  const role = await discordApi('/guilds/' + guildId + '/roles', token, {
    method: 'POST',
    body: {
      name, permissions: String(profiles[profile]), color,
      hoist: profile === 'support' || profile === 'moderator',
      mentionable: profile === 'member' || profile === 'vip'
    }
  });
  roles.push(role);
  return role;
}
async function createDoCategory(guildId, action, staffRoleId, botId, token, channels) {
  const name = doNormalizeName(action.name);
  const isStaff = action.visibility === 'staff';
  if (isStaff && !staffRoleId) throw new Error('القسم الخاص يحتاج رتبة فريق دعم موجودة.');
  let category = channels.find(c => c.type === 4 && doNormalizeName(c.name) === name);
  if (!category) {
    const overwrites = [{ id: botId, type: 1, allow: String(doBotPermissions()), deny: '0' }];
    if (isStaff) {
      overwrites.unshift({ id: guildId, type: 0, allow: '0', deny: String(PERM.VIEW_CHANNEL) });
      overwrites.splice(1, 0, {
        id: staffRoleId, type: 0,
        allow: String(PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES | PERM.READ_MESSAGE_HISTORY), deny: '0'
      });
    }
    category = await discordApi('/guilds/' + guildId + '/channels', token, {
      method: 'POST', body: { name, type: 4, permission_overwrites: overwrites }
    });
    channels.push(category);
  } else {
    await ensureDoBotAccess(category.id, botId, token);
    if (isStaff) {
      await discordApi('/channels/' + category.id + '/permissions/' + guildId, token, {
        method: 'PUT', body: { type: 0, allow: '0', deny: String(PERM.VIEW_CHANNEL) }
      });
      await discordApi('/channels/' + category.id + '/permissions/' + staffRoleId, token, {
        method: 'PUT',
        body: { type: 0, allow: String(PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES | PERM.READ_MESSAGE_HISTORY), deny: '0' }
      });
    }
  }
  return category;
}
async function postDoStarterMessage(channelId, title, purpose, starter, token) {
  const old = await discordApi('/channels/' + channelId + '/messages?limit=1', token);
  if (Array.isArray(old) && old.length) return false;
  const description = [String(purpose || '').trim(), String(starter || '').trim()]
    .filter(Boolean).join('\n\n').slice(0, 3900) ||
    'هذا الروم مخصص لمشاركة المحتوى المناسب لهذا القسم. ابدأ رسالتك هنا والتزم بقوانين السيرفر واحترام الأعضاء.';
  let msg;
  try {
    msg = await discordApi('/channels/' + channelId + '/messages', token, {
      method: 'POST',
      body: {
        embeds: [{
          title: String(title || 'دليل الروم').slice(0, 250),
          description, color: 0x5865F2,
          footer: { text: 'AQAR • نظام تنظيم السيرفر' }
        }],
        allowed_mentions: { parse: [] }
      }
    });
  } catch {
    msg = await discordApi('/channels/' + channelId + '/messages', token, {
      method: 'POST',
      body: { content: '**' + String(title || 'دليل الروم').slice(0, 180) + '**\n' + description.slice(0, 1800), allowed_mentions: { parse: [] } }
    });
  }
  try { await discordApi('/channels/' + channelId + '/pins/' + msg.id, token, { method: 'PUT' }); }
  catch (error) { console.warn('AQAR starter post could not be pinned:', error?.message || error); }
  return true;
}
async function postDoForumStarter(channel, action, token) {
  const current = await discordApi('/channels/' + channel.id, token);
  if (current.last_message_id) return false;
  const active = await discordApi('/channels/' + channel.id + '/threads/active', token).catch(() => ({ threads: [] }));
  if (Array.isArray(active.threads) && active.threads.length) return false;

  const title = String(action.title || action.name || 'ابدأ هنا').trim().slice(0, 100) || 'ابدأ هنا';
  const description = [
    String(action.purpose || action.topic || '').trim(),
    String(action.starter_message || '').trim()
  ].filter(Boolean).join('\n\n').slice(0, 3900) ||
    'هذا أول منشور في المنتدى. اكتب موضوعك بعنوان واضح، واشرح التفاصيل وأضف الصور أو الروابط المناسبة.';
  const embed = {
    title: String(action.title || 'دليل المنتدى').slice(0, 250),
    description,
    color: 0x5865F2,
    footer: { text: 'AQAR • منتدى المجتمع' }
  };
  try {
    await discordApi('/channels/' + channel.id + '/threads', token, {
      method: 'POST',
      body: {
        name: title,
        auto_archive_duration: 1440,
        message: { embeds: [embed], allowed_mentions: { parse: [] } }
      }
    });
  } catch {
    await discordApi('/channels/' + channel.id + '/threads', token, {
      method: 'POST',
      body: {
        name: title,
        auto_archive_duration: 1440,
        message: { content: '**' + title + '**\n' + description.slice(0, 1800), allowed_mentions: { parse: [] } }
      }
    });
  }
  return true;
}

async function createDoChannel(guildId, action, categoryId, botId, token, channels, interaction) {
  requireBot(interaction, PERM.MANAGE_CHANNELS | PERM.MANAGE_ROLES,
    'البوت يحتاج Manage Channels وManage Roles حتى ينشئ القنوات ويضمن وصوله لها.');
  const name = doNormalizeName(action.name);
  let kind = String(action.channel_type || 'text').toLowerCase();
  if (!['text', 'voice', 'announcement', 'forum', 'stage'].includes(kind)) kind = 'text';
  const type = kind === 'voice' ? 2 : kind === 'stage' ? 13 : kind === 'forum' ? 15 : kind === 'announcement' ? 5 : 0;
  const sameLocation = c => doNormalizeName(c.name) === name &&
    String(c.parent_id || '') === String(categoryId || '');
  let channel = channels.find(c => c.type === type && sameLocation(c));
  if (!channel && ['forum', 'announcement'].includes(kind)) {
    channel = channels.find(c => c.type === 0 && sameLocation(c));
    if (channel) kind = 'text';
  }
  let created = false;
  if (!channel) {
    const body = {
      name, type, ...(categoryId ? { parent_id: categoryId } : {}),
      ...(!categoryId ? { permission_overwrites: [{
        id: botId, type: 1, allow: String(doBotPermissions()), deny: '0'
      }] } : {})
    };
    if (type !== 2) body.topic = String(action.topic || action.purpose || '').slice(0, 1024);
    try { channel = await discordApi('/guilds/' + guildId + '/channels', token, { method: 'POST', body }); }
    catch (error) {
      if (![5, 15].includes(type)) throw error;
      body.type = 0;
      channel = await discordApi('/guilds/' + guildId + '/channels', token, { method: 'POST', body });
      kind = 'text';
    }
    channels.push(channel);
    created = true;
  }
  await ensureDoBotAccess(channel.id, botId, token);
  if (kind === 'forum') {
    const posted = await postDoForumStarter(channel, action, token);
    return { channel, created, posted, companion: null };
  }
  if (!['voice', 'stage'].includes(kind)) {
    const posted = await postDoStarterMessage(
      channel.id, action.title || action.name, action.purpose || action.topic,
      action.starter_message, token
    );
    return { channel, created, posted, companion: null };
  }
  const companionName = doNormalizeName(name + '-chat');
  let companion = channels.find(c => [0, 5].includes(c.type) &&
    doNormalizeName(c.name) === companionName && String(c.parent_id || '') === String(categoryId || ''));
  let companionCreated = false;
  if (!companion) {
    companion = await discordApi('/guilds/' + guildId + '/channels', token, {
      method: 'POST',
      body: {
        name: companionName, type: 0, ...(categoryId ? { parent_id: categoryId } : {}),
        topic: 'دردشة نصية مرتبطة بغرفة الصوت ' + name,
        ...(!categoryId ? { permission_overwrites: [{
          id: botId, type: 1, allow: String(doBotPermissions()), deny: '0'
        }] } : {})
      }
    });
    channels.push(companion);
    companionCreated = true;
  }
  await ensureDoBotAccess(companion.id, botId, token);
  const posted = await postDoStarterMessage(
    companion.id, 'دردشة ' + name,
    'هذه القناة النصية مرتبطة بغرفة الصوت ' + name + '. استخدمها للروابط والتنسيق والكتابة أثناء اللعب.',
    action.starter_message || action.purpose, token
  );
  return { channel, created, posted: false, companion: { channel: companion, created: companionCreated, posted } };
}
async function createDoTicketPanel(guildId, action, maps, interaction) {
  const channel = maps.channels.get(doNormalizeName(action.channel_name));
  if (!channel) throw new Error('قناة التذاكر غير موجودة: ' + String(action.channel_name || ''));
  const options = [
    { name: 'title', value: String(action.title || 'مركز الدعم').slice(0, 90) },
    { name: 'description', value: String(action.description || 'اختر نوع طلبك لفتح قناة دعم خاصة.').slice(0, 900) }
  ];
  const category = action.category_name ? maps.categories.get(doNormalizeName(action.category_name)) : null;
  const role = action.support_role_name ? maps.roles.get(doNormalizeName(action.support_role_name)) : null;
  const logs = action.logs_channel_name ? maps.channels.get(doNormalizeName(action.logs_channel_name)) : null;
  if (category) options.push({ name: 'category', value: category.id });
  if (role) options.push({ name: 'support_role', value: role.id });
  if (logs) options.push({ name: 'logs_channel', value: logs.id });
  const proxy = { ...interaction, data: { ...interaction.data, name: 'ticket-panel', options } };
  return createTicketPanel(guildId, channel.id, proxy);
}
async function generateAndSetDoIcon(guildId, prompt, token, interaction) {
  requireActor(interaction, PERM.MANAGE_GUILD, 'تحتاج Manage Server لتغيير صورة السيرفر.');
  requireBot(interaction, PERM.MANAGE_GUILD, 'البوت يحتاج Manage Server لتغيير صورة السيرفر.');
  const key = String(process.env.OPENAI_API_KEY || '').trim();
  if (!key) throw new Error('مفتاح OpenAI غير مضبوط لتوليد الصورة.');
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 110000);
  try {
    const response = await fetch('https://api.openai.com/v1/images/generations', {
      method: 'POST', signal: controller.signal,
      headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: 'gpt-image-2.6-flare',
        prompt: String(prompt || 'Premium modern Discord server icon, centered emblem, square composition, no lettering.').slice(0, 3000),
        size: '1024x1024', quality: 'medium', output_format: 'jpeg',
        output_compression: 88, n: 1
      })
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error?.message || 'تعذر توليد الصورة.');
    const image = data.data?.[0]?.b64_json;
    if (!image || image.length > 12000000) throw new Error('الصورة المولدة غير مناسبة لأيقونة Discord.');
    await discordApi('/guilds/' + guildId, token, {
      method: 'PATCH', body: { icon: 'data:image/jpeg;base64,' + image }
    });
    return 'تم إنشاء أيقونة مخصصة وتطبيقها على السيرفر بنجاح.';
  } catch (error) {
    if (controller.signal.aborted) throw new Error('انتهت مهلة توليد صورة السيرفر. بقية التنفيذ اكتملت.');
    throw error;
  } finally { clearTimeout(timer); }
}
async function requestDoPlan(prompt, guild, channels, roles, key) {
  const system = [
    'أنت مخطط إداري لسيرفر Discord. أعد JSON فقط.',
    'نفذ الطلب داخل السيرفر الحالي، ولا تدّع إنشاء خادم Discord جديد.',
    'الهيكل: {"summary":"...","server_name":null,"server_description":null,"welcome_channel_name":null,"icon_prompt":null,"actions":[...]}',
    'الإجراءات: create_role {type,name,color,profile}; create_category {type,name,visibility,staff_role_name}; create_channel {type,name,channel_type,category_name,topic,purpose,title,starter_message}; send_message {type,channel_name,title,content}; create_ticket_panel {type,channel_name,title,description,category_name,support_role_name,logs_channel_name}.',
    'channel_type: text أو voice أو stage أو announcement أو forum. profile: member أو vip أو support أو moderator.',
    'لا تستخدم إجراء غير مدرج. لا تحذف شيئاً ولا تحظر أو تطرد أو تمنح Administrator.',
    'عند طلب بناء سيرفر كامل، أنشئ 3-6 أقسام و8-22 قناة نصية مناسبة للفكرة.',
    'كل قناة نصية تحتاج topic وpurpose وtitle ورسالة افتتاحية starter_message مفيدة بالعربية، لا تتركها فارغة.',
    'كل غرفة voice أو stage تنشأ معها تلقائياً غرفة دردشة نصية مرافقه برسالة افتتاحية. كل منتدى ينشأ معه منشور افتتاحي داخل المنتدى.',
    'يمكن جعل قسم الإدارة visibility=staff واربطه برتبة أنشأتها بنفس الخطة.',
    'إذا احتاج السيرفر دعماً، أنشئ قناة تذاكر وأضف create_ticket_panel لتعمل التذاكر فعلياً.',
    'في طلب بناء سيرفر أنشئ icon_prompt لصورة مربعة احترافية بلا نصوص صغيرة أو شعارات معروفة، وحدد welcome_channel_name باسم قناة الترحيب إذا أنشأتها.',
    'لا تغيّر server_name إلا إذا طلب المستخدم ذلك. اترك server_name وserver_description null بخلاف ذلك.',
    'المنتدى يحتاج تفعيل Community في Discord؛ إذا رفضه Discord يستبدل بروم نصي. لا تستخدم Media لأنها ما زالت تجريبية.',
    'لا تتجاوز 40 إجراء ولا تنشئ قنوات مكررة.'
  ].join('\n');
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 45000);
  try {
    const response = await fetch('https://api.openai.com/v1/chat/completions', {
      method: 'POST', signal: controller.signal,
      headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: 'gpt-4o-mini', response_format: { type: 'json_object' },
        messages: [
          { role: 'system', content: system },
          { role: 'user', content: JSON.stringify({
            request: prompt,
            current_server: {
              name: guild.name, id: guild.id,
              channels: channels.slice(0, 100).map(c => ({ name: c.name, type: c.type, parent_id: c.parent_id || null })),
              roles: roles.slice(0, 60).map(r => ({ name: r.name, managed: Boolean(r.managed) }))
            }
          }) }
        ],
        max_tokens: 6500, temperature: 0.15
      })
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error?.message || 'تعذر إعداد خطة التنفيذ.');
    const plan = JSON.parse(data.choices?.[0]?.message?.content || '');
    if (!plan || !Array.isArray(plan.actions)) throw new Error('خطة التنفيذ غير صالحة.');
    if (plan.actions.length > 40) throw new Error('الخطة كبيرة جداً. قسّم الطلب إلى مرحلتين.');
    return plan;
  } catch (error) {
    if (controller.signal.aborted) throw new Error('تأخر تجهيز خطة /do. جرّب طلباً أقصر.');
    if (error instanceof SyntaxError) throw new Error('وصلت خطة غير مفهومة. أعد صياغة طلبك.');
    throw error;
  } finally { clearTimeout(timer); }
}
async function doManager(prompt, context) {
  const task = String(prompt || '').trim();
  if (task.length < 3 || task.length > 1500) throw new Error('اكتب طلباً من 3 إلى 1500 حرف.');
  requireActor(context.interaction, PERM.MANAGE_CHANNELS, 'أمر /do مخصص لمن لديه Manage Channels.');
  requireBot(context.interaction,
    PERM.MANAGE_CHANNELS | PERM.MANAGE_ROLES | PERM.VIEW_CHANNEL | PERM.SEND_MESSAGES,
    'البوت يحتاج Manage Channels وManage Roles وView Channel وSend Messages.');
  const key = String(process.env.OPENAI_API_KEY || '').trim();
  if (!key) throw new Error('مفتاح OPENAI_API_KEY غير مضبوط.');
  const { guildId, token, interaction } = context;
  const [guild, channels, roles, botUser] = await Promise.all([
    discordApi('/guilds/' + guildId + '?with_counts=true', token),
    discordApi('/guilds/' + guildId + '/channels', token),
    discordApi('/guilds/' + guildId + '/roles', token),
    discordApi('/users/@me', token)
  ]);
  if (!botUser?.id) throw new Error('تعذر تحديد هوية البوت.');
  const plan = await requestDoPlan(task, guild, channels, roles, key);
  const maps = { categories: new Map(), channels: new Map(), roles: new Map() };
  for (const role of roles) maps.roles.set(doNormalizeName(role.name), role);
  for (const channel of channels) {
    if (channel.type === 4) maps.categories.set(doNormalizeName(channel.name), channel);
    else if ([0, 5, 2].includes(channel.type)) maps.channels.set(doNormalizeName(channel.name), channel);
  }
  const counts = { categories: 0, channels: 0, roles: 0, posts: 0, tickets: 0, icons: 0, reused: 0, welcome: 0 };
  const problems = [];
  for (const a of plan.actions.filter(x => x?.type === 'create_role')) {
    try {
      const role = await createDoRole(guildId, a, token, roles, interaction);
      maps.roles.set(doNormalizeName(role.name), role); counts.roles++;
    } catch (e) { problems.push('رتبة ' + (a.name || '') + ': ' + String(e.message || e).slice(0, 130)); }
  }
  for (const a of plan.actions.filter(x => x?.type === 'create_category')) {
    try {
      const staff = a.staff_role_name ? maps.roles.get(doNormalizeName(a.staff_role_name)) ||
        roles.find(r => doNormalizeName(r.name) === doNormalizeName(a.staff_role_name)) : null;
      const cat = await createDoCategory(guildId, a, staff?.id || '', botUser.id, token, channels);
      maps.categories.set(doNormalizeName(cat.name), cat); counts.categories++;
    } catch (e) { problems.push('قسم ' + (a.name || '') + ': ' + String(e.message || e).slice(0, 130)); }
  }
  for (const a of plan.actions.filter(x => x?.type === 'create_channel')) {
    try {
      const cat = a.category_name ? maps.categories.get(doNormalizeName(a.category_name)) ||
        channels.find(c => c.type === 4 && doNormalizeName(c.name) === doNormalizeName(a.category_name)) : null;
      if (a.category_name && !cat) throw new Error('القسم غير موجود: ' + a.category_name);
      const result = await createDoChannel(guildId, a, cat?.id || '', botUser.id, token, channels, interaction);
      maps.channels.set(doNormalizeName(result.channel.name), result.channel);
      if (result.created) counts.channels++; else counts.reused++;
      if (result.posted) counts.posts++;
      if (result.companion) {
        maps.channels.set(doNormalizeName(result.companion.channel.name), result.companion.channel);
        if (result.companion.created) counts.channels++;
        if (result.companion.posted) counts.posts++;
      }
    } catch (e) { problems.push('قناة ' + (a.name || '') + ': ' + String(e.message || e).slice(0, 130)); }
  }
  for (const a of plan.actions.filter(x => x?.type === 'send_message')) {
    try {
      const ch = maps.channels.get(doNormalizeName(a.channel_name)) ||
        channels.find(c => [0, 5].includes(c.type) && doNormalizeName(c.name) === doNormalizeName(a.channel_name));
      if (!ch) throw new Error('القناة غير موجودة: ' + (a.channel_name || ''));
      let message;
      try {
        message = await discordApi('/channels/' + ch.id + '/messages', token, {
          method: 'POST',
          body: {
            embeds: [{
              title: String(a.title || 'رسالة إدارية').slice(0, 250),
              description: String(a.content || '').slice(0, 3900),
              color: 0x5865F2, footer: { text: 'AQAR • إدارة السيرفر' }
            }],
            allowed_mentions: { parse: [] }
          }
        });
      } catch {
        message = await discordApi('/channels/' + ch.id + '/messages', token, {
          method: 'POST',
          body: {
            content: '**' + String(a.title || 'رسالة إدارية').slice(0, 160) + '**\n' +
              String(a.content || '').slice(0, 1800),
            allowed_mentions: { parse: [] }
          }
        });
      }
      try { await discordApi('/channels/' + ch.id + '/pins/' + message.id, token, { method: 'PUT' }); } catch {}
      counts.posts++;
    } catch (e) { problems.push('رسالة ' + (a.channel_name || '') + ': ' + String(e.message || e).slice(0, 130)); }
  }
  for (const a of plan.actions.filter(x => x?.type === 'create_ticket_panel')) {
    try { await createDoTicketPanel(guildId, a, maps, interaction); counts.tickets++; }
    catch (e) { problems.push('لوحة التذاكر: ' + String(e.message || e).slice(0, 130)); }
  }
  if (plan.server_name) {
    try { await renameServer(guildId, String(plan.server_name), token, interaction); }
    catch (e) { problems.push('اسم السيرفر: ' + String(e.message || e).slice(0, 130)); }
  }
  if (plan.server_description) {
    try {
      requireActor(interaction, PERM.MANAGE_GUILD, 'تغيير وصف السيرفر يحتاج Manage Server.');
      requireBot(interaction, PERM.MANAGE_GUILD, 'البوت يحتاج Manage Server لتغيير الوصف.');
      await discordApi('/guilds/' + guildId, token, {
        method: 'PATCH', body: { description: String(plan.server_description).slice(0, 120) }
      });
    } catch (e) { problems.push('وصف السيرفر: ' + String(e.message || e).slice(0, 130)); }
  }
  if (plan.welcome_channel_name) {
    try {
      const welcome = maps.channels.get(doNormalizeName(plan.welcome_channel_name)) ||
        channels.find(c => [0, 5].includes(c.type) && doNormalizeName(c.name) === doNormalizeName(plan.welcome_channel_name));
      if (!welcome || ![0, 5].includes(welcome.type)) throw new Error('قناة الترحيب غير موجودة أو ليست نصية.');
      requireActor(interaction, PERM.MANAGE_GUILD, 'ربط قناة الترحيب يحتاج Manage Server.');
      requireBot(interaction, PERM.MANAGE_GUILD, 'البوت يحتاج Manage Server لربط قناة الترحيب.');
      await discordApi('/guilds/' + guildId, token, {
        method: 'PATCH', body: { system_channel_id: welcome.id, system_channel_flags: 0 }
      });
      counts.welcome++;
    } catch (e) { problems.push('قناة الترحيب: ' + String(e.message || e).slice(0, 130)); }
  }
  if (plan.icon_prompt) {
    try { await generateAndSetDoIcon(guildId, plan.icon_prompt, token, interaction); counts.icons++; }
    catch (e) { problems.push('صورة السيرفر: ' + String(e.message || e).slice(0, 190)); }
  }
  return [
    'نتيجة تنفيذ /do داخل السيرفر الحالي:',
    String(plan.summary || '').slice(0, 280),
    'الأقسام: ' + counts.categories + ' | القنوات الجديدة: ' + counts.channels +
      ' | الرتب: ' + counts.roles + ' | الرسائل التعريفية: ' + counts.posts +
      ' | لوحات التذاكر: ' + counts.tickets + ' | الترحيب: ' + counts.welcome + ' | الصور: ' + counts.icons,
    counts.reused ? 'قنوات موجودة أُعيد استخدامها: ' + counts.reused : '',
    problems.length ? 'ملاحظات:\n' + problems.slice(0, 6).join('\n') : 'اكتملت الإجراءات التي أنتجتها الخطة.'
  ].filter(Boolean).join('\n\n').slice(0, 1850);
}

async function runLocalCommand(interaction, commandName) {
  const token = botToken();
  const guildId = guildIdOf(interaction);
  const channelId = String(interaction.channel_id || '');
  if (!/^\d{17,20}$/.test(channelId)) throw new Error('تعذر تحديد القناة الحالية.');

  switch (commandName) {
    case 'dashboard':
      return [
        '**لوحة تحكم عقار الرياض**',
        'افتح لوحة التحكم من الرابط:',
        'https://discord-ai-manager-ar.vercel.app/admin.html',
        '',
        'سجّل الدخول بحساب Discord نفسه الذي تستخدمه هنا، ثم اختر السيرفر الذي تملك صلاحية إدارته.'
      ].join('\n');
    case 'help':
      return [
        '**أوامر AQAR Discord**',
        '/dashboard فتح لوحة تحكم عقار الرياض برابط خاص',
        '/server-info معلومات السيرفر',
        '/server-icon prompt توليد أيقونة مخصصة للسيرفر بالذكاء الاصطناعي (Manage Server)',
        '/welcome-channel channel تحديد قناة الترحيب الرسمية في Discord (Manage Server)',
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
        '/ban user reason delete_days حظر عضو مع خيار حذف رسائل حتى 7 أيام (Ban Members)',
        '/unban user_id reason فك حظر عضو باستخدام معرّفه (Ban Members)',
        '/warn user reason تسجيل تحذير محفوظ وإرسال نسخة خاصة (Moderate Members)',
        '/warnings user عرض آخر تحذيرات عضو (Moderate Members)',
        '/role-add user role إعطاء عضو رتبة (Manage Roles)',
        '/role-remove user role سحب رتبة من عضو (Manage Roles)',
        '/nickname user nickname تغيير لقب عضو أو إعادة اسمه الأصلي (Manage Nicknames)',
        '/server-rename name تغيير اسم السيرفر (Manage Server)',
        '/ask question اسأل المساعد أو اطلب منه تنفيذ إجراء مدعوم داخل السيرفر',
        '/do task اكتب طلبك بالعربية: أنشئ سيرفراً منظماً، قنوات مليئة برسائل، رتباً، تذاكر وصورة.',
        '/do-help شرح أمر /do وأنواع الرومات وأمثلة جاهزة',
        '/admin task اسم المساعد الإداري القديم',
        '/questionnaire title questions إنشاء استبيان تفاعلي مثل شاشة الصورة',
        '/questionnaire-create title questions الاسم القديم للاستبيان',
        '/questionnaire-results id عرض نتائج الاستبيان (إدارة السيرفر)',
        '/ticket-panel title description category support_role إنشاء لوحة تذاكر بأزرار وقنوات خاصة',
        '/ticket-close reason إغلاق وأرشفة التذكرة وتصدير المحادثة',
        '/ticket-claim استلام التذكرة لفريق الدعم',
        '/ticket-reopen إعادة فتح تذكرة مؤرشفة',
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
    case 'server-icon':
      return generateAndSetDoIcon(guildId, String(option(interaction, 'prompt', '')), token, interaction);
    case 'welcome-channel':
      return setWelcomeChannel(guildId, String(option(interaction, 'channel', '')), token, interaction);
    case 'member-info':
      return memberInfo(guildId, String(option(interaction, 'user', '')), token);
    case 'channel-create':
      return createTextChannel(guildId, String(option(interaction, 'name', '')), String(option(interaction, 'topic', '')), token, interaction);
    case 'role-create':
      return createSafeRole(guildId, String(option(interaction, 'name', '')), token, interaction);
    case 'ask':
      return askAI(String(option(interaction, 'question', '')), { guildId, channelId, token, interaction });
    case 'ai-room':
      return aiRoomCommand(guildId, token, interaction, true);
    case 'ai-room-stop':
      return aiRoomCommand(guildId, token, interaction, false);
    case 'game':
      return startMiniGame(guildId, channelId, String(option(interaction, 'mode', 'quiz')));
    case 'game-score':
      return gameScoreCommand(guildId, interaction);
    case 'admin':
      return askAI(String(option(interaction, 'task', '')), { guildId, channelId, token, interaction });
    case 'do':
      return doManager(String(option(interaction, 'task', '')), { guildId, channelId, token, interaction });
    case 'do-help':
      return [
        '**دليل مدير السيرفر /do**',
        'اكتب /do task ثم صف السيرفر أو التغيير المطلوب بالعربية. مثال: سوّ لي سيرفر ألعاب احترافي فيه أقسام وقوانين وترحيب وتذاكر وصورة.',
        '',
        '**وش يقدر يسوي؟**',
        '• يبني 3 إلى 6 أقسام ويخطط 8 إلى 22 قناة نصية حسب طلبك.',
        '• ينشئ رتب عضو وVIP ودعم ومشرف بصلاحيات محددة وآمنة.',
        '• يملأ كل روم نصي بوصف ورسالة افتتاحية مفيدة ويثبتها إذا سمحت الصلاحيات.',
        '• ينشئ منتديات بمنشور افتتاحي، وغرف صوتية أو Stage مع دردشة نصية مرتبطة.',
        '• ينشئ قنوات إعلانات، ولوحة تذاكر حقيقية عند طلب الدعم.',
        '• يضبط قناة الترحيب الرسمية في Discord، ويولد صورة للسيرفر عند طلب بناء سيرفر كامل.',
        '',
        '**أنواع الرومات**',
        'text: دردشة أو قوانين أو اقتراحات أو إعلانات نصية.',
        'voice: صوت، وينشئ معها روم دردشة نصي.',
        'stage: فعالية صوتية، وينشئ معها روم دردشة نصي.',
        'announcement: قناة إعلانات، وإذا رفضها Discord يحاول إنشاء روم نصي.',
        'forum: منتدى بمنشور بداية. يحتاج تفعيل Community، وإلا ينشئ روم نصي بديل.',
        '',
        '**أمثلة جاهزة**',
        '1) سوّ لي سيرفر روبلوكس فيه أقسام للألعاب والتحديثات والاقتراحات والبحث عن فريق، ورتب VIP ودعم، وروم صوتي لكل فريق وصورة مناسبة.',
        '2) ابنِ سيرفر متجر: منتجات، طلبات، تقييمات، أسئلة، تذاكر خاصة، سجل إداري وقوانين.',
        '3) سوّ مجتمع ماينكرافت فيه قوانين، إعلانات، أخبار، صور بناء، تبادل موارد، بلاغات، فعاليات وغرف صوت.',
        '4) أضف منتدى اقتراحات ومنتدى فعاليات إلى السيرفر الحالي، ولا تغيّر القنوات الموجودة.',
        '5) أنشئ قسم إدارة خاصاً بفريق الدعم مع رتبته وقنوات السجلات.',
        '',
        '**حدود وحماية**',
        '• /do يعمل داخل السيرفر الذي كتبت فيه الأمر، ولا يستطيع بوت Discord إنشاء سيرفر جديد من الصفر.',
        '• يعيد استخدام القنوات المتطابقة ولا يحذف أي قناة أو رسالة أو رتبة.',
        '• لا يمنح Administrator ولا ينفذ الحظر أو الطرد أو المسح الجماعي.',
        '• يحتاج المستخدم Manage Channels وManage Roles وManage Server حسب الإجراء، ويحتاج البوت صلاحياتها أيضاً.',
        '• إنشاء صورة السيرفر يحتاج صلاحية Manage Server ومفتاح OpenAI API مفعّل لتوليد الصور.',
        '• تنفيذ الخطة محدود بـ40 إجراء في الطلب الواحد. Media غير مدعوم لأنه ما زال تجريبياً في Discord.'
      ].join('\n');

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
      return closeTicket(channelId, interaction, String(option(interaction, 'reason', '')));
    case 'ticket-claim':
      return claimTicket(channelId, interaction);
    case 'ticket-reopen':
      return reopenTicket(channelId, interaction);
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
    case 'ban':
      return banMember(guildId, String(option(interaction, 'user', '')), String(option(interaction, 'reason', '')), option(interaction, 'delete_days', 0), token, interaction);
    case 'unban':
      return unbanMember(guildId, String(option(interaction, 'user_id', '')), String(option(interaction, 'reason', '')), token, interaction);
    case 'warn':
      return warnMember(guildId, String(option(interaction, 'user', '')), String(option(interaction, 'reason', '')), token, interaction);
    case 'warnings':
      return listWarnings(guildId, String(option(interaction, 'user', '')), interaction);
    case 'role-add':
      return changeMemberRole(guildId, String(option(interaction, 'user', '')), String(option(interaction, 'role', '')), token, interaction, true);
    case 'role-remove':
      return changeMemberRole(guildId, String(option(interaction, 'user', '')), String(option(interaction, 'role', '')), token, interaction, false);
    case 'nickname':
      return changeMemberNickname(guildId, String(option(interaction, 'user', '')), option(interaction, 'nickname', null), token, interaction);
    case 'server-rename':
      return renameServer(guildId, String(option(interaction, 'name', '')), token, interaction);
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
  if (interaction.type === 5 && String(interaction.data?.custom_id || '').startsWith('aq:t:submit:')) {
    return handleTicketModalSubmit(interaction, res);
  }
  if (interaction.type === 3) {
    const customId = String(interaction.data?.custom_id || '');
    if (customId.startsWith('aq:q:')) return handleQuestionnaireComponent(interaction, res);
    if (customId.startsWith('aq:t:')) return handleTicketComponent(interaction, res);
    if (customId.startsWith('aq:g:')) return handleGameComponent(interaction, res);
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
module.exports.config = { api: { bodyParser: false }, maxDuration: 300 };

'use strict';

const crypto = require('node:crypto');
const DISCORD_API = 'https://discord.com/api/v10';

const commands = [
  {
    name: 'server-create',
    description: 'إنشاء قنوات ورتب من قالب جاهز داخل السيرفر الحالي',
    default_member_permissions: '0',
    options: [{
      type: 3, name: 'template', description: 'اختر قالب السيرفر', required: true,
      choices: [
        { name: 'ألعاب', value: 'gaming' },
        { name: 'روبلوكس', value: 'roblox' },
        { name: 'ماينكرافت', value: 'minecraft' },
        { name: 'مجتمع', value: 'community' },
        { name: 'متجر', value: 'store' },
        { name: 'دراسة', value: 'study' },
        { name: 'أنمي', value: 'anime' },
        { name: 'رياضة', value: 'sports' },
        { name: 'دعم فني', value: 'support' },
        { name: 'صانع محتوى', value: 'creator' }
      ]
    }]
  },
  {
    name: 'server-wipe',
    description: 'معاينة القنوات والرتب والإيموجي دون حذف أي شيء',
    default_member_permissions: '0'
  },
  { name: 'server-info', description: 'عرض إحصائيات السيرفر والقنوات والرتب' },
  {
    name: 'server-icon',
    description: 'توليد وتطبيق أيقونة مخصصة للسيرفر حسب نوعه',
    default_member_permissions: '32',
    options: [{
      type: 3, name: 'prompt', description: 'مثال: سيرفر روبلوكس بألوان بنفسجية وأيقونة ألعاب', required: true, min_length: 3, max_length: 700
    }]
  },
  {
    name: 'welcome-channel',
    description: 'تحديد قناة رسائل الترحيب الرسمية للأعضاء الجدد',
    default_member_permissions: '32',
    options: [{
      type: 7, name: 'channel', description: 'قناة الترحيب النصية', required: true, channel_types: [0, 5]
    }]
  },
  {
    name: 'member-info', description: 'عرض معلومات عضو ورتبه',
    options: [{ type: 6, name: 'user', description: 'العضو المطلوب', required: true }]
  },
  {
    name: 'channel-create', description: 'إنشاء قناة نصية في السيرفر الحالي',
    default_member_permissions: '16',
    options: [
      { type: 3, name: 'name', description: 'اسم القناة', required: true, min_length: 2, max_length: 90 },
      { type: 3, name: 'topic', description: 'وصف القناة (اختياري)', required: false, max_length: 1024 }
    ]
  },
  {
    name: 'role-create', description: 'إنشاء رتبة بلا صلاحيات إدارية',
    default_member_permissions: '268435456',
    options: [{ type: 3, name: 'name', description: 'اسم الرتبة', required: true, min_length: 2, max_length: 100 }]
  },
  {
    name: 'ticket-panel', description: 'إنشاء لوحة تذاكر بتصنيفات ونموذج فتح خاص',
    default_member_permissions: '16',
    options: [
      { type: 3, name: 'title', description: 'عنوان لوحة التذاكر', required: true, max_length: 90 },
      { type: 3, name: 'description', description: 'وصف وطريقة استخدام اللوحة', required: false, max_length: 900 },
      { type: 7, name: 'category', description: 'فئة وضع قنوات التذاكر (اختياري)', required: false, channel_types: [4] },
      { type: 8, name: 'support_role', description: 'رتبة فريق الدعم (اختياري)', required: false },
      { type: 7, name: 'logs_channel', description: 'قناة حفظ ملفات المحادثات (اختياري)', required: false, channel_types: [0, 5] }
    ]
  },
  {
    name: 'ticket-close', description: 'إغلاق وأرشفة التذكرة الحالية',
    options: [{ type: 3, name: 'reason', description: 'سبب إغلاق التذكرة (اختياري)', required: false, max_length: 500 }]
  },
  { name: 'ticket-claim', description: 'استلام التذكرة الحالية لفريق الدعم' },
  { name: 'ticket-reopen', description: 'إعادة فتح تذكرة مغلقة' },
  {
    name: 'ticket-add', description: 'إضافة عضو إلى التذكرة الحالية',
    options: [{ type: 6, name: 'user', description: 'العضو المراد إضافته', required: true }]
  },
  {
    name: 'ticket-remove', description: 'إزالة عضو من التذكرة الحالية',
    options: [{ type: 6, name: 'user', description: 'العضو المراد إزالته', required: true }]
  },
  { name: 'help', description: 'عرض أوامر بوت AQAR وطريقة استخدامها' },
  {
    name: 'announce', description: 'نشر إعلان في القناة الحالية',
    default_member_permissions: '32',
    options: [{ type: 3, name: 'message', description: 'نص الإعلان', required: true, max_length: 1800 }]
  },
  {
    name: 'poll', description: 'إنشاء تصويت بخيارين في القناة الحالية',
    default_member_permissions: '2048',
    options: [
      { type: 3, name: 'question', description: 'سؤال التصويت', required: true, max_length: 220 },
      { type: 3, name: 'option_a', description: 'الخيار الأول', required: true, max_length: 70 },
      { type: 3, name: 'option_b', description: 'الخيار الثاني', required: true, max_length: 70 }
    ]
  },
  {
    name: 'clear', description: 'حذف عدد محدد من الرسائل الحديثة',
    default_member_permissions: '8192',
    options: [{ type: 4, name: 'amount', description: 'عدد الرسائل من 2 إلى 50', required: true, min_value: 2, max_value: 50 }]
  },
  {
    name: 'slowmode', description: 'تحديد وقت الانتظار بين رسائل الأعضاء',
    default_member_permissions: '16',
    options: [{ type: 4, name: 'seconds', description: '0 لإيقافه، والحد الأعلى 21600 ثانية', required: true, min_value: 0, max_value: 21600 }]
  },
  {
    name: 'channel-lock', description: 'قفل أو فتح القناة النصية الحالية',
    default_member_permissions: '268435472',
    options: [{ type: 5, name: 'locked', description: 'فعّل لقفل القناة، وأوقف لفتحها', required: true }]
  },
  {
    name: 'timeout', description: 'إعطاء عضو مهلة مؤقتة',
    default_member_permissions: '1099511627776',
    options: [
      { type: 6, name: 'user', description: 'العضو', required: true },
      { type: 4, name: 'minutes', description: 'مدة المهلة بالدقائق من 1 إلى 40320', required: true, min_value: 1, max_value: 40320 },
      { type: 3, name: 'reason', description: 'سبب المهلة', required: false, max_length: 400 }
    ]
  },
  {
    name: 'kick', description: 'طرد عضو من السيرفر',
    default_member_permissions: '2',
    options: [
      { type: 6, name: 'user', description: 'العضو', required: true },
      { type: 3, name: 'reason', description: 'سبب الطرد', required: false, max_length: 400 }
    ]
  },
  {
    name: 'ban', description: 'حظر عضو من السيرفر مع خيار حذف رسائله السابقة',
    default_member_permissions: '4',
    options: [
      { type: 6, name: 'user', description: 'العضو المراد حظره', required: true },
      { type: 3, name: 'reason', description: 'سبب الحظر (اختياري)', required: false, max_length: 400 },
      { type: 4, name: 'delete_days', description: 'حذف رسائل آخر 0 إلى 7 أيام', required: false, min_value: 0, max_value: 7 }
    ]
  },
  {
    name: 'unban', description: 'فك الحظر عن عضو باستخدام Discord ID',
    default_member_permissions: '4',
    options: [
      { type: 3, name: 'user_id', description: 'معرّف العضو المحظور', required: true, min_length: 17, max_length: 20 },
      { type: 3, name: 'reason', description: 'سبب فك الحظر (اختياري)', required: false, max_length: 400 }
    ]
  },
  {
    name: 'warn', description: 'إرسال تحذير خاص إلى عضو',
    default_member_permissions: '1099511627776',
    options: [
      { type: 6, name: 'user', description: 'العضو', required: true },
      { type: 3, name: 'reason', description: 'سبب التحذير', required: true, min_length: 2, max_length: 800 }
    ]
  },
  {
    name: 'warnings', description: 'عرض سجل تحذيرات عضو محفوظ في النظام',
    default_member_permissions: '1099511627776',
    options: [
      { type: 6, name: 'user', description: 'العضو', required: true }
    ]
  },
  {
    name: 'role-add', description: 'إضافة رتبة موجودة إلى عضو',
    default_member_permissions: '268435456',
    options: [
      { type: 6, name: 'user', description: 'العضو', required: true },
      { type: 8, name: 'role', description: 'الرتبة', required: true }
    ]
  },
  {
    name: 'role-remove', description: 'إزالة رتبة من عضو',
    default_member_permissions: '268435456',
    options: [
      { type: 6, name: 'user', description: 'العضو', required: true },
      { type: 8, name: 'role', description: 'الرتبة', required: true }
    ]
  },
  {
    name: 'nickname', description: 'تغيير لقب عضو أو إعادة اسمه الأصلي',
    default_member_permissions: '134217728',
    options: [
      { type: 6, name: 'user', description: 'العضو', required: true },
      { type: 3, name: 'nickname', description: 'اللقب الجديد، اتركه فارغاً لإعادة الاسم الأصلي', required: false, max_length: 32 }
    ]
  },
  {
    name: 'server-rename', description: 'تغيير اسم السيرفر الحالي',
    default_member_permissions: '32',
    options: [
      { type: 3, name: 'name', description: 'اسم السيرفر الجديد', required: true, min_length: 2, max_length: 100 }
    ]
  },
  {
    name: 'do',
    description: 'نفّذ طلبات إدارة السيرفر باللغة العربية وأنشئ هيكلًا كاملاً',
    default_member_permissions: '268435504',
    options: [
      { type: 3, name: 'task', description: 'اكتب ما تريد من البوت فعله داخل السيرفر', required: true, min_length: 3, max_length: 1500 }
    ]
  },
  {
    name: 'do-help',
    description: 'تفاصيل قدرات مدير السيرفر /do وأمثلة وأنواع القنوات',
    default_member_permissions: '268435504'
  },
  {
    name: 'admin', description: 'مدير السيرفر الذكي: نفّذ مهام الإدارة المدعومة باللغة العربية',
    options: [
      { type: 3, name: 'task', description: 'اكتب المطلوب من مدير السيرفر', required: true, max_length: 1500 }
    ]
  },
  {
    name: 'ask',
    description: 'اسأل المساعد الذكي أو اطلب تنفيذ إجراء داخل السيرفر',
    options: [{ type: 3, name: 'question', description: 'اكتب سؤالك', required: true, max_length: 1500 }]
  },
  {
    name: 'ai-room',
    description: 'إنشاء أو تحديد غرفة الأسئلة بالذكاء الاصطناعي',
    default_member_permissions: '16',
    options: [{ type: 7, name: 'channel', description: 'قناة نصية موجودة (اختياري)', required: false, channel_types: [0, 5] }]
  },
  {
    name: 'ai-room-stop',
    description: 'إيقاف الرد التلقائي في غرفة الذكاء الاصطناعي',
    default_member_permissions: '16',
    options: [{ type: 7, name: 'channel', description: 'القناة المطلوب إيقافها (اختياري)', required: false, channel_types: [0, 5] }]
  },
  {
    name: 'game',
    description: 'ابدأ لعبة تفاعلية لأعضاء السيرفر',
    options: [{
      type: 3, name: 'mode', description: 'اختر نوع اللعبة', required: true,
      choices: [
        { name: 'معلومات عامة', value: 'quiz' },
        { name: 'فوازير وألغاز', value: 'riddle' },
        { name: 'خمن الرقم', value: 'guess' },
        { name: 'حجر ورقة مقص', value: 'rps' }
      ]
    }]
  },
  {
    name: 'game-score',
    description: 'عرض مجموع نقاط الألعاب',
    options: [{ type: 6, name: 'user', description: 'عضو آخر (اختياري)', required: false }]
  },
  {
    name: 'questionnaire-create',
    description: 'إنشاء استبيان تفاعلي مثل شاشة الأسئلة المتتابعة',
    default_member_permissions: '32',
    options: [
      { type: 3, name: 'title', description: 'عنوان الاستبيان', required: true, max_length: 90 },
      { type: 3, name: 'questions', description: 'اكتب: السؤال | خيار 1 | خيار 2 ثم ;; للسؤال التالي', required: true, max_length: 3000 }
    ]
  },
  {
    name: 'questionnaire',
    description: 'إنشاء استبيان تفاعلي متعدد الأسئلة بخيارات قابلة للتحديد',
    default_member_permissions: '32',
    options: [
      { type: 3, name: 'title', description: 'عنوان الاستبيان', required: true, max_length: 90 },
      { type: 3, name: 'questions', description: 'السؤال | خيار :: وصف | خيار 2 ثم ;; للسؤال التالي', required: true, max_length: 3000 }
    ]
  },
  {
    name: 'dashboard',
    description: 'إرسال رابط لوحة تحكم عقار الرياض بشكل خاص'
  },
  {
    name: 'questionnaire-results',
    description: 'عرض نتائج الاستبيان وعدد اختيارات كل خيار',
    default_member_permissions: '32',
    options: [{ type: 3, name: 'id', description: 'معرّف الاستبيان الذي أعطاه البوت عند إنشائه', required: true, max_length: 12 }]
  }

];

function safeEqual(a, b) {
  const left = Buffer.from(String(a || ''));
  const right = Buffer.from(String(b || ''));
  return left.length > 0 && left.length === right.length && crypto.timingSafeEqual(left, right);
}

function cleanCommand(command) {
  const output = {};
  for (const key of [
    'name', 'name_localizations', 'description', 'description_localizations',
    'options', 'default_member_permissions', 'type', 'nsfw',
    'contexts', 'integration_types'
  ]) {
    if (command[key] !== undefined) output[key] = command[key];
  }
  if (output.type === undefined) output.type = 1;
  return output;
}

async function discordRequest(path, token, method, body) {
  for (let attempt = 0; attempt < 4; attempt++) {
    const response = await fetch(DISCORD_API + path, {
      method: method || 'GET',
      headers: {
        Authorization: 'Bot ' + token,
        'Content-Type': 'application/json'
      },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {})
    });

    const raw = await response.text();
    let data = {};
    try { data = raw ? JSON.parse(raw) : {}; } catch { data = { message: raw }; }

    if (response.status === 429) {
      const retry = Number(data.retry_after || response.headers.get('retry-after') || 1);
      if (attempt < 3 && Number.isFinite(retry) && retry <= 5) {
        await new Promise(resolve => setTimeout(resolve, Math.max(250, Math.ceil(retry * 1000) + 150)));
        continue;
      }
      throw new Error('Discord يقيّد تسجيل الأوامر مؤقتاً. أعد المحاولة بعد قليل.');
    }

    if (!response.ok) {
      throw new Error(data.message || ('Discord API ' + response.status));
    }
    return data;
  }

  throw new Error('تعذر تسجيل الأوامر بعد إعادة المحاولة.');
}

module.exports = async function registerCommands(req, res) {
  res.setHeader('Cache-Control', 'no-store, max-age=0');
  res.setHeader('X-Content-Type-Options', 'nosniff');

  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ ok: false, error: 'POST only' });
  }

  const expected = String(process.env.DASHBOARD_PASSWORD || '');
  const authorization = String(req.headers.authorization || '');
  const supplied = authorization.replace(/^Bearer\s+/i, '');
  if (!safeEqual(supplied, expected)) {
    return res.status(401).json({ ok: false, error: 'مفتاح الإدارة غير صالح أو انتهت الجلسة.' });
  }

  const applicationId = String(process.env.DISCORD_APPLICATION_ID || '').trim();
  const token = String(process.env.DISCORD_BOT_TOKEN || '').trim();
  if (!applicationId || !token) {
    return res.status(503).json({ ok: false, error: 'إعداد DISCORD_APPLICATION_ID أو DISCORD_BOT_TOKEN غير موجود.' });
  }

  try {
    const route = '/applications/' + encodeURIComponent(applicationId) + '/commands';
    const existing = await discordRequest(route, token, 'GET');
    if (!Array.isArray(existing)) throw new Error('تعذر قراءة أوامر التطبيق الحالية.');

    const desired = commands.map(command => ({
      ...cleanCommand(command),
      contexts: [0],
      integration_types: [0]
    }));
    if (desired.length > 100) {
      throw new Error('عدد الأوامر يتجاوز حد Discord البالغ 100 أمر.');
    }

    const supportedNames = new Set(desired.map(command => command.name));
    const removedUnsupported = existing.filter(command => command?.name && !supportedNames.has(command.name)).length;
    const result = await discordRequest(route, token, 'PUT', desired);
    const names = Array.isArray(result) ? result.map(command => command.name) : [];
    return res.status(200).json({
      ok: true,
      count: names.length,
      addedOrUpdated: commands.map(command => command.name),
      message: 'تمت مزامنة ' + commands.length + ' أمرًا مدعومًا، وإزالة ' + removedUnsupported + ' أمر قديم غير مدعوم.'
    });
  } catch (error) {
    console.error('Slash command registration failed:', error?.message || error);
    return res.status(502).json({
      ok: false,
      error: error?.message || 'تعذر مزامنة أوامر Discord.'
    });
  }
};

// Shared allowlist used by the private AQAR command manager.
module.exports.commandCatalog = commands;

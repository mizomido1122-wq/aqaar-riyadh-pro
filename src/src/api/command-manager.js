'use strict';

const crypto = require('node:crypto');
const register = require('./register');

const DISCORD_API = 'https://discord.com/api/v10';
const COMMANDS = Array.isArray(register.commandCatalog) ? register.commandCatalog : [];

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
  output.contexts = [0];
  output.integration_types = [0];
  return output;
}

async function discordRequest(path, token, method = 'GET', body) {
  for (let attempt = 0; attempt < 4; attempt++) {
    const response = await fetch(DISCORD_API + path, {
      method,
      headers: {
        Authorization: 'Bot ' + token,
        'Content-Type': 'application/json'
      },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {})
    });
    const raw = await response.text();
    let data = {};
    try { data = raw ? JSON.parse(raw) : {}; }
    catch { data = { message: raw }; }

    if (response.status === 429) {
      const retry = Number(data.retry_after || response.headers.get('retry-after') || 1);
      if (attempt < 3 && Number.isFinite(retry) && retry <= 5) {
        await new Promise(resolve => setTimeout(
          resolve, Math.max(250, Math.ceil(retry * 1000) + 150)
        ));
        continue;
      }
      const error = new Error('Discord يقيّد الطلبات مؤقتاً. أعد المحاولة بعد قليل.');
      error.status = 429;
      throw error;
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

module.exports = async function commandManager(req, res) {
  res.setHeader('Cache-Control', 'no-store, max-age=0');
  res.setHeader('X-Content-Type-Options', 'nosniff');

  if (!['GET', 'POST'].includes(req.method)) {
    res.setHeader('Allow', 'GET, POST');
    return res.status(405).json({ ok: false, error: 'GET أو POST فقط.' });
  }

  const expected = String(process.env.DASHBOARD_PASSWORD || '');
  const supplied = String(req.headers.authorization || '').replace(/^Bearer\\s+/i, '');
  if (!safeEqual(supplied, expected)) {
    return res.status(401).json({ ok: false, error: 'مفتاح الإدارة غير صالح أو انتهت الجلسة.' });
  }

  const applicationId = String(process.env.DISCORD_APPLICATION_ID || '').trim();
  const token = String(process.env.DISCORD_BOT_TOKEN || '').trim();
  if (!applicationId || !token) {
    return res.status(503).json({
      ok: false,
      error: 'إعداد DISCORD_APPLICATION_ID أو DISCORD_BOT_TOKEN غير موجود.'
    });
  }
  if (!COMMANDS.length) {
    return res.status(503).json({ ok: false, error: 'قائمة الأوامر المدعومة غير متاحة.' });
  }

  const route = '/applications/' + encodeURIComponent(applicationId) + '/commands';
  try {
    const current = await discordRequest(route, token, 'GET');
    if (!Array.isArray(current)) throw new Error('تعذر قراءة أوامر التطبيق الحالية.');
    const knownNames = new Set(COMMANDS.map(command => command.name));
    const externalCommands = current.filter(command => command?.name && !knownNames.has(command.name));

    if (req.method === 'GET') {
      const active = new Set(current.map(command => command.name));
      return res.status(200).json({
        ok: true,
        total: COMMANDS.length,
        commands: COMMANDS.map(command => ({
          name: command.name,
          description: command.description,
          enabled: active.has(command.name)
        })),
        preservedExternal: externalCommands.length
      });
    }

    const requested = req.body && req.body.enabledNames;
    if (!Array.isArray(requested) || requested.some(name => typeof name !== 'string')) {
      return res.status(400).json({ ok: false, error: 'أرسل قائمة أسماء الأوامر المفعّلة.' });
    }
    const requestedNames = new Set(requested);
    const unknown = [...requestedNames].filter(name => !knownNames.has(name));
    if (unknown.length) {
      return res.status(400).json({
        ok: false,
        error: 'توجد أسماء أوامر غير مدعومة: ' + unknown.slice(0, 5).join('، ')
      });
    }

    const desired = [
      ...externalCommands,
      ...COMMANDS.filter(command => requestedNames.has(command.name)).map(cleanCommand)
    ];
    if (desired.length > 100) {
      return res.status(400).json({ ok: false, error: 'Discord يسمح بحد أقصى 100 أمر للتطبيق.' });
    }
    const saved = await discordRequest(route, token, 'PUT', desired);
    const names = Array.isArray(saved) ? saved.map(command => command.name) : [];
    return res.status(200).json({
      ok: true,
      enabled: COMMANDS.filter(command => requestedNames.has(command.name)).length,
      available: COMMANDS.length,
      preservedExternal: externalCommands.length,
      activeNames: names,
      message: 'تم تحديث أوامر البوت في Discord بنجاح.'
    });
  } catch (error) {
    console.error('AQAR command manager failed:', error?.message || error);
    return res.status(error.status === 429 ? 429 : 502).json({
      ok: false,
      error: error?.message || 'تعذر تحديث أوامر Discord.'
    });
  }
};

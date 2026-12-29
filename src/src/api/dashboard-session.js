'use strict';

const crypto = require('node:crypto');

function readCookies(req) {
  const cookies = {};
  for (const part of String(req.headers.cookie || '').split(';')) {
    const index = part.indexOf('=');
    if (index < 0) continue;
    const name = part.slice(0, index).trim();
    try { cookies[name] = decodeURIComponent(part.slice(index + 1).trim()); }
    catch { /* Ignore malformed cookies. */ }
  }
  return cookies;
}

function hasValidDiscordSession(req, password) {
  try {
    const packed = readCookies(req).aq_discord_session;
    const [ivText, tagText, dataText] = String(packed || '').split('.');
    if (!ivText || !tagText || !dataText) return false;

    const key = crypto.createHash('sha256')
      .update('aqaar-discord-session:' + password)
      .digest();
    const decipher = crypto.createDecipheriv(
      'aes-256-gcm',
      key,
      Buffer.from(ivText, 'base64url')
    );
    decipher.setAuthTag(Buffer.from(tagText, 'base64url'));
    const plain = Buffer.concat([
      decipher.update(Buffer.from(dataText, 'base64url')),
      decipher.final()
    ]).toString('utf8');
    const session = JSON.parse(plain);

    return Boolean(
      session.access_token &&
      Number(session.expires_at) > Date.now() + 30000
    );
  } catch {
    return false;
  }
}

module.exports = async function dashboardSession(req, res) {
  res.setHeader('Cache-Control', 'private, no-store, max-age=0');
  res.setHeader('Vary', 'Cookie');
  res.setHeader('X-Content-Type-Options', 'nosniff');

  if (req.method !== 'GET') {
    res.setHeader('Allow', 'GET');
    return res.status(405).json({ ok: false, error: 'GET فقط.' });
  }

  const password = String(process.env.DASHBOARD_PASSWORD || '');
  if (!password) {
    return res.status(503).json({ ok: false, error: 'جلسة الإدارة غير مهيأة.' });
  }

  // Never disclose the internal API key unless Discord OAuth created a valid session.
  if (!hasValidDiscordSession(req, password)) {
    return res.status(401).json({
      ok: false,
      error: 'جلسة Discord غير صالحة أو منتهية. سجّل الدخول عبر Discord من هذه الصفحة.'
    });
  }

  return res.status(200).json({ ok: true, password });
};

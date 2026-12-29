'use strict';

module.exports = async function dashboardSession(req, res) {
  res.setHeader('Cache-Control', 'private, no-store, max-age=0');
  res.setHeader('Vary', 'Cookie');
  res.setHeader('X-Content-Type-Options', 'nosniff');

  if (req.method !== 'GET') {
    res.setHeader('Allow', 'GET');
    return res.status(405).json({ ok: false, error: 'GET فقط.' });
  }

  // This endpoint is protected at the Vercel deployment edge by team SSO.
  // Only the authenticated owner of this one-member Vercel team can reach it.
  const password = String(process.env.DASHBOARD_PASSWORD || '');
  if (!password) {
    return res.status(503).json({ ok: false, error: 'جلسة المالك غير مهيأة.' });
  }

  return res.status(200).json({ ok: true, password });
};

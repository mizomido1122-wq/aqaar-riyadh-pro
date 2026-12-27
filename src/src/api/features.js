'use strict';

const LEGACY = 'https://discord-ai-manager-qjj6uqoot-omarward2050-8936.vercel.app';

module.exports = async function featuresProxy(req, res) {
  res.setHeader('Cache-Control', 'no-store, max-age=0');
  res.setHeader('X-Content-Type-Options', 'nosniff');

  const method = String(req.method || 'GET').toUpperCase();
  const incomingUrl = new URL(req.url || '/api/features', 'https://local.invalid');
  const upstreamUrl = LEGACY + '/api/features' + incomingUrl.search;
  const headers = {};
  for (const name of ['content-type', 'authorization', 'x-signature-ed25519', 'x-signature-timestamp']) {
    if (req.headers[name]) headers[name] = req.headers[name];
  }

  let body;
  if (!['GET', 'HEAD'].includes(method)) {
    if (typeof req.body === 'string' || Buffer.isBuffer(req.body)) body = req.body;
    else if (req.body !== undefined) {
      body = JSON.stringify(req.body);
      if (!headers['content-type']) headers['content-type'] = 'application/json';
    }
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8000);
  try {
    const upstream = await fetch(upstreamUrl, {
      method,
      headers,
      body,
      signal: controller.signal,
      redirect: 'manual'
    });
    const text = await upstream.text();
    const contentType = upstream.headers.get('content-type');
    if (contentType) res.setHeader('Content-Type', contentType);
    const cache = upstream.headers.get('cache-control');
    if (cache) res.setHeader('Cache-Control', cache);
    return res.status(upstream.status).send(text);
  } catch (error) {
    console.error('Features proxy failed:', error?.message || error);
    return res.status(502).json({
      ok: false,
      error: controller.signal.aborted
        ? 'انتهت مهلة خدمة الميزات. أعد المحاولة.'
        : 'تعذر الاتصال بخدمة الميزات.'
    });
  } finally {
    clearTimeout(timer);
  }
};

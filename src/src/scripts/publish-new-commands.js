'use strict';

// Publish only AQAR's four new AI/game commands during production builds.
// This intentionally creates missing commands only; it never bulk-replaces
// the application's existing command list or changes unrelated commands.

const API = 'https://discord.com/api/v10';
const TARGET_NAMES = new Set(['ai-room', 'ai-room-stop', 'game', 'game-score']);

const delay = ms => new Promise(resolve => setTimeout(resolve, ms));

async function request(path, token, method = 'GET', body) {
  for (let attempt = 0; attempt < 5; attempt += 1) {
    const response = await fetch(API + path, {
      method,
      headers: {
        Authorization: 'Bot ' + token,
        'Content-Type': 'application/json'
      },
      ...(body ? { body: JSON.stringify(body) } : {})
    });

    const raw = await response.text();
    let data = {};
    try { data = raw ? JSON.parse(raw) : {}; }
    catch { data = { message: raw }; }

    if (response.status === 429) {
      const retrySeconds = Number(data.retry_after || response.headers.get('retry-after') || 1);
      if (attempt < 4 && Number.isFinite(retrySeconds) && retrySeconds <= 30) {
        await delay(Math.max(300, Math.ceil(retrySeconds * 1000) + 200));
        continue;
      }
      throw new Error('Discord rate-limited command registration. Retry the production deployment.');
    }

    if (!response.ok) {
      throw new Error('Discord command registration failed (' + response.status + '): ' +
        String(data.message || 'Unknown API error').slice(0, 400));
    }
    return data;
  }
  throw new Error('Discord command registration did not complete.');
}

async function main() {
  if (process.env.VERCEL_ENV && process.env.VERCEL_ENV !== 'production') {
    console.log('Skipping AQAR command publication outside production.');
    return;
  }

  const token = String(process.env.DISCORD_BOT_TOKEN || '').trim();
  const applicationId = String(process.env.DISCORD_APPLICATION_ID || '').trim();
  if (!token || !applicationId) {
    console.log('Skipping AQAR command publication: Discord production credentials are not available to this build.');
    return;
  }

  const catalog = require('../api/register').commandCatalog;
  if (!Array.isArray(catalog)) {
    throw new Error('AQAR command catalog is unavailable.');
  }

  const commands = catalog
    .filter(command => TARGET_NAMES.has(command.name))
    .map(command => ({
      ...command,
      contexts: [0],
      integration_types: [0]
    }));

  if (commands.length !== TARGET_NAMES.size) {
    throw new Error('The AQAR AI/game command catalog is incomplete.');
  }

  const route = '/applications/' + encodeURIComponent(applicationId) + '/commands';
  const existing = await request(route, token);
  if (!Array.isArray(existing)) {
    throw new Error('Discord returned an invalid global command list.');
  }

  const activeNames = new Set(existing.map(command => command.name));
  const missing = commands.filter(command => !activeNames.has(command.name));

  for (const command of missing) {
    await request(route, token, 'POST', command);
    console.log('Published Discord slash command /' + command.name);
  }

  const present = commands.length - missing.length;
  console.log('AQAR AI/game command publication complete: ' + missing.length +
    ' added, ' + present + ' already present. Unrelated commands were left unchanged.');
}

main().catch(error => {
  console.error('AQAR production command publication failed:', error.message || error);
  process.exitCode = 1;
});

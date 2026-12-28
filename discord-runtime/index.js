'use strict';
const fs = require('node:fs/promises');
const path = require('node:path');
const Fastify = require('fastify');
const multipart = require('@fastify/multipart');
const { Client, GatewayIntentBits, PermissionFlagsBits, EmbedBuilder, AttachmentBuilder } = require('discord.js');
const { createCanvas, loadImage } = require('@napi-rs/canvas');

const TOKEN = String(process.env.DISCORD_BOT_TOKEN || '').trim();
const API_SECRET = String(process.env.BOT_RUNTIME_SECRET || '').trim();
const PORT = Number(process.env.PORT || 3000);
const DATA_DIR = path.resolve(process.env.DATA_DIR || '/data');
const IMAGE_DIR = path.join(DATA_DIR, 'welcome');
const CONFIG_FILE = path.join(DATA_DIR, 'guild-config.json');
const ALLOWED_ORIGINS = new Set(String(process.env.ALLOWED_ORIGINS || 'https://discord-ai-manager-ar-linked.vercel.app,https://discord-ai-manager-ar.vercel.app').split(',').map(x => x.trim()).filter(Boolean));
if (!TOKEN) throw new Error('DISCORD_BOT_TOKEN is missing.');
if (API_SECRET.length < 32) throw new Error('BOT_RUNTIME_SECRET must contain at least 32 characters.');

const DEFAULTS = {
  welcomeEnabled: true, welcomeChannelId: '',
  welcomeMessage: 'مرحباً {user} في {server}! أنت العضو رقم {memberCount}.',
  welcomeImagePath: '', supportEnabled: true, supportRoleId: '',
  supportWaitSeconds: 45,
  supportAutoReply: 'وصل طلبك. لم يرد أحد من فريق الإدارة حتى الآن، لكن تم تنبيه الفريق لمتابعة رسالتك.'
};
let db = { guilds: {} };
let saveChain = Promise.resolve();
const timers = new Map();
const lastFallback = new Map();
const client = new Client({ intents: [GatewayIntentBits.Guilds, GatewayIntentBits.GuildMembers, GatewayIntentBits.GuildMessages, GatewayIntentBits.MessageContent] });
const app = Fastify({ logger: true, bodyLimit: 1024 * 1024 });

function safeEqual(a, b) {
  const x = Buffer.from(String(a)), y = Buffer.from(String(b));
  return x.length === y.length && require('node:crypto').timingSafeEqual(x, y);
}
function cfg(id) { return Object.assign({}, DEFAULTS, db.guilds[id] || {}); }
function save() {
  saveChain = saveChain.then(async function () {
    const temp = CONFIG_FILE + '.tmp';
    await fs.writeFile(temp, JSON.stringify(db, null, 2), { mode: 0o600 });
    await fs.rename(temp, CONFIG_FILE);
  });
  return saveChain;
}
async function setCfg(id, patch) {
  db.guilds[id] = Object.assign({}, cfg(id), patch);
  await save();
  return cfg(id);
}
function cors(req, reply, done) {
  const origin = req.headers.origin;
  if (origin && ALLOWED_ORIGINS.has(origin)) {
    reply.header('Access-Control-Allow-Origin', origin);
    reply.header('Vary', 'Origin');
    reply.header('Access-Control-Allow-Headers', 'Authorization, Content-Type');
    reply.header('Access-Control-Allow-Methods', 'GET, PATCH, POST, DELETE, OPTIONS');
  }
  if (req.method === 'OPTIONS') return reply.code(204).send();
  done();
}
async function auth(req, reply) {
  const h = String(req.headers.authorization || '');
  const supplied = h.startsWith('Bearer ') ? h.slice(7) : '';
  if (!safeEqual(supplied, API_SECRET)) return reply.code(401).send({ ok: false, error: 'Unauthorized' });
}
function guildOrFail(id) {
  if (!/^\d{17,20}$/.test(String(id || ''))) { const e = new Error('Invalid Discord server ID.'); e.statusCode = 400; throw e; }
  const guild = client.guilds.cache.get(id);
  if (!guild) { const e = new Error('The bot is not installed in this server.'); e.statusCode = 404; throw e; }
  return guild;
}
function configView(c) {
  return { welcomeEnabled: c.welcomeEnabled, welcomeChannelId: c.welcomeChannelId, welcomeMessage: c.welcomeMessage,
    hasWelcomeImage: Boolean(c.welcomeImagePath), supportEnabled: c.supportEnabled, supportRoleId: c.supportRoleId,
    supportWaitSeconds: c.supportWaitSeconds, supportAutoReply: c.supportAutoReply };
}
function expandMessage(text, member) {
  return String(text || '').slice(0, 1800).replaceAll('{user}', '<@' + member.id + '>')
    .replaceAll('{username}', member.user.username).replaceAll('{server}', member.guild.name)
    .replaceAll('{memberCount}', String(member.guild.memberCount || 0));
}
async function buildWelcome(member, c) {
  const width = 1200, height = 480, canvas = createCanvas(width, height), ctx = canvas.getContext('2d');
  let custom = false;
  if (c.welcomeImagePath) {
    try {
      const img = await loadImage(await fs.readFile(c.welcomeImagePath));
      const scale = Math.max(width / img.width, height / img.height), w = img.width * scale, h = img.height * scale;
      ctx.drawImage(img, (width - w) / 2, (height - h) / 2, w, h); custom = true;
    } catch (e) { app.log.warn({ err: e }, 'Unable to read welcome background'); }
  }
  if (!custom) {
    const g = ctx.createLinearGradient(0, 0, width, height);
    g.addColorStop(0, '#10152c'); g.addColorStop(0.55, '#263f68'); g.addColorStop(1, '#6b3f73');
    ctx.fillStyle = g; ctx.fillRect(0, 0, width, height);
    for (let i = 0; i < 20; i++) { ctx.beginPath(); ctx.arc((i * 197) % width, (i * 113) % height, 25 + (i % 4) * 17, 0, Math.PI * 2); ctx.fillStyle = 'rgba(255,255,255,0.05)'; ctx.fill(); }
  }
  const shade = ctx.createLinearGradient(0, 0, 0, height);
  shade.addColorStop(0, 'rgba(5,10,22,0.04)'); shade.addColorStop(1, 'rgba(5,10,22,0.78)');
  ctx.fillStyle = shade; ctx.fillRect(0, 0, width, height);
  const avatar = await loadImage(member.user.displayAvatarURL({ extension: 'png', size: 256 }));
  ctx.save(); ctx.beginPath(); ctx.arc(600, 155, 92, 0, Math.PI * 2); ctx.clip(); ctx.drawImage(avatar, 508, 63, 184, 184); ctx.restore();
  ctx.strokeStyle = '#fff'; ctx.lineWidth = 8; ctx.beginPath(); ctx.arc(600, 155, 96, 0, Math.PI * 2); ctx.stroke();
  ctx.textAlign = 'center'; ctx.fillStyle = '#fff'; ctx.font = 'bold 58px sans-serif'; ctx.fillText('مرحباً بك', 600, 315, 1100);
  ctx.font = 'bold 34px sans-serif'; ctx.fillText(member.displayName || member.user.username, 600, 370, 1100);
  ctx.font = '22px sans-serif'; ctx.fillStyle = 'rgba(255,255,255,0.9)'; ctx.fillText(member.guild.name, 600, 425, 1100);
  return canvas.toBuffer('image/png');
}
function isStaff(member, c) {
  if (!member || member.user.bot) return false;
  if (member.permissions.has(PermissionFlagsBits.Administrator) || member.permissions.has(PermissionFlagsBits.ManageGuild)) return true;
  if (c.supportRoleId && member.roles.cache.has(c.supportRoleId)) return true;
  return member.roles.cache.some(role => /admin|staff|support|moderator|إدارة|ادارة|مشرف|دعم/i.test(role.name));
}
function mentionedStaff(message, c) {
  const role = message.mentions.roles.some(r => c.supportRoleId ? r.id === c.supportRoleId : /admin|staff|support|moderator|إدارة|ادارة|مشرف|دعم/i.test(r.name));
  const user = message.mentions.members.some(m => isStaff(m, c));
  return role || user;
}
async function staffReplied(original, c) {
  const messages = await original.channel.messages.fetch({ limit: 100, after: original.id });
  return messages.some(m => !m.author.bot && isStaff(m.member, c) && (m.content.trim().length > 0 || m.attachments.size > 0));
}
function scheduleFallback(message, c) {
  const key = message.guild.id + ':' + message.channel.id + ':' + message.id;
  if (timers.has(key)) return;
  const wait = Math.max(10, Math.min(600, Number(c.supportWaitSeconds) || 45)) * 1000;
  const timer = setTimeout(async function () {
    timers.delete(key);
    try {
      const fresh = cfg(message.guild.id);
      if (!fresh.supportEnabled || await staffReplied(message, fresh)) return;
      const cooldownKey = message.guild.id + ':' + message.channel.id + ':' + message.author.id;
      const now = Date.now();
      if (now - (lastFallback.get(cooldownKey) || 0) < 60000) return;
      await message.reply({ content: fresh.supportAutoReply, allowedMentions: { repliedUser: false } });
      lastFallback.set(cooldownKey, now);
    } catch (e) { app.log.warn({ err: e }, 'Automatic support reply failed'); }
  }, wait);
  timer.unref(); timers.set(key, timer);
}
async function saveDiscordImage(message) {
  const file = message.attachments.first();
  if (!file) throw new Error('أرفق صورة مع الأمر.');
  if (!/^image\/(png|jpeg|webp|gif)$/i.test(file.contentType || '')) throw new Error('الصيغ المدعومة PNG وJPG وWEBP وGIF.');
  if (file.size > 8 * 1024 * 1024) throw new Error('حجم الصورة الأقصى 8 ميجابايت.');
  const response = await fetch(file.url);
  if (!response.ok) throw new Error('تعذر تنزيل الصورة.');
  const ext = (file.contentType || '').split('/')[1].replace('jpeg', 'jpg');
  const imagePath = path.join(IMAGE_DIR, message.guild.id + '.' + ext);
  await fs.writeFile(imagePath, Buffer.from(await response.arrayBuffer()), { mode: 0o600 });
  return setCfg(message.guild.id, { welcomeImagePath: imagePath });
}
async function commandHandler(message) {
  if (!message.guild || message.author.bot) return;
  const body = String(message.content || '').trim(), command = body.split(/\s+/)[0].toLowerCase();
  const commands = ['!مساعدة-عقار','!ترحيب','!صورة-ترحيب','!دعم-إدارة','!مهلة-الدعم','!رد-الدعم','!تشغيل-الترحيب','!تعطيل-الترحيب','!تشغيل-الدعم','!تعطيل-الدعم'];
  if (!commands.includes(command)) return;
  if (!message.member.permissions.has(PermissionFlagsBits.ManageGuild)) return message.reply({ content: 'تحتاج صلاحية إدارة السيرفر لاستخدام هذا الأمر.', allowedMentions: { repliedUser: false } });
  const args = body.slice(command.length).trim();
  let c = cfg(message.guild.id);
  if (command === '!مساعدة-عقار') return message.reply({ content: [
    '**أوامر عقار الرياض**',
    '!ترحيب #قناة [النص] وارفق صورة خلفية مع الأمر.',
    '!صورة-ترحيب وارفق صورة جديدة.',
    '!تشغيل-الترحيب / !تعطيل-الترحيب',
    '!دعم-إدارة @رتبة',
    '!مهلة-الدعم 45 (من 10 إلى 600 ثانية)',
    '!رد-الدعم النص',
    '!تشغيل-الدعم / !تعطيل-الدعم'
  ].join('\n'), allowedMentions: { repliedUser: false } });
  if (command === '!ترحيب') {
    const channel = message.mentions.channels.first(), text = args.replace(/<#\d{17,20}>/, '').trim();
    const patch = { welcomeEnabled: true };
    if (channel) patch.welcomeChannelId = channel.id;
    if (text) patch.welcomeMessage = text.slice(0, 1800);
    c = await setCfg(message.guild.id, patch);
    if (message.attachments.size) c = await saveDiscordImage(message);
    return message.reply({ content: 'تم حفظ إعدادات الترحيب.' + (channel ? ' القناة: ' + channel : '') + (c.welcomeImagePath ? ' تم حفظ الخلفية.' : ''), allowedMentions: { repliedUser: false } });
  }
  if (command === '!صورة-ترحيب') {
    c = await saveDiscordImage(message);
    return message.reply({ content: 'تم تحديث صورة الترحيب.', allowedMentions: { repliedUser: false } });
  }
  if (command === '!دعم-إدارة') {
    const role = message.mentions.roles.first();
    if (!role) return message.reply({ content: 'استخدم: !دعم-إدارة @رتبة الإدارة', allowedMentions: { repliedUser: false } });
    await setCfg(message.guild.id, { supportRoleId: role.id, supportEnabled: true });
    return message.reply({ content: 'تم تحديد رتبة الإدارة لمراقبة المناداة.', allowedMentions: { repliedUser: false } });
  }
  if (command === '!مهلة-الدعم') {
    const seconds = Number(args);
    if (!Number.isInteger(seconds) || seconds < 10 || seconds > 600) return message.reply({ content: 'حدد مدة بين 10 و600 ثانية.', allowedMentions: { repliedUser: false } });
    await setCfg(message.guild.id, { supportWaitSeconds: seconds });
    return message.reply({ content: 'تم ضبط المهلة إلى ' + seconds + ' ثانية.', allowedMentions: { repliedUser: false } });
  }
  if (command === '!رد-الدعم') {
    if (!args) return message.reply({ content: 'اكتب نص الرد بعد الأمر.', allowedMentions: { repliedUser: false } });
    await setCfg(message.guild.id, { supportAutoReply: args.slice(0, 1800), supportEnabled: true });
    return message.reply({ content: 'تم حفظ الرد التلقائي.', allowedMentions: { repliedUser: false } });
  }
  if (command === '!تشغيل-الترحيب' || command === '!تعطيل-الترحيب') {
    await setCfg(message.guild.id, { welcomeEnabled: command === '!تشغيل-الترحيب' });
    return message.reply({ content: command === '!تشغيل-الترحيب' ? 'تم تشغيل الترحيب.' : 'تم تعطيل الترحيب.', allowedMentions: { repliedUser: false } });
  }
  if (command === '!تشغيل-الدعم' || command === '!تعطيل-الدعم') {
    await setCfg(message.guild.id, { supportEnabled: command === '!تشغيل-الدعم' });
    return message.reply({ content: command === '!تشغيل-الدعم' ? 'تم تشغيل الرد الاحتياطي.' : 'تم تعطيل الرد الاحتياطي.', allowedMentions: { repliedUser: false } });
  }
}
client.on('guildMemberAdd', async member => {
  try {
    const c = cfg(member.guild.id);
    if (!c.welcomeEnabled || !c.welcomeChannelId) return;
    const channel = await member.guild.channels.fetch(c.welcomeChannelId);
    if (!channel || !channel.isTextBased()) return;
    const image = await buildWelcome(member, c), file = new AttachmentBuilder(image, { name: 'welcome.png' });
    const embed = new EmbedBuilder().setColor(0x6478e8).setDescription(expandMessage(c.welcomeMessage, member)).setImage('attachment://welcome.png').setFooter({ text: member.guild.name }).setTimestamp();
    await channel.send({ embeds: [embed], files: [file], allowedMentions: { users: [member.id] } });
  } catch (e) { app.log.error({ err: e }, 'Welcome event failed'); }
});
client.on('messageCreate', async message => {
  try {
    if (!message.guild || message.author.bot) return;
    await commandHandler(message);
    const c = cfg(message.guild.id);
    if (c.supportEnabled && mentionedStaff(message, c)) scheduleFallback(message, c);
  } catch (e) { app.log.warn({ err: e }, 'Message event failed'); }
});
client.once('ready', () => app.log.info({ user: client.user.tag, guilds: client.guilds.cache.size }, 'Discord Gateway connected'));
client.on('error', e => app.log.error({ err: e }, 'Discord client error'));

app.addHook('onRequest', cors);
app.register(multipart, { limits: { files: 1, fileSize: 8 * 1024 * 1024 } });
app.get('/health', async () => ({ ok: true, service: 'aqaar-riyadh-discord-runtime', discordReady: client.isReady(), botUser: client.user ? client.user.tag : null, guildCount: client.guilds.cache.size, uptimeSeconds: Math.floor(process.uptime()) }));
app.get('/api/bot/guilds', { preHandler: auth }, async () => ({ guilds: Array.from(client.guilds.cache.values()).map(g => ({ id: g.id, name: g.name, icon: g.iconURL({ size: 128 }), memberCount: g.memberCount })) }));
app.get('/api/guilds/:guildId/config', { preHandler: auth }, async req => { guildOrFail(req.params.guildId); return { config: configView(cfg(req.params.guildId)) }; });
app.patch('/api/guilds/:guildId/config', { preHandler: auth }, async req => {
  guildOrFail(req.params.guildId);
  const b = req.body || {}, patch = {};
  if (typeof b.welcomeEnabled === 'boolean') patch.welcomeEnabled = b.welcomeEnabled;
  if (typeof b.welcomeChannelId === 'string') patch.welcomeChannelId = b.welcomeChannelId;
  if (typeof b.welcomeMessage === 'string') patch.welcomeMessage = b.welcomeMessage.slice(0, 1800);
  if (typeof b.supportEnabled === 'boolean') patch.supportEnabled = b.supportEnabled;
  if (typeof b.supportRoleId === 'string') patch.supportRoleId = b.supportRoleId;
  if (Number.isInteger(b.supportWaitSeconds)) patch.supportWaitSeconds = Math.max(10, Math.min(600, b.supportWaitSeconds));
  if (typeof b.supportAutoReply === 'string') patch.supportAutoReply = b.supportAutoReply.slice(0, 1800);
  return { ok: true, config: configView(await setCfg(req.params.guildId, patch)) };
});
app.post('/api/guilds/:guildId/welcome-image', { preHandler: auth }, async (req, reply) => {
  guildOrFail(req.params.guildId);
  const part = await req.file();
  if (!part) return reply.code(400).send({ ok: false, error: 'أرسل صورة في الحقل image.' });
  if (!/^image\/(png|jpeg|webp)$/.test(part.mimetype)) return reply.code(415).send({ ok: false, error: 'الصيغ المدعومة PNG وJPG وWEBP.' });
  const buffer = await part.toBuffer(), ext = part.mimetype.split('/')[1].replace('jpeg', 'jpg');
  const imagePath = path.join(IMAGE_DIR, req.params.guildId + '.' + ext);
  await fs.writeFile(imagePath, buffer, { mode: 0o600 });
  return { ok: true, config: configView(await setCfg(req.params.guildId, { welcomeImagePath: imagePath })) };
});
app.delete('/api/guilds/:guildId/welcome-image', { preHandler: auth }, async req => {
  guildOrFail(req.params.guildId);
  const c = cfg(req.params.guildId);
  if (c.welcomeImagePath) await fs.rm(c.welcomeImagePath, { force: true }).catch(() => {});
  return { ok: true, config: configView(await setCfg(req.params.guildId, { welcomeImagePath: '' })) };
});
app.setErrorHandler((e, req, reply) => { app.log.error({ err: e, url: req.url }, 'API error'); reply.code(e.statusCode || 500).send({ ok: false, error: e.message || 'Internal server error' }); });
async function main() {
  await fs.mkdir(IMAGE_DIR, { recursive: true });
  try { db = JSON.parse(await fs.readFile(CONFIG_FILE, 'utf8')); } catch (e) { if (e.code !== 'ENOENT') throw e; }
  await client.login(TOKEN);
  await app.listen({ host: '0.0.0.0', port: PORT });
  app.log.info({ port: PORT }, 'HTTP API started');
}
main().catch(e => { app.log.error(e); process.exit(1); });
process.on('SIGTERM', async () => { await app.close().catch(() => {}); client.destroy(); process.exit(0); });

import { Client, GatewayIntentBits, PermissionFlagsBits, EmbedBuilder, AttachmentBuilder } from "discord.js@14.22.1";
import { createCanvas, loadImage } from "@napi-rs/canvas@0.1.80";
import { mkdir, readFile, writeFile, rename, rm } from "node:fs/promises";
import { join } from "node:path";
import { timingSafeEqual } from "node:crypto";

const TOKEN = String(Bun.env.DISCORD_BOT_TOKEN || "").trim();
const API_SECRET = String(Bun.env.BOT_RUNTIME_SECRET || "").trim();
const DATA_DIR = String(Bun.env.DATA_DIR || "/data");
const IMAGE_DIR = join(DATA_DIR, "welcome");
const CONFIG_FILE = join(DATA_DIR, "guild-config.json");
const PORT = Number(Bun.env.PORT || 3000);
const ORIGINS = new Set(String(Bun.env.ALLOWED_ORIGINS || "https://discord-ai-manager-ar-linked.vercel.app,https://discord-ai-manager-ar.vercel.app").split(",").map(x => x.trim()).filter(Boolean));
if (!TOKEN) throw new Error("DISCORD_BOT_TOKEN is missing.");
if (API_SECRET.length < 32) throw new Error("BOT_RUNTIME_SECRET must contain at least 32 characters.");

const DEFAULTS = {
  welcomeEnabled: true,
  welcomeChannelId: "",
  welcomeMessage: "مرحباً {user} في {server}! أنت العضو رقم {memberCount}.",
  welcomeImagePath: "",
  supportEnabled: true,
  supportRoleId: "",
  supportWaitSeconds: 45,
  supportAutoReply: "وصل طلبك. لم يرد أحد من فريق الإدارة حتى الآن، لكن تم تنبيه الفريق لمتابعة رسالتك."
};
let db = { guilds: {} };
let saveQueue = Promise.resolve();
const timers = new Map();
const cooldowns = new Map();
const client = new Client({
  intents: [GatewayIntentBits.Guilds, GatewayIntentBits.GuildMembers, GatewayIntentBits.GuildMessages, GatewayIntentBits.MessageContent]
});

const corsHeaders = (origin) => {
  const h = new Headers();
  if (origin && ORIGINS.has(origin)) {
    h.set("Access-Control-Allow-Origin", origin);
    h.set("Vary", "Origin");
    h.set("Access-Control-Allow-Headers", "Authorization, Content-Type");
    h.set("Access-Control-Allow-Methods", "GET, PATCH, POST, DELETE, OPTIONS");
  }
  return h;
};
function secureEqual(a, b) {
  const x = Buffer.from(String(a));
  const y = Buffer.from(String(b));
  return x.length === y.length && timingSafeEqual(x, y);
}
function getConfig(guildId) {
  return Object.assign({}, DEFAULTS, db.guilds[guildId] || {});
}
async function persist() {
  saveQueue = saveQueue.then(async () => {
    const tmp = CONFIG_FILE + ".tmp";
    await writeFile(tmp, JSON.stringify(db, null, 2), { mode: 0o600 });
    await rename(tmp, CONFIG_FILE);
  });
  return saveQueue;
}
async function updateConfig(guildId, patch) {
  db.guilds[guildId] = Object.assign({}, getConfig(guildId), patch);
  await persist();
  return getConfig(guildId);
}
function fail(message, status = 400) {
  const e = new Error(message);
  e.status = status;
  throw e;
}
function getGuild(guildId) {
  if (!/^\d{17,20}$/.test(String(guildId || ""))) fail("Invalid Discord server ID.");
  const guild = client.guilds.cache.get(guildId);
  if (!guild) fail("The bot is not installed in this server.", 404);
  return guild;
}
function configView(c) {
  return {
    welcomeEnabled: c.welcomeEnabled,
    welcomeChannelId: c.welcomeChannelId,
    welcomeMessage: c.welcomeMessage,
    hasWelcomeImage: Boolean(c.welcomeImagePath),
    supportEnabled: c.supportEnabled,
    supportRoleId: c.supportRoleId,
    supportWaitSeconds: c.supportWaitSeconds,
    supportAutoReply: c.supportAutoReply
  };
}
function formatWelcome(text, member) {
  return String(text || "").slice(0, 1800)
    .replaceAll("{user}", "<@" + member.id + ">")
    .replaceAll("{username}", member.user.username)
    .replaceAll("{server}", member.guild.name)
    .replaceAll("{memberCount}", String(member.guild.memberCount || 0));
}
async function makeWelcomeCard(member, c) {
  if (c.welcomeImagePath) {
    const imagePath = String(c.welcomeImagePath);
    const extension = imagePath.toLowerCase().split(".").pop();
    const normalizedExtension = extension === "jpeg" ? "jpg" : extension;
    if (!["png", "jpg", "webp", "gif"].includes(normalizedExtension)) {
      throw new Error("Unsupported welcome image format.");
    }
    return {
      buffer: await readFile(imagePath),
      filename: "welcome." + normalizedExtension
    };
  }
  const width = 1200, height = 480;
  const canvas = createCanvas(width, height);
  const ctx = canvas.getContext("2d");
  let custom = false;
  if (c.welcomeImagePath) {
    try {
      const img = await loadImage(await readFile(c.welcomeImagePath));
      const scale = Math.max(width / img.width, height / img.height);
      const w = img.width * scale, h = img.height * scale;
      ctx.drawImage(img, (width - w) / 2, (height - h) / 2, w, h);
      custom = true;
    } catch {}
  }
  if (!custom) {
    const g = ctx.createLinearGradient(0, 0, width, height);
    g.addColorStop(0, "#10152c");
    g.addColorStop(0.55, "#263f68");
    g.addColorStop(1, "#6b3f73");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, width, height);
    for (let i = 0; i < 20; i++) {
      ctx.beginPath();
      ctx.arc((i * 197) % width, (i * 113) % height, 25 + (i % 4) * 17, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(255,255,255,0.05)";
      ctx.fill();
    }
  }
  const shade = ctx.createLinearGradient(0, 0, 0, height);
  shade.addColorStop(0, "rgba(5,10,22,0.04)");
  shade.addColorStop(1, "rgba(5,10,22,0.78)");
  ctx.fillStyle = shade;
  ctx.fillRect(0, 0, width, height);
  const avatar = await loadImage(member.user.displayAvatarURL({ extension: "png", size: 256 }));
  ctx.save();
  ctx.beginPath();
  ctx.arc(600, 155, 92, 0, Math.PI * 2);
  ctx.clip();
  ctx.drawImage(avatar, 508, 63, 184, 184);
  ctx.restore();
  ctx.strokeStyle = "#ffffff";
  ctx.lineWidth = 8;
  ctx.beginPath();
  ctx.arc(600, 155, 96, 0, Math.PI * 2);
  ctx.stroke();
  ctx.textAlign = "center";
  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 58px sans-serif";
  ctx.fillText("مرحباً بك", 600, 315, 1100);
  ctx.font = "bold 34px sans-serif";
  ctx.fillText(member.displayName || member.user.username, 600, 370, 1100);
  ctx.font = "22px sans-serif";
  ctx.fillStyle = "rgba(255,255,255,0.9)";
  ctx.fillText(member.guild.name, 600, 425, 1100);
  return { buffer: canvas.toBuffer("image/png"), filename: "welcome.png" };
}
function isStaff(member, c) {
  if (!member || member.user.bot) return false;
  if (member.permissions.has(PermissionFlagsBits.Administrator) || member.permissions.has(PermissionFlagsBits.ManageGuild)) return true;
  if (c.supportRoleId && member.roles.cache.has(c.supportRoleId)) return true;
  return member.roles.cache.some(role => /admin|staff|support|moderator|إدارة|ادارة|مشرف|دعم/i.test(role.name));
}
function mentionsStaff(message, c) {
  const roleMatch = message.mentions.roles.some(role =>
    c.supportRoleId ? role.id === c.supportRoleId : /admin|staff|support|moderator|إدارة|ادارة|مشرف|دعم/i.test(role.name)
  );
  const userMatch = message.mentions.members.some(member => isStaff(member, c));
  return roleMatch || userMatch;
}
async function hasStaffReplied(original, c) {
  const messages = await original.channel.messages.fetch({ limit: 100, after: original.id });
  for (const msg of messages.values()) {
    if (msg.author.bot) continue;
    let member = msg.member;
    if (!member) member = await original.guild.members.fetch(msg.author.id).catch(() => null);
    if (isStaff(member, c) && (msg.content.trim() || msg.attachments.size)) return true;
  }
  return false;
}
function scheduleFallback(message, c) {
  const key = message.guild.id + ":" + message.channel.id + ":" + message.id;
  if (timers.has(key)) return;
  const seconds = Math.max(10, Math.min(600, Number(c.supportWaitSeconds) || 45));
  const timer = setTimeout(async () => {
    timers.delete(key);
    try {
      const current = getConfig(message.guild.id);
      if (!current.supportEnabled || await hasStaffReplied(message, current)) return;
      const cooldownKey = message.guild.id + ":" + message.channel.id + ":" + message.author.id;
      const now = Date.now();
      if (now - (cooldowns.get(cooldownKey) || 0) < 60000) return;
      await message.reply({ content: current.supportAutoReply, allowedMentions: { repliedUser: false } });
      cooldowns.set(cooldownKey, now);
    } catch (e) {
      console.error("Auto-support error:", e);
    }
  }, seconds * 1000);
  timer.unref?.();
  timers.set(key, timer);
}
async function saveDiscordImage(message) {
  const file = message.attachments.first();
  if (!file) throw new Error("أرفق صورة مع الأمر.");
  if (!/^image\/(png|jpeg|webp|gif)$/i.test(file.contentType || "")) throw new Error("الصيغ المدعومة PNG وJPG وWEBP وGIF.");
  if (file.size > 8 * 1024 * 1024) throw new Error("حجم الصورة الأقصى 8 ميجابايت.");
  const response = await fetch(file.url);
  if (!response.ok) throw new Error("تعذر تنزيل الصورة.");
  const ext = (file.contentType || "").split("/")[1].replace("jpeg", "jpg");
  const imagePath = join(IMAGE_DIR, message.guild.id + "." + ext);
  await writeFile(imagePath, Buffer.from(await response.arrayBuffer()), { mode: 0o600 });
  return updateConfig(message.guild.id, { welcomeImagePath: imagePath });
}
async function commands(message) {
  if (!message.guild || message.author.bot) return;
  const content = String(message.content || "").trim();
  const command = content.split(/\s+/)[0].toLowerCase();
  const known = ["!مساعدة-عقار", "!ترحيب", "!صورة-ترحيب", "!دعم-إدارة", "!مهلة-الدعم", "!رد-الدعم", "!تشغيل-الترحيب", "!تعطيل-الترحيب", "!تشغيل-الدعم", "!تعطيل-الدعم"];
  if (!known.includes(command)) return;
  if (!message.member?.permissions.has(PermissionFlagsBits.ManageGuild)) {
    await message.reply({ content: "تحتاج صلاحية إدارة السيرفر لاستخدام هذا الأمر.", allowedMentions: { repliedUser: false } });
    return;
  }
  const args = content.slice(command.length).trim();
  let c = getConfig(message.guild.id);
  if (command === "!مساعدة-عقار") {
    await message.reply({ content: [
      "**أوامر عقار الرياض**",
      "!ترحيب #قناة [النص] مع إرفاق صورة خلفية.",
      "!صورة-ترحيب مع إرفاق صورة جديدة.",
      "!تشغيل-الترحيب / !تعطيل-الترحيب",
      "!دعم-إدارة @رتبة",
      "!مهلة-الدعم 45 (10 إلى 600 ثانية)",
      "!رد-الدعم النص",
      "!تشغيل-الدعم / !تعطيل-الدعم"
    ].join("\n"), allowedMentions: { repliedUser: false } });
    return;
  }
  if (command === "!ترحيب") {
    const channel = message.mentions.channels.first();
    const text = args.replace(/<#\d{17,20}>/, "").trim();
    const patch: Record<string, unknown> = { welcomeEnabled: true };
    if (channel) patch.welcomeChannelId = channel.id;
    if (text) patch.welcomeMessage = text.slice(0, 1800);
    c = await updateConfig(message.guild.id, patch);
    if (message.attachments.size) c = await saveDiscordImage(message);
    await message.reply({ content: "تم حفظ إعدادات الترحيب." + (channel ? " القناة: " + channel : "") + (c.welcomeImagePath ? " تم حفظ الخلفية." : ""), allowedMentions: { repliedUser: false } });
    return;
  }
  if (command === "!صورة-ترحيب") {
    await saveDiscordImage(message);
    await message.reply({ content: "تم تحديث صورة الترحيب.", allowedMentions: { repliedUser: false } });
    return;
  }
  if (command === "!دعم-إدارة") {
    const role = message.mentions.roles.first();
    if (!role) {
      await message.reply({ content: "استخدم: !دعم-إدارة @رتبة الإدارة", allowedMentions: { repliedUser: false } });
      return;
    }
    await updateConfig(message.guild.id, { supportRoleId: role.id, supportEnabled: true });
    await message.reply({ content: "تم تحديد رتبة الإدارة لمراقبة المناداة.", allowedMentions: { repliedUser: false } });
    return;
  }
  if (command === "!مهلة-الدعم") {
    const seconds = Number(args);
    if (!Number.isInteger(seconds) || seconds < 10 || seconds > 600) {
      await message.reply({ content: "حدد مدة بين 10 و600 ثانية.", allowedMentions: { repliedUser: false } });
      return;
    }
    await updateConfig(message.guild.id, { supportWaitSeconds: seconds });
    await message.reply({ content: "تم ضبط المهلة إلى " + seconds + " ثانية.", allowedMentions: { repliedUser: false } });
    return;
  }
  if (command === "!رد-الدعم") {
    if (!args) {
      await message.reply({ content: "اكتب نص الرد بعد الأمر.", allowedMentions: { repliedUser: false } });
      return;
    }
    await updateConfig(message.guild.id, { supportAutoReply: args.slice(0, 1800), supportEnabled: true });
    await message.reply({ content: "تم حفظ الرد التلقائي.", allowedMentions: { repliedUser: false } });
    return;
  }
  if (command === "!تشغيل-الترحيب" || command === "!تعطيل-الترحيب") {
    await updateConfig(message.guild.id, { welcomeEnabled: command === "!تشغيل-الترحيب" });
    await message.reply({ content: command === "!تشغيل-الترحيب" ? "تم تشغيل الترحيب." : "تم تعطيل الترحيب.", allowedMentions: { repliedUser: false } });
    return;
  }
  if (command === "!تشغيل-الدعم" || command === "!تعطيل-الدعم") {
    await updateConfig(message.guild.id, { supportEnabled: command === "!تشغيل-الدعم" });
    await message.reply({ content: command === "!تشغيل-الدعم" ? "تم تشغيل الرد الاحتياطي." : "تم تعطيل الرد الاحتياطي.", allowedMentions: { repliedUser: false } });
  }
}

client.on("guildMemberAdd", async member => {
  try {
    const c = getConfig(member.guild.id);
    if (!c.welcomeEnabled || !c.welcomeChannelId) return;
    const channel = await member.guild.channels.fetch(c.welcomeChannelId);
    if (!channel?.isTextBased()) return;
    const image = await makeWelcomeCard(member, c);
    const file = new AttachmentBuilder(image.buffer, { name: image.filename });
    const embed = new EmbedBuilder()
      .setColor(0x6478e8)
      .setImage("attachment://" + image.filename)
      .setFooter({ text: member.guild.name })
      .setTimestamp();
    await channel.send({
      content: formatWelcome(c.welcomeMessage, member),
      embeds: [embed],
      files: [file],
      allowedMentions: { users: [member.id] }
    });
  } catch (e) {
    console.error("Welcome event failed:", e);
  }
});
client.on("messageCreate", async message => {
  try {
    if (!message.guild || message.author.bot) return;
    await commands(message);
    const c = getConfig(message.guild.id);
    if (c.supportEnabled && mentionsStaff(message, c)) scheduleFallback(message, c);
  } catch (e) {
    console.error("Message event failed:", e);
  }
});
client.once("ready", () => console.log("Discord Gateway connected:", client.user?.tag, "guilds:", client.guilds.cache.size));
client.on("error", e => console.error("Discord client error:", e));

await mkdir(IMAGE_DIR, { recursive: true });
try {
  db = JSON.parse(await readFile(CONFIG_FILE, "utf8"));
  if (!db || typeof db !== "object" || !db.guilds) db = { guilds: {} };
} catch (e) {
  if ((e as NodeJS.ErrnoException).code !== "ENOENT") throw e;
}
await client.login(TOKEN);

Bun.serve({
  port: PORT,
  hostname: "0.0.0.0",
  async fetch(request) {
    const url = new URL(request.url);
    const origin = request.headers.get("origin") || "";
    const headers = corsHeaders(origin);
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers });
    const json = (data: unknown, status = 200) => new Response(JSON.stringify(data), { status, headers: new Headers([...headers, ["Content-Type", "application/json; charset=utf-8"], ["Cache-Control", "no-store"]]) });
    const unauthorized = () => json({ ok: false, error: "Unauthorized" }, 401);
    const auth = () => {
      const h = request.headers.get("authorization") || "";
      const supplied = h.startsWith("Bearer ") ? h.slice(7) : "";
      return secureEqual(supplied, API_SECRET);
    };
    try {
      if (url.pathname === "/health" && request.method === "GET") {
        return json({ ok: true, service: "aqaar-riyadh-discord-runtime", discordReady: client.isReady(), botUser: client.user?.tag || null, guildCount: client.guilds.cache.size, uptimeSeconds: Math.floor(process.uptime()) });
      }
      if (!auth()) return unauthorized();
      if (url.pathname === "/api/bot/guilds" && request.method === "GET") {
        return json({ guilds: Array.from(client.guilds.cache.values()).map(g => ({ id: g.id, name: g.name, icon: g.iconURL({ size: 128 }), memberCount: g.memberCount })) });
      }
      const match = url.pathname.match(/^\/api\/guilds\/(\d{17,20})\/(config|welcome-image)$/);
      if (match) {
        const guildId = match[1];
        getGuild(guildId);
        if (match[2] === "config" && request.method === "GET") return json({ config: configView(getConfig(guildId)) });
        if (match[2] === "config" && request.method === "PATCH") {
          const body = await request.json();
          const patch: Record<string, unknown> = {};
          if (typeof body.welcomeEnabled === "boolean") patch.welcomeEnabled = body.welcomeEnabled;
          if (typeof body.welcomeChannelId === "string") patch.welcomeChannelId = body.welcomeChannelId;
          if (typeof body.welcomeMessage === "string") patch.welcomeMessage = body.welcomeMessage.slice(0, 1800);
          if (typeof body.supportEnabled === "boolean") patch.supportEnabled = body.supportEnabled;
          if (typeof body.supportRoleId === "string") patch.supportRoleId = body.supportRoleId;
          if (Number.isInteger(body.supportWaitSeconds)) patch.supportWaitSeconds = Math.max(10, Math.min(600, body.supportWaitSeconds));
          if (typeof body.supportAutoReply === "string") patch.supportAutoReply = body.supportAutoReply.slice(0, 1800);
          return json({ ok: true, config: configView(await updateConfig(guildId, patch)) });
        }
        if (match[2] === "welcome-image" && request.method === "POST") {
          const form = await request.formData();
          const image = form.get("image");
          if (!(image instanceof File) || !image.size) return json({ ok: false, error: "أرسل صورة ضمن الحقل image." }, 400);
          if (!["image/png", "image/jpeg", "image/webp", "image/gif"].includes(image.type)) return json({ ok: false, error: "الصيغ المدعومة PNG وJPG وWEBP وGIF." }, 415);
          if (image.size > 8 * 1024 * 1024) return json({ ok: false, error: "حجم الصورة الأقصى 8 ميجابايت." }, 413);
          const ext = image.type.split("/")[1].replace("jpeg", "jpg");
          const imagePath = join(IMAGE_DIR, guildId + "." + ext);
          await writeFile(imagePath, Buffer.from(await image.arrayBuffer()), { mode: 0o600 });
          return json({ ok: true, config: configView(await updateConfig(guildId, { welcomeImagePath: imagePath })) });
        }
        if (match[2] === "welcome-image" && request.method === "DELETE") {
          const current = getConfig(guildId);
          if (current.welcomeImagePath) await rm(current.welcomeImagePath, { force: true }).catch(() => {});
          return json({ ok: true, config: configView(await updateConfig(guildId, { welcomeImagePath: "" })) });
        }
      }
      return json({ ok: false, error: "Not found" }, 404);
    } catch (e) {
      const status = Number((e as { status?: number }).status || 500);
      console.error("Runtime HTTP error:", e);
      return json({ ok: false, error: e instanceof Error ? e.message : "Internal server error" }, status);
    }
  }
});
console.log("Aqaar Riyadh Discord runtime HTTP server listening on", PORT);

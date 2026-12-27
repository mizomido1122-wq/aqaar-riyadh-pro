const crypto = require("crypto");

function send(res, status, body) {
  res.status(status).json(body);
}

function authorized(req) {
  const expected = process.env.DASHBOARD_PASSWORD || "";
  const header = String(req.headers.authorization || "");
  const supplied = header.replace(/^Bearer\s+/i, "");
  if (!expected || !supplied) return false;
  const a = Buffer.from(expected);
  const b = Buffer.from(supplied);
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}

module.exports = async function handler(req, res) {
  if (req.method !== "POST") return send(res, 405, { error: "Method not allowed" });
  if (!authorized(req)) return send(res, 401, { error: "سجّل دخول الإدارة أولاً." });

  const token = process.env.DISCORD_BOT_TOKEN;
  if (!token) return send(res, 503, { error: "إعداد DISCORD_BOT_TOKEN غير موجود في Vercel." });

  try {
    const body = typeof req.body === "string" ? JSON.parse(req.body) : (req.body || {});
    const guildId = String(body.guildId || "");
    const kind = String(body.kind || "");
    const name = String(body.name || "").trim().toLowerCase();
    const image = String(body.image || "");
    const description = String(body.description || name).slice(0, 100);
    const tags = String(body.tags || "✨").slice(0, 200);

    if (!/^\d{17,20}$/.test(guildId)) return send(res, 400, { error: "معرّف السيرفر غير صحيح." });
    if (!["emoji", "sticker"].includes(kind)) return send(res, 400, { error: "نوع العنصر غير مدعوم." });
    if (!/^[a-z0-9_]{2,32}$/.test(name)) return send(res, 400, { error: "الاسم يجب أن يكون من 2 إلى 32 حرفاً إنجليزياً أو رقماً أو _ ." });

    const match = image.match(/^data:(image\/(?:png|jpeg|webp));base64,([A-Za-z0-9+/=]+)$/);
    if (!match) return send(res, 400, { error: "الصورة يجب أن تكون PNG أو JPEG أو WEBP صالحة." });
    const mime = match[1];
    const bytes = Buffer.from(match[2], "base64");
    const limit = kind === "emoji" ? 256 * 1024 : 512 * 1024;
    if (!bytes.length || bytes.length > limit) {
      return send(res, 413, { error: kind === "emoji" ? "حجم الإيموجي أكبر من 256 كيلوبايت." : "حجم الملصق أكبر من 512 كيلوبايت." });
    }

    const base = "https://discord.com/api/v10";
    const guildResponse = await fetch(base + "/guilds/" + guildId, {
      headers: { Authorization: "Bot " + token }
    });
    const guildData = await guildResponse.json().catch(() => ({}));
    if (!guildResponse.ok) {
      return send(res, guildResponse.status === 429 ? 429 : 400, {
        error: guildData.message || "لا يستطيع البوت الوصول إلى هذا السيرفر.",
        retry_after: guildData.retry_after
      });
    }

    let discordResponse;
    if (kind === "emoji") {
      discordResponse = await fetch(base + "/guilds/" + guildId + "/emojis", {
        method: "POST",
        headers: {
          Authorization: "Bot " + token,
          "Content-Type": "application/json"
        },
        body: JSON.stringify({ name, image: image })
      });
    } else {
      const form = new FormData();
      form.set("name", name);
      form.set("description", description || name);
      form.set("tags", tags || "✨");
      form.set("file", new Blob([bytes], { type: mime }), name + ".png");
      discordResponse = await fetch(base + "/guilds/" + guildId + "/stickers", {
        method: "POST",
        headers: { Authorization: "Bot " + token },
        body: form
      });
    }

    const result = await discordResponse.json().catch(() => ({}));
    if (!discordResponse.ok) {
      const retry = Number(result.retry_after || 0);
      return send(res, discordResponse.status === 429 ? 429 : 400, {
        error: result.message || "رفض Discord رفع العنصر. تأكد من صلاحية Manage Expressions وحدود السيرفر.",
        retry_after: retry || undefined,
        code: result.code
      });
    }

    return send(res, 200, {
      ok: true,
      kind,
      asset: result,
      message: kind === "emoji" ? "تم إنشاء الإيموجي في السيرفر." : "تم إنشاء الملصق في السيرفر."
    });
  } catch (error) {
    return send(res, 500, { error: error.message || "حدث خطأ أثناء رفع العنصر." });
  }
};

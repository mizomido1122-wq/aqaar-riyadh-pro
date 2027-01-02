from pathlib import Path
import io
import time

path = Path("/app/aqaar/cogs/game_community.py")
s = path.read_text(encoding="utf-8")

def once(old, new, label):
    global s
    count = s.count(old)
    if count == 0 and new in s:
        return
    if count != 1:
        raise RuntimeError(f"REX controls anchor {label}: {count}")
    s = s.replace(old, new, 1)


extra = r'''
def make_rex_status_check_gif() -> bytes:
    import math
    frames = []
    for index in range(8):
        image = Image.new("RGB", (128, 128), (9, 28, 24))
        draw = ImageDraw.Draw(image, "RGBA")
        pulse = 2 + int(5 * (0.5 + 0.5 * math.sin(index * math.pi / 4)))
        draw.ellipse((12-pulse, 12-pulse, 116+pulse, 116+pulse),
                     fill=(30, 150, 92, 255), outline=(151, 255, 196, 255), width=4)
        draw.ellipse((22, 22, 106, 106), fill=(31, 190, 111, 255),
                     outline=(220, 255, 229, 255), width=3)
        draw.line([(34, 66), (54, 84), (96, 42)], fill=(255, 255, 255, 255),
                  width=14, joint="curve")
        frames.append(image)
    output = io.BytesIO()
    frames[0].save(output, format="GIF", save_all=True,
                   append_images=frames[1:], duration=140, loop=0,
                   disposal=2, optimize=True)
    return output.getvalue()


def make_rex_random_emoji():
    import random
    import math
    style = random.SystemRandom().choice((
        "slime", "diamond", "fire", "frog", "crown", "heart",
        "sword", "ghost", "star", "creeper", "potion", "tnt",
    ))
    palettes = (
        ((80, 224, 135, 255), (214, 255, 220, 255)),
        ((81, 180, 255, 255), (222, 247, 255, 255)),
        ((255, 111, 72, 255), (255, 218, 111, 255)),
        ((174, 120, 255, 255), (244, 225, 255, 255)),
        ((255, 105, 164, 255), (255, 224, 239, 255)),
        ((255, 190, 61, 255), (255, 244, 178, 255)),
    )
    primary, light = random.SystemRandom().choice(palettes)
    image = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(image, "RGBA")
    d.ellipse((5, 5, 123, 123), fill=(13, 19, 37, 255),
              outline=(255, 255, 255, 245), width=5)
    d.ellipse((12, 12, 116, 116), fill=primary,
              outline=(255, 255, 255, 210), width=3)
    if style in ("diamond", "star"):
        if style == "diamond":
            points = [(64, 18), (104, 64), (64, 110), (24, 64)]
        else:
            points = []
            for i in range(10):
                angle = -math.pi / 2 + math.pi * i / 5
                radius = 45 if i % 2 == 0 else 20
                points.append((64 + radius * math.cos(angle), 64 + radius * math.sin(angle)))
        d.polygon(points, fill=light, outline=(255, 255, 255, 255))
        d.line((36, 45, 53, 62), fill=(255, 255, 255, 190), width=5)
    elif style == "sword":
        d.polygon([(61, 15), (91, 41), (60, 91), (43, 75)], fill=light,
                  outline=(255, 255, 255, 255))
        d.line((42, 78, 81, 101), fill=(69, 40, 29, 255), width=11)
        d.line((36, 73, 61, 96), fill=(255, 224, 146, 255), width=7)
    elif style == "crown":
        d.polygon([(22, 85), (18, 38), (45, 58), (64, 23),
                   (83, 58), (110, 38), (106, 85)], fill=light,
                  outline=(255, 255, 255, 255))
        d.rectangle((25, 84, 103, 102), fill=(255, 210, 105, 255),
                    outline=(255, 255, 255, 255), width=3)
    elif style == "heart":
        d.polygon([(64, 107), (20, 63), (22, 42), (38, 28), (53, 33),
                   (64, 47), (75, 33), (91, 28), (106, 42), (108, 63)],
                  fill=light, outline=(255, 255, 255, 255))
    elif style in ("fire", "tnt", "potion"):
        if style == "potion":
            d.rounded_rectangle((41, 40, 87, 105), radius=13, fill=light,
                                outline=(255, 255, 255, 255), width=4)
            d.rectangle((53, 22, 75, 43), fill=(225, 195, 137, 255),
                        outline=(255, 255, 255, 255), width=3)
            d.arc((50, 60, 79, 91), 5, 175, fill=primary, width=8)
        elif style == "tnt":
            d.rounded_rectangle((28, 32, 100, 100), radius=10, fill=(226, 54, 61, 255),
                                outline=(255, 255, 255, 255), width=5)
            d.text((64, 68), "TNT", font=_font(30), fill=(255, 255, 255, 255), anchor="mm")
        else:
            d.polygon([(64, 15), (93, 50), (98, 78), (78, 108),
                       (48, 108), (28, 83), (41, 58), (52, 75)],
                      fill=light, outline=(255, 255, 255, 255))
            d.polygon([(64, 56), (80, 80), (64, 96), (49, 80)], fill=primary)
    else:
        d.ellipse((28, 28, 100, 103), fill=light,
                  outline=(255, 255, 255, 255), width=4)
        if style == "frog":
            d.ellipse((27, 20, 59, 56), fill=light, outline=(255, 255, 255, 255), width=3)
            d.ellipse((69, 20, 101, 56), fill=light, outline=(255, 255, 255, 255), width=3)
        elif style == "ghost":
            d.polygon([(30, 83), (19, 108), (45, 98), (64, 113),
                       (83, 98), (109, 108), (98, 83)], fill=light)
        elif style == "creeper":
            d.rectangle((42, 48, 55, 66), fill=(15, 29, 35, 255))
            d.rectangle((73, 48, 86, 66), fill=(15, 29, 35, 255))
            d.polygon([(55, 70), (73, 70), (73, 86), (84, 86),
                       (84, 96), (44, 96), (44, 86), (55, 86)],
                      fill=(15, 29, 35, 255))
        else:
            d.ellipse((43, 53, 56, 72), fill=(18, 24, 38, 255))
            d.ellipse((72, 53, 85, 72), fill=(18, 24, 38, 255))
            d.arc((47, 68, 82, 91), 5, 175, fill=(35, 31, 45, 255), width=4)
            d.ellipse((32, 75, 44, 85), fill=(255, 125, 151, 170))
            d.ellipse((84, 75, 96, 85), fill=(255, 125, 151, 170))
    out = io.BytesIO()
    image.save(out, format="PNG", optimize=True)
    return style, out.getvalue()


async def ensure_rex_news_channel(bot, guild):
    hub = await bot.db.get_setting(guild.id, "minecraft_hub_config", {})
    rex = await bot.db.get_setting(guild.id, "rex_setup_config", {})
    hub = dict(hub) if isinstance(hub, dict) else {}
    rex = dict(rex) if isinstance(rex, dict) else {}
    channels = dict(hub.get("channels", {})) if isinstance(hub.get("channels"), dict) else {}
    channel_id = int(
        rex.get("news_channel_id") or channels.get("news")
        or channels.get("announcements") or hub.get("announcements_channel_id") or 0
    )
    channel = guild.get_channel(channel_id) if channel_id else None
    category = discord.utils.get(guild.categories, name="🕌・REX・المجتمع")
    if category is None:
        category = await guild.create_category("🕌・REX・المجتمع", reason="REX news channel")
    if not isinstance(channel, discord.TextChannel):
        channel = discord.utils.get(guild.text_channels, name="📢・الأخبار")
    if not isinstance(channel, discord.TextChannel):
        channel = await guild.create_text_channel(
            "📢・الأخبار", category=category,
            topic="أخبار وإعلانات REX. النشر لمالك السيرفر والإدارة فقط.",
            reason="REX read-only news room",
        )
    try:
        await channel.set_permissions(
            guild.default_role, view_channel=True, read_message_history=True,
            send_messages=False, send_messages_in_threads=False,
            create_public_threads=False, create_private_threads=False,
            reason="REX news is read-only for members",
        )
        # News posts are sent by REX only; prevent manual messages and threads.
        for role in tuple(guild.roles):
            if role.is_default():
                continue
            overwrite = channel.overwrites_for(role)
            if overwrite.send_messages is True or overwrite.send_messages_in_threads is True:
                overwrite.send_messages = False
                overwrite.send_messages_in_threads = False
                overwrite.create_public_threads = False
                overwrite.create_private_threads = False
                await channel.set_permissions(
                    role, overwrite=overwrite,
                    reason="REX news room is bot-published and read-only",
                )
        if guild.me is not None:
            await channel.set_permissions(
                guild.me, view_channel=True, read_message_history=True,
                send_messages=True, embed_links=True, attach_files=True,
                manage_messages=True, reason="REX news bot publishing",
            )
    except (discord.Forbidden, discord.HTTPException):
        bot.logger.exception("Could not secure REX news channel %s", channel.id)
    channels["news"] = channel.id
    channels["announcements"] = channel.id
    hub["channels"] = channels
    hub["announcements_channel_id"] = channel.id
    rex["news_channel_id"] = channel.id
    rex["announcements_channel_id"] = channel.id
    await bot.db.set_setting(guild.id, "minecraft_hub_config", hub)
    await bot.db.set_setting(guild.id, "rex_setup_config", rex)
    return channel


async def ensure_rex_status_channel(bot, guild):
    hub = await bot.db.get_setting(guild.id, "minecraft_hub_config", {})
    rex = await bot.db.get_setting(guild.id, "rex_setup_config", {})
    hub = dict(hub) if isinstance(hub, dict) else {}
    rex = dict(rex) if isinstance(rex, dict) else {}
    channels = dict(hub.get("channels", {})) if isinstance(hub.get("channels"), dict) else {}
    channel_id = int(rex.get("server_status_channel_id") or channels.get("server_status") or 0)
    channel = guild.get_channel(channel_id) if channel_id else None
    category = discord.utils.get(guild.categories, name="🕌・REX・المجتمع")
    if category is None:
        category = await guild.create_category("🕌・REX・المجتمع", reason="REX server status channel")
    if not isinstance(channel, discord.TextChannel):
        channel = discord.utils.get(guild.text_channels, name="📡・حالة-السيرفر")
    if not isinstance(channel, discord.TextChannel):
        channel = await guild.create_text_channel(
            "📡・حالة-السيرفر", category=category,
            topic="حالة السيرفر. التحديث من لوحة إدارة REX فقط.",
            reason="REX server status channel",
        )
    try:
        public_permissions = channel.permissions_for(guild.default_role)
        if public_permissions.view_channel:
            await channel.set_permissions(
                guild.default_role, view_channel=False, read_message_history=False,
                send_messages=False, send_messages_in_threads=False,
                reason="REX Minecraft status is private to server staff",
            )
        staff_words = ("admin", "administrator", "مدير", "إدارة", "ادارة", "مشرف", "moderator", "mod", "staff", "support", "دعم")
        for role in guild.roles:
            if role == guild.default_role or role.is_bot_managed():
                continue
            perms = role.permissions
            named_staff = any(word in role.name.casefold() for word in staff_words)
            if not (perms.administrator or perms.manage_guild or perms.manage_channels or perms.moderate_members or named_staff):
                continue
            if not channel.permissions_for(role).view_channel:
                await channel.set_permissions(
                    role, view_channel=True, read_message_history=True,
                    send_messages=False,
                    reason="Private Minecraft status visibility for administrators",
                )
        owner = guild.get_member(guild.owner_id)
        if owner is not None and not channel.permissions_for(owner).view_channel:
            await channel.set_permissions(
                owner, view_channel=True, read_message_history=True,
                send_messages=False,
                reason="Private Minecraft status visibility for server owner",
            )
        if guild.me is not None:
            bot_permissions = channel.permissions_for(guild.me)
            if not (bot_permissions.view_channel and bot_permissions.send_messages and bot_permissions.embed_links):
                await channel.set_permissions(
                    guild.me, view_channel=True, read_message_history=True,
                    send_messages=True, embed_links=True, attach_files=True,
                    reason="REX Minecraft status bot publishing",
                )
    except (discord.Forbidden, discord.HTTPException):
        bot.logger.exception("Could not secure REX status channel %s", channel.id)
    channels["server_status"] = channel.id
    hub["channels"] = channels
    rex["server_status_channel_id"] = channel.id
    await bot.db.set_setting(guild.id, "minecraft_hub_config", hub)
    await bot.db.set_setting(guild.id, "rex_setup_config", rex)
    return channel


async def ensure_rex_status_emoji(guild):
    existing = discord.utils.get(guild.emojis, name="rex_status_ok")
    if existing is not None:
        return existing
    bot_member = guild.me
    if bot_member is None or not bot_member.guild_permissions.manage_emojis_and_stickers:
        return None
    try:
        return await guild.create_custom_emoji(
            name="rex_status_ok", image=make_rex_status_check_gif(),
            reason="إنشاء مؤشر حالة REX متحرك",
        )
    except (discord.Forbidden, discord.HTTPException):
        return None


async def update_rex_server_status(bot, guild, active, details=""):
    channel = await ensure_rex_status_channel(bot, guild)
    # Keep the status panel text-only; no generated/custom images are used.
    indicator = "🟢" if active else "🔴"
    description = f"**{'السيرفر شغال' if active else 'السيرفر متوقف'}**"
    if details.strip():
        description += f"\n{details.strip()[:500]}"
    embed = discord.Embed(
        title=f"{indicator} حالة السيرفر",
        description=description,
        colour=discord.Colour(0x35B777 if active else 0xC84A57),
        timestamp=discord.utils.utcnow(),
    )
    embed.set_footer(text="REX • حالة السيرفر")
    rex = await bot.db.get_setting(guild.id, "rex_setup_config", {})
    rex = dict(rex) if isinstance(rex, dict) else {}
    message = None
    message_id = int(rex.get("server_status_message_id", 0) or 0)
    if message_id:
        try:
            message = await channel.fetch_message(message_id)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException, ValueError):
            message = None
    if message is None:
        message = await channel.send(embed=embed, view=RexStatusPanelView(bot))
    else:
        await message.edit(embed=embed, view=RexStatusPanelView(bot))
    rex["server_status"] = "online" if active else "offline"
    rex["server_status_channel_id"] = channel.id
    rex["server_status_message_id"] = message.id
    await bot.db.set_setting(guild.id, "rex_setup_config", rex)
    hub = await bot.db.get_setting(guild.id, "minecraft_hub_config", {})
    hub = dict(hub) if isinstance(hub, dict) else {}
    hub["server_status"] = rex["server_status"]
    hub["server_status_message_id"] = message.id
    await bot.db.set_setting(guild.id, "minecraft_hub_config", hub)
    try:
        await channel.edit(
            topic=f"حالة السيرفر: {'✅ شغال' if active else '⛔ متوقف'}",
            reason="تحديث حالة REX",
        )
    except (discord.Forbidden, discord.HTTPException):
        pass

    return message


def _rex_minecraft_probe_sync(host: str, port: int, edition: str):
    from mcstatus import JavaServer, BedrockServer

    if edition == "bedrock":
        server = BedrockServer(host, port, timeout=5)
    else:
        server = JavaServer(host, port, timeout=5)

    status = server.status()
    players = getattr(status, "players", None)
    online = int(getattr(players, "online", 0) or 0)
    maximum = int(getattr(players, "max", 0) or 0)
    latency = round(float(getattr(status, "latency", 0) or 0))
    version = ""
    if edition == "java":
        version_data = getattr(status, "version", None)
        version = str(getattr(version_data, "name", "") or "")
    motd = getattr(status, "motd", None)
    motd_text = str(getattr(motd, "to_plain", lambda: motd)() if motd is not None else "")
    return {
        "online": True,
        "players_online": online,
        "players_max": maximum,
        "latency_ms": latency,
        "version": version[:90],
        "motd": motd_text[:160],
    }


async def rex_check_minecraft_status(bot, guild):
    rex = await bot.db.get_setting(guild.id, "rex_setup_config", {})
    rex = dict(rex) if isinstance(rex, dict) else {}
    monitor = rex.get("minecraft_monitor", {})
    monitor = dict(monitor) if isinstance(monitor, dict) else {}
    if not monitor.get("enabled"):
        return None

    host = str(monitor.get("host", "")).strip()
    port = int(monitor.get("port", 25565) or 25565)
    edition = str(monitor.get("edition", "java")).casefold()
    if not host or edition not in {"java", "bedrock"}:
        return None

    result = None
    error_text = ""
    try:
        result = await asyncio.wait_for(
            asyncio.to_thread(_rex_minecraft_probe_sync, host, port, edition),
            timeout=9,
        )
        online = True
    except Exception as exc:
        online = False
        error_text = str(exc)[:180]

    previous = monitor.get("last_state")
    previous_state = previous if isinstance(previous, bool) else None
    now = discord.utils.utcnow()
    monitor["last_state"] = online
    monitor["last_checked_at"] = now.isoformat()
    monitor["last_error"] = error_text
    if result:
        monitor["players_online"] = result["players_online"]
        monitor["players_max"] = result["players_max"]
        monitor["latency_ms"] = result["latency_ms"]
        monitor["version"] = result["version"]
        monitor["motd"] = result["motd"]
    rex["minecraft_monitor"] = monitor
    await bot.db.set_setting(guild.id, "rex_setup_config", rex)

    details = (
        f"العنوان: {host}:{port}\n"
        f"الإصدار: {'Bedrock' if edition == 'bedrock' else 'Java'}\n"
        + (
            f"اللاعبون: {result['players_online']}/{result['players_max']}\n"
            f"زمن الاستجابة: {result['latency_ms']} ms\n"
            + (f"نسخة اللعبة: {result['version']}\n" if result["version"] else "")
            if result else
            f"سبب عدم الاتصال: {error_text or 'لم يصل رد من السيرفر'}"
        )
    )

    # Keep the technical status private in the administrator-only status room.
    if previous_state is None or previous_state != online:
        try:
            await update_rex_server_status(
                bot,
                guild,
                online,
                details,
            )
        except Exception:
            bot.logger.exception(
                "Could not update private Minecraft status for guild %s", guild.id
            )

    # Public news is sent only when Minecraft changes to online.
    if online and previous_state is not True and monitor.get("announce_online", True):
        try:
            news = await ensure_rex_news_channel(bot, guild)
            embed = discord.Embed(
                title="🟢 سيرفر Minecraft متاح الآن",
                description=(
                    f"عاد السيرفر للعمل ويمكنكم الدخول الآن.\n"
                    f"**الإصدار:** {'Bedrock' if edition == 'bedrock' else 'Java'}\n"
                    f"**اللاعبون:** {result['players_online']}/{result['players_max']}"
                ),
                colour=discord.Colour(0x35B777),
                timestamp=now,
            )
            embed.set_footer(text="REX • Minecraft Status")
            await news.send(
                embed=embed,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except Exception:
            bot.logger.exception(
                "Could not publish Minecraft online news for guild %s", guild.id
            )

    return {"online": online, "details": details, "result": result, "error": error_text}


async def _rex_minecraft_monitor_loop(bot):
    next_checks = {}
    while True:
        try:
            loop = asyncio.get_running_loop()
            for guild in list(bot.guilds):
                try:
                    rex = await bot.db.get_setting(guild.id, "rex_setup_config", {})
                    rex = rex if isinstance(rex, dict) else {}
                    monitor = rex.get("minecraft_monitor", {})
                    monitor = monitor if isinstance(monitor, dict) else {}
                    if not monitor.get("enabled") or not monitor.get("host"):
                        next_checks.pop(guild.id, None)
                        continue
                    now = loop.time()
                    if next_checks.get(guild.id, 0) > now:
                        continue
                    interval = int(monitor.get("interval_minutes", 2) or 2)
                    interval = max(1, min(30, interval))
                    next_checks[guild.id] = now + interval * 60
                    await rex_check_minecraft_status(bot, guild)
                except asyncio.CancelledError:
                    raise
                except Exception:
                    bot.logger.exception("REX Minecraft periodic check failed for guild %s", guild.id)
        except asyncio.CancelledError:
            raise
        except Exception:
            bot.logger.exception("REX Minecraft monitor loop failed")
        await asyncio.sleep(10)

class RexMinecraftMonitorModal(discord.ui.Modal, title="إعداد مراقبة سيرفر Minecraft"):
    host = discord.ui.TextInput(
        label="عنوان السيرفر (IP أو Domain)",
        placeholder="play.example.net",
        max_length=180,
    )
    port = discord.ui.TextInput(
        label="Port",
        placeholder="25565 Java أو 19132 Bedrock",
        default="25565",
        max_length=5,
    )
    edition = discord.ui.TextInput(
        label="الإصدار: Java أو Bedrock",
        placeholder="Java",
        default="Java",
        max_length=10,
    )
    interval = discord.ui.TextInput(
        label="الفحص كل كم دقيقة؟ (1 إلى 30)",
        placeholder="2",
        default="2",
        max_length=2,
    )

    def __init__(self, bot):
        super().__init__(timeout=300)
        self.bot = bot

    async def on_submit(self, interaction):
        if not await RexAdminPanelView(self.bot)._authorized(interaction):
            return await interaction.response.send_message(
                "إعداد مراقبة Minecraft مخصص لمالك السيرفر والإدارة والمشرفين فقط.",
                ephemeral=True,
            )
        guild = interaction.guild
        if guild is None:
            return await interaction.response.send_message(
                "استخدم هذا الخيار من داخل السيرفر.", ephemeral=True
            )

        host = str(self.host.value).strip()
        if not host or any(char.isspace() for char in host) or "/" in host:
            return await interaction.response.send_message(
                "اكتب IP أو Domain صحيحاً بدون مسافات أو رابط URL.",
                ephemeral=True,
            )
        try:
            port = int(str(self.port.value).strip())
            minutes = int(str(self.interval.value).strip())
        except ValueError:
            return await interaction.response.send_message(
                "المنفذ ووقت الفحص يجب أن يكونا أرقاماً.", ephemeral=True
            )
        if not 1 <= port <= 65535 or not 1 <= minutes <= 30:
            return await interaction.response.send_message(
                "المنفذ من 1 إلى 65535، ووقت الفحص من دقيقة إلى 30 دقيقة.",
                ephemeral=True,
            )
        edition_value = str(self.edition.value).strip().casefold()
        if edition_value in {"java", "جافا"}:
            edition_value = "java"
            if port == 25565:
                pass
        elif edition_value in {"bedrock", "بدروك", "بيدروك"}:
            edition_value = "bedrock"
        else:
            return await interaction.response.send_message(
                "اكتب Java أو Bedrock في خانة الإصدار.", ephemeral=True
            )

        await interaction.response.defer(ephemeral=True, thinking=True)
        rex = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        rex = dict(rex) if isinstance(rex, dict) else {}
        old = rex.get("minecraft_monitor", {})
        old = dict(old) if isinstance(old, dict) else {}
        rex["minecraft_monitor"] = {
            **old,
            "enabled": True,
            "host": host,
            "port": port,
            "edition": edition_value,
            "interval_minutes": minutes,
            "announce_online": True,
        }
        await self.bot.db.set_setting(guild.id, "rex_setup_config", rex)

        try:
            state = await rex_check_minecraft_status(self.bot, guild)
            if state is None:
                raise RuntimeError("تعذر تشغيل فحص Minecraft.")
            result = state["result"]
            if state["online"]:
                summary = (
                    f"🟢 **السيرفر شغال**\n"
                    f"اللاعبون: {result['players_online']}/{result['players_max']}\n"
                    f"زمن الاستجابة: {result['latency_ms']} ms\n"
                    "سيُنشر خبر في قناة الأخبار عند عودة السيرفر للعمل بعد توقفه."
                )
            else:
                summary = (
                    "🔴 **السيرفر لا يرد حالياً**\n"
                    "تم حفظ الإعدادات، وسيعيد REX الفحص تلقائياً."
                )
            await interaction.followup.send(summary, ephemeral=True)
        except Exception as exc:
            self.bot.logger.exception(
                "REX Minecraft monitor initial check failed for guild %s", guild.id
            )
            await interaction.followup.send(
                f"تم حفظ الإعدادات، لكن تعذر الفحص الأول: {str(exc)[:170]}",
                ephemeral=True,
            )


class RexStatusModal(discord.ui.Modal, title="تحديث حالة السيرفر"):
    status = discord.ui.TextInput(label="اكتب: شغال أو متوقف", placeholder="شغال", max_length=24)
    details = discord.ui.TextInput(label="تفاصيل إضافية (اختياري)", style=discord.TextStyle.paragraph,
                                   required=False, max_length=400)

    def __init__(self, bot):
        super().__init__(timeout=300)
        self.bot = bot

    async def on_submit(self, interaction):
        if not await RexAdminPanelView(self.bot)._authorized(interaction):
            return await interaction.response.send_message("تغيير الحالة للإدارة فقط.", ephemeral=True)
        value = str(self.status.value).strip().casefold()
        if value in {"شغال", "يعمل", "مفتوح", "متاح", "online", "on", "1"}:
            active = True
        elif value in {"متوقف", "مغلق", "لا يعمل", "offline", "off", "0"}:
            active = False
        else:
            return await interaction.response.send_message("اكتب «شغال» أو «متوقف» فقط.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            await update_rex_server_status(self.bot, interaction.guild, active, str(self.details.value).strip())
            await interaction.followup.send("✅ تم تحديث حالة السيرفر.", ephemeral=True)
        except Exception as exc:
            self.bot.logger.exception("REX status modal failed")
            await interaction.followup.send(f"تعذر تحديث الحالة: {str(exc)[:150]}", ephemeral=True)


class RexNewsPostModal(discord.ui.Modal, title="نشر خبر في الأخبار"):
    heading = discord.ui.TextInput(label="عنوان الخبر", placeholder="اكتب عنوان الخبر", max_length=100)
    body = discord.ui.TextInput(label="نص الخبر", placeholder="اكتب الخبر هنا...",
                                style=discord.TextStyle.paragraph, max_length=1800)

    def __init__(self, bot):
        super().__init__(timeout=300)
        self.bot = bot

    async def on_submit(self, interaction):
        if not await RexAdminPanelView(self.bot)._authorized(interaction):
            return await interaction.response.send_message("النشر للإدارة فقط.", ephemeral=True)
        guild = interaction.guild
        if guild is None:
            return await interaction.response.send_message("استخدم هذا الخيار داخل السيرفر.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            channel = await ensure_rex_news_channel(self.bot, guild)
            embed = discord.Embed(
                title=f"📢 {str(self.heading.value).strip()[:100]}",
                description=str(self.body.value).strip()[:1800],
                colour=discord.Colour(0xD4A64A),
                timestamp=discord.utils.utcnow(),
            )
            embed.set_author(name=guild.name, icon_url=guild.icon.url if guild.icon else None)
            await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
            await interaction.followup.send(f"✅ نُشر الخبر في {channel.mention}.", ephemeral=True)
        except Exception as exc:
            self.bot.logger.exception("REX news publish failed")
            await interaction.followup.send(f"تعذر نشر الخبر: {str(exc)[:150]}", ephemeral=True)


class RexStatusPanelView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(
        label="فحص Minecraft الآن",
        emoji="🔎",
        style=discord.ButtonStyle.primary,
        custom_id="rex:status:minecraft_check",
    )
    async def check_minecraft(self, interaction, button):
        if not await RexAdminPanelView(self.bot)._authorized(interaction):
            return await interaction.response.send_message(
                "حالة Minecraft خاصة بمالك السيرفر والإدارة والمشرفين فقط.",
                ephemeral=True,
            )
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            result = await rex_check_minecraft_status(self.bot, interaction.guild)
            if result is None:
                await interaction.followup.send(
                    "لم يتم إعداد عنوان سيرفر Minecraft بعد. افتح لوحة الإدارة واضغط «إعداد حالة Minecraft».",
                    ephemeral=True,
                )
            elif result["online"]:
                stats = result["result"]
                await interaction.followup.send(
                    f"🟢 السيرفر شغال • اللاعبون {stats['players_online']}/{stats['players_max']} • الاستجابة {stats['latency_ms']} ms.",
                    ephemeral=True,
                )
            else:
                await interaction.followup.send(
                    "🔴 السيرفر لا يرد حالياً. سيستمر REX في الفحص التلقائي.",
                    ephemeral=True,
                )
        except Exception as exc:
            self.bot.logger.exception("REX Minecraft manual check failed")
            await interaction.followup.send(
                f"تعذر فحص Minecraft: {str(exc)[:160]}",
                ephemeral=True,
            )

class RexExtraToolsView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=300)
        self.bot = bot

    async def _allowed(self, interaction):
        return await RexAdminPanelView(self.bot)._authorized(interaction)

    @discord.ui.button(label="إنشاء روم الأخبار", emoji="📢", style=discord.ButtonStyle.primary, row=0)
    async def create_news(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("هذا الخيار للإدارة فقط.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            channel = await ensure_rex_news_channel(self.bot, interaction.guild)
            await interaction.followup.send(
                f"✅ تم تجهيز {channel.mention}. الأعضاء يستطيعون القراءة فقط، والنشر للإدارة.",
                ephemeral=True,
            )
        except Exception as exc:
            self.bot.logger.exception("REX news room setup failed")
            await interaction.followup.send(f"تعذر إنشاء روم الأخبار: {str(exc)[:140]}", ephemeral=True)

    @discord.ui.button(label="كتابة خبر ونشره", emoji="📝", style=discord.ButtonStyle.success, row=0)
    async def write_news(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("النشر للإدارة فقط.", ephemeral=True)
        await interaction.response.send_modal(RexNewsPostModal(self.bot))

    @discord.ui.button(label="تغيير حالة السيرفر", emoji="📡", style=discord.ButtonStyle.primary, row=1)
    async def status(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("تغيير الحالة للإدارة فقط.", ephemeral=True)
        await interaction.response.send_modal(RexMinecraftMonitorModal(self.bot))

    @discord.ui.button(label="توليد 3 إيموجيات", emoji="🎨", style=discord.ButtonStyle.success, row=1)
    async def emoji_pack(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("إنشاء الإيموجيات للإدارة فقط.", ephemeral=True)
        guild = interaction.guild
        if guild is None or guild.me is None or not guild.me.guild_permissions.manage_emojis_and_stickers:
            return await interaction.response.send_message(
                "يحتاج البوت صلاحية Manage Expressions لإضافة إيموجيات للسيرفر.",
                ephemeral=True,
            )
        await interaction.response.defer(ephemeral=True, thinking=True)
        created = []
        errors = []
        for index in range(3):
            try:
                style, payload = make_rex_random_emoji()
                name = f"rex_{style}_{(time.time_ns() + index) % 100000:05d}"
                emoji = await guild.create_custom_emoji(
                    name=name, image=payload, reason="توليد إيموجي REX عفوي"
                )
                created.append(f"{emoji} ({emoji.name})")
            except (discord.Forbidden, discord.HTTPException) as exc:
                errors.append(str(exc)[:120])
                break
        result = "✅ الإيموجيات الجديدة: " + (" • ".join(created) if created else "لم يتم إنشاء أي إيموجي.")
        if errors:
            result += "\nملاحظة: " + errors[0]
        await interaction.followup.send(result, ephemeral=True)

'''

marker = "class RexCommunityRoomsView(discord.ui.View):"
if marker not in s:
    raise RuntimeError("RexCommunityRoomsView is missing")
if "class RexExtraToolsView" not in s:
    s = s.replace(marker, extra + "\n" + marker, 1)

monitor_listener = r"""
    @commands.Cog.listener("on_ready")
    async def _rex_minecraft_monitor_ready(self):
        task = getattr(self, "_rex_minecraft_monitor_task", None)
        if task is not None and not task.done():
            return
        self._rex_minecraft_monitor_task = asyncio.create_task(
            _rex_minecraft_monitor_loop(self.bot),
            name="rex-minecraft-status-monitor",
        )

"""
if "_rex_minecraft_monitor_ready" not in s:
    cog_start = s.find("class GameCommunityCog")
    ready_pos = s.find("    async def on_ready(self):", cog_start)
    if cog_start < 0 or ready_pos < 0:
        raise RuntimeError("Could not find GameCommunityCog on_ready for Minecraft monitor")
    listener_pos = s.rfind("    @commands.Cog.listener()", cog_start, ready_pos)
    insert_pos = listener_pos if listener_pos >= 0 else ready_pos
    s = s[:insert_pos] + monitor_listener + s[insert_pos:]

auth_anchor = """    async def _authorized(self, interaction: discord.Interaction) -> bool:
        guild = interaction.guild
        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        if guild is None or member is None:
            return False
        if member.id == guild.owner_id or member.guild_permissions.administrator or member.guild_permissions.manage_guild:
            return True
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
        admin_role_id = int(config.get("admin_role_id", 0) or 0)
        return any(role.id == admin_role_id for role in member.roles)
"""
auth_replacement = """    async def _authorized(self, interaction: discord.Interaction) -> bool:
        guild = interaction.guild
        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        if guild is None or member is None:
            return False
        if member.id == guild.owner_id:
            return True
        perms = member.guild_permissions
        if perms.administrator or perms.manage_guild or perms.manage_channels or perms.moderate_members:
            return True
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        config = dict(config) if isinstance(config, dict) else {}
        allowed_role_ids = set()
        for key in ("admin_role_id", "moderator_role_id", "mod_role_id", "support_role_id", "staff_role_id", "management_role_id"):
            try:
                value = int(config.get(key, 0) or 0)
            except (TypeError, ValueError):
                value = 0
            if value:
                allowed_role_ids.add(value)
        staff_words = ("admin", "administrator", "مدير", "إدارة", "ادارة", "مشرف", "moderator", "mod", "staff", "support", "دعم")
        return any(role.id in allowed_role_ids or any(word in role.name.casefold() for word in staff_words) for role in member.roles)
"""
if auth_anchor in s:
    s = s.replace(auth_anchor, auth_replacement, 1)
prayer_button = '    @discord.ui.button(label="إنشاء روم مواقيت الصلاة"'
community_start = s.find(marker)
prayer_pos = s.find(prayer_button, community_start)
if prayer_pos < 0:
    raise RuntimeError("REX community prayer button is missing")
buttons = r'''    @discord.ui.button(label="إنشاء روم اللفل", emoji="🏆", style=discord.ButtonStyle.success, row=1)
    async def levels(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("هذا الإجراء للإدارة فقط.", ephemeral=True)
        if interaction.guild.me is None or not interaction.guild.me.guild_permissions.manage_channels:
            return await interaction.response.send_message("يحتاج REX صلاحية Manage Channels.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            guild = interaction.guild
            category = await self._category(guild)
            channel = await self._text(
                guild, category, "🏆・اللفل",
                "إعلانات ترقية الأعضاء ومستوياتهم. اكسب الخبرة من المشاركة في الدردشة.",
            )
            await channel.set_permissions(
                guild.default_role, view_channel=True, read_message_history=True,
                send_messages=False, send_messages_in_threads=False,
                reason="REX levels channel is an announcement room",
            )
            if guild.me:
                await channel.set_permissions(
                    guild.me, view_channel=True, read_message_history=True,
                    send_messages=True, embed_links=True, reason="REX level-up announcements",
                )
            hub = await self._hub(guild)
            channels = dict(hub.get("channels", {}))
            channels["levels"] = channel.id
            hub["channels"] = channels
            hub["levels_channel_id"] = channel.id
            hub["levels_enabled"] = True
            hub["rex_levels_panel_id"] = await self._panel(
                channel, hub.get("rex_levels_panel_id"),
                discord.Embed(
                    title="🏆 مستويات أعضاء REX",
                    description="كل 30 ثانية من المشاركة المؤهلة تُضاف خبرة. عند الترقية ستظهر رسالة هنا وتصل رسالة خاصة للعضو.",
                    colour=discord.Colour(0xD4A64A),
                ),
                TopCraftLevelsView(self.bot),
            )
            await self.bot.db.set_setting(guild.id, "minecraft_hub_config", hub)
            await interaction.followup.send(f"✅ تم تجهيز روم اللفل: {channel.mention}", ephemeral=True)
        except Exception as exc:
            self.bot.logger.exception("REX levels room creation failed")
            await interaction.followup.send(f"تعذر إنشاء روم اللفل: {str(exc)[:150]}", ephemeral=True)

    @discord.ui.button(label="إنشاء روم حالة السيرفر", emoji="📡", style=discord.ButtonStyle.primary, row=2)
    async def status_room(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("هذا الإجراء للإدارة فقط.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            channel = await ensure_rex_status_channel(self.bot, interaction.guild)
            rex = await self.bot.db.get_setting(interaction.guild.id, "rex_setup_config", {})
            message_id = int(rex.get("server_status_message_id", 0) or 0) if isinstance(rex, dict) else 0
            message = None
            if message_id:
                try:
                    message = await channel.fetch_message(message_id)
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    message = None
            if message is None:
                embed = discord.Embed(
                    title="📡 حالة السيرفر",
                    description="لم تُحدّد الحالة بعد. استخدم لوحة إدارة REX لكتابة «شغال» أو «متوقف».",
                    colour=discord.Colour(0x7652D6),
                )
                message = await channel.send(embed=embed, view=RexStatusPanelView(self.bot))
                rex = dict(rex) if isinstance(rex, dict) else {}
                rex["server_status_message_id"] = message.id
                await self.bot.db.set_setting(interaction.guild.id, "rex_setup_config", rex)
            await interaction.followup.send(f"✅ تم تجهيز روم الحالة: {channel.mention}", ephemeral=True)
        except Exception as exc:
            self.bot.logger.exception("REX status room creation failed")
            await interaction.followup.send(f"تعذر إنشاء روم الحالة: {str(exc)[:150]}", ephemeral=True)

'''
if 'async def levels(self, interaction, button):' not in s:
    s = s[:prayer_pos] + buttons + s[prayer_pos:]

welcome_page_marker = '    @discord.ui.button(label="صفحة إعداد الترحيب"'
admin_pos = s.find(welcome_page_marker)
if admin_pos < 0:
    raise RuntimeError("REX welcome settings button is missing")
admin_button = r'''    @discord.ui.button(
        label="كتابة خبر",
        style=discord.ButtonStyle.success,
        emoji="📝",
        custom_id="rex:admin:write_news",
        row=0,
    )
    async def open_news_writer(self, interaction, button):
        if not await self._authorized(interaction):
            return await interaction.response.send_message("نشر الأخبار للإدارة فقط.", ephemeral=True)
        await interaction.response.send_modal(RexNewsPostModal(self.bot))

    @discord.ui.button(
        label="إعداد حالة Minecraft",
        style=discord.ButtonStyle.primary,
        emoji="⛏️",
        custom_id="rex:admin:minecraft_monitor",
        row=1,
    )
    async def open_minecraft_monitor(self, interaction, button):
        if not await self._authorized(interaction):
            return await interaction.response.send_message("حالة Minecraft خاصة بالإدارة فقط.", ephemeral=True)
        await interaction.response.send_modal(RexMinecraftMonitorModal(self.bot))

    @discord.ui.button(label="أدوات المجتمع", emoji="🧰", style=discord.ButtonStyle.primary,
                       custom_id="rex:admin:extra_tools", row=3)
    async def open_extra_tools(self, interaction, button):
        if not await self._authorized(interaction):
            return await interaction.response.send_message("هذه الأدوات للإدارة فقط.", ephemeral=True)
        embed = discord.Embed(
            title="🧰 أدوات مجتمع REX",
            description="إدارة الأخبار، مراقبة Minecraft، وتوليد إيموجيات مخصصة.",
            colour=discord.Colour(0x7652D6),
        )
        await interaction.response.send_message(
            embed=embed, view=RexExtraToolsView(self.bot), ephemeral=True
        )

'''
if 'custom_id="rex:admin:extra_tools"' not in s:
    s = s[:admin_pos] + admin_button + s[admin_pos:]

# Change the Quran room panel and auto-start on creation.
community_start = s.find(marker)
quran_start = s.find("    async def quran(self, interaction, button):", community_start)
prayer_pos = s.find(prayer_button, quran_start)
if quran_start < 0 or prayer_pos < 0:
    raise RuntimeError("REX Quran callback is missing")
quran_method = s[quran_start:prayer_pos]
quran_method = quran_method.replace(
    "TopCraftQuranRequestView(self.bot)", "RexQuranControlsView(self.bot)", 1
)
quran_method = quran_method.replace(
    'hub["channels"]=channels\n',
    'hub["channels"]=channels; hub["quran_autoplay_enabled"]=True\n',
    1,
)
quran_method = quran_method.replace(
    'await self.bot.db.set_setting(g.id,"minecraft_hub_config",hub)\n',
    'await self.bot.db.set_setting(g.id,"minecraft_hub_config",hub)\n'
    '            cog=self.bot.get_cog("GameCommunityCog")\n'
    '            if cog: await cog._start_rex_quran_player(g)\n',
    1,
)
quran_method = quran_method.replace(
    "اضغط الزر لطلب تشغيل التلاوة من الإدارة.",
    "يشغّل REX القرآن الكريم سورة بعد سورة، ويواصل حتى نهاية المصحف ثم يعيد من البداية.",
    1,
)
s = s[:quran_start] + quran_method + s[prayer_pos:]

once(
    '        self.bot.add_view(ServerBuildAdminPanelView(self.bot))\n',
    '        self.bot.add_view(ServerBuildAdminPanelView(self.bot))\n'
    '        self.bot.add_view(RexStatusPanelView(self.bot))\n',
    "persistent status panel",
)

path.write_text(s, encoding="utf-8")
print("REX news, read-only permissions, status controls, level channel and admin emoji tools applied.")

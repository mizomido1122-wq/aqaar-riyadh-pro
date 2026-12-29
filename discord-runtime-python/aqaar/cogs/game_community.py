from __future__ import annotations

import io
import re
import time
from collections import defaultdict, deque
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont, ImageOps

REX = "REX"
ROLE_NAMES = {
    "member": "REX • Member",
    "pvp": "REX • PvP",
    "war": "REX • Warrior",
    "moderator": "REX • Moderator",
    "admin": "REX • Admin",
}

CHANNELS = {
    "start": {
        "category": "01 • START HERE",
        "items": ["welcome", "rules", "announcements", "server-guide"],
    },
    "community": {
        "category": "02 • COMMUNITY",
        "items": ["general-chat", "introductions", "media", "looking-for-team", "marketplace"],
    },
    "pvp": {
        "category": "03 • SURVIVAL & WAR",
        "items": ["survival-chat", "pvp-arena-chat", "war-planning", "war-results", "alliances", "player-reports"],
    },
    "support": {
        "category": "04 • SUPPORT",
        "items": ["open-a-ticket", "suggestions"],
    },
    "staff": {
        "category": "05 • STAFF ONLY",
        "items": ["staff-chat", "mod-log", "join-leave-log"],
    },
}
VOICE_CHANNELS = {
    "community": ("02 • COMMUNITY", ["general-voice"]),
    "pvp": ("03 • SURVIVAL & WAR", ["pvp-voice", "war-room"]),
}

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REGULAR_FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def _font(size: int, bold: bool = True):
    try:
        return ImageFont.truetype(FONT_PATH if bold else REGULAR_FONT_PATH, size)
    except OSError:
        return ImageFont.load_default()


def make_rex_art(size=(1024, 1024), player_name: str | None = None, avatar: bytes | None = None) -> bytes:
    """Create REX's own pixel/PvP visual identity and member welcome cards."""
    w, h = size
    image = Image.new("RGB", size)
    pixels = image.load()
    for y in range(h):
        for x in range(w):
            nx = (x - w * .52) / max(1, w * .72)
            ny = (y - h * .46) / max(1, h * .8)
            glow = max(0.0, 1.0 - (nx * nx + ny * ny) ** .5)
            pixels[x, y] = (
                min(255, int(5 + 24 * glow + 8 * y / h)),
                min(255, int(7 + 9 * glow + 3 * y / h)),
                min(255, int(18 + 72 * glow + 25 * y / h)),
            )
    draw = ImageDraw.Draw(image, "RGBA")
    unit = min(w, h)

    # Subtle pixel grid, floating blocks and arena light beams.
    step = max(24, unit // 22)
    for x in range(0, w, step):
        draw.line((x, 0, x, h), fill=(125, 95, 255, 12), width=1)
    for y in range(0, h, step):
        draw.line((0, y, w, y), fill=(125, 95, 255, 10), width=1)
    for i in range(9):
        bx = (i * 173 + 61) % w
        by = (i * 97 + 31) % h
        s = max(12, unit // (18 + i % 4))
        draw.rectangle((bx, by, bx + s, by + s), fill=(123, 75, 255, 28), outline=(183, 151, 255, 55), width=2)

    # Angular arena crest.
    cx, cy = w * .5, h * (.43 if player_name else .48)
    radius = unit * (.27 if player_name else .32)
    shield = [
        (cx, cy - radius), (cx + radius * .78, cy - radius * .62),
        (cx + radius * .66, cy + radius * .30), (cx, cy + radius),
        (cx - radius * .66, cy + radius * .30), (cx - radius * .78, cy - radius * .62),
    ]
    draw.polygon(shield, fill=(10, 10, 29, 238), outline=(172, 128, 255, 245))
    draw.line(shield + [shield[0]], fill=(225, 190, 255, 190), width=max(2, unit // 180), joint="curve")
    draw.polygon(
        [(cx, cy - radius * .64), (cx + radius * .50, cy - radius * .35),
         (cx + radius * .40, cy + radius * .24), (cx, cy + radius * .66),
         (cx - radius * .40, cy + radius * .24), (cx - radius * .50, cy - radius * .35)],
        fill=(47, 25, 95, 240), outline=(112, 65, 220, 220)
    )
    draw.line((cx - radius * .52, cy + radius * .42, cx + radius * .52, cy + radius * .42),
              fill=(255, 186, 70, 235), width=max(3, unit // 90))

    title = "REX"
    title_font = _font(max(42, int(unit * (.22 if player_name else .30))))
    box = draw.textbbox((0, 0), title, font=title_font, stroke_width=max(2, unit // 160))
    draw.text((cx - (box[2] - box[0]) / 2, cy - (box[3] - box[1]) / 2 - box[1]),
              title, font=title_font, fill=(255, 255, 255, 255),
              stroke_width=max(2, unit // 160), stroke_fill=(95, 50, 210, 255))

    if player_name:
        # The member's Discord avatar is framed to match the REX shield.
        avatar_size = int(unit * .25)
        ax, ay = int(w * .12), int(h * .36)
        if avatar:
            try:
                with Image.open(io.BytesIO(avatar)) as source:
                    face = ImageOps.fit(source.convert("RGBA"), (avatar_size, avatar_size))
                mask = Image.new("L", (avatar_size, avatar_size), 0)
                ImageDraw.Draw(mask).ellipse((0, 0, avatar_size - 1, avatar_size - 1), fill=255)
                image.paste(face, (ax, ay), mask)
                draw = ImageDraw.Draw(image, "RGBA")
                draw.ellipse((ax - 5, ay - 5, ax + avatar_size + 5, ay + avatar_size + 5),
                             outline=(255, 190, 76, 255), width=max(4, unit // 120))
            except Exception:
                pass
        draw = ImageDraw.Draw(image, "RGBA")
        draw.text((w * .12, h * .76), "WELCOME TO REX", font=_font(max(22, unit // 19)),
                  fill=(255, 198, 92, 255))
        safe_name = (player_name or "PLAYER").strip()[:30]
        name_font = _font(max(18, unit // 25))
        while draw.textbbox((0, 0), safe_name, font=name_font)[2] > w * .73 and name_font.size > 14:
            name_font = _font(name_font.size - 2)
        draw.text((w * .12, h * .84), safe_name, font=name_font, fill=(245, 242, 255, 255))
        draw.text((w * .12, h * .92), "SURVIVAL  •  PvP  •  WARS", font=_font(max(13, unit // 38), False),
                  fill=(183, 151, 255, 255))
    else:
        subtitle = "SURVIVAL  •  PvP  •  WARS"
        subfont = _font(max(16, int(unit * .038)), False)
        sb = draw.textbbox((0, 0), subtitle, font=subfont)
        draw.text(((w - (sb[2] - sb[0])) / 2, h * .79), subtitle, font=subfont,
                  fill=(255, 195, 92, 255))
        draw.rounded_rectangle((w * .12, h * .09, w * .88, h * .91),
                               radius=int(unit * .07), outline=(158, 116, 255, 100), width=max(2, unit // 240))

    out = io.BytesIO()
    image.save(out, format="PNG", optimize=True)
    return out.getvalue()


def make_welcome_art(member: discord.Member, avatar: bytes | None) -> bytes:
    return make_rex_art((1200, 520), player_name=member.display_name, avatar=avatar)


class MinecraftRegistrationModal(discord.ui.Modal):
    def __init__(self, bot, guild_id: int):
        super().__init__(title="REX • Player Registration")
        self.bot = bot
        self.guild_id = guild_id
        self.player_name = discord.ui.TextInput(
            label="اسمك داخل Minecraft", placeholder="اكتب اسم اللاعب", max_length=32
        )
        self.play_style = discord.ui.TextInput(
            label="وش أسلوب لعبك؟", placeholder="Survival / PvP / Wars", max_length=40
        )
        self.experience = discord.ui.TextInput(
            label="خبرتك أو هدفك في REX", placeholder="مبتدئ، محترف، بناء، قتال...", max_length=100,
            required=False, style=discord.TextStyle.paragraph
        )
        self.add_item(self.player_name)
        self.add_item(self.play_style)
        self.add_item(self.experience)

    async def on_submit(self, interaction: discord.Interaction):
        guild = self.bot.get_guild(self.guild_id)
        if guild is None:
            await interaction.response.send_message("تعذر العثور على سيرفر REX.", ephemeral=True)
            return
        try:
            member = guild.get_member(interaction.user.id) or await guild.fetch_member(interaction.user.id)
        except discord.HTTPException:
            await interaction.response.send_message("لم أجد عضويتك في سيرفر REX.", ephemeral=True)
            return
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
        role_ids = [config.get("member_role_id")]
        style = self.play_style.value.casefold()
        if "pvp" in style or "قتال" in style or "قتالي" in style:
            role_ids.append(config.get("pvp_role_id"))
        if "war" in style or "حرب" in style:
            role_ids.append(config.get("war_role_id"))
        roles = [guild.get_role(int(role_id)) for role_id in role_ids if role_id]
        roles = [role for role in roles if role is not None]
        try:
            if roles:
                await member.add_roles(*roles, reason="REX Minecraft registration")
            await self.bot.db.set_setting(
                guild.id, f"rex_player:{member.id}",
                {"minecraft_name": self.player_name.value, "style": self.play_style.value,
                 "experience": self.experience.value}
            )
            await interaction.response.send_message(
                f"تم تسجيلك في **REX** وإضافة رتبتك. اسمك داخل اللعبة: **{self.player_name.value}**. "
                "قنوات السيرفايفل وPvP والحروب أصبحت متاحة لك.",
                ephemeral=True
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "ما قدرت أضيف رتبتك. ارفع رتبة البوت فوق رتب REX من إعدادات السيرفر.", ephemeral=True
            )


class MinecraftRegistrationView(discord.ui.View):
    def __init__(self, bot, guild_id: int):
        super().__init__(timeout=None)
        self.bot = bot
        self.guild_id = guild_id
        button = discord.ui.Button(
            label="ابدأ التسجيل", style=discord.ButtonStyle.success, emoji="⚔️",
            custom_id=f"rex:minecraft:register:{guild_id}"
        )
        button.callback = self.register
        self.add_item(button)

    async def register(self, interaction: discord.Interaction):
        guild_id = interaction.guild_id or self.guild_id
        await interaction.response.send_modal(MinecraftRegistrationModal(self.bot, guild_id))


class TicketCloseView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="إغلاق التذكرة", style=discord.ButtonStyle.danger,
                       emoji="🔒", custom_id="rex:ticket:close")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel = interaction.channel
        if not isinstance(channel, discord.TextChannel) or not channel.topic or not channel.topic.startswith("rex-ticket:"):
            await interaction.response.send_message("هذه ليست تذكرة REX.", ephemeral=True)
            return
        config = await self.bot.db.get_setting(interaction.guild_id, "rex_setup_config") or {}
        staff_ids = [config.get("moderator_role_id"), config.get("admin_role_id")]
        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        is_staff = bool(member and (
            member.guild_permissions.manage_guild or
            any(role and any(r.id == int(role) for r in member.roles) for role in staff_ids if role)
        ))
        try:
            owner_id = int(channel.topic.split(":", 1)[1])
        except (ValueError, IndexError):
            owner_id = 0
        if interaction.user.id != owner_id and not is_staff:
            await interaction.response.send_message("التذكرة لصاحبها أو لفريق الإدارة فقط.", ephemeral=True)
            return
        owner = interaction.guild.get_member(owner_id)
        overwrites = dict(channel.overwrites)
        if owner:
            overwrites[owner] = discord.PermissionOverwrite(view_channel=False, send_messages=False)
        await channel.edit(name=f"closed-{channel.name}"[:95], overwrites=overwrites,
                           reason=f"REX ticket closed by {interaction.user}")
        await interaction.response.send_message("تم إغلاق التذكرة وأرشفتها. لن تُحذف المحادثة.", ephemeral=True)
        await channel.send(f"تم إغلاق التذكرة بواسطة {interaction.user.mention}.")


class TicketPanelView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="فتح تذكرة دعم", style=discord.ButtonStyle.primary,
                       emoji="🎫", custom_id="rex:ticket:open")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message("افتح التذكرة من داخل سيرفر REX.", ephemeral=True)
            return
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
        category = guild.get_channel(int(config.get("ticket_category_id", 0)))
        if not isinstance(category, discord.CategoryChannel):
            await interaction.response.send_message("قسم التذاكر غير جاهز. اطلب من الإدارة تشغيل إعداد REX.", ephemeral=True)
            return
        existing = discord.utils.find(
            lambda c: isinstance(c, discord.TextChannel) and c.topic == f"rex-ticket:{interaction.user.id}",
            category.text_channels
        )
        if existing:
            await interaction.response.send_message(f"عندك تذكرة مفتوحة: {existing.mention}", ephemeral=True)
            return
        member_role = guild.get_role(int(config.get("member_role_id", 0)))
        mod_role = guild.get_role(int(config.get("moderator_role_id", 0)))
        admin_role = guild.get_role(int(config.get("admin_role_id", 0)))
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True),
        }
        for role in (mod_role, admin_role):
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
        if guild.me:
            overwrites[guild.me] = discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, read_message_history=True)
        try:
            channel = await guild.create_text_channel(
                f"ticket-{interaction.user.id}", category=category, topic=f"rex-ticket:{interaction.user.id}",
                overwrites=overwrites, reason="REX support ticket"
            )
            embed = discord.Embed(
                title="🎫 تذكرة دعم REX",
                description=f"أهلاً {interaction.user.mention}. اكتب مشكلتك بالتفصيل، وسيرد عليك فريق الإدارة.",
                colour=discord.Colour(0x7652D6)
            )
            await channel.send(embed=embed, view=TicketCloseView(self.bot))
            await interaction.response.send_message(f"تم فتح تذكرتك: {channel.mention}", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("البوت يحتاج Manage Channels لإنشاء التذاكر.", ephemeral=True)


class GameCommunityCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._restored: set[int] = set()
        self._message_bursts = defaultdict(deque)
        self._join_bursts = defaultdict(deque)

    async def cog_load(self):
        self.bot.add_view(TicketPanelView(self.bot))
        self.bot.add_view(TicketCloseView(self.bot))

    async def _log(self, guild: discord.Guild, text: str):
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
        channel = guild.get_channel(int(config.get("mod_log_channel_id", 0)))
        if isinstance(channel, discord.TextChannel):
            try:
                await channel.send(text, allowed_mentions=discord.AllowedMentions.none())
            except discord.HTTPException:
                pass

    async def _ensure_role(self, guild: discord.Guild, key: str, colour: int, permissions=None):
        name = ROLE_NAMES[key]
        role = discord.utils.get(guild.roles, name=name)
        if role is None:
            role = await guild.create_role(
                name=name, colour=discord.Colour(colour),
                permissions=permissions or discord.Permissions.none(),
                hoist=key in {"admin", "moderator", "pvp", "war"},
                reason="REX Minecraft community setup"
            )
        return role

    async def _ensure_category(self, guild: discord.Guild, name: str, overwrites):
        category = discord.utils.get(guild.categories, name=name)
        if category is None:
            category = await guild.create_category(name, overwrites=overwrites, reason="REX server setup")
        return category

    async def _ensure_text(self, guild, category, name, slowmode=0):
        channel = discord.utils.get(guild.text_channels, name=name)
        created = False
        if channel is None:
            channel = await guild.create_text_channel(
                name, category=category, overwrites=category.overwrites,
                slowmode_delay=slowmode, reason="REX server setup"
            )
            created = True
        return channel, created

    async def _ensure_voice(self, guild, category, name):
        channel = discord.utils.get(guild.voice_channels, name=name)
        if channel is None:
            channel = await guild.create_voice_channel(
                name, category=category, overwrites=category.overwrites,
                reason="REX server setup"
            )
        return channel

    async def setup_rex(self, guild: discord.Guild, announce_channel: discord.abc.Messageable | None = None):
        me = guild.me
        required = ("manage_guild", "manage_roles", "manage_channels", "manage_messages", "moderate_members")
        missing = [perm for perm in required if not getattr(me.guild_permissions, perm, False)] if me else list(required)
        if missing:
            raise PermissionError("البوت يحتاج هذه الصلاحيات: " + ", ".join(missing))

        member_role = await self._ensure_role(guild, "member", 0x7B65D8)
        pvp_role = await self._ensure_role(guild, "pvp", 0xD94B55)
        war_role = await self._ensure_role(guild, "war", 0xE29B39)
        moderator_role = await self._ensure_role(
            guild, "moderator", 0x42A58B,
            discord.Permissions(manage_messages=True, moderate_members=True, view_audit_log=True)
        )
        admin_role = await self._ensure_role(
            guild, "admin", 0xA77BFF,
            discord.Permissions(manage_messages=True, manage_channels=True, manage_roles=True, moderate_members=True)
        )

        everyone = guild.default_role
        bot_member = guild.me
        public = {
            everyone: discord.PermissionOverwrite(view_channel=True, send_messages=False, read_message_history=True),
            moderator_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            admin_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
        }
        staff = {
            everyone: discord.PermissionOverwrite(view_channel=False),
            moderator_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            admin_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
        }
        if bot_member:
            public[bot_member] = discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, read_message_history=True)
            staff[bot_member] = discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, read_message_history=True)
        member_only = {
            everyone: discord.PermissionOverwrite(view_channel=False),
            member_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True),
            moderator_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True),
            admin_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True),
        }
        if bot_member:
            member_only[bot_member] = discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, read_message_history=True, connect=True, speak=True)

        categories = {}
        categories["start"] = await self._ensure_category(guild, CHANNELS["start"]["category"], public)
        categories["community"] = await self._ensure_category(guild, CHANNELS["community"]["category"], member_only)
        categories["pvp"] = await self._ensure_category(guild, CHANNELS["pvp"]["category"], member_only)
        categories["support"] = await self._ensure_category(guild, CHANNELS["support"]["category"], public)
        categories["staff"] = await self._ensure_category(guild, CHANNELS["staff"]["category"], staff)

        channel_map = {}
        for section, spec in CHANNELS.items():
            category = categories[section]
            for name in spec["items"]:
                slowmode = 5 if name in {"general-chat", "survival-chat", "pvp-arena-chat"} else 0
                channel, created = await self._ensure_text(guild, category, name, slowmode=slowmode)
                channel_map[name] = channel
                if created and name == "rules":
                    await channel.send(
                        "**REX • SERVER RULES**\n"
                        "1. الاحترام ممنوع فيه السب والعنصرية والتحرش.\n"
                        "2. ممنوع الغش، X-Ray، الاستغلال أو استخدام الثغرات.\n"
                        "3. ممنوع التخريب خارج الحروب والمناطق المسموحة.\n"
                        "4. لا تسرق أو تقتل داخل مناطق الحماية أو قواعد الهدنة.\n"
                        "5. الحروب تكون وفق إعلانها وقواعدها، ولا تبدأ حرباً عشوائية.\n"
                        "6. ممنوع السبام والإعلانات والروابط المشبوهة.\n"
                        "7. قرارات الإدارة قابلة للمراجعة عبر التذاكر."
                    )
                if created and name == "server-guide":
                    await channel.send(
                        "**REX GUIDE**\n"
                        "ابدأ بالتسجيل، اختر أسلوب لعبك، ثم ادخل قنوات Survival أو PvP. "
                        "الحروب والتحالفات تُنظّم في قنواتها. افتح تذكرة للدعم أو البلاغات."
                    )
                if created and name == "open-a-ticket":
                    await channel.send(
                        embed=discord.Embed(
                            title="🎫 REX SUPPORT",
                            description="اضغط الزر لفتح تذكرة خاصة مع فريق الإدارة. لا تنشر بياناتك الخاصة في العام.",
                            colour=discord.Colour(0x7652D6)
                        ),
                        view=TicketPanelView(self.bot)
                    )
                if created and name == "suggestions":
                    await channel.send("اكتب اقتراحك برسالة جديدة. استخدم التفاعلات للتصويت على الاقتراحات.")
        for section, (category_name, names) in VOICE_CHANNELS.items():
            category = categories[section]
            for name in names:
                await self._ensure_voice(guild, category, name)

        # Publish REX's automatically generated server icon.
        icon = make_rex_art((1024, 1024))
        if guild.name != REX or not guild.icon:
            await guild.edit(name=REX, icon=icon, verification_level=discord.VerificationLevel.high,
                             explicit_content_filter=discord.ContentFilter.all_members,
                             reason="REX Minecraft PvP server setup")
        else:
            await guild.edit(icon=icon, verification_level=discord.VerificationLevel.high,
                             explicit_content_filter=discord.ContentFilter.all_members,
                             reason="REX server branding")

        config = {
            "member_role_id": member_role.id, "pvp_role_id": pvp_role.id, "war_role_id": war_role.id,
            "moderator_role_id": moderator_role.id, "admin_role_id": admin_role.id,
            "welcome_channel_id": channel_map["welcome"].id,
            "ticket_category_id": categories["support"].id,
            "mod_log_channel_id": channel_map["mod-log"].id,
            "join_log_channel_id": channel_map["join-leave-log"].id,
            "ticket_panel_channel_id": channel_map["open-a-ticket"].id,
        }
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
        await self.bot.add_view(MinecraftRegistrationView(self.bot, guild.id))

        welcome = channel_map["welcome"]
        try:
            panel = discord.Embed(
                title="WELCOME TO REX",
                description="**REX** مجتمع Minecraft للسيرفايفل وPvP والحروب والتحالفات.\n"
                            "سجّل اسمك داخل اللعبة واختر أسلوبك لفتح قنوات المجتمع.",
                colour=discord.Colour(0x7652D6)
            )
            panel.set_image(url="attachment://rex-banner.png")
            await welcome.send(
                embed=panel,
                file=discord.File(io.BytesIO(make_rex_art((1200, 420))), filename="rex-banner.png"),
                view=MinecraftRegistrationView(self.bot, guild.id)
            )
        except discord.HTTPException:
            self.bot.logger.exception("Could not publish REX welcome panel for guild %s", guild.id)

        target = announce_channel or welcome
        try:
            await target.send(
                "✅ **تم تجهيز سيرفر REX**\n"
                "Minecraft فقط • Survival • PvP • Wars • Alliances • Support • Tickets • Anti-Spam.\n"
                "القنوات القديمة لم تُحذف. التسجيل متاح من لوحة الترحيب."
            )
        except discord.HTTPException:
            pass
        await self._log(guild, "🛡️ اكتمل إعداد REX وتفعيل إعدادات الحماية الأساسية.")
        return len(channel_map), len(categories)

    @commands.Cog.listener()
    async def on_ready(self):
        for guild in self.bot.guilds:
            if guild.id in self._restored:
                continue
            config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
            if config:
                self.bot.add_view(MinecraftRegistrationView(self.bot, guild.id))
                self._restored.add(guild.id)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        config = await self.bot.db.get_setting(member.guild.id, "rex_setup_config") or {}
        if not config:
            return
        now = time.monotonic()
        joins = self._join_bursts[member.guild.id]
        joins.append(now)
        while joins and now - joins[0] > 20:
            joins.popleft()
        if len(joins) >= 6:
            await self._log(member.guild, f"🚨 تنبيه حماية: دخل {len(joins)} أعضاء خلال 20 ثانية. راجع سجل الانضمام وتحقق من الحسابات الجديدة.")
            joins.clear()
        welcome = member.guild.get_channel(int(config.get("welcome_channel_id", 0)))
        if isinstance(welcome, discord.TextChannel):
            avatar = None
            try:
                avatar = await member.display_avatar.read()
            except discord.HTTPException:
                pass
            card = discord.Embed(
                title=f"أهلاً بك في REX، {member.display_name}",
                description=f"{member.mention} دخل مجتمع Minecraft. اضغط **ابدأ التسجيل** وأجب عن الأسئلة لفتح القنوات.",
                colour=discord.Colour(0x7652D6)
            )
            card.set_image(url="attachment://rex-welcome.png")
            try:
                await welcome.send(
                    embed=card,
                    file=discord.File(io.BytesIO(make_welcome_art(member, avatar)), filename="rex-welcome.png"),
                    view=MinecraftRegistrationView(self.bot, member.guild.id),
                    allowed_mentions=discord.AllowedMentions(users=True, roles=False, everyone=False)
                )
            except discord.HTTPException:
                self.bot.logger.exception("Could not send REX welcome card for member %s", member.id)
        try:
            dm = discord.Embed(
                title="أهلاً بك في REX",
                description="اختر أسلوب لعبك وسجّل اسمك داخل Minecraft لفتح قنوات السيرفايفل وPvP والحروب."
            )
            await member.send(embed=dm, view=MinecraftRegistrationView(self.bot, member.guild.id))
        except (discord.Forbidden, discord.HTTPException):
            pass
        await self._log(member.guild, f"📥 انضم {member.mention} إلى REX.")

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        config = await self.bot.db.get_setting(member.guild.id, "rex_setup_config") or {}
        if config:
            await self._log(member.guild, f"📤 غادر {member.display_name} السيرفر.")

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        text = message.content.strip().casefold()
        if text in {"سوي سيرفر ماينكرافت", "سوي سيرفر ماينكرافت بس", "setup rex"}:
            if not isinstance(message.author, discord.Member) or not message.author.guild_permissions.manage_guild:
                return
            try:
                await message.channel.send("⚔️ بدأت تجهيز **REX**. سأُنشئ أقسام Minecraft والحماية والترحيب والتذاكر.")
                await self.setup_rex(message.guild, message.channel)
            except Exception as exc:
                self.bot.logger.exception("REX setup from chat message failed")
                await message.channel.send(f"تعذر تجهيز REX: {str(exc)[:250]}")
            return

        if not isinstance(message.author, discord.Member):
            return
        if message.author.guild_permissions.manage_messages or message.author.guild_permissions.administrator:
            return
        now = time.monotonic()
        queue = self._message_bursts[message.author.id]
        queue.append(now)
        while queue and now - queue[0] > 8:
            queue.popleft()
        mention_count = len(message.mentions) + len(message.role_mentions)
        if len(queue) >= 8 or mention_count >= 6:
            try:
                await message.delete()
                await message.author.timeout(timedelta(seconds=60), reason="REX anti-spam / mention flood")
                await message.channel.send(
                    f"{message.author.mention} تم إيقاف السبام مؤقتاً. إذا كان هذا خطأ افتح تذكرة.",
                    delete_after=8,
                    allowed_mentions=discord.AllowedMentions(users=True, roles=False, everyone=False)
                )
                await self._log(message.guild, f"🛡️ Anti-Spam: تم إعطاء مهلة 60 ثانية لـ {message.author.mention}.")
            except (discord.Forbidden, discord.HTTPException):
                pass
            queue.clear()

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        if message.guild and message.author and not message.author.bot:
            content = (message.content or "[رسالة بدون نص]")[:300]
            await self._log(message.guild, f"🧾 حذف رسالة من **{message.author}** في {message.channel.mention}: {discord.utils.escape_markdown(content)}")

    @app_commands.command(name="setup_rex", description="إنشاء وتجهيز سيرفر Minecraft REX بالكامل")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_guild=True, manage_channels=True, manage_roles=True)
    async def setup_rex_command(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            channels, categories = await self.setup_rex(interaction.guild, interaction.channel)
            await interaction.followup.send(
                f"اكتمل تجهيز **REX**. تم إعداد {categories} أقسام و{channels} قناة نصية، "
                "مع رتب التسجيل والترحيب والتذاكر والحماية الأساسية.",
                ephemeral=True
            )
        except Exception as exc:
            self.bot.logger.exception("REX slash setup failed")
            await interaction.followup.send(f"تعذر تجهيز REX: {str(exc)[:500]}", ephemeral=True)


async def setup(bot):
    await bot.add_cog(GameCommunityCog(bot))

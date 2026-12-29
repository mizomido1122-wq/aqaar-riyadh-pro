from __future__ import annotations

import io
import re

import discord
from discord import app_commands
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont, ImageOps

PALETTES = {
    "purple": (106, 75, 190),
    "emerald": (42, 140, 96),
    "blue": (43, 112, 190),
    "red": (190, 57, 66),
    "gold": (181, 135, 42),
}

GAME_CHANNELS = {
    "minecraft": {
        "category": "⛏️ MINECRAFT",
        "channels": ["minecraft-chat", "minecraft-news", "minecraft-builds", "find-players", "minecraft-help", "minecraft-voice"],
    },
    "roblox": {
        "category": "🎮 ROBLOX",
        "channels": ["roblox-chat", "roblox-news", "roblox-games", "roblox-creators", "roblox-help", "roblox-voice"],
    },
}


def make_server_art(name: str, palette: str, size=(1024, 1024), reference: bytes | None = None) -> bytes:
    accent = PALETTES.get(palette, PALETTES["purple"])
    w, h = size
    # Premium dark gradient background with a soft accent glow.
    image = Image.new("RGB", size)
    pixels = image.load()
    for y in range(h):
        for x in range(w):
            nx = (x - w * 0.5) / max(1, w * 0.72)
            ny = (y - h * 0.43) / max(1, h * 0.72)
            glow = max(0.0, 1.0 - (nx * nx + ny * ny) ** 0.5)
            edge = y / max(1, h)
            pixels[x, y] = (
                min(255, int(7 + accent[0] * glow * 0.34 + 8 * edge)),
                min(255, int(9 + accent[1] * glow * 0.30 + 7 * edge)),
                min(255, int(19 + accent[2] * glow * 0.38 + 15 * edge)),
            )
    if reference:
        try:
            with Image.open(io.BytesIO(reference)) as source:
                ref = ImageOps.fit(source.convert("RGB"), size)
                ref = Image.blend(ref, image, 0.78)
                image = ref
        except Exception:
            pass
    draw = ImageDraw.Draw(image, "RGBA")
    unit = min(w, h)
    # Fine orbital lines and corner details.
    for inset, alpha, width in ((0.07, 42, 3), (0.12, 28, 2), (0.18, 18, 2)):
        draw.rounded_rectangle(
            (w * inset, h * inset, w * (1-inset), h * (1-inset)),
            radius=int(unit * 0.12), outline=(*accent, alpha), width=max(1, int(unit * width / 1024))
        )
    # Central gaming crest.
    cx, cy = w * 0.5, h * (0.39 if h > w else 0.43)
    radius = unit * 0.205
    draw.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill=(8, 10, 22, 220), outline=(*accent, 245), width=max(4, int(unit * .012)))
    draw.ellipse((cx-radius*.82, cy-radius*.82, cx+radius*.82, cy+radius*.82), outline=(255,255,255,45), width=max(2, int(unit*.004)))
    # Stylized A-shaped mark with a small crown, not plain text on a rectangle.
    mark_w, mark_h = radius * 0.92, radius * 1.02
    points = [
        (cx, cy-mark_h*.62), (cx+mark_w*.55, cy+mark_h*.48),
        (cx+mark_w*.20, cy+mark_h*.48), (cx, cy-mark_h*.10),
        (cx-mark_w*.20, cy+mark_h*.48), (cx-mark_w*.55, cy+mark_h*.48)
    ]
    draw.polygon(points, fill=(*accent, 255))
    draw.polygon([(cx-mark_w*.19, cy+mark_h*.22), (cx+mark_w*.19, cy+mark_h*.22), (cx, cy-mark_h*.13)], fill=(245,245,255,245))
    crown = [(cx-radius*.34, cy-radius*.86), (cx-radius*.20, cy-radius*1.02), (cx, cy-radius*.88), (cx+radius*.20, cy-radius*1.02), (cx+radius*.34, cy-radius*.86)]
    draw.line(crown, fill=(255,255,255,220), width=max(3, int(unit*.008)), joint="curve")
    # Name plate sized for both square icon and wide banner.
    try:
        font_size = max(22, int(min(w, h) * (0.075 if h > w else 0.105)))
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
        small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", max(12, int(font_size*.30)))
    except OSError:
        font, small = ImageFont.load_default(), ImageFont.load_default()
    label = name.strip()[:26] or "GAMING COMMUNITY"
    max_text_width = w * 0.82
    while draw.textbbox((0,0), label, font=font)[2] > max_text_width and font_size > 16:
        font_size -= 2
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
        except OSError:
            break
    bbox = draw.textbbox((0,0), label, font=font)
    tx = (w - (bbox[2]-bbox[0])) / 2
    ty = h * (0.70 if h > w else 0.72)
    draw.text((tx+2, ty+3), label, font=font, fill=(0,0,0,150), stroke_width=1)
    draw.text((tx, ty), label, font=font, fill=(255,255,255,255))
    sub = "MINECRAFT  •  ROBLOX"
    sb = draw.textbbox((0,0), sub, font=small)
    draw.text(((w-(sb[2]-sb[0]))/2, ty + (bbox[3]-bbox[1]) + unit*.035), sub, font=small, fill=(*accent,235))
    out = io.BytesIO()
    image.save(out, format="PNG", optimize=True)
    return out.getvalue()


class GameJoinModal(discord.ui.Modal):
    def __init__(self, game: str, role_id: int, guild_id: int | None = None, bot=None):
        super().__init__(title="Minecraft Registration" if game == "minecraft" else "Roblox Registration")
        self.game, self.role_id, self.guild_id, self.bot = game, role_id, guild_id, bot
        self.player_name = discord.ui.TextInput(label="اسمك داخل اللعبة / Username", max_length=32, required=True)
        self.experience = discord.ui.TextInput(label="خبرتك أو لعبتك المفضلة", max_length=100, required=False)
        self.add_item(self.player_name)
        self.add_item(self.experience)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild or (self.bot.get_guild(self.guild_id) if self.bot and self.guild_id else None)
        if guild is None:
            await interaction.response.send_message("تعذر العثور على السيرفر المرتبط بالتسجيل.", ephemeral=True)
            return
        member = interaction.user if isinstance(interaction.user, discord.Member) else guild.get_member(interaction.user.id)
        if member is None:
            try:
                member = await guild.fetch_member(interaction.user.id)
            except discord.NotFound:
                await interaction.response.send_message("لم أجد عضويتك في السيرفر المرتبط بهذا التسجيل.", ephemeral=True)
                return
        role = guild.get_role(self.role_id)
        if role is None:
            await interaction.response.send_message("رتبة اللعبة غير موجودة. اطلب من الإدارة إعادة إعداد اللوحة.", ephemeral=True)
            return
        try:
            await member.add_roles(role, reason="Game community self-registration")
            await interaction.response.send_message(
                f"تم تسجيلك في قسم **{self.game.title()}** وإضافة رتبتك. اسمك داخل اللعبة: **{self.player_name.value}**. ستظهر لك قنوات لعبتك الآن.",
                ephemeral=True,
            )
        except discord.Forbidden:
            await interaction.response.send_message("لا أستطيع إضافة الرتبة. ارفع رتبة البوت فوق رتب الألعاب.", ephemeral=True)


class GameJoinView(discord.ui.View):
    def __init__(self, minecraft_role: int, roblox_role: int, guild_id: int | None = None, bot=None):
        super().__init__(timeout=None)
        self.minecraft_role, self.roblox_role = minecraft_role, roblox_role
        self.guild_id, self.bot = guild_id, bot

    @discord.ui.button(label="Minecraft", emoji="⛏️", style=discord.ButtonStyle.success, custom_id="aqaar:join:minecraft")
    async def minecraft(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(GameJoinModal("minecraft", self.minecraft_role, self.guild_id, self.bot))

    @discord.ui.button(label="Roblox", emoji="🎮", style=discord.ButtonStyle.primary, custom_id="aqaar:join:roblox")
    async def roblox(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(GameJoinModal("roblox", self.roblox_role, self.guild_id, self.bot))


class SetupConfirmView(discord.ui.View):
    def __init__(self, cog, owner_id: int, name: str, palette: str, channel: discord.TextChannel, reference: bytes | None):
        super().__init__(timeout=120)
        self.cog, self.owner_id, self.name, self.palette, self.channel, self.reference = cog, owner_id, name, palette, channel, reference
        self.completed = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("هذا الطلب خاص بالمدير الذي أنشأه.", ephemeral=True)
            return False
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("هذا الإجراء للإدارة فقط.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="تأكيد إنشاء مجتمع اللعبتين", style=discord.ButtonStyle.success, emoji="🚀")
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.completed:
            await interaction.response.send_message("تم تنفيذ هذا الطلب مسبقاً.", ephemeral=True)
            return
        self.completed = True
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(content="جارٍ إنشاء الرتب والقنوات وتطبيق التصميم...", view=self)
        guild = interaction.guild
        try:
            bot_member = guild.me if guild else None
            if guild is None or bot_member is None or not bot_member.guild_permissions.manage_roles or not bot_member.guild_permissions.manage_channels:
                raise PermissionError("البوت يحتاج Manage Roles وManage Channels.")
            admin_role = discord.utils.get(guild.roles, name="Game Admin") or await guild.create_role(name="Game Admin", colour=discord.Colour(0xA78BFA), hoist=True, reason="Aqaar game community")
            roles = {}
            for game, title, color in (("minecraft", "Minecraft", 0x55A630), ("roblox", "Roblox", 0xE67E22)):
                role = discord.utils.get(guild.roles, name=title) or await guild.create_role(name=title, colour=discord.Colour(color), reason="Aqaar game community")
                roles[game] = role
            everyone = guild.default_role
            admin_overwrite = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
            for game, spec in GAME_CHANNELS.items():
                role = roles[game]
                category = discord.utils.get(guild.categories, name=spec["category"])
                overwrites = {
                    everyone: discord.PermissionOverwrite(view_channel=False),
                    role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True),
                    admin_role: admin_overwrite,
                    bot_member: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, read_message_history=True, connect=True, speak=True),
                }
                if category is None:
                    category = await guild.create_category(spec["category"], overwrites=overwrites, reason="Aqaar game community")
                else:
                    await category.edit(overwrites=overwrites, reason="Aqaar game community permissions")
                for channel_name in spec["channels"]:
                    if channel_name.endswith("-voice"):
                        existing = discord.utils.get(guild.voice_channels, name=channel_name)
                        if existing is None:
                            await guild.create_voice_channel(channel_name, category=category, reason="Aqaar game community")
                        elif existing.category_id != category.id:
                            await existing.edit(category=category, sync_permissions=True)
                    else:
                        existing = discord.utils.get(guild.text_channels, name=channel_name)
                        if existing is None:
                            await guild.create_text_channel(channel_name, category=category, topic=f"{game.title()} community", reason="Aqaar game community")
                        elif existing.category_id != category.id:
                            await existing.edit(category=category, sync_permissions=True)
            if guild.name != self.name:
                await guild.edit(name=self.name, reason="Aqaar AI game server setup")
            icon_bytes = make_server_art(self.name, self.palette, reference=self.reference)
            await guild.edit(icon=icon_bytes, reason="Aqaar server branding")
            panel = discord.Embed(title=f"🎮 مرحباً بك في {self.name}", description="اختر لعبتك لإكمال التسجيل وفتح قنواتها. قسم الإدارة يرى القسمين.", colour=discord.Colour.from_rgb(*PALETTES[self.palette]))
            panel.set_image(url="attachment://game-community.png")
            art = discord.File(io.BytesIO(make_server_art(self.name, self.palette, (1200, 420), self.reference)), filename="game-community.png")
            panel_message = await self.channel.send(embed=panel, file=art, view=GameJoinView(roles["minecraft"].id, roles["roblox"].id, guild.id, self.cog.bot))
            await self.cog.bot.db.set_setting(guild.id, "game_join_panel", {"message_id": panel_message.id, "channel_id": self.channel.id, "minecraft_role_id": roles["minecraft"].id, "roblox_role_id": roles["roblox"].id})
            await interaction.edit_original_response(content=f"اكتمل إعداد **{self.name}**. تم إنشاء رتب اللعبتين وقنواتهما ولوحة اختيار اللعبة.", view=self)
        except Exception as exc:
            self.cog.bot.logger.exception("Game community setup failed")
            await interaction.edit_original_response(content=f"تعذر إكمال الإعداد: {str(exc)[:450]}", view=self)

    @discord.ui.button(label="إلغاء", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.completed = True
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(content="تم الإلغاء دون تغيير السيرفر.", view=self)


class GameCommunityCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._restored_guilds: set[int] = set()

    @commands.Cog.listener()
    async def on_ready(self):
        for guild in self.bot.guilds:
            if guild.id in self._restored_guilds:
                continue
            config = await self.bot.db.get_setting(guild.id, "game_join_panel")
            if config:
                try:
                    self.bot.add_view(GameJoinView(int(config["minecraft_role_id"]), int(config["roblox_role_id"]), guild.id, self.bot), message_id=int(config["message_id"]))
                except (KeyError, TypeError, ValueError):
                    self.bot.logger.exception("Could not restore game join panel for guild %s", guild.id)
            self._restored_guilds.add(guild.id)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        config = await self.bot.db.get_setting(member.guild.id, "game_join_panel")
        if not config:
            return
        try:
            embed = discord.Embed(
                title=f"مرحباً بك في {member.guild.name}",
                description="قبل دخول مجتمع السيرفر، اختر لعبتك وأكمل أسئلة التسجيل. بعد التسجيل ستُفتح لك قنوات لعبتك تلقائياً.",
                colour=discord.Colour.from_rgb(*PALETTES["purple"]),
            )
            view = GameJoinView(
                int(config["minecraft_role_id"]),
                int(config["roblox_role_id"]),
                member.guild.id,
                self.bot,
            )
            await member.send(embed=embed, view=view)
        except (discord.Forbidden, discord.HTTPException):
            self.bot.logger.info("Could not DM game registration to member %s in guild %s", member.id, member.guild.id)

    @app_commands.command(name="game_setup_panel", description="إنشاء مجتمع Minecraft وRoblox معاً")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_guild=True, manage_channels=True, manage_roles=True)
    @app_commands.describe(server_name="اسم السيرفر الجديد", channel="القناة التي ستظهر فيها لوحة اختيار اللعبة", palette="لون التصميم", reference_image="صورة مرجعية اختيارية للتصميم")
    @app_commands.choices(palette=[app_commands.Choice(name="بنفسجي", value="purple"), app_commands.Choice(name="زمردي", value="emerald"), app_commands.Choice(name="أزرق", value="blue"), app_commands.Choice(name="أحمر", value="red"), app_commands.Choice(name="ذهبي", value="gold")])
    async def game_setup_panel(self, interaction: discord.Interaction, server_name: str, channel: discord.TextChannel, palette: app_commands.Choice[str] = None, reference_image: discord.Attachment = None):
        if not re.fullmatch(r"[\w\-\sء-ي]{2,80}", server_name, flags=re.UNICODE):
            await interaction.response.send_message("اسم السيرفر غير صالح. استخدم من 2 إلى 80 حرفاً.", ephemeral=True)
            return
        if interaction.guild is None:
            await interaction.response.send_message("هذا الأمر داخل السيرفر فقط.", ephemeral=True)
            return
        reference = None
        if reference_image:
            if reference_image.content_type not in {"image/png", "image/jpeg", "image/webp"} or reference_image.size > 8_000_000:
                await interaction.response.send_message("ارفع صورة PNG أو JPG أو WEBP بحجم أقل من 8MB.", ephemeral=True)
                return
            reference = await reference_image.read()
        selected = palette.value if palette else "purple"
        embed = discord.Embed(title="معاينة مجتمع اللعبتين", description=f"اسم السيرفر: **{server_name}**\nالأقسام: Minecraft وRoblox\nاللون: **{selected}**\nسيتم إنشاء رتب منفصلة وقنوات مخفية عن اللعبة الأخرى. الإدارة ترى القسمين.\n\nلن يتم حذف القنوات الحالية.", colour=discord.Colour.from_rgb(*PALETTES[selected]))
        art = discord.File(io.BytesIO(make_server_art(server_name, selected, (1200, 420), reference)), filename="preview.png")
        embed.set_image(url="attachment://preview.png")
        view = SetupConfirmView(self, interaction.user.id, server_name, selected, channel, reference)
        await interaction.response.send_message(embed=embed, file=art, view=view, ephemeral=True)


async def setup(bot):
    await bot.add_cog(GameCommunityCog(bot))

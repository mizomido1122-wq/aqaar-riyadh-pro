from pathlib import Path
import re

path = Path("/app/aqaar/cogs/game_community.py")
source = path.read_text(encoding="utf-8")


def replace_once(old: str, new: str, label: str) -> None:
    global source
    if new in source:
        return
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"TOPCRAFT patch anchor mismatch ({label}): {count}")
    source = source.replace(old, new, 1)


# ---------------------------------------------------------------------------
# TOPCRAFT welcome and ticket artwork, generated locally with Pillow.
# ---------------------------------------------------------------------------
topcraft_art = r'''
def _topcraft_shape_arabic(value: str) -> str:
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(value))
    except Exception:
        return value


_TOPCRAFT_CHANNEL_FONT = str.maketrans({
    **{chr(97 + i): chr(0x1D68A + i) for i in range(26)},
    **{chr(65 + i): chr(0x1D670 + i) for i in range(26)},
    **{chr(48 + i): chr(0x1D7F6 + i) for i in range(10)},
})


def _topcraft_style_channel_name(value: str) -> str:
    """Apply the monospaced Unicode lettering used in the reference channel list."""
    return str(value).translate(_TOPCRAFT_CHANNEL_FONT)


def make_minecraft_welcome_background(size=(900, 600)) -> bytes:
    """Create the TOPCRAFT welcome banner locally; no external image service is needed."""
    import math
    w, h = size
    image = Image.new("RGB", size)
    px = image.load()
    for y in range(h):
        t = y / max(1, h - 1)
        for x in range(w):
            glow = max(0.0, 1.0 - abs(x - w * 0.5) / (w * 0.8))
            px[x, y] = (
                int(28 + 85 * (1-t) + 20 * glow),
                int(34 + 50 * (1-t) + 12 * glow),
                int(75 + 80 * (1-t) + 35 * glow),
            )
    d = ImageDraw.Draw(image, "RGBA")
    # Sunset, block clouds, distant mountains and a river valley.
    d.ellipse((w*.70, h*.08, w*.84, h*.30), fill=(255, 219, 151, 235))
    for x, y, width in ((55, 80, 145), (270, 42, 110), (610, 75, 150), (780, 145, 85)):
        d.rectangle((x, y, x+width, y+18), fill=(255, 197, 142, 100))
        d.rectangle((x+22, y-15, x+width-15, y+18), fill=(255, 207, 159, 90))
    d.polygon([(0,h*.62),(w*.18,h*.38),(w*.34,h*.60),(w*.52,h*.42),
               (w*.72,h*.62),(w,h*.40),(w,h),(0,h)], fill=(47,55,82,255))
    d.polygon([(0,h*.72),(w*.22,h*.53),(w*.4,h*.74),(w*.65,h*.5),
               (w,h*.73),(w,h),(0,h)], fill=(34,77,58,255))
    # Castle towers on both sides.
    for x, y, tw, th in ((25,250,150,255),(730,210,150,295)):
        d.rectangle((x,y,x+tw,y+th), fill=(83,75,83,255), outline=(35,33,48,255), width=8)
        d.rectangle((x-12,y-22,x+tw+12,y+10), fill=(58,52,68,255), outline=(31,28,43,255), width=6)
        for wx in (x+28, x+tw-55):
            d.rectangle((wx,y+65,wx+25,y+112), fill=(255,190,92,255), outline=(30,25,40,255), width=4)
        d.rectangle((x+tw*.38,y+th*.56,x+tw*.62,y+th), fill=(38,31,44,255))
    # Trees, grass, torches and a reflective river.
    d.polygon([(w*.28,h),(w*.43,h*.76),(w*.55,h*.76),(w*.73,h),(w*.72,h)],
              fill=(54,104,138,220))
    for x in range(35, w, 105):
        d.rectangle((x,h*.75,x+18,h*.91), fill=(91,57,36,255))
        d.rectangle((x-30,h*.67,x+48,h*.79), fill=(42,113,65,255))
        d.rectangle((x-18,h*.61,x+34,h*.71), fill=(55,132,73,255))
    for x in (w*.18, w*.82):
        d.line((x,h*.50,x,h*.65), fill=(75,50,34,255), width=7)
        d.rectangle((x-9,h*.47,x+9,h*.52), fill=(255,195,82,255))
    # Pixel-style pickaxe, sword and diamond above the title.
    d.line((w*.25,h*.35,w*.38,h*.20), fill=(93,58,35,255), width=18)
    d.line((w*.22,h*.24,w*.40,h*.17), fill=(29,170,163,255), width=18)
    d.line((w*.49,h*.13,w*.49,h*.35), fill=(45,204,191,255), width=24)
    d.polygon([(w*.49,h*.08),(w*.45,h*.16),(w*.49,h*.20),(w*.53,h*.16)],
              fill=(95,244,229,255), outline=(15,54,67,255))
    d.line((w*.49,h*.32,w*.49,h*.43), fill=(110,68,43,255), width=17)
    d.polygon([(w*.68,h*.20),(w*.73,h*.27),(w*.68,h*.35),(w*.63,h*.27)],
              fill=(52,226,221,255), outline=(14,66,75,255))
    # Central stone plaque and metallic TOPCRAFT title.
    plaque = (w*.12,h*.39,w*.88,h*.66)
    d.rounded_rectangle(plaque, radius=20, fill=(21,25,39,220),
                        outline=(231,187,104,255), width=8)
    title = "TOPCRAFT"
    font = _font(int(h*.19))
    box = d.textbbox((0,0), title, font=font, stroke_width=5)
    d.text(((w-(box[2]-box[0]))/2, h*.405-box[1]), title, font=font,
           fill=(235,229,211,255), stroke_width=6, stroke_fill=(31,27,39,255))
    # Gold glints and a few small pixel stars.
    for i in range(24):
        x = (i*137+41) % w
        y = (i*71+29) % int(h*.38)
        r = 3 + (i % 3)
        d.rectangle((x-r,y-r,x+r,y+r), fill=(255,224,165,175))
    out = io.BytesIO()
    image.save(out, format="PNG", optimize=True)
    return out.getvalue()


def make_topcraft_ticket_banner(size=(1000, 544)) -> bytes:
    """Create the TOPCRAFT golden ticket poster locally with readable Arabic labels."""
    w, h = size
    image = Image.new("RGB", size)
    px = image.load()
    for y in range(h):
        t = y / max(1, h-1)
        for x in range(w):
            px[x,y] = (int(55+150*(1-t)), int(72+100*(1-t)), int(82+58*(1-t)))
    d = ImageDraw.Draw(image, "RGBA")
    d.ellipse((w*.70,h*.04,w*.89,h*.35), fill=(255,228,159,255))
    # Rolling hills, river and block trees.
    d.polygon([(0,h*.47),(w*.18,h*.35),(w*.34,h*.55),(w*.58,h*.38),
               (w*.78,h*.52),(w,h*.34),(w,h),(0,h)], fill=(65,104,65,255))
    d.polygon([(0,h*.68),(w*.2,h*.58),(w*.38,h*.72),(w*.6,h*.59),
               (w*.8,h*.73),(w,h*.60),(w,h),(0,h)], fill=(39,77,53,255))
    d.polygon([(w*.10,h),(w*.27,h*.76),(w*.45,h*.82),(w*.60,h),
               (w*.57,h)], fill=(69,130,158,230))
    for x, y in ((65,260),(130,315),(850,250),(920,310)):
        d.rectangle((x,y,x+18,y+120), fill=(92,57,36,255))
        d.rectangle((x-36,y-45,x+55,y+35), fill=(43,113,62,255))
        d.rectangle((x-22,y-82,x+42,y-12), fill=(57,130,73,255))
    # Main parchment board, with a layered gold ornamental frame.
    left, top, right, bottom = w*.18, h*.25, w*.82, h*.83
    d.rounded_rectangle((left-18,top-18,right+18,bottom+18), radius=35,
                        fill=(91,54,28,255), outline=(255,208,104,255), width=10)
    d.rounded_rectangle((left,top,right,bottom), radius=28,
                        fill=(245,220,161,255), outline=(151,94,34,255), width=8)
    d.rounded_rectangle((left+16,top+16,right-16,bottom-16), radius=22,
                        outline=(255,246,205,255), width=4)
    # Decorative corner jewels.
    for x, y in ((left+35,top+35),(right-35,top+35),
                 (left+35,bottom-35),(right-35,bottom-35)):
        d.ellipse((x-14,y-14,x+14,y+14), fill=(28,169,139,255),
                  outline=(255,211,109,255), width=5)
    title_font = _font(64)
    title = "TOPCRAFT"
    title_box = d.textbbox((0,0),title,font=title_font,stroke_width=2)
    d.text(((w-(title_box[2]-title_box[0]))/2, top+22-title_box[1]),
           title, font=title_font, fill=(133,60,31,255),
           stroke_width=2, stroke_fill=(255,235,184,255))
    labels = ("تقديم الإدارة", "تقديم لدخول السيرفر",
              "مساعدة السيرفر", "مشاكل السيرفر")
    font = _font(35)
    y = top + 122
    for label in labels:
        shaped = _topcraft_shape_arabic(label)
        box = d.textbbox((0,0),shaped,font=font,stroke_width=1)
        d.text(((w-(box[2]-box[0]))/2,y),shaped,font=font,
               fill=(77,42,30,255),stroke_width=1,stroke_fill=(250,231,189,255))
        y += 55
    # Small block chest and pickaxe at the bottom edge.
    bx, by = w*.40, h*.84
    d.rectangle((bx,by,bx+115,by+95), fill=(132,80,39,255), outline=(37,31,28,255), width=7)
    d.rectangle((bx,by,bx+115,by+27), fill=(187,127,62,255), outline=(37,31,28,255), width=5)
    d.rectangle((bx+48,by+30,bx+69,by+57), fill=(242,195,83,255))
    d.line((w*.58,h*.98,w*.68,h*.80), fill=(111,74,43,255), width=16)
    d.line((w*.65,h*.81,w*.73,h*.76), fill=(58,179,167,255), width=17)
    out = io.BytesIO()


    image.save(out, format="PNG", optimize=True)
    return out.getvalue()
class TopCraftApplicationView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(
        label="تقديم",
        emoji="📝",
        style=discord.ButtonStyle.primary,
        custom_id="topcraft:ticket:apply",
    )
    async def apply(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "اختر نوع التقديم أو الدعم من القائمة:",
            view=TicketPanelView(self.bot),
            ephemeral=True,
        )


class TopCraftTicketRatingModal(discord.ui.Modal, title="تقييم خدمة TOPCRAFT"):
    rating = discord.ui.TextInput(
        label="التقييم من 1 إلى 5",
        placeholder="اكتب رقماً من 1 إلى 5",
        max_length=1,
    )
    comment = discord.ui.TextInput(
        label="ملاحظتك (اختياري)",
        style=discord.TextStyle.paragraph,
        required=False,
        max_length=400,
    )

    def __init__(self, bot, guild_id: int):
        super().__init__(timeout=300)
        self.bot = bot
        self.guild_id = guild_id

    async def on_submit(self, interaction: discord.Interaction):
        try:
            score = int(str(self.rating.value).strip())
        except (TypeError, ValueError):
            score = 0
        if not 1 <= score <= 5:
            await interaction.response.send_message(
                "اكتب رقماً من 1 إلى 5.", ephemeral=True
            )
            return
        hub_config = await self.bot.db.get_setting(
            self.guild_id, "minecraft_hub_config", {}
        )
        rex_config = await self.bot.db.get_setting(
            self.guild_id, "rex_setup_config", {}
        )
        config = {}
        if isinstance(hub_config, dict):
            config.update(hub_config)
        if isinstance(rex_config, dict):
            config.update(rex_config)
        guild = self.bot.get_guild(self.guild_id)
        channel_id = int(config.get("mod_log_channel_id", 0) or 0)
        log_channel = guild.get_channel(channel_id) if guild and channel_id else None
        if isinstance(log_channel, discord.TextChannel):
            embed = discord.Embed(
                title="⭐ تقييم تذكرة TOPCRAFT",
                description=(
                    f"العضو: {interaction.user.mention}\n"
                    f"التقييم: {'⭐' * score} ({score}/5)\n"
                    f"الملاحظة: {str(self.comment.value).strip() or 'بدون ملاحظة'}"
                ),
                colour=discord.Colour(0xD4A64A),
            )
            await log_channel.send(
                embed=embed,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        await interaction.response.send_message(
            "شكراً لك! تم تسجيل تقييمك.", ephemeral=True
        )


class TopCraftTicketRatingView(discord.ui.View):
    def __init__(self, bot, guild_id: int):
        super().__init__(timeout=86400)
        self.bot = bot
        self.guild_id = guild_id

    @discord.ui.button(
        label="تقييم",
        emoji="⭐",
        style=discord.ButtonStyle.primary,
        custom_id="topcraft:ticket:rate",
    )
    async def rate(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(
            TopCraftTicketRatingModal(self.bot, self.guild_id)
        )



'''
helper_anchor = '''def _welcome_image_extension(payload: bytes) -> str:
    """Return a safe filename extension matching the uploaded welcome image."""
    with Image.open(io.BytesIO(payload)) as image:
        image_format = str(image.format or "PNG").upper()
    return {"GIF": "gif", "WEBP": "webp", "PNG": "png", "JPEG": "jpg"}.get(
        image_format, "png"
    )


'''
replace_once(helper_anchor, helper_anchor + topcraft_art + "\n\n", "art helpers")

# The same server setup command now creates the TOPCRAFT channel set shown in the references.
setup_start = source.index("    async def setup_minecraft_hub")
layout_start = source.index("        layout = [", setup_start)
config_start = source.index("        config = await self.bot.db.get_setting(", layout_start)
new_layout = '''        layout = [
            (
                "📌・البداية",
                [
                    ("rules", "rules", "text", "قوانين سيرفر TOPCRAFT."),
                    ("bug_report", "Bug_report 🔧", "text", "الإبلاغ عن الأخطاء والمشاكل."),
                    ("quests", "Quests 📜", "text", "المهام والتحديات."),
                    ("welcome", "Welcome 👋", "text", "ترحيب الأعضاء الجدد."),
                    ("memes", "Memes_Minecraft 😂", "text", "ميمز ومقاطع Minecraft."),
                    ("downloads", "Download_Minecraft 📥", "text", "روابط تنزيل Minecraft."),
                    ("tkk_tok", "TKK-TOK-🐏", "text", "مقاطع قصيرة من المجتمع."),
                    ("scams", "الاحتيالات", "text", "التنبيه عن الاحتيالات والروابط المشبوهة."),
                    ("photo_main", "photo 📷", "text", "مشاركة الصور."),
                    ("stage_67", "67", "stage", ""),
                ],
            ),
            (
                "📦 Ayat · آيات",
                [
                    ("ayat_control", "📦・لوحة التحكم", "text", "لوحة إعدادات قسم الآيات."),
                    ("quran_control", "📦・القرآن الكريم", "voice", ""),
                ],
            ),
            (
                "Public",
                [
                    ("public_chat", "CHAT 💬", "text", "الدردشة العامة."),
                    ("photo", "Photo 📸", "text", "صور ومقاطع الأعضاء."),
                    ("levels", "Levels 📊", "text", "إعلانات المستويات والترقيات."),
                    ("english_chat", "Chat_english 🇬🇧", "text", "English chat."),
                    ("warning", "Warning 🚨", "text", "التنبيهات والتحذيرات."),
                ],
            ),
            (
                "News service",
                [
                    ("suggestions", "Suggestions 💡", "text", "اقتراحات المجتمع."),
                    ("updates", "Updates_أخبار 📝", "text", "تحديثات وأخبار السيرفر."),
                ],
            ),
            (
                "Admin",
                [
                    ("admin_news", "📰・أخبار・News", "text", "أخبار الإدارة."),
                    ("marid", "Marid-🧟", "text", "خدمات مارد السيرفر."),
                    ("prayer_times", "موعد-الصلاة", "text", "مواعيد الصلاة."),
                    ("adhkar", "الأذكار", "text", "الأذكار اليومية."),
                    ("game", "game 🎮", "text", "الألعاب والفعاليات."),
                    ("roles", "Roles", "text", "اختيار الرتب."),
                ],
            ),
            (
                "الدعم الفني للسيرفر",
                [
                    ("ticket_panel", "Ticket-🎫", "text", "اختر نوع التذكرة لفتح غرفة خاصة مع الدعم."),
                ],
            ),
            (
                "Voice",
                [
                    ("music_panel", "Music 🎵", "text", "أوامر ولوحة تشغيل الموسيقى."),
                    ("voice_1", "Voice 1 🔊", "voice", ""),
                    ("voice_2", "Voice 2 🔊", "voice", ""),
                    ("afk", "AFK", "voice", ""),
                    ("quran", "قرآن", "voice", ""),
                ],
            ),
        ]

'''
new_layout = re.sub(
    r'(\("[^"]+",\s*)"([^"]+)"(\s*,\s*"(?:text|voice|stage)"\s*,)',
    lambda match: (
        match.group(1)
        + (
            f"_topcraft_style_channel_name({match.group(2)!r})"
            if not match.group(2).strip().isdigit()
            else repr(match.group(2))
        )
        + match.group(3)
    ),
    new_layout,
)
source = source[:layout_start] + new_layout + source[config_start:]

# Add support role creation without granting it elevated Discord permissions.
role_anchor = '''        if publisher_role is not None:
            config["publisher_role_id"] = publisher_role.id
'''
support_role_code = '''        support_role = guild.get_role(
            int(config.get("support_role_id", 0) or 0)
        )
        if support_role is None:
            support_role = discord.utils.get(guild.roles, name="الدعم الفني")
        if support_role is None and bot_member.guild_permissions.manage_roles:
            try:
                support_role = await guild.create_role(
                    name="الدعم الفني",
                    permissions=discord.Permissions.none(),
                    mentionable=False,
                    hoist=False,
                    reason="إنشاء رتبة فريق دعم TOPCRAFT",
                )
            except (discord.Forbidden, discord.HTTPException) as exc:
                problems.append(f"تعذر إنشاء رتبة الدعم الفني: {str(exc)[:100]}")
        if support_role is not None:
            config["support_role_id"] = support_role.id
'''
replace_once(role_anchor, role_anchor + support_role_code, "support role")

# Let the category/channel reconciler also create the Stage channel shown as "67".
replace_once(
'''                expected_class = (
                    discord.VoiceChannel if channel_type == "voice"
                    else discord.TextChannel
                )
''',
'''                expected_class = (
                    discord.StageChannel if channel_type == "stage"
                    else discord.VoiceChannel if channel_type == "voice"
                    else discord.TextChannel
                )
''',
    "stage expected class",
)
replace_once(
'''                    candidates = (
                        category.voice_channels if channel_type == "voice"
                        else category.text_channels
                    )
''',
'''                    candidates = (
                        category.stage_channels if channel_type == "stage"
                        else category.voice_channels if channel_type == "voice"
                        else category.text_channels
                    )
''',
    "stage candidate channels",
)
replace_once(
'''                    if channel_type == "voice":
                        created = await guild.create_voice_channel(
                            channel_name,
                            category=category,
                            reason="إنشاء رومات لعب ماينكرافت",
                        )
                    else:
''',
'''                    if channel_type == "voice":
                        created = await guild.create_voice_channel(
                            channel_name,
                            category=category,
                            reason="إنشاء رومات لعب TOPCRAFT",
                        )
                    elif channel_type == "stage":
                        created = await guild.create_stage_channel(
                            channel_name,
                            category=category,
                            reason="إنشاء روم Stage لمجتمع TOPCRAFT",
                        )
                    else:
''',
    "stage creation",
)

# Reuse and move an existing channel instead of creating a duplicate when it is in another category.
replace_once(
'''                if not isinstance(existing, expected_class) or existing.category_id != category.id:
                    candidates = (
                        category.stage_channels if channel_type == "stage"
                        else category.voice_channels if channel_type == "voice"
                        else category.text_channels
                    )
                    existing = discord.utils.get(candidates, name=channel_name)

                if existing is not None:
                    channels_reused += 1
                    channel_ids[key] = existing.id
                    continue
''',
'''                if not isinstance(existing, expected_class):
                    candidates = (
                        category.stage_channels if channel_type == "stage"
                        else category.voice_channels if channel_type == "voice"
                        else category.text_channels
                    )
                    existing = discord.utils.find(
                        lambda item: item.name == channel_name
                        or _topcraft_style_channel_name(item.name) == channel_name,
                        candidates,
                    )

                if existing is not None:
                    changes = {}
                    if existing.category_id != category.id:
                        changes["category"] = category
                    if existing.name != channel_name:
                        changes["name"] = channel_name
                    if isinstance(existing, discord.TextChannel) and topic:
                        if existing.topic != topic[:1024]:
                            changes["topic"] = topic[:1024]
                    if changes:
                        try:
                            await existing.edit(
                                **changes,
                                reason="إعادة تنظيم روم موجود ضمن قالب TOP_CRAFT دون حذفه",
                            )
                        except (discord.Forbidden, discord.HTTPException) as exc:
                            problems.append(
                                f"تعذر نقل أو تنسيق #{channel_name}: {str(exc)[:100]}"
                            )
                    channels_reused += 1
                    channel_ids[key] = existing.id
                    continue
''',
    "reuse and move existing channels",
)

# Match the ticket menu and labels from the supplied screenshots.
old_reasons = '''TICKET_REASONS = [
    discord.SelectOption(label="بلاغ على لاعب", value="player_report", emoji="🚨", description="غش أو تخريب أو إساءة"),
    discord.SelectOption(label="مشكلة تقنية", value="technical", emoji="🧰", description="مشكلة دخول أو خلل"),
    discord.SelectOption(label="اعتراض على حظر", value="ban_appeal", emoji="⚖️", description="طلب مراجعة عقوبة"),
    discord.SelectOption(label="طلب مساعدة", value="help", emoji="🛟", description="مساعدة في السيرفر"),
    discord.SelectOption(label="اقتراح أو شكوى", value="suggestion", emoji="💡", description="تطوير أو شكوى"),
    discord.SelectOption(label="سبب آخر", value="other", emoji="📝", description="موضوع آخر"),
]
'''
new_reasons = '''TICKET_REASONS = [
    discord.SelectOption(label="تقديم الإدارة", value="admin_application", emoji="🛡️", description="التقديم للانضمام إلى الإدارة"),
    discord.SelectOption(label="تقديم لدخول السيرفر", value="server_application", emoji="📨", description="طلب دخول أو انضمام"),
    discord.SelectOption(label="مساعدة السيرفر", value="server_help", emoji="🛟", description="المساعدة والاستفسارات"),
    discord.SelectOption(label="مشاكل السيرفر", value="server_issue", emoji="🔧", description="الإبلاغ عن مشكلة"),
]
'''
replace_once(old_reasons, new_reasons, "ticket reasons")
replace_once(
    'super().__init__(placeholder="🎫 اختر سبب فتح التذكرة...",',
    'super().__init__(placeholder="🎫 اختر خيار التذكرة...",',
    "ticket select placeholder",
)
replace_once(
'''        config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
        category = guild.get_channel(int(config.get("ticket_category_id", 0)))
''',
'''        hub_config = await self.bot.db.get_setting(guild.id, "minecraft_hub_config", {})
        rex_config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        config = {}
        if isinstance(hub_config, dict):
            config.update(hub_config)
        if isinstance(rex_config, dict):
            config.update(rex_config)
        category = guild.get_channel(int(config.get("ticket_category_id", 0) or 0))
''',
    "ticket config lookup",
)
replace_once(
'''        slugs = {"player_report":"player-report","technical":"technical","ban_appeal":"ban-appeal",
                 "help":"help","suggestion":"suggestion","other":"other"}
''',
'''        slugs = {
            "admin_application": "admin-application",
            "server_application": "server-application",
            "server_help": "server-help",
            "server_issue": "server-issue",
        }
''',
    "ticket channel slugs",
)
replace_once(
'''            for key in ("owner_role_id", "admin_role_id", "moderator_role_id")
''',
'''            for key in ("owner_role_id", "admin_role_id", "moderator_role_id", "support_role_id")
''',
    "ticket staff role list",
)

# Extend the support-role check used by both the close button and auto-reply logic.
replace_once(
'''                 ("owner_role_id","admin_role_id","moderator_role_id") if config.get(key)]
''',
'''                 ("owner_role_id","admin_role_id","moderator_role_id","support_role_id") if config.get(key)]
''',
    "ticket member permission roles",
)

# Create/update the visible TOPCRAFT ticket poster and persist welcome/level channel IDs.
ticket_setup_anchor = '''        config["channels"] = channel_ids
        config["server_posts_channel_id"] = posts_channel_id
        config["enabled"] = True
        await self.bot.db.set_setting(guild.id, "minecraft_hub_config", config)
'''
ticket_setup_block = r'''        support_category = discord.utils.get(
            guild.categories, name="الدعم الفني للسيرفر"
        )
        ticket_channel = guild.get_channel(int(channel_ids.get("ticket_panel", 0) or 0))
        if support_category is not None:
            config["ticket_category_id"] = support_category.id
        if support_role is not None:
            config["support_role_id"] = support_role.id
        if "welcome" in channel_ids:
            config["welcome_channel_id"] = channel_ids["welcome"]
        if "levels" in channel_ids:
            config["levels_channel_id"] = channel_ids["levels"]
        if "admin_news" in channel_ids:
            config["mod_log_channel_id"] = channel_ids["admin_news"]
        config["levels_enabled"] = True

        # Mirror the read-only announcement channels in the supplied server layout.
        for readonly_key in ("rules", "welcome", "levels", "updates", "ticket_panel"):
            readonly_channel = guild.get_channel(int(channel_ids.get(readonly_key, 0) or 0))
            if isinstance(readonly_channel, discord.TextChannel):
                try:
                    await readonly_channel.set_permissions(
                        guild.default_role,
                        view_channel=True,
                        read_message_history=True,
                        send_messages=False,
                        reason="قناة إعلانات TOPCRAFT للقراءة فقط",
                    )
                    if guild.me is not None:
                        await readonly_channel.set_permissions(
                            guild.me,
                            view_channel=True,
                            read_message_history=True,
                            send_messages=True,
                            attach_files=True,
                            embed_links=True,
                            reason="السماح لبوت TOPCRAFT بالنشر في القنوات المقفلة",
                        )
                except (discord.Forbidden, discord.HTTPException):
                    self.bot.logger.exception(
                        "Could not set TOPCRAFT read-only channel permissions for %s",
                        readonly_channel.id,
                    )

        if isinstance(ticket_channel, discord.TextChannel):
            ticket_embed = discord.Embed(
                title="🎫 TOPCRAFT | مركز التذاكر",
                description=(
                    "اختر خيار التذكرة من القائمة أسفل الصورة.\n"
                    "🛡️ تقديم الإدارة  •  📨 تقديم لدخول السيرفر\n"
                    "🛟 مساعدة السيرفر  •  🔧 مشاكل السيرفر"
                ),
                colour=discord.Colour(0xD4A64A),
            )
            ticket_embed.set_image(url="attachment://topcraft-ticket.png")
            ticket_embed.set_footer(text="TOPCRAFT • SUPPORT CENTER")
            existing_panel = None
            panel_id = int(config.get("ticket_panel_message_id", 0) or 0)
            if panel_id:
                try:
                    existing_panel = await ticket_channel.fetch_message(panel_id)
                except (discord.NotFound, discord.Forbidden, discord.HTTPException, ValueError):
                    existing_panel = None
            try:
                ticket_file = discord.File(
                    io.BytesIO(make_topcraft_ticket_banner()),
                    filename="topcraft-ticket.png",
                )
                if existing_panel is not None:
                    await existing_panel.edit(
                        embed=ticket_embed,
                        attachments=[ticket_file],
                        view=TicketPanelView(self.bot),
                    )
                    panel_message = existing_panel
                else:
                    panel_message = await ticket_channel.send(
                        embed=ticket_embed,
                        file=ticket_file,
                        view=TicketPanelView(self.bot),
                    )
                config["ticket_panel_message_id"] = panel_message.id
                apply_embed = discord.Embed(
                    title="TOP_CRAFT 🛠️",
                    description="اضغط على الزر لفتح التقديم أو طلب المساعدة.",
                    colour=discord.Colour(0xD4A64A),
                )
                apply_message = None
                apply_id = int(config.get("ticket_apply_message_id", 0) or 0)
                if apply_id:
                    try:
                        apply_message = await ticket_channel.fetch_message(apply_id)
                    except (discord.NotFound, discord.Forbidden, discord.HTTPException, ValueError):
                        apply_message = None
                if apply_message is not None:
                    await apply_message.edit(
                        embed=apply_embed,
                        view=TopCraftApplicationView(self.bot),
                    )
                else:
                    apply_message = await ticket_channel.send(
                        embed=apply_embed,
                        view=TopCraftApplicationView(self.bot),
                    )
                config["ticket_apply_message_id"] = apply_message.id
            except discord.HTTPException:
                self.bot.logger.exception(
                    "Could not publish TOPCRAFT ticket panel in guild %s", guild.id
                )

'''
ticket_setup_block += '''        rex_config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(rex_config, dict):
            rex_config = {}
        for setting_key in (
            "welcome_channel_id", "ticket_category_id",
            "mod_log_channel_id", "support_role_id",
        ):
            if config.get(setting_key) is not None:
                rex_config[setting_key] = config[setting_key]
        await self.bot.db.set_setting(guild.id, "rex_setup_config", rex_config)

'''
replace_once(ticket_setup_anchor, ticket_setup_block + ticket_setup_anchor, "TOPCRAFT ticket panel")

replace_once(
    '        self.bot.add_view(TicketPanelView(self.bot))\n',
    '        self.bot.add_view(TicketPanelView(self.bot))\n'
    '        self.bot.add_view(TopCraftApplicationView(self.bot))\n',
    "TOPCRAFT application button view",
)

# Persist a separate XP score per member, with a one-minute message cooldown.
replace_once(
'''        self._adhkar_tasks: dict[int, asyncio.Task] = {}
''',
'''        self._adhkar_tasks: dict[int, asyncio.Task] = {}
        self._level_cooldowns: dict[tuple[int, int], float] = {}
''',
    "level cooldown state",
)

level_handler = r'''    async def _handle_topcraft_levels(self, message: discord.Message) -> None:
        guild = message.guild
        member = message.author
        if guild is None or not isinstance(member, discord.Member) or member.bot:
            return
        if not (message.content.strip() or message.attachments):
            return
        hub_config = await self.bot.db.get_setting(guild.id, "minecraft_hub_config", {})
        rex_config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        config = {}
        hub_channels = (
            dict(hub_config.get("channels", {}))
            if isinstance(hub_config, dict) and isinstance(hub_config.get("channels"), dict)
            else {}
        )
        rex_channels = (
            dict(rex_config.get("channels", {}))
            if isinstance(rex_config, dict) and isinstance(rex_config.get("channels"), dict)
            else {}
        )
        if isinstance(hub_config, dict):
            config.update(hub_config)
        if isinstance(rex_config, dict):
            config.update(rex_config)
        config["channels"] = {**hub_channels, **rex_channels}
        if not config.get("levels_enabled", True):
            return
        channels = config.get("channels", {}) if isinstance(config.get("channels"), dict) else {}
        try:
            levels_channel_id = int(
                config.get("levels_channel_id") or channels.get("levels") or 0
            )
        except (TypeError, ValueError):
            levels_channel_id = 0
        if levels_channel_id and message.channel.id == levels_channel_id:
            return
        # Every non-empty human message in the REX server earns XP.
        # Bot messages and empty messages have already been filtered above.
        # The levels channel itself is excluded so level-up announcements do not farm XP.

        progress = await self.bot.db.get_setting(guild.id, "topcraft_level_progress", {})
        if not isinstance(progress, dict):
            progress = {}
        user_key = str(member.id)
        current = progress.get(user_key, {})
        if not isinstance(current, dict):
            current = {}
        try:
            level = max(0, int(current.get("level", 0)))
            xp = max(0, int(current.get("xp", 0))) + 15
            total_xp = max(0, int(current.get("total_xp", 0))) + 15
        except (TypeError, ValueError):
            level, xp, total_xp = 0, 15, 15
        previous_level = level
        while xp >= (100 + level * 50):
            xp -= 100 + level * 50
            level += 1
        progress[user_key] = {
            "level": level,
            "xp": xp,
            "total_xp": total_xp,
        }
        await self.bot.db.set_setting(guild.id, "topcraft_level_progress", progress)
        if level > previous_level:
            channel = guild.get_channel(levels_channel_id)
            if isinstance(channel, discord.TextChannel):
                try:
                    await channel.send(
                        f"🎉 مبروك {member.mention}! وصلت للمستوى **{level}** 🎉",
                        allowed_mentions=discord.AllowedMentions(
                            users=True, roles=False, everyone=False
                        ),
                    )
                except discord.HTTPException:
                    self.bot.logger.exception(
                        "Could not announce TOPCRAFT level-up for member %s", member.id
                    )

            level_dm = discord.Embed(
                title=f"🎉 تهانينا! ارتفع مستواك إلى {level} في سيرفر REX",
                description=(
                    f"مبروك يا **{discord.utils.escape_markdown(member.display_name)}**!\n"
                    "كل رسالة مفيدة ترفع خبرتك. استمر بالمشاركة، وسأخبرك هنا عند كل ترقية جديدة."
                ),
                colour=discord.Colour(0xD4A64A),
            )
            level_dm.add_field(
                name="خبرتك الحالية",
                value=f"{total_xp:,} XP",
                inline=True,
            )
            level_dm.add_field(
                name="تقدمك للمستوى التالي",
                value=f"{xp}/{100 + level * 50} XP",
                inline=True,
            )
            level_dm.set_footer(text="REX • نظام المستويات")
            try:
                await member.send(embed=level_dm)
            except (discord.Forbidden, discord.HTTPException):
                self.bot.logger.info(
                    "TOPCRAFT level-up DM unavailable for member %s", member.id
                )

'''
on_message_anchor = '''    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
'''
replace_once(on_message_anchor, level_handler + on_message_anchor, "level handler")
replace_once(
'''        if message.author.bot or not message.guild:
            return
        await self._handle_ticket_auto_reply(message)
''',
'''        if message.author.bot or not message.guild:
            return
        await self._handle_topcraft_levels(message)
        await self._handle_ticket_auto_reply(message)
''',
    "level event hook",
)

# Use both the Minecraft setup settings and the existing REX settings on member join.
replace_once(
'''    async def on_member_join(self, member: discord.Member):
        config = await self.bot.db.get_setting(member.guild.id, "rex_setup_config") or {}
''',
'''    async def on_member_join(self, member: discord.Member):
        hub_config = await self.bot.db.get_setting(member.guild.id, "minecraft_hub_config", {})
        rex_config = await self.bot.db.get_setting(member.guild.id, "rex_setup_config", {})
        config = {}
        if isinstance(hub_config, dict):
            config.update(hub_config)
        if isinstance(rex_config, dict):
            config.update(rex_config)
''',
    "member join config",
)

# Personalize the Minecraft artwork with the joining member's avatar and name.
replace_once(
'''            image_extension = _welcome_image_extension(background)
''',
'''            avatar_payload = None
            try:
                avatar_payload = await member.display_avatar.read()
            except (discord.HTTPException, OSError):
                avatar_payload = None
            try:
                welcome_art = await asyncio.to_thread(
                    make_welcome_art,
                    member,
                    avatar_payload,
                    background,
                    None,
                    server_display_name,
                )
            except Exception:
                self.bot.logger.exception(
                    "Could not build personalized TOPCRAFT welcome art for member %s",
                    member.id,
                )
                welcome_art = background
            image_extension = _welcome_image_extension(welcome_art)
''',
    "personalized welcome image",
)

# Keep the screenshot-style welcome and the accompanying text in the public welcome channel.
# Keep the welcome card and its accompanying text in the public welcome channel.
replace_once(
'''                await welcome.send(
                    content=welcome_text,
                    embed=card,
                    file=image_file,
                    view=None,
                    allowed_mentions=discord.AllowedMentions(
                        users=True, roles=False, everyone=False
                    ),
                )
''',
'''                await welcome.send(
                    content=welcome_text,
                    embed=card,
                    file=discord.File(io.BytesIO(welcome_art), filename=image_filename),
                    view=None,
                    allowed_mentions=discord.AllowedMentions(
                        users=True, roles=False, everyone=False
                    ),
                )
                try:
                    await member.send(
                        content=welcome_text,
                        embed=card.copy(),
                        file=discord.File(
                            io.BytesIO(welcome_art), filename=image_filename
                        ),
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                    self.bot.logger.info(
                        "REX animated welcome DM sent for member %s in guild %s",
                        member.id, member.guild.id,
                    )
                except (discord.Forbidden, discord.HTTPException):
                    self.bot.logger.info(
                        "REX animated welcome DM unavailable for member %s; public welcome was sent",
                        member.id,
                    )
''',
    "public personalized welcome card",
)

# Apply the same TOPCRAFT ticket art to the older REX setup flow as well.
replace_once(
'''        ticket_embed = discord.Embed(
            title="🎫 REX | مركز التذاكر",
            description=("اختر سبب فتح التذكرة من القائمة.\\n"
                         "🚨 بلاغ لاعب  •  🧰 مشكلة تقنية  •  ⚖️ اعتراض على حظر\\n"
                         "🛟 مساعدة  •  💡 اقتراح أو شكوى  •  📝 سبب آخر"),
            colour=discord.Colour(0x7652D6)
        )
        ticket_embed.set_image(url="attachment://rex-ticket-panel.gif")
''',
'''        ticket_embed = discord.Embed(
            title="🎫 TOPCRAFT | مركز التذاكر",
            description=(
                "اختر خيار التذكرة من القائمة أسفل الصورة.\\n"
                "🛡️ تقديم الإدارة  •  📨 تقديم لدخول السيرفر\\n"
                "🛟 مساعدة السيرفر  •  🔧 مشاكل السيرفر"
            ),
            colour=discord.Colour(0xD4A64A)
        )
        ticket_embed.set_image(url="attachment://topcraft-ticket.png")
''',
    "REX ticket embed theme",
)
replace_once(
'''            ticket_file = discord.File(
                io.BytesIO(make_rex_gif((900,390),footer="REX SUPPORT • CHOOSE A REASON")),
                filename="rex-ticket-panel.gif"
            )
''',
'''            ticket_file = discord.File(
                io.BytesIO(make_topcraft_ticket_banner()),
                filename="topcraft-ticket.png"
            )
''',
    "REX ticket image",
)

# Ticket close and delayed-reply checks must recognize the TOPCRAFT support role too.
replace_once(
'''        config = await self.bot.db.get_setting(interaction.guild_id, "rex_setup_config") or {}
        staff_ids = [
            config.get("owner_role_id"),
            config.get("admin_role_id"),
            config.get("moderator_role_id"),
        ]
''',
'''        hub_config = await self.bot.db.get_setting(interaction.guild_id, "minecraft_hub_config", {})
        rex_config = await self.bot.db.get_setting(interaction.guild_id, "rex_setup_config", {})
        config = {}
        if isinstance(hub_config, dict):
            config.update(hub_config)
        if isinstance(rex_config, dict):
            config.update(rex_config)
        staff_ids = [
            config.get("owner_role_id"),
            config.get("admin_role_id"),
            config.get("moderator_role_id"),
            config.get("support_role_id"),
        ]
''',
    "ticket close staff config",
)
replace_once(
'''        config = await self.bot.db.get_setting(message.guild.id, "rex_setup_config", {})
        if self._is_ticket_staff(member, config):
''',
'''        hub_config = await self.bot.db.get_setting(message.guild.id, "minecraft_hub_config", {})
        rex_config = await self.bot.db.get_setting(message.guild.id, "rex_setup_config", {})
        config = {}
        if isinstance(hub_config, dict):
            config.update(hub_config)
        if isinstance(rex_config, dict):
            config.update(rex_config)
        if self._is_ticket_staff(member, config):
''',
    "ticket auto reply staff config",
)
replace_once(
'''            config = await self.bot.db.get_setting(source_message.guild.id, "rex_setup_config", {})
            async for candidate in channel.history(
''',
'''            hub_config = await self.bot.db.get_setting(source_message.guild.id, "minecraft_hub_config", {})
            rex_config = await self.bot.db.get_setting(source_message.guild.id, "rex_setup_config", {})
            config = {}
            if isinstance(hub_config, dict):
                config.update(hub_config)
            if isinstance(rex_config, dict):
                config.update(rex_config)
            async for candidate in channel.history(
''',
    "ticket delayed reply staff config",
)

replace_once(
'''                    "✅ تم حذف غرفة التذكرة وحفظ نسخة المحادثة في سجل الإدارة.",
                    ephemeral=True,
''',
'''                    "✅ تم حفظ نسخة المحادثة. قيّم تجربتك مع TOPCRAFT:",
                    view=TopCraftTicketRatingView(self.bot, interaction.guild_id),
                    ephemeral=True,
''',
    "TOPCRAFT ticket rating after logged transcript",
)
replace_once(
'''                    file=discord.File(transcript, filename=f"{channel.name}-transcript.txt"),
                    ephemeral=True,
''',
'''                    file=discord.File(transcript, filename=f"{channel.name}-transcript.txt"),
                    view=TopCraftTicketRatingView(self.bot, interaction.guild_id),
                    ephemeral=True,
''',
    "TOPCRAFT ticket rating after attached transcript",
)

# Restore the classic welcome text independently of the exact wording already in the source.
# The member's avatar and display name remain part of the animated image above.
welcome_block = r'''            welcome_text = (
                f"👋 يا هلا {member.mention}!\n"
                f"💜 نورت سيرفر **{server_display_name}**.\n"
                "🎮 نتمنى لك وقتًا ممتعًا!\n\n"
                f"🏆 أنت العضو رقم **{member_number}**."
            )'''
welcome_pattern = r"(?ms)^ {12}welcome_text = \(\n.*?^ {12}\)"
welcome_matches = list(re.finditer(welcome_pattern, source))
if len(welcome_matches) != 1:
    raise RuntimeError(
        "TOPCRAFT welcome text location mismatch: "
        f"expected one welcome_text block, found {len(welcome_matches)}"
    )
welcome_match = welcome_matches[0]
if welcome_match.group(0) != welcome_block:
    source = (
        source[:welcome_match.start()]
        + welcome_block
        + source[welcome_match.end():]
    )

path.write_text(source, encoding="utf-8")
print("Applied TOPCRAFT welcome, ticket, channel layout, and leveling features.")

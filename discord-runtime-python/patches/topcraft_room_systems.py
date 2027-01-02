from pathlib import Path

path = Path("/app/aqaar/cogs/game_community.py")
source = path.read_text(encoding="utf-8")


def replace_once(old: str, new: str, label: str) -> None:
    global source
    if new in source:
        return
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"TOP_CRAFT room patch anchor mismatch ({label}): {count}")
    source = source.replace(old, new, 1)


views = r'''
class TopCraftRulesView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="أوافق على القوانين", style=discord.ButtonStyle.success,
                       emoji="✅", custom_id="topcraft:rules:accept")
    async def accept_rules(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        member = interaction.user
        if guild is None or not isinstance(member, discord.Member):
            await interaction.response.send_message("استخدم الزر داخل السيرفر.", ephemeral=True)
            return
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(config, dict):
            config = {}
        role = guild.get_role(int(config.get("member_role_id", 0) or 0))
        if role is None:
            await interaction.response.send_message(
                "رتبة العضو غير جاهزة. اطلب من الإدارة إعادة إعداد السيرفر.", ephemeral=True
            )
            return
        try:
            if role not in member.roles:
                await member.add_roles(role, reason="TOP_CRAFT rules accepted")
            await interaction.response.send_message(
                "✅ تم تسجيل موافقتك على القوانين. حياك في TOP_CRAFT!", ephemeral=True
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "البوت لا يستطيع إضافة الرتبة. ارفع رتبة البوت فوق رتبة العضو.",
                ephemeral=True,
            )


class TopCraftSuggestionModal(discord.ui.Modal, title="اقتراح جديد لـ TOP_CRAFT"):
    subject = discord.ui.TextInput(label="عنوان الاقتراح", max_length=90)
    details = discord.ui.TextInput(
        label="تفاصيل الاقتراح", style=discord.TextStyle.paragraph, max_length=1200
    )

    async def on_submit(self, interaction: discord.Interaction):
        channel = interaction.channel
        if channel is None or not hasattr(channel, "send"):
            await interaction.response.send_message("تعذر تحديد قناة الاقتراحات.", ephemeral=True)
            return
        embed = discord.Embed(
            title=f"💡 {str(self.subject).strip()[:90]}",
            description=str(self.details).strip()[:1200],
            colour=discord.Colour(0xD4A64A),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name="صاحب الاقتراح", value=interaction.user.mention, inline=True)
        embed.set_footer(text=f"TOP_CRAFT SUGGESTIONS • {interaction.user.id}")
        try:
            message = await channel.send(
                embed=embed, allowed_mentions=discord.AllowedMentions.none()
            )
            for emoji in ("👍", "👎"):
                try:
                    await message.add_reaction(emoji)
                except discord.HTTPException:
                    pass
            await interaction.response.send_message(
                "✅ تم نشر اقتراحك وإضافة تصويت للأعضاء.", ephemeral=True
            )
        except discord.HTTPException:
            await interaction.response.send_message(
                "تعذر نشر الاقتراح. تحقق من صلاحيات البوت.", ephemeral=True
            )


class TopCraftSuggestionView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="إرسال اقتراح", style=discord.ButtonStyle.primary,
                       emoji="💡", custom_id="topcraft:suggestions:new")
    async def new_suggestion(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(TopCraftSuggestionModal())


class TopCraftReportModal(discord.ui.Modal):
    def __init__(self, bot, kind: str):
        super().__init__(title="بلاغ احتيال أو رابط مشبوه" if kind == "scam" else "بلاغ مشكلة")
        self.bot = bot
        self.kind = kind
        self.subject = discord.ui.TextInput(label="عنوان البلاغ", max_length=90)
        self.details = discord.ui.TextInput(
            label="التفاصيل", style=discord.TextStyle.paragraph, max_length=1400
        )
        self.evidence = discord.ui.TextInput(
            label="رابط أو دليل (اختياري)", required=False, max_length=300
        )
        self.add_item(self.subject)
        self.add_item(self.details)
        self.add_item(self.evidence)

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message("البلاغات متاحة داخل السيرفر فقط.", ephemeral=True)
            return
        hub = await self.bot.db.get_setting(guild.id, "minecraft_hub_config", {})
        rex = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        hub = hub if isinstance(hub, dict) else {}
        rex = rex if isinstance(rex, dict) else {}
        channels = hub.get("channels", {}) if isinstance(hub.get("channels"), dict) else {}
        target_id = int(
            hub.get("admin_news_channel_id") or channels.get("admin_news")
            or rex.get("mod_log_channel_id", 0) or 0
        )
        target = guild.get_channel(target_id) if target_id else None
        if not isinstance(target, discord.TextChannel):
            await interaction.response.send_message(
                "سجل الإدارة غير جاهز. أبلغ مالك السيرفر.", ephemeral=True
            )
            return
        scam = self.kind == "scam"
        embed = discord.Embed(
            title="🚨 بلاغ احتيال" if scam else "🛠️ بلاغ مشكلة",
            description=str(self.details).strip()[:1400],
            colour=discord.Colour(0xD94B55 if scam else 0xE3A64B),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name="العنوان", value=str(self.subject).strip()[:90], inline=False)
        embed.add_field(
            name="المبلّغ", value=f"{interaction.user} • {interaction.user.id}", inline=False
        )
        evidence = str(self.evidence).strip()
        if evidence:
            embed.add_field(name="الدليل", value=evidence[:300], inline=False)
        embed.set_footer(text="TOP_CRAFT REPORT CENTER")
        try:
            await target.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
            await interaction.response.send_message(
                "✅ وصل البلاغ إلى سجل الإدارة.", ephemeral=True
            )
        except discord.HTTPException:
            await interaction.response.send_message(
                "تعذر إرسال البلاغ. أبلغ الإدارة مباشرة.", ephemeral=True
            )


class TopCraftReportView(discord.ui.View):
    def __init__(self, bot, kind: str):
        super().__init__(timeout=None)
        self.bot = bot
        self.kind = kind
        button = discord.ui.Button(
            label="إرسال بلاغ",
            style=discord.ButtonStyle.danger,
            emoji="🚨",
            custom_id=f"topcraft:report:{kind}",
        )
        button.callback = self.report
        self.add_item(button)

    async def report(self, interaction: discord.Interaction):
        await interaction.response.send_modal(TopCraftReportModal(self.bot, self.kind))


class TopCraftLevelsView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="عرض الترتيب", style=discord.ButtonStyle.primary,
                       emoji="🏆", custom_id="topcraft:levels:leaderboard")
    async def leaderboard(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message("استخدم الزر داخل السيرفر.", ephemeral=True)
            return
        progress = await self.bot.db.get_setting(guild.id, "topcraft_level_progress", {})
        progress = progress if isinstance(progress, dict) else {}
        rows = []
        for user_id, record in progress.items():
            if not isinstance(record, dict):
                continue
            try:
                level = max(0, int(record.get("level", 0)))
                xp = max(0, int(record.get("xp", 0)))
                total = max(0, int(record.get("total_xp", 0)))
            except (TypeError, ValueError):
                continue
            rows.append((total, level, xp, str(user_id)))
        rows.sort(reverse=True)
        lines = [
            f"**{i}.** <@{uid}> • المستوى **{level}** • {xp} XP"
            for i, (_, level, xp, uid) in enumerate(rows[:10], start=1)
        ] or ["لا توجد نقاط مسجلة حتى الآن. ابدأ المشاركة في قنوات المجتمع."]
        embed = discord.Embed(
            title="🏆 TOP_CRAFT • أفضل اللاعبين",
            description="\n".join(lines),
            colour=discord.Colour(0xD4A64A),
        )
        await interaction.response.send_message(
            embed=embed, ephemeral=True, allowed_mentions=discord.AllowedMentions.none()
        )


class TopCraftQuizSelect(discord.ui.Select):
    def __init__(self):
        super().__init__(
            placeholder="اختر الإجابة الصحيحة...",
            min_values=1,
            max_values=1,
            options=[
                discord.SelectOption(label="فحم + عصا", value="correct", emoji="🔥"),
                discord.SelectOption(label="حديد + خشب", value="iron", emoji="⛏️"),
                discord.SelectOption(label="ألماس + عصا", value="diamond", emoji="💎"),
            ],
        )

    async def callback(self, interaction: discord.Interaction):
        answer = (
            "✅ إجابة صحيحة! الفحم والعصا يصنعان شعلة."
            if self.values[0] == "correct"
            else "❌ إجابة غير صحيحة. جرّب مرة أخرى في التحدي القادم."
        )
        await interaction.response.send_message(answer, ephemeral=True)


class TopCraftQuizView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=90)
        self.add_item(TopCraftQuizSelect())


class TopCraftGameView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="ابدأ تحدي Minecraft", style=discord.ButtonStyle.success,
                       emoji="🎮", custom_id="topcraft:game:quiz")
    async def quiz(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="🧠 تحدي Minecraft",
            description="ما المكوّنان الأساسيان لصناعة الشعلة (Torch)؟",
            colour=discord.Colour(0x3BA55D),
        )
        await interaction.response.send_message(
            embed=embed, view=TopCraftQuizView(), ephemeral=True
        )


class TopCraftRoleSelect(discord.ui.Select):
    def __init__(self, bot, group: str, placeholder: str, options: list, row: int):
        super().__init__(
            placeholder=placeholder, min_values=1, max_values=1,
            options=options, custom_id=f"topcraft:roles:{group}", row=row,
        )
        self.bot = bot
        self.group = group

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        member = interaction.user
        if guild is None or not isinstance(member, discord.Member):
            await interaction.response.send_message("استخدم الاختيار داخل السيرفر.", ephemeral=True)
            return
        rex = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        rex = rex if isinstance(rex, dict) else {}
        role_map = rex.get("onboarding_role_ids", {})
        role_map = role_map if isinstance(role_map, dict) else {}
        key = self.values[0]
        selected = guild.get_role(int(role_map.get(key, 0) or 0))
        if selected is None:
            await interaction.response.send_message(
                "رتب الاختيارات غير جاهزة. اطلب من المالك إعادة /minecraft-setup.",
                ephemeral=True,
            )
            return
        groups = {
            "language": ("language_ar", "language_en"),
            "edition": ("edition_bedrock", "edition_java"),
            "device": ("device_mobile", "device_pc", "device_console"),
        }
        peers = []
        for peer_key in groups.get(self.group, ()):
            role = guild.get_role(int(role_map.get(peer_key, 0) or 0))
            if role and role != selected and role in member.roles:
                peers.append(role)
        try:
            if selected in member.roles:
                await member.remove_roles(selected, reason="TOP_CRAFT self-role toggle")
                reply = "تم إزالة اختيارك."
            else:
                if peers:
                    await member.remove_roles(*peers, reason="TOP_CRAFT grouped self-role")
                await member.add_roles(selected, reason="TOP_CRAFT self-role selection")
                reply = f"✅ تم اختيار {selected.mention}."
            await interaction.response.send_message(
                reply, ephemeral=True, allowed_mentions=discord.AllowedMentions.none()
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "البوت لا يستطيع تعديل رتبك. ارفع رتبته فوق رتب الاختيارات.",
                ephemeral=True,
            )


class TopCraftRolesView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.add_item(TopCraftRoleSelect(
            bot, "language", "🌐 اختر اللغة",
            [
                discord.SelectOption(label="العربية", value="language_ar", emoji="🇸🇦"),
                discord.SelectOption(label="English", value="language_en", emoji="🇬🇧"),
            ], 0,
        ))
        self.add_item(TopCraftRoleSelect(
            bot, "edition", "🧱 اختر نسخة Minecraft",
            [
                discord.SelectOption(label="Bedrock", value="edition_bedrock", emoji="🧱"),
                discord.SelectOption(label="Java", value="edition_java", emoji="☕"),
            ], 1,
        ))
        self.add_item(TopCraftRoleSelect(
            bot, "device", "📱 اختر جهازك",
            [
                discord.SelectOption(label="جوال أو تابلت", value="device_mobile", emoji="📱"),
                discord.SelectOption(label="كمبيوتر", value="device_pc", emoji="🖥️"),
                discord.SelectOption(label="كونسول", value="device_console", emoji="🎮"),
            ], 2,
        ))


class TopCraftPrayerTimesModal(discord.ui.Modal, title="تحديث مواقيت الصلاة"):
    fajr = discord.ui.TextInput(label="الفجر", placeholder="05:00", max_length=5)
    dhuhr = discord.ui.TextInput(label="الظهر", placeholder="12:00", max_length=5)
    asr = discord.ui.TextInput(label="العصر", placeholder="15:00", max_length=5)
    maghrib = discord.ui.TextInput(label="المغرب", placeholder="18:00", max_length=5)
    isha = discord.ui.TextInput(label="العشاء", placeholder="19:30", max_length=5)

    def __init__(self, bot, message_id: int):
        super().__init__()
        self.bot = bot
        self.message_id = int(message_id or 0)

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        member = interaction.user
        if guild is None or not isinstance(member, discord.Member):
            await interaction.response.send_message("استخدم النموذج داخل السيرفر.", ephemeral=True)
            return
        if member.id != guild.owner_id and not (
            member.guild_permissions.administrator or member.guild_permissions.manage_guild
        ):
            await interaction.response.send_message(
                "تحديث المواقيت متاح لمالك السيرفر والإدارة فقط.", ephemeral=True
            )
            return
        values = {
            "الفجر": str(self.fajr).strip(),
            "الظهر": str(self.dhuhr).strip(),
            "العصر": str(self.asr).strip(),
            "المغرب": str(self.maghrib).strip(),
            "العشاء": str(self.isha).strip(),
        }
        if any(not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", v) for v in values.values()):
            await interaction.response.send_message(
                "اكتب الوقت بصيغة 24 ساعة مثل 05:10 أو 18:45.", ephemeral=True
            )
            return
        await self.bot.db.set_setting(guild.id, "topcraft_prayer_times", values)
        embed = discord.Embed(
            title="🕌 مواقيت الصلاة",
            description="\n".join(f"**{name}:** {value}" for name, value in values.items()),
            colour=discord.Colour(0x176B5B),
            timestamp=discord.utils.utcnow(),
        )
        embed.set_footer(text="TOP_CRAFT • تحديث المواقيت من الإدارة")
        if isinstance(interaction.channel, discord.TextChannel) and self.message_id:
            try:
                message = await interaction.channel.fetch_message(self.message_id)
                await message.edit(embed=embed, view=TopCraftPrayerTimesView(self.bot))
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                await interaction.channel.send(embed=embed)
        await interaction.response.send_message("✅ تم حفظ مواقيت الصلاة.", ephemeral=True)


class TopCraftPrayerTimesView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="تحديث المواقيت", style=discord.ButtonStyle.primary,
                       emoji="🕌", custom_id="topcraft:prayer-times:update")
    async def update_times(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(
            TopCraftPrayerTimesModal(
                self.bot, interaction.message.id if interaction.message else 0
            )
        )


class TopCraftQuestLinksView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(discord.ui.Button(
            label="فتح مهام Discord", style=discord.ButtonStyle.link,
            emoji="✨", url="https://discord.com/quest-home",
        ))


class TopCraftDownloadsView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(discord.ui.Button(
            label="موقع Minecraft الرسمي", style=discord.ButtonStyle.link,
            emoji="⛏️", url="https://www.minecraft.net/download",
        ))
'''


if "class TopCraftRulesView" not in source:
    anchor = "class GameCommunityCog(commands.Cog):"
    if source.count(anchor) != 1:
        raise RuntimeError("Could not find GameCommunityCog insertion point")
    source = source.replace(anchor, views + "\n\n" + anchor, 1)

replace_once(
'''        self.bot.add_view(ServerBuildAdminPanelView(self.bot))
''',
'''        self.bot.add_view(ServerBuildAdminPanelView(self.bot))
        self.bot.add_view(TopCraftRulesView(self.bot))
        self.bot.add_view(TopCraftSuggestionView(self.bot))
        self.bot.add_view(TopCraftReportView(self.bot, "bug"))
        self.bot.add_view(TopCraftReportView(self.bot, "scam"))
        self.bot.add_view(TopCraftLevelsView(self.bot))
        self.bot.add_view(TopCraftGameView(self.bot))
        self.bot.add_view(TopCraftRolesView(self.bot))
        self.bot.add_view(TopCraftPrayerTimesView(self.bot))
''',
    "persistent room views",
)

room_method = r'''
    async def _setup_topcraft_room_systems(
        self, guild: discord.Guild, config: dict, channel_ids: dict
    ) -> int:
        """Publish a dedicated workflow, permissions and control panel in each TOP_CRAFT room."""
        bot_member = guild.me
        rex = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(rex, dict):
            rex = {}
        role_map = dict(rex.get("onboarding_role_ids", {}))
        role_specs = {
            "language_ar": 0x35B9A5,
            "language_en": 0x5C91E8,
            "edition_bedrock": 0x55B96B,
            "edition_java": 0xC08A53,
            "device_mobile": 0xA17BEA,
            "device_pc": 0x638EE8,
            "device_console": 0xD17A9F,
        }
        if bot_member and bot_member.guild_permissions.manage_roles:
            for key, colour in role_specs.items():
                role = guild.get_role(int(role_map.get(key, 0) or 0))
                if role is None:
                    role = discord.utils.get(guild.roles, name=ROLE_NAMES[key])
                if role is None:
                    try:
                        role = await guild.create_role(
                            name=ROLE_NAMES[key],
                            colour=discord.Colour(colour),
                            permissions=discord.Permissions.none(),
                            mentionable=False,
                            hoist=False,
                            reason="TOP_CRAFT profile role picker",
                        )
                    except (discord.Forbidden, discord.HTTPException) as exc:
                        self.bot.logger.warning(
                            "TOP_CRAFT role creation failed for %s: %s", key, str(exc)[:120]
                        )
                        continue
                role_map[key] = role.id
            member_role = guild.get_role(int(rex.get("member_role_id", 0) or 0))
            if member_role is None:
                member_role = discord.utils.get(guild.roles, name=ROLE_NAMES["member"])
            if member_role is None:
                try:
                    member_role = await guild.create_role(
                        name=ROLE_NAMES["member"],
                        colour=discord.Colour(0x7B65D8),
                        permissions=discord.Permissions.none(),
                        mentionable=False,
                        hoist=False,
                        reason="TOP_CRAFT member verification role",
                    )
                except (discord.Forbidden, discord.HTTPException) as exc:
                    self.bot.logger.warning(
                        "TOP_CRAFT member role creation failed: %s", str(exc)[:120]
                    )
                    member_role = None
            if member_role is not None:
                rex["member_role_id"] = member_role.id
        rex["onboarding_role_ids"] = role_map
        admin_news_id = int(channel_ids.get("admin_news", 0) or 0)
        if admin_news_id:
            rex["mod_log_channel_id"] = admin_news_id
            config["admin_news_channel_id"] = admin_news_id
        if channel_ids.get("welcome"):
            rex["welcome_channel_id"] = int(channel_ids["welcome"])
        await self.bot.db.set_setting(guild.id, "rex_setup_config", rex)

        welcome_channel = guild.get_channel(int(channel_ids.get("welcome", 0) or 0))
        if guild.system_channel is None and isinstance(welcome_channel, discord.TextChannel):
            try:
                await guild.edit(system_channel=welcome_channel, reason="TOP_CRAFT welcome system channel")
            except (discord.Forbidden, discord.HTTPException):
                pass
        afk_channel = guild.get_channel(int(channel_ids.get("afk", 0) or 0))
        if guild.afk_channel is None and isinstance(afk_channel, discord.VoiceChannel):
            try:
                await guild.edit(
                    afk_channel=afk_channel, afk_timeout=300,
                    reason="TOP_CRAFT AFK voice destination",
                )
            except (discord.Forbidden, discord.HTTPException):
                pass

        specs = {
            "rules": (
                "📜 قوانين TOP_CRAFT",
                "اقرأ القوانين قبل المشاركة. اضغط «أوافق على القوانين» لتسجيل موافقتك والحصول على رتبة العضو.",
                0xD4A64A, True, TopCraftRulesView(self.bot),
                "قوانين المجتمع • الموافقة من الزر أسفل اللوحة.",
            ),
            "bug_report": (
                "🛠️ مركز بلاغات المشاكل",
                "أرسل خللاً تقنياً أو مشكلة في السيرفر. أضف رابط صورة أو رسالة إن توفر.",
                0xD98B42, True, TopCraftReportView(self.bot, "bug"),
                "بلاغات المشاكل التقنية من النموذج التفاعلي.",
            ),
            "quests": (
                "✨ المهام والتحديات",
                "افتح صفحة مهام Discord الرسمية. استخدم /orbs لتسجيل مهامك وإنجازاتك يدوياً.",
                0x7652D6, True, TopCraftQuestLinksView(),
                "مهام Discord الرسمية وسجل Orbs الشخصي.",
            ),
            "welcome": (
                "👋 أهلاً بك في TOP_CRAFT",
                "تظهر هنا بطاقات ترحيب الأعضاء الجدد. أكمل القوانين واختر اللغة ونسخة Minecraft والجهاز من قناة Roles.",
                0x7652D6, True, None,
                "ترحيب الأعضاء الجدد وبداية المجتمع.",
            ),
            "memes": (
                "😂 معرض ميمز Minecraft",
                "شارك الميمز والصور المضحكة المتعلقة بماينكرافت. احترم الأعضاء ولا تنشر محتوى مسيئاً أو روابط مشبوهة.",
                0xD4A64A, False, None,
                "ميمز Minecraft • شارك الصور والمقاطع.",
            ),
            "downloads": (
                "📥 تنزيل Minecraft",
                "استخدم الرابط الرسمي فقط لتنزيل Minecraft. تجنب ملفات APK واللانشرات والروابط المجهولة.",
                0x3BA55D, True, TopCraftDownloadsView(),
                "روابط Minecraft الرسمية فقط.",
            ),
            "tkk_tok": (
                "🐏 TOP_CRAFT Clips",
                "شارك المقاطع القصيرة ولقطات اللعب. اجعل المحتوى متعلقاً بالألعاب ولا تكرر النشر.",
                0xD4A64A, False, None,
                "مقاطع قصيرة ولقطات لعب المجتمع.",
            ),
            "scams": (
                "🚨 الحماية من الاحتيال",
                "لا تشارك كلمة مرورك أو رموز التحقق أو ملفات مجهولة. استخدم الزر لإيصال رابط أو حساب مشبوه إلى الإدارة.",
                0xD94B55, True, TopCraftReportView(self.bot, "scam"),
                "بلاغات الاحتيال والروابط المشبوهة.",
            ),
            "photo_main": (
                "📷 مشاركة الصور",
                "شارك لقطات البناء والعوالم والسكنات. اكتب وصفاً بسيطاً واحترم خصوصية الآخرين.",
                0x638EE8, False, None,
                "مشاركة صور Minecraft.",
            ),
            "ayat_control": (
                "📦 لوحة قسم آيات",
                "إرشادات وإعلانات قسم القرآن. غرفة القرآن الصوتية مخصصة للاستماع؛ تشغيل التلاوة يحتاج أن يبدأه مسؤول السيرفر.",
                0x176B5B, True, None,
                "إرشادات قسم القرآن والتلاوات.",
            ),
            "public_chat": (
                "💬 الدردشة العامة",
                "تحدث عن اللعب والمجتمع وابحث عن فريق. استخدم القنوات المتخصصة للصور والاقتراحات والبلاغات.",
                0x5865F2, False, None,
                "الدردشة العامة لمجتمع TOP_CRAFT.",
            ),
            "photo": (
                "📸 صور ومقاطع الأعضاء",
                "انشر صور البناء والإنجازات ومقاطع اللعب. لا تنشر معلومات شخصية أو روابط تنزيل مجهولة.",
                0x638EE8, False, None,
                "معرض صور ومقاطع المجتمع.",
            ),
            "levels": (
                "🏆 نظام المستويات",
                "تكسب نقاط النشاط عند المشاركة في قنوات المجتمع. اضغط «عرض الترتيب» لمعرفة أفضل اللاعبين.",
                0xD4A64A, True, TopCraftLevelsView(self.bot),
                "مستويات XP وترتيب الأعضاء.",
            ),
            "english_chat": (
                "🇬🇧 English Chat",
                "Use this room for English conversations, Minecraft questions, team finding and community help.",
                0x5C91E8, False, None,
                "English community chat.",
            ),
            "warning": (
                "🚨 التنبيهات والتحذيرات",
                "هذه القناة للتنبيهات الرسمية من الإدارة: تغييرات القوانين والتحذيرات وإشعارات سلامة المجتمع.",
                0xD94B55, True, None,
                "تنبيهات الإدارة الرسمية.",
            ),
            "suggestions": (
                "💡 صندوق الاقتراحات",
                "اضغط «إرسال اقتراح». ينشر البوت فكرتك هنا ويضيف تصويتاً 👍 و👎.",
                0xD4A64A, True, TopCraftSuggestionView(self.bot),
                "اقتراحات المجتمع مع التصويت.",
            ),
            "updates": (
                "📝 تحديثات TOP_CRAFT",
                "الإعلانات الرسمية عن تغييرات السيرفر والفعاليات والأنظمة الجديدة. القناة للقراءة فقط.",
                0x3BA55D, True, None,
                "التحديثات الرسمية.",
            ),
            "admin_news": (
                "📰 سجل أخبار الإدارة",
                "قناة الإدارة لنشر الإعلانات ومتابعة البلاغات. الكتابة للأدوار الإدارية فقط.",
                0xD4A64A, True, None,
                "أخبار وسجل الإدارة.",
            ),
            "marid": (
                "👻 Marid • خدمات المجتمع",
                "استخدم هذه القناة للاستفسارات وطلبات الخدمة المتعلقة بالمجتمع. لا ترسل بيانات الدخول أو رموز التحقق.",
                0x7652D6, False, None,
                "مركز تفاعل وخدمات المجتمع.",
            ),
            "prayer_times": (
                "🕌 مواقيت الصلاة",
                "تعرض اللوحة المواقيت التي تدخلها الإدارة. اضغط «تحديث المواقيت» وأدخل الأوقات بصيغة 24 ساعة.",
                0x176B5B, True, TopCraftPrayerTimesView(self.bot),
                "مواقيت الصلاة • تحديث يدوي من الإدارة.",
            ),
            "adhkar": (
                "🌿 الأذكار اليومية",
                "قناة مخصصة للأذكار. يمكن للإدارة تفعيل النشر المجدول من لوحة إدارة البوت؛ لا يعتبر الجدول مفعلاً حتى تحدد الإدارة فاصل النشر.",
                0x176B5B, True, None,
                "أذكار يومية • تفعيل الجدول من لوحة الإدارة.",
            ),
            "game": (
                "🎮 ركن الألعاب والتحديات",
                "ابدأ تحدي Minecraft من الزر وأجب عن السؤال. تستخدم الإدارة القناة أيضاً للإعلان عن المسابقات.",
                0x3BA55D, False, TopCraftGameView(self.bot),
                "اختبارات قصيرة وتحديات Minecraft.",
            ),
            "roles": (
                "🎭 اختر رتبك",
                "اختر اللغة ونسخة Minecraft والجهاز. يمكنك تغيير اختياراتك لاحقاً من القوائم.",
                0x7652D6, True, TopCraftRolesView(self.bot),
                "قوائم اختيار اللغة والنسخة والجهاز.",
            ),
            "music_panel": (
                "🎵 مركز الموسيقى",
                "ادخل إحدى الغرف الصوتية ثم افتح قائمة أوامر التطبيق لاختيار أوامر الموسيقى المتاحة.",
                0x5865F2, True, None,
                "تعليمات تشغيل الموسيقى.",
            ),
        }

        panel_ids = dict(config.get("room_panel_message_ids", {}))
        staff_ids = {
            int(rex.get(key, 0) or 0)
            for key in ("owner_role_id", "admin_role_id", "moderator_role_id")
            if int(rex.get(key, 0) or 0) > 0
        }
        if config.get("support_role_id"):
            staff_ids.add(int(config["support_role_id"]))
        published = 0

        for key, (title, description, colour, read_only, view, topic) in specs.items():
            channel_id = int(channel_ids.get(key, 0) or 0)
            channel = guild.get_channel(channel_id) if channel_id else None
            if not isinstance(channel, discord.TextChannel):
                continue
            try:
                if channel.topic != topic:
                    await channel.edit(topic=topic[:1024])
                if read_only:
                    await channel.set_permissions(
                        guild.default_role,
                        view_channel=True,
                        read_message_history=True,
                        send_messages=False,
                        send_messages_in_threads=False,
                        create_public_threads=False,
                        create_private_threads=False,
                        reason=f"TOP_CRAFT room workflow: {key}",
                    )
                if key == "admin_news":
                    for role in guild.roles:
                        if role.id in staff_ids or role.permissions.administrator or role.permissions.manage_guild:
                            await channel.set_permissions(
                                role, view_channel=True, read_message_history=True,
                                send_messages=True, send_messages_in_threads=True,
                                reason="TOP_CRAFT staff publishing access",
                            )
                if bot_member is not None:
                    await channel.set_permissions(
                        bot_member, view_channel=True, read_message_history=True,
                        send_messages=True, send_messages_in_threads=True,
                        attach_files=True, embed_links=True, manage_messages=True,
                        reason="TOP_CRAFT room system panels",
                    )
                if key in {"memes", "photo", "photo_main", "tkk_tok"}:
                    await channel.edit(slowmode_delay=15 if key == "tkk_tok" else 10)

                embed = discord.Embed(
                    title=title, description=description, colour=discord.Colour(colour)
                )
                embed.set_footer(text=f"TOP_CRAFT ROOM SYSTEM • {key.upper()}")
                if key == "prayer_times":
                    times = await self.bot.db.get_setting(guild.id, "topcraft_prayer_times", {})
                    if isinstance(times, dict) and times:
                        embed.add_field(
                            name="المواقيت المسجلة",
                            value="\n".join(f"**{name}:** {value}" for name, value in times.items()),
                            inline=False,
                        )
                panel = None
                panel_id = int(panel_ids.get(key, 0) or 0)
                if panel_id:
                    try:
                        panel = await channel.fetch_message(panel_id)
                    except (discord.NotFound, discord.Forbidden, discord.HTTPException, ValueError):
                        panel = None
                if panel is None:
                    try:
                        async for candidate in channel.history(limit=30):
                            if (
                                candidate.author.id == self.bot.user.id
                                and candidate.embeds
                                and candidate.embeds[0].footer
                                and candidate.embeds[0].footer.text == f"TOP_CRAFT ROOM SYSTEM • {key.upper()}"
                            ):
                                panel = candidate
                                break
                    except discord.HTTPException:
                        pass
                if panel is not None:
                    await panel.edit(embed=embed, view=view)
                else:
                    panel = await channel.send(
                        embed=embed, view=view,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                panel_ids[key] = panel.id
                published += 1
                try:
                    if not panel.pinned:
                        await panel.pin(reason="TOP_CRAFT room-specific system panel")
                except discord.HTTPException:
                    pass
            except (discord.Forbidden, discord.HTTPException) as exc:
                self.bot.logger.warning(
                    "TOP_CRAFT room setup failed for %s in guild %s: %s",
                    key, guild.id, str(exc)[:160],
                )

        config["room_panel_message_ids"] = panel_ids
        config["room_systems_count"] = published
        await self.bot.db.set_setting(guild.id, "minecraft_hub_config", config)
        return published

'''
if "async def _setup_topcraft_room_systems" not in source:
    anchor = "    async def setup_minecraft_hub(self, guild: discord.Guild) -> str:\n"
    if source.count(anchor) != 1:
        raise RuntimeError("Could not find Minecraft setup method")
    source = source.replace(anchor, room_method + "\n" + anchor, 1)

replace_once(
'''        config["enabled"] = True
        await self.bot.db.set_setting(guild.id, "minecraft_hub_config", config)
''',
'''        config["enabled"] = True
        room_system_count = await self._setup_topcraft_room_systems(
            guild, config, channel_ids
        )
        await self.bot.db.set_setting(guild.id, "minecraft_hub_config", config)
''',
    "publish room systems during setup",
)

replace_once(
'''            "روم بوست السيرفرات مقفل للأعضاء العاديين؛ النشر للمالك والإدارة ورتبة ناشر-معتمد فقط.\\n"
''',
'''            "روم بوست السيرفرات مقفل للأعضاء العاديين؛ النشر للمالك والإدارة ورتبة ناشر-معتمد فقط.\\n"
            f"أنظمة الغرف ولوحاتها التفاعلية: **{room_system_count}**.\\n"
''',
    "room systems summary",
)

path.write_text(source, encoding="utf-8")
print("Applied TOP_CRAFT room-specific panels, report forms, self-roles, levels, quiz and prayer controls.")

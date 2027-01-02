from pathlib import Path

path = Path("/app/aqaar/cogs/game_community.py")
source = path.read_text(encoding="utf-8")


def replace_once(old: str, new: str, label: str) -> None:
    global source
    if new in source:
        return
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"TOPCRAFT channel systems patch anchor mismatch ({label}): {count}")
    source = source.replace(old, new, 1)


channel_classes = r'''
class TopCraftRulesView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="قرأت القوانين وأوافق", emoji="✅", style=discord.ButtonStyle.success, custom_id="topcraft:rules:accept")
    async def accept_rules(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.guild is None or not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message("هذا الزر يعمل داخل السيرفر فقط.", ephemeral=True)
            return
        config = await self.bot.db.get_setting(interaction.guild.id, "minecraft_hub_config", {})
        role_id = int(config.get("member_role_id", 0) or 0) if isinstance(config, dict) else 0
        role = interaction.guild.get_role(role_id) if role_id else None
        if role is None:
            await interaction.response.send_message("رتبة العضو غير جاهزة. أعد تشغيل /minecraft-setup.", ephemeral=True)
            return
        if role not in interaction.user.roles:
            try:
                await interaction.user.add_roles(role, reason="TOPCRAFT rules accepted")
            except (discord.Forbidden, discord.HTTPException):
                await interaction.response.send_message("تعذر منح الرتبة. ارفع رتبة البوت فوق رتبة العضو.", ephemeral=True)
                return
        await interaction.response.send_message("✅ تم تسجيل موافقتك ومنحك رتبة العضو. نورت TOP_CRAFT!", ephemeral=True)


class TopCraftBugReportView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="فتح بلاغ أو طلب مساعدة", emoji="🎫", style=discord.ButtonStyle.primary, custom_id="topcraft:report:open")
    async def open_report(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "اختر نوع التذكرة، وسيُفتح لك روم خاص مع فريق الدعم.",
            view=TicketPanelView(self.bot),
            ephemeral=True,
        )


class TopCraftSuggestionModal(discord.ui.Modal, title="اقتراح جديد لـ TOP_CRAFT"):
    subject = discord.ui.TextInput(label="عنوان الاقتراح", placeholder="مثال: بطولة PvP أسبوعية", max_length=90)
    details = discord.ui.TextInput(label="اشرح اقتراحك", placeholder="اكتب الفكرة وكيف يمكن تطبيقها...", style=discord.TextStyle.paragraph, max_length=1200)

    def __init__(self, bot, channel_id: int):
        super().__init__(timeout=300)
        self.bot = bot
        self.channel_id = channel_id

    async def on_submit(self, interaction: discord.Interaction):
        channel = interaction.guild.get_channel(self.channel_id) if interaction.guild else None
        if not isinstance(channel, discord.TextChannel):
            await interaction.response.send_message("روم الاقتراحات غير متاح حالياً.", ephemeral=True)
            return
        embed = discord.Embed(
            title=f"💡 {str(self.subject.value).strip()[:90]}",
            description=str(self.details.value).strip()[:1200],
            colour=discord.Colour(0xD4A64A),
        )
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        embed.set_footer(text=f"TOP_CRAFT SUGGESTION • {interaction.user.id}")
        try:
            message = await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
            await message.add_reaction("👍")
            await message.add_reaction("👎")
        except discord.HTTPException:
            await interaction.response.send_message("تعذر إرسال الاقتراح. تحقق من صلاحيات البوت.", ephemeral=True)
            return
        await interaction.response.send_message("✅ تم إرسال اقتراحك للتصويت عليه.", ephemeral=True)


class TopCraftSuggestionsView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="إرسال اقتراح", emoji="💡", style=discord.ButtonStyle.success, custom_id="topcraft:suggestions:new")
    async def new_suggestion(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.guild is None or not isinstance(interaction.channel, discord.TextChannel):
            await interaction.response.send_message("افتح الاقتراحات من داخل السيرفر.", ephemeral=True)
            return
        await interaction.response.send_modal(TopCraftSuggestionModal(self.bot, interaction.channel.id))


class TopCraftQuestView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="سجل إنجازاتي", emoji="🏆", style=discord.ButtonStyle.primary, custom_id="topcraft:quests:orbs")
    async def open_orbs(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "افتح [مهام Discord الرسمية](https://discord.com/quest-home)، ثم استخدم الأمر **/orbs** لتسجيل المهام التي تنفذها بنفسك.",
            ephemeral=True,
        )


class TopCraftDownloadsView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(discord.ui.Button(
            label="تحميل Minecraft الرسمي",
            emoji="📥",
            style=discord.ButtonStyle.link,
            url="https://www.minecraft.net/download",
        ))


class TopCraftRoleSelect(discord.ui.Select):
    def __init__(self, bot):
        self.bot = bot
        options = [
            discord.SelectOption(label="Java Edition", value="java", emoji="☕"),
            discord.SelectOption(label="Bedrock Edition", value="bedrock", emoji="🧱"),
            discord.SelectOption(label="Builder", value="builder", emoji="🏗️"),
            discord.SelectOption(label="PvP", value="pvp", emoji="⚔️"),
            discord.SelectOption(label="Survival", value="survival", emoji="🌲"),
            discord.SelectOption(label="Creative", value="creative", emoji="🎨"),
            discord.SelectOption(label="Mobile", value="mobile", emoji="📱"),
            discord.SelectOption(label="PC", value="pc", emoji="🖥️"),
            discord.SelectOption(label="Console", value="console", emoji="🎮"),
        ]
        super().__init__(placeholder="🎭 اختر رتب نسختك واهتماماتك...", min_values=1, max_values=len(options), options=options, custom_id="topcraft:roles:select")

    async def callback(self, interaction: discord.Interaction):
        if interaction.guild is None or not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message("هذا الاختيار يعمل داخل السيرفر فقط.", ephemeral=True)
            return
        config = await self.bot.db.get_setting(interaction.guild.id, "minecraft_hub_config", {})
        role_ids = config.get("topcraft_role_ids", {}) if isinstance(config, dict) else {}
        added = []
        missing = []
        for key in self.values:
            role_id = int(role_ids.get(key, 0) or 0)
            role = interaction.guild.get_role(role_id) if role_id else None
            if role is None:
                missing.append(key)
            elif role not in interaction.user.roles:
                added.append(role)
        try:
            if added:
                await interaction.user.add_roles(*added, reason="TOPCRAFT self-selected community roles")
        except (discord.Forbidden, discord.HTTPException):
            await interaction.response.send_message("تعذر إضافة الرتب. ارفع رتبة البوت فوق رتب الاختيار.", ephemeral=True)
            return
        result = "تم حفظ اختياراتك: " + (", ".join(role.name for role in added) if added else "لا توجد رتب جديدة.")
        if missing:
            result += "\nبعض الرتب غير متاحة حالياً؛ أعد إعداد السيرفر."
        await interaction.response.send_message(result, ephemeral=True)


class TopCraftRoleSelectView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot
        self.add_item(TopCraftRoleSelect(bot))

    @discord.ui.button(label="إزالة رتب الاختيار", emoji="🧹", style=discord.ButtonStyle.secondary, custom_id="topcraft:roles:clear")
    async def clear_roles(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.guild is None or not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message("هذا الزر يعمل داخل السيرفر فقط.", ephemeral=True)
            return
        config = await self.bot.db.get_setting(interaction.guild.id, "minecraft_hub_config", {})
        role_ids = config.get("topcraft_role_ids", {}) if isinstance(config, dict) else {}
        remove = []
        for role_id in role_ids.values():
            role = interaction.guild.get_role(int(role_id or 0))
            if role and role in interaction.user.roles:
                remove.append(role)
        if remove:
            try:
                await interaction.user.remove_roles(*remove, reason="TOPCRAFT role selection cleared")
            except (discord.Forbidden, discord.HTTPException):
                await interaction.response.send_message("تعذر إزالة الرتب. تحقق من ترتيب الرتب.", ephemeral=True)
                return
        await interaction.response.send_message("تمت إزالة رتب الاختيار.", ephemeral=True)


class TopCraftLevelsView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="عرض مستواي والترتيب", emoji="🏆", style=discord.ButtonStyle.primary, custom_id="topcraft:levels:rank")
    async def show_rank(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.guild is None:
            await interaction.response.send_message("افتح اللوحة من داخل السيرفر.", ephemeral=True)
            return
        progress = await self.bot.db.get_setting(interaction.guild.id, "topcraft_level_progress", {})
        if not isinstance(progress, dict):
            progress = {}
        mine = progress.get(str(interaction.user.id), {})
        if not isinstance(mine, dict):
            mine = {}
        try:
            level = max(0, int(mine.get("level", 0)))
            xp = max(0, int(mine.get("xp", 0)))
            total = max(0, int(mine.get("total_xp", 0)))
        except (TypeError, ValueError):
            level, xp, total = 0, 0, 0
        ranked = sorted(
            ((int(user_id), data) for user_id, data in progress.items() if str(user_id).isdigit() and isinstance(data, dict)),
            key=lambda item: int(item[1].get("total_xp", 0) or 0),
            reverse=True,
        )
        rank = next((index for index, (user_id, _) in enumerate(ranked, 1) if user_id == interaction.user.id), 0)
        top_lines = []
        for index, (user_id, data) in enumerate(ranked[:5], 1):
            member = interaction.guild.get_member(user_id)
            name = member.display_name if member else f"عضو {str(user_id)[-4:]}"
            top_lines.append(f"{index}. **{name}** • المستوى {int(data.get('level', 0) or 0)}")
        embed = discord.Embed(
            title="🏆 TOP_CRAFT • مستويات الأعضاء",
            description=(
                f"مستواك: **{level}**\n"
                f"خبرتك: **{xp}/{100 + level * 50} XP**\n"
                f"إجمالي نقاطك: **{total} XP**\n"
                f"ترتيبك: **#{rank if rank else 'غير مصنف'}**\n\n"
                "**أفضل خمسة أعضاء**\n"
                + ("\n".join(top_lines) if top_lines else "لا توجد نتائج بعد.")
            ),
            colour=discord.Colour(0xD4A64A),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)


class TopCraftPlayerSearchModal(discord.ui.Modal, title="ابحث عن لاعب"):
    player_name = discord.ui.TextInput(label="اسمك داخل اللعبة", placeholder="Gamertag أو Minecraft username", max_length=40)
    edition = discord.ui.TextInput(label="النسخة والجهاز", placeholder="Java / Bedrock / الجوال / الكمبيوتر", max_length=60)
    activity = discord.ui.TextInput(label="وش تبي تلعب؟", placeholder="Survival أو PvP أو بناء...", max_length=120)

    def __init__(self, channel_id: int):
        super().__init__(timeout=300)
        self.channel_id = channel_id

    async def on_submit(self, interaction: discord.Interaction):
        channel = interaction.guild.get_channel(self.channel_id) if interaction.guild else None
        if not isinstance(channel, discord.TextChannel):
            await interaction.response.send_message("روم البحث عن لاعبين غير متاح.", ephemeral=True)
            return
        embed = discord.Embed(
            title="🤝 لاعب يبحث عن فريق",
            description=(
                f"**اسم اللاعب:** {str(self.player_name.value).strip()}\n"
                f"**النسخة والجهاز:** {str(self.edition.value).strip()}\n"
                f"**النشاط:** {str(self.activity.value).strip()}"
            ),
            colour=discord.Colour(0x3BA55D),
        )
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
        await interaction.response.send_message("✅ تم نشر طلبك للبحث عن لاعبين.", ephemeral=True)


class TopCraftGameView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="ابحث عن لاعبين", emoji="🤝", style=discord.ButtonStyle.success, custom_id="topcraft:game:looking")
    async def looking_for_players(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not isinstance(interaction.channel, discord.TextChannel):
            await interaction.response.send_message("افتح الزر داخل روم الألعاب.", ephemeral=True)
            return
        await interaction.response.send_modal(TopCraftPlayerSearchModal(interaction.channel.id))


class TopCraftAdminPostModal(discord.ui.Modal, title="نشر تحديث TOP_CRAFT"):
    heading = discord.ui.TextInput(label="عنوان الإعلان", placeholder="عنوان التحديث أو الخبر", max_length=100)
    body = discord.ui.TextInput(label="نص الإعلان", placeholder="اكتب التفاصيل هنا...", style=discord.TextStyle.paragraph, max_length=1800)

    def __init__(self, bot, destination_key: str):
        super().__init__(timeout=300)
        self.bot = bot
        self.destination_key = destination_key

    async def on_submit(self, interaction: discord.Interaction):
        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        if interaction.guild is None or member is None or not (
            member.id == interaction.guild.owner_id
            or member.guild_permissions.administrator
            or member.guild_permissions.manage_guild
        ):
            await interaction.response.send_message("النشر متاح لمالك السيرفر والإدارة فقط.", ephemeral=True)
            return
        config = await self.bot.db.get_setting(interaction.guild.id, "minecraft_hub_config", {})
        channels = config.get("channels", {}) if isinstance(config, dict) else {}
        channel_id = int(channels.get(self.destination_key, 0) or 0)
        channel = interaction.guild.get_channel(channel_id) if channel_id else None
        if not isinstance(channel, discord.TextChannel):
            await interaction.response.send_message("قناة النشر غير جاهزة.", ephemeral=True)
            return
        embed = discord.Embed(
            title=f"📢 {str(self.heading.value).strip()[:100]}",
            description=str(self.body.value).strip()[:1800],
            colour=discord.Colour(0xD4A64A),
            timestamp=discord.utils.utcnow(),
        )
        embed.set_author(name=interaction.guild.name, icon_url=interaction.guild.icon.url if interaction.guild.icon else None)
        await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
        await interaction.response.send_message("✅ تم نشر الإعلان.", ephemeral=True)


class TopCraftAdminPostView(discord.ui.View):
    def __init__(self, bot, destination_key: str):
        super().__init__(timeout=None)
        self.bot = bot
        self.destination_key = destination_key
        button = discord.ui.Button(
            label="نشر تحديث",
            emoji="📝",
            style=discord.ButtonStyle.primary,
            custom_id=f"topcraft:adminpost:{destination_key}",
        )
        button.callback = self.open_modal
        self.add_item(button)

    async def open_modal(self, interaction: discord.Interaction):
        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        if interaction.guild is None or member is None or not (
            member.id == interaction.guild.owner_id
            or member.guild_permissions.administrator
            or member.guild_permissions.manage_guild
        ):
            await interaction.response.send_message("النشر متاح لمالك السيرفر والإدارة فقط.", ephemeral=True)
            return
        await interaction.response.send_modal(TopCraftAdminPostModal(self.bot, self.destination_key))


class TopCraftPrayerModal(discord.ui.Modal, title="تحديث مواقيت الصلاة"):
    schedule = discord.ui.TextInput(
        label="جدول المواقيت",
        placeholder="الفجر: ... | الظهر: ... | العصر: ... | المغرب: ... | العشاء: ...",
        style=discord.TextStyle.paragraph,
        max_length=900,
    )

    def __init__(self, bot):
        super().__init__(timeout=300)
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        if interaction.guild is None or member is None or not (
            member.id == interaction.guild.owner_id
            or member.guild_permissions.administrator
            or member.guild_permissions.manage_guild
        ):
            await interaction.response.send_message("تحديث المواقيت متاح لمالك السيرفر والإدارة فقط.", ephemeral=True)
            return
        config = await self.bot.db.get_setting(interaction.guild.id, "minecraft_hub_config", {})
        channels = config.get("channels", {}) if isinstance(config, dict) else {}
        channel_id = int(channels.get("prayer_times", 0) or 0)
        channel = interaction.guild.get_channel(channel_id) if channel_id else None
        if not isinstance(channel, discord.TextChannel):
            await interaction.response.send_message("روم موعد الصلاة غير جاهز.", ephemeral=True)
            return
        embed = discord.Embed(
            title="🕌 مواقيت الصلاة",
            description=str(self.schedule.value).strip(),
            colour=discord.Colour(0xD4A64A),
            timestamp=discord.utils.utcnow(),
        )
        embed.set_footer(text="يتم تحديث الجدول من إدارة السيرفر")
        await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
        await interaction.response.send_message("✅ تم نشر جدول مواقيت الصلاة.", ephemeral=True)


class TopCraftPrayerTimesView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="تحديث المواقيت", emoji="🕌", style=discord.ButtonStyle.primary, custom_id="topcraft:prayer:update")
    async def update_times(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(TopCraftPrayerModal(self.bot))


class TopCraftServerReviewView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(
        label="تقييم تجربتك",
        emoji="⭐",
        style=discord.ButtonStyle.primary,
        custom_id="topcraft:server:review",
    )
    async def open_review(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.guild is None:
            await interaction.response.send_message("استخدم الزر داخل السيرفر.", ephemeral=True)
            return
        await interaction.response.send_modal(
            TopCraftTicketRatingModal(self.bot, interaction.guild.id)
        )


class TopCraftScamReportModal(discord.ui.Modal, title="بلاغ عن احتيال"):
    details = discord.ui.TextInput(
        label="وصف الاحتيال أو الرابط المشبوه",
        style=discord.TextStyle.paragraph,
        max_length=1200,
    )
    evidence = discord.ui.TextInput(
        label="رابط أو اسم الحساب (اختياري)",
        required=False,
        max_length=300,
    )

    def __init__(self, bot):
        super().__init__(timeout=300)
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message("أرسل البلاغ من داخل السيرفر.", ephemeral=True)
            return
        admin_panel = globals().get("RexAdminPanelView")
        cog = self.bot.get_cog("GameCommunityCog")
        if (
            admin_panel is not None
            and cog is not None
            and await admin_panel(self.bot)._authorized(interaction)
        ):
            await interaction.response.defer(ephemeral=True, thinking=True)
            try:
                hub = await self.bot.db.get_setting(guild.id, "minecraft_hub_config", {})
                hub = dict(hub) if isinstance(hub, dict) else {}
                hub["quran_autoplay_enabled"] = True
                await self.bot.db.set_setting(guild.id, "minecraft_hub_config", hub)

                started = await cog._start_rex_quran_player(guild)
                if started:
                    await interaction.followup.send(
                        "✅ دخل مساعد REX غرفة القرآن وبدأ تشغيل التلاوة.",
                        ephemeral=True,
                    )
                else:
                    await interaction.followup.send(
                        "لم أجد غرفة صوتية باسم القرآن الكريم. أنشئ غرفة القرآن من لوحة REX أولاً.",
                        ephemeral=True,
                    )
            except Exception as exc:
                self.bot.logger.exception(
                    "REX admin Quran start request failed in guild %s", guild.id
                )
                await interaction.followup.send(
                    f"تعذر بدء التلاوة: {str(exc)[:160]}",
                    ephemeral=True,
                )
            return

        config = await self.bot.db.get_setting(guild.id, "minecraft_hub_config", {})
        channels = config.get("channels", {}) if isinstance(config, dict) else {}
        target_id = int(channels.get("admin_news", 0) or 0)
        target = guild.get_channel(target_id) if target_id else None
        if not isinstance(target, discord.TextChannel):
            await interaction.response.send_message("سجل الإدارة غير جاهز حالياً.", ephemeral=True)
            return
        embed = discord.Embed(
            title="🚨 بلاغ احتيال أو رابط مشبوه",
            description=str(self.details.value).strip()[:1200],
            colour=discord.Colour(0xD94B55),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(
            name="المبلّغ",
            value=f"{interaction.user} • {interaction.user.id}",
            inline=False,
        )
        evidence = str(self.evidence.value).strip()
        if evidence:
            embed.add_field(name="الرابط أو الحساب", value=evidence, inline=False)
        embed.set_footer(text="TOP_CRAFT ANTI-SCAM REPORT")
        try:
            await target.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            await interaction.response.send_message("تعذر إرسال البلاغ إلى الإدارة.", ephemeral=True)
            return
        await interaction.response.send_message("✅ تم إرسال البلاغ إلى فريق الإدارة.", ephemeral=True)


class TopCraftScamReportView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(
        label="الإبلاغ عن احتيال",
        emoji="🚨",
        style=discord.ButtonStyle.danger,
        custom_id="topcraft:scams:report",
    )
    async def open_scam_report(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(TopCraftScamReportModal(self.bot))


class TopCraftMusicView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(
        label="عرض أوامر الموسيقى",
        emoji="🎵",
        style=discord.ButtonStyle.primary,
        custom_id="topcraft:music:commands",
    )
    async def show_music_commands(self, interaction: discord.Interaction, button: discord.ui.Button):
        commands = self.bot.tree.get_commands()
        keys = ("play", "music", "queue", "skip", "pause", "resume", "stop", "join", "leave")
        names = sorted({"/" + command.name for command in commands if any(key in command.name.lower() for key in keys)})
        description = (
            "الأوامر المسجلة حالياً:\n" + " • ".join(names)
            if names
            else "لا توجد أوامر موسيقى مسجلة في هذه النسخة حالياً. استخدم لوحة المساعدة لمعرفة الخدمات المتاحة."
        )
        await interaction.response.send_message(description, ephemeral=True)


class TopCraftQuranRequestView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(
        label="طلب تشغيل التلاوة",
        emoji="🕌",
        style=discord.ButtonStyle.success,
        custom_id="topcraft:quran:request",
    )
    async def request_recitation(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message("استخدم الزر داخل السيرفر.", ephemeral=True)
            return
        config = await self.bot.db.get_setting(guild.id, "minecraft_hub_config", {})
        channels = config.get("channels", {}) if isinstance(config, dict) else {}
        target_id = int(channels.get("admin_news", 0) or 0)
        target = guild.get_channel(target_id) if target_id else None
        rex_config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(rex_config, dict):
            rex_config = {}
        if not isinstance(target, discord.TextChannel):
            for fallback_key in ("news_channel_id", "announcements_channel_id", "admin_panel_channel_id", "mod_log_channel_id"):
                fallback_id = int(rex_config.get(fallback_key, 0) or 0)
                fallback_channel = guild.get_channel(fallback_id) if fallback_id else None
                if isinstance(fallback_channel, discord.TextChannel):
                    target = fallback_channel
                    break
        if not isinstance(target, discord.TextChannel):
            for fallback_name in ("📢・الأخبار", "📰・أخبار الإدارة", "🎛️・لوحة الإدارة", "سجل-الإدارة", "admin-news"):
                fallback_channel = discord.utils.get(guild.text_channels, name=fallback_name)
                if isinstance(fallback_channel, discord.TextChannel):
                    target = fallback_channel
                    break
        if not isinstance(target, discord.TextChannel):
            try:
                news_builder = globals().get("ensure_rex_news_channel")
                if callable(news_builder):
                    target = await news_builder(self.bot, guild)
            except Exception:
                self.bot.logger.exception("Could not prepare the REX admin news channel for Quran requests in guild %s", guild.id)
        if isinstance(target, discord.TextChannel):
            channels["admin_news"] = target.id
            config["channels"] = channels
            await self.bot.db.set_setting(guild.id, "minecraft_hub_config", config)
            embed = discord.Embed(
                title="🕌 طلب تشغيل تلاوة",
                description=f"طلب {interaction.user.mention} تشغيل التلاوة في غرفة القرآن الصوتية.",
                colour=discord.Colour(0x176B5B),
                timestamp=discord.utils.utcnow(),
            )
            embed.add_field(name="العضو", value=f"{interaction.user} • `{interaction.user.id}`", inline=False)
            embed.add_field(name="القناة الصوتية", value="غرفة القرآن الكريم", inline=False)
            embed.set_footer(text=f"مساعد REX • طلب تلاوة • {interaction.user.id}")
            try:
                await target.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
            except (discord.Forbidden, discord.HTTPException):
                self.bot.logger.exception("Could not post Quran recitation request in guild %s channel %s", guild.id, target.id)
                await interaction.response.send_message("تعذر إرسال الطلب. تأكد من أن البوت يستطيع إرسال الرسائل في قناة أخبار الإدارة.", ephemeral=True)
                return
            await interaction.response.send_message(f"✅ تم إرسال طلبك للإدارة في {target.mention}.", ephemeral=True)
        else:
            await interaction.response.send_message("قناة أخبار الإدارة غير موجودة. أنشئها من لوحة إدارة REX ثم أعد المحاولة.", ephemeral=True)


'''

replace_once(
    "class GameCommunityCog(commands.Cog):",
    channel_classes + "\nclass GameCommunityCog(commands.Cog):",
    "channel interaction classes",
)

support_role_anchor = '''        if support_role is not None:
            config["support_role_id"] = support_role.id
'''
role_provision = '''        member_role = guild.get_role(int(config.get("member_role_id", 0) or 0))
        if member_role is None:
            member_role = (
                discord.utils.get(guild.roles, name=ROLE_NAMES["member"])
                or discord.utils.get(guild.roles, name="عضو")
            )
        if member_role is None and bot_member.guild_permissions.manage_roles:
            try:
                member_role = await guild.create_role(
                    name=ROLE_NAMES["member"],
                    colour=discord.Colour(0x7B65D8),
                    permissions=discord.Permissions.none(),
                    hoist=False,
                    mentionable=False,
                    reason="إنشاء رتبة عضو TOP_CRAFT بعد الموافقة على القوانين",
                )
            except (discord.Forbidden, discord.HTTPException) as exc:
                problems.append(f"تعذر إنشاء رتبة العضو: {str(exc)[:100]}")
        if member_role is not None:
            config["member_role_id"] = member_role.id

        topcraft_role_names = {
            "java": "☕・Java", "bedrock": "🧱・Bedrock", "builder": "🏗️・Builder",
            "pvp": "⚔️・PvP", "survival": "🌲・Survival", "creative": "🎨・Creative",
            "mobile": "📱・Mobile", "pc": "🖥️・PC", "console": "🎮・Console",
        }
        topcraft_role_aliases = {
            "java": "Java", "bedrock": "Bedrock", "builder": "Builder",
            "pvp": "PvP", "survival": "Survival", "creative": "Creative",
            "mobile": "Mobile", "pc": "PC", "console": "Console",
        }
        topcraft_role_colours = {
            "java": 0xC08A53, "bedrock": 0x55B96B, "builder": 0xD4A64A,
            "pvp": 0xD94B55, "survival": 0x3BA55D, "creative": 0xA17BEA,
            "mobile": 0x638EE8, "pc": 0x5865F2, "console": 0xD17A9F,
        }
        topcraft_role_ids = dict(config.get("topcraft_role_ids", {}))
        if bot_member.guild_permissions.manage_roles:
            for role_key, role_name in topcraft_role_names.items():
                role = guild.get_role(int(topcraft_role_ids.get(role_key, 0) or 0))
                if role is None:
                    role = (
                        discord.utils.get(guild.roles, name=role_name)
                        or discord.utils.get(guild.roles, name=topcraft_role_aliases[role_key])
                    )
                if role is not None and (
                    role.name != role_name
                    or role.colour.value != topcraft_role_colours[role_key]
                ):
                    try:
                        await role.edit(
                            name=role_name,
                            colour=discord.Colour(topcraft_role_colours[role_key]),
                            reason="توحيد شكل وألوان رتب TOP_CRAFT",
                        )
                    except (discord.Forbidden, discord.HTTPException):
                        pass
                if role is None:
                    try:
                        role = await guild.create_role(
                            name=role_name,
                            colour=discord.Colour(topcraft_role_colours[role_key]),
                            permissions=discord.Permissions.none(),
                            hoist=False,
                            mentionable=False,
                            reason="إنشاء رتب اختيار مجتمع TOP_CRAFT",
                        )
                    except (discord.Forbidden, discord.HTTPException) as exc:
                        problems.append(f"تعذر إنشاء رتبة {role_name}: {str(exc)[:80]}")
                if role is not None:
                    topcraft_role_ids[role_key] = role.id
        config["topcraft_role_ids"] = topcraft_role_ids
'''
setup_scope_start = source.index("    async def setup_minecraft_hub")
setup_scope_end = source.index("\n    async def configure_minecraft_native_onboarding", setup_scope_start)
setup_scope = source[setup_scope_start:setup_scope_end]
if role_provision not in setup_scope:
    anchor_count = setup_scope.count(support_role_anchor)
    if anchor_count < 1:
        raise RuntimeError("TOPCRAFT support-role anchor missing inside setup_minecraft_hub")
    setup_scope = setup_scope.replace(support_role_anchor, role_provision, 1)
    source = source[:setup_scope_start] + setup_scope + source[setup_scope_end:]

replace_once(
'''        for category_name, channel_specs in layout:
            category = discord.utils.get(guild.categories, name=category_name)
''',
'''        for category_name, channel_specs in layout:
            category_name = _topcraft_style_channel_name(category_name)
            category = next(
                (
                    item for item in guild.categories
                    if item.name == category_name
                    or _topcraft_style_channel_name(item.name) == category_name
                ),
                None,
            )
            if category is not None and category.name != category_name:
                try:
                    await category.edit(
                        name=category_name,
                        reason="توحيد اسم القسم مع قالب TOP_CRAFT",
                    )
                except (discord.Forbidden, discord.HTTPException) as exc:
                    problems.append(
                        f"تعذر تنسيق القسم {category_name}: {str(exc)[:80]}"
                    )
''',
    "category lettering",
)

replace_once(
'''                if "البداية والتعريف" in item.name
                or "START HERE" in item.name.upper()
''',
'''                if "البداية والتعريف" in item.name
                or "START HERE" in item.name.upper()
                or item.name == _topcraft_style_channel_name("Admin")
''',
    "adhkar category match",
)
media_method = '''    async def _handle_topcraft_media_reactions(self, message: discord.Message) -> None:
        if not message.attachments or message.guild is None:
            return
        config = await self.bot.db.get_setting(message.guild.id, "minecraft_hub_config", {})
        channels = config.get("channels", {}) if isinstance(config, dict) else {}
        reactions = {
            "memes": "😂",
            "tkk_tok": "🔥",
            "photo_main": "📷",
            "photo": "📸",
        }
        for key, emoji in reactions.items():
            if int(channels.get(key, 0) or 0) == message.channel.id:
                try:
                    await message.add_reaction(emoji)
                except discord.HTTPException:
                    self.bot.logger.debug(
                        "Could not react to TOP_CRAFT media post in channel %s",
                        message.channel.id,
                    )
                return


'''
replace_once(
    "    async def _handle_ticket_auto_reply(self, message: discord.Message) -> None:\n",
    media_method + "    async def _handle_ticket_auto_reply(self, message: discord.Message) -> None:\n",
    "media room feedback handler",
)

replace_once(
'''        await self._handle_ticket_auto_reply(message)
''',
'''        await self._handle_ticket_auto_reply(message)
        await self._handle_topcraft_media_reactions(message)
''',
    "media reaction event hook",
)

replace_once(
'''        self.bot.add_view(TopCraftApplicationView(self.bot))
''',
'''        self.bot.add_view(TopCraftApplicationView(self.bot))
        self.bot.add_view(TopCraftRulesView(self.bot))
        self.bot.add_view(TopCraftBugReportView(self.bot))
        self.bot.add_view(TopCraftSuggestionsView(self.bot))
        self.bot.add_view(TopCraftQuestView(self.bot))
        self.bot.add_view(TopCraftRoleSelectView(self.bot))
        self.bot.add_view(TopCraftLevelsView(self.bot))
        self.bot.add_view(TopCraftGameView())
        self.bot.add_view(TopCraftAdminPostView(self.bot, "updates"))
        self.bot.add_view(TopCraftAdminPostView(self.bot, "admin_news"))
        self.bot.add_view(TopCraftPrayerTimesView(self.bot))
        self.bot.add_view(TopCraftScamReportView(self.bot))
        self.bot.add_view(TopCraftMusicView(self.bot))
        self.bot.add_view(TopCraftQuranRequestView(self.bot))
        self.bot.add_view(TopCraftServerReviewView(self.bot))
''',
    "persistent channel views",
)

# Put TOP_CRAFT categories and their channels in the same order as the design reference.
replace_once(
'''        posts_channel_id = int(channel_ids.get("server_posts", 0) or 0)
''',
'''        for category_position, (raw_name, channel_specs) in enumerate(layout):
            styled_name = _topcraft_style_channel_name(raw_name)
            category = next(
                (
                    item for item in guild.categories
                    if item.name == styled_name
                    or _topcraft_style_channel_name(item.name) == styled_name
                ),
                None,
            )
            if category is None:
                continue
            try:
                await category.edit(position=category_position)
            except (discord.Forbidden, discord.HTTPException):
                pass
            for channel_position, (channel_key, _, channel_type, _) in enumerate(channel_specs):
                channel = guild.get_channel(int(channel_ids.get(channel_key, 0) or 0))
                expected = (
                    discord.StageChannel if channel_type == "stage"
                    else discord.VoiceChannel if channel_type == "voice"
                    else discord.TextChannel
                )
                if isinstance(channel, expected) and channel.category_id == category.id:
                    try:
                        await channel.edit(position=channel_position)
                    except (discord.Forbidden, discord.HTTPException):
                        pass

        posts_channel_id = int(channel_ids.get("server_posts", 0) or 0)
''',
    "TOP_CRAFT category and channel ordering",
)

panel_setup = r'''        rex_config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(rex_config, dict):
            rex_config = {}
        if member_role is not None:
            rex_config["member_role_id"] = member_role.id
        rex_config["topcraft_role_ids"] = topcraft_role_ids
        await self.bot.db.set_setting(guild.id, "rex_setup_config", rex_config)

        panel_specs = [
            ("rules", "rules", "📜 قوانين TOP_CRAFT", "قبل المشاركة: احترم الجميع، امنع الغش والتهكير والسبام، لا تعلن دون إذن، لا تنشر روابط مجهولة أو بيانات شخصية، والتزم بتوجيهات الإدارة. اضغط الموافقة بعد القراءة.", TopCraftRulesView(self.bot), True),
            ("announcements", "announcements", "📢 إعلانات TOP_CRAFT", "الإدارة تنشر هنا إعلانات الفعاليات والصيانة والمسابقات. زر النشر مخصص لمالك السيرفر والإدارة.", TopCraftAdminPostView(self.bot, "announcements"), True),
            ("server_info", "server_info", "ℹ️ معلومات السيرفر", "روابط وقواعد ومعلومات مجتمع TOP_CRAFT. اتبع التعليمات الرسمية ولا تنشر روابط غير معتمدة.", None, True),
            ("server_reviews", "server_reviews", "⭐ تقييمات TOP_CRAFT", "شارك تجربتك مع السيرفر بطريقة محترمة وواضحة. استخدم الزر لإرسال تقييمك للإدارة.", TopCraftServerReviewView(self.bot), False),

            ("bug_report", "bug_report", "🛠️ مركز البلاغات", "واجهت مشكلة أو تحتاج مساعدة؟ افتح تذكرة خاصة، ولا تضع معلوماتك الشخصية في القنوات العامة.", TopCraftBugReportView(self.bot), True),
            ("quests", "quests", "📜 المهام والتحديات", "تابع مهام المجتمع، وافتح مهام Discord الرسمية. بعد تنفيذ المهمة بنفسك سجّلها عبر /orbs.", TopCraftQuestView(self.bot), True),
            ("downloads", "downloads", "📥 تحميل Minecraft", "استخدم رابط Minecraft الرسمي للتحميل، واختر النسخة المناسبة لجهازك.", TopCraftDownloadsView(), True),
            ("welcome", "welcome", "👋 أهلاً بك في TOP_CRAFT", "هذه نقطة البداية للأعضاء الجدد. اقرأ القوانين، اختر رتبك، ثم شارك في الدردشة والفعاليات.", None, True),
            ("public_chat", "public_chat", "💬 الدردشة العامة", "الدردشة العامة للمجتمع: تحدث عن Minecraft والفعاليات وابحث عن فريق. استخدم القنوات المتخصصة للصور والاقتراحات والبلاغات.", None, False),
            ("memes", "memes", "😂 معرض ميمز Minecraft", "شارك الميمز والمقاطع المضحكة المتعلقة بماينكرافت. ممنوع السبام والروابط المشبوهة.", None, False),
            ("tkk_tok", "tkk_tok", "🐏 TKK-TOK", "شارك المقاطع القصيرة واللقطات الممتعة. أضف وصفاً بسيطاً للمقطع واحترم حقوق أصحاب المحتوى.", None, False),
            ("photo_main", "photo_main", "📷 الصور", "شارك صور البناء والإنجازات ولقطات اللعب. استخدم وصفاً واضحاً للصورة.", None, False),
            ("photo", "photo", "📸 معرض الصور", "مكان لصور المجتمع ومقاطع الأعضاء. حافظ على المحتوى متعلقاً بالألعاب.", None, False),
            ("levels", "levels", "🏆 نظام المستويات", "اكسب XP من المشاركة في الدردشة والقنوات المسموح بها. افتح اللوحة لمعرفة مستواك وترتيبك.", TopCraftLevelsView(self.bot), True),
            ("english_chat", "english_chat", "🇬🇧 English Chat", "Use this room for English conversations. Be respectful and keep messages on topic.", None, False),
            ("warning", "warning", "🚨 التنبيهات", "اقرأ التنبيهات والتزم بالقوانين. للإبلاغ عن مخالفة أو رابط مشبوه افتح تذكرة خاصة.", TopCraftBugReportView(self.bot), True),
            ("scams", "scams", "🕵️ بلاغات الاحتيال", "لا تفتح الروابط المشبوهة. استخدم الزر لإرسال بلاغ خاص إلى سجل الإدارة.", TopCraftScamReportView(self.bot), True),
            ("suggestions", "suggestions", "💡 الاقتراحات", "أرسل فكرتك من الزر. تظهر الاقتراحات هنا للتصويت 👍 أو 👎.", TopCraftSuggestionsView(self.bot), True),
            ("updates", "updates", "📝 تحديثات TOP_CRAFT", "الإدارة تنشر هنا التحديثات الرسمية. زر النشر مخصص لمالك السيرفر والإدارة.", TopCraftAdminPostView(self.bot, "updates"), True),
            ("admin_news", "admin_news", "📰 أخبار الإدارة", "إعلانات وإشعارات الإدارة. النشر متاح لمالك السيرفر والإدارة فقط.", TopCraftAdminPostView(self.bot, "admin_news"), True),
            ("marid", "marid", "🧟 Marid • مركز المساعدة", "استخدم الزر لفتح طلب مساعدة خاص مع فريق الدعم، واكتب المشكلة بوضوح.", TopCraftBugReportView(self.bot), True),
            ("prayer_times", "prayer_times", "🕌 موعد الصلاة", "يمكن للإدارة تحديث جدول مواقيت الصلاة من الزر. هذا جدول يدوي وليس جلباً تلقائياً للمواقيت.", TopCraftPrayerTimesView(self.bot), True),
            ("game", "game", "🎮 البحث عن لاعبين", "أنشئ طلباً للبحث عن فريق وحدد نسختك ونوع اللعب الذي تفضله.", TopCraftGameView(), False),
            ("roles", "roles", "🎭 رتب اللاعبين", "اختر نسخة Minecraft وجهازك واهتماماتك لتظهر للأعضاء الآخرين.", TopCraftRoleSelectView(self.bot), True),
            ("music_panel", "music_panel", "🎵 نظام الموسيقى", "ادخل إحدى الغرف الصوتية ثم اضغط الزر لعرض أوامر الموسيقى المسجلة فعلياً في البوت.", TopCraftMusicView(self.bot), True),
            ("ayat_control", "ayat_control", "📦 لوحة آيات", "اطلب من الإدارة تشغيل التلاوة في غرفة القرآن الصوتية عبر الزر. النشر الصوتي يبدأه مسؤول السيرفر.", TopCraftQuranRequestView(self.bot), True),
        ]

        read_only_keys = {
            "rules", "bug_report", "quests", "downloads", "levels", "warning", "scams",
            "suggestions", "updates", "admin_news", "prayer_times", "roles",
            "ayat_control",
        }
        panel_published = 0
        for panel_key, channel_key, title, description, panel_view, read_only in panel_specs:
            channel_id = int(channel_ids.get(channel_key, 0) or 0)
            channel = guild.get_channel(channel_id) if channel_id else None
            if not isinstance(channel, discord.TextChannel):
                continue
            if read_only or channel_key in read_only_keys:
                try:
                    await channel.set_permissions(
                        guild.default_role,
                        view_channel=True,
                        read_message_history=True,
                        send_messages=False,
                        send_messages_in_threads=False,
                        reason="TOP_CRAFT channel workflow is handled by its panel",
                    )
                    await channel.set_permissions(
                        bot_member,
                        view_channel=True,
                        read_message_history=True,
                        send_messages=True,
                        embed_links=True,
                        attach_files=True,
                        manage_messages=True,
                        reason="TOP_CRAFT bot panel permissions",
                    )
                except (discord.Forbidden, discord.HTTPException) as exc:
                    problems.append(f"تعذر ضبط صلاحيات #{channel.name}: {str(exc)[:80]}")
            embed = discord.Embed(title=title, description=description, colour=discord.Colour(0xD4A64A))
            embed.set_footer(text=f"TOP_CRAFT • {channel.name}")
            if panel_key == "quests":
                embed.description += "\n[فتح مهام Discord الرسمية](https://discord.com/quest-home)"
            setting_key = f"topcraft_panel_{panel_key}_message_id"
            old_message = None
            old_message_id = int(config.get(setting_key, 0) or 0)
            if old_message_id:
                try:
                    old_message = await channel.fetch_message(old_message_id)
                    if not self.bot.user or old_message.author.id != self.bot.user.id:
                        old_message = None
                except (discord.NotFound, discord.Forbidden, discord.HTTPException, ValueError):
                    old_message = None
            try:
                if old_message is not None:
                    await old_message.edit(embed=embed, view=panel_view)
                    panel_message = old_message
                else:
                    panel_message = await channel.send(
                        embed=embed,
                        view=panel_view,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                config[setting_key] = panel_message.id
                panel_published += 1
                try:
                    if not panel_message.pinned:
                        await panel_message.pin(reason="TOP_CRAFT room system panel")
                except (discord.Forbidden, discord.HTTPException):
                    pass
            except discord.HTTPException as exc:
                problems.append(f"تعذر إنشاء لوحة #{channel.name}: {str(exc)[:80]}")

        config["room_systems_count"] = panel_published

        # Media channels get light slow mode and AFK voice is registered without changing an existing choice.
        media_slow_modes = {"memes": 10, "tkk_tok": 15, "photo_main": 10, "photo": 10}
        for media_key, delay in media_slow_modes.items():
            media_channel = guild.get_channel(int(channel_ids.get(media_key, 0) or 0))
            if isinstance(media_channel, discord.TextChannel):
                try:
                    await media_channel.edit(slowmode_delay=delay)
                except (discord.Forbidden, discord.HTTPException) as exc:
                    problems.append(f"تعذر ضبط سرعة النشر في #{media_channel.name}: {str(exc)[:80]}")

        welcome_channel = guild.get_channel(int(channel_ids.get("welcome", 0) or 0))
        if guild.system_channel is None and isinstance(welcome_channel, discord.TextChannel):
            try:
                await guild.edit(system_channel=welcome_channel, reason="TOP_CRAFT welcome destination")
            except (discord.Forbidden, discord.HTTPException):
                pass
        afk_channel = guild.get_channel(int(channel_ids.get("afk", 0) or 0))
        if guild.afk_channel is None and isinstance(afk_channel, discord.VoiceChannel):
            try:
                await guild.edit(
                    afk_channel=afk_channel,
                    afk_timeout=300,
                    reason="TOP_CRAFT AFK voice destination",
                )
            except (discord.Forbidden, discord.HTTPException):
                pass

        for voice_key, limit in (("voice_1", 12), ("voice_2", 12), ("quran", 0)):
            voice_channel = guild.get_channel(int(channel_ids.get(voice_key, 0) or 0))
            if isinstance(voice_channel, discord.VoiceChannel):
                try:
                    await voice_channel.edit(user_limit=limit)
                except (discord.Forbidden, discord.HTTPException):
                    pass

        try:
            await self.setup_adhkar_channel(guild)
        except Exception as exc:
            problems.append(f"لم تكتمل تهيئة نظام الأذكار: {str(exc)[:100]}")

'''
replace_once(
'''        config["channels"] = channel_ids
        config["server_posts_channel_id"] = posts_channel_id
        config["enabled"] = True
''',
panel_setup + '''        config["channels"] = channel_ids
        config["server_posts_channel_id"] = posts_channel_id
        config["enabled"] = True
''',
    "per-room panel setup",
)

path.write_text(source, encoding="utf-8")
print("Applied persistent per-room TOP_CRAFT workflows and panels.")

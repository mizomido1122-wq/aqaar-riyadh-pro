from pathlib import Path

BOT_FILE = Path("/app/aqaar/cogs/game_community.py")
source = BOT_FILE.read_text(encoding="utf-8")


def insert_once(anchor: str, block: str, label: str) -> None:
    global source
    if block.strip() in source:
        return
    if anchor not in source:
        raise RuntimeError(f"TOPCRAFT patch anchor missing: {label}")
    source = source.replace(anchor, block + anchor, 1)


# Channel names use the same mathematical monospace glyph style as the reference.
font_map = {}
for index in range(26):
    font_map[ord(chr(ord("a") + index))] = chr(0x1D68A + index)
    font_map[ord(chr(ord("A") + index))] = chr(0x1D670 + index)
for index in range(10):
    font_map[ord(chr(ord("0") + index))] = chr(0x1D7F6 + index)

font_helpers = r'''

_TOPCRAFT_FONT_TRANSLATION = str.maketrans({
    **{chr(97 + i): chr(0x1D68A + i) for i in range(26)},
    **{chr(65 + i): chr(0x1D670 + i) for i in range(26)},
    **{chr(48 + i): chr(0x1D7F6 + i) for i in range(10)},
})


def _topcraft_channel_name(value: str, emoji: str = "") -> str:
    styled = str(value).translate(_TOPCRAFT_FONT_TRANSLATION)
    return f"{styled}・{emoji}" if emoji else styled


def _topcraft_asset(filename: str) -> bytes | None:
    try:
        path = Path(__file__).with_name(filename)
        return path.read_bytes() if path.is_file() else None
    except OSError:
        return None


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
        max_length=450,
    )

    def __init__(self, bot, guild_id: int):
        super().__init__(timeout=300)
        self.bot = bot
        self.guild_id = guild_id

    async def on_submit(self, interaction: discord.Interaction):
        try:
            value = int(str(self.rating.value).strip())
        except (TypeError, ValueError):
            value = 0
        if value < 1 or value > 5:
            await interaction.response.send_message(
                "اكتب رقماً من 1 إلى 5.", ephemeral=True
            )
            return
        config = await self.bot.db.get_setting(
            self.guild_id, "rex_setup_config", {}
        )
        log_id = int(config.get("mod_log_channel_id", 0) or 0) if isinstance(config, dict) else 0
        guild = self.bot.get_guild(self.guild_id)
        log_channel = guild.get_channel(log_id) if guild and log_id else None
        if isinstance(log_channel, discord.TextChannel):
            embed = discord.Embed(
                title="⭐ تقييم تذكرة TOPCRAFT",
                description=(
                    f"العضو: {interaction.user.mention}\n"
                    f"التقييم: {'⭐' * value} ({value}/5)\n"
                    f"الملاحظة: {str(self.comment.value).strip() or 'بدون ملاحظة'}"
                ),
                colour=discord.Colour(0xD6A84B),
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
        cog = self.bot.get_cog("GameCommunityCog")
        if cog is None:
            await interaction.response.send_message(
                "نظام التذاكر غير متاح حالياً.", ephemeral=True
            )
            return
        await cog._create_topcraft_ticket(interaction, "help")


'''

insert_once("class GameCommunityCog(commands.Cog):", font_helpers + "\nclass GameCommunityCog(commands.Cog):", "module helpers and ticket views")


# Add runtime state and persistent button view.
insert_once(
    '        self._adhkar_tasks: dict[int, asyncio.Task] = {}\n',
    '        self._adhkar_tasks: dict[int, asyncio.Task] = {}\n'
    '        self._level_cooldowns: dict[tuple[int, int], float] = {}\n',
    "level cooldown state",
)
insert_once(
    '        self.bot.add_view(TicketPanelView(self.bot))\n',
    '        self.bot.add_view(TicketPanelView(self.bot))\n'
    '        self.bot.add_view(TopCraftApplicationView(self.bot))\n',
    "persistent TOPCRAFT apply button",
)


# Add ticket creation helper, server template, rank system and slash commands.
topcraft_methods = r'''
    async def _create_topcraft_ticket(
        self, interaction: discord.Interaction, reason: str = "help"
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                "افتح التذكرة من داخل السيرفر.", ephemeral=True
            )
            return
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(config, dict):
            config = {}
        category = guild.get_channel(int(config.get("ticket_category_id", 0) or 0))
        if not isinstance(category, discord.CategoryChannel):
            await interaction.response.send_message(
                "قسم التذاكر غير جاهز. نفّذ /topcraft-setup أولاً.",
                ephemeral=True,
            )
            return
        existing = discord.utils.find(
            lambda ch: isinstance(ch, discord.TextChannel)
            and ch.topic
            and (
                ch.topic == f"rex-ticket:{interaction.user.id}"
                or ch.topic.startswith(f"rex-ticket:{interaction.user.id}:")
            ),
            category.text_channels,
        )
        if existing:
            await interaction.response.send_message(
                f"عندك تذكرة مفتوحة بالفعل: {existing.mention}",
                ephemeral=True,
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        labels = {
            "player_report": "بلاغ لاعب",
            "technical": "مشكلة تقنية",
            "ban_appeal": "اعتراض على حظر",
            "help": "طلب مساعدة",
            "suggestion": "اقتراح أو شكوى",
            "other": "سبب آخر",
        }
        roles = [
            guild.get_role(int(config.get(key, 0) or 0))
            for key in ("owner_role_id", "admin_role_id", "moderator_role_id")
            if config.get(key)
        ]
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                attach_files=True,
                embed_links=True,
            ),
        }
        for role in roles:
            if role is not None:
                overwrites[role] = discord.PermissionOverwrite(
                    view_channel=True,
                    send_messages=True,
                    read_message_history=True,
                )
        if guild.me is not None:
            overwrites[guild.me] = discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                manage_channels=True,
                read_message_history=True,
                attach_files=True,
                embed_links=True,
            )
        try:
            channel = await guild.create_text_channel(
                f"🎟・ticket-{interaction.user.name}"[:95],
                category=category,
                topic=f"rex-ticket:{interaction.user.id}:{reason}",
                overwrites=overwrites,
                reason="TOPCRAFT private support ticket",
            )
            embed = discord.Embed(
                title=f"🎫 TOPCRAFT | {labels.get(reason, 'طلب مساعدة')}",
                description=(
                    f"أهلاً {interaction.user.mention}.\n"
                    "اكتب تفاصيل طلبك وأرفق الصور إن وجدت. سيرد عليك فريق الإدارة."
                ),
                colour=discord.Colour(0x7652D6),
            )
            embed.set_image(url="attachment://topcraft-ticket.webp")
            asset = _topcraft_asset("topcraft-ticket.webp")
            files = (
                [discord.File(io.BytesIO(asset), filename="topcraft-ticket.webp")]
                if asset
                else []
            )
            await channel.send(
                content=f"🛡️ {interaction.user.mention} | فريق دعم TOPCRAFT",
                embed=embed,
                files=files,
                view=TicketCloseView(self.bot),
                allowed_mentions=discord.AllowedMentions(
                    users=True, roles=False, everyone=False
                ),
            )
            await interaction.followup.send(
                f"✅ تم فتح تذكرتك: {channel.mention}", ephemeral=True
            )
        except discord.Forbidden:
            await interaction.followup.send(
                "البوت يحتاج Manage Channels لإنشاء التذكرة.",
                ephemeral=True,
            )
        except discord.HTTPException as exc:
            await interaction.followup.send(
                f"تعذر إنشاء التذكرة: {str(exc)[:220]}",
                ephemeral=True,
            )

    async def setup_topcraft_hub(self, guild: discord.Guild) -> str:
        """Create the TOPCRAFT channel layout without deleting existing rooms."""
        bot_member = guild.me
        if bot_member is None or not bot_member.guild_permissions.manage_channels:
            raise PermissionError("البوت يحتاج صلاحية Manage Channels.")
        if not bot_member.guild_permissions.manage_roles:
            raise PermissionError("البوت يحتاج صلاحية Manage Roles لإنشاء رتب TOPCRAFT.")

        async def ensure_role(name: str, colour: int):
            role = discord.utils.get(guild.roles, name=name)
            if role is None:
                role = await guild.create_role(
                    name=name,
                    colour=discord.Colour(colour),
                    permissions=discord.Permissions.none(),
                    mentionable=False,
                    reason="إنشاء رتب قالب TOPCRAFT",
                )
            return role

        owner_role = await ensure_role("👑・TOPCRAFT Owner", 0xE3B34F)
        admin_role = await ensure_role("🛡️・TOPCRAFT Admin", 0x8D65D8)
        moderator_role = await ensure_role("🔨・TOPCRAFT Moderator", 0x49A88B)
        member_role = await ensure_role("👤・TOPCRAFT Member", 0x6078C8)
        owner = guild.get_member(guild.owner_id)
        if owner is None:
            try:
                owner = await guild.fetch_member(guild.owner_id)
            except discord.HTTPException:
                owner = None
        if owner is not None and owner_role not in owner.roles:
            await owner.add_roles(owner_role, reason="TOPCRAFT server owner role")

        staff_overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            owner_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            admin_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            moderator_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            bot_member: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, manage_channels=True),
        }
        public_overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                add_reactions=True, attach_files=True, embed_links=True,
            ),
            bot_member: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                manage_messages=True, attach_files=True, embed_links=True,
            ),
        }
        readonly_overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                view_channel=True, send_messages=False, read_message_history=True,
                add_reactions=True,
            ),
            bot_member: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                manage_messages=True, attach_files=True, embed_links=True,
            ),
        }
        support_overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                view_channel=True, send_messages=False, read_message_history=True,
            ),
            owner_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            admin_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            moderator_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            bot_member: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, manage_channels=True),
        }
        voice_overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                view_channel=True, connect=True, speak=True,
            ),
            bot_member: discord.PermissionOverwrite(
                view_channel=True, connect=True, speak=True, manage_channels=True,
            ),
        }

        async def ensure_category(name: str, mode: str):
            category = discord.utils.get(guild.categories, name=name)
            overwrites = staff_overwrites if mode == "staff" else support_overwrites if mode == "support" else public_overwrites
            if category is None:
                category = await guild.create_category(
                    name, overwrites=overwrites,
                    reason="إنشاء أقسام قالب TOPCRAFT",
                )
            return category

        async def ensure_channel(key: str, name: str, kind: str, category, mode: str, topic: str = ""):
            expected = discord.VoiceChannel if kind == "voice" else discord.TextChannel
            existing = next(
                (
                    item for item in guild.channels
                    if isinstance(item, expected)
                    and item.name == name
                    and item.category_id == (category.id if category else None)
                ),
                None,
            )
            overwrites = (
                voice_overwrites if kind == "voice"
                else staff_overwrites if mode == "staff"
                else support_overwrites if mode == "support"
                else readonly_overwrites if mode == "readonly"
                else public_overwrites
            )
            if existing is None:
                if kind == "voice":
                    existing = await guild.create_voice_channel(
                        name, category=category, overwrites=overwrites,
                        reason="إنشاء رومات TOPCRAFT الصوتية",
                    )
                else:
                    existing = await guild.create_text_channel(
                        name, category=category, overwrites=overwrites,
                        topic=topic[:1024],
                        reason="إنشاء رومات TOPCRAFT",
                    )
                counts["created"] += 1
            else:
                counts["reused"] += 1
                if kind == "text":
                    await existing.edit(
                        category=category,
                        overwrites=overwrites,
                        topic=topic[:1024] if topic else existing.topic,
                        reason="توحيد شكل وصلاحيات رومات TOPCRAFT",
                    )
                else:
                    await existing.edit(
                        category=category,
                        overwrites=overwrites,
                        reason="توحيد شكل وصلاحيات رومات TOPCRAFT",
                    )
            channel_ids[key] = existing.id
            return existing

        counts = {"created": 0, "reused": 0}
        channel_ids = {}

        # These rooms appear before the category groups in the reference server.
        top_rooms = [
            ("rules", _topcraft_channel_name("rules"), "text", "readonly", "قوانين السيرفر."),
            ("bug_report", _topcraft_channel_name("Bug_report", "🛠️"), "text", "public", "ارفع بلاغاً عن مشكلة."),
            ("quests", _topcraft_channel_name("Quests", "📜"), "text", "readonly", "مهام وتحديات المجتمع."),
            ("welcome", _topcraft_channel_name("Welcome", "👋"), "text", "readonly", "ترحيب الأعضاء الجدد."),
            ("memes", _topcraft_channel_name("Memes_Minecraft", "😂"), "text", "public", "ميمز Minecraft."),
            ("downloads", _topcraft_channel_name("Download_Minecraft", "📥"), "text", "readonly", "روابط تنزيل Minecraft."),
            ("tiktok", _topcraft_channel_name("TKK-TOK", "🎥"), "text", "public", "مقاطع المجتمع."),
            ("events", "الأحداث", "text", "public", "إعلانات الفعاليات."),
            ("photo", _topcraft_channel_name("photo", "📷"), "text", "public", "الصور والمقاطع."),
            ("stats_voice", "67", "voice", "voice", "غرفة إحصائيات المجتمع."),
        ]
        for key, name, kind, mode, topic in top_rooms:
            await ensure_channel(key, name, kind, None, mode, topic)

        category_specs = [
            ("ayat", "Ayat - آيات", "public", [
                ("control_game", "لعبة التحكم", "text", "public", "ألعاب وتحكم المجتمع."),
                ("quran_ayat", "القرآن الكريم", "voice", "voice", "غرفة القرآن الكريم."),
            ]),
            ("public", "Public", "public", [
                ("chat", _topcraft_channel_name("CHAT", "💬"), "text", "public", "الدردشة العامة."),
                ("public_photo", _topcraft_channel_name("Photo", "📷"), "text", "public", "صور الأعضاء."),
                ("levels", _topcraft_channel_name("Levels", "📊"), "text", "readonly", "إعلانات الترقية التلقائية. استخدم /rank لعرض مستواك."),
                ("english", _topcraft_channel_name("Chat_english", "🌐"), "text", "public", "English chat."),
                ("warning", _topcraft_channel_name("Warning", "🚨"), "text", "readonly", "تنبيهات وقوانين الإدارة."),
            ]),
            ("news", "News service", "public", [
                ("suggestions", _topcraft_channel_name("Suggestions", "💡"), "text", "public", "اقتراحات تطوير السيرفر."),
                ("updates", _topcraft_channel_name("Updates_تذكرة", "📈"), "text", "readonly", "تحديثات السيرفر."),
            ]),
            ("admin", "Admin", "staff", [
                ("admin_news", _topcraft_channel_name("News", "📰"), "text", "staff", "سجل الإدارة والتنبيهات."),
                ("marid", _topcraft_channel_name("Marid", "👻"), "text", "staff", "قناة إدارية."),
                ("prayer_times", "مواعيد الصلاة", "text", "staff", "مواعيد الصلاة."),
                ("adhkar", "أذكار", "text", "staff", "أذكار يومية."),
                ("game", _topcraft_channel_name("game", "🎮"), "text", "staff", "إدارة الألعاب."),
                ("roles", _topcraft_channel_name("Roles", "🎭"), "text", "staff", "معلومات الرتب."),
            ]),
            ("support", "الدعم الفني للسيرفر", "support", [
                ("ticket", _topcraft_channel_name("Ticket", "🎟️"), "text", "support", "اختر سبب التذكرة من اللوحة."),
            ]),
            ("voice", "Voice", "public", [
                ("music", _topcraft_channel_name("Music", "🎵"), "voice", "voice", "غرفة الموسيقى."),
                ("voice1", _topcraft_channel_name("Voice1", "🔊"), "voice", "voice", "غرفة صوتية 1."),
                ("voice2", _topcraft_channel_name("Voice2", "🔊"), "voice", "voice", "غرفة صوتية 2."),
                ("afk", _topcraft_channel_name("AFK", "💤"), "voice", "voice", "غرفة AFK."),
                ("quran_voice", "قرآن", "voice", "voice", "غرفة القرآن الكريم."),
            ]),
        ]

        categories = {}
        for key, category_name, category_mode, entries in category_specs:
            category = await ensure_category(category_name, category_mode)
            categories[key] = category
            for channel_key, channel_name, kind, mode, topic in entries:
                await ensure_channel(
                    channel_key, channel_name, kind, category, mode, topic
                )

        # Persist the channel map for joins, ticket permissions and level messages.
        style_config = {
            "enabled": True,
            "channels": channel_ids,
            "welcome_channel_id": channel_ids["welcome"],
            "level_channel_id": channel_ids["levels"],
            "ticket_channel_id": channel_ids["ticket"],
            "ticket_category_id": categories["support"].id,
            "admin_category_id": categories["admin"].id,
            "xp_channel_ids": [
                channel_ids[key]
                for key in ("chat", "english", "memes", "tiktok", "photo", "public_photo", "game")
                if key in channel_ids
            ],
        }
        await self.bot.db.set_setting(guild.id, "topcraft_style_config", style_config)

        rex_config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(rex_config, dict):
            rex_config = {}
        rex_config.update({
            "topcraft_enabled": True,
            "owner_role_id": owner_role.id,
            "admin_role_id": admin_role.id,
            "moderator_role_id": moderator_role.id,
            "member_role_id": member_role.id,
            "welcome_channel_id": channel_ids["welcome"],
            "ticket_category_id": categories["support"].id,
            "ticket_panel_channel_id": channel_ids["ticket"],
            "mod_log_channel_id": channel_ids["admin_news"],
            "level_channel_id": channel_ids["levels"],
            "topcraft_style_enabled": True,
        })
        await self.bot.db.set_setting(guild.id, "rex_setup_config", rex_config)

        # Publish or update the graphical ticket panel and the separate application button.
        ticket_channel = guild.get_channel(channel_ids["ticket"])
        if isinstance(ticket_channel, discord.TextChannel):
            ticket_embed = discord.Embed(
                title="🎫 TOP_CRAFT | مركز التذاكر",
                description=(
                    "اختر سبب فتح التذكرة من القائمة:\n"
                    "🚨 بلاغ لاعب  •  🧰 مشكلة تقنية  •  ⚖️ اعتراض على حظر\n"
                    "🛟 مساعدة  •  💡 اقتراح أو شكوى  •  📝 سبب آخر"
                ),
                colour=discord.Colour(0x7652D6),
            )
            ticket_asset = _topcraft_asset("topcraft-ticket.webp")
            if ticket_asset:
                ticket_embed.set_image(url="attachment://topcraft-ticket.webp")
            old_id = int(style_config.get("ticket_panel_message_id", 0) or 0)
            old_panel = None
            if old_id:
                try:
                    old_panel = await ticket_channel.fetch_message(old_id)
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    old_panel = None
            ticket_file = (
                discord.File(io.BytesIO(ticket_asset), filename="topcraft-ticket.webp")
                if ticket_asset else None
            )
            if old_panel:
                await old_panel.edit(
                    embed=ticket_embed,
                    attachments=[ticket_file] if ticket_file else [],
                    view=TicketPanelView(self.bot),
                )
                panel_message = old_panel
            else:
                panel_message = await ticket_channel.send(
                    embed=ticket_embed,
                    file=ticket_file,
                    view=TicketPanelView(self.bot),
                )
            style_config["ticket_panel_message_id"] = panel_message.id

            apply_embed = discord.Embed(
                title="TOP_CRAFT 🛠️",
                description="اضغط على الزر لفتح طلب دعم أو تقديم جديد.",
                colour=discord.Colour(0x7652D6),
            )
            old_apply_id = int(style_config.get("apply_panel_message_id", 0) or 0)
            old_apply = None
            if old_apply_id:
                try:
                    old_apply = await ticket_channel.fetch_message(old_apply_id)
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    old_apply = None
            if old_apply:
                await old_apply.edit(
                    embed=apply_embed,
                    view=TopCraftApplicationView(self.bot),
                )
                apply_message = old_apply
            else:
                apply_message = await ticket_channel.send(
                    embed=apply_embed,
                    view=TopCraftApplicationView(self.bot),
                )
            style_config["apply_panel_message_id"] = apply_message.id
            await self.bot.db.set_setting(guild.id, "topcraft_style_config", style_config)

        roles_channel = guild.get_channel(channel_ids["roles"])
        if isinstance(roles_channel, discord.TextChannel) and not roles_channel.last_message_id:
            roles_embed = discord.Embed(
                title="🎭 TOPCRAFT | الرتب",
                description=(
                    "👑 المالك\n🛡️ الإدارة\n🔨 الإشراف\n👤 الأعضاء\n\n"
                    "تُدار الرتب من لوحة الإدارة، ولا يمنح هذا القسم صلاحيات إدارية تلقائياً."
                ),
                colour=discord.Colour(0x7652D6),
            )
            await roles_channel.send(embed=roles_embed)

        return (
            "✅ تم إعداد قالب TOPCRAFT.\n"
            f"القنوات الجديدة: **{counts['created']}**\n"
            f"القنوات التي تم استخدامها وتنسيقها: **{counts['reused']}**\n"
            "تم تفعيل الترحيب بصورة TOPCRAFT، ونظام المستويات، ولوحة التذاكر والتقييم.\n"
            "القنوات القديمة لم تُحذف. استخدم /rank لعرض مستواك."
        )

    async def _record_topcraft_xp(self, message: discord.Message) -> None:
        if not message.guild or not isinstance(message.author, discord.Member):
            return
        style_config = await self.bot.db.get_setting(
            message.guild.id, "topcraft_style_config", {}
        )
        if not isinstance(style_config, dict) or not style_config.get("enabled"):
            return
        channel_ids = {
            int(value) for value in style_config.get("xp_channel_ids", [])
            if str(value).isdigit()
        }
        if channel_ids and message.channel.id not in channel_ids:
            return
        if isinstance(message.channel, discord.TextChannel):
            if str(message.channel.topic or "").startswith("rex-ticket:"):
                return
        key = (message.guild.id, message.author.id)
        now = time.monotonic()
        if now - self._level_cooldowns.get(key, 0.0) < 60:
            return
        self._level_cooldowns[key] = now
        records = await self.bot.db.get_setting(
            message.guild.id, "topcraft_xp", {}
        )
        if not isinstance(records, dict):
            records = {}
        member_key = str(message.author.id)
        record = records.get(member_key, {})
        if not isinstance(record, dict):
            record = {}
        old_level = int(record.get("level", 0) or 0)
        xp = max(0, int(record.get("xp", 0) or 0)) + 15 + (message.id % 11)
        new_level = int((xp / 100) ** 0.5)
        records[member_key] = {"xp": xp, "level": new_level}
        await self.bot.db.set_setting(message.guild.id, "topcraft_xp", records)
        if new_level <= old_level:
            return
        level_channel_id = int(style_config.get("level_channel_id", 0) or 0)
        level_channel = message.guild.get_channel(level_channel_id)
        if not isinstance(level_channel, discord.TextChannel):
            return
        embed = discord.Embed(
            title="🎉 TOP_CRAFT | LEVEL UP",
            description=(
                f"ألف ألف مبروك {message.author.mention}!\n"
                f"وصلت للمستوى **{new_level}**."
            ),
            colour=discord.Colour(0xD6A84B),
        )
        embed.set_footer(text="TOPCRAFT • استمر بالنشاط لتحصل على مستوى أعلى")
        asset = _topcraft_asset("topcraft-welcome.webp")
        if asset:
            embed.set_image(url="attachment://topcraft-welcome.webp")
            await level_channel.send(
                content=f"🎉 مبروك {message.author.mention}! وصلت للمستوى **{new_level}**",
                embed=embed,
                file=discord.File(io.BytesIO(asset), filename="topcraft-welcome.webp"),
                allowed_mentions=discord.AllowedMentions(users=True, roles=False, everyone=False),
            )
        else:
            await level_channel.send(
                content=f"🎉 مبروك {message.author.mention}! وصلت للمستوى **{new_level}**",
                embed=embed,
                allowed_mentions=discord.AllowedMentions(users=True, roles=False, everyone=False),
            )

    @app_commands.command(
        name="topcraft-setup",
        description="إنشاء قنوات وأنظمة TOPCRAFT بنفس تنسيق الرومات",
    )
    @app_commands.guild_only()
    async def topcraft_setup_command(self, interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                "هذا الأمر يعمل داخل السيرفر فقط.", ephemeral=True
            )
            return
        if interaction.user.id != guild.owner_id:
            await interaction.response.send_message(
                "إعداد TOPCRAFT متاح لمالك السيرفر الأصلي فقط.",
                ephemeral=True,
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            result = await self.setup_topcraft_hub(guild)
            await interaction.followup.send(result, ephemeral=True)
        except (discord.Forbidden, discord.HTTPException, PermissionError) as exc:
            self.bot.logger.exception("TOPCRAFT setup failed in guild %s", guild.id)
            await interaction.followup.send(
                f"تعذر إعداد TOPCRAFT: {str(exc)[:300]}",
                ephemeral=True,
            )

    @app_commands.command(
        name="rank",
        description="عرض مستواك ونقاط خبرتك في TOPCRAFT",
    )
    @app_commands.guild_only()
    async def topcraft_rank_command(self, interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                "هذا الأمر يعمل داخل السيرفر فقط.", ephemeral=True
            )
            return
        records = await self.bot.db.get_setting(guild.id, "topcraft_xp", {})
        if not isinstance(records, dict):
            records = {}
        record = records.get(str(interaction.user.id), {})
        if not isinstance(record, dict):
            record = {}
        xp = max(0, int(record.get("xp", 0) or 0))
        level = int((xp / 100) ** 0.5)
        current_floor = level * level * 100
        next_floor = (level + 1) * (level + 1) * 100
        span = max(1, next_floor - current_floor)
        progress = min(1.0, max(0.0, (xp - current_floor) / span))
        filled = int(progress * 10)
        bar = "🟪" * filled + "⬛" * (10 - filled)
        embed = discord.Embed(
            title=f"🏆 TOPCRAFT | {interaction.user.display_name}",
            description=(
                f"**المستوى:** {level}\n"
                f"**XP:** {xp:,}\n"
                f"{bar}\n"
                f"المتبقي للمستوى التالي: **{max(0, next_floor - xp):,} XP**"
            ),
            colour=discord.Colour(0x7652D6),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    async def _publish_topcraft_commands(self) -> None:
        application_id = getattr(self.bot, "application_id", None)
        if not application_id and self.bot.user is not None:
            application_id = self.bot.user.id
        if not application_id:
            return
        get_route = Route(
            "GET",
            "/applications/{application_id}/commands",
            application_id=application_id,
        )
        remote_commands = await self.bot.http.request(get_route)
        if not isinstance(remote_commands, list):
            raise RuntimeError("Discord returned an invalid global command list")
        remote_by_name = {
            str(item.get("name")): item
            for item in remote_commands
            if isinstance(item, dict) and item.get("name")
        }
        for command_name in ("topcraft-setup", "rank"):
            command = self.bot.tree.get_command(command_name)
            if command is None:
                continue
            payload = command.to_dict(self.bot.tree)
            remote = remote_by_name.get(command_name)
            if remote and remote.get("id"):
                route = Route(
                    "PATCH",
                    "/applications/{application_id}/commands/{command_id}",
                    application_id=application_id,
                    command_id=str(remote["id"]),
                )
            else:
                route = Route(
                    "POST",
                    "/applications/{application_id}/commands",
                    application_id=application_id,
                )
            await self.bot.http.request(route, json=payload)
'''

insert_once(
    '    async def minecraft_setup_command(self, interaction: discord.Interaction):\n',
    topcraft_methods + '\n    async def minecraft_setup_command(self, interaction: discord.Interaction):\n',
    "TOPCRAFT template and level system methods",
)


# Register both commands after the cog is loaded; preserve existing global commands.
on_ready_anchor = '    @commands.Cog.listener()\n    async def on_ready(self):\n'
on_ready_registration = r'''    @commands.Cog.listener()
    async def on_ready(self):
        try:
            await self._publish_topcraft_commands()
        except Exception:
            self.bot.logger.exception("Could not publish TOPCRAFT slash commands")
'''
insert_once(
    on_ready_anchor,
    on_ready_registration,
    "TOPCRAFT global command registration",
)


# Prefer the TOPCRAFT asset when no per-server custom welcome background is configured.
old_background = r'''            background = await self._load_custom_welcome_background(welcome)
            if not background:
                background = await asyncio.to_thread(make_minecraft_welcome_background)
'''
new_background = r'''            background = await self._load_custom_welcome_background(welcome)
            if not background and config.get("topcraft_enabled"):
                background = _topcraft_asset("topcraft-welcome.webp")
            if not background:
                background = await asyncio.to_thread(make_minecraft_welcome_background)
'''
if new_background not in source:
    if old_background not in source:
        raise RuntimeError("TOPCRAFT welcome image anchor missing")
    source = source.replace(old_background, new_background, 1)


# Track experience on normal chat messages, not bot posts or private ticket conversations.
message_anchor = '        await self._handle_ticket_auto_reply(message)\n'
message_block = '        await self._handle_ticket_auto_reply(message)\n        await self._record_topcraft_xp(message)\n'
if message_block not in source:
    if message_anchor not in source:
        raise RuntimeError("TOPCRAFT XP message anchor missing")
    source = source.replace(message_anchor, message_block, 1)


# Give ticket closers a rating button, matching the small rating card in the reference.
source = source.replace(
    '                    "✅ تم حذف غرفة التذكرة وحفظ نسخة المحادثة في سجل الإدارة.",\n'
    '                    ephemeral=True,\n',
    '                    "✅ تم حذف غرفة التذكرة وحفظ نسخة المحادثة في سجل الإدارة.",\n'
    '                    view=TopCraftTicketRatingView(self.bot, interaction.guild_id),\n'
    '                    ephemeral=True,\n',
    1,
)
source = source.replace(
    '                    file=discord.File(transcript, filename=f"{channel.name}-transcript.txt"),\n'
    '                    ephemeral=True,\n',
    '                    file=discord.File(transcript, filename=f"{channel.name}-transcript.txt"),\n'
    '                    view=TopCraftTicketRatingView(self.bot, interaction.guild_id),\n'
    '                    ephemeral=True,\n',
    1,
)


BOT_FILE.write_text(source, encoding="utf-8")
print("TOPCRAFT template, styled channels, welcome artwork, levels, ticket apply and ratings patched.")

from pathlib import Path

path = Path("/app/aqaar/cogs/game_community.py")
source = path.read_text(encoding="utf-8")

method = r'''
    async def _ensure_rex_public_ticket_panel(self, guild: discord.Guild, rex_config=None):
        rex_config = rex_config if isinstance(rex_config, dict) else {}
        hub_config = await self.bot.db.get_setting(guild.id, "minecraft_hub_config", {})
        hub_config = hub_config if isinstance(hub_config, dict) else {}

        # Only create the public entry point in a server that already has the REX
        # community layout. Do not add ticket channels to unrelated guilds.
        # Prefer the dedicated REX community category shown in the server layout
        # over a generic "المجتمع" category that may also exist in the same guild.
        category = next(
            (
                item for item in guild.categories
                if (
                    "rex" in item.name.casefold()
                    and ("المجتمع" in item.name.casefold() or "community" in item.name.casefold())
                )
            ),
            None,
        )
        if not isinstance(category, discord.CategoryChannel):
            category_id = int(
                rex_config.get("community_category_id")
                or hub_config.get("community_category_id")
                or 0
            )
            category = guild.get_channel(category_id) if category_id else None
        if not isinstance(category, discord.CategoryChannel):
            category = next(
                (
                    item for item in guild.categories
                    if ("المجتمع" in item.name.casefold() or "community" in item.name.casefold())
                ),
                None,
            )
        if not isinstance(category, discord.CategoryChannel):
            self.bot.logger.info(
                "REX ticket panel skipped in guild %s (%r): no REX community category found; categories=%r",
                guild.id,
                guild.name,
                [item.name for item in guild.categories],
            )
            return False

        panel_channel = None
        candidate_ids = [
            rex_config.get("ticket_panel_channel_id"),
            hub_config.get("ticket_panel_channel_id"),
        ]
        hub_channels = hub_config.get("channels", {})
        if isinstance(hub_channels, dict):
            candidate_ids.extend(
                [hub_channels.get("ticket_panel"), hub_channels.get("open-a-ticket")]
            )
        for raw_id in candidate_ids:
            try:
                channel_id = int(raw_id or 0)
            except (TypeError, ValueError):
                channel_id = 0
            candidate = guild.get_channel(channel_id) if channel_id else None
            if (
                isinstance(candidate, discord.TextChannel)
                and candidate.category_id == category.id
            ):
                panel_channel = candidate
                break

        if panel_channel is None:
            panel_names = (
                "فتح-تذكرة", "فتح تذكرة", "ticket-panel",
                "open-a-ticket", "ticket-🎫", "مركز-التذاكر",
            )
            panel_channel = next(
                (
                    item for item in category.text_channels
                    if not str(item.topic or "").startswith("rex-ticket:")
                    and any(name in item.name.casefold() for name in panel_names)
                ),
                None,
            )

        bot_member = guild.me
        if panel_channel is None:
            try:
                overwrites = {
                    guild.default_role: discord.PermissionOverwrite(
                        view_channel=True,
                        read_message_history=True,
                        send_messages=False,
                    ),
                }
                if bot_member is not None:
                    overwrites[bot_member] = discord.PermissionOverwrite(
                        view_channel=True,
                        read_message_history=True,
                        send_messages=True,
                        embed_links=True,
                        manage_channels=True,
                    )
                panel_channel = await guild.create_text_channel(
                    "🎫・فتح-تذكرة",
                    category=category,
                    overwrites=overwrites,
                    topic="REX • افتح تذكرة خاصة للتواصل مع فريق الدعم.",
                    reason="إنشاء قناة لوحة تذاكر REX العامة",
                )
                self.bot.logger.info(
                    "Created REX public ticket panel channel guild=%s channel=%s",
                    guild.id, panel_channel.id,
                )
            except (discord.Forbidden, discord.HTTPException):
                self.bot.logger.exception(
                    "Could not create REX public ticket panel channel in guild %s",
                    guild.id,
                )
                return False

        # Only edit permissions when the actual effective permissions are missing.
        # Repeating identical PATCH requests can trigger Discord channel-rate limits.
        try:
            public_perms = panel_channel.permissions_for(guild.default_role)
            if not public_perms.view_channel:
                await panel_channel.set_permissions(
                    guild.default_role,
                    view_channel=True,
                    read_message_history=True,
                    send_messages=False,
                    reason="إظهار لوحة فتح تذاكر REX للأعضاء",
                )
            if bot_member is not None:
                bot_perms = panel_channel.permissions_for(bot_member)
                if not (
                    bot_perms.view_channel
                    and bot_perms.read_message_history
                    and bot_perms.send_messages
                    and bot_perms.embed_links
                ):
                    await panel_channel.set_permissions(
                        bot_member,
                        view_channel=True,
                        read_message_history=True,
                        send_messages=True,
                        embed_links=True,
                        manage_messages=True,
                        reason="إصلاح صلاحيات بوت REX في لوحة التذاكر",
                    )
            public_perms = panel_channel.permissions_for(guild.default_role)
            bot_perms = panel_channel.permissions_for(bot_member) if bot_member else None
            if not public_perms.view_channel or not bot_perms or not bot_perms.send_messages:
                self.bot.logger.error(
                    "REX ticket panel channel permissions incomplete guild=%s channel=%s public_view=%s bot_send=%s",
                    guild.id,
                    panel_channel.id,
                    public_perms.view_channel,
                    bool(bot_perms and bot_perms.send_messages),
                )
                return False
        except (discord.Forbidden, discord.HTTPException):
            self.bot.logger.exception(
                "Could not repair ticket panel permissions in guild %s channel %s",
                guild.id, panel_channel.id,
            )
            return False

        embed = discord.Embed(
            title="✦ REX | مركز الدعم والتذاكر",
            description=(
                "مرحباً بك في مركز الدعم الرسمي.\n"
                "اضغط على القائمة بالأسفل واختر نوع الطلب، ثم اكتب بريدك الإلكتروني "
                "أو اسمك داخل اللعبة واشرح المشكلة.\n\n"
                "🔒 بعد الإرسال تُفتح لك غرفة خاصة لا يراها إلا أنت وفريق الدعم."
            ),
            colour=discord.Colour(0x8B5CF6),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(
            name="01 • اختر نوع الطلب",
            value="🚨 بلاغ لاعب  •  🧰 مشكلة تقنية  •  ⚖️ اعتراض على حظر",
            inline=False,
        )
        embed.add_field(
            name="02 • أدخل بياناتك",
            value="📧 البريد الإلكتروني أو اسم اللعبة\n📝 وصف المشكلة بالتفصيل",
            inline=False,
        )
        embed.add_field(
            name="03 • تابع طلبك",
            value="ينبّه REX مالك السيرفر والإدارة والمشرفين عند فتح التذكرة.",
            inline=False,
        )
        embed.set_footer(text="REX SUPPORT • PRIVATE • PREMIUM SUPPORT")

        panel_message = None
        message_id = int(rex_config.get("ticket_panel_message_id", 0) or 0)
        if message_id:
            try:
                panel_message = await panel_channel.fetch_message(message_id)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException, ValueError):
                panel_message = None

        if panel_message is None:
            try:
                async for candidate in panel_channel.history(limit=50):
                    if bot_member is not None and candidate.author.id != bot_member.id:
                        continue
                    if any(
                        item.title and (
                            "مركز الدعم والتذاكر" in item.title
                            or "مركز التذاكر" in item.title
                            or "REX SUPPORT" in item.title
                        )
                        for item in candidate.embeds
                    ):
                        panel_message = candidate
                        break
            except (discord.Forbidden, discord.HTTPException):
                self.bot.logger.warning(
                    "Could not scan the old REX ticket panel in guild %s",
                    guild.id,
                )

        try:
            if panel_message is not None:
                current_embed = panel_message.embeds[0] if panel_message.embeds else None
                needs_update = (
                    current_embed is None
                    or current_embed.title != embed.title
                    or current_embed.description != embed.description
                    or current_embed.footer.text != embed.footer.text
                )
                if needs_update:
                    await panel_message.edit(
                        content=None,
                        embed=embed,
                        view=TicketPanelView(self.bot),
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                else:
                    self.bot.logger.info(
                        "REX ticket panel already current guild=%s channel=%s message=%s",
                        guild.id, panel_channel.id, panel_message.id,
                    )
            else:
                panel_message = await panel_channel.send(
                    embed=embed,
                    view=TicketPanelView(self.bot),
                    allowed_mentions=discord.AllowedMentions.none(),
                )
        except (discord.Forbidden, discord.HTTPException):
            self.bot.logger.exception(
                "Could not publish REX ticket panel in guild %s channel %s",
                guild.id, panel_channel.id,
            )
            return False

        rex_config["ticket_panel_channel_id"] = panel_channel.id
        rex_config["ticket_panel_message_id"] = panel_message.id
        await self.bot.db.set_setting(guild.id, "rex_setup_config", rex_config)
        self.bot.logger.info(
            "REX public ticket panel ready guild=%s channel=%s message=%s",
            guild.id, panel_channel.id, panel_message.id,
        )
        return True

'''
insert_anchor = "    async def cog_load(self):\n"
listeners = r'''
    @commands.Cog.listener("on_ready")
    async def _rex_ticket_panel_ready_listener(self):
        for guild in list(self.bot.guilds):
            try:
                config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
                if not isinstance(config, dict):
                    config = {}
                hub = await self.bot.db.get_setting(guild.id, "minecraft_hub_config", {})
                if not isinstance(hub, dict):
                    hub = {}
                self.bot.logger.info(
                    "REX ticket panel scan guild=%s name=%r rex_config=%s hub_enabled=%s categories=%r",
                    guild.id,
                    guild.name,
                    bool(config),
                    bool(hub.get("enabled")),
                    [category.name for category in guild.categories],
                )
                # Scan every connected guild: older REX setups may have their
                # category but no rex_setup_config entry yet.
                await self._ensure_rex_public_ticket_panel(guild, config)
            except Exception:
                self.bot.logger.exception(
                    "Could not auto-create the REX ticket panel in guild %s",
                    guild.id,
                )

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild):
        try:
            config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
            if not isinstance(config, dict):
                config = {}
            await self._ensure_rex_public_ticket_panel(guild, config)
        except Exception:
            self.bot.logger.exception(
                "Could not create the REX ticket panel after joining guild %s",
                guild.id,
            )

'''
if "_rex_ticket_panel_ready_listener" not in source:
    if source.count(insert_anchor) != 1:
        raise RuntimeError("Could not find unique GameCommunityCog cog_load method")
    source = source.replace(
        insert_anchor,
        method + listeners + insert_anchor,
        1,
    )

path.write_text(source, encoding="utf-8")
print("Added automatic visible REX ticket entry channel and persistent public panel without images.")

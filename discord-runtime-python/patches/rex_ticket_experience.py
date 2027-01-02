from pathlib import Path
import re

path = Path("/app/aqaar/cogs/game_community.py")
source = path.read_text(encoding="utf-8")

start = source.find("TICKET_REASONS = [")
end = source.find("REX_JOIN_QUESTIONS = [", start)
if start < 0 or end < 0:
    raise RuntimeError("REX ticket section markers were not found")

ticket_block = r'''
TICKET_REASONS = [
    discord.SelectOption(label="بلاغ على لاعب", value="player_report", emoji="🚨", description="غش أو تخريب أو إساءة"),
    discord.SelectOption(label="مشكلة تقنية", value="technical", emoji="🧰", description="مشكلة دخول أو خلل"),
    discord.SelectOption(label="اعتراض على حظر", value="ban_appeal", emoji="⚖️", description="طلب مراجعة عقوبة"),
    discord.SelectOption(label="طلب مساعدة", value="help", emoji="🛟", description="مساعدة في السيرفر"),
    discord.SelectOption(label="اقتراح أو شكوى", value="suggestion", emoji="💡", description="تطوير أو شكوى"),
    discord.SelectOption(label="سبب آخر", value="other", emoji="📝", description="موضوع آخر"),
]


def _rex_ticket_staff_roles(guild: discord.Guild, config: dict):
    config = config if isinstance(config, dict) else {}
    configured_ids = set()
    for key in (
        "owner_role_id", "server_owner_role_id", "admin_role_id",
        "moderator_role_id", "mod_role_id", "support_role_id",
        "staff_role_id", "management_role_id",
    ):
        try:
            value = int(config.get(key, 0) or 0)
        except (TypeError, ValueError):
            value = 0
        if value:
            configured_ids.add(value)

    staff_words = (
        "owner", "مالك", "المالك", "admin", "administrator",
        "إدارة", "ادارة", "مدير", "مشرف", "moderator", "mod",
        "support", "دعم", "staff",
    )
    roles = []
    for role in guild.roles:
        if role == guild.default_role or role.is_bot_managed():
            continue
        name = role.name.casefold()
        perms = role.permissions
        privileged = any((
            perms.administrator, perms.manage_guild, perms.manage_channels,
            perms.manage_messages, perms.moderate_members,
        ))
        named_staff = any(word in name for word in staff_words)
        if role.id in configured_ids or privileged or named_staff:
            roles.append(role)

    owner = guild.get_member(guild.owner_id)
    members = []
    if owner is not None and not owner.bot:
        members.append(owner)
    for member in guild.members:
        if member.bot or member.id == guild.owner_id or member in members:
            continue
        perms = member.guild_permissions
        privileged = any((
            perms.administrator, perms.manage_guild, perms.manage_channels,
            perms.manage_messages, perms.moderate_members,
        ))
        has_staff_role = any(role in roles for role in member.roles)
        if privileged or has_staff_role:
            members.append(member)

    return roles[:12], members[:25]


def _rex_ticket_member_is_staff(member: discord.Member, config: dict | None = None) -> bool:
    if member.id == member.guild.owner_id:
        return True
    perms = member.guild_permissions
    if any((
        perms.administrator, perms.manage_guild, perms.manage_channels,
        perms.manage_messages, perms.moderate_members,
    )):
        return True
    roles, _ = _rex_ticket_staff_roles(member.guild, config or {})
    role_ids = {role.id for role in roles}
    return any(role.id in role_ids for role in member.roles)


def _rex_ticket_number(channel: discord.TextChannel) -> int:
    topic = str(channel.topic or "")
    match = re.search(r"number=(\d+)", topic)
    if match:
        return int(match.group(1))
    match = re.search(r"ticket-(\d+)", channel.name)
    return int(match.group(1)) if match else channel.id


class TicketPanelView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot
        self.add_item(TicketReasonSelect(bot))


class TicketReasonSelect(discord.ui.Select):
    def __init__(self, bot):
        super().__init__(
            placeholder="🎫 اختر نوع الطلب أو المشكلة...",
            min_values=1,
            max_values=1,
            options=TICKET_REASONS,
            custom_id="rex:ticket:reason",
        )
        self.bot = bot

    async def callback(self, interaction: discord.Interaction):
        if interaction.guild is None:
            await interaction.response.send_message(
                "افتح التذكرة من داخل سيرفر REX.", ephemeral=True
            )
            return
        await interaction.response.send_modal(
            RexTicketDetailsModal(self.bot, self.values[0])
        )


class RexTicketDetailsModal(discord.ui.Modal):
    def __init__(self, bot, reason: str):
        super().__init__(title="بيانات تذكرة الدعم", timeout=300)
        self.bot = bot
        self.reason = reason
        self.contact = discord.ui.TextInput(
            label="البريد الإلكتروني أو اسمك داخل اللعبة",
            placeholder="example@email.com أو اسمك في Minecraft",
            required=True,
            max_length=120,
        )
        self.problem = discord.ui.TextInput(
            label="وش المشكلة؟",
            placeholder="اشرح المشكلة ومتى بدأت، وأضف أي تفاصيل تساعد فريق الدعم...",
            style=discord.TextStyle.paragraph,
            required=True,
            max_length=1500,
        )
        self.add_item(self.contact)
        self.add_item(self.problem)

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None or not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message(
                "هذا النموذج يعمل داخل السيرفر فقط.", ephemeral=True
            )
            return

        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        config = dict(config) if isinstance(config, dict) else {}
        category_id = int(config.get("ticket_category_id", 0) or 0)
        category = guild.get_channel(category_id) if category_id else None

        if not isinstance(category, discord.CategoryChannel):
            category = next(
                (
                    item for item in guild.categories
                    if any(word in item.name.casefold() for word in ("تذاكر", "دعم", "ticket", "support"))
                ),
                None,
            )
        if not isinstance(category, discord.CategoryChannel):
            bot_member = guild.me
            if bot_member is None or not bot_member.guild_permissions.manage_channels:
                await interaction.response.send_message(
                    "قسم التذاكر غير جاهز، ويحتاج البوت صلاحية Manage Channels لإنشائه.",
                    ephemeral=True,
                )
                return
            try:
                category = await guild.create_category(
                    "🎫・مركز-الدعم",
                    overwrites={
                        guild.default_role: discord.PermissionOverwrite(view_channel=False)
                    },
                    reason="إنشاء قسم تذاكر REX تلقائياً",
                )
                config["ticket_category_id"] = category.id
                await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
            except (discord.Forbidden, discord.HTTPException):
                self.bot.logger.exception(
                    "Could not create REX ticket category in guild %s", guild.id
                )
                await interaction.response.send_message(
                    "تعذر تجهيز قسم التذاكر. تأكد من صلاحية Manage Channels.", ephemeral=True
                )
                return

        existing = next(
            (
                channel for channel in guild.text_channels
                if str(channel.topic or "").startswith(f"rex-ticket:{interaction.user.id}:")
            ),
            None,
        )
        if existing is not None:
            # Repair a legacy ticket whose private-room overwrite was not saved correctly.
            try:
                # Reveal the parent category to this member as well; the child
                # ticket channels remain private because each has its own deny.
                await category.set_permissions(
                    interaction.user,
                    view_channel=True,
                    read_message_history=True,
                    reason="إظهار قسم التذاكر لصاحب التذكرة",
                )
                await existing.set_permissions(
                    interaction.user,
                    view_channel=True,
                    send_messages=True,
                    read_message_history=True,
                    attach_files=True,
                    embed_links=True,
                    reason="إصلاح صلاحية صاحب التذكرة لرؤية غرفته",
                )
            except (discord.Forbidden, discord.HTTPException):
                self.bot.logger.exception(
                    "Could not repair ticket visibility for user %s channel %s",
                    interaction.user.id, existing.id,
                )
            if existing.permissions_for(interaction.user).view_channel:
                await interaction.response.send_message(
                    f"عندك تذكرة مفتوحة بالفعل: {existing.mention}\n"
                    "تم التأكد من صلاحية ظهور الروم لك.",
                    ephemeral=True,
                )
                return
            self.bot.logger.warning(
                "Existing REX ticket remains invisible to its owner; creating a replacement "
                "guild=%s user=%s channel=%s",
                guild.id, interaction.user.id, existing.id,
            )

        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            previous_number = int(
                await self.bot.db.get_setting(guild.id, "rex_ticket_sequence", 0) or 0
            )
        except (TypeError, ValueError):
            previous_number = 0
        current_numbers = []
        for ticket_channel in category.text_channels:
            if not str(ticket_channel.topic or "").startswith("rex-ticket:"):
                continue
            number_match = re.search(r"number=(\\d+)", str(ticket_channel.topic or ""))
            if number_match is None:
                number_match = re.search(r"ticket-(\\d+)", ticket_channel.name)
            if number_match is not None:
                current_numbers.append(int(number_match.group(1)))
        ticket_number = max([previous_number, *current_numbers], default=0) + 1
        await self.bot.db.set_setting(guild.id, "rex_ticket_sequence", ticket_number)

        roles, staff_members = _rex_ticket_staff_roles(guild, config)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                attach_files=True, embed_links=True,
            ),
        }
        for role in roles:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                attach_files=True, embed_links=True,
            )
        for member in staff_members:
            overwrites[member] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                attach_files=True, embed_links=True,
            )
        bot_member = guild.me
        if bot_member is not None:
            overwrites[bot_member] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                manage_channels=True, manage_messages=True, attach_files=True,
                embed_links=True,
            )

        labels = {option.value: option.label for option in TICKET_REASONS}
        slug = re.sub(r"[^a-z0-9-]+", "-", interaction.user.name.casefold()).strip("-")
        slug = slug[:22] or f"user-{interaction.user.id % 10000:04d}"
        number_text = f"{ticket_number:04d}"
        channel_name = f"ticket-{number_text}-{slug}"[:95]
        topic = f"rex-ticket:{interaction.user.id}:{self.reason}:number={number_text}"

        try:
            channel = await guild.create_text_channel(
                channel_name,
                category=category,
                topic=topic,
                overwrites=overwrites,
                reason=f"REX support ticket #{number_text} opened by {interaction.user}",
            )
            # Apply the opener's overwrite again after creation. This also repairs
            # category inheritance edge cases and makes visibility independent of cache.
            await category.set_permissions(
                interaction.user,
                view_channel=True,
                read_message_history=True,
                reason="إظهار قسم التذاكر لصاحب التذكرة",
            )
            await channel.set_permissions(
                interaction.user,
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                attach_files=True,
                embed_links=True,
                reason="منح صاحب التذكرة صلاحية رؤية الروم",
            )
            for staff_role in roles:
                await category.set_permissions(
                    staff_role,
                    view_channel=True,
                    read_message_history=True,
                    reason="إظهار قسم التذاكر لفريق الدعم",
                )
            for staff_member in staff_members:
                await category.set_permissions(
                    staff_member,
                    view_channel=True,
                    read_message_history=True,
                    reason="إظهار قسم التذاكر لمشرفي الدعم",
                )
            opener_can_view = channel.permissions_for(interaction.user).view_channel
            if not opener_can_view:
                self.bot.logger.error(
                    "REX ticket created but opener cannot view it guild=%s user=%s channel=%s",
                    guild.id, interaction.user.id, channel.id,
                )
                await channel.delete(reason="Rollback invisible REX ticket")
                await interaction.followup.send(
                    "أنشأت التذكرة لكن Discord لم يمنح حسابك صلاحية رؤية الروم. "
                    "أبلغ الإدارة بفحص صلاحيات البوت والقسم.",
                    ephemeral=True,
                )
                return
            self.bot.logger.info(
                "REX ticket visibility confirmed guild=%s user=%s channel=%s ticket=%s",
                guild.id, interaction.user.id, channel.id, number_text,
            )
            staff_role_mentions = [role.mention for role in roles]
            staff_user_mentions = [
                member.mention for member in staff_members
                if member.id != interaction.user.id
            ]
            owner_mention = f"<@{guild.owner_id}>"
            if guild.owner_id != interaction.user.id and owner_mention not in staff_user_mentions:
                staff_user_mentions.insert(0, owner_mention)
            ping_text = " ".join(staff_role_mentions + staff_user_mentions)
            if not ping_text:
                ping_text = owner_mention

            embed = discord.Embed(
                title=f"✦ تذكرة دعم REX • #{number_text}",
                description=(
                    f"مرحباً {interaction.user.mention}، وصل طلبك إلى فريق الدعم.\n"
                    "هذه غرفة خاصة لمتابعة المشكلة حتى يتم حلّها."
                ),
                colour=discord.Colour(0x8B5CF6),
                timestamp=discord.utils.utcnow(),
            )
            embed.set_author(
                name=f"{interaction.user.display_name} • طلب دعم جديد",
                icon_url=interaction.user.display_avatar.url,
            )
            embed.add_field(name="🎫 رقم التذكرة", value=f"REX-{number_text}", inline=True)
            embed.add_field(name="🔢 رقم الروم", value=f"#{number_text}", inline=True)
            embed.add_field(
                name="📍 غرفة التذكرة",
                value=f"{channel.mention}\n{channel.name}",
                inline=False,
            )
            embed.add_field(
                name="👤 صاحب التذكرة",
                value=f"{interaction.user.mention}\n{interaction.user}",
                inline=True,
            )
            embed.add_field(
                name="📧 البريد أو اسم اللعبة",
                value=str(self.contact.value).strip()[:120],
                inline=True,
            )
            embed.add_field(name="🗂️ نوع الطلب", value=labels.get(self.reason, "سبب آخر"), inline=False)
            embed.add_field(
                name="📝 وصف المشكلة",
                value=str(self.problem.value).strip()[:1500],
                inline=False,
            )
            embed.set_thumbnail(url=interaction.user.display_avatar.url)
            embed.set_footer(text=f"REX SUPPORT • PRIVATE CASE • REX-{number_text}")

            await channel.send(
                content=(
                    f"🔔 {ping_text}\n"
                    f"وصلت تذكرة جديدة من {interaction.user.mention} • "
                    f"الروم #{number_text} • التذكرة REX-{number_text}"
                ),
                embed=embed,
                view=TicketCloseView(self.bot),
                allowed_mentions=discord.AllowedMentions(
                    users=[interaction.user, discord.Object(id=guild.owner_id), *staff_members],
                    roles=roles,
                    everyone=False,
                ),
            )
            await interaction.followup.send(
                f"✅ تم فتح تذكرتك بنجاح!\n"
                f"رقم التذكرة: REX-{number_text}\n"
                f"رقم الروم: #{number_text}\n"
                f"الروم: {channel.mention}",
                ephemeral=True,
            )
        except discord.Forbidden:
            await interaction.followup.send(
                "البوت يحتاج صلاحية Manage Channels ورؤية قسم التذاكر.", ephemeral=True
            )
        except discord.HTTPException as exc:
            self.bot.logger.exception(
                "REX ticket creation failed for guild %s user %s",
                guild.id, interaction.user.id,
            )
            await interaction.followup.send(
                f"تعذر إنشاء التذكرة: {str(exc)[:220]}", ephemeral=True
            )


class TicketCloseView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(
        label="استدعاء الدعم",
        style=discord.ButtonStyle.primary,
        emoji="🔔",
        custom_id="rex:ticket:call_support",
        row=0,
    )
    async def call_support(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel = interaction.channel
        if not isinstance(channel, discord.TextChannel):
            await interaction.response.send_message("هذا الزر داخل التذكرة فقط.", ephemeral=True)
            return
        topic = str(channel.topic or "")
        if not topic.startswith("rex-ticket:"):
            await interaction.response.send_message("هذه ليست تذكرة REX.", ephemeral=True)
            return
        try:
            owner_id = int(topic.split(":")[1])
        except (ValueError, IndexError):
            owner_id = 0
        if interaction.user.id != owner_id:
            await interaction.response.send_message(
                "زر استدعاء الدعم مخصص للشخص الذي فتح هذه التذكرة.", ephemeral=True
            )
            return

        config = await self.bot.db.get_setting(interaction.guild_id, "rex_setup_config", {})
        config = config if isinstance(config, dict) else {}
        calls = await self.bot.db.get_setting(interaction.guild_id, "rex_ticket_support_calls", {})
        calls = dict(calls) if isinstance(calls, dict) else {}
        now = int(time.time())
        last_call = int(calls.get(str(channel.id), 0) or 0)
        if now - last_call < 90:
            await interaction.response.send_message(
                f"تم استدعاء الدعم قبل قليل. انتظر {90 - (now - last_call)} ثانية قبل إعادة الاستدعاء.",
                ephemeral=True,
            )
            return

        calls[str(channel.id)] = now
        if len(calls) > 300:
            calls = dict(list(calls.items())[-250:])
        await self.bot.db.set_setting(interaction.guild_id, "rex_ticket_support_calls", calls)

        roles, staff_members = _rex_ticket_staff_roles(interaction.guild, config)
        staff_user_mentions = [
            member.mention for member in staff_members if member.id != owner_id
        ]
        owner_mention = f"<@{interaction.guild.owner_id}>"
        if interaction.guild.owner_id != owner_id and owner_mention not in staff_user_mentions:
            staff_user_mentions.insert(0, owner_mention)
        mentions = " ".join([role.mention for role in roles] + staff_user_mentions)
        if not mentions:
            mentions = owner_mention
        number_text = f"{_rex_ticket_number(channel):04d}"
        embed = discord.Embed(
            title="🔔 تم استدعاء فريق الدعم",
            description=(
                f"صاحب التذكرة {interaction.user.mention} يطلب حضور أحد المشرفين الآن.\n"
                f"التذكرة: REX-{number_text} • الروم: {channel.mention}"
            ),
            colour=discord.Colour(0xD4A64A),
            timestamp=discord.utils.utcnow(),
        )
        await channel.send(
            content=f"🚨 {mentions}",
            embed=embed,
            allowed_mentions=discord.AllowedMentions(
                users=[discord.Object(id=interaction.guild.owner_id), *staff_members],
                roles=roles,
                everyone=False,
            ),
        )
        await interaction.response.send_message(
            "✅ تم استدعاء مالك السيرفر والإدارة والمشرفين الموجودين في فريق الدعم.",
            ephemeral=True,
        )

    @discord.ui.button(
        label="إغلاق التذكرة",
        style=discord.ButtonStyle.danger,
        emoji="🗄️",
        custom_id="rex:ticket:close",
        row=0,
    )
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel = interaction.channel
        guild = interaction.guild
        if (
            guild is None
            or not isinstance(channel, discord.TextChannel)
            or not str(channel.topic or "").startswith("rex-ticket:")
        ):
            await interaction.response.send_message(
                "هذه ليست تذكرة مفتوحة من نظام REX.", ephemeral=True
            )
            return

        try:
            owner_id = int(channel.topic.split(":")[1])
        except (ValueError, IndexError):
            owner_id = 0
        if not owner_id:
            await interaction.response.send_message(
                "بيانات صاحب التذكرة غير صالحة.", ephemeral=True
            )
            return

        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        config = config if isinstance(config, dict) else {}
        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        is_staff = bool(member and _rex_ticket_member_is_staff(member, config))
        if interaction.user.id != owner_id and not is_staff:
            await interaction.response.send_message(
                "إغلاق التذكرة متاح لصاحبها أو لمالك السيرفر والإدارة والمشرفين فقط.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        number_text = f"{_rex_ticket_number(channel):04d}"
        transcript_lines = []
        try:
            async for item in channel.history(limit=500, oldest_first=True):
                timestamp = item.created_at.strftime("%Y-%m-%d %H:%M:%S UTC")
                body = (item.content or "").replace("\n", " ")[:1500]
                attachments = " ".join(att.url for att in item.attachments)
                transcript_lines.append(
                    f"[{timestamp}] {item.author}: {body}"
                    + (f" | مرفقات: {attachments}" if attachments else "")
                )
        except discord.HTTPException:
            self.bot.logger.exception("Could not read REX ticket transcript for %s", channel.id)

        transcript_bytes = (
            "\n".join(transcript_lines) or "لا توجد رسائل نصية في التذكرة."
        ).encode("utf-8")
        log_id = int(config.get("mod_log_channel_id", 0) or 0)
        log_channel = guild.get_channel(log_id) if log_id else None
        if not isinstance(log_channel, discord.TextChannel):
            log_channel = next(
                (
                    item for item in guild.text_channels
                    if any(word in item.name.casefold() for word in ("سجل-الإدارة", "سجل-الادارة", "mod-log", "ticket-log"))
                ),
                None,
            )

        if isinstance(log_channel, discord.TextChannel):
            log_embed = discord.Embed(
                title=f"📁 إغلاق تذكرة REX-{number_text}",
                description=(
                    f"صاحب التذكرة: <@{owner_id}>\n"
                    f"الروم: {channel.name} ({channel.id})\n"
                    f"أغلقها: {interaction.user.mention}"
                ),
                colour=discord.Colour(0x64748B),
                timestamp=discord.utils.utcnow(),
            )
            try:
                await log_channel.send(
                    embed=log_embed,
                    file=discord.File(
                        io.BytesIO(transcript_bytes),
                        filename=f"rex-ticket-{number_text}-transcript.txt",
                    ),
                    allowed_mentions=discord.AllowedMentions.none(),
                )
            except (discord.Forbidden, discord.HTTPException):
                self.bot.logger.exception(
                    "Could not archive REX ticket %s transcript", channel.id
                )


        try:
            await channel.delete(
                reason=f"REX ticket #{number_text} closed by {interaction.user}"
            )
        except (discord.Forbidden, discord.HTTPException) as exc:
            await interaction.followup.send(
                f"تعذر حذف روم التذكرة: {str(exc)[:180]}", ephemeral=True
            )
            return

        owner = guild.get_member(owner_id)
        if owner is None:
            try:
                owner = await guild.fetch_member(owner_id)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                owner = None
        dm_sent = False
        if owner is not None:
            rating_embed = discord.Embed(
                title="✦ تم إغلاق تذكرتك في REX",
                description=(
                    f"أهلاً {owner.mention}، تم إغلاق التذكرة REX-{number_text}.\n"
                    "نحتاج رأيك في تجربة الدعم. اختر تقييمك من النجمتين إلى خمس نجوم:"
                ),
                colour=discord.Colour(0xD4A64A),
                timestamp=discord.utils.utcnow(),
            )
            rating_embed.add_field(
                name="رقم التذكرة",
                value=f"REX-{number_text}",
                inline=True,
            )
            rating_embed.add_field(
                name="السيرفر",
                value=guild.name[:100],
                inline=True,
            )
            rating_embed.set_footer(
                text=f"REX_TICKET_RATING|{guild.id}|{number_text}|{owner_id}|{channel.id}"
            )
            try:
                await owner.send(
                    embed=rating_embed,
                    file=discord.File(
                        io.BytesIO(transcript_bytes),
                        filename=f"rex-ticket-{number_text}-transcript.txt",
                    ),
                    view=RexTicketRatingView(self.bot),
                )
                dm_sent = True
            except (discord.Forbidden, discord.HTTPException):
                self.bot.logger.info(
                    "REX ticket rating DM unavailable for user %s", owner_id
                )

        message = (
            f"✅ تم إغلاق التذكرة REX-{number_text} وحفظ نسخة المحادثة."
            + (" أرسلت للعضو رسالة تقييم في الخاص." if dm_sent else " لم أتمكن من إرسال التقييم في الخاص.")
        )
        await interaction.followup.send(message, ephemeral=True)


class RexTicketRatingView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    async def _submit_rating(self, interaction: discord.Interaction, score: int):
        if not interaction.message or not interaction.message.embeds:
            await interaction.response.send_message("تعذر قراءة بيانات التقييم.", ephemeral=True)
            return
        footer = str(interaction.message.embeds[0].footer.text or "")
        parts = footer.split("|")
        if len(parts) != 5 or parts[0] != "REX_TICKET_RATING":
            await interaction.response.send_message("رابط التقييم غير صالح.", ephemeral=True)
            return
        try:
            guild_id, ticket_number, owner_id, channel_id = (
                int(parts[1]), parts[2], int(parts[3]), int(parts[4])
            )
        except (TypeError, ValueError):
            await interaction.response.send_message("بيانات التقييم غير صالحة.", ephemeral=True)
            return
        if interaction.user.id != owner_id:
            await interaction.response.send_message(
                "هذا التقييم مخصص لصاحب التذكرة فقط.", ephemeral=True
            )
            return

        ratings = await self.bot.db.get_setting(guild_id, "rex_ticket_ratings", [])
        ratings = list(ratings) if isinstance(ratings, list) else []
        ratings.append({
            "ticket_id": ticket_number,
            "channel_id": channel_id,
            "user_id": owner_id,
            "rating": score,
            "created_at": discord.utils.utcnow().isoformat(),
        })
        await self.bot.db.set_setting(guild_id, "rex_ticket_ratings", ratings[-300:])

        guild = self.bot.get_guild(guild_id)
        if guild is not None:
            config = await self.bot.db.get_setting(guild_id, "rex_setup_config", {})
            config = config if isinstance(config, dict) else {}
            log_id = int(config.get("mod_log_channel_id", 0) or 0)
            log_channel = guild.get_channel(log_id) if log_id else None
            if isinstance(log_channel, discord.TextChannel):
                log_embed = discord.Embed(
                    title="⭐ تقييم تجربة دعم REX",
                    description=(
                        f"العضو: <@{owner_id}>\n"
                        f"التذكرة: REX-{ticket_number}\n"
                        f"التقييم: {'⭐' * score} ({score}/5)"
                    ),
                    colour=discord.Colour(0xD4A64A),
                    timestamp=discord.utils.utcnow(),
                )
                try:
                    await log_channel.send(
                        embed=log_embed,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                except (discord.Forbidden, discord.HTTPException):
                    self.bot.logger.exception("Could not publish REX ticket rating")

        thank_you = discord.Embed(
            title="شكراً لتقييمك",
            description=f"تم تسجيل تقييمك لتذكرة REX-{ticket_number}: {'⭐' * score} ({score}/5).",
            colour=discord.Colour(0x22A06B),
        )
        await interaction.response.edit_message(embed=thank_you, view=None)

    @discord.ui.button(
        label="نجمتان",
        emoji="⭐",
        style=discord.ButtonStyle.secondary,
        custom_id="rex:ticket:rating:2",
    )
    async def rate_2(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._submit_rating(interaction, 2)

    @discord.ui.button(
        label="3 نجوم",
        emoji="⭐",
        style=discord.ButtonStyle.secondary,
        custom_id="rex:ticket:rating:3",
    )
    async def rate_3(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._submit_rating(interaction, 3)

    @discord.ui.button(
        label="4 نجوم",
        emoji="⭐",
        style=discord.ButtonStyle.primary,
        custom_id="rex:ticket:rating:4",
    )
    async def rate_4(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._submit_rating(interaction, 4)

    @discord.ui.button(
        label="5 نجوم",
        emoji="⭐",
        style=discord.ButtonStyle.success,
        custom_id="rex:ticket:rating:5",
    )
    async def rate_5(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._submit_rating(interaction, 5)


'''
source = source[:start] + ticket_block + "\n\n" + source[end:]

cog_view_anchor = "        self.bot.add_view(TicketCloseView(self.bot))\n"
if "self.bot.add_view(RexTicketRatingView(self.bot))" not in source:
    if source.count(cog_view_anchor) != 1:
        raise RuntimeError("Could not register the persistent REX ticket rating view")
    source = source.replace(
        cog_view_anchor,
        cog_view_anchor + "        self.bot.add_view(RexTicketRatingView(self.bot))\n",
        1,
    )

old_panel = '''        ticket_embed = discord.Embed(
            title="🎫 REX | مركز التذاكر",
            description=("اختر سبب فتح التذكرة من القائمة.\\n"
                         "🚨 بلاغ لاعب  •  🧰 مشكلة تقنية  •  ⚖️ اعتراض على حظر\\n"
                         "🛟 مساعدة  •  💡 اقتراح أو شكوى  •  📝 سبب آخر"),
            colour=discord.Colour(0x7652D6)
        )
'''
new_panel = '''        ticket_embed = discord.Embed(
            title="✦ REX | مركز الدعم والتذاكر",
            description=(
                "مرحباً بك في مركز الدعم الرسمي.\\n"
                "اختر نوع الطلب، ثم أدخل بريدك الإلكتروني أو اسمك داخل اللعبة واشرح المشكلة.\\n\\n"
                "🔒 كل تذكرة تُفتح في غرفة خاصة لا يراها إلا صاحبها وفريق الدعم."
            ),
            colour=discord.Colour(0x8B5CF6),
            timestamp=discord.utils.utcnow(),
        )
        ticket_embed.add_field(
            name="01 • اختر نوع الطلب",
            value="🚨 بلاغ لاعب  •  🧰 مشكلة تقنية  •  ⚖️ اعتراض على حظر",
            inline=False,
        )
        ticket_embed.add_field(
            name="02 • اكتب بياناتك",
            value="📧 البريد الإلكتروني أو اسم اللعبة\\n📝 وصف المشكلة بالتفصيل",
            inline=False,
        )
        ticket_embed.add_field(
            name="03 • تابع طلبك",
            value="سيتم تنبيه مالك السيرفر والإدارة والمشرفين تلقائياً عند فتح التذكرة.",
            inline=False,
        )
        ticket_embed.set_footer(text="REX SUPPORT • PRIVATE • PREMIUM SERVICE")
'''
if old_panel in source:
    source = source.replace(old_panel, new_panel, 1)
else:
    source = source.replace(
        'title="🎫 REX | مركز التذاكر"',
        'title="✦ REX | مركز الدعم والتذاكر"',
        1,
    )
source = source.replace(
    'footer="REX SUPPORT • CHOOSE A REASON"',
    'footer="REX SUPPORT • PREMIUM SUPPORT EXPERIENCE"',
    1,
)

path_views = Path("/app/aqaar/views.py")
if path_views.exists():
    views_source = path_views.read_text(encoding="utf-8")
    views_source = views_source.replace(
        "for score in range(1, 6):",
        "for score in range(2, 6):",
    )
    path_views.write_text(views_source, encoding="utf-8")

# Give the live TOPCRAFT/REX support panel a premium REX presentation.
premium_image_anchor = '            ticket_embed.set_image(url="attachment://topcraft-ticket.png")\n'
premium_panel_block = '''            # REX PREMIUM TICKET PANEL
            ticket_embed.title = "✦ REX | مركز الدعم والتذاكر"
            ticket_embed.description = (
                "مرحباً بك في مركز الدعم الرسمي.\\n"
                "اختر نوع الطلب، ثم أدخل بريدك الإلكتروني أو اسمك داخل اللعبة واشرح المشكلة.\\n\\n"
                "🔒 كل تذكرة خاصة بصاحبها وفريق الدعم فقط."
            )
            ticket_embed.colour = discord.Colour(0x8B5CF6)
            ticket_embed.timestamp = discord.utils.utcnow()
            ticket_embed.add_field(
                name="01 • نوع الطلب",
                value="🚨 بلاغ لاعب  •  🧰 مشكلة تقنية  •  ⚖️ اعتراض على حظر",
                inline=False,
            )
            ticket_embed.add_field(
                name="02 • بياناتك",
                value="📧 البريد الإلكتروني أو اسم اللعبة\\n📝 وصف المشكلة بالتفصيل",
                inline=False,
            )
            ticket_embed.add_field(
                name="03 • متابعة الدعم",
                value="يتم تنبيه مالك السيرفر والإدارة والمشرفين عند فتح التذكرة.",
                inline=False,
            )
            ticket_embed.set_footer(
                text="REX SUPPORT • PREMIUM PRIVATE CASE MANAGEMENT"
            )
'''
if "REX PREMIUM TICKET PANEL" not in source:
    if premium_image_anchor in source:
        source = source.replace(
            premium_image_anchor,
            premium_panel_block + premium_image_anchor,
            1,
        )
    elif 'ticket_embed.set_image(url="attachment://rex-ticket-panel.gif")' in source:
        premium_image_anchor = '        ticket_embed.set_image(url="attachment://rex-ticket-panel.gif")\n'
        source = source.replace(
            premium_image_anchor,
            premium_panel_block.replace("            ", "        ") + premium_image_anchor,
            1,
        )

path.write_text(source, encoding="utf-8")
print("REX enhanced ticket flow, staff alerts, support-call button, private ratings (2-5), and premium embeds applied.")

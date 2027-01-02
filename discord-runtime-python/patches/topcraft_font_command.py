from pathlib import Path

path = Path("/app/aqaar/cogs/game_community.py")
source = path.read_text(encoding="utf-8")

if "async def font_channels_command" not in source:
    anchor = '''    @app_commands.command(
        name="minecraft-setup",
'''
    if source.count(anchor) != 1:
        raise RuntimeError("Could not find the Minecraft setup command insertion point")

    command = '''    @app_commands.command(
        name="font-channels",
        description="تحويل أسماء الرومات إلى نفس الخط المزخرف في الصور فقط",
    )
    @app_commands.guild_only()
    async def font_channels_command(self, interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                "هذا الأمر يعمل داخل السيرفر فقط.",
                ephemeral=True,
            )
            return
        if interaction.user.id != guild.owner_id:
            await interaction.response.send_message(
                "تحويل خط الرومات متاح لمالك السيرفر الأصلي فقط.",
                ephemeral=True,
            )
            return
        bot_member = guild.me
        if bot_member is None or not bot_member.guild_permissions.manage_channels:
            await interaction.response.send_message(
                "امنح البوت صلاحية Manage Channels ثم أعد المحاولة.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        changed = 0
        unchanged = 0
        conflicts = []
        failures = []

        # Deliberately exclude categories. Only channel names are edited.
        channels = [
            channel for channel in guild.channels
            if not isinstance(channel, discord.CategoryChannel)
        ]
        existing_names = {
            channel.name.casefold(): channel.id
            for channel in channels
        }

        for channel in channels:
            old_name = channel.name
            new_name = _topcraft_style_channel_name(old_name)
            if new_name == old_name:
                unchanged += 1
                continue
            if len(new_name) > 100:
                failures.append(f"#{old_name}: الاسم أطول من الحد المسموح")
                continue

            collision_id = existing_names.get(new_name.casefold())
            if collision_id is not None and collision_id != channel.id:
                conflicts.append(f"#{old_name} → #{new_name}")
                continue

            try:
                await channel.edit(
                    name=new_name,
                    reason="تطبيق خط TOP_CRAFT على أسماء الرومات فقط",
                )
                existing_names.pop(old_name.casefold(), None)
                existing_names[new_name.casefold()] = channel.id
                changed += 1
            except (discord.Forbidden, discord.HTTPException) as exc:
                failures.append(f"#{old_name}: {str(exc)[:90]}")

        lines = [
            "✅ **انتهى تحويل خط أسماء الرومات.**",
            f"تم تغيير الأسماء: **{changed}**",
            f"كانت بنفس الخط أو لا تحتوي أحرفاً قابلة للتحويل: **{unchanged}**",
            f"تم تجاوز تعارضات الأسماء: **{len(conflicts)}**",
            f"تعذّر تعديلها: **{len(failures)}**",
            "",
            "لم يتم تعديل الأقسام أو الصلاحيات أو الرسائل أو إعدادات القنوات.",
        ]
        if conflicts:
            lines.extend(["", "**أسماء تم تجاوزها لتجنب التكرار:**", *conflicts[:8]])
        if failures:
            lines.extend(["", "**تعديلات لم تكتمل:**", *failures[:8]])
        await interaction.followup.send("\\n".join(lines), ephemeral=True)

'''
    source = source.replace(anchor, command + anchor, 1)


# Public REX music playback: anyone in the selected server may request a song by URL.
if "async def rex_play_command" not in source:
    method_start = source.index("    async def play_rex_media(")
    method_end = source.index("    async def play_rex_voice_test(", method_start)
    media_method = source[method_start:method_end]
    old_signature = "    async def play_rex_media(self, guild: discord.Guild, url: str) -> str:\n"
    new_signature = (
        "    async def play_rex_media(\n"
        "        self, guild: discord.Guild, url: str,\n"
        "        voice_channel: discord.VoiceChannel | None = None,\n"
        "    ) -> str:\n"
    )
    if old_signature not in media_method:
        raise RuntimeError("Could not update the existing REX media player signature")
    media_method = media_method.replace(old_signature, new_signature, 1)

    old_channel_block = '''        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        channel_id = int(config.get("rex_voice_channel_id", 0) or 0) if isinstance(config, dict) else 0
        voice_channel = guild.get_channel(channel_id) if channel_id else None
        if not isinstance(voice_channel, discord.VoiceChannel):
            raise ValueError("حدد القناة الصوتية أولًا من زر تحديد روم صوتي في لوحة الإدارة.")

        voice_client = await self.connect_rex_voice(guild, voice_channel)
'''
    new_channel_block = '''        if voice_channel is None:
            config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
            channel_id = int(config.get("rex_voice_channel_id", 0) or 0) if isinstance(config, dict) else 0
            voice_channel = guild.get_channel(channel_id) if channel_id else None
            if not isinstance(voice_channel, discord.VoiceChannel):
                raise ValueError("لم يتم تحديد روم صوتي لتشغيل المقطع.")

        voice_client = await self.connect_rex_voice(guild, voice_channel)
'''
    if old_channel_block not in media_method:
        raise RuntimeError("Could not locate REX media player voice channel selection")
    media_method = media_method.replace(old_channel_block, new_channel_block, 1)
    source = source[:method_start] + media_method + source[method_end:]

    music_methods = r'''
    async def _rex_ensure_music_room(
        self, guild: discord.Guild
    ) -> discord.VoiceChannel:
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(config, dict):
            config = {}

        saved_channel_id = int(config.get("rex_music_voice_channel_id", 0) or 0)
        channel = guild.get_channel(saved_channel_id) if saved_channel_id else None
        if isinstance(channel, discord.VoiceChannel):
            bot_member = guild.me
            if bot_member is None:
                raise RuntimeError("تعذر العثور على حساب البوت داخل السيرفر.")
            permissions = channel.permissions_for(bot_member)
            if not (permissions.view_channel and permissions.connect and permissions.speak):
                raise RuntimeError(
                    "روم الأغاني موجود، لكن البوت يحتاج صلاحيات View Channel وConnect وSpeak فيه."
                )
            return channel

        bot_member = guild.me
        if bot_member is None or not bot_member.guild_permissions.manage_channels:
            raise RuntimeError(
                "لإنشاء روم الأغاني تلقائياً، امنح البوت صلاحية Manage Channels."
            )

        category = None
        saved_category_id = int(config.get("rex_music_category_id", 0) or 0)
        if saved_category_id:
            candidate = guild.get_channel(saved_category_id)
            if isinstance(candidate, discord.CategoryChannel):
                category = candidate
        if category is None:
            category = discord.utils.get(
                guild.categories,
                name="🎶・الموسيقى",
            )
        if category is None:
            category = await guild.create_category(
                "🎶・الموسيقى",
                reason="إنشاء قسم الموسيقى الخاص بمساعد REX",
            )

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                view_channel=True,
                connect=True,
            ),
            bot_member: discord.PermissionOverwrite(
                view_channel=True,
                connect=True,
                speak=True,
                manage_channels=True,
            ),
        }
        channel = await guild.create_voice_channel(
            "🎵・الأغاني",
            category=category,
            overwrites=overwrites,
            reason="إنشاء روم الأغاني العام لمساعد REX",
        )
        config["rex_music_category_id"] = category.id
        config["rex_music_voice_channel_id"] = channel.id
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
        self.bot.logger.info(
            "Created REX public music room guild=%s category=%s channel=%s",
            guild.id, category.id, channel.id,
        )
        return channel

    @app_commands.command(
        name="play",
        description="شغّل أغنية أو مقطعاً من رابط في روم الأغاني",
    )
    @app_commands.guild_only()
    @app_commands.describe(url="الصق رابط YouTube أو SoundCloud أو TikTok أو رابط صوت مباشر")
    async def rex_play_command(
        self, interaction: discord.Interaction, url: str
    ):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                "استخدم هذا الأمر داخل سيرفر REX.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            lock = getattr(self, "_rex_public_music_lock", None)
            if lock is None:
                lock = asyncio.Lock()
                self._rex_public_music_lock = lock
            async with lock:
                music_channel = await self._rex_ensure_music_room(guild)
                title = await self.play_rex_media(
                    guild,
                    url.strip(),
                    voice_channel=music_channel,
                )
            await interaction.followup.send(
                f"▶️ بدأ تشغيل **{discord.utils.escape_markdown(title)[:180]}** في {music_channel.mention}.\n"
                "ادخل الروم الصوتي للاستماع. أي طلب تشغيل جديد سيستبدل المقطع الحالي.",
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except (ValueError, RuntimeError, discord.Forbidden, discord.HTTPException) as exc:
            await interaction.followup.send(
                f"تعذر تشغيل الرابط: {str(exc)[:320]}",
                ephemeral=True,
            )
        except Exception as exc:
            self.bot.logger.exception(
                "Public REX music playback failed in guild %s", guild.id
            )
            await interaction.followup.send(
                f"حدث خطأ أثناء تشغيل الرابط: {str(exc)[:240]}",
                ephemeral=True,
            )

'''
    command_anchor = '''    @app_commands.command(
        name="orbs",
'''
    if source.count(command_anchor) != 1:
        raise RuntimeError("Could not find the Orbs command insertion point for public music")
    source = source.replace(command_anchor, music_methods + command_anchor, 1)


# Orbs public update watcher: no personal user token, no self-bot, and no private shop scraping.
if "async def _orbs_shop_watch_loop" not in source:
    orbs_helpers = r'''
def _orbs_watch_set(user_id: int, enabled: bool) -> None:
    connection = _orbs_open_db()
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS orbs_shop_watchers (
                user_id TEXT PRIMARY KEY,
                enabled INTEGER NOT NULL DEFAULT 0,
                fingerprint TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            INSERT INTO orbs_shop_watchers (user_id, enabled, fingerprint, updated_at)
            VALUES (?, ?, '', ?)
            ON CONFLICT(user_id) DO UPDATE SET
                enabled=excluded.enabled,
                updated_at=excluded.updated_at
            """,
            (str(user_id), 1 if enabled else 0, _orbs_now()),
        )
        connection.commit()
    finally:
        connection.close()


def _orbs_watch_list():
    connection = _orbs_open_db()
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS orbs_shop_watchers (
                user_id TEXT PRIMARY KEY,
                enabled INTEGER NOT NULL DEFAULT 0,
                fingerprint TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            )
            """
        )
        connection.commit()
        return connection.execute(
            "SELECT user_id, fingerprint FROM orbs_shop_watchers WHERE enabled=1"
        ).fetchall()
    finally:
        connection.close()


def _orbs_watch_set_fingerprint(user_id: str, fingerprint: str) -> None:
    connection = _orbs_open_db()
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS orbs_shop_watchers (
                user_id TEXT PRIMARY KEY,
                enabled INTEGER NOT NULL DEFAULT 0,
                fingerprint TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "UPDATE orbs_shop_watchers SET fingerprint=?, updated_at=? WHERE user_id=?",
            (fingerprint, _orbs_now(), str(user_id)),
        )
        connection.commit()
    finally:
        connection.close()


'''
    view_anchor = "class OrbsTrackerView(discord.ui.View):"
    if source.count(view_anchor) != 1:
        raise RuntimeError("Could not find the Orbs tracker view.")
    source = source.replace(view_anchor, orbs_helpers + view_anchor, 1)

    orbs_buttons = r'''    @discord.ui.button(
        label="تشغيل تنبيهات تحديثات المتجر",
        style=discord.ButtonStyle.success,
        emoji="🔔",
    )
    async def enable_shop_alerts(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        try:
            await asyncio.to_thread(_orbs_watch_set, self.owner_id, True)
        except Exception:
            await interaction.response.send_message(
                "تعذر تشغيل التنبيهات حالياً.",
                ephemeral=interaction.guild is not None,
            )
            return
        await interaction.response.send_message(
            "🔔 تم تشغيل التنبيهات الخاصة بك. سأفحص صفحات المساعدة العامة للمتجر وOrbs كل ساعة، وأرسل لك رسالة خاصة إذا تغيرت.",
            ephemeral=interaction.guild is not None,
        )

    @discord.ui.button(
        label="إيقاف تنبيهات المتجر",
        style=discord.ButtonStyle.danger,
        emoji="🔕",
    )
    async def disable_shop_alerts(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        try:
            await asyncio.to_thread(_orbs_watch_set, self.owner_id, False)
        except Exception:
            await interaction.response.send_message(
                "تعذر إيقاف التنبيهات حالياً.",
                ephemeral=interaction.guild is not None,
            )
            return
        await interaction.response.send_message(
            "تم إيقاف تنبيهات تحديثات المتجر لهذا الحساب.",
            ephemeral=interaction.guild is not None,
        )

'''
    button_anchor = '    @discord.ui.button(label="إضافة مهمة", style=discord.ButtonStyle.primary, emoji="➕")\n'
    if source.count(button_anchor) != 1:
        raise RuntimeError("Could not find the Orbs add-task button.")
    source = source.replace(button_anchor, orbs_buttons + button_anchor, 1)

    watcher_method = r'''    async def _orbs_fetch_official_shop_fingerprint(self) -> str | None:
        urls = (
            "https://support.discord.com/api/v2/help_center/en-us/articles/17162747936663.json",
            "https://support.discord.com/api/v2/help_center/en-us/articles/30593690165783.json",
        )
        parts = []
        timeout = aiohttp.ClientTimeout(total=25, connect=10)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            for url in urls:
                try:
                    async with session.get(
                        url,
                        headers={"User-Agent": "AqaarRiyadh-Rex/1.0 (public Discord Shop update watcher)"},
                    ) as response:
                        if response.status != 200:
                            continue
                        payload = await response.json(content_type=None)
                    article = payload.get("article", {}) if isinstance(payload, dict) else {}
                    if not isinstance(article, dict):
                        continue
                    body = str(article.get("body", "") or "")
                    updated_at = str(article.get("updated_at", "") or "")
                    title = str(article.get("title", "") or "")
                    if body or updated_at:
                        parts.append(
                            title + "|" + updated_at + "|" +
                            hashlib.sha256(body.encode("utf-8")).hexdigest()
                        )
                except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
                    self.bot.logger.warning(
                        "Could not poll official Discord Orbs help page: %s", url
                    )
        if not parts:
            return None
        return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()

    async def _orbs_shop_watch_loop(self):
        await self.bot.wait_until_ready()
        while not self.bot.is_closed():
            try:
                watchers = await asyncio.to_thread(_orbs_watch_list)
                if watchers:
                    fingerprint = await self._orbs_fetch_official_shop_fingerprint()
                    if fingerprint:
                        for user_id, previous in watchers:
                            if not previous:
                                await asyncio.to_thread(
                                    _orbs_watch_set_fingerprint, user_id, fingerprint
                                )
                                continue
                            if previous == fingerprint:
                                continue
                            await asyncio.to_thread(
                                _orbs_watch_set_fingerprint, user_id, fingerprint
                            )
                            try:
                                user = self.bot.get_user(int(user_id))
                                if user is None:
                                    user = await self.bot.fetch_user(int(user_id))
                                embed = discord.Embed(
                                    title="🔔 تحديث رسمي متعلق بمتجر Orbs",
                                    description=(
                                        "رصدت تغييراً في صفحات المساعدة الرسمية لمتجر Discord أو Orbs. "
                                        "قد يكون تحديث معلومات أو سياسة، وليس بالضرورة إضافة عنصر جديد في الكتالوج. "
                                        "افتح المتجر بنفسك للتحقق من العناصر المتاحة."
                                    ),
                                    colour=discord.Colour(0x7652D6),
                                    timestamp=discord.utils.utcnow(),
                                )
                                view = discord.ui.View(timeout=300)
                                view.add_item(discord.ui.Button(
                                    label="فتح مهام Discord",
                                    style=discord.ButtonStyle.link,
                                    url=ORBS_QUEST_HOME_URL,
                                    emoji="✨",
                                ))
                                view.add_item(discord.ui.Button(
                                    label="دليل Orbs الرسمي",
                                    style=discord.ButtonStyle.link,
                                    url=ORBS_HELP_URL,
                                    emoji="📘",
                                ))
                                await user.send(embed=embed, view=view)
                            except (discord.Forbidden, discord.HTTPException):
                                self.bot.logger.warning(
                                    "Could not DM Orbs shop update to user %s", user_id
                                )
            except asyncio.CancelledError:
                raise
            except Exception:
                self.bot.logger.exception("Orbs official update watcher failed")
            await asyncio.sleep(60 * 60)

'''
    on_ready_anchor = "    @commands.Cog.listener()\n    async def on_ready(self):\n"
    if source.count(on_ready_anchor) != 1:
        raise RuntimeError("Could not find the GameCommunityCog on_ready listener.")
    source = source.replace(on_ready_anchor, watcher_method + on_ready_anchor, 1)

    cog_load_anchor = "    async def cog_load(self):\n"
    if source.count(cog_load_anchor) != 1:
        raise RuntimeError("Could not find GameCommunityCog.cog_load.")
    source = source.replace(
        cog_load_anchor,
        cog_load_anchor
        + "        self._orbs_shop_watch_task = asyncio.create_task(self._orbs_shop_watch_loop())\n",
        1,
    )

    cog_unload_anchor = "    async def cog_unload(self):\n"
    if source.count(cog_unload_anchor) != 1:
        raise RuntimeError("Could not find GameCommunityCog.cog_unload.")
    source = source.replace(
        cog_unload_anchor,
        cog_unload_anchor
        + "        watcher = getattr(self, '_orbs_shop_watch_task', None)\n"
        + "        if watcher is not None:\n"
        + "            watcher.cancel()\n"
        + "            await asyncio.gather(watcher, return_exceptions=True)\n",
        1,
    )

    source = source.replace(
        '                "تنبيه: لا يستطيع البوت قراءة مهام حسابك الخاصة أو تنفيذها نيابةً عنك؛ "\n'
        '                "زر الفتح ينقلك إلى Discord فقط."',
        '                "نفّذ المهام بنفسك من شاشة Discord، ثم سجّل إنجازها هنا. "\n'
        '                "تنبيهات المتجر ترصد تحديث صفحات المساعدة الرسمية فقط؛ لا يوجد Bot API عام لقراءة كتالوج المتجر الخاص. "\n'
        '                "لا تضع توكن حسابك الشخصي في البوت."',
        1,
    )

path.write_text(source, encoding="utf-8")
print("Added owner-only /font-channels command.")


# REX Guardian: bind all management activity to one owner-selected guild.
if "async def rex_activate_command" not in source:
    guardian = r'''
    def _rex_home_guild_id(self) -> int | None:
        try:
            data = json.loads(
                Path("/data/rex_home_guild.json").read_text(encoding="utf-8")
            )
            return int(data.get("guild_id", 0) or 0) or None
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return None

    def _rex_is_home_guild(self, guild: discord.Guild | None) -> bool:
        home_id = self._rex_home_guild_id()
        return bool(guild is not None and home_id and guild.id == home_id)

    async def _rex_is_authorized_manager(
        self, guild: discord.Guild, user: discord.abc.User
    ) -> bool:
        if user.id == guild.owner_id:
            return True
        if isinstance(user, discord.Member):
            permissions = user.guild_permissions
            if permissions.administrator or permissions.manage_guild:
                return True
            config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
            config = config if isinstance(config, dict) else {}
            allowed_role_ids = {
                int(config.get("owner_role_id", 0) or 0),
                int(config.get("admin_role_id", 0) or 0),
            }
            if any(role.id in allowed_role_ids for role in user.roles):
                return True
        return False

    async def _rex_global_app_command_check(self, interaction: discord.Interaction) -> bool:
        command_name = (
            getattr(interaction.command, "name", "")
            or str((interaction.data or {}).get("name", ""))
        )
        # Orbs is a personal DM feature and must remain usable before/without server activation.
        if command_name == "orbs":
            return True

        guild = interaction.guild
        home_id = self._rex_home_guild_id()

        if command_name == "rex-activate":
            if guild is None:
                await interaction.response.send_message(
                    "شغّل /rex-activate من داخل السيرفر الذي تديره.", ephemeral=True
                )
                return False
            if not await self._rex_is_authorized_manager(guild, interaction.user):
                await interaction.response.send_message(
                    "يحتاج التفعيل إلى مالك السيرفر أو عضو يملك Administrator أو Manage Server أو رتبة إدارة REX المعتمدة.",
                    ephemeral=True,
                )
                return False
            if (
                home_id is not None
                and home_id != guild.id
                and interaction.user.id != guild.owner_id
            ):
                await interaction.response.send_message(
                    "نقل ارتباط مساعد REX من سيرفر آخر متاح لمالك هذا السيرفر فقط. شغّل الأمر من سيرفرك الذي تملكه.",
                    ephemeral=True,
                )
                return False
            return True

        if guild is None or home_id is None or guild.id != home_id:
            await interaction.response.send_message(
                "هذا الأمر متاح داخل سيرفر مساعد REX المحدد فقط.",
                ephemeral=True,
            )
            return False
        return True

    async def _rex_global_prefix_command_check(self, ctx) -> bool:
        guild = getattr(ctx, "guild", None)
        if self._rex_is_home_guild(guild):
            return True
        try:
            await ctx.send(
                "مساعد REX مخصص لسيرفر واحد فقط، والأوامر معطلة هنا.",
                delete_after=10,
            )
        except Exception:
            pass
        return False

    async def cog_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ) -> None:
        guild = interaction.guild
        command_name = getattr(interaction.command, "qualified_name", "unknown")
        self.bot.logger.warning(
            "Application command %s was blocked or failed: %s: %s",
            command_name, type(error).__name__, str(error)[:1200],
        )
        if self._rex_is_home_guild(guild):
            await self._rex_guardian_log(
                guild,
                "⚠️ تعذّر تنفيذ أمر",
                f"الأمر: {command_name}\nنوع الخطأ: {type(error).__name__}\nالتفاصيل: {str(error)[:1600]}",
                0xD94B55,
            )
        # A failed check may already have sent a useful permission explanation.
        if interaction.response.is_done():
            return
        try:
            await interaction.response.send_message(
                f"تعذّر تنفيذ الأمر ({type(error).__name__}). راجع الصلاحيات أو سجل الإدارة.",
                ephemeral=True,
            )
        except discord.HTTPException:
            pass

    async def _rex_guardian_log(
        self, guild: discord.Guild, title: str, description: str,
        colour: int = 0x7652D6,
    ) -> None:
        if not self._rex_is_home_guild(guild):
            return
        try:
            config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
            config = config if isinstance(config, dict) else {}
            channel_id = int(
                config.get("rex_guardian_log_channel_id", 0)
                or config.get("mod_log_channel_id", 0)
                or 0
            )
            channel = guild.get_channel(channel_id) if channel_id else None
            if not isinstance(channel, discord.TextChannel):
                self.bot.logger.warning(
                    "REX Guardian log channel unavailable in guild %s: %s",
                    guild.id, title,
                )
                return
            embed = discord.Embed(
                title=title[:240], description=description[:3500],
                colour=discord.Colour(colour), timestamp=discord.utils.utcnow(),
            )
            embed.set_footer(text="مساعد REX • سجل حماية السيرفر")
            await channel.send(
                embed=embed,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except Exception:
            self.bot.logger.exception(
                "REX Guardian logging failed in guild %s", guild.id
            )

    async def _rex_ensure_guardian_log_channel(
        self, guild: discord.Guild, config: dict
    ) -> discord.TextChannel | None:
        existing_id = int(config.get("rex_guardian_log_channel_id", 0) or 0)
        existing = guild.get_channel(existing_id) if existing_id else None
        if isinstance(existing, discord.TextChannel):
            return existing
        bot_member = guild.me
        if bot_member is None or not bot_member.guild_permissions.manage_channels:
            fallback_id = int(config.get("mod_log_channel_id", 0) or 0)
            fallback = guild.get_channel(fallback_id) if fallback_id else None
            return fallback if isinstance(fallback, discord.TextChannel) else None

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                view_channel=False, read_message_history=False
            ),
            bot_member: discord.PermissionOverwrite(
                view_channel=True, read_message_history=True,
                send_messages=True, embed_links=True, manage_messages=True,
            ),
        }
        for key in ("owner_role_id", "admin_role_id", "moderator_role_id"):
            role_id = int(config.get(key, 0) or 0)
            role = guild.get_role(role_id) if role_id else None
            if role is not None:
                overwrites[role] = discord.PermissionOverwrite(
                    view_channel=True, read_message_history=True,
                    send_messages=False,
                )
        category = next(
            (c for c in guild.categories
             if "STAFF" in c.name.upper() or "الإدارة" in c.name),
            None,
        )
        channel = discord.utils.get(
            guild.text_channels, name="📋・سجل-مساعد-REX"
        )
        if channel is None:
            channel = await guild.create_text_channel(
                "📋・سجل-مساعد-REX", category=category,
                overwrites=overwrites,
                reason="إنشاء سجل مراقبة خاص بمساعد REX",
            )
        else:
            await channel.edit(
                category=category, overwrites=overwrites,
                reason="تأمين سجل مراقبة مساعد REX",
            )
        config["rex_guardian_log_channel_id"] = channel.id
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
        return channel

    async def _rex_owner_only(self, interaction: discord.Interaction) -> bool:
        guild = interaction.guild
        if guild is None or not await self._rex_is_authorized_manager(
            guild, interaction.user
        ):
            await interaction.response.send_message(
                "هذا الإجراء لمالك السيرفر أو الإدارة المعتمدة فقط.",
                ephemeral=True,
            )
            return False
        return True

    @app_commands.command(
        name="rex-activate",
        description="ربط مساعد REX بهذا السيرفر وتشغيل مراقبة الإدارة",
    )
    @app_commands.guild_only()
    async def rex_activate_command(self, interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None or not await self._rex_owner_only(interaction):
            return
        current_home = self._rex_home_guild_id()
        if (
            current_home is not None
            and current_home != guild.id
            and interaction.user.id != guild.owner_id
        ):
            await interaction.response.send_message(
                "نقل ارتباط مساعد REX يحتاج مالك السيرفر الجديد. لم أغيّر الارتباط.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        lock_path = Path("/data/rex_home_guild.json")
        try:
            lock_path.parent.mkdir(parents=True, exist_ok=True)
            temp_path = lock_path.with_suffix(".tmp")
            temp_path.write_text(
                json.dumps({"guild_id": guild.id}, ensure_ascii=False),
                encoding="utf-8",
            )
            temp_path.replace(lock_path)
        except OSError as exc:
            await interaction.followup.send(
                f"تعذر حفظ قفل السيرفر على التخزين الدائم: {str(exc)[:180]}",
                ephemeral=True,
            )
            return

        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        config = config if isinstance(config, dict) else {}
        config["rex_guardian_enabled"] = True
        config["rex_guardian_guild_id"] = guild.id
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)

        security = await self.bot.db.get_setting(
            guild.id, "server_security_config", {}
        )
        security = security if isinstance(security, dict) else {}
        security.setdefault("window_seconds", 8)
        security.setdefault("max_messages", 8)
        security.setdefault("mention_limit", 6)
        security.setdefault("timeouts", [60, 300, 3600, 86400])
        security["enabled"] = True
        await self.bot.db.set_setting(
            guild.id, "server_security_config", security
        )

        missing = []
        bot_member = guild.me
        permissions = (
            bot_member.guild_permissions if bot_member
            else discord.Permissions.none()
        )
        required = (
            ("إدارة السيرفر", "manage_guild"),
            ("إدارة القنوات", "manage_channels"),
            ("إدارة الرتب", "manage_roles"),
            ("إدارة الرسائل", "manage_messages"),
            ("Timeout للأعضاء", "moderate_members"),
            ("عرض سجل التدقيق", "view_audit_log"),
            ("إدارة الألقاب", "manage_nicknames"),
        )
        for label, attribute in required:
            if not permissions.administrator and not getattr(permissions, attribute, False):
                missing.append(label)

        log_channel = None
        try:
            log_channel = await self._rex_ensure_guardian_log_channel(guild, config)
        except (discord.Forbidden, discord.HTTPException):
            self.bot.logger.exception(
                "Could not create the REX Guardian log channel in guild %s",
                guild.id,
            )

        bot_name_status = "اسم البوت: مساعد REX"
        try:
            if self.bot.user is not None and self.bot.user.name != "مساعد REX":
                await self.bot.user.edit(username="مساعد REX")
        except (discord.Forbidden, discord.HTTPException, TypeError, ValueError) as exc:
            bot_name_status = f"تعذر تغيير الاسم العام للبوت تلقائياً: {str(exc)[:100]}"

        nickname_status = "تم تغيير لقب البوت إلى مساعد REX"
        try:
            if bot_member is not None:
                await bot_member.edit(
                    nick="مساعد REX",
                    reason="تفعيل مساعد REX في السيرفر المحدد",
                )
        except (discord.Forbidden, discord.HTTPException):
            nickname_status = "تعذر تغيير اللقب؛ امنح البوت Change Nickname أو Manage Nicknames"

        try:
            await self.bot.change_presence(
                status=discord.Status.online,
                activity=discord.Activity(
                    type=discord.ActivityType.watching,
                    name="مساعد REX | حماية السيرفر",
                ),
            )
        except discord.HTTPException:
            pass

        if log_channel is not None:
            await self._rex_guardian_log(
                guild, "🛡️ تم تفعيل مساعد REX",
                "تم ربط المساعد بهذا السيرفر فقط. بدأت مراقبة القنوات والرتب، وتم تفعيل حماية السبام.",
                0x3BA55D,
            )

        music_room = None
        music_room_status = "تعذر إنشاء روم الأغاني تلقائياً"
        try:
            music_room = await self._rex_ensure_music_room(guild)
            music_room_status = f"روم الأغاني العام: {music_room.mention}"
        except (discord.Forbidden, discord.HTTPException, RuntimeError) as exc:
            self.bot.logger.warning(
                "Could not create the public REX music room during activation in guild %s: %s",
                guild.id, str(exc)[:180],
            )
            music_room_status = f"روم الأغاني لم يُنشأ: {str(exc)[:150]}"

        lines = [
            "✅ **تم ربط مساعد REX بهذا السيرفر فقط.**",
            f"• {music_room_status}.",
            "• مراقبة تغييرات القنوات والرتب.",
            "• تنبيه الإدارة عند حذف قناة أو تعديل صلاحياتها.",
            "• حماية السبام والمنشنات مفعّلة.",
            f"• {nickname_status}.",
            f"• {bot_name_status}.",
            f"• سجل المراقبة: {log_channel.mention if log_channel else 'غير جاهز؛ يلزم Manage Channels'}.",
            "",
            "لن ينفّذ المساعد أنظمة REX في السيرفرات الأخرى بعد هذا التفعيل.",
        ]
        if missing:
            lines.extend([
                "",
                "**صلاحيات ناقصة لوظائف الإدارة الكاملة:**",
                "، ".join(missing),
                "امنح هذه الصلاحيات لرتبة البوت وارفعها فوق الرتب التي سيديرها.",
            ])
        lines.extend([
            "",
            "مساعد REX لا يصبح مالك السيرفر ولا يتجاوز حدود Discord؛ الإصلاحات الخطرة أو حذف المحتوى تحتاج موافقة المالك.",
        ])
        await interaction.followup.send("\n".join(lines), ephemeral=True)

    @app_commands.command(
        name="rex-diagnose",
        description="فحص صحة السيرفر وصلاحيات مساعد REX",
    )
    @app_commands.guild_only()
    async def rex_diagnose_command(self, interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None or not await self._rex_owner_only(interaction):
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        bot_member = guild.me
        permissions = (
            bot_member.guild_permissions if bot_member
            else discord.Permissions.none()
        )
        lines = []
        required = (
            ("إدارة السيرفر", "manage_guild"),
            ("إدارة القنوات", "manage_channels"),
            ("إدارة الرتب", "manage_roles"),
            ("إدارة الرسائل", "manage_messages"),
            ("Timeout للأعضاء", "moderate_members"),
            ("عرض سجل التدقيق", "view_audit_log"),
            ("إدارة الألقاب", "manage_nicknames"),
        )
        for label, attribute in required:
            okay = bool(
                permissions.administrator
                or getattr(permissions, attribute, False)
            )
            lines.append(f"{'✅' if okay else '❌'} {label}")

        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        config = config if isinstance(config, dict) else {}
        log_id = int(
            config.get("rex_guardian_log_channel_id", 0)
            or config.get("mod_log_channel_id", 0)
            or 0
        )
        log_channel = guild.get_channel(log_id) if log_id else None
        lines.append(
            f"{'✅' if isinstance(log_channel, discord.TextChannel) else '❌'} قناة سجل REX"
        )
        welcome_id = int(config.get("welcome_channel_id", 0) or 0)
        welcome_channel = guild.get_channel(welcome_id) if welcome_id else guild.system_channel
        lines.append(
            f"{'✅' if isinstance(welcome_channel, discord.TextChannel) else '❌'} قناة الترحيب"
        )
        admin_role_id = int(config.get("admin_role_id", 0) or 0)
        lines.append(
            f"{'✅' if guild.get_role(admin_role_id) else '❌'} رتبة إدارة REX"
        )
        security = await self.bot.db.get_setting(
            guild.id, "server_security_config", {}
        )
        lines.append(
            f"{'✅' if isinstance(security, dict) and security.get('enabled') else '❌'} حماية السبام"
        )
        embed = discord.Embed(
            title="🩺 تقرير صحة السيرفر • مساعد REX",
            description="\n".join(lines),
            colour=discord.Colour(
                0x3BA55D if all("✅" in line for line in lines) else 0xD4A64A
            ),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name="النطاق", value=f"هذا السيرفر فقط • {guild.id}", inline=False)
        embed.set_footer(text="REX Guardian • فحص دون حذف أو تغيير بيانات")
        await interaction.followup.send(embed=embed, ephemeral=True)

    @app_commands.command(
        name="rex-repair",
        description="إصلاح لوحات REX والترحيب والإعدادات الآمنة",
    )
    @app_commands.guild_only()
    async def rex_repair_command(self, interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None or not await self._rex_owner_only(interaction):
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        config = config if isinstance(config, dict) else {}
        repaired = []
        failures = []

        async def run_safe(label, callback):
            try:
                await callback()
                repaired.append(label)
            except (discord.Forbidden, discord.HTTPException, PermissionError) as exc:
                failures.append(f"{label}: {str(exc)[:120]}")
            except Exception as exc:
                self.bot.logger.exception(
                    "REX safe repair failed in guild %s (%s)", guild.id, label
                )
                failures.append(f"{label}: {str(exc)[:120]}")

        await run_safe(
            "تجهيز رتب وقنوات الانضمام",
            lambda: self.ensure_join_language_spaces(guild, config),
        )
        await run_safe(
            "تحديث لوحة الترحيب",
            lambda: self._ensure_welcome_panel(guild, config),
        )
        await run_safe(
            "تحديث لوحة الإدارة",
            lambda: self._ensure_admin_panel(guild, config),
        )
        await run_safe(
            "استعادة جدول الأذكار",
            lambda: self._start_adhkar_scheduler(guild),
        )
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
        lines = ["✅ **اكتمل فحص الإصلاح الآمن.**", *[f"• {item}" for item in repaired]]
        if failures:
            lines.extend(["", "**أمور تحتاج صلاحية أو تدخل المالك:**", *failures])
        lines.extend([
            "",
            "لم يتم حذف قنوات أو رتب أو رسائل. مشاكل الصلاحيات الحساسة تبقى بيد مالك السيرفر.",
        ])
        await interaction.followup.send("\n".join(lines), ephemeral=True)

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel: discord.abc.GuildChannel):
        if not self._rex_is_home_guild(channel.guild):
            return
        if channel.name == "📋・سجل-مساعد-REX":
            return
        await self._rex_guardian_log(
            channel.guild, "📁 تم إنشاء قناة",
            f"القناة: {channel.name}\nالنوع: {type(channel).__name__}\nالمعرّف: {channel.id}",
            0x3BA55D,
        )

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel):
        if not self._rex_is_home_guild(channel.guild):
            return
        await self._rex_guardian_log(
            channel.guild, "🚨 تم حذف قناة",
            f"القناة المحذوفة: {channel.name}\nالمعرّف: {channel.id}\nلا يمكن استعادة سجل الرسائل المحذوف تلقائياً.",
            0xD94B55,
        )

    @commands.Cog.listener()
    async def on_guild_channel_update(
        self, before: discord.abc.GuildChannel, after: discord.abc.GuildChannel
    ):
        if not self._rex_is_home_guild(after.guild):
            return
        changes = []
        if before.name != after.name:
            changes.append(f"الاسم: {before.name} ← {after.name}")
        if before.category_id != after.category_id:
            changes.append("تم نقل القناة إلى قسم آخر.")
        if before.overwrites != after.overwrites:
            changes.append("تم تعديل صلاحيات القناة.")
        if changes:
            await self._rex_guardian_log(
                after.guild, "📝 تعديل قناة",
                f"القناة: {after.name}\n" + "\n".join(changes),
                0xD4A64A,
            )

    @commands.Cog.listener()
    async def on_guild_role_create(self, role: discord.Role):
        if not self._rex_is_home_guild(role.guild):
            return
        await self._rex_guardian_log(
            role.guild, "🛡️ تم إنشاء رتبة",
            f"الرتبة: {role.name}\nالمعرّف: {role.id}", 0x3BA55D,
        )

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role: discord.Role):
        if not self._rex_is_home_guild(role.guild):
            return
        await self._rex_guardian_log(
            role.guild, "🚨 تم حذف رتبة",
            f"الرتبة المحذوفة: {role.name}\nالمعرّف: {role.id}", 0xD94B55,
        )

    @commands.Cog.listener()
    async def on_guild_role_update(self, before: discord.Role, after: discord.Role):
        if not self._rex_is_home_guild(after.guild):
            return
        changes = []
        if before.name != after.name:
            changes.append(f"الاسم: {before.name} ← {after.name}")
        if before.permissions.value != after.permissions.value:
            changes.append("تم تعديل صلاحيات الرتبة.")
        if changes:
            await self._rex_guardian_log(
                after.guild, "📝 تعديل رتبة",
                f"الرتبة: {after.name}\n" + "\n".join(changes),
                0xD4A64A,
            )

    @commands.Cog.listener()
    async def on_member_update(
        self, before: discord.Member, after: discord.Member
    ):
        if not self._rex_is_home_guild(after.guild):
            return
        changes = []
        before_roles = {role.id: role for role in before.roles}
        after_roles = {role.id: role for role in after.roles}
        added = [role.name for role_id, role in after_roles.items() if role_id not in before_roles]
        removed = [role.name for role_id, role in before_roles.items() if role_id not in after_roles]
        if added:
            changes.append("أضيفت رتب: " + "، ".join(added[:8]))
        if removed:
            changes.append("أزيلت رتب: " + "، ".join(removed[:8]))
        if before.timed_out_until != after.timed_out_until:
            changes.append("تغيرت حالة Timeout للعضو.")
        if before.nick != after.nick:
            changes.append("تم تغيير لقب العضو.")
        if changes:
            await self._rex_guardian_log(
                after.guild,
                "👤 تعديل عضوية",
                f"العضو: {after.mention}\n" + "\n".join(changes),
                0xD4A64A,
            )

    @commands.Cog.listener()
    async def on_guild_update(self, before: discord.Guild, after: discord.Guild):
        if not self._rex_is_home_guild(after):
            return
        changes = []
        if before.name != after.name:
            changes.append(f"اسم السيرفر: {before.name} ← {after.name}")
        if before.icon != after.icon:
            changes.append("تم تغيير أيقونة السيرفر.")
        if before.banner != after.banner:
            changes.append("تم تغيير بانر السيرفر.")
        if before.verification_level != after.verification_level:
            changes.append("تم تغيير مستوى التحقق.")
        if changes:
            await self._rex_guardian_log(
                after,
                "🏰 تعديل إعدادات السيرفر",
                "\n".join(changes),
                0xD4A64A,
            )

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.User):
        if not self._rex_is_home_guild(guild):
            return
        await self._rex_guardian_log(
            guild, "⛔ تم حظر عضو",
            f"الحساب: {user}\nالمعرّف: {user.id}", 0xD94B55,
        )

'''
    anchor = "    @commands.Cog.listener()\n    async def on_ready(self):\n"
    if source.count(anchor) != 1:
        raise RuntimeError("Could not find the REX on_ready insertion point")
    source = source.replace(anchor, guardian + "\n" + anchor, 1)

    # Apply the one-server lock to prefix commands too, not only slash commands.
    cog_load_marker = "    async def cog_load(self):\n"
    if source.count(cog_load_marker) != 1:
        raise RuntimeError("Could not find GameCommunityCog.cog_load")
    cog_load_inject = (
        cog_load_marker
        + "        self.bot.add_check(self._rex_global_prefix_command_check)\n"
        + "        if not hasattr(self, '_rex_original_dispatch'):\n"
        + "            self._rex_original_dispatch = self.bot.dispatch\n"
        + "            original_dispatch = self._rex_original_dispatch\n"
        + "            scoped_events = {'message', 'message_edit', 'message_delete', 'raw_message_delete', 'raw_message_edit', 'member_join', 'member_remove', 'member_update', 'member_ban', 'member_unban', 'guild_channel_create', 'guild_channel_update', 'guild_channel_delete', 'guild_role_create', 'guild_role_update', 'guild_role_delete', 'guild_update', 'voice_state_update', 'reaction_add', 'reaction_remove', 'raw_reaction_add', 'raw_reaction_remove', 'thread_create', 'thread_update', 'thread_delete', 'guild_scheduled_event_create', 'guild_scheduled_event_update', 'guild_scheduled_event_delete'}\n"
        + "            def rex_scoped_dispatch(event, *args, **kwargs):\n"
        + "                if event in scoped_events and args:\n"
        + "                    candidate = args[0]\n"
        + "                    event_guild = candidate if isinstance(candidate, discord.Guild) else getattr(candidate, 'guild', None)\n"
        + "                    event_guild_id = getattr(candidate, 'guild_id', None)\n"
        + "                    home_id = self._rex_home_guild_id()\n"
        + "                    if event_guild is not None and (home_id is None or event_guild.id != home_id):\n"
        + "                        return\n"
        + "                    if event_guild is None and event_guild_id is not None and (home_id is None or int(event_guild_id) != home_id):\n"
        + "                        return\n"
        + "                    if event_guild is None and event_guild_id is None and event in {'message', 'message_edit', 'message_delete'}:\n"
        + "                        return\n"
        + "                return original_dispatch(event, *args, **kwargs)\n"
        + "            self.bot.dispatch = rex_scoped_dispatch\n"
    )
    source = source.replace(cog_load_marker, cog_load_inject, 1)
    unload_marker = "    async def cog_unload(self):\n"
    if source.count(unload_marker) != 1:
        raise RuntimeError("Could not find GameCommunityCog.cog_unload")
    unload_code = (
        unload_marker
        + "        self.bot.remove_check(self._rex_global_prefix_command_check)\n"
        + "        if hasattr(self, '_rex_original_dispatch'):\n"
        + "            self.bot.dispatch = self._rex_original_dispatch\n"
        + "            del self._rex_original_dispatch\n"
    )
    source = source.replace(unload_marker, unload_code, 1)

    # Rename the bot's per-server presence and attach a global command guard.
    source = source.replace(
        'name="سيرفر REX | ماينكرافت"',
        'name="مساعد REX | حماية السيرفر"',
        1,
    )
    ready_marker = "        for guild in self.bot.guilds:\n"
    ready_start = source.index("    async def on_ready(self):")
    ready_index = source.find(ready_marker, ready_start)
    if ready_index < 0:
        raise RuntimeError("Could not find the REX on_ready guild loop")
    ready_prefix = '''        try:
            current_bot_user = self.bot.user
            if current_bot_user is not None and current_bot_user.name != "مساعد REX":
                updated_bot_user = await current_bot_user.edit(username="مساعد REX")
                if updated_bot_user is not None:
                    self.bot._connection.user = updated_bot_user
                self.bot.logger.info(
                    "Updated global Discord bot account name to %s",
                    getattr(updated_bot_user, "name", "مساعد REX"),
                )
            elif current_bot_user is not None:
                self.bot.logger.info("Global Discord bot account is already named مساعد REX")
        except (discord.Forbidden, discord.HTTPException, TypeError, ValueError) as exc:
            self.bot.logger.warning(
                "Could not rename global Discord bot account to مساعد REX: %s",
                str(exc)[:180],
            )

        guarded_ids = getattr(self, "_rex_guarded_app_command_ids", set())
        for command in self.bot.tree.walk_commands():
            checks = getattr(command, "checks", None)
            if isinstance(checks, list) and id(command) not in guarded_ids:
                checks.insert(0, self._rex_global_app_command_check)
                guarded_ids.add(id(command))
        self._rex_guarded_app_command_ids = guarded_ids

        # Publish the three REX commands only after the cog has loaded them into the tree.
        if not getattr(self, "_rex_guardian_commands_registered", False):
            try:
                application_id = getattr(self.bot, "application_id", None)
                if not application_id and self.bot.user is not None:
                    application_id = self.bot.user.id
                if application_id:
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
                    for command_name in ("rex-activate", "rex-diagnose", "rex-repair", "play"):
                        command = self.bot.tree.get_command(command_name)
                        if command is None:
                            self.bot.logger.error(
                                "REX Guardian command missing from the tree: /%s",
                                command_name,
                            )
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
                            await self.bot.http.request(route, json=payload)
                            self.bot.logger.info(
                                "Updated global REX Guardian command /%s",
                                command_name,
                            )
                        else:
                            route = Route(
                                "POST",
                                "/applications/{application_id}/commands",
                                application_id=application_id,
                            )
                            await self.bot.http.request(route, json=payload)
                            self.bot.logger.info(
                                "Registered global REX Guardian command /%s",
                                command_name,
                            )
                    self._rex_guardian_commands_registered = True
            except Exception:
                self.bot.logger.exception(
                    "Could not publish REX Guardian commands globally; retrying after restart"
                )

        home_guild_id = self._rex_home_guild_id()
        if home_guild_id is None:
            self.bot.logger.info(
                "REX Guardian is waiting for the server owner to run /rex-activate"
            )
            return
'''
    source = source[:ready_index] + ready_prefix + source[ready_index:]
    ready_loop_index = source.find(
        ready_marker, source.index("    async def on_ready(self):")
    )
    if ready_loop_index < 0:
        raise RuntimeError("Could not find the on_ready guild loop for the REX scope lock")
    scoped_loop = ready_marker + (
        "            if guild.id != home_guild_id:\n"
        "                continue\n"
        "            try:\n"
        "                music_room = await self._rex_ensure_music_room(guild)\n"
        "                self.bot.logger.info('REX public music room ready in guild %s: %s', guild.id, music_room.id)\n"
        "            except (discord.Forbidden, discord.HTTPException, RuntimeError) as exc:\n"
        "                self.bot.logger.warning('REX music room is not ready in guild %s: %s', guild.id, str(exc)[:180])\n"
    )
    source = (
        source[:ready_loop_index]
        + scoped_loop
        + source[ready_loop_index + len(ready_marker):]
    )

    # Stop REX listeners from acting in any guild outside the persistent lock.
    for method_marker, guard in (
        (
            "    async def on_member_join(self, member: discord.Member):\n",
            "        if not self._rex_is_home_guild(member.guild):\n            return\n",
        ),
        (
            "    async def on_member_remove(self, member: discord.Member):\n",
            "        if not self._rex_is_home_guild(member.guild):\n            return\n",
        ),
        (
            "    async def on_message(self, message: discord.Message):\n",
            "        if not self._rex_is_home_guild(message.guild):\n            return\n",
        ),
    ):
        if method_marker not in source:
            raise RuntimeError("Could not find method for single-server REX guard: " + method_marker.strip())
        if guard.strip() not in source:
            source = source.replace(method_marker, method_marker + guard, 1)


path.write_text(source, encoding="utf-8")
print("Added single-server REX Guardian, owner activation, diagnostics, safe repair and audit monitoring.")

from pathlib import Path

ROOT = Path('/app')


def replace_once(path: Path, old: str, new: str) -> None:
    source = path.read_text(encoding='utf-8')
    if new in source:
        return
    if old not in source:
        raise RuntimeError(f'Patch target was not found in {path}')
    path.write_text(source.replace(old, new, 1), encoding='utf-8')


chat = ROOT / 'aqaar/cogs/chat.py'
replace_once(chat, 'import re\nimport time\n', 'import asyncio\nimport re\nimport time\n')
replace_once(
    chat,
    '        self._last_request_by_user: dict[int, float] = {}\n        self.cooldown_seconds = 4.0\n',
    '''        self._last_request_by_user: dict[int, float] = {}
        self._pending_admin_reply_tasks: set[asyncio.Task] = set()
        self.cooldown_seconds = 4.0
        self.default_admin_reply_delay = 45
        self.default_admin_reply_text = (
            "وصل تنبيهك للإدارة. اكتب تفاصيل المشكلة هنا، وسيتابعها أحد المشرفين عند توفره."
        )
''',
)
replace_once(
    chat,
    '''    async def cog_unload(self) -> None:
        if self.session is not None and not self.session.closed:
            await self.session.close()
        self.session = None
''',
    '''    async def cog_unload(self) -> None:
        for task in tuple(self._pending_admin_reply_tasks):
            task.cancel()
        if self._pending_admin_reply_tasks:
            await asyncio.gather(*self._pending_admin_reply_tasks, return_exceptions=True)
        self._pending_admin_reply_tasks.clear()
        if self.session is not None and not self.session.closed:
            await self.session.close()
        self.session = None

    @staticmethod
    def _has_staff_permissions(permissions: discord.Permissions) -> bool:
        return any((
            permissions.administrator,
            permissions.manage_guild,
            permissions.manage_messages,
            permissions.moderate_members,
            permissions.kick_members,
            permissions.ban_members,
        ))

    def _mentions_staff(self, message: discord.Message) -> bool:
        if message.guild is None:
            return False
        for user in message.mentions:
            member = user if isinstance(user, discord.Member) else message.guild.get_member(user.id)
            if member is not None and self._has_staff_permissions(member.guild_permissions):
                return True
        return any(self._has_staff_permissions(role.permissions) for role in message.role_mentions)

    async def _schedule_unanswered_staff_reply(self, message: discord.Message) -> None:
        if message.guild is None or message.author.bot or not self._mentions_staff(message):
            return
        try:
            config = await self.bot.db.get_setting(message.guild.id, "admin_mention_reply_config", {})
        except Exception:
            self.bot.logger.exception("Could not load unanswered staff mention settings")
            return
        if not isinstance(config, dict):
            config = {}
        if not config.get("enabled", True):
            return
        try:
            delay = max(10, min(300, int(config.get("delay_seconds", self.default_admin_reply_delay))))
        except (TypeError, ValueError):
            delay = self.default_admin_reply_delay
        reply_text = str(config.get("reply_text") or self.default_admin_reply_text).strip()
        if not reply_text:
            reply_text = self.default_admin_reply_text
        task = asyncio.create_task(self._reply_if_staff_stays_silent(message, delay, reply_text[:1700]))
        self._pending_admin_reply_tasks.add(task)
        task.add_done_callback(self._pending_admin_reply_tasks.discard)

    async def _reply_if_staff_stays_silent(
        self, source_message: discord.Message, delay_seconds: int, reply_text: str
    ) -> None:
        try:
            await asyncio.sleep(delay_seconds)
            async for candidate in source_message.channel.history(
                after=source_message,
                limit=100,
                oldest_first=True,
            ):
                if candidate.author.bot or candidate.guild is None:
                    continue
                if isinstance(candidate.author, discord.Member) and self._has_staff_permissions(
                    candidate.author.guild_permissions
                ):
                    return
            await source_message.reply(
                reply_text,
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except asyncio.CancelledError:
            raise
        except (discord.Forbidden, discord.HTTPException):
            self.bot.logger.warning(
                "Could not verify or send unanswered staff mention reply in channel %s",
                getattr(source_message.channel, "id", "unknown"),
            )
        except Exception:
            self.bot.logger.exception("Unanswered staff mention handler failed")
''',
)
replace_once(
    chat,
    '''    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or not self._is_mentioned(message):
            return
''',
    '''    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        await self._schedule_unanswered_staff_reply(message)
        if not self._is_mentioned(message):
            return
''',
)
replace_once(
    chat,
    '    @app_commands.command(name="chat_config", description="تشغيل أو إيقاف المحادثة عند منشن البوت")\n',
    '''    @app_commands.command(
        name="admin_mention_config",
        description="إعداد رد البوت إذا لم يرد أحد من الإدارة على المنشن",
    )
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_guild=True)
    async def admin_mention_config(
        self,
        interaction: discord.Interaction,
        enabled: bool,
        delay_seconds: app_commands.Range[int, 10, 300] = 45,
        reply_text: str | None = None,
    ) -> None:
        config = await self.bot.db.get_setting(
            interaction.guild_id, "admin_mention_reply_config", {}
        )
        if not isinstance(config, dict):
            config = {}
        config["enabled"] = enabled
        config["delay_seconds"] = int(delay_seconds)
        if reply_text is not None:
            config["reply_text"] = reply_text.strip()[:1700]
        await self.bot.db.set_setting(
            interaction.guild_id, "admin_mention_reply_config", config
        )
        if enabled:
            state = (
                f"تم تشغيل الرد التلقائي. ينتظر البوت {delay_seconds} ثانية، "
                "ولا يرد إذا كتب أحد المشرفين في القناة خلال هذه المدة."
            )
        else:
            state = "تم إيقاف الرد التلقائي عند منشن الإدارة."
        await interaction.response.send_message(state, ephemeral=True)

    @app_commands.command(name="chat_config", description="تشغيل أو إيقاف المحادثة عند منشن البوت")
''',
)

help_file = ROOT / 'aqaar/cogs/help.py'
replace_once(
    help_file,
    '            "المحادثة مع الذكاء الاصطناعي": "منشن البوت واكتب سؤالك | /chat_config | /chat_clear",\n',
    '            "المحادثة والدعم": "منشن البوت واكتب سؤالك | /chat_config | /chat_clear | /admin_mention_config",\n',
)

readme = ROOT / 'README.md'
replace_once(
    readme,
    '8. نفّذ `/ticket_panel` إذا رغبت في نشر لوحة تذاكر إضافية في قناة أخرى.\n',
    '9. نفّذ /admin_mention_config enabled:true delay_seconds:45 لتفعيل رد البوت تلقائياً إذا منشن أحد الأعضاء الإدارة ولم يرد مشرف في القناة خلال 45 ثانية. يمكن تغيير التأخير إلى 10–300 ثانية أو إيقاف الميزة عبر enabled:false.\n10. نفّذ /ticket_panel إذا رغبت في نشر لوحة تذاكر إضافية في قناة أخرى.\n',
)
replace_once(
    readme,
    '| المحادثة | منشن البوت في رسالة، `/chat_config`, `/chat_clear` |\n',
    '| المحادثة والدعم | منشن البوت في رسالة، /chat_config, /chat_clear, /admin_mention_config |\n',
)
replace_once(
    readme,
    'ميزة المحادثة تعمل عند كتابة منشن البوت وسؤال في الرسالة نفسها، مثل:\n',
    'ميزة التنبيه الإداري تعمل عند منشن عضو لديه صلاحية إدارية أو رتبة إدارية. ينتظر البوت المدة المحددة ثم يراجع رسائل القناة؛ إذا لم يرد مشرف، يرسل رد متابعة. الإعداد الافتراضي 45 ثانية، ويمكن تغيير الرد والتأخير أو إيقاف الميزة بواسطة /admin_mention_config (يتطلب Manage Server). لا يرسل البوت تنبيهاً مكرراً عند رد أحد المشرفين.\n\nميزة المحادثة تعمل عند كتابة منشن البوت وسؤال في الرسالة نفسها، مثل:\n',
)

print('Applied admin mention fallback patch.')

from pathlib import Path
import re

path = Path("/app/aqaar/cogs/game_community.py")
s = path.read_text(encoding="utf-8")

# Enlarge the member-specific animated welcome artwork.
needle = "    size=(900,390)\n"
if needle in s:
    s = s.replace(needle, "    size=(1200,600)\n", 1)
elif "    size=(1200,600)\n" not in s:
    raise RuntimeError("REX welcome image size anchor missing")

# Remove the optional footsteps file from real joins.
s, helper_count = re.subn(
    r"(?ms)^            welcome_sound = await asyncio\.to_thread\(make_rex_welcome_sound\)\n"
    r"            def welcome_files\(\):\n.*?^                return files\n",
    "            def welcome_files():\n"
    "                return [discord.File(io.BytesIO(welcome_art), filename=image_filename)]\n",
    s, count=1,
)
if helper_count != 1 and "def welcome_files():" not in s:
    raise RuntimeError("REX welcome audio helper could not be removed")

# Remove the sound attachment from previews and hide its old setting control.
s = re.sub(
    r"(?m)^\s*if cfg\.get\(\"welcome_sound_enabled\",\s*True\):\n"
    r"\s*files\.append\(discord\.File\(io\.BytesIO\(await asyncio\.to_thread\(make_rex_welcome_sound\)\),\s*filename=\"rex-welcome\.wav\"\)\)\n",
    "",
    s,
)
s, _ = re.subn(
    r"(?ms)^    @discord\.ui\.button\(label=\"تشغيل/إيقاف الصوت\".*?(?=^    @discord\.ui\.button|^class )",
    "",
    s, count=1,
)
s = s.replace(
    '            f"**صوت الحركة:** {state(\'welcome_sound_enabled\')}\\\\n"\n',
    "",
)
if "rex-welcome.wav" in s:
    raise RuntimeError("Welcome sound attachment reference remains")

# Allow the member mention to ping on the public welcome post.
join_start = s.find("    async def on_member_join(self, member: discord.Member):")
join_end = s.find("\n    async def ", join_start + 10)
if join_start >= 0 and join_end > join_start:
    body = s[join_start:join_end]
    send_pos = body.find("await welcome.send(")
    if send_pos >= 0:
        old = "allowed_mentions=discord.AllowedMentions.none()"
        pos = body.find(old, send_pos)
        if pos >= 0:
            body = body[:pos] + (
                "allowed_mentions=discord.AllowedMentions(users=True, roles=False, everyone=False)"
            ) + body[pos + len(old):]
    s = s[:join_start] + body + s[join_end:]

# Stop escalating spam timeouts. Only Discord invite links receive a 2-minute timeout.
start = s.find("    async def _enforce_server_security(self, message: discord.Message) -> None:")
end = s.find("    @staticmethod\n    def _is_ticket_staff", start)
if start < 0 or end < 0:
    raise RuntimeError("REX security method anchors missing")
method = r'''    async def _enforce_server_security(self, message: discord.Message) -> None:
        member = message.author
        if not isinstance(member, discord.Member) or member.bot or message.guild is None:
            return
        perms = member.guild_permissions
        if member.id == message.guild.owner_id or any((
            perms.administrator, perms.manage_guild, perms.manage_messages,
            perms.moderate_members,
        )):
            return
        config = await self.bot.db.get_setting(
            message.guild.id, "server_security_config", {}
        )
        if not isinstance(config, dict):
            config = {}
        content = message.content or ""
        invite = re.search(
            r"(?i)(?:https?://)?(?:www\.)?(?:discord\.gg|discord(?:app)?\.com/invite)/[A-Za-z0-9-]+",
            content,
        )
        if invite:
            try:
                await message.delete()
            except (discord.Forbidden, discord.HTTPException):
                self.bot.logger.warning(
                    "Could not delete Discord invite in guild %s channel %s",
                    message.guild.id, message.channel.id,
                )
            timed_out = False
            bot_member = message.guild.me
            if bot_member is not None and bot_member.guild_permissions.moderate_members:
                try:
                    await member.timeout(
                        timedelta(minutes=2),
                        reason="REX protection: advertising another Discord server invite",
                    )
                    timed_out = True
                except (discord.Forbidden, discord.HTTPException):
                    self.bot.logger.exception(
                        "REX invite-link timeout failed for member %s in guild %s",
                        member.id, message.guild.id,
                    )
            notice = (
                f"⚠️ {member.mention} ممنوع نشر روابط دعوات سيرفرات Discord هنا. "
                + ("حُذف الرابط وتم إعطاؤك Timeout لمدة دقيقتين."
                   if timed_out else
                   "حُذف الرابط، لكن البوت يحتاج صلاحية Moderate Members لتطبيق Timeout.")
            )
            try:
                await message.channel.send(
                    notice, delete_after=15,
                    allowed_mentions=discord.AllowedMentions(
                        users=True, roles=False, everyone=False
                    ),
                )
            except discord.HTTPException:
                pass
            await self._log(
                message.guild,
                f"🛡️ REX anti-invite: {member.mention} | timeout=120s | channel={message.channel.id}",
            )
            return

        # Normal websites, Minecraft/Roblox links, pictures and video links are allowed.
        if not config.get("enabled", True):
            return
        try:
            window_seconds = max(4, min(30, int(config.get("window_seconds", 8))))
            max_messages = max(4, min(20, int(config.get("max_messages", 8))))
            mention_limit = max(3, min(15, int(config.get("mention_limit", 6))))
        except (TypeError, ValueError):
            window_seconds, max_messages, mention_limit = 8, 8, 6

        queue_key = (message.guild.id, member.id)
        now = time.monotonic()
        queue = self._message_bursts[queue_key]
        queue.append(now)
        while queue and now - queue[0] > window_seconds:
            queue.popleft()
        mention_count = len(message.mentions) + len(message.role_mentions)
        mass_ping = "@everyone" in content or "@here" in content
        if len(queue) < max_messages and mention_count < mention_limit and not mass_ping:
            return
        queue.clear()
        try:
            await message.delete()
        except (discord.Forbidden, discord.HTTPException):
            self.bot.logger.warning(
                "Could not remove spam message in guild %s channel %s",
                message.guild.id, message.channel.id,
            )
        try:
            await message.channel.send(
                f"⚠️ {member.mention} تم حذف الرسالة لأنها سبام أو تحتوي منشنات كثيرة. خفف سرعة الإرسال. لا يوجد Timeout على الدردشة العادية.",
                delete_after=15,
                allowed_mentions=discord.AllowedMentions(
                    users=True, roles=False, everyone=False
                ),
            )
        except discord.HTTPException:
            pass
        await self._log(
            message.guild,
            f"🛡️ REX anti-spam warning: {member.mention} | channel={message.channel.id}",
        )

'''
s = s[:start] + method + s[end:]

# Identify the actor and reason from the audit log whenever a timeout changes.
old_audit = '''        if before.timed_out_until != after.timed_out_until:
            changes.append("تغيرت حالة Timeout للعضو.")
'''
new_audit = '''        if before.timed_out_until != after.timed_out_until:
            changes.append("تغيرت حالة Timeout للعضو.")
            try:
                async for entry in after.guild.audit_logs(
                    limit=8, action=discord.AuditLogAction.member_update
                ):
                    target = getattr(entry, "target", None)
                    if getattr(target, "id", None) == after.id:
                        age = (discord.utils.utcnow() - entry.created_at).total_seconds()
                        if age <= 45:
                            actor = getattr(entry, "user", None)
                            reason = getattr(entry, "reason", None) or "لم يحدد سبب"
                            changes.append(
                                f"منفذ آخر تعديل: {actor or 'غير معروف'} • السبب: {reason[:180]}"
                            )
                        break
            except (discord.Forbidden, discord.HTTPException):
                changes.append("تعذر قراءة سجل التدقيق لمعرفة مصدر Timeout.")
'''
count = s.count(old_audit)
if count == 1:
    s = s.replace(old_audit, new_audit, 1)
elif count != 0 and new_audit not in s:
    raise RuntimeError("REX audit log timeout block mismatch")

# Remove Slowmode from general chat and survival channels in the Minecraft community setup.
anchor = '''        config["channels"] = channel_ids
        config["server_posts_channel_id"] = posts_channel_id
        config["enabled"] = True
'''
fix = '''        for free_chat_key in ("chat", "public_chat", "general_chat", "survival"):
            free_chat = guild.get_channel(int(channel_ids.get(free_chat_key, 0) or 0))
            if isinstance(free_chat, discord.TextChannel) and free_chat.slowmode_delay != 0:
                try:
                    await free_chat.edit(
                        slowmode_delay=0,
                        reason="REX: disable Slowmode in general and survival chat",
                    )
                except (discord.Forbidden, discord.HTTPException) as exc:
                    self.bot.logger.warning(
                        "Could not disable Slowmode in %s: %s",
                        free_chat.name, str(exc)[:120],
                    )

''' + anchor
if anchor in s:
    s = s.replace(anchor, fix, 1)
elif "disable Slowmode in general and survival chat" not in s:
    raise RuntimeError("REX community room configuration marker missing")

# Apply a real 30-second XP cooldown. It was defined previously but never used.
level_anchor = '''        if levels_channel_id and message.channel.id == levels_channel_id:
            return
'''
level_fix = '''        if levels_channel_id and message.channel.id == levels_channel_id:
            return
        cooldown_key = (guild.id, member.id)
        now = time.monotonic()
        cooldowns = getattr(self, "_level_cooldowns", None)
        if cooldowns is None:
            self._level_cooldowns = {}
            cooldowns = self._level_cooldowns
        previous_message_at = float(cooldowns.get(cooldown_key, 0) or 0)
        if now - previous_message_at < 30:
            return
        cooldowns[cooldown_key] = now
        if len(cooldowns) > 5000:
            cutoff = now - 600
            self._level_cooldowns = {
                key: value for key, value in cooldowns.items() if value >= cutoff
            }
'''
if level_anchor in s:
    s = s.replace(level_anchor, level_fix, 1)
elif "previous_message_at" not in s:
    raise RuntimeError("TOPCRAFT level message handler marker missing")


# Restore free posting in existing general and survival rooms at startup, too.
ready_anchor = (
    "            try:\n"
    "                await self._start_rex_prayer_scheduler(guild)\n"
    "            except Exception:\n"
    "                self.bot.logger.exception('Could not restore REX prayer scheduler for %s',guild.id)\n"
)
startup_cleanup = (
    "            # REX disabled startup Slowmode cleanup for existing community rooms.\n"
    "            try:\n"
    "                hub_for_slowmode = await self.bot.db.get_setting(guild.id, 'minecraft_hub_config', {})\n"
    "                rex_for_slowmode = await self.bot.db.get_setting(guild.id, 'rex_setup_config', {})\n"
    "                hub_channels = hub_for_slowmode.get('channels', {}) if isinstance(hub_for_slowmode, dict) else {}\n"
    "                rex_channels = rex_for_slowmode.get('channels', {}) if isinstance(rex_for_slowmode, dict) else {}\n"
    "                configured_ids = {**(hub_channels if isinstance(hub_channels, dict) else {}), **(rex_channels if isinstance(rex_channels, dict) else {})}\n"
    "                free_chat_keys = ('chat', 'general_chat', 'general-chat', 'public_chat', 'survival', 'survival_chat')\n"
    "                free_chat_names = ('الدردشة العامة', 'دردشة-ماينكرافت', 'البقاء', 'survival', 'general-chat', 'public-chat')\n"
    "                free_chat_ids = {int(configured_ids.get(key, 0) or 0) for key in free_chat_keys}\n"
    "                for free_channel in tuple(guild.text_channels):\n"
    "                    name = free_channel.name.casefold()\n"
    "                    if free_channel.id not in free_chat_ids and not any(token in name for token in free_chat_names):\n"
    "                        continue\n"
    "                    if free_channel.slowmode_delay:\n"
    "                        await free_channel.edit(slowmode_delay=0, reason='REX: remove Slowmode from general and survival rooms')\n"
    "                        self.bot.logger.info('REX slowmode disabled in existing room %s (%s)', free_channel.name, free_channel.id)\n"
    "            except Exception:\n"
    "                self.bot.logger.exception('Could not remove Slowmode from existing REX community rooms in guild %s', guild.id)\n"
)
if "REX disabled startup Slowmode cleanup for existing community rooms." not in s:
    if ready_anchor in s:
        s = s.replace(ready_anchor, ready_anchor + startup_cleanup, 1)
    else:
        ready_pos = s.find("    async def on_ready(self):")
        loop_pos = s.find("        for guild in self.bot.guilds:\n", ready_pos)
        home_guard = "            if guild.id != home_guild_id:\n                continue\n"
        guard_pos = s.find(home_guard, loop_pos)
        if ready_pos < 0 or loop_pos < 0 or guard_pos < 0:
            raise RuntimeError("Could not find the REX startup guild scope for Slowmode cleanup")
        insert_at = guard_pos + len(home_guard)
        s = s[:insert_at] + startup_cleanup + s[insert_at:]

path.write_text(s, encoding="utf-8")
print("REX welcome, anti-invite, timeout audit, slowmode and level fixes applied.")

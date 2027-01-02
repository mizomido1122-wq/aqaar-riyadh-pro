from pathlib import Path

p = Path("/app/aqaar/cogs/game_community.py")
s = p.read_text(encoding="utf-8")


def once(old, new, label):
    global s
    count = s.count(old)
    if count == 0 and new in s:
        return
    if count != 1:
        raise RuntimeError(f"REX profile/adhkar patch anchor {label}: {count}")
    s = s.replace(old, new, 1)


# Remove source/credit wording from the actual adhkar artwork. Keep a clean
# chapter label in the footer; the dhikr itself is still visible on the image.
once(
    '    header = shape("أذكار من حصن المسلم")\n',
    '    header = shape("أذكار يومية")\n',
    "adhkar artwork header",
)
once(
    '    footer = shape(f"{chapter_title[:50]} • {background_credit}")\n',
    '    footer = shape(str(chapter_title or "أذكار يومية")[:60])\n',
    "adhkar artwork footer",
)

# The image already contains the dhikr. Repeat the same text in the bot's
# message/embed, with the repetition count directly beneath it; no source line.
start = s.find("    async def _post_next_adhkar(self, guild: discord.Guild) -> None:")
end = s.find("    async def _adhkar_scheduler_loop(", start)
if start < 0 or end < 0:
    raise RuntimeError("REX adhkar posting method bounds missing")
post_method = r'''    async def _post_next_adhkar(self, guild: discord.Guild) -> None:
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        channel_id = int(config.get("adhkar_channel_id", 0) or 0) if isinstance(config, dict) else 0
        channel = guild.get_channel(channel_id) if channel_id else None
        if not isinstance(channel, discord.TextChannel):
            raise RuntimeError("قناة الأذكار غير موجودة.")
        quote, chapter_title, repeat = await self._fetch_next_adhkar(guild.id)
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        cursor = int(config.get("adhkar_cursor", 0) or 0) if isinstance(config, dict) else 0
        photo, credit = await self._load_adhkar_photo(cursor)
        image_bytes = await asyncio.to_thread(
            make_adhkar_quote_card,
            quote,
            chapter_title,
            photo,
            credit,
        )
        filename = "x-smb-adhkar.jpg"
        dhikr_text = str(quote or "").strip()
        if len(dhikr_text) > 3600:
            dhikr_text = dhikr_text[:3590].rstrip() + "…"
        try:
            repeat_count = max(1, int(repeat))
        except (TypeError, ValueError):
            repeat_count = 1
        repeat_label = (
            "مرة واحدة" if repeat_count == 1
            else f"{repeat_count} مرات"
        )
        embed = discord.Embed(
            title=f"🕌 {str(chapter_title or 'ذكر يومي')[:220]}",
            description=(
                f"**الذكر:**\n{dhikr_text}\n\n"
                f"🔁 **التكرار: {repeat_label}**"
            ),
            colour=discord.Colour(0x176B5B),
        )
        embed.set_image(url=f"attachment://{filename}")
        embed.set_footer(text="مساعد السيرفر X SMB • أذكار يومية")
        await channel.send(
            embed=embed,
            file=discord.File(io.BytesIO(image_bytes), filename=filename),
            allowed_mentions=discord.AllowedMentions.none(),
        )

'''
s = s[:start] + post_method + s[end:]

# Give the bot the requested account name and rotate one short activity phrase
# every minute. The phrases are short so Discord's profile stays readable.
once(
    '        self._adhkar_tasks: dict[int, asyncio.Task] = {}\n',
    '        self._adhkar_tasks: dict[int, asyncio.Task] = {}\n'
    '        self._rex_activity_task: asyncio.Task | None = None\n',
    "profile activity task state",
)

cog_unload_end = '        self._adhkar_tasks.clear()\n'
once(
    cog_unload_end,
    cog_unload_end +
    '        if self._rex_activity_task is not None and not self._rex_activity_task.done():\n'
    '            self._rex_activity_task.cancel()\n'
    '            await asyncio.gather(self._rex_activity_task, return_exceptions=True)\n'
    '        self._rex_activity_task = None\n',
    "profile activity task cleanup",
)

on_ready_marker = "    async def on_ready(self):\n"
profile_logic = r'''        # X SMB profile: update account name and rotate a short status every minute.
        requested_bot_name = "مساعد السيرفر X SMB"
        try:
            if self.bot.user is not None and self.bot.user.name != requested_bot_name:
                await self.bot.user.edit(username=requested_bot_name)
                self.bot.logger.info("Updated Discord bot profile name to %s", requested_bot_name)
        except (discord.Forbidden, discord.HTTPException):
            self.bot.logger.warning("Discord did not allow changing the bot profile name")

        if self._rex_activity_task is None or self._rex_activity_task.done():
            self._rex_activity_task = asyncio.create_task(
                self._rex_profile_status_rotation(),
                name="rex-profile-status-rotation",
            )
'''
if "X SMB profile: update account name" not in s:
    ready_pos = s.find(on_ready_marker)
    if ready_pos < 0:
        raise RuntimeError("Could not locate the GameCommunityCog on_ready method")
    loop_pos = s.find("        for guild in self.bot.guilds:\n", ready_pos)
    if loop_pos < 0:
        raise RuntimeError("Could not locate the guild loop within on_ready")
    s = s[:loop_pos] + profile_logic + s[loop_pos:]
rotation_method = r'''    async def _rex_profile_status_rotation(self) -> None:
        phrases = (
            "مساعد السيرفر X SMB",
            "جاهز للمساعدة",
            "نحافظ على مجتمعكم",
            "REX • متصل",
        )
        index = 0
        while not self.bot.is_closed():
            try:
                await self.bot.change_presence(
                    status=discord.Status.online,
                    activity=discord.CustomActivity(name=phrases[index % len(phrases)]),
                )
            except discord.HTTPException:
                self.bot.logger.warning("Could not rotate the REX bot profile status")
            index += 1
            await asyncio.sleep(60)

'''
if "async def _rex_profile_status_rotation" not in s:
    if on_ready_marker not in s:
        raise RuntimeError("Could not find on_ready insertion point for profile status rotation")
    s = s.replace(on_ready_marker, rotation_method + on_ready_marker, 1)

p.write_text(s, encoding="utf-8")
print("Applied REX adhkar text/repetition layout and X SMB bot profile.")

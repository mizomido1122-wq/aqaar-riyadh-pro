from pathlib import Path

path = Path("/app/aqaar/cogs/game_community.py")
s = path.read_text(encoding="utf-8")


def once(old, new, label):
    global s
    count = s.count(old)
    if count == 0 and new in s:
        return
    if count != 1:
        raise RuntimeError(f"REX Quran patch anchor {label}: {count}")
    s = s.replace(old, new, 1)


quran_view = r'''
class RexQuranControlsView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    async def _allowed(self, interaction):
        return await RexAdminPanelView(self.bot)._authorized(interaction)

    @discord.ui.button(
        label="تشغيل القرآن كاملاً",
        emoji="▶️",
        style=discord.ButtonStyle.success,
        custom_id="rex:quran:start",
    )
    async def start_quran(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message(
                "تشغيل التلاوة وإيقافها للإدارة فقط.", ephemeral=True
            )
        hub = await self.bot.db.get_setting(interaction.guild.id, "minecraft_hub_config", {})
        hub = dict(hub) if isinstance(hub, dict) else {}
        hub["quran_autoplay_enabled"] = True
        await self.bot.db.set_setting(interaction.guild.id, "minecraft_hub_config", hub)
        cog = self.bot.get_cog("GameCommunityCog")
        if cog is None:
            return await interaction.response.send_message("وحدة الصوت غير جاهزة.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            started = await cog._start_rex_quran_player(interaction.guild)
            await interaction.followup.send(
                "✅ بدأ تشغيل القرآن سورة بعد سورة." if started
                else "حدد روم القرآن الصوتي أولاً.",
                ephemeral=True,
            )
        except Exception as exc:
            self.bot.logger.exception("REX Quran start button failed")
            await interaction.followup.send(f"تعذر تشغيل القرآن: {str(exc)[:150]}", ephemeral=True)

    @discord.ui.button(
        label="إيقاف التلاوة",
        emoji="⏹️",
        style=discord.ButtonStyle.danger,
        custom_id="rex:quran:stop",
    )
    async def stop_quran(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message(
                "تشغيل التلاوة وإيقافها للإدارة فقط.", ephemeral=True
            )
        hub = await self.bot.db.get_setting(interaction.guild.id, "minecraft_hub_config", {})
        hub = dict(hub) if isinstance(hub, dict) else {}
        hub["quran_autoplay_enabled"] = False
        await self.bot.db.set_setting(interaction.guild.id, "minecraft_hub_config", hub)
        cog = self.bot.get_cog("GameCommunityCog")
        if cog:
            await cog._stop_rex_quran_player(interaction.guild)
        await interaction.response.send_message("تم إيقاف التلاوة.", ephemeral=True)


'''
if "class RexQuranControlsView" not in s:
    marker = "class RexCommunityRoomsView(discord.ui.View):"
    if marker not in s:
        raise RuntimeError("REX community rooms class missing")
    s = s.replace(marker, quran_view + "\n" + marker, 1)

# Initialize a background task per server.
once(
    '        self._prayer_tasks: dict[int, asyncio.Task] = {}\n',
    '        self._prayer_tasks: dict[int, asyncio.Task] = {}\n'
    '        self._quran_tasks: dict[int, asyncio.Task] = {}\n',
    "Quran task registry",
)

# Register persistent Quran controls when the cog loads.
once(
    '        self.bot.add_view(RexStatusPanelView(self.bot))\n',
    '        self.bot.add_view(RexStatusPanelView(self.bot))\n'
    '        self.bot.add_view(RexQuranControlsView(self.bot))\n',
    "persistent Quran controls",
)

# Cancel the Quran task on unload.
once(
    '        self._prayer_tasks.clear()\n',
    '        self._prayer_tasks.clear()\n'
    '        quran_tasks = tuple(self._quran_tasks.values())\n'
    '        for task in quran_tasks:\n'
    '            task.cancel()\n'
    '        if quran_tasks:\n'
    '            await asyncio.gather(*quran_tasks, return_exceptions=True)\n'
    '        self._quran_tasks.clear()\n',
    "Quran task cleanup",
)

quran_methods = r'''    async def _start_rex_quran_player(self, guild: discord.Guild) -> bool:
        hub = await self.bot.db.get_setting(guild.id, "minecraft_hub_config", {})
        hub = dict(hub) if isinstance(hub, dict) else {}
        rex_config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        rex_config = rex_config if isinstance(rex_config, dict) else {}

        candidate_ids = []
        keys = ("quran", "quran_voice", "quran_voice_channel_id", "quran_voice_id", "quran_channel_id")
        for config in (hub, rex_config):
            channels = config.get("channels", {})
            channels = channels if isinstance(channels, dict) else {}
            for key in keys:
                value = channels.get(key) or config.get(key)
                try:
                    channel_id = int(value or 0)
                except (TypeError, ValueError):
                    channel_id = 0
                if channel_id and channel_id not in candidate_ids:
                    candidate_ids.append(channel_id)

        voice_channel = None
        for channel_id in candidate_ids:
            candidate = guild.get_channel(channel_id)
            if isinstance(candidate, discord.VoiceChannel):
                voice_channel = candidate
                break
        if voice_channel is None:
            voice_channel = next(
                (
                    channel for channel in guild.voice_channels
                    if any(word in channel.name.casefold() for word in ("القرآن", "القران", "quran"))
                ),
                None,
            )
        if voice_channel is None:
            self.bot.logger.warning(
                "REX Quran auto-start skipped: no Quran voice room found in guild %s",
                guild.id,
            )
            return False
        if hub.get("quran_autoplay_enabled") is False:
            self.bot.logger.info("REX Quran autoplay is disabled in guild %s", guild.id)
            return False

        channels = hub.get("channels", {})
        channels = dict(channels) if isinstance(channels, dict) else {}
        if int(channels.get("quran", 0) or 0) != voice_channel.id:
            channels["quran"] = voice_channel.id
            hub["channels"] = channels
            await self.bot.db.set_setting(guild.id, "minecraft_hub_config", hub)

        old = self._quran_tasks.get(guild.id)
        if old is not None and not old.done():
            return True
        self._quran_tasks[guild.id] = asyncio.create_task(
            self._rex_quran_player_loop(guild.id, voice_channel.id),
            name=f"rex-quran-{guild.id}",
        )
        self.bot.logger.info(
            "REX Quran auto-start queued guild=%s channel=%s",
            guild.id, voice_channel.id,
        )
        return True

    async def _stop_rex_quran_player(self, guild: discord.Guild) -> None:
        task = self._quran_tasks.pop(guild.id, None)
        if task is not None and not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        hub = await self.bot.db.get_setting(guild.id, "minecraft_hub_config", {})
        hub = hub if isinstance(hub, dict) else {}
        channels = hub.get("channels", {}) if isinstance(hub.get("channels"), dict) else {}
        quran_id = int(channels.get("quran", 0) or 0)
        voice_client = guild.voice_client
        if (
            voice_client is not None
            and voice_client.is_connected()
            and voice_client.channel is not None
            and voice_client.channel.id == quran_id
        ):
            if voice_client.is_playing() or voice_client.is_paused():
                voice_client.stop()
            try:
                await voice_client.disconnect(force=True)
            except (discord.Forbidden, discord.HTTPException):
                pass

    async def _rex_quran_player_loop(self, guild_id: int, voice_channel_id: int) -> None:
        surah_number = 1
        while True:
            voice_client = None
            try:
                guild = self.bot.get_guild(guild_id)
                if guild is None:
                    return
                hub = await self.bot.db.get_setting(guild_id, "minecraft_hub_config", {})
                hub = hub if isinstance(hub, dict) else {}
                if not hub.get("quran_autoplay_enabled", True):
                    return
                voice_channel = guild.get_channel(voice_channel_id)
                if not isinstance(voice_channel, discord.VoiceChannel):
                    self.bot.logger.warning(
                        "REX Quran voice room %s no longer exists", voice_channel_id
                    )
                    return
                voice_client = await self.connect_rex_voice(guild, voice_channel)
                if voice_client.is_playing() or voice_client.is_paused():
                    await asyncio.sleep(5)
                    continue

                audio_url = (
                    "https://cdn.islamic.network/quran/audio-surah/128/"
                    f"ar.alafasy/{surah_number}.mp3"
                )
                source = discord.FFmpegPCMAudio(
                    audio_url,
                    before_options=(
                        "-nostdin -reconnect 1 -reconnect_streamed 1 "
                        "-reconnect_at_eof 1 -reconnect_delay_max 5 -rw_timeout 20000000"
                    ),
                    options="-vn -sn -dn -loglevel warning",
                )
                loop = asyncio.get_running_loop()
                finished = asyncio.Event()
                playback_error = {}

                def after_play(error):
                    if error is not None:
                        playback_error["error"] = str(error)
                    loop.call_soon_threadsafe(finished.set)

                voice_client.play(source, after=after_play)
                self.bot.logger.info(
                    "REX Quran playback started guild=%s surah=%s channel=%s",
                    guild_id, surah_number, voice_channel_id,
                )
                hub["quran_last_surah"] = surah_number
                await self.bot.db.set_setting(guild_id, "minecraft_hub_config", hub)
                try:
                    await asyncio.wait_for(finished.wait(), timeout=4 * 60 * 60)
                except asyncio.TimeoutError:
                    if voice_client.is_playing():
                        voice_client.stop()
                    self.bot.logger.warning(
                        "REX Quran surah %s exceeded playback safety window", surah_number
                    )
                    await asyncio.sleep(8)
                    continue
                if playback_error:
                    self.bot.logger.error(
                        "REX Quran playback error guild=%s surah=%s: %s",
                        guild_id, surah_number, playback_error["error"],
                    )
                    await asyncio.sleep(10)
                    continue
                self.bot.logger.info(
                    "REX Quran playback finished guild=%s surah=%s",
                    guild_id, surah_number,
                )
                surah_number = (surah_number % 114) + 1
                await asyncio.sleep(1)
            except asyncio.CancelledError:
                if voice_client is not None and voice_client.is_connected():
                    if voice_client.is_playing() or voice_client.is_paused():
                        voice_client.stop()
                raise
            except Exception:
                self.bot.logger.exception(
                    "REX Quran continuous playback failed for guild %s surah %s",
                    guild_id, surah_number,
                )
                await asyncio.sleep(15)


    @commands.Cog.listener("on_ready")
    async def _rex_quran_ready_listener(self):
        self.bot.logger.info(
            "REX Quran startup scan started for %s connected guilds",
            len(self.bot.guilds),
        )
        for guild in list(self.bot.guilds):
            try:
                await self._start_rex_quran_player(guild)
            except Exception:
                self.bot.logger.exception(
                    "REX Quran startup scan failed for guild %s", guild.id
                )

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel):
        if not isinstance(channel, discord.VoiceChannel):
            return
        name = channel.name.casefold()
        if not any(word in name for word in ("القرآن", "القران", "quran")):
            return
        await asyncio.sleep(4)
        try:
            await self._start_rex_quran_player(channel.guild)
        except Exception:
            self.bot.logger.exception(
                "REX Quran auto-start after voice room creation failed in guild %s",
                channel.guild.id,
            )

'''
on_ready_marker = "    async def on_ready(self):\n"
if "async def _rex_quran_player_loop" not in s:
    if s.count(on_ready_marker) != 1:
        raise RuntimeError("REX on_ready anchor is missing or ambiguous")
    s = s.replace(on_ready_marker, quran_methods + on_ready_marker, 1)

# Restore Quran playback in every connected guild, before any home-guild-only work.
ready_pos = s.find(on_ready_marker)
loop_anchor = "        for guild in self.bot.guilds:\n"
loop_pos = s.find(loop_anchor, ready_pos)
if ready_pos < 0 or loop_pos < 0:
    raise RuntimeError("Could not locate the GameCommunityCog on_ready guild loop")
startup_block = (
    "            # REX Quran auto-start scan: all guilds, not only the home guild.\n"
    "            try:\n"
    "                await self._start_rex_quran_player(guild)\n"
    "            except Exception:\n"
    "                self.bot.logger.exception('Could not restore REX Quran playback in guild %s', guild.id)\n"
)
if "REX Quran auto-start scan: all guilds" not in s:
    insert_at = loop_pos + len(loop_anchor)
    s = s[:insert_at] + startup_block + s[insert_at:]

path.write_text(s, encoding="utf-8")
print("REX continuous Quran audio and persistent playback controls applied.")

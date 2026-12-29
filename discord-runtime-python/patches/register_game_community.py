from pathlib import Path

bot_file = Path("/app/aqaar/bot.py")
source = bot_file.read_text(encoding="utf-8")
extension = '    "aqaar.cogs.game_community",\n'
if extension not in source:
    marker = '    "aqaar.cogs.onboarding",\n'
    if marker not in source:
        raise RuntimeError("Could not find extension registration list")
    source = source.replace(marker, marker + extension, 1)

marker = '        self._self_role_views_registered: set[int] = set()\n'
if "self._guild_command_sync_complete" not in source:
    if marker not in source:
        raise RuntimeError("Could not find bot initialization marker")
    source = source.replace(marker, marker + '        self._guild_command_sync_complete: set[int] = set()\n', 1)

if "self._guild_command_sync_complete" not in source:
    old = """    async def on_ready(self) -> None:
        self.logger.info("Connected as %s | guilds=%s", self.user, len(self.guilds))
        for guild in self.guilds:
            await self._restore_self_role_view(guild)
"""
    new = """    async def on_ready(self) -> None:
        self.logger.info("Connected as %s | guilds=%s", self.user, len(self.guilds))
        for guild in self.guilds:
            if guild.id not in self._guild_command_sync_complete:
                try:
                    self.tree.copy_global_to(guild=guild)
                    synced = await self.tree.sync(guild=guild)
                    self._guild_command_sync_complete.add(guild.id)
                    self.logger.info("Synced %s application commands to guild %s", len(synced), guild.id)
                except Exception:
                    self.logger.exception("Could not sync commands to guild %s", guild.id)
            await self._restore_self_role_view(guild)
"""
    if old not in source:
        raise RuntimeError("Could not find on_ready handler")
    source = source.replace(old, new, 1)

bot_file.write_text(source, encoding="utf-8")
print("Registered game community extension.")

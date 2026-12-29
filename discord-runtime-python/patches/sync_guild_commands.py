from pathlib import Path

bot_file = Path("/app/aqaar/bot.py")
source = bot_file.read_text(encoding="utf-8")

old_init = "        self._self_role_views_registered: set[int] = set()\n"
new_init = (
    old_init
    + "        self._guild_command_sync_complete: set[int] = set()\n"
)
if "self._guild_command_sync_complete" not in source:
    if old_init not in source:
        raise RuntimeError("Could not find bot role-view init point")
    source = source.replace(old_init, new_init, 1)

old_ready = """    async def on_ready(self) -> None:
        self.logger.info("Connected as %s | guilds=%s", self.user, len(self.guilds))
        for guild in self.guilds:
            await self._restore_self_role_view(guild)
"""
new_ready = """    async def on_ready(self) -> None:
        self.logger.info("Connected as %s | guilds=%s", self.user, len(self.guilds))
        for guild in self.guilds:
            if guild.id not in self._guild_command_sync_complete:
                try:
                    self.tree.copy_global_to(guild=guild)
                    synced = await self.tree.sync(guild=guild)
                    self._guild_command_sync_complete.add(guild.id)
                    self.logger.info(
                        "Synced %s application commands to guild %s",
                        len(synced),
                        guild.id,
                    )
                except Exception:
                    self.logger.exception(
                        "Could not sync application commands to guild %s",
                        guild.id,
                    )
            await self._restore_self_role_view(guild)
"""
if new_ready not in source:
    if old_ready not in source:
        raise RuntimeError("Could not find bot on_ready block")
    source = source.replace(old_ready, new_ready, 1)

bot_file.write_text(source, encoding="utf-8")
print("Added immediate per-guild application command sync.")

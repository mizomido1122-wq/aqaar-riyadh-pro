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
    raise RuntimeError("Could not register command sync state")

# Keep the Python command tree available to handle interactions, but only
# publish the commands that the owner has currently enabled in Discord.
if "self._aqar_command_sync_filter_installed = True" not in source:
    import_anchor = "import discord\n"
    if "from discord.http import Route\n" not in source:
        if import_anchor in source:
            source = source.replace(
                import_anchor,
                import_anchor + "from discord.http import Route\n",
                1,
            )
        else:
            source = "from discord.http import Route\n" + source

    command_sync_anchor = '        self._guild_command_sync_complete: set[int] = set()\n'
    wrapper = '''        self._aqar_command_sync_filter_installed = True
        self._aqar_command_sync_busy = False
        _aqar_original_tree_sync = self.tree.sync

        async def _aqar_dashboard_selected_sync(guild=None):
            if self._aqar_command_sync_busy:
                return await _aqar_original_tree_sync(guild=guild)
            self._aqar_command_sync_busy = True
            removed_commands = []
            try:
                application_id = getattr(self, "application_id", None)
                if not application_id and self.user is not None:
                    application_id = self.user.id
                if not application_id:
                    return []

                route = Route(
                    "GET",
                    "/applications/{application_id}/commands",
                    application_id=application_id,
                )
                remote_commands = await self.http.request(route)
                if not isinstance(remote_commands, list):
                    self.logger.error(
                        "Discord returned an invalid global command list; skipping sync to preserve dashboard settings"
                    )
                    return []

                active_names = {
                    str(item.get("name"))
                    for item in remote_commands
                    if isinstance(item, dict) and item.get("name")
                }
                if guild is None:
                    # The AQAR dashboard is the source of truth for global commands.
                    # Do not let the Python tree overwrite or re-enable catalog entries.
                    self.logger.info(
                        "Preserved %s global application commands from the AQAR dashboard",
                        len(remote_commands),
                    )
                    return remote_commands

                global_names = {
                    command.name for command in self.tree.get_commands()
                }
                current_commands = self.tree.get_commands(guild=guild)
                for command in current_commands:
                    if command.name in global_names and command.name not in active_names:
                        self.tree.remove_command(command.name, guild=guild)
                        removed_commands.append(command)

                if not active_names:
                    self.logger.info(
                        "All AQAR application commands are disabled in the owner dashboard; no commands were re-published"
                    )
                    return []

                return await _aqar_original_tree_sync(guild=guild)
            except Exception:
                self.logger.exception(
                    "Could not read owner dashboard command selection; sync skipped to avoid re-enabling disabled commands"
                )
                return []
            finally:
                for command in removed_commands:
                    try:
                        self.tree.add_command(
                            command,
                            guild=guild,
                            override=True,
                        )
                    except Exception:
                        self.logger.exception(
                            "Could not restore in-memory command %s after filtered sync",
                            command.name,
                        )
                self._aqar_command_sync_busy = False

        self.tree.sync = _aqar_dashboard_selected_sync

'''
    if command_sync_anchor not in source:
        raise RuntimeError("Could not find the bot command sync state insertion point")
    source = source.replace(command_sync_anchor, command_sync_anchor + wrapper, 1)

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


# Ensure the newly-added preview command exists in Discord's global command list.
# This runs in the build patch against the real bot source, after the per-guild sync hook.
ready_anchor = '        self.logger.info("Connected as %s | guilds=%s", self.user, len(self.guilds))\n'
registration_block = """        # Publish /stay_breaks once, then respect later owner-dashboard toggles.
        if not getattr(self, "_aqar_stay_breaks_command_sync_initialized", False):
            try:
                registration_key = "aqar_stay_breaks_command_initialized"
                previously_registered = False
                for registered_guild in self.guilds:
                    if await self.db.get_setting(registered_guild.id, registration_key):
                        previously_registered = True
                        break
                if not previously_registered:
                    application_id = getattr(self, "application_id", None)
                    if not application_id and self.user is not None:
                        application_id = self.user.id
                    command = self.tree.get_command("stay_breaks")
                    if application_id and command is not None:
                        get_route = Route(
                            "GET",
                            "/applications/{application_id}/commands",
                            application_id=application_id,
                        )
                        remote_commands = await self.http.request(get_route)
                        if not isinstance(remote_commands, list):
                            raise RuntimeError("Discord returned an invalid global command list")
                        remote_names = {
                            str(item.get("name"))
                            for item in remote_commands
                            if isinstance(item, dict) and item.get("name")
                        }
                        if "stay_breaks" not in remote_names:
                            post_route = Route(
                                "POST",
                                "/applications/{application_id}/commands",
                                application_id=application_id,
                            )
                            await self.http.request(post_route, json=command.to_dict(self.tree))
                            self.logger.info("Registered new global application command /stay_breaks")
                        else:
                            self.logger.info("Global application command /stay_breaks already exists")
                        for registered_guild in self.guilds:
                            await self.db.set_setting(registered_guild.id, registration_key, True)
                    else:
                        self.logger.warning("Could not find /stay_breaks in the application command tree")
                self._aqar_stay_breaks_command_sync_initialized = True
            except Exception:
                self.logger.exception("Could not register /stay_breaks globally; will retry after restart")

        # Keep /welcome_image's options synchronized with the current handler.
        try:
            application_id = getattr(self, "application_id", None)
            if not application_id and self.user is not None:
                application_id = self.user.id
            command = self.tree.get_command("welcome_image")
            if application_id and command is not None:
                get_route = Route(
                    "GET",
                    "/applications/{application_id}/commands",
                    application_id=application_id,
                )
                remote_commands = await self.http.request(get_route)
                if not isinstance(remote_commands, list):
                    raise RuntimeError("Discord returned an invalid global command list")
                remote = next(
                    (
                        item for item in remote_commands
                        if isinstance(item, dict) and item.get("name") == "welcome_image"
                    ),
                    None,
                )
                payload = command.to_dict(self.tree)
                if remote and remote.get("id"):
                    patch_route = Route(
                        "PATCH",
                        "/applications/{application_id}/commands/{command_id}",
                        application_id=application_id,
                        command_id=str(remote["id"]),
                    )
                    await self.http.request(patch_route, json=payload)
                    self.logger.info("Updated global application command /welcome_image")
                else:
                    post_route = Route(
                        "POST",
                        "/applications/{application_id}/commands",
                        application_id=application_id,
                    )
                    await self.http.request(post_route, json=payload)
                    self.logger.info("Registered new global application command /welcome_image")
        except Exception:
            self.logger.exception("Could not synchronize /welcome_image globally")

        # Publish /orbs globally so the command is available in bot DMs.
        if not getattr(self, "_aqar_orbs_command_sync_initialized", False):
            try:
                application_id = getattr(self, "application_id", None)
                if not application_id and self.user is not None:
                    application_id = self.user.id
                command = self.tree.get_command("orbs")
                if application_id and command is not None:
                    get_route = Route(
                        "GET",
                        "/applications/{application_id}/commands",
                        application_id=application_id,
                    )
                    remote_commands = await self.http.request(get_route)
                    if not isinstance(remote_commands, list):
                        raise RuntimeError("Discord returned an invalid global command list")
                    remote = next(
                        (
                            item for item in remote_commands
                            if isinstance(item, dict) and item.get("name") == "orbs"
                        ),
                        None,
                    )
                    payload = command.to_dict(self.tree)
                    if remote and remote.get("id"):
                        patch_route = Route(
                            "PATCH",
                            "/applications/{application_id}/commands/{command_id}",
                            application_id=application_id,
                            command_id=str(remote["id"]),
                        )
                        await self.http.request(patch_route, json=payload)
                        self.logger.info("Updated global application command /orbs")
                    else:
                        post_route = Route(
                            "POST",
                            "/applications/{application_id}/commands",
                            application_id=application_id,
                        )
                        await self.http.request(post_route, json=payload)
                        self.logger.info("Registered global application command /orbs")
                    self._aqar_orbs_command_sync_initialized = True
                else:
                    self.logger.warning("Could not find /orbs in the application command tree")
            except Exception:
                self.logger.exception("Could not synchronize /orbs globally; will retry after restart")

        # Publish the Minecraft hub commands once; subsequent guild syncs still
        # follow the command names enabled in the owner dashboard.
        if not getattr(self, "_aqar_minecraft_commands_sync_initialized", False):
            try:
                application_id = getattr(self, "application_id", None)
                if not application_id and self.user is not None:
                    application_id = self.user.id
                if application_id:
                    get_route = Route(
                        "GET",
                        "/applications/{application_id}/commands",
                        application_id=application_id,
                    )
                    remote_commands = await self.http.request(get_route)
                    if not isinstance(remote_commands, list):
                        raise RuntimeError("Discord returned an invalid global command list")
                    post_route = Route(
                        "POST",
                        "/applications/{application_id}/commands",
                        application_id=application_id,
                    )
                    remote_by_name = {
                        str(item.get("name")): item
                        for item in remote_commands
                        if isinstance(item, dict) and item.get("name")
                    }
                    for command_name in (
                        "minecraft-setup", "minecraft-post", "minecraft-poster",
                        "rex-activate", "rex-diagnose", "rex-repair",
                        "delete_channels", "onboarding_minecraft",
                    ):
                        command = self.tree.get_command(command_name)
                        if command is None:
                            self.logger.warning(
                                "Minecraft command %s is missing from the command tree",
                                command_name,
                            )
                            continue
                        payload = command.to_dict(self.tree)
                        remote = remote_by_name.get(command_name)
                        if remote and remote.get("id"):
                            patch_route = Route(
                                "PATCH",
                                "/applications/{application_id}/commands/{command_id}",
                                application_id=application_id,
                                command_id=str(remote["id"]),
                            )
                            await self.http.request(patch_route, json=payload)
                            self.logger.info(
                                "Updated global application command /%s",
                                command_name,
                            )
                        else:
                            await self.http.request(post_route, json=payload)
                            self.logger.info(
                                "Registered new global application command /%s",
                                command_name,
                            )
                self._aqar_minecraft_commands_sync_initialized = True
            except Exception:
                self.logger.exception(
                    "Could not register Minecraft hub commands globally; will retry after restart"
                )

        # Register /font-channels explicitly and report its actual Discord API result.
        if not getattr(self, "_aqar_font_channels_command_sync_initialized", False):
            try:
                application_id = getattr(self, "application_id", None)
                if not application_id and self.user is not None:
                    application_id = self.user.id
                command = self.tree.get_command("font-channels")
                if not application_id or command is None:
                    self.logger.warning(
                        "Could not find /font-channels in the command tree"
                    )
                else:
                    get_route = Route(
                        "GET",
                        "/applications/{application_id}/commands",
                        application_id=application_id,
                    )
                    remote_commands = await self.http.request(get_route)
                    if not isinstance(remote_commands, list):
                        raise RuntimeError("Discord returned an invalid global command list")
                    remote = next(
                        (
                            item for item in remote_commands
                            if isinstance(item, dict)
                            and item.get("name") == "font-channels"
                        ),
                        None,
                    )
                    payload = command.to_dict(self.tree)
                    if remote and remote.get("id"):
                        patch_route = Route(
                            "PATCH",
                            "/applications/{application_id}/commands/{command_id}",
                            application_id=application_id,
                            command_id=str(remote["id"]),
                        )
                        await self.http.request(patch_route, json=payload)
                        self.logger.info(
                            "Updated global application command /font-channels"
                        )
                    else:
                        post_route = Route(
                            "POST",
                            "/applications/{application_id}/commands",
                            application_id=application_id,
                        )
                        await self.http.request(post_route, json=payload)
                        self.logger.info(
                            "Registered new global application command /font-channels"
                        )
                    self._aqar_font_channels_command_sync_initialized = True
            except Exception:
                self.logger.exception(
                    "Could not register /font-channels globally; will retry after restart"
                )
"""

if "self._aqar_stay_breaks_command_sync_initialized" not in source:
    if ready_anchor not in source:
        raise RuntimeError("Could not find on_ready command registration insertion point")
    source = source.replace(ready_anchor, ready_anchor + registration_block, 1)

bot_file.write_text(source, encoding="utf-8")
print("Registered game community extension.")

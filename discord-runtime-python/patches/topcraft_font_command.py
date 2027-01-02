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

path.write_text(source, encoding="utf-8")
print("Added owner-only /font-channels command.")

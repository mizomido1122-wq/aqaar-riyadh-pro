from pathlib import Path

path = Path("/app/aqaar/views.py")
source = path.read_text(encoding="utf-8")

def replace_once(old: str, new: str, label: str) -> None:
    global source
    if new in source:
        return
    if old not in source:
        raise RuntimeError(f"Ticket patch anchor was not found: {label}")
    if source.count(old) != 1:
        raise RuntimeError(f"Ticket patch anchor is duplicated: {label}")
    source = source.replace(old, new, 1)

replace_once(
    '            transcript = await _make_transcript(channel, self.bot.settings.max_message_history)\n',
    '            transcript = await _make_transcript(channel, self.bot.settings.max_message_history)\n'
    '            transcript.seek(0)\n'
    '            transcript_file = None\n',
    "transcript initialization",
)

replace_once(
    '            else:\n'
    '                transcript.seek(0)\n'
    '                await channel.send(file=discord.File(transcript, filename=f"{channel.name}-transcript.txt"))\n',
    '            else:\n'
    '                transcript.seek(0)\n'
    '                transcript_file = discord.File(\n'
    '                    transcript, filename=f"{channel.name}-transcript.txt"\n'
    '                )\n',
    "save fallback transcript for the closing user",
)

replace_once(
    '            await self.bot.db.close_ticket(channel.id)\n'
    '            await channel.edit(name=f"closed-{channel.name}"[:95], reason="إغلاق التذكرة")\n'
    '            await channel.send(f"تم إغلاق التذكرة بواسطة {interaction.user.mention}. تم حفظ نسخة المحادثة في السجلات.")\n'
    '            await interaction.followup.send("تم إغلاق التذكرة وحفظ نسخة المحادثة.", ephemeral=True)\n',
    '            await self.bot.db.close_ticket(channel.id)\n'
    '            await channel.delete(reason=f"Ticket deleted by {interaction.user}")\n'
    '            if transcript_file is not None:\n'
    '                await interaction.followup.send(\n'
    '                    "✅ تم حذف غرفة التذكرة وإرفاق نسخة المحادثة هنا.",\n'
    '                    file=transcript_file, ephemeral=True,\n'
    '                )\n'
    '            else:\n'
    '                await interaction.followup.send(\n'
    '                    "✅ تم حذف غرفة التذكرة وحفظ نسخة المحادثة في قناة السجلات.",\n'
    '                    ephemeral=True,\n'
    '                )\n',
    "delete ticket channel after transcript",
)


source = source.replace(
    '            await channel.delete(reason=f"Ticket deleted by {interaction.user}")\n',
    '            rating_target = next((target for target in channel.overwrites if isinstance(target, discord.Member) and not target.bot), None)\n'
    '            if rating_target is None and isinstance(interaction.user, discord.Member):\n'
    '                rating_target = interaction.user\n'
    '            await channel.delete(reason=f"Ticket deleted by {interaction.user}")\n',
    1,
)
source = source.replace(
    '            else:\n'
    '                await interaction.followup.send(\n'
    '                    "✅ تم حذف غرفة التذكرة وحفظ نسخة المحادثة في قناة السجلات.",\n'
    '                    ephemeral=True,\n'
    '                )\n',
    '            else:\n'
    '                await interaction.followup.send(\n'
    '                    "✅ تم حذف غرفة التذكرة وحفظ نسخة المحادثة في قناة السجلات.",\n'
    '                    ephemeral=True,\n'
    '                )\n'
    '            if rating_target is not None:\n'
    '                try:\n'
    '                    await rating_target.send(\n'
    '                        "🎫 أُغلقت تذكرتك في سيرفر REX.\\nشكراً لتواصلك معنا، قيّم تجربتك بالضغط على عدد النجوم:",\n'
    '                        view=RexPrivateTicketRatingView(self.bot, interaction.guild_id, channel.id, rating_target.id),\n'
    '                    )\n'
    '                except (discord.Forbidden, discord.HTTPException):\n'
    '                    self.bot.logger.info("Ticket rating DM unavailable for member %s", rating_target.id)\n',
    1,
)
rating_class = r"""
class RexPrivateTicketRatingView(discord.ui.View):
    def __init__(self, bot, guild_id, ticket_id, user_id):
        super().__init__(timeout=86400)
        self.bot, self.guild_id, self.ticket_id, self.user_id = bot, guild_id, ticket_id, user_id
        for score in range(1, 6):
            button = discord.ui.Button(
                label=str(score), emoji="⭐", style=discord.ButtonStyle.primary,
                custom_id=f"rex:ticket-rating:{ticket_id}:{score}",
            )
            button.callback = self._callback(score)
            self.add_item(button)

    def _callback(self, score):
        async def submit(interaction):
            if interaction.user.id != self.user_id:
                return await interaction.response.send_message("هذا التقييم لصاحب التذكرة فقط.")
            rows = await self.bot.db.get_setting(self.guild_id, "rex_ticket_ratings", [])
            rows = list(rows) if isinstance(rows, list) else []
            rows.append({
                "ticket_id": self.ticket_id, "user_id": self.user_id, "rating": score,
                "created_at": discord.utils.utcnow().isoformat(),
            })
            await self.bot.db.set_setting(self.guild_id, "rex_ticket_ratings", rows[-200:])
            guild = self.bot.get_guild(self.guild_id)
            if guild:
                cfg = await self.bot.db.get_setting(self.guild_id, "rex_setup_config", {})
                cfg = cfg if isinstance(cfg, dict) else {}
                log = guild.get_channel(int(cfg.get("mod_log_channel_id", 0) or 0))
                if isinstance(log, discord.TextChannel):
                    embed = discord.Embed(
                        title="⭐ تقييم تذكرة REX",
                        description=f"العضو: {self.user_id}\nالتذكرة: {self.ticket_id}\nالتقييم: {'⭐' * score} ({score}/5)",
                        colour=discord.Colour(0xD4A64A),
                    )
                    await log.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
            await interaction.response.edit_message(
                content=f"شكراً لك! تم تسجيل تقييمك: {'⭐' * score} ({score}/5).", view=None
            )
        return submit
"""

source += "\n\n" + rating_class

path.write_text(source, encoding="utf-8")
print("Updated generic ticket close control: transcript is preserved, ticket channel is deleted.")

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

path.write_text(source, encoding="utf-8")
print("Updated generic ticket close control: transcript is preserved, ticket channel is deleted.")

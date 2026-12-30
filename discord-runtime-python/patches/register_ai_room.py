from pathlib import Path

ROOT = Path("/app")
MODULE = ROOT / "aqaar/cogs/ai_room.py"

module_source = '''from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

AI_ROOM_MARKER = "AQAR_AI_ROOM"
AI_ROOM_TOPIC = "اسأل هنا عن المعلومات العامة والتعلّم والمساعدة. يرد عقار الرياض تلقائياً."


class AIRoomCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @staticmethod
    async def _can_manage(interaction: discord.Interaction) -> bool:
        if interaction.guild is None:
            await interaction.response.send_message(
                "هذا الأمر يعمل داخل السيرفر فقط.", ephemeral=True
            )
            return False
        actor_permissions = getattr(interaction.user, "guild_permissions", None)
        if actor_permissions is None or not actor_permissions.manage_channels:
            await interaction.response.send_message(
                "تحتاج صلاحية إدارة القنوات لاستخدام هذا الأمر.", ephemeral=True
            )
            return False
        bot_permissions = getattr(interaction, "app_permissions", None)
        if bot_permissions is None or not bot_permissions.manage_channels:
            await interaction.response.send_message(
                "امنح البوت صلاحية Manage Channels ثم أعد المحاولة.", ephemeral=True
            )
            return False
        return True

    @app_commands.command(
        name="ai-room",
        description="إنشاء أو تفعيل غرفة الأسئلة بالذكاء الاصطناعي",
    )
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_channels=True)
    @app_commands.describe(channel="قناة نصية موجودة، أو اتركه فارغاً لإنشاء الغرفة تلقائياً")
    async def ai_room(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel | None = None,
    ) -> None:
        if not await self._can_manage(interaction):
            return
        guild = interaction.guild
        assert guild is not None

        target = channel
        if target is not None and target.guild.id != guild.id:
            await interaction.response.send_message(
                "اختر قناة من السيرفر الحالي.", ephemeral=True
            )
            return

        if target is None:
            target = next(
                (
                    item for item in guild.text_channels
                    if AI_ROOM_MARKER in (item.topic or "")
                ),
                None,
            )

        if target is None:
            target = next(
                (item for item in guild.text_channels if item.name == "اسأل-الذكاء"),
                None,
            )

        if target is None:
            target = await guild.create_text_channel(
                "اسأل-الذكاء",
                topic=f"{AI_ROOM_MARKER} | {AI_ROOM_TOPIC}",
                slowmode_delay=3,
                reason="إعداد غرفة المساعد الذكي من عقار الرياض",
            )
        else:
            old_topic = (target.topic or "").strip()
            if AI_ROOM_MARKER not in old_topic:
                new_topic = f"{old_topic} | {AI_ROOM_MARKER}" if old_topic else AI_ROOM_MARKER
            else:
                new_topic = old_topic
            await target.edit(
                topic=new_topic[:1024],
                slowmode_delay=3,
                reason="تفعيل غرفة المساعد الذكي من عقار الرياض",
            )

        await interaction.response.send_message(
            f"تم تفعيل غرفة المساعد الذكي: {target.mention}\\n"
            "يمكن للأعضاء كتابة أسئلتهم فيها مباشرة دون منشن البوت.",
            ephemeral=True,
        )

    @app_commands.command(
        name="ai-room-stop",
        description="إيقاف الرد التلقائي في غرفة الذكاء الاصطناعي",
    )
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_channels=True)
    @app_commands.describe(channel="الغرفة المطلوب إيقافها، أو اتركه فارغاً للبحث تلقائياً")
    async def ai_room_stop(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel | None = None,
    ) -> None:
        if not await self._can_manage(interaction):
            return
        guild = interaction.guild
        assert guild is not None

        target = channel
        if target is not None and target.guild.id != guild.id:
            await interaction.response.send_message(
                "اختر قناة من السيرفر الحالي.", ephemeral=True
            )
            return

        if target is None:
            target = next(
                (
                    item for item in guild.text_channels
                    if AI_ROOM_MARKER in (item.topic or "")
                ),
                None,
            )

        if target is None or AI_ROOM_MARKER not in (target.topic or ""):
            await interaction.response.send_message(
                "لم أجد غرفة مفعّلة للمساعد الذكي في هذا السيرفر.",
                ephemeral=True,
            )
            return

        parts = [
            part.strip()
            for part in (target.topic or "").split("|")
            if AI_ROOM_MARKER not in part
        ]
        await target.edit(
            topic=" | ".join(parts)[:1024],
            slowmode_delay=0,
            reason="إيقاف غرفة المساعد الذكي من عقار الرياض",
        )
        await interaction.response.send_message(
            f"تم إيقاف الرد التلقائي في {target.mention}. أصبحت القناة عادية.",
            ephemeral=True,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AIRoomCog(bot))
'''

compile(module_source, str(MODULE), "exec")
MODULE.parent.mkdir(parents=True, exist_ok=True)
MODULE.write_text(module_source, encoding="utf-8")

bot_file = ROOT / "aqaar/bot.py"
source = bot_file.read_text(encoding="utf-8")
extension_line = '    "aqaar.cogs.ai_room",\n'
if extension_line not in source:
    anchor = '    "aqaar.cogs.chat",\n'
    if anchor not in source:
        raise RuntimeError("Could not find the chat extension registration in aqaar/bot.py")
    source = source.replace(anchor, anchor + extension_line, 1)
    compile(source, str(bot_file), "exec")
    bot_file.write_text(source, encoding="utf-8")

print("Registered native /ai-room and /ai-room-stop handlers in the Discord.py command tree.")

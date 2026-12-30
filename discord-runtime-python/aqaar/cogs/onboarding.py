from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from ..onboarding import OnboardingStartView, QUESTIONS


class OnboardingCog(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_view(OnboardingStartView(self.bot))

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        # REX uses Discord's native server Onboarding and its own animated welcome card.
        # Suppress this older AQAR quiz prompt to prevent duplicate join messages.
        rex_config = await self.bot.db.get_setting(
            member.guild.id, "rex_setup_config", {}
        )
        if isinstance(rex_config, dict) and rex_config:
            return
        channel_id = await self.bot.db.get_setting(
            member.guild.id, "onboarding_panel_channel_id"
        )
        if not channel_id:
            return
        channel = member.guild.get_channel(int(channel_id))
        if not isinstance(channel, discord.TextChannel):
            return
        embed = discord.Embed(
            title=f"أهلاً بك في {member.guild.name}",
            description=(
                f"{member.mention}، أكمل أربعة أسئلة قصيرة لتخصيص تجربتك.\\n"
                "اضغط على زر البدء، وستظهر إجاباتك لك وحدك."
            ),
            colour=discord.Colour.blurple(),
        )
        try:
            await channel.send(
                content=member.mention,
                embed=embed,
                view=OnboardingStartView(self.bot),
                allowed_mentions=discord.AllowedMentions(
                    users=True, roles=False, everyone=False
                ),
            )
        except discord.Forbidden:
            self.bot.logger.warning(
                "Missing permission to post onboarding prompt in guild %s",
                member.guild.id,
            )
        except discord.HTTPException:
            self.bot.logger.exception(
                "Could not post onboarding prompt for member %s",
                member.id,
            )

    @app_commands.command(
        name="onboarding_setup",
        description="نشر أسئلة الانضمام التفاعلية المكونة من أربع مراحل",
    )
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_guild=True)
    async def onboarding_setup(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                "هذا الأمر يعمل داخل السيرفر فقط.", ephemeral=True
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        embed = discord.Embed(
            title="أهلاً بك | Welcome!",
            description=(
                "أجب عن أربعة أسئلة قصيرة لتخصيص تجربتك في السيرفر. "
                "ستظهر إجاباتك لك وحدك أثناء الاختيار، ويمكنك الرجوع للسؤال السابق.\n\n"
                "Answer four quick questions to personalize your server experience."
            ),
            colour=discord.Colour.blurple(),
        )
        embed.add_field(name="عدد الأسئلة", value=str(len(QUESTIONS)), inline=True)
        embed.add_field(name="اللغات", value="العربية وEnglish", inline=True)
        embed.set_footer(text="اضغط ابدأ الأسئلة لفتح النموذج الخاص بك")
        message_key = f"onboarding_panel_message:{channel.id}"
        message_id = await self.bot.db.get_setting(guild.id, message_key)
        panel_message = None
        if message_id:
            try:
                panel_message = await channel.fetch_message(int(message_id))
            except (discord.NotFound, discord.Forbidden, discord.HTTPException, ValueError):
                panel_message = None
        try:
            if panel_message is not None:
                await panel_message.edit(embed=embed, view=OnboardingStartView(self.bot))
                action = "تم تحديث لوحة الأسئلة الموجودة"
            else:
                panel_message = await channel.send(embed=embed, view=OnboardingStartView(self.bot))
                await self.bot.db.set_setting(guild.id, message_key, panel_message.id)
                action = "تم نشر لوحة الأسئلة"
            await self.bot.db.set_setting(guild.id, "onboarding_panel_channel_id", channel.id)
            await interaction.followup.send(
                f"{action} في {channel.mention}.", ephemeral=True
            )
        except discord.Forbidden:
            await interaction.followup.send(
                "لا أملك صلاحية إرسال الرسائل أو تضمين الروابط في هذه القناة.",
                ephemeral=True,
            )
        except discord.HTTPException as exc:
            await interaction.followup.send(
                f"تعذر نشر لوحة الأسئلة: {str(exc)[:300]}", ephemeral=True
            )

    @app_commands.command(
        name="onboarding_answers",
        description="عرض إجابات أسئلة الانضمام لعضو",
    )
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_guild=True)
    async def onboarding_answers(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
    ) -> None:
        record = await self.bot.db.get_setting(
            interaction.guild_id,
            f"onboarding_member:{member.id}",
        )
        if not isinstance(record, dict) or not isinstance(record.get("answers"), dict):
            await interaction.response.send_message(
                "لم يكمل هذا العضو أسئلة الانضمام بعد.", ephemeral=True
            )
            return
        answers = record["answers"]
        embed = discord.Embed(
            title=f"إجابات الانضمام: {member.display_name}",
            colour=discord.Colour.blurple(),
        )
        for question in QUESTIONS:
            chosen = set(answers.get(question["key"], []))
            labels = [
                option[0]
                for option in question["options"]
                if option[2] in chosen
            ]
            embed.add_field(
                name=question["ar"],
                value="، ".join(labels) if labels else "لا توجد إجابة",
                inline=False,
            )
        completed_at = record.get("completed_at")
        if completed_at:
            embed.set_footer(
                text=f"اكتملت الإجابات: {completed_at[:19].replace('T', ' ')} UTC"
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot) -> None:
    await bot.add_cog(OnboardingCog(bot))

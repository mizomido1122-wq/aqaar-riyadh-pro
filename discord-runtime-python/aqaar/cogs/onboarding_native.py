from __future__ import annotations

import secrets
import time

import discord
from discord import app_commands
from discord.ext import commands
from discord.http import Route


DISCORD_EPOCH_MS = 1420070400000


OPTION_CHANNEL_HINTS = {
    "Arabic": ["arabic", "ar-", "arab-", "عربي", "العربية"],
    "English": ["english", "en-", "eng-", "انجليزي", "الانجليزية"],
    "الألعاب": ["game", "gaming", "minecraft", "roblox", "لعب", "العاب", "قيمنق"],
    "الدردشة والمجتمع": ["general", "chat", "community", "عام", "دردشة", "المجتمع"],
    "الأخبار والإعلانات": ["announcement", "news", "خبر", "اخبار", "إعلان", "اعلان"],
    "الفعاليات والمسابقات": ["event", "contest", "competition", "فعاليات", "مسابقات"],
    "الدعم والمساعدة": ["support", "help", "ticket", "دعم", "مساعدة", "تذاكر"],
    "المحادثات الكتابية": ["general", "chat", "text", "عام", "دردشة", "كتابي"],
    "المحادثات الصوتية": ["voice", "stage", "صوت", "صوتي"],
    "المسابقات والتحديات": ["game", "contest", "competition", "مسابقة", "تحدي", "العاب"],
    "مساعدة الأعضاء": ["help", "support", "community", "مساعدة", "دعم"],
    "الإعلانات المهمة": ["announcement", "news", "announcements", "إعلان", "اعلان"],
    "الفعاليات": ["event", "فعاليات"],
    "السحوبات": ["giveaway", "giveaways", "سحب", "سحوبات"],
    "التحديثات والاستطلاعات": ["update", "poll", "updates", "استطلاع", "تحديث"],
}


def option_channels(
    guild: discord.Guild,
    default_channels: list[discord.TextChannel],
    title: str,
) -> list[str]:
    everyone = guild.default_role
    hints = OPTION_CHANNEL_HINTS.get(title, [])
    matches: list[discord.TextChannel] = []
    for channel in guild.text_channels:
        permissions = channel.permissions_for(everyone)
        if not permissions.view_channel:
            continue
        category_name = channel.category.name if channel.category else ""
        haystack = f"{channel.name} {category_name}".casefold()
        if any(hint.casefold() in haystack for hint in hints):
            matches.append(channel)

    matches.sort(key=lambda item: (item.position, item.id))
    if matches:
        return [str(channel.id) for channel in matches[:2]]

    fallback = next(
        (
            channel
            for channel in default_channels
            if any(word in channel.name.casefold() for word in ("general", "chat", "عام", "دردشة"))
        ),
        default_channels[0],
    )
    return [str(fallback.id)]


QUESTIONS = [
    {
        "title": "وش لغتك؟",
        "required": True,
        "single_select": False,
        "options": [
            ("Arabic", "محتوى وقنوات باللغة العربية", "🗣️"),
            ("English", "English channels and conversations", "🌐"),
        ],
    },
    {
        "title": "وش الأشياء اللي تهتم فيها؟",
        "required": True,
        "single_select": False,
        "options": [
            ("الألعاب", "الألعاب ومناقشاتها", "🎮"),
            ("الدردشة والمجتمع", "الدردشة والتعرّف على الأعضاء", "💬"),
            ("الأخبار والإعلانات", "الأخبار والإعلانات المهمة", "📢"),
            ("الفعاليات والمسابقات", "الفعاليات والمسابقات", "🏆"),
            ("الدعم والمساعدة", "المساعدة والدعم الفني", "🛟"),
        ],
    },
    {
        "title": "كيف تفضّل تشارك في السيرفر؟",
        "required": True,
        "single_select": False,
        "options": [
            ("المحادثات الكتابية", "المحادثات الكتابية", "⌨️"),
            ("المحادثات الصوتية", "المحادثات الصوتية", "🎙️"),
            ("المسابقات والتحديات", "الألعاب والتحديات", "🥇"),
            ("مساعدة الأعضاء", "مساعدة بقية الأعضاء", "🤝"),
        ],
    },
    {
        "title": "وش الإشعارات اللي تبي توصلك؟",
        "required": True,
        "single_select": False,
        "options": [
            ("الإعلانات المهمة", "الإعلانات المهمة", "📣"),
            ("الفعاليات", "الفعاليات والأنشطة", "🎉"),
            ("السحوبات", "السحوبات", "🎁"),
            ("التحديثات والاستطلاعات", "التحديثات والاستطلاعات", "🗳️"),
        ],
    },
]


def make_snowflake_factory():
    timestamp_ms = int(time.time() * 1000)
    random_bits = secrets.randbits(22)
    base = ((timestamp_ms - DISCORD_EPOCH_MS) << 22) | random_bits
    counter = 0

    def next_id() -> str:
        nonlocal counter
        counter += 1
        return str(base + counter)

    return next_id


def build_prompts(
    next_id,
    guild: discord.Guild,
    default_channels: list[discord.TextChannel],
    english_enabled: bool = True,
) -> list[dict]:
    prompts = []
    for question in QUESTIONS:
        options = []
        for title, description, emoji in question["options"]:
            if title == "English" and not english_enabled:
                continue
            associated_channels = option_channels(guild, default_channels, title)
            options.append({
                "id": next_id(),
                "title": title,
                "description": description,
                "emoji_name": emoji,
                "emoji_animated": False,
                "channel_ids": associated_channels,
                "role_ids": [],
            })
        prompts.append({
            "id": next_id(),
            "type": 0,
            "title": question["title"],
            "options": options,
            "single_select": question["single_select"],
            "required": question["required"],
            "in_onboarding": True,
        })
    return prompts


def choose_default_channels(guild: discord.Guild) -> list[discord.TextChannel]:
    everyone = guild.default_role
    visible = []
    for channel in guild.text_channels:
        perms = channel.permissions_for(everyone)
        if perms.view_channel:
            visible.append((channel, perms))

    visible.sort(key=lambda item: (item[0].position, item[0].id))
    writable = [channel for channel, perms in visible if perms.send_messages]
    read_only = [channel for channel, perms in visible if not perms.send_messages]

    selected = writable[:7]
    if len(selected) < 7:
        selected.extend(read_only[:7 - len(selected)])

    if len(selected) < 7 or sum(
        channel.permissions_for(everyone).send_messages for channel in selected
    ) < 5:
        return []
    return selected


class OnboardingCog(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot

    @app_commands.command(
        name="onboarding_setup",
        description="إنشاء أسئلة الانضمام الأصلية داخل إعدادات Discord",
    )
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_guild=True, manage_roles=True)
    @app_commands.describe(
        replace_existing="استبدال أسئلة Onboarding الحالية في السيرفر إذا كانت موجودة",
    )
    async def onboarding_setup(
        self,
        interaction: discord.Interaction,
        replace_existing: bool = False,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                "هذا الأمر يعمل داخل السيرفر فقط.", ephemeral=True
            )
            return

        if "COMMUNITY" not in guild.features:
            await interaction.response.send_message(
                "لا يمكن نشر أسئلة Discord الأصلية قبل تفعيل Community. "
                "افتح إعدادات السيرفر ثم Enable Community، وبعدها أعد الأمر.",
                ephemeral=True,
            )
            return

        bot_member = guild.get_member(self.bot.user.id) if self.bot.user else None
        if bot_member is None and self.bot.user is not None:
            try:
                bot_member = await guild.fetch_member(self.bot.user.id)
            except discord.HTTPException:
                bot_member = None

        if bot_member is None or not (
            bot_member.guild_permissions.manage_guild
            and bot_member.guild_permissions.manage_roles
        ):
            await interaction.response.send_message(
                "البوت يحتاج صلاحيتَي Manage Server وManage Roles في هذا السيرفر.",
                ephemeral=True,
            )
            return

        default_channels = choose_default_channels(guild)
        if len(default_channels) != 7:
            await interaction.response.send_message(
                "لم أجد 7 قنوات نصية ظاهرة للأعضاء، منها 5 قنوات تسمح لـ @everyone بالكتابة. "
                "أضف أو افتح صلاحيات القنوات المطلوبة ثم أعد المحاولة. لم أغيّر إعدادات السيرفر.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        get_route = Route("GET", "/guilds/{guild_id}/onboarding", guild_id=guild.id)
        try:
            current = await self.bot.http.request(get_route)
            existing_prompts = current.get("prompts", []) if isinstance(current, dict) else []
            owned_ids = set(await self.bot.db.get_setting(
                guild.id, "aqaar_native_onboarding_prompt_ids", []
            ))
            external_prompts = [
                prompt for prompt in existing_prompts
                if str(prompt.get("id")) not in owned_ids
            ]
            if external_prompts and not replace_existing:
                await interaction.followup.send(
                    f"يوجد بالفعل {len(external_prompts)} سؤال Onboarding في إعدادات Discord. "
                    "لم أستبدلها حفاظاً على إعداداتك. شغّل الأمر مع "
                    "replace_existing:true إذا كنت تقصد استبدال الأسئلة الحالية بالأربعة الجديدة.",
                    ephemeral=True,
                )
                return

            server_settings = await self.bot.db.get_setting(
                guild.id, "rex_setup_config", {}
            )
            english_enabled = not (
                isinstance(server_settings, dict)
                and server_settings.get("english_channels_enabled") is False
            )
            prompts = build_prompts(
                make_snowflake_factory(), guild, default_channels, english_enabled
            )
            if any(
                not option["channel_ids"] and not option["role_ids"]
                for prompt in prompts
                for option in prompt["options"]
            ):
                raise RuntimeError(
                    "Every onboarding option must link at least one channel or role."
                )

            payload = {
                "prompts": prompts,
                "default_channel_ids": [str(channel.id) for channel in default_channels],
                "enabled": True,
                "mode": 0,
            }
            put_route = Route("PUT", "/guilds/{guild_id}/onboarding", guild_id=guild.id)
            result = await self.bot.http.request(
                put_route,
                json=payload,
                reason="Configured native Discord onboarding with Aqaar Riyadh",
            )
            await self.bot.db.set_setting(
                guild.id,
                "aqaar_native_onboarding_prompt_ids",
                [str(prompt["id"]) for prompt in prompts],
            )
            confirmed_prompts = result.get("prompts", []) if isinstance(result, dict) else prompts
            await interaction.followup.send(
                "تم نشر الأسئلة الأربعة في **Onboarding الأصلي داخل Discord** وتفعيلها.\n"
                f"عدد الأسئلة المنشورة: **{len(confirmed_prompts)}**\n"
                f"القنوات الافتراضية: **{len(default_channels)}**\n"
                "ستظهر للأعضاء الجدد ضمن شاشة الانضمام، وليست رسالة في قناة.",
                ephemeral=True,
            )
        except discord.Forbidden:
            await interaction.followup.send(
                "رفض Discord التعديل. تأكد أن البوت يملك Manage Server وManage Roles، "
                "وأن منفّذ الأمر يملك الصلاحيتين أيضاً.",
                ephemeral=True,
            )
        except discord.HTTPException as exc:
            detail = getattr(exc, "text", "") or str(exc)
            self.bot.logger.exception(
                "Native Discord onboarding update failed for guild %s", guild.id
            )
            await interaction.followup.send(
                f"لم ينشر Discord الأسئلة. رمز الخطأ: HTTP {exc.status}, code {exc.code}. "
                f"التفاصيل: {detail[:700]}",
                ephemeral=True,
            )

    @app_commands.command(
        name="onboarding_status",
        description="عرض حالة أسئلة الانضمام الأصلية في Discord",
    )
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_guild=True)
    async def onboarding_status(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                "هذا الأمر يعمل داخل السيرفر فقط.", ephemeral=True
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        route = Route(
            "GET", "/guilds/{guild_id}/onboarding", guild_id=interaction.guild.id
        )
        try:
            result = await self.bot.http.request(route)
            prompts = result.get("prompts", [])
            default_channels = result.get("default_channel_ids", [])
            enabled = bool(result.get("enabled", False))
            lines = [
                f"الحالة: **{'مفعّل' if enabled else 'غير مفعّل'}**",
                f"عدد الأسئلة: **{len(prompts)}**",
                f"القنوات الافتراضية: **{len(default_channels)}**",
            ]
            for index, prompt in enumerate(prompts, start=1):
                lines.append(f"{index}. {prompt.get('title', 'بدون عنوان')}")
            await interaction.followup.send("\n".join(lines), ephemeral=True)
        except discord.HTTPException as exc:
            await interaction.followup.send(
                f"تعذر قراءة إعدادات Discord: HTTP {exc.status}, code {exc.code}.",
                ephemeral=True,
            )


async def setup(bot) -> None:
    await bot.add_cog(OnboardingCog(bot))

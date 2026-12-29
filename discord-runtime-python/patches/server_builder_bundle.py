from pathlib import Path

path = Path("/app/aqaar/views.py")
source = path.read_text(encoding="utf-8")

old = (
    '            embed = discord.Embed(\\n'
    '                title="اكتمل إعداد السيرفر",\\n'
)
new = (
    '            game_cog = self.cog.bot.get_cog("GameCommunityCog")\\n'
    '            if game_cog is None:\\n'
    '                result.setdefault("problems", []).append("تعذر تحميل أنظمة الإدارة والأمان.")\\n'
    '            else:\\n'
    '                try:\\n'
    '                    extra = await game_cog.apply_server_defaults(\\n'
    '                        interaction.guild, self.template_key\\n'
    '                    )\\n'
    '                    result.setdefault("problems", []).extend(extra.get("problems", []))\\n'
    '                except Exception as setup_error:\\n'
    '                    self.cog.bot.logger.exception("Additional server setup failed", exc_info=setup_error)\\n'
    '                    result.setdefault("problems", []).append(\\n'
    '                        f"تعذر تفعيل بعض الأنظمة الإضافية: {str(setup_error)[:180]}"\\n'
    '                    )\\n'
    '            embed = discord.Embed(\\n'
    '                title="اكتمل إعداد السيرفر",\\n'
)
if old not in source:
    raise RuntimeError("Could not locate /setup completion embed anchor")
if source.count(old) != 1:
    raise RuntimeError("The /setup completion embed anchor is duplicated")
source = source.replace(old, new, 1)

field_old = (
    '            embed.add_field(name="قنوات جديدة", value=str(result["created_channels"]), inline=True)\\n'
)
field_new = (
    '            embed.add_field(name="قنوات جديدة", value=str(result["created_channels"]), inline=True)\\n'
    '            embed.add_field(\\n'
    '                name="الأنظمة التي تم تجهيزها",\\n'
    '                value="أسئلة الدخول • التذاكر • حماية السبام وTimeout • لوحة الإدارة • صلاحيات البوت في الرومات",\\n'
    '                inline=False,\\n'
    '            )\\n'
)
if field_old not in source:
    raise RuntimeError("Could not locate /setup result summary fields")
source = source.replace(field_old, field_new, 1)

path.write_text(source, encoding="utf-8")
print("Integrated join onboarding, security, room permissions and admin panel into /setup confirmation.")

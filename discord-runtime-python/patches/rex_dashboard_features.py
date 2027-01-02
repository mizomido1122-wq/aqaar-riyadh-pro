from pathlib import Path
import re

def rep(text, old, new, label):
    n = text.count(old)
    if n == 0 and new in text:
        return text
    if n != 1:
        raise RuntimeError(f"REX patch anchor {label}: {n}")
    return text.replace(old, new, 1)

p = Path("/app/aqaar/cogs/game_community.py")
s = p.read_text(encoding="utf-8")

extra = r'''
def make_rex_welcome_sound() -> bytes:
    """Short original block-footstep sound. Discord sends it as a playable attachment."""
    import math, struct, wave
    rate, duration = 22050, 1.0
    samples = []
    for i in range(int(rate * duration)):
        t, value = i / rate, 0.0
        for n, start in enumerate((0.05, 0.31, 0.59, 0.83)):
            x = t - start
            if 0 <= x <= 0.18:
                env = math.exp(-x * 20)
                value += env * (.48 * math.sin(2 * math.pi * (88+n*7) * x)
                    + .17 * math.sin(2 * math.pi * (360+n*25) * x)
                    + .05 * math.sin(2 * math.pi * (1200+n*45) * x))
        value *= min(1, t*25) * min(1, max(0, (duration-t)*8))
        samples.append(struct.pack("<h", int(max(-1, min(1, value))*32767)))
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(rate)
        wav.writeframes(b"".join(samples))
    return out.getvalue()


class RexWelcomeSettingsView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=300); self.bot = bot

    async def _allowed(self, interaction):
        return await RexAdminPanelView(self.bot)._authorized(interaction)

    async def _cfg(self, guild):
        value = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        return dict(value) if isinstance(value, dict) else {}

    def _embed(self, guild, cfg):
        ch = guild.get_channel(int(cfg.get("welcome_channel_id", 0) or 0))
        state = lambda k: "🟢 يعمل" if cfg.get(k, True) else "🔴 متوقف"
        e = discord.Embed(title="👋 صفحة إعداد الترحيب | مساعد REX", description=(
            f"**روم الترحيب:** {ch.mention if isinstance(ch, discord.TextChannel) else 'غير محدد'}\n"
            f"**الترحيب في السيرفر:** {state('welcome_enabled')}\n"
            f"**رسالة الترحيب الخاصة:** {state('welcome_dm_enabled')}\n"
            f"**صوت الحركة:** {state('welcome_sound_enabled')}\n\n"
            "الصورة المتحركة تعرض صورة العضو واسمه، والنص والمنشن يظهران خارج الصورة.\n"
            "لتغيير خلفية GIF ارفع ملفاً من أمر /welcome_image."
        ), colour=discord.Colour(0x7652D6))
        e.set_footer(text="REX • Welcome Control")
        return e

    async def _refresh(self, interaction):
        await interaction.response.edit_message(embed=self._embed(interaction.guild, await self._cfg(interaction.guild)), view=self)

    @discord.ui.button(label="اختيار روم الترحيب", emoji="📍", style=discord.ButtonStyle.primary, row=0)
    async def choose_channel(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("هذه الصفحة للإدارة فقط.", ephemeral=True)
        await interaction.response.send_message("اختر روم الترحيب:", view=RexWelcomeChannelPickerView(self.bot), ephemeral=True)

    @discord.ui.button(label="تشغيل/إيقاف ترحيب السيرفر", emoji="👋", style=discord.ButtonStyle.success, row=1)
    async def toggle_public(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("هذه الصفحة للإدارة فقط.", ephemeral=True)
        cfg = await self._cfg(interaction.guild); cfg["welcome_enabled"] = not cfg.get("welcome_enabled", True)
        await self.bot.db.set_setting(interaction.guild.id, "rex_setup_config", cfg); await self._refresh(interaction)

    @discord.ui.button(label="تشغيل/إيقاف الخاص", emoji="✉️", style=discord.ButtonStyle.success, row=1)
    async def toggle_dm(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("هذه الصفحة للإدارة فقط.", ephemeral=True)
        cfg = await self._cfg(interaction.guild); cfg["welcome_dm_enabled"] = not cfg.get("welcome_dm_enabled", True)
        await self.bot.db.set_setting(interaction.guild.id, "rex_setup_config", cfg); await self._refresh(interaction)

    @discord.ui.button(label="تشغيل/إيقاف الصوت", emoji="🔊", style=discord.ButtonStyle.secondary, row=2)
    async def toggle_sound(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("هذه الصفحة للإدارة فقط.", ephemeral=True)
        cfg = await self._cfg(interaction.guild); cfg["welcome_sound_enabled"] = not cfg.get("welcome_sound_enabled", True)
        await self.bot.db.set_setting(interaction.guild.id, "rex_setup_config", cfg); await self._refresh(interaction)

    @discord.ui.button(label="معاينة الترحيب", emoji="🎞️", style=discord.ButtonStyle.success, row=2)
    async def preview(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("هذه الصفحة للإدارة فقط.", ephemeral=True)
        cfg = await self._cfg(interaction.guild)
        ch = interaction.guild.get_channel(int(cfg.get("welcome_channel_id", 0) or 0))
        if not isinstance(ch, discord.TextChannel):
            return await interaction.response.send_message("حدد روم الترحيب أولاً.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            cog = self.bot.get_cog("GameCommunityCog")
            bg = await cog._load_custom_welcome_background(ch) if cog else None
            if not bg: bg = await asyncio.to_thread(make_minecraft_welcome_background)
            avatar = await interaction.user.display_avatar.read()
            gif = await asyncio.to_thread(make_welcome_art, interaction.user, avatar, bg, None, interaction.guild.name)
            files = [discord.File(io.BytesIO(gif), filename="rex-welcome-preview.gif")]
            if cfg.get("welcome_sound_enabled", True):
                files.append(discord.File(io.BytesIO(await asyncio.to_thread(make_rex_welcome_sound)), filename="rex-welcome.wav"))
            msg = f"👋 أهلاً بك في سيرفر **{discord.utils.escape_markdown(interaction.guild.name)}**، {interaction.user.mention}!\n💜 نورت مجتمع REX، نتمنى لك مغامرة ممتعة."
            await interaction.followup.send(content=msg, files=files, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
        except Exception as exc:
            self.bot.logger.exception("REX welcome preview failed")
            await interaction.followup.send(f"تعذرت المعاينة: {str(exc)[:160]}", ephemeral=True)


class RexCommunityRoomsView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=300); self.bot = bot

    async def _allowed(self, interaction):
        return await RexAdminPanelView(self.bot)._authorized(interaction)

    async def _category(self, guild):
        return discord.utils.get(guild.categories, name="🕌・REX・المجتمع") or await guild.create_category("🕌・REX・المجتمع", reason="REX community rooms")

    async def _text(self, guild, category, name, topic):
        return discord.utils.get(category.text_channels, name=name) or await guild.create_text_channel(name, category=category, topic=topic, reason="REX community room")

    async def _hub(self, guild):
        data = await self.bot.db.get_setting(guild.id, "minecraft_hub_config", {})
        return dict(data) if isinstance(data, dict) else {}

    async def _panel(self, channel, message_id, embed, view):
        msg = None
        if message_id:
            try: msg = await channel.fetch_message(int(message_id))
            except (discord.NotFound, discord.Forbidden, discord.HTTPException, ValueError): pass
        if msg: await msg.edit(embed=embed, view=view)
        else: msg = await channel.send(embed=embed, view=view)
        return msg.id

    @discord.ui.button(label="إنشاء روم الأفكار", emoji="💡", style=discord.ButtonStyle.success, row=0)
    async def ideas(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("هذا الإجراء للإدارة فقط.", ephemeral=True)
        if not interaction.guild.me.guild_permissions.manage_channels:
            return await interaction.response.send_message("يحتاج REX صلاحية Manage Channels.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            g=interaction.guild; cat=await self._category(g); ch=await self._text(g,cat,"💡・الأفكار","أرسل فكرتك عبر زر إرسال اقتراح.")
            hub=await self._hub(g); channels=dict(hub.get("channels",{})); channels["suggestions"]=ch.id; hub["channels"]=channels
            hub["rex_ideas_panel_id"]=await self._panel(ch,hub.get("rex_ideas_panel_id"),discord.Embed(title="💡 صندوق أفكار REX",description="اضغط الزر لإرسال فكرة جديدة والتصويت على الأفكار.",colour=discord.Colour(0xD4A64A)),TopCraftSuggestionsView(self.bot))
            await self.bot.db.set_setting(g.id,"minecraft_hub_config",hub)
            await interaction.followup.send(f"✅ تم تجهيز روم الأفكار: {ch.mention}",ephemeral=True)
        except Exception as exc:
            self.bot.logger.exception("REX ideas room creation failed")
            await interaction.followup.send(f"تعذر إنشاء روم الأفكار: {str(exc)[:160]}",ephemeral=True)

    @discord.ui.button(label="إنشاء روم القرآن", emoji="📖", style=discord.ButtonStyle.success, row=0)
    async def quran(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("هذا الإجراء للإدارة فقط.",ephemeral=True)
        if not interaction.guild.me.guild_permissions.manage_channels:
            return await interaction.response.send_message("يحتاج REX صلاحية Manage Channels.",ephemeral=True)
        await interaction.response.defer(ephemeral=True,thinking=True)
        try:
            g=interaction.guild; cat=await self._category(g)
            text_ch=await self._text(g,cat,"📖・القرآن الكريم","تلاوات وطلبات تشغيل القرآن الكريم.")
            voice=discord.utils.get(cat.voice_channels,name="🔊・القرآن الكريم")
            if voice is None: voice=await g.create_voice_channel("🔊・القرآن الكريم",category=cat,reason="REX Quran voice room")
            hub=await self._hub(g); channels=dict(hub.get("channels",{})); channels["quran_text"]=text_ch.id; channels["quran"]=voice.id; hub["channels"]=channels
            hub["rex_quran_panel_id"]=await self._panel(text_ch,hub.get("rex_quran_panel_id"),discord.Embed(title="📖 القرآن الكريم",description=f"الغرفة الصوتية: {voice.mention}\nاضغط الزر لطلب تشغيل التلاوة من الإدارة.",colour=discord.Colour(0x176B5B)),TopCraftQuranRequestView(self.bot))
            await self.bot.db.set_setting(g.id,"minecraft_hub_config",hub)
            await interaction.followup.send(f"✅ تم إنشاء {text_ch.mention} و{voice.mention}.",ephemeral=True)
        except Exception as exc:
            self.bot.logger.exception("REX Quran rooms creation failed")
            await interaction.followup.send(f"تعذر إنشاء غرف القرآن: {str(exc)[:160]}",ephemeral=True)

    @discord.ui.button(label="إنشاء روم مواقيت الصلاة", emoji="🕌", style=discord.ButtonStyle.primary, row=1)
    async def prayer(self, interaction, button):
        if not await self._allowed(interaction):
            return await interaction.response.send_message("هذا الإجراء للإدارة فقط.",ephemeral=True)
        if not interaction.guild.me.guild_permissions.manage_channels:
            return await interaction.response.send_message("يحتاج REX صلاحية Manage Channels.",ephemeral=True)
        await interaction.response.defer(ephemeral=True,thinking=True)
        try:
            g=interaction.guild; cat=await self._category(g); ch=await self._text(g,cat,"🕌・مواقيت-الصلاة","تنبيهات مواقيت الصلاة بتوقيت الرياض.")
            hub=await self._hub(g); channels=dict(hub.get("channels",{})); channels["prayer_times"]=ch.id; hub["channels"]=channels
            hub["prayer_alerts_enabled"]=True; hub["prayer_city"]=hub.get("prayer_city") or "Riyadh"; hub["prayer_country"]=hub.get("prayer_country") or "Saudi Arabia"
            hub["rex_prayer_panel_id"]=await self._panel(ch,hub.get("rex_prayer_panel_id"),discord.Embed(title="🕌 مواقيت الصلاة",description="تنبيهات الفجر والظهر والعصر والمغرب والعشاء تُرسل تلقائياً حسب توقيت الرياض. يمكنك أيضاً نشر جدول يدوي.",colour=discord.Colour(0x176B5B)),TopCraftPrayerTimesView(self.bot))
            await self.bot.db.set_setting(g.id,"minecraft_hub_config",hub)
            cog=self.bot.get_cog("GameCommunityCog")
            if cog: await cog._start_rex_prayer_scheduler(g)
            await interaction.followup.send(f"✅ تم إنشاء روم الصلاة وتفعيل التنبيهات: {ch.mention}",ephemeral=True)
        except Exception as exc:
            self.bot.logger.exception("REX prayer room creation failed")
            await interaction.followup.send(f"تعذر إنشاء روم الصلاة: {str(exc)[:160]}",ephemeral=True)
'''
marker = "class RexAdminPanelView(discord.ui.View):"
if marker not in s: raise RuntimeError("RexAdminPanelView missing")
if "class RexWelcomeSettingsView" not in s: s=s.replace(marker,extra+"\n\n"+marker,1)

# Correct the old test command: show the member's name/avatar in the GIF, text outside.
a=s.find("    async def test_welcome("); b=s.find("    @discord.ui.button(",a)
if a<0 or b<0: raise RuntimeError("test_welcome callback missing")
method=r'''    async def test_welcome(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._authorized(interaction):
            return await interaction.response.send_message("هذا الزر للإدارة فقط.",ephemeral=True)
        cfg=await self.bot.db.get_setting(interaction.guild_id,"rex_setup_config",{})
        ch=interaction.guild.get_channel(int(cfg.get("welcome_channel_id",0) or 0))
        if not isinstance(ch,discord.TextChannel):
            return await interaction.response.send_message("حدد روم الترحيب أولاً.",ephemeral=True)
        await interaction.response.defer(ephemeral=True,thinking=True)
        try:
            cog=self.bot.get_cog("GameCommunityCog")
            bg=await cog._load_custom_welcome_background(ch) if cog else None
            if not bg: bg=await asyncio.to_thread(make_minecraft_welcome_background)
            member=interaction.user; avatar=await member.display_avatar.read()
            gif=await asyncio.to_thread(make_welcome_art,member,avatar,bg,None,interaction.guild.name)
            content=f"👋 أهلاً بك في سيرفر **{discord.utils.escape_markdown(interaction.guild.name)}**، {member.mention}!\n💜 نورت مجتمع REX، وسعداء بانضمامك إلينا."
            files=[discord.File(io.BytesIO(gif),filename="rex-welcome-preview.gif")]
            if cfg.get("welcome_sound_enabled",True):
                files.append(discord.File(io.BytesIO(await asyncio.to_thread(make_rex_welcome_sound)),filename="rex-welcome.wav"))
            await ch.send(content=content,files=files,allowed_mentions=discord.AllowedMentions(users=True,roles=False,everyone=False))
            await interaction.followup.send(f"✅ تم نشر معاينة الترحيب في {ch.mention}.",ephemeral=True)
        except Exception as exc:
            self.bot.logger.exception("REX welcome preview failed")
            await interaction.followup.send(f"تعذر اختبار الترحيب: {str(exc)[:160]}",ephemeral=True)

'''
s=s[:a]+method+s[b:]

w_anchor='    @discord.ui.button(\n        label="تحديد روم الترحيب",'
w_button=r'''    @discord.ui.button(label="صفحة إعداد الترحيب",emoji="👋",style=discord.ButtonStyle.primary,custom_id="rex:admin:welcome_page",row=3)
    async def open_welcome_page(self,interaction,button):
        if not await self._authorized(interaction):
            return await interaction.response.send_message("هذه الصفحة للإدارة فقط.",ephemeral=True)
        cfg=await self.bot.db.get_setting(interaction.guild_id,"rex_setup_config",{})
        view=RexWelcomeSettingsView(self.bot)
        await interaction.response.send_message(embed=view._embed(interaction.guild,cfg if isinstance(cfg,dict) else {}),view=view,ephemeral=True)

'''
if "rex:admin:welcome_page" not in s: s=rep(s,w_anchor,w_button+w_anchor,"welcome settings button")
c_anchor='    @discord.ui.button(\n        label="إزالة رومات الإنجليزية",\n        style=discord.ButtonStyle.danger,\n        emoji="🇬🇧",\n        custom_id="rex:admin:remove_english",'
c_button=r'''    @discord.ui.button(label="إنشاء رومات المجتمع",emoji="🧩",style=discord.ButtonStyle.success,custom_id="rex:admin:community_rooms",row=2)
    async def open_community_rooms(self,interaction,button):
        if not await self._authorized(interaction):
            return await interaction.response.send_message("هذا الإجراء للإدارة فقط.",ephemeral=True)
        view=RexCommunityRoomsView(self.bot)
        e=discord.Embed(title="🧩 غرف مجتمع REX",description="اختر الغرف التي تريد إنشاءها:\n💡 الأفكار\n📖 القرآن الكريم نصياً وصوتياً\n🕌 مواقيت الصلاة والتنبيهات التلقائية",colour=discord.Colour(0x7652D6))
        await interaction.response.send_message(embed=e,view=view,ephemeral=True)

'''
if "rex:admin:community_rooms" not in s: s=rep(s,c_anchor,c_button+c_anchor,"community rooms button")

# Put welcome text above the member-specific animated image.
pat=re.compile(r"(?ms)^            welcome_text = \(\n.*?^            \)")
found=list(pat.finditer(s))
if len(found)!=1: raise RuntimeError(f"welcome text blocks found: {len(found)}")
new_text=r'''            welcome_text = (
                f"👋 أهلاً بك في سيرفر **{server_display_name}**، {member.mention}!\n"
                "💜 نورت مجتمع REX، وسعداء بانضمامك إلينا.\n"
                "🎮 جهّز أدواتك وابدأ مغامرتك معنا!\n\n"
                f"🏆 أنت العضو رقم **{member_number}**."
            )'''
m=found[0]; s=s[:m.start()]+new_text+s[m.end():]
s=rep(s,'            image_filename = f"welcome-background.{image_extension}"\n',
'''            image_filename = f"welcome-background.{image_extension}"
            welcome_sound = await asyncio.to_thread(make_rex_welcome_sound)
            def welcome_files():
                files=[discord.File(io.BytesIO(welcome_art),filename=image_filename)]
                if config.get("welcome_sound_enabled",True):
                    files.append(discord.File(io.BytesIO(welcome_sound),filename="rex-welcome.wav"))
                return files
''',"welcome sound file")
s=rep(s,'                    file=discord.File(io.BytesIO(welcome_art), filename=image_filename),\n','                    files=welcome_files(),\n',"public welcome files")
s=rep(s,'                        file=discord.File(\n                            io.BytesIO(welcome_art), filename=image_filename\n                        ),\n','                        files=welcome_files(),\n',"DM welcome files")
s=rep(s,'        if isinstance(welcome, discord.TextChannel):\n            # Discord updates member_count for the join event; use it for the\n','        if config.get("welcome_enabled", True) and isinstance(welcome, discord.TextChannel):\n            # Discord updates member_count for the join event; use it for the\n',"public welcome toggle")
s=rep(s,'                try:\n                    await member.send(\n                        content=welcome_text,\n','                if config.get("welcome_dm_enabled", True):\n                    try:\n                        await member.send(\n                            content=welcome_text,\n',"DM welcome toggle")
old_tail=r'''                        embed=card.copy(),
                        files=welcome_files(),
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                    self.bot.logger.info(
                        "REX animated welcome DM sent for member %s in guild %s",
                        member.id, member.guild.id,
                    )
                except (discord.Forbidden, discord.HTTPException):
                    self.bot.logger.info(
                        "REX animated welcome DM unavailable for member %s; public welcome was sent",
                        member.id,
                    )'''
new_tail=r'''                            embed=card.copy(),
                            files=welcome_files(),
                            allowed_mentions=discord.AllowedMentions.none(),
                        )
                        self.bot.logger.info(
                            "REX animated welcome DM sent for member %s in guild %s",
                            member.id, member.guild.id,
                        )
                    except (discord.Forbidden, discord.HTTPException):
                        self.bot.logger.info(
                            "REX animated welcome DM unavailable for member %s; public welcome was sent",
                            member.id,
                        )'''
s=rep(s,old_tail,new_tail,"DM welcome indentation")
p.write_text(s,encoding="utf-8")

# Automatic prayer-time announcements, using Aladhan Umm al-Qura timings for Riyadh.
s=p.read_text(encoding="utf-8")
s=rep(s,'        self._adhkar_tasks: dict[int, asyncio.Task] = {}\n',
       '        self._adhkar_tasks: dict[int, asyncio.Task] = {}\n        self._prayer_tasks: dict[int, asyncio.Task] = {}\n',"prayer task registry")
prayer=r'''    async def _start_rex_prayer_scheduler(self,guild):
        hub=await self.bot.db.get_setting(guild.id,"minecraft_hub_config",{})
        hub=hub if isinstance(hub,dict) else {}
        channels=hub.get("channels",{}) if isinstance(hub.get("channels"),dict) else {}
        cid=int(channels.get("prayer_times",0) or hub.get("prayer_channel_id",0) or 0)
        ch=guild.get_channel(cid) if cid else None
        old=self._prayer_tasks.get(guild.id)
        if old and not old.done(): old.cancel()
        if not hub.get("prayer_alerts_enabled",True) or not isinstance(ch,discord.TextChannel):
            self._prayer_tasks.pop(guild.id,None); return
        self._prayer_tasks[guild.id]=asyncio.create_task(self._rex_prayer_scheduler_loop(guild.id),name=f"rex-prayers-{guild.id}")

    async def _rex_prayer_scheduler_loop(self,guild_id):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        zone=ZoneInfo("Asia/Riyadh"); cached_date=None; timings={}; retry_after=0.0
        names={"Fajr":"الفجر","Dhuhr":"الظهر","Asr":"العصر","Maghrib":"المغرب","Isha":"العشاء"}
        while True:
            try:
                guild=self.bot.get_guild(guild_id)
                if guild is None: return
                hub=await self.bot.db.get_setting(guild_id,"minecraft_hub_config",{})
                hub=hub if isinstance(hub,dict) else {}
                channels=hub.get("channels",{}) if isinstance(hub.get("channels"),dict) else {}
                cid=int(channels.get("prayer_times",0) or hub.get("prayer_channel_id",0) or 0)
                ch=guild.get_channel(cid) if cid else None
                if not hub.get("prayer_alerts_enabled",True) or not isinstance(ch,discord.TextChannel):
                    await asyncio.sleep(60); continue
                now=datetime.now(zone); day=now.date().isoformat()
                if cached_date!=day and time.monotonic()>=retry_after:
                    url=f"https://api.aladhan.com/v1/timingsByCity/{now.strftime('%d-%m-%Y')}"
                    params={"city":str(hub.get("prayer_city") or "Riyadh")[:80],"country":str(hub.get("prayer_country") or "Saudi Arabia")[:80],"method":4}
                    timeout=aiohttp.ClientTimeout(total=12,connect=6)
                    async with aiohttp.ClientSession(timeout=timeout) as session:
                        async with session.get(url,params=params) as response:
                            if response.status!=200: raise RuntimeError(f"Prayer API HTTP {response.status}")
                            payload=await response.json(content_type=None)
                    raw=(((payload or {}).get("data") or {}).get("timings") or {})
                    timings={k:str(raw.get(k,"")).split(" ")[0] for k in names}
                    timings={k:v for k,v in timings.items() if re.fullmatch(r"\d{2}:\d{2}",v)}
                    if not timings: raise RuntimeError("Prayer API returned no timings")
                    cached_date=day
                sent=hub.get("rex_prayer_last_sent",{}); sent=dict(sent) if isinstance(sent,dict) else {}
                for key,name in names.items():
                    if timings.get(key)!=now.strftime("%H:%M") or sent.get(key)==day: continue
                    img=Image.new("RGB",(1000,420),(13,27,42)); draw=ImageDraw.Draw(img,"RGBA")
                    draw.rounded_rectangle((18,18,982,402),radius=32,fill=(20,54,64,255),outline=(214,180,104,255),width=8)
                    draw.text((500,175),_topcraft_shape_arabic(f"حان الآن وقت صلاة {name}"),font=_font(54),fill=(255,242,210,255),anchor="mm")
                    draw.text((500,270),now.strftime("%I:%M %p"),font=_font(38),fill=(225,197,126,255),anchor="mm")
                    draw.text((500,345),"REX • RIYADH",font=_font(22),fill=(190,220,216,255),anchor="mm")
                    buf=io.BytesIO(); img.save(buf,format="PNG",optimize=True); buf.seek(0)
                    embed=discord.Embed(title=f"🕌 حان الآن وقت صلاة {name}",description="تقبّل الله طاعتكم.",colour=discord.Colour(0x176B5B))
                    embed.set_image(url="attachment://rex-prayer-time.png")
                    await ch.send(content=f"🕌 حان الآن وقت صلاة **{name}**.",embed=embed,file=discord.File(buf,filename="rex-prayer-time.png"),allowed_mentions=discord.AllowedMentions.none())
                    sent[key]=day; hub["rex_prayer_last_sent"]=sent
                    await self.bot.db.set_setting(guild_id,"minecraft_hub_config",hub)
            except asyncio.CancelledError: raise
            except Exception:
                self.bot.logger.exception("REX prayer scheduler failed for guild %s",guild_id)
                retry_after=time.monotonic()+300
            await asyncio.sleep(25)

'''
footer='\n\nasync def setup(bot):\n    await bot.add_cog(GameCommunityCog(bot))'
if footer not in s: raise RuntimeError("GameCommunityCog setup footer missing")
if "_rex_prayer_scheduler_loop" not in s: s=s.replace(footer,"\n\n"+prayer+footer,1)
ready_pos=s.find("    async def on_ready(self):")
if ready_pos < 0:
    raise RuntimeError("GameCommunityCog on_ready is missing")
loop_pos=s.find("        for guild in self.bot.guilds:", ready_pos)
if loop_pos < 0:
    raise RuntimeError("on_ready guild loop is missing")
home_guard="            if guild.id != home_guild_id:\\n                continue\\n"
guard_pos=s.find(home_guard, loop_pos)
if guard_pos >= 0:
    insert_at=guard_pos+len(home_guard)
else:
    line_end=s.find("\\n", loop_pos)+1
    insert_at=line_end
prayer_start="            try:\\n                await self._start_rex_prayer_scheduler(guild)"
if prayer_start not in s[loop_pos:insert_at+900]:
    prayer_insert=("            try:\\n"
                   "                await self._start_rex_prayer_scheduler(guild)\\n"
                   "            except Exception:\\n"
                   "                self.bot.logger.exception(\\"Could not restore REX prayer scheduler for %s\\",guild.id)\\n")
    s=s[:insert_at]+prayer_insert+s[insert_at:]
s=rep(s,'        self._adhkar_tasks.clear()\n',
        '        self._adhkar_tasks.clear()\n        prayer_tasks=tuple(self._prayer_tasks.values())\n        for task in prayer_tasks: task.cancel()\n        if prayer_tasks: await asyncio.gather(*prayer_tasks,return_exceptions=True)\n        self._prayer_tasks.clear()\n',"cancel prayer scheduler")
s=rep(s,'        self.bot.add_view(ServerBuildAdminPanelView(self.bot))\n',
        '        self.bot.add_view(ServerBuildAdminPanelView(self.bot))\n        self.bot.add_view(TopCraftSuggestionsView(self.bot))\n        self.bot.add_view(TopCraftPrayerTimesView(self.bot))\n        self.bot.add_view(TopCraftQuranRequestView(self.bot))\n',"persistent community buttons")
p.write_text(s,encoding="utf-8")

# Ticket closure sends owner a private 1-5 star rating prompt.
vp=Path("/app/aqaar/views.py"); v=vp.read_text(encoding="utf-8")
rating=r'''
class RexPrivateTicketRatingView(discord.ui.View):
    def __init__(self,bot,guild_id,ticket_id,user_id):
        super().__init__(timeout=86400)
        self.bot,self.guild_id,self.ticket_id,self.user_id=bot,guild_id,ticket_id,user_id
        for score in range(1,6):
            button=discord.ui.Button(label=str(score),emoji="⭐",style=discord.ButtonStyle.primary,custom_id=f"rex:ticket-rating:{ticket_id}:{score}")
            button.callback=self._callback(score); self.add_item(button)
    def _callback(self,score):
        async def submit(interaction):
            if interaction.user.id!=self.user_id:
                return await interaction.response.send_message("هذا التقييم لصاحب التذكرة فقط.")
            rows=await self.bot.db.get_setting(self.guild_id,"rex_ticket_ratings",[])
            rows=list(rows) if isinstance(rows,list) else []
            rows.append({"ticket_id":self.ticket_id,"user_id":self.user_id,"rating":score,"created_at":discord.utils.utcnow().isoformat()})
            await self.bot.db.set_setting(self.guild_id,"rex_ticket_ratings",rows[-200:])
            guild=self.bot.get_guild(self.guild_id)
            if guild:
                cfg=await self.bot.db.get_setting(self.guild_id,"rex_setup_config",{})
                cfg=cfg if isinstance(cfg,dict) else {}
                log=guild.get_channel(int(cfg.get("mod_log_channel_id",0) or 0))
                if isinstance(log,discord.TextChannel):
                    e=discord.Embed(title="⭐ تقييم تذكرة REX",description=f"العضو: {self.user_id}\nالتذكرة: {self.ticket_id}\nالتقييم: {'⭐'*score} ({score}/5)",colour=discord.Colour(0xD4A64A))
                    await log.send(embed=e,allowed_mentions=discord.AllowedMentions.none())
            await interaction.response.edit_message(content=f"شكراً لك! تم تسجيل تقييمك: {'⭐'*score} ({score}/5).",view=None)
        return submit


'''
if "class RexPrivateTicketRatingView" not in v:
    if "class TicketCloseView" not in v: raise RuntimeError("TicketCloseView missing")
    v=v.replace("class TicketCloseView",rating+"class TicketCloseView",1)
v=rep(v,'            await channel.delete(reason=f"Ticket deleted by {interaction.user}")\n',
      '            rating_target=next((target for target in channel.overwrites if isinstance(target,discord.Member) and not target.bot),None)\n            if rating_target is None and isinstance(interaction.user,discord.Member): rating_target=interaction.user\n            await channel.delete(reason=f"Ticket deleted by {interaction.user}")\n',"ticket owner capture")
anchor=r'''            else:
                await interaction.followup.send(
                    "✅ تم حذف غرفة التذكرة وحفظ نسخة المحادثة في قناة السجلات.",
                    ephemeral=True,
                )
'''
dm=anchor+r'''            if rating_target is not None:
                try:
                    await rating_target.send(
                        "🎫 أُغلقت تذكرتك في سيرفر REX.\nشكراً لتواصلك معنا، قيّم تجربتك بالضغط على عدد النجوم:",
                        view=RexPrivateTicketRatingView(self.bot,interaction.guild_id,channel.id,rating_target.id),
                    )
                except (discord.Forbidden,discord.HTTPException):
                    self.bot.logger.info("Ticket rating DM unavailable for member %s",rating_target.id)
'''
v=rep(v,anchor,dm,"ticket DM rating")
vp.write_text(v,encoding="utf-8")
print("Patched REX welcome settings, community rooms, automatic prayer notifications and ticket DM star ratings.")

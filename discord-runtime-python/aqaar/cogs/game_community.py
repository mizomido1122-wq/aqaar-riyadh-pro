from __future__ import annotations

import asyncio
import hashlib
import io
import json
import re
import sqlite3
import time
from urllib.parse import urlsplit
from collections import defaultdict, deque
from datetime import timedelta
from pathlib import Path

import aiohttp
import discord
from discord.http import Route
from discord import app_commands
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

REX = "REX"
ROLE_NAMES = {
    "owner": "👑・مالك السيرفر",
    "admin": "🛡️・إدارة السيرفر",
    "moderator": "🔨・مشرف",
    "pvp": "⚔️・مقاتل",
    "war": "🔥・محارب",
    "member": "👤・عضو",
    "language_ar": "🌐・العربية",
    "language_en": "🌐・English",
    "edition_bedrock": "🧱・Bedrock",
    "edition_java": "☕・Java",
    "device_mobile": "📱・جوال",
    "device_pc": "🖥️・PC",
    "device_console": "🎮・Console",
    "creator": "📸・صانع محتوى",
}
OLD_ROLE_NAMES = {
    "admin": ["REX • Admin"],
    "moderator": ["REX • Moderator"],
    "pvp": ["REX • PvP", "⚔️・لاعب PvP"],
    "war": ["REX • Warrior"],
    "member": ["REX • Member"],
}
CATEGORY_EMOJIS = {
    "01 • START HERE":"🧭", "02 • COMMUNITY":"💬", "03 • SURVIVAL & WAR":"⚔️",
    "04 • SUPPORT":"🎫", "05 • STAFF ONLY":"🛡️",
}
AR_CATEGORY_NAMES = {
    "01 • START HERE":"البداية والتعريف",
    "02 • COMMUNITY":"المجتمع",
    "03 • SURVIVAL & WAR":"البقاء والحروب",
    "04 • SUPPORT":"الدعم والتذاكر",
    "05 • STAFF ONLY":"الإدارة",
}
TEXT_EMOJIS = {
    "welcome":"👋", "rules":"📜", "announcements":"📢", "server-guide":"🧭",
    "general-chat":"💬", "introductions":"🙋", "media":"🖼️", "looking-for-team":"🤝",
    "marketplace":"🛒", "survival-chat":"🌲", "pvp-arena-chat":"⚔️", "war-planning":"🗺️",
    "war-results":"🏆", "alliances":"🛡️", "player-reports":"🚨",
    "open-a-ticket":"🎫", "suggestions":"💡", "staff-chat":"🔒", "mod-log":"📋",
    "join-leave-log":"📥", "admin-panel":"🎛️",
}
AR_TEXT_NAMES = {
    "welcome":"الترحيب", "rules":"القوانين", "announcements":"الإعلانات",
    "server-guide":"دليل السيرفر", "general-chat":"الدردشة العامة",
    "introductions":"التعريف بالأعضاء", "media":"الصور والمقاطع",
    "looking-for-team":"البحث عن فريق", "marketplace":"السوق",
    "survival-chat":"دردشة البقاء", "pvp-arena-chat":"ساحة القتال",
    "war-planning":"تخطيط الحروب", "war-results":"نتائج الحروب",
    "alliances":"التحالفات", "player-reports":"بلاغات اللاعبين",
    "open-a-ticket":"فتح تذكرة", "suggestions":"الاقتراحات",
    "staff-chat":"دردشة الإدارة", "mod-log":"سجل الإشراف",
    "join-leave-log":"سجل الدخول والخروج", "admin-panel":"لوحة الإدارة",
}
VOICE_EMOJIS = {"general-voice":"🔊", "pvp-voice":"⚔️", "war-room":"🏰"}
AR_VOICE_NAMES = {
    "general-voice":"الصوتية العامة",
    "pvp-voice":"صوتية القتال",
    "war-room":"غرفة الحرب",
}

CHANNELS = {
    "start": {
        "category": "01 • START HERE",
        "items": ["welcome"],
    },
    "community": {
        "category": "02 • COMMUNITY",
        "items": ["rules", "announcements", "server-guide", "general-chat", "introductions", "media", "looking-for-team", "marketplace"],
    },
    "pvp": {
        "category": "03 • SURVIVAL & WAR",
        "items": ["survival-chat", "pvp-arena-chat", "war-planning", "war-results", "alliances", "player-reports"],
    },
    "support": {
        "category": "04 • SUPPORT",
        "items": ["open-a-ticket", "suggestions"],
    },
    "staff": {
        "category": "05 • STAFF ONLY",
        "items": ["staff-chat", "mod-log", "join-leave-log", "admin-panel"],
    },
}
VOICE_CHANNELS = {
    "community": ("02 • COMMUNITY", ["general-voice"]),
    "pvp": ("03 • SURVIVAL & WAR", ["pvp-voice", "war-room"]),
}

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REGULAR_FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def _font(size: int, bold: bool = True):
    try:
        return ImageFont.truetype(FONT_PATH if bold else REGULAR_FONT_PATH, size)
    except OSError:
        return ImageFont.load_default()



def _load_rex_brand_asset(filename: str, size: tuple[int, int]) -> bytes | None:
    """Load an optimized branded image bundled beside this cog."""
    import base64
    from pathlib import Path
    try:
        asset_path = Path(__file__).with_name(filename)
        if not asset_path.is_file():
            return None
        raw = base64.b64decode(asset_path.read_text(encoding="ascii").strip(), validate=True)
        with Image.open(io.BytesIO(raw)) as source:
            branded = ImageOps.fit(
                source.convert("RGB"),
                size,
                method=Image.Resampling.LANCZOS,
            )
        output = io.BytesIO()
        branded.save(output, format="PNG", optimize=True)
        return output.getvalue()
    except Exception:
        return None


def make_rex_art(size=(1024, 1024), player_name: str | None = None, avatar: bytes | None = None, use_custom_asset: bool = True) -> bytes:
    """Create REX's own pixel/PvP visual identity and member welcome cards."""
    if use_custom_asset and player_name is None and abs(size[0] - size[1]) <= 2:
        branded = _load_rex_brand_asset("rex-server-icon.jpg.b64", size)
        if branded:
            return branded
    w, h = size
    image = Image.new("RGB", size)
    pixels = image.load()
    for y in range(h):
        for x in range(w):
            nx = (x - w * .52) / max(1, w * .72)
            ny = (y - h * .46) / max(1, h * .8)
            glow = max(0.0, 1.0 - (nx * nx + ny * ny) ** .5)
            pixels[x, y] = (
                min(255, int(5 + 24 * glow + 8 * y / h)),
                min(255, int(7 + 9 * glow + 3 * y / h)),
                min(255, int(18 + 72 * glow + 25 * y / h)),
            )
    draw = ImageDraw.Draw(image, "RGBA")
    unit = min(w, h)

    # Premium metallic frames, corner filigree, glints and tiny star ornaments.
    for inset, alpha, width in ((0.035, 175, 5), (0.065, 95, 3), (0.105, 45, 2)):
        draw.rounded_rectangle(
            (w*inset, h*inset, w*(1-inset), h*(1-inset)),
            radius=int(unit*.055), outline=(255,190,76,alpha), width=max(1,int(unit*width/1024))
        )
    corner = max(18, int(unit*.075))
    for x,y,sx,sy in ((0,0,1,1),(w,0,-1,1),(0,h,1,-1),(w,h,-1,-1)):
        draw.line((x,y+sy*corner,x+sx*corner,y),fill=(164,112,255,230),width=max(2,unit//180))
    for i in range(30):
        sx=(i*137+43)%w
        sy=(i*83+29)%h
        r=max(2,unit//185)
        draw.ellipse((sx-r,sy-r,sx+r,sy+r),fill=(210,185,255,145))
    # Subtle pixel grid, floating blocks and arena light beams.
    step = max(24, unit // 22)
    for x in range(0, w, step):
        draw.line((x, 0, x, h), fill=(125, 95, 255, 12), width=1)
    for y in range(0, h, step):
        draw.line((0, y, w, y), fill=(125, 95, 255, 10), width=1)
    for i in range(9):
        bx = (i * 173 + 61) % w
        by = (i * 97 + 31) % h
        s = max(12, unit // (18 + i % 4))
        draw.rectangle((bx, by, bx + s, by + s), fill=(123, 75, 255, 28), outline=(183, 151, 255, 55), width=2)

    # Ornate royal medallion rings behind the REX shield.
    cx, cy = w * .5, h * (.43 if player_name else .48)
    radius = unit * (.27 if player_name else .32)
    for scale, alpha, width in ((1.27,48,2),(1.16,95,3),(1.08,130,2)):
        rr=radius*scale
        draw.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),outline=(255,190,76,alpha),width=max(1,unit*width//1024))
    for angle_index in range(24):
        import math
        theta=(math.tau*angle_index)/24
        orbit=radius*1.19
        px=cx+math.cos(theta)*orbit
        py=cy+math.sin(theta)*orbit
        dot=max(2,unit//190)
        draw.ellipse((px-dot,py-dot,px+dot,py+dot),fill=(255,208,125,150))
    # Angular arena crest, crowned in gold with crossed swords.
    shield = [
        (cx, cy - radius), (cx + radius * .78, cy - radius * .62),
        (cx + radius * .66, cy + radius * .30), (cx, cy + radius),
        (cx - radius * .66, cy + radius * .30), (cx - radius * .78, cy - radius * .62),
    ]
    draw.polygon(shield, fill=(10, 10, 29, 238), outline=(172, 128, 255, 245))
    draw.line(shield + [shield[0]], fill=(225, 190, 255, 190), width=max(2, unit // 180), joint="curve")
    draw.polygon(
        [(cx, cy - radius * .64), (cx + radius * .50, cy - radius * .35),
         (cx + radius * .40, cy + radius * .24), (cx, cy + radius * .66),
         (cx - radius * .40, cy + radius * .24), (cx - radius * .50, cy - radius * .35)],
        fill=(47, 25, 95, 240), outline=(112, 65, 220, 220)
    )
    draw.line((cx - radius * .52, cy + radius * .42, cx + radius * .52, cy + radius * .42),
              fill=(255, 186, 70, 235), width=max(3, unit // 90))
    draw.line((cx-radius*.48,cy-radius*.33,cx+radius*.48,cy+radius*.35),
              fill=(255,190,76,245),width=max(3,unit//100))
    draw.line((cx+radius*.48,cy-radius*.33,cx-radius*.48,cy+radius*.35),
              fill=(255,190,76,245),width=max(3,unit//100))
    crown = [(cx-radius*.34,cy-radius*.80),(cx-radius*.24,cy-radius*.98),
             (cx-radius*.08,cy-radius*.84),(cx,cy-radius*1.06),
             (cx+radius*.08,cy-radius*.84),(cx+radius*.24,cy-radius*.98),
             (cx+radius*.34,cy-radius*.80)]
    draw.polygon(crown,fill=(255,190,76,255),outline=(255,230,170,255))
    draw.rectangle((cx-radius*.34,cy-radius*.80,cx+radius*.34,cy-radius*.71),
                   fill=(183,112,32,255),outline=(255,220,140,255))

    title = "REX"
    title_font = _font(max(42, int(unit * (.22 if player_name else .30))))
    box = draw.textbbox((0, 0), title, font=title_font, stroke_width=max(2, unit // 160))
    draw.text((cx - (box[2] - box[0]) / 2, cy - (box[3] - box[1]) / 2 - box[1]),
              title, font=title_font, fill=(255, 255, 255, 255),
              stroke_width=max(2, unit // 160), stroke_fill=(95, 50, 210, 255))

    if player_name:
        # The member's Discord avatar is framed to match the REX shield.
        avatar_size = int(unit * .25)
        ax, ay = int(w * .12), int(h * .36)
        if avatar:
            try:
                with Image.open(io.BytesIO(avatar)) as source:
                    face = ImageOps.fit(source.convert("RGBA"), (avatar_size, avatar_size))
                mask = Image.new("L", (avatar_size, avatar_size), 0)
                ImageDraw.Draw(mask).ellipse((0, 0, avatar_size - 1, avatar_size - 1), fill=255)
                image.paste(face, (ax, ay), mask)
                draw = ImageDraw.Draw(image, "RGBA")
                draw.ellipse((ax - 5, ay - 5, ax + avatar_size + 5, ay + avatar_size + 5),
                             outline=(255, 190, 76, 255), width=max(4, unit // 120))
            except Exception:
                pass
        draw = ImageDraw.Draw(image, "RGBA")
        draw.text((w * .12, h * .76), "WELCOME TO REX", font=_font(max(22, unit // 19)),
                  fill=(255, 198, 92, 255))
        safe_name = (player_name or "PLAYER").strip()[:30]
        name_font = _font(max(18, unit // 25))
        while draw.textbbox((0, 0), safe_name, font=name_font)[2] > w * .73 and name_font.size > 14:
            name_font = _font(name_font.size - 2)
        draw.text((w * .12, h * .84), safe_name, font=name_font, fill=(245, 242, 255, 255))
        draw.text((w * .12, h * .92), "SURVIVAL  •  PvP  •  WARS", font=_font(max(13, unit // 38), False),
                  fill=(183, 151, 255, 255))
    else:
        subtitle = "SURVIVAL  •  PvP  •  WARS"
        subfont = _font(max(16, int(unit * .038)), False)
        sb = draw.textbbox((0, 0), subtitle, font=subfont)
        draw.text(((w - (sb[2] - sb[0])) / 2, h * .79), subtitle, font=subfont,
                  fill=(255, 195, 92, 255))
        draw.rounded_rectangle((w * .12, h * .09, w * .88, h * .91),
                               radius=int(unit * .07), outline=(158, 116, 255, 100), width=max(2, unit // 240))

    out = io.BytesIO()
    image.save(out, format="PNG", optimize=True)
    return out.getvalue()



def make_rex_bot_art(size=(1024, 1024)) -> bytes:
    """Create a distinct REX guardian portrait for the bot avatar."""
    branded = _load_rex_brand_asset("rex-bot-avatar.jpg.b64", size)
    if branded:
        return branded
    import math
    w, h = size
    unit = min(w, h)
    image = Image.new("RGB", size)
    pixels = image.load()
    for y in range(h):
        for x in range(w):
            nx = (x - w * .5) / max(1, w * .72)
            ny = (y - h * .43) / max(1, h * .78)
            glow = max(0.0, 1.0 - (nx * nx + ny * ny) ** .5)
            wave = .5 + .5 * math.sin((x + y * .7) / max(1, unit * .12))
            pixels[x, y] = (
                min(255, int(4 + 19 * glow + 3 * wave)),
                min(255, int(5 + 8 * glow + 2 * wave)),
                min(255, int(17 + 76 * glow + 13 * wave)),
            )
    draw = ImageDraw.Draw(image, "RGBA")
    cx, cy = w * .5, h * .49
    # Purple energy halo and fine gold orbital marks.
    for scale, alpha, width in ((.47, 55, 3), (.43, 105, 4), (.39, 75, 2)):
        rr = unit * scale
        draw.ellipse((cx-rr, cy-rr, cx+rr, cy+rr),
                     outline=(151, 76, 255, alpha), width=max(1, unit*width//1024))
    for i in range(36):
        a = math.tau * i / 36
        rr = unit * .445
        px, py = cx + math.cos(a)*rr, cy + math.sin(a)*rr
        r = max(2, unit//210)
        draw.ellipse((px-r, py-r, px+r, py+r), fill=(255, 195, 91, 175))
    # Royal hood silhouette.
    hood = [
        (cx, cy-unit*.47), (cx+unit*.30, cy-unit*.36),
        (cx+unit*.40, cy-unit*.06), (cx+unit*.34, cy+unit*.32),
        (cx+unit*.20, cy+unit*.43), (cx-unit*.20, cy+unit*.43),
        (cx-unit*.34, cy+unit*.32), (cx-unit*.40, cy-unit*.06),
        (cx-unit*.30, cy-unit*.36),
    ]
    draw.polygon(hood, fill=(7, 7, 23, 250), outline=(153, 83, 255, 255))
    draw.line(hood + [hood[0]], fill=(219, 176, 255, 205),
              width=max(3, unit//155), joint="curve")
    # Armoured face plate.
    face = [
        (cx-unit*.22, cy-unit*.20), (cx, cy-unit*.31),
        (cx+unit*.22, cy-unit*.20), (cx+unit*.18, cy+unit*.12),
        (cx, cy+unit*.28), (cx-unit*.18, cy+unit*.12),
    ]
    draw.polygon(face, fill=(16, 13, 39, 255), outline=(255, 194, 91, 235))
    # Glowing eyes with layered neon edges.
    for side in (-1, 1):
        ex = cx + side*unit*.115
        eye = [
            (ex-side*unit*.065, cy-unit*.055),
            (ex+side*unit*.065, cy-unit*.035),
            (ex+side*unit*.025, cy+unit*.012),
            (ex-side*unit*.045, cy+unit*.005),
        ]
        draw.polygon(eye, fill=(105, 35, 255, 240))
        draw.line(eye + [eye[0]], fill=(165, 222, 255, 255),
                  width=max(2, unit//190))
    # Mask and jaw armour.
    draw.polygon(
        [(cx-unit*.17,cy+unit*.09),(cx+unit*.17,cy+unit*.09),
         (cx+unit*.12,cy+unit*.23),(cx,cy+unit*.31),
         (cx-unit*.12,cy+unit*.23)],
        fill=(8, 10, 25, 255), outline=(118, 71, 226, 255)
    )
    for offset in (-.08, 0, .08):
        draw.line((cx+unit*offset,cy+unit*.14,cx+unit*offset*.55,cy+unit*.23),
                  fill=(255,194,91,190), width=max(2,unit//240))
    # Crown floating above the hood.
    crown = [
        (cx-unit*.25,cy-unit*.35),(cx-unit*.22,cy-unit*.49),
        (cx-unit*.10,cy-unit*.40),(cx,cy-unit*.53),
        (cx+unit*.10,cy-unit*.40),(cx+unit*.22,cy-unit*.49),
        (cx+unit*.25,cy-unit*.35),
    ]
    draw.polygon(crown, fill=(255,185,67,255), outline=(255,236,176,255))
    draw.rounded_rectangle((cx-unit*.25,cy-unit*.36,cx+unit*.25,cy-unit*.31),
                           radius=max(3,unit//80), fill=(172,103,36,255),
                           outline=(255,226,151,255), width=max(2,unit//220))
    jewel = unit*.035
    draw.polygon([(cx,cy-unit*.48),(cx+jewel,cy-unit*.43),
                  (cx,cy-unit*.38),(cx-jewel,cy-unit*.43)],
                 fill=(120,54,255,255), outline=(220,185,255,255))
    # Small REX plaque at the base, sized for Discord's circular crop.
    plate = (w*.27,h*.80,w*.73,h*.93)
    draw.rounded_rectangle(plate, radius=int(unit*.045),
                           fill=(5,6,20,235), outline=(255,192,87,235),
                           width=max(2,unit//180))
    title_font = _font(max(28,int(unit*.085)))
    box = draw.textbbox((0,0),"REX",font=title_font,stroke_width=max(1,unit//300))
    draw.text((cx-(box[2]-box[0])/2, h*.805-box[1]),"REX",
              font=title_font,fill=(255,250,240,255),
              stroke_width=max(1,unit//300),stroke_fill=(104,57,214,255))
    out = io.BytesIO()
    image.save(out, format="PNG", optimize=True)
    return out.getvalue()


def make_welcome_base(size=(900,390), player_name: str = "PLAYER",
                      avatar: bytes | None = None,
                      background: bytes | None = None,
                      welcome_message: str | None = None,
                      server_name: str | None = None) -> Image.Image:
    """Landscape welcome card using the owner's background plus the real member avatar and name."""
    w,h=size
    image=None
    if background:
        try:
            with Image.open(io.BytesIO(background)) as uploaded:
                image=ImageOps.fit(uploaded.convert("RGBA"),size)
            shade=Image.new("RGBA",size,(5,7,24,105))
            image=Image.alpha_composite(image,shade).convert("RGB")
        except Exception:
            image=None
    if image is None:
        image=Image.new("RGB",size)
        px=image.load()
        for y in range(h):
            for x in range(w):
                nx=(x-w*.55)/max(1,w*.72)
                ny=(y-h*.44)/max(1,h*.95)
                glow=max(0.0,1.0-(nx*nx+ny*ny)**.5)
                px[x,y]=(int(5+17*glow),int(7+12*glow),int(22+67*glow))
    d=ImageDraw.Draw(image,"RGBA")
    # Luxury double frame and corner filigree.
    d.rounded_rectangle((9,9,w-10,h-10),radius=28,outline=(255,192,88,230),width=5)
    d.rounded_rectangle((23,23,w-24,h-24),radius=22,outline=(164,112,255,165),width=2)
    for i in range(7):
        x=35+i*17
        d.line((x,30,x+14,18,x+28,30),fill=(255,205,123,160),width=2)
        d.line((w-x,30,w-x-14,18,w-x-28,30),fill=(255,205,123,160),width=2)
    # Avatar is large and unmistakable, with several metallic rings.
    side=int(h*.57)
    ax,ay=int(w*.105),int((h-side)/2)
    if avatar:
        try:
            with Image.open(io.BytesIO(avatar)) as src:
                face=ImageOps.fit(src.convert("RGBA"),(side,side))
            mask=Image.new("L",(side,side),0)
            ImageDraw.Draw(mask).ellipse((0,0,side-1,side-1),fill=255)
            image.paste(face,(ax,ay),mask)
        except Exception:
            d.ellipse((ax,ay,ax+side,ay+side),fill=(40,30,80,255))
    else:
        d.ellipse((ax,ay,ax+side,ay+side),fill=(40,30,80,255))
    d=ImageDraw.Draw(image,"RGBA")
    for inset,color,width in ((-9,(255,195,93,255),7),(-17,(177,127,255,235),3),(-25,(255,220,151,120),2)):
        d.ellipse((ax+inset,ay+inset,ax+side-inset,ay+side-inset),outline=color,width=width)
    # The owner chooses the server display name; the member name is always added separately.
    rx=int(w*.43)
    brand=(server_name or "REX").strip()[:40]
    brand_font=_font(max(22,int(h*.22)))
    while d.textbbox((0,0),brand,font=brand_font)[2] > w*.49 and getattr(brand_font,"size",22)>15:
        brand_font=_font(brand_font.size-2)
    d.text((rx,int(h*.19)),brand,font=brand_font,fill=(255,249,237,255),
           stroke_width=3,stroke_fill=(108,63,204,255))
    name=(player_name or "PLAYER").strip()[:32]
    name_font=_font(max(20,int(h*.105)))
    while d.textbbox((0,0),name,font=name_font)[2] > w*.49 and getattr(name_font,"size",20)>15:
        name_font=_font(name_font.size-2)
    d.rounded_rectangle((rx,int(h*.58),w*.93,int(h*.80)),radius=12,
                        fill=(7,8,27,210),outline=(255,192,88,225),width=2)
    d.text((rx+14,int(h*.605)),name,font=name_font,fill=(255,255,255,255))
    caption = (welcome_message or "نورت السيرفر!").strip()[:110]
    caption_font = _font(max(12, int(h*.043)), False)
    words = caption.split()
    caption_lines = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and d.textbbox((0, 0), candidate, font=caption_font)[2] > w*.49:
            caption_lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        caption_lines.append(current)
    for index, line in enumerate(caption_lines[:2]):
        d.text((rx, int(h*.845) + index*int(h*.052)), line,
               font=caption_font, fill=(255, 225, 164, 255),
               stroke_width=1, stroke_fill=(8, 8, 25, 230))
    return image


def make_rex_gif(size=(900, 390), player_name: str | None = None,
                 avatar: bytes | None = None, footer: str = "SURVIVAL  •  PvP  •  WARS",
                 background: bytes | None = None,
                 welcome_message: str | None = None,
                 server_name: str | None = None) -> bytes:
    """Create a visibly animated looping REX GIF and verify that multiple frames survived encoding."""
    if player_name and size[0] > size[1]:
        base=make_welcome_base(size,player_name,avatar,background,welcome_message,server_name)
    else:
        base=Image.open(io.BytesIO(make_rex_art(size))).convert("RGB")
    w,h=size
    if footer and not player_name:
        plaque=ImageDraw.Draw(base,"RGBA")
        y0=int(h*.84)
        plaque.rounded_rectangle((w*.10,y0,w*.90,h*.975),radius=int(min(size)*.025),
                                 fill=(5,6,22,238),outline=(255,190,76,255),width=max(2,min(size)//180))
        font=_font(max(13,int(min(size)*.031)),False)
        box=plaque.textbbox((0,0),footer,font=font)
        plaque.text(((w-(box[2]-box[0]))/2,y0+4-box[1]),footer,font=font,fill=(255,222,157,255))
    frames=[]
    import math
    for frame_no in range(16):
        phase=frame_no/15
        overlay=Image.new("RGBA",size,(0,0,0,0))
        glow=Image.new("RGBA",size,(0,0,0,0))
        gd=ImageDraw.Draw(glow,"RGBA")
        d=ImageDraw.Draw(overlay,"RGBA")
        # Bright moving energy slash with a broad glow and a sharp white-gold core.
        sweep_x=int(-w*.38+(w*1.76)*phase)
        slash=[(sweep_x,0),(sweep_x+w*.12,0),(sweep_x-w*.25,h),(sweep_x-w*.38,h)]
        gd.polygon(slash,fill=(150,94,255,155))
        glow=glow.filter(ImageFilter.GaussianBlur(radius=max(5,int(min(size)*.045))))
        overlay=Image.alpha_composite(glow,overlay)
        d=ImageDraw.Draw(overlay,"RGBA")
        d.polygon(slash,fill=(168,119,255,85))
        core_x=sweep_x+w*.045
        d.line((core_x,0,core_x-w*.27,h),fill=(255,225,165,220),width=max(3,min(size)//85))
        d.line((core_x+7,0,core_x-w*.27+7,h),fill=(255,255,255,155),width=max(1,min(size)//220))
        pulse=115+int(115*(.5+.5*math.sin(frame_no*math.pi/4)))
        d.rounded_rectangle((w*.025,h*.045,w*.975,h*.955),radius=int(min(size)*.05),
                            outline=(255,190,76,pulse),width=max(3,min(size)//105))
        # Moving sparks travel diagonally across the artwork.
        for i in range(22):
            x=(i*127+frame_no*43)%w
            y=(i*71+frame_no*27)%h
            r=max(2,min(size)//180)
            d.ellipse((x-r,y-r,x+r,y+r),fill=(255,224,166,220))
            if i%4==0:
                d.line((x-r*3,y,x+r*3,y),fill=(195,158,255,190),width=2)
                d.line((x,y-r*3,x,y+r*3),fill=(195,158,255,190),width=2)
        frames.append(Image.alpha_composite(base.convert("RGBA"),overlay).convert("RGB"))
    output=io.BytesIO()
    frames[0].save(output,format="GIF",save_all=True,append_images=frames[1:],
                   duration=105,loop=0,optimize=False,disposal=2)
    payload=output.getvalue()
    with Image.open(io.BytesIO(payload)) as check:
        if getattr(check,"n_frames",1)<2:
            raise RuntimeError("REX GIF encoder produced a static image instead of an animation")
    return payload



def make_minecraft_welcome_background(size=(900,390)) -> bytes:
    """Draw a Minecraft-inspired REX welcome scene when no custom background is uploaded."""
    w,h=size
    image=Image.new("RGB",size,(27,28,83))
    d=ImageDraw.Draw(image,"RGBA")
    for y in range(h):
        t=y/max(1,h-1)
        d.line((0,y,w,y),fill=(int(34-8*t),int(40-12*t),int(105-35*t),255))
    d.rectangle((w*.70,h*.08,w*.78,h*.27),fill=(220,218,255,255))
    for x,y in ((55,65),(230,35),(650,58),(790,110)):
        d.rectangle((x,y,x+54,y+15),fill=(126,106,194,190))
        d.rectangle((x+18,y-12,x+70,y+15),fill=(145,119,205,180))
    d.rectangle((w*.20,h*.36,w*.80,h*.88),fill=(44,43,75,255),outline=(104,91,150,255),width=4)
    d.rectangle((w*.34,h*.24,w*.66,h*.88),fill=(53,49,88,255),outline=(127,105,175,255),width=4)
    for x in (w*.25,w*.39,w*.58,w*.73):
        d.rectangle((x,h*.29,x+36,h*.52),fill=(57,52,91,255),outline=(139,112,182,255),width=3)
        d.polygon([(x-5,h*.29),(x+18,h*.20),(x+41,h*.29)],fill=(35,33,66,255))
    for x in (w*.29,w*.42,w*.56,w*.69):
        d.rectangle((x,h*.46,x+10,h*.51),fill=(255,177,75,255))
    d.rectangle((w*.455,h*.57,w*.545,h*.80),fill=(112,40,224,255),outline=(205,143,255,255),width=5)
    for i in range(5):
        d.rectangle((w*(.40-i*.025),h*(.80+i*.018),w*(.60+i*.025),h*(.82+i*.018)),fill=(91,83,119,255))
    for x in (w*.20,w*.80):
        for j in range(6):
            yy=j*13
            d.rectangle((x-3,yy,x+3,yy+9),outline=(185,190,214,255),width=3)
    d.line((w*.20,h*.22,w*.20,h*.34),fill=(155,165,195,255),width=5)
    d.polygon([(w*.20,h*.27),(w*.16,h*.36),(w*.19,h*.42),(w*.22,h*.36)],fill=(40,221,235,255),outline=(8,40,60,255))
    d.line((w*.17,h*.35,w*.23,h*.35),fill=(28,24,35,255),width=7)
    d.line((w*.80,h*.22,w*.80,h*.34),fill=(155,165,195,255),width=5)
    d.line((w*.76,h*.32,w*.84,h*.32),fill=(40,221,235,255),width=9)
    d.line((w*.80,h*.32,w*.80,h*.45),fill=(115,75,42,255),width=8)
    d.rectangle((0,h*.86,w,h),fill=(34,72,49,255))
    for x in (w*.13,w*.29,w*.45,w*.61,w*.77):
        d.rectangle((x,h*.69,x+25,h*.75),fill=(197,147,105,255),outline=(35,30,35,255),width=2)
        d.rectangle((x-3,h*.75,x+28,h*.84),fill=(45,102,180,255),outline=(25,28,48,255),width=2)
        d.rectangle((x-2,h*.84,x+8,h*.91),fill=(35,34,48,255))
        d.rectangle((x+15,h*.84,x+26,h*.91),fill=(35,34,48,255))
        d.rectangle((x+5,h*.71,x+9,h*.72),fill=(25,25,35,255))
        d.rectangle((x+17,h*.71,x+21,h*.72),fill=(25,25,35,255))
    out=io.BytesIO()
    image.save(out,format="PNG",optimize=True)
    return out.getvalue()


def make_welcome_art(
    member: discord.Member,
    avatar: bytes | None,
    background: bytes | None = None,
    welcome_message: str | None = None,
    server_name: str | None = None,
) -> bytes:
    """Build a personalized welcome GIF while retaining uploaded background animation."""
    size=(900,390)
    if background:
        try:
            with Image.open(io.BytesIO(background)) as source:
                frame_total=int(getattr(source,"n_frames",1) or 1)
                if frame_total > 1:
                    frame_count=min(frame_total,24)
                    selected=sorted({
                        round(index*(frame_total-1)/max(1,frame_count-1))
                        for index in range(frame_count)
                    })
                    frames=[]
                    durations=[]
                    for output_index, frame_index in enumerate(selected):
                        source.seek(frame_index)
                        source_frame=source.convert("RGBA")
                        frame_buffer=io.BytesIO()
                        source_frame.save(frame_buffer,format="PNG")
                        base=make_welcome_base(
                            size,member.display_name,avatar,
                            frame_buffer.getvalue(),welcome_message,server_name
                        ).convert("RGBA")
                        overlay=Image.new("RGBA",size,(0,0,0,0))
                        draw=ImageDraw.Draw(overlay,"RGBA")
                        phase=output_index/max(1,len(selected)-1)
                        sweep_x=int(-size[0]*.25+size[0]*1.5*phase)
                        draw.line(
                            (sweep_x,0,sweep_x-size[0]*.18,size[1]),
                            fill=(255,220,155,115),width=5
                        )
                        draw.rounded_rectangle(
                            (12,12,size[0]-13,size[1]-13),
                            radius=25,
                            outline=(255,195,93,130+int(80*(.5+.5*__import__("math").sin(output_index*.7)))),
                            width=3,
                        )
                        frames.append(Image.alpha_composite(base,overlay).convert("RGB"))
                        durations.append(max(50,min(1000,int(source.info.get("duration",100) or 100))))
                    output=io.BytesIO()
                    frames[0].save(
                        output,format="GIF",save_all=True,append_images=frames[1:],
                        duration=durations,loop=0,optimize=False,disposal=2
                    )
                    payload=output.getvalue()
                    with Image.open(io.BytesIO(payload)) as check:
                        if getattr(check,"n_frames",1)<2:
                            raise RuntimeError("Animated welcome image became static during encoding")
                    return payload
        except (OSError,ValueError,Image.DecompressionBombError):
            raise
        except Exception:
            # A damaged or unsupported animation falls back to the ordinary animated card.
            pass
    return make_rex_gif(
        size, player_name=member.display_name, avatar=avatar,
        footer="", background=background, welcome_message=welcome_message,
        server_name=server_name
    )


def _welcome_image_extension(payload: bytes) -> str:
    """Return a safe filename extension matching the uploaded welcome image."""
    with Image.open(io.BytesIO(payload)) as image:
        image_format = str(image.format or "PNG").upper()
    return {"GIF": "gif", "WEBP": "webp", "PNG": "png", "JPEG": "jpg"}.get(
        image_format, "png"
    )



def _topcraft_style_name(value: str) -> str:
    """Render Latin channel/category labels in the same monospace Unicode style as TOP_CRAFT."""
    output = []
    for char in str(value):
        code = ord(char)
        if 65 <= code <= 90:
            output.append(chr(0x1D670 + code - 65))
        elif 97 <= code <= 122:
            output.append(chr(0x1D68A + code - 97))
        elif 48 <= code <= 57:
            output.append(chr(0x1D7F6 + code - 48))
        else:
            output.append(char)
    return "".join(output)


def _load_topcraft_asset(filename: str) -> bytes | None:
    """Load a bundled TOP_CRAFT image stored as base64 text beside this cog."""
    import base64
    try:
        asset_path = Path(__file__).with_name(filename)
        if not asset_path.is_file():
            return None
        return base64.b64decode(
            asset_path.read_text(encoding="ascii").strip(),
            validate=True,
        )
    except Exception:
        return None

def make_adhkar_banner(seed: int = 0) -> bytes:
    """Create a lightweight Islamic geometric banner locally; no external image service is required."""
    import math

    width, height = 1200, 360
    image = Image.new("RGB", (width, height))
    pixels = image.load()
    palettes = [
        ((5, 35, 42), (14, 91, 83), (228, 190, 115)),
        ((18, 25, 52), (55, 52, 105), (221, 190, 130)),
        ((20, 40, 35), (42, 92, 68), (218, 197, 138)),
        ((26, 29, 48), (76, 66, 104), (230, 204, 145)),
    ]
    top, bottom, accent = palettes[seed % len(palettes)]
    for y in range(height):
        t = y / max(1, height - 1)
        for x in range(width):
            glow = max(0.0, 1.0 - abs(x / width - 0.5) * 1.5)
            pixels[x, y] = tuple(
                int(top[i] * (1 - t) + bottom[i] * t + glow * (8 if i == 1 else 4))
                for i in range(3)
            )

    draw = ImageDraw.Draw(image, "RGBA")
    # Repeating eight-point geometric stars.
    for cx in range(30, width + 80, 125):
        for cy in range(-35, height + 40, 105):
            radius = 34
            points = []
            for n in range(16):
                angle = math.pi * n / 8
                r = radius if n % 2 == 0 else radius * 0.43
                points.append((cx + math.cos(angle) * r, cy + math.sin(angle) * r))
            draw.polygon(points, outline=(*accent, 55), width=2)
            draw.ellipse((cx-5, cy-5, cx+5, cy+5), fill=(*accent, 95))

    # A simple arch motif in the centre.
    draw.rounded_rectangle(
        (width * 0.37, 34, width * 0.63, height + 85),
        radius=135, outline=(*accent, 155), width=5
    )
    draw.arc((width * 0.405, 70, width * 0.595, 280), 180, 360,
             fill=(255, 245, 215, 165), width=3)
    draw.line((width * 0.5, 70, width * 0.5, 286), fill=(*accent, 80), width=2)
    draw.ellipse((width * 0.485, 145, width * 0.515, 175),
                 outline=(255, 245, 215, 190), width=3)

    output = io.BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()


def make_adhkar_quote_card(
    quote: str,
    chapter_title: str,
    background: bytes | None = None,
    background_credit: str = "Wikimedia Commons • CC0",
) -> bytes:
    """Render a readable Arabic dhikr quote over a real photo background."""
    size = (1200, 675)
    image = None
    if background:
        try:
            with Image.open(io.BytesIO(background)) as source:
                image = ImageOps.fit(
                    source.convert("RGB"),
                    size,
                    method=Image.Resampling.LANCZOS,
                )
        except Exception:
            image = None
    if image is None:
        fallback = make_adhkar_banner(abs(hash(chapter_title)) % 1000)
        with Image.open(io.BytesIO(fallback)) as source:
            image = ImageOps.fit(source.convert("RGB"), size)

    image = Image.alpha_composite(
        image.convert("RGBA"),
        Image.new("RGBA", size, (0, 0, 0, 92)),
    )
    draw = ImageDraw.Draw(image, "RGBA")
    draw.rounded_rectangle(
        (72, 86, size[0] - 72, size[1] - 102),
        radius=34,
        fill=(5, 18, 22, 188),
        outline=(230, 196, 132, 235),
        width=4,
    )
    draw.rounded_rectangle(
        (92, 106, size[0] - 92, size[1] - 122),
        radius=26,
        outline=(255, 255, 255, 90),
        width=2,
    )

    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        shape = lambda value: get_display(arabic_reshaper.reshape(value))
    except Exception:
        shape = lambda value: value

    raw_words = str(quote or "").strip().split() or ["اذكروا الله"]
    best_font = _font(38)
    best_lines = [shape(" ".join(raw_words))]
    for font_size in (46, 42, 38, 34, 30, 26, 22):
        font = _font(font_size)
        lines = []
        current = ""
        for word in raw_words:
            candidate = f"{current} {word}".strip()
            visual_candidate = shape(candidate)
            width = draw.textbbox((0, 0), visual_candidate, font=font)[2]
            if current and width > 930:
                lines.append(shape(current))
                current = word
            else:
                current = candidate
        if current:
            lines.append(shape(current))
        line_height = font_size * 1.65
        if len(lines) * line_height <= 300 and max(
            (draw.textbbox((0, 0), line, font=font)[2] for line in lines),
            default=0,
        ) <= 930:
            best_font, best_lines = font, lines
            break

    rendered = "\n".join(best_lines)
    text_box = draw.multiline_textbbox(
        (0, 0), rendered, font=best_font, spacing=18, align="center"
    )
    text_width = text_box[2] - text_box[0]
    text_height = text_box[3] - text_box[1]
    text_x = (size[0] - text_width) / 2 - text_box[0]
    text_y = 350 - text_height / 2 - text_box[1]
    draw.multiline_text(
        (text_x, text_y),
        rendered,
        font=best_font,
        fill=(255, 250, 235, 255),
        spacing=18,
        align="center",
        stroke_width=1,
        stroke_fill=(0, 0, 0, 120),
    )

    header_font = _font(26)
    footer_font = _font(18, False)
    header = shape("أذكار من حصن المسلم")
    hb = draw.textbbox((0, 0), header, font=header_font)
    draw.text(
        ((size[0] - (hb[2] - hb[0])) / 2, 125),
        header,
        font=header_font,
        fill=(235, 207, 151, 255),
    )
    footer = shape(f"{chapter_title[:50]} • {background_credit}")
    fb = draw.textbbox((0, 0), footer, font=footer_font)
    draw.text(
        ((size[0] - (fb[2] - fb[0])) / 2, 590),
        footer,
        font=footer_font,
        fill=(255, 255, 255, 225),
    )

    output = io.BytesIO()
    image.convert("RGB").save(output, format="JPEG", quality=90, optimize=True)
    return output.getvalue()


TICKET_REASONS = [
    discord.SelectOption(label="بلاغ على لاعب", value="player_report", emoji="🚨", description="غش أو تخريب أو إساءة"),
    discord.SelectOption(label="مشكلة تقنية", value="technical", emoji="🧰", description="مشكلة دخول أو خلل"),
    discord.SelectOption(label="اعتراض على حظر", value="ban_appeal", emoji="⚖️", description="طلب مراجعة عقوبة"),
    discord.SelectOption(label="طلب مساعدة", value="help", emoji="🛟", description="مساعدة في السيرفر"),
    discord.SelectOption(label="اقتراح أو شكوى", value="suggestion", emoji="💡", description="تطوير أو شكوى"),
    discord.SelectOption(label="سبب آخر", value="other", emoji="📝", description="موضوع آخر"),
]


class TicketPanelView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot
        self.add_item(TicketReasonSelect(bot))


class TicketReasonSelect(discord.ui.Select):
    def __init__(self, bot):
        super().__init__(placeholder="🎫 اختر سبب فتح التذكرة...",
                         min_values=1, max_values=1, options=TICKET_REASONS,
                         custom_id="rex:ticket:reason")
        self.bot = bot

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message("افتح التذكرة من داخل سيرفر REX.", ephemeral=True)
            return
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
        category = guild.get_channel(int(config.get("ticket_category_id", 0)))
        if not isinstance(category, discord.CategoryChannel):
            await interaction.response.send_message("قسم التذاكر غير جاهز. أعد تشغيل إعداد REX.", ephemeral=True)
            return
        existing = discord.utils.find(
            lambda ch: isinstance(ch, discord.TextChannel) and ch.topic and
            (ch.topic == f"rex-ticket:{interaction.user.id}" or
             ch.topic.startswith(f"rex-ticket:{interaction.user.id}:")),
            category.text_channels
        )
        if existing:
            await interaction.response.send_message(f"عندك تذكرة مفتوحة بالفعل: {existing.mention}", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        reason = self.values[0]
        labels = {option.value: option.label for option in TICKET_REASONS}
        slugs = {"player_report":"player-report","technical":"technical","ban_appeal":"ban-appeal",
                 "help":"help","suggestion":"suggestion","other":"other"}
        roles = [guild.get_role(int(config.get(key, 0))) for key in
                 ("owner_role_id","admin_role_id","moderator_role_id") if config.get(key)]
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True,send_messages=True,
                                                           read_message_history=True,attach_files=True),
        }
        for role in roles:
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True,send_messages=True,
                                                                 read_message_history=True)
        if guild.me:
            overwrites[guild.me] = discord.PermissionOverwrite(view_channel=True,send_messages=True,
                                                                 manage_channels=True,read_message_history=True)
        try:
            channel = await guild.create_text_channel(
                f"🎫・ticket-{slugs.get(reason,'other')}-{interaction.user.name}"[:95],
                category=category, topic=f"rex-ticket:{interaction.user.id}:{reason}",
                overwrites=overwrites, reason=f"REX ticket: {reason}"
            )
            embed = discord.Embed(
                title=f"🎫 REX | {labels.get(reason,'تذكرة دعم')}",
                description=(f"أهلاً {interaction.user.mention}. سبب التذكرة: **{labels.get(reason,'سبب آخر')}**.\n"
                             "اكتب التفاصيل وأرفق الأدلة إن وجدت. سيرد عليك فريق الإدارة."),
                colour=discord.Colour(0x7652D6)
            )
            embed.set_footer(text="REX SUPPORT • PRIVATE TICKET")
            embed.set_image(url="attachment://rex-ticket.gif")
            await channel.send(
                content=f"🛡️ {interaction.user.mention} | فريق دعم REX",
                embed=embed,
                file=discord.File(io.BytesIO(make_rex_gif((900,390),footer="REX SUPPORT • PRIVATE TICKET")),
                                  filename="rex-ticket.gif"),
                view=TicketCloseView(self.bot),
                allowed_mentions=discord.AllowedMentions(users=True,roles=False,everyone=False)
            )
            await interaction.followup.send(f"✅ تم فتح تذكرتك: {channel.mention}",ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("البوت يحتاج Manage Channels لإنشاء التذكرة.",ephemeral=True)
        except discord.HTTPException as exc:
            await interaction.followup.send(f"تعذر إنشاء التذكرة: {str(exc)[:250]}",ephemeral=True)


class TicketCloseView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="إغلاق التذكرة",style=discord.ButtonStyle.danger,
                       emoji="🗄️",custom_id="rex:ticket:close")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel = interaction.channel
        if not isinstance(channel, discord.TextChannel) or not channel.topic or not channel.topic.startswith("rex-ticket:"):
            await interaction.response.send_message(
                "هذه ليست تذكرة مفتوحة من نظام REX.", ephemeral=True
            )
            return
        config = await self.bot.db.get_setting(interaction.guild_id, "rex_setup_config") or {}
        staff_ids = [
            config.get("owner_role_id"),
            config.get("admin_role_id"),
            config.get("moderator_role_id"),
        ]
        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        is_staff = bool(member and self.bot.get_cog("GameCommunityCog")._is_ticket_staff(member, config))
        try:
            owner_id = int(channel.topic.split(":")[1])
        except (ValueError, IndexError):
            owner_id = 0
        if not owner_id:
            await interaction.response.send_message(
                "بيانات صاحب التذكرة غير صالحة.", ephemeral=True
            )
            return
        if interaction.user.id != owner_id and not is_staff:
            await interaction.response.send_message(
                "حذف التذكرة لصاحبها أو الإدارة فقط.", ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            transcript_lines = []
            async for item in channel.history(limit=500, oldest_first=True):
                timestamp = item.created_at.strftime("%Y-%m-%d %H:%M:%S UTC")
                content = (item.content or "").replace("\n", " ")[:1500]
                attachments = " ".join(att.url for att in item.attachments)
                transcript_lines.append(
                    f"[{timestamp}] {item.author}: {content}"
                    + (f" | مرفقات: {attachments}" if attachments else "")
                )
            transcript = io.BytesIO(
                ("\n".join(transcript_lines) or "لا توجد رسائل نصية في التذكرة.").encode("utf-8")
            )
            transcript.seek(0)
            transcript_file = discord.File(
                transcript, filename=f"{channel.name}-transcript.txt"
            )
            log_id = int(config.get("mod_log_channel_id", 0) or 0)
            log_channel = interaction.guild.get_channel(log_id) if log_id else None
            saved_to_log = isinstance(log_channel, discord.TextChannel)
            if saved_to_log:
                await log_channel.send(
                    content=f"نسخة محادثة التذكرة **{channel.name}** | أغلقت بواسطة {interaction.user.mention}",
                    file=transcript_file,
                    allowed_mentions=discord.AllowedMentions.none(),
                )
            await channel.delete(reason=f"REX ticket deleted by {interaction.user}")
            if saved_to_log:
                await interaction.followup.send(
                    "✅ تم حذف غرفة التذكرة وحفظ نسخة المحادثة في سجل الإدارة.",
                    ephemeral=True,
                )
            else:
                transcript.seek(0)
                await interaction.followup.send(
                    "✅ تم حذف غرفة التذكرة. لا توجد قناة سجل محددة، لذلك أرفقت نسخة المحادثة هنا.",
                    file=discord.File(transcript, filename=f"{channel.name}-transcript.txt"),
                    ephemeral=True,
                )
        except discord.Forbidden:
            await interaction.followup.send(
                "تعذر حذف التذكرة أو حفظ نسختها. تأكد أن البوت يملك Manage Channels وصلاحية إرسال الملفات في قناة السجل.",
                ephemeral=True,
            )
        except discord.HTTPException as exc:
            self.bot.logger.exception(
                "REX ticket deletion failed for channel %s", channel.id
            )
            await interaction.followup.send(
                f"تعذر حذف التذكرة من Discord: {str(exc)[:300]}",
                ephemeral=True,
            )
        except Exception:
            self.bot.logger.exception(
                "Unexpected REX ticket deletion failure for channel %s", channel.id
            )
            await interaction.followup.send(
                "حدث خطأ غير متوقع أثناء حذف التذكرة.", ephemeral=True
            )

REX_JOIN_QUESTIONS = [
    {
        "key": "language",
        "title_ar": "وش لغتك؟",
        "title_en": "Which language do you speak?",
        "options": [
            ("ar", "العربية", "Arabic", "🗣️"),
            ("en", "English", "English", "🌐"),
        ],
    },
    {
        "key": "edition",
        "title_ar": "أي نسخة ماينكرافت تلعب؟",
        "title_en": "Which Minecraft edition do you play?",
        "options": [
            ("bedrock", "بدروك", "Bedrock", "🧱"),
            ("java", "جافا", "Java", "☕"),
        ],
    },
    {
        "key": "device",
        "title_ar": "على أي جهاز تلعب؟",
        "title_en": "Which device do you play on?",
        "options": [
            ("mobile", "جوال أو تابلت", "Phone or tablet", "📱"),
            ("pc", "كمبيوتر", "PC", "🖥️"),
            ("console", "بلايستيشن أو إكس بوكس أو سويتش", "Console", "🎮"),
        ],
    },
    {
        "key": "creator",
        "title_ar": "هل تصوّر أو تصنع محتوى للسيرفر؟",
        "title_en": "Do you record videos or create content for the server?",
        "options": [
            ("yes", "نعم، أصوّر وأصنع محتوى", "Yes, I create content", "📸"),
            ("no", "لا، ألعب فقط", "No, I just play", "🎮"),
        ],
    },
]



class TopCraftRatingSelect(discord.ui.Select):
    def __init__(self, bot):
        options = [
            discord.SelectOption(label="نجمة واحدة", value="1", emoji="⭐"),
            discord.SelectOption(label="نجمتان", value="2", emoji="⭐"),
            discord.SelectOption(label="3 نجوم", value="3", emoji="⭐"),
            discord.SelectOption(label="4 نجوم", value="4", emoji="⭐"),
            discord.SelectOption(label="5 نجوم", value="5", emoji="🌟"),
        ]
        super().__init__(
            placeholder="⭐ اختر تقييمك للسيرفر...",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="topcraft:rating:select",
        )
        self.bot = bot

    async def callback(self, interaction: discord.Interaction):
        if interaction.guild is None:
            await interaction.response.send_message(
                "أرسل التقييم من داخل السيرفر.", ephemeral=True
            )
            return
        ratings = await self.bot.db.get_setting(
            interaction.guild.id, "topcraft_ratings", {}
        )
        if not isinstance(ratings, dict):
            ratings = {}
        stars = int(self.values[0])
        ratings[str(interaction.user.id)] = {
            "stars": stars,
            "updated_at": int(time.time()),
        }
        await self.bot.db.set_setting(
            interaction.guild.id, "topcraft_ratings", ratings
        )
        await interaction.response.send_message(
            f"✅ تم حفظ تقييمك: {'⭐' * stars}. شكراً لمشاركتك!",
            ephemeral=True,
        )


class TopCraftRatingSelectView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=120)
        self.add_item(TopCraftRatingSelect(bot))


class TopCraftRatingView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(
        label="تقييم السيرفر",
        style=discord.ButtonStyle.primary,
        emoji="✅",
        custom_id="topcraft:rating:open",
    )
    async def open_rating(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await interaction.response.send_message(
            "كيف كانت تجربتك في TOP_CRAFT؟",
            view=TopCraftRatingSelectView(self.bot),
            ephemeral=True,
        )



def rex_question_label(question: dict, language: str) -> str:
    return question["title_en"] if language == "en" else question["title_ar"]


class RexJoinWizardState:
    def __init__(self, bot, guild_id: int, user_id: int):
        self.bot = bot
        self.guild_id = guild_id
        self.user_id = user_id
        self.step = 0
        self.answers: dict[str, str] = {}

    @property
    def language(self) -> str:
        return self.answers.get("language", "ar")

    def embed(self) -> discord.Embed:
        question = REX_JOIN_QUESTIONS[self.step]
        if self.step == 0:
            description = "اختر اللغة التي تفضّلها. / Choose your preferred language."
            title = "🌍 اختر لغتك | Choose your language"
        else:
            title = f"السؤال {self.step + 1} من 4" if self.language == "ar" else f"Question {self.step + 1} of 4"
            description = rex_question_label(question, self.language)
        embed = discord.Embed(
            title=title,
            description=description,
            colour=discord.Colour(0x7652D6),
        )
        embed.set_footer(
            text="اختر إجابة واحدة فقط • One choice only"
            if self.step == 0 else
            ("اختر إجابة واحدة فقط" if self.language == "ar" else "Choose one option only")
        )
        return embed

    def view(self) -> "RexJoinQuestionStepView":
        return RexJoinQuestionStepView(self)


class RexJoinQuestionSelect(discord.ui.Select):
    def __init__(self, state: RexJoinWizardState):
        self.state = state
        question = REX_JOIN_QUESTIONS[state.step]
        language = state.language
        options = []
        for value, label_ar, label_en, emoji in question["options"]:
            label = label_en if language == "en" else label_ar
            options.append(discord.SelectOption(
                label=label,
                value=value,
                emoji=emoji,
                default=state.answers.get(question["key"]) == value,
            ))
        placeholder = (
            "اختر إجابة واحدة..." if language == "ar" else "Choose one option..."
        )
        super().__init__(
            placeholder=placeholder,
            min_values=1,
            max_values=1,
            options=options,
            custom_id=f"rex:onboarding:choice:{state.step}:{state.user_id}",
        )

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.state.user_id or interaction.guild_id != self.state.guild_id:
            await interaction.response.send_message(
                "هذه الأسئلة مخصصة للعضو الذي بدأها فقط.", ephemeral=True
            )
            return
        question = REX_JOIN_QUESTIONS[self.state.step]
        self.state.answers[question["key"]] = self.values[0]
        if self.state.step < len(REX_JOIN_QUESTIONS) - 1:
            self.state.step += 1
            await interaction.response.edit_message(
                embed=self.state.embed(),
                view=self.state.view(),
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        cog = self.state.bot.get_cog("GameCommunityCog")
        if cog is None:
            await interaction.edit_original_response(
                content="تعذر تحميل نظام أسئلة REX. أبلغ الإدارة.",
                embed=None,
                view=None,
            )
            return
        try:
            role_granted = await cog.complete_join_onboarding(
                interaction.guild, interaction.user, self.state.answers
            )
            language = self.state.language
            answers_text = [
                (
                    "اللغة" if language == "ar" else "Language",
                    ({"ar": "العربية", "en": "الإنجليزية"}.get(self.state.answers["language"], "—"))
                    if language == "ar" else
                    ({"ar": "Arabic", "en": "English"}.get(self.state.answers["language"], "—")),
                ),
                (
                    "نسخة اللعبة" if language == "ar" else "Edition",
                    ({"bedrock": "بدروك", "java": "جافا"}.get(self.state.answers["edition"], "—"))
                    if language == "ar" else
                    ({"bedrock": "Bedrock", "java": "Java"}.get(self.state.answers["edition"], "—")),
                ),
                (
                    "الجهاز" if language == "ar" else "Device",
                    ({"mobile": "جوال", "pc": "كمبيوتر", "console": "كونسول"}.get(self.state.answers["device"], "—"))
                    if language == "ar" else
                    ({"mobile": "Phone", "pc": "PC", "console": "Console"}.get(self.state.answers["device"], "—")),
                ),
                (
                    "صناعة المحتوى" if language == "ar" else "Content creator",
                    ({"yes": "نعم", "no": "لا"}.get(self.state.answers["creator"], "—"))
                    if language == "ar" else
                    ({"yes": "Yes", "no": "No"}.get(self.state.answers["creator"], "—")),
                ),
            ]
            summary = "\n".join(f"**{label}:** {value}" for label, value in answers_text)
            if role_granted:
                heading = "✅ اكتملت أسئلة الدخول!" if language == "ar" else "✅ Join questions completed!"
                footer = "أصبحت قنوات لغتك متاحة لك الآن. أهلاً بك!" if language == "ar" else "Your language channels are now available. Welcome!"
            else:
                heading = "✅ تم حفظ اختياراتك" if language == "ar" else "✅ Your choices were saved"
                footer = "تعذر منح الرتب تلقائيًا. أبلغ الإدارة." if language == "ar" else "Roles could not be assigned automatically. Please contact staff."
            done = discord.Embed(
                title=heading,
                description=summary + "\n\n" + footer,
                colour=discord.Colour.green() if role_granted else discord.Colour.orange(),
            )
            await interaction.edit_original_response(content=None, embed=done, view=None)
        except Exception:
            self.state.bot.logger.exception(
                "REX join questionnaire completion failed for member %s",
                interaction.user.id,
            )
            await interaction.edit_original_response(
                content="تعذر حفظ إجاباتك الآن. حاول مرة أخرى أو أبلغ الإدارة.",
                embed=None,
                view=None,
            )


class RexJoinQuestionStepView(discord.ui.View):
    def __init__(self, state: RexJoinWizardState):
        super().__init__(timeout=900)
        self.add_item(RexJoinQuestionSelect(state))


class RexWelcomeLanguageSelect(discord.ui.Select):
    def __init__(self, bot):
        self.bot = bot
        options = [
            discord.SelectOption(label="العربية", value="ar", emoji="🗣️"),
            discord.SelectOption(label="English", value="en", emoji="🌐"),
        ]
        super().__init__(
            placeholder="اختر لغتك / Choose your language...",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="rex:onboarding:language",
        )

    async def callback(self, interaction: discord.Interaction):
        if interaction.guild is None or not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message(
                "هذه القائمة تعمل داخل سيرفر REX فقط.", ephemeral=True
            )
            return
        target_id = 0
        if interaction.message and interaction.message.content:
            target_match = re.fullmatch(r"<@!?(\\d+)>", interaction.message.content.strip())
            if target_match:
                target_id = int(target_match.group(1))
        if target_id and target_id != interaction.user.id:
            await interaction.response.send_message(
                "هذه الاختيارات مخصصة للعضو المشار إليه في رسالة الترحيب فقط.",
                ephemeral=True,
            )
            return
        config = await self.bot.db.get_setting(interaction.guild.id, "rex_setup_config") or {}
        if self.values[0] == "en" and config.get("english_channels_enabled", True) is False:
            await interaction.response.send_message(
                "تم إيقاف الرومات الإنجليزية في هذا السيرفر. اختر العربية من فضلك.",
                ephemeral=True,
            )
            return
        if not config.get("join_questions_enabled", True):
            await interaction.response.send_message(
                "أسئلة الدخول غير مفعلة حالياً. راجع إدارة السيرفر.",
                ephemeral=True,
            )
            return
        completed = await self.bot.db.get_setting(
            interaction.guild.id, f"rex_onboarding_member:{interaction.user.id}"
        )
        if isinstance(completed, dict) and isinstance(completed.get("answers"), dict):
            await interaction.response.send_message(
                "لقد أكملت أسئلة الدخول بالفعل." if self.values[0] == "ar"
                else "You have already completed the join questions.",
                ephemeral=True,
            )
            return

        state = RexJoinWizardState(self.bot, interaction.guild.id, interaction.user.id)
        state.answers["language"] = self.values[0]
        state.step = 1
        await interaction.response.send_message(
            embed=state.embed(),
            view=state.view(),
            ephemeral=True,
        )


class RexJoinQuestionsView(discord.ui.View):
    """Persistent language selector shown directly on each new member's welcome card."""
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot
        self.add_item(RexWelcomeLanguageSelect(bot))


class RexWelcomeChannelSelect(discord.ui.ChannelSelect):
    def __init__(self, bot):
        self.bot = bot
        super().__init__(
            channel_types=[discord.ChannelType.text],
            placeholder="اختر قناة الترحيب من القائمة",
            min_values=1,
            max_values=1,
            custom_id="rex:admin:welcome_channel_select",
        )

    async def callback(self, interaction: discord.Interaction):
        panel = RexAdminPanelView(self.bot)
        if not await panel._authorized(interaction):
            await interaction.response.send_message(
                "هذا الإعداد مخصص لمالك السيرفر والإدارة فقط.",
                ephemeral=True,
            )
            return
        guild = interaction.guild
        if guild is None or guild.me is None:
            await interaction.response.send_message(
                "تعذر الوصول إلى السيرفر أو حساب البوت.",
                ephemeral=True,
            )
            return

        # Resolve the selected ID through the guild cache/API. ChannelSelect can
        # return a partial channel object depending on the discord.py payload.
        selected = self.values[0] if self.values else None
        selected_id = getattr(selected, "id", None)
        if selected_id is None:
            await interaction.response.send_message(
                "لم يصلني اختيار القناة. افتح القائمة واختر قناة نصية يظهر بجانبها #.",
                ephemeral=True,
            )
            return

        channel = guild.get_channel(int(selected_id))
        if channel is None:
            try:
                channel = await guild.fetch_channel(int(selected_id))
            except discord.NotFound:
                channel = None
            except discord.HTTPException:
                channel = None

        if channel is None or getattr(channel, "type", None) != discord.ChannelType.text:
            await interaction.response.send_message(
                "القناة المختارة غير متاحة أو ليست قناة نصية عادية. افتح القائمة واختر قناة بجانبها #.",
                ephemeral=True,
            )
            return
        everyone_permissions = channel.permissions_for(guild.default_role)
        bot_permissions = channel.permissions_for(guild.me)
        if not everyone_permissions.view_channel:
            await interaction.response.send_message(
                "اختر رومًا يستطيع الأعضاء الجدد رؤيته، وليس رومًا مخفيًا عن @everyone.",
                ephemeral=True,
            )
            return
        if not all((
            bot_permissions.view_channel,
            bot_permissions.send_messages,
            bot_permissions.attach_files,
            bot_permissions.embed_links,
        )):
            await interaction.response.send_message(
                "البوت يحتاج في الروم المختار: View Channel وSend Messages وAttach Files وEmbed Links.",
                ephemeral=True,
            )
            return

        cog = self.bot.get_cog("GameCommunityCog")
        if cog is None:
            await interaction.response.send_message(
                "وحدة الترحيب غير جاهزة حاليًا.",
                ephemeral=True,
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            await cog.configure_welcome_channel(guild, channel)
            await interaction.followup.send(
                f"✅ تم تحديد {channel.mention} كروم الترحيب.\n"
                "سيستخدمه البوت لبطاقة الترحيب المتحركة وصورة العضو واسمه عند دخوله.",
                ephemeral=True,
            )
        except (discord.Forbidden, discord.HTTPException) as exc:
            self.bot.logger.exception(
                "Could not set REX welcome channel in guild %s", guild.id
            )
            await interaction.followup.send(
                f"تعذر إعداد روم الترحيب: {str(exc)[:220]}",
                ephemeral=True,
            )


class RexWelcomeChannelPickerView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=120)
        self.add_item(RexWelcomeChannelSelect(bot))


class RexAdhkarIntervalModal(discord.ui.Modal, title="تحديد وقت نشر الأذكار"):
    interval_minutes = discord.ui.TextInput(
        label="الفاصل بالدقائق (0 إلى 10080)",
        placeholder="مثال: 15 أو 60 أو 180، واكتب 0 للإيقاف",
        default="60",
        min_length=1,
        max_length=5,
        required=True,
    )

    def __init__(self, bot):
        super().__init__(timeout=180)
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        panel = RexAdminPanelView(self.bot)
        if not await panel._authorized(interaction):
            await interaction.response.send_message(
                "هذا الإعداد مخصص لمالك السيرفر والإدارة فقط.",
                ephemeral=True,
            )
            return
        guild = interaction.guild
        cog = self.bot.get_cog("GameCommunityCog")
        if guild is None or cog is None:
            await interaction.response.send_message(
                "وحدة الأذكار غير جاهزة.",
                ephemeral=True,
            )
            return
        try:
            minutes = int(str(self.interval_minutes.value).strip())
        except ValueError:
            await interaction.response.send_message(
                "اكتب عدد الدقائق كرقم صحيح.",
                ephemeral=True,
            )
            return
        if minutes < 0 or minutes > 10080:
            await interaction.response.send_message(
                "الحد من 0 إلى 10080 دقيقة. اكتب 0 لإيقاف النشر.",
                ephemeral=True,
            )
            return
        try:
            result = await cog.set_adhkar_schedule(guild, minutes)
            await interaction.response.send_message(result, ephemeral=True)
        except (RuntimeError, ValueError, discord.Forbidden, discord.HTTPException) as exc:
            await interaction.response.send_message(
                f"تعذر ضبط جدول الأذكار: {str(exc)[:250]}",
                ephemeral=True,
            )



class RexVoiceChannelSelect(discord.ui.ChannelSelect):
    def __init__(self, bot):
        self.bot = bot
        super().__init__(
            channel_types=[discord.ChannelType.voice],
            placeholder="اختر القناة الصوتية التي يدخلها البوت",
            min_values=1,
            max_values=1,
            custom_id="rex:admin:voice_channel_select",
        )

    async def callback(self, interaction: discord.Interaction):
        panel = RexAdminPanelView(self.bot)
        if not await panel._authorized(interaction):
            await interaction.response.send_message(
                "هذا الإعداد مخصص لمالك السيرفر والإدارة فقط.",
                ephemeral=True,
            )
            return
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                "افتح القائمة من داخل السيرفر.",
                ephemeral=True,
            )
            return
        selected = self.values[0] if self.values else None
        selected_id = getattr(selected, "id", None)
        channel = guild.get_channel(int(selected_id)) if selected_id else None
        if not isinstance(channel, discord.VoiceChannel):
            await interaction.response.send_message(
                "اختر قناة صوتية عادية من القائمة.",
                ephemeral=True,
            )
            return
        bot_member = guild.me
        if bot_member is None:
            await interaction.response.send_message(
                "تعذر العثور على حساب البوت داخل السيرفر.",
                ephemeral=True,
            )
            return
        permissions = channel.permissions_for(bot_member)
        if not all((
            permissions.view_channel,
            permissions.connect,
            permissions.speak,
        )):
            await interaction.response.send_message(
                "البوت يحتاج صلاحيات View Channel وConnect وSpeak في القناة المختارة.",
                ephemeral=True,
            )
            return
        cog = self.bot.get_cog("GameCommunityCog")
        if cog is None:
            await interaction.response.send_message(
                "وحدة الصوت غير جاهزة حاليًا.",
                ephemeral=True,
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            await cog.connect_rex_voice(guild, channel)
            config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
            if not isinstance(config, dict):
                config = {}
            config["rex_voice_channel_id"] = channel.id
            await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
            await interaction.followup.send(
                f"✅ دخل البوت القناة الصوتية {channel.mention} وحفظ اختيارك.",
                ephemeral=True,
            )
        except (discord.Forbidden, discord.HTTPException, RuntimeError) as exc:
            self.bot.logger.exception(
                "REX could not join voice channel %s in guild %s",
                channel.id, guild.id,
            )
            await interaction.followup.send(
                f"تعذر دخول القناة الصوتية: {str(exc)[:250]}",
                ephemeral=True,
            )


class RexVoiceChannelPickerView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=120)
        self.add_item(RexVoiceChannelSelect(bot))


class RexPlayUrlModal(discord.ui.Modal, title="تشغيل رابط صوت"):
    media_url = discord.ui.TextInput(
        label="رابط الصوت أو رابط الفيديو",
        placeholder="رابط TikTok أو SoundCloud أو YouTube أو ملف صوتي مباشر",
        required=True,
        max_length=500,
    )

    def __init__(self, bot):
        super().__init__(timeout=180)
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        panel = RexAdminPanelView(self.bot)
        if not await panel._authorized(interaction):
            await interaction.response.send_message(
                "تشغيل الصوت مخصص لمالك السيرفر والإدارة فقط.",
                ephemeral=True,
            )
            return
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                "هذا الخيار يعمل داخل السيرفر فقط.",
                ephemeral=True,
            )
            return
        cog = self.bot.get_cog("GameCommunityCog")
        if cog is None:
            await interaction.response.send_message(
                "وحدة تشغيل الصوت غير جاهزة.",
                ephemeral=True,
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            title = await cog.play_rex_media(guild, str(self.media_url.value).strip())
            await interaction.followup.send(
                f"▶️ بدأ التشغيل: **{discord.utils.escape_markdown(title)[:180]}**",
                ephemeral=True,
            )
        except (ValueError, RuntimeError, discord.HTTPException) as exc:
            await interaction.followup.send(
                f"تعذر تشغيل الرابط: {str(exc)[:300]}",
                ephemeral=True,
            )
        except Exception as exc:
            self.bot.logger.exception(
                "REX media playback failed in guild %s", guild.id
            )
            await interaction.followup.send(
                f"حدث خطأ أثناء تشغيل الرابط: {str(exc)[:220]}",
                ephemeral=True,
            )


class RexAdminPanelView(discord.ui.View):
    """Persistent admin-only controls. Every callback verifies the caller's permissions."""
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    async def _authorized(self, interaction: discord.Interaction) -> bool:
        guild = interaction.guild
        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        if guild is None or member is None:
            return False
        if member.id == guild.owner_id or member.guild_permissions.administrator or member.guild_permissions.manage_guild:
            return True
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
        admin_role_id = int(config.get("admin_role_id", 0) or 0)
        return any(role.id == admin_role_id for role in member.roles)

    @discord.ui.button(
        label="حوّل السيرفر للعربية",
        style=discord.ButtonStyle.success,
        emoji="🇸🇦",
        custom_id="rex:admin:arabic",
        row=0,
    )
    async def convert_to_arabic(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._authorized(interaction):
            await interaction.response.send_message("هذا الزر مخصص لمالك السيرفر والإدارة فقط.", ephemeral=True)
            return
        cog = self.bot.get_cog("GameCommunityCog")
        if cog is None:
            await interaction.response.send_message("تعذر تحميل وحدة إدارة REX.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            changed = await cog.localize_rex_guild(interaction.guild)
            await interaction.followup.send(
                "✅ **تم تطبيق العربية على عناصر REX.**\n"
                f"الأقسام: {changed['categories']} • القنوات: {changed['channels']} • "
                f"الصوتية: {changed['voice']} • الرتب: {changed['roles']}\n"
                "لم يتم حذف أي قناة أو رتبة، ولم يتم تغيير العناصر التي لا تخص REX.",
                ephemeral=True,
            )
        except discord.Forbidden:
            await interaction.followup.send(
                "❌ لم أستطع تغيير بعض الأسماء. تأكد أن رتبة البوت أعلى من رتب REX وتملك Manage Channels وManage Roles.",
                ephemeral=True,
            )
        except Exception:
            self.bot.logger.exception("REX Arabic conversion failed in guild %s", interaction.guild_id)
            await interaction.followup.send("حدث خطأ أثناء التحويل. راجع سجل البوت، ولم أحذف أي عنصر.", ephemeral=True)

    @discord.ui.button(
        label="تحديث صور REX",
        style=discord.ButtonStyle.secondary,
        emoji="🖼️",
        custom_id="rex:admin:refresh_branding",
        row=0,
    )
    async def refresh_branding(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._authorized(interaction):
            await interaction.response.send_message("هذا الزر مخصص لمالك السيرفر والإدارة فقط.", ephemeral=True)
            return
        cog = self.bot.get_cog("GameCommunityCog")
        if cog is None:
            await interaction.response.send_message("تعذر تحميل وحدة إدارة REX.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        result = await cog.refresh_rex_branding(
            interaction.guild, force=True, update_bot_avatar=False
        )
        await interaction.followup.send(
            "✅ انتهى التحديث في هذا السيرفر فقط.\n"
            f"أيقونة هذا السيرفر: {'تم تحديثها' if result['server_icon'] else 'لم تتغير أو رفض Discord التعديل'}\n"
            "بقية السيرفرات: لم يتم تعديل صورها.\n"
            "صورة حساب البوت العامة وبانره: لم يتم تعديلهما.",
            ephemeral=True,
        )

    @discord.ui.button(
        label="فحص إعدادات السيرفر",
        style=discord.ButtonStyle.primary,
        emoji="🔎",
        custom_id="rex:admin:status",
        row=0,
    )
    async def inspect_server(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._authorized(interaction):
            await interaction.response.send_message("هذا الزر مخصص لمالك السيرفر والإدارة فقط.", ephemeral=True)
            return
        config = await self.bot.db.get_setting(interaction.guild_id, "rex_setup_config") or {}
        required = {
            "الترحيب": config.get("welcome_channel_id"),
            "التذاكر": config.get("ticket_category_id"),
            "سجل الإشراف": config.get("mod_log_channel_id"),
            "سجل الدخول والخروج": config.get("join_log_channel_id"),
            "لوحة الإدارة": config.get("admin_panel_channel_id"),
        }
        missing = [name for name, value in required.items() if not value or interaction.guild.get_channel(int(value)) is None]
        lines = [f"• {name}: {'✅ جاهز' if name not in missing else '❌ غير موجود'}" for name in required]
        await interaction.response.send_message(
            "**حالة إعدادات REX**\n" + "\n".join(lines),
            ephemeral=True,
        )

    @discord.ui.button(
        label="تجربة الترحيب",
        style=discord.ButtonStyle.success,
        emoji="👋",
        custom_id="rex:admin:test_welcome",
        row=1,
    )
    async def test_welcome(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._authorized(interaction):
            await interaction.response.send_message(
                "هذا الزر مخصص لمالك السيرفر والإدارة فقط.",ephemeral=True
            )
            return
        config=await self.bot.db.get_setting(interaction.guild_id,"rex_setup_config") or {}
        channel=interaction.guild.get_channel(int(config.get("welcome_channel_id",0) or 0))
        if not isinstance(channel,discord.TextChannel):
            await interaction.response.send_message(
                "لم يتم تحديد قناة ترحيب صالحة. أعد إعداد REX أولاً.",ephemeral=True
            )
            return
        await interaction.response.defer(ephemeral=True,thinking=True)
        try:
            member=interaction.user
            cog=self.bot.get_cog("GameCommunityCog")
            background=await cog._load_custom_welcome_background(channel) if cog else None
            if not background:
                background=await asyncio.to_thread(make_minecraft_welcome_background)
            extension=_welcome_image_extension(background)
            filename=f"rex-welcome-test.{extension}"
            embed=discord.Embed(
                title="🎉 معاينة الترحيب",
                description="هذه معاينة للخلفية فقط. سيظهر منشن العضو ورقمه في نص رسالة الترحيب خارج الصورة.",
                colour=discord.Colour(0x7652D6),
            )
            embed.set_image(url=f"attachment://{filename}")
            await channel.send(
                embed=embed,
                file=discord.File(io.BytesIO(background),filename=filename),
                allowed_mentions=discord.AllowedMentions.none(),
            )
            await interaction.followup.send(
                f"✅ تم نشر تجربة الترحيب في {channel.mention} باستخدام صورتك واسمك.",
                ephemeral=True,
            )
        except (discord.Forbidden,discord.HTTPException):
            self.bot.logger.exception("REX welcome test could not be posted in guild %s",interaction.guild_id)
            await interaction.followup.send(
                "تعذر إرسال تجربة الترحيب. تأكد أن البوت يستطيع إرسال الرسائل والملفات في قناة الترحيب.",
                ephemeral=True,
            )
        except Exception:
            self.bot.logger.exception("Unexpected REX welcome test failure in guild %s",interaction.guild_id)
            await interaction.followup.send("حدث خطأ أثناء تجهيز تجربة الترحيب.",ephemeral=True)



    @discord.ui.button(
        label="تحديد روم الترحيب",
        style=discord.ButtonStyle.success,
        emoji="👋",
        custom_id="rex:admin:set_welcome_channel",
        row=3,
    )
    async def choose_welcome_channel(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if not await self._authorized(interaction):
            await interaction.response.send_message(
                "هذا الزر مخصص لمالك السيرفر والإدارة فقط.",
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            "اختر الروم النصي الذي تريد إرسال ترحيب الأعضاء الجدد إليه:",
            view=RexWelcomeChannelPickerView(self.bot),
            ephemeral=True,
        )

    @discord.ui.button(
        label="إعداد صورة الترحيب",
        style=discord.ButtonStyle.primary,
        emoji="🎞️",
        custom_id="rex:admin:welcome_image_setup",
        row=2,
    )
    async def configure_welcome_image(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._authorized(interaction):
            await interaction.response.send_message(
                "هذا الزر مخصص لمالك السيرفر والإدارة فقط.",
                ephemeral=True,
            )
            return
        config = await self.bot.db.get_setting(
            interaction.guild_id, "rex_setup_config"
        ) or {}
        channel_id = int(config.get("welcome_channel_id", 0) or 0)
        channel = interaction.guild.get_channel(channel_id)
        server_name = str(
            config.get("custom_welcome_server_name") or interaction.guild.name
        )
        status = "مضبوطة" if isinstance(channel, discord.TextChannel) else "غير محددة"
        await interaction.response.send_message(
            "**إعداد صورة الترحيب المتحركة**\n"
            "1. شغّل الأمر /welcome_image وارفع ملف GIF أو WEBP أو صورة عادية.\n"
            "2. اكتب اسم السيرفر الذي تريد ظهوره على التصميم، ورسالة الترحيب.\n"
            "3. سيضع البوت صورة كل عضو واسمه تلقائيًا، ويحتفظ بحركة الخلفية.\n\n"
            f"اسم السيرفر الحالي: **{discord.utils.escape_markdown(server_name)}**\n"
            f"قناة الترحيب: **{status}**\n"
            "الخلفية تُحفظ لهذا السيرفر فقط.",
            ephemeral=True,
        )

    @discord.ui.button(
        label="تفعيل أسئلة دخول Discord",
        style=discord.ButtonStyle.primary,
        emoji="📝",
        custom_id="rex:admin:add_join_question",
        row=1,
    )
    async def add_join_questions(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._authorized(interaction):
            await interaction.response.send_message(
                "هذا الزر مخصص لمالك السيرفر والإدارة فقط.", ephemeral=True
            )
            return
        guild = interaction.guild
        cog = self.bot.get_cog("GameCommunityCog")
        if guild is None or cog is None:
            await interaction.response.send_message(
                "تعذر تحميل إعدادات أسئلة Minecraft.",
                ephemeral=True,
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            result = await cog.configure_minecraft_native_onboarding(guild)
            await interaction.followup.send(result, ephemeral=True)
        except RuntimeError as exc:
            await interaction.followup.send(str(exc), ephemeral=True)
        except (discord.Forbidden, discord.HTTPException) as exc:
            self.bot.logger.exception(
                "Native Minecraft onboarding setup failed in guild %s",
                guild.id,
            )
            await interaction.followup.send(
                f"تعذر تفعيل أسئلة الدخول من Discord: {str(exc)[:250]}",
                ephemeral=True,
            )

    @discord.ui.button(
        label="إزالة رومات الإنجليزية",
        style=discord.ButtonStyle.danger,
        emoji="🇬🇧",
        custom_id="rex:admin:remove_english",
        row=2,
    )
    async def remove_english_channels(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if not await self._authorized(interaction):
            await interaction.response.send_message(
                "هذا الزر مخصص لمالك السيرفر والإدارة فقط.", ephemeral=True
            )
            return
        config = await self.bot.db.get_setting(interaction.guild_id, "rex_setup_config") or {}
        if config.get("english_channels_enabled", True) is False:
            await interaction.response.send_message(
                "الرومات الإنجليزية متوقفة بالفعل.", ephemeral=True
            )
            return
        await interaction.response.send_message(
            "تأكيد الحذف: سيتم حذف قسم **English Community** والقنوات الموجودة داخله فقط. "
            "لن ألمس أي قناة إنجليزية خارج هذا القسم. هل تريد المتابعة؟",
            ephemeral=True,
            view=RexEnglishChannelsConfirmView(
                self.bot, interaction.guild_id, interaction.user.id
            ),
        )



    @discord.ui.button(
        label="إنشاء قناة الأذكار",
        style=discord.ButtonStyle.success,
        emoji="🕌",
        custom_id="rex:admin:setup_adhkar",
        row=4,
    )
    async def setup_adhkar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._authorized(interaction):
            await interaction.response.send_message(
                "هذا الزر مخصص لمالك السيرفر والإدارة فقط.",
                ephemeral=True,
            )
            return
        cog = self.bot.get_cog("GameCommunityCog")
        if cog is None or interaction.guild is None:
            await interaction.response.send_message(
                "وحدة الأذكار غير جاهزة.",
                ephemeral=True,
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            result = await cog.setup_adhkar_channel(interaction.guild)
            await interaction.followup.send(result, ephemeral=True)
        except (PermissionError, RuntimeError, discord.Forbidden, discord.HTTPException, aiohttp.ClientError) as exc:
            self.bot.logger.exception(
                "Could not configure REX adhkar channel in guild %s",
                interaction.guild_id,
            )
            await interaction.followup.send(
                f"تعذر تجهيز قناة الأذكار: {str(exc)[:280]}",
                ephemeral=True,
            )

    @discord.ui.button(
        label="تحديد روم صوتي",
        style=discord.ButtonStyle.primary,
        emoji="🔊",
        custom_id="rex:admin:choose_voice_channel",
        row=4,
    )
    async def choose_voice_channel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._authorized(interaction):
            await interaction.response.send_message(
                "هذا الزر مخصص لمالك السيرفر والإدارة فقط.",
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            "اختر القناة الصوتية التي تريد أن يدخلها البوت:",
            view=RexVoiceChannelPickerView(self.bot),
            ephemeral=True,
        )

    @discord.ui.button(
        label="تشغيل رابط صوت",
        style=discord.ButtonStyle.primary,
        emoji="▶️",
        custom_id="rex:admin:play_media",
        row=4,
    )
    async def play_media(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._authorized(interaction):
            await interaction.response.send_message(
                "تشغيل الصوت مخصص لمالك السيرفر والإدارة فقط.",
                ephemeral=True,
            )
            return
        await interaction.response.send_modal(RexPlayUrlModal(self.bot))

    @discord.ui.button(
        label="إيقاف الصوت",
        style=discord.ButtonStyle.danger,
        emoji="⏹️",
        custom_id="rex:admin:stop_media",
        row=4,
    )
    async def stop_media(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._authorized(interaction):
            await interaction.response.send_message(
                "هذا الزر مخصص لمالك السيرفر والإدارة فقط.",
                ephemeral=True,
            )
            return
        cog = self.bot.get_cog("GameCommunityCog")
        if cog is None or interaction.guild is None:
            await interaction.response.send_message(
                "وحدة الصوت غير جاهزة.",
                ephemeral=True,
            )
            return
        stopped = await cog.stop_rex_voice(interaction.guild)
        await interaction.response.send_message(
            "⏹️ تم إيقاف التشغيل." if stopped else "لا يوجد مقطع يعمل حاليًا.",
            ephemeral=True,
        )



    @discord.ui.button(
        label="اختبار الصوت",
        style=discord.ButtonStyle.secondary,
        emoji="🔊",
        custom_id="rex:admin:test_voice",
        row=3,
    )
    async def test_voice(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._authorized(interaction):
            await interaction.response.send_message(
                "اختبار الصوت مخصص لمالك السيرفر والإدارة فقط.",
                ephemeral=True,
            )
            return
        cog = self.bot.get_cog("GameCommunityCog")
        if cog is None or interaction.guild is None:
            await interaction.response.send_message(
                "وحدة الصوت غير جاهزة.",
                ephemeral=True,
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            channel_name = await cog.play_rex_voice_test(interaction.guild)
            await interaction.followup.send(
                f"🔊 أرسلت نغمة اختبار لمدة 3 ثوانٍ إلى **{discord.utils.escape_markdown(channel_name)}**. "
                "ادخل القناة نفسها لسماعها.",
                ephemeral=True,
            )
        except (ValueError, RuntimeError, discord.HTTPException) as exc:
            await interaction.followup.send(
                f"تعذر اختبار الصوت: {str(exc)[:250]}",
                ephemeral=True,
            )
        except Exception as exc:
            self.bot.logger.exception(
                "REX voice test command failed in guild %s", interaction.guild.id
            )
            await interaction.followup.send(
                f"فشل اختبار الصوت: {str(exc)[:180]}",
                ephemeral=True,
            )



    @discord.ui.button(
        label="وقت نشر الأذكار",
        style=discord.ButtonStyle.success,
        emoji="⏱️",
        custom_id="rex:admin:adhkar_interval",
        row=4,
    )
    async def choose_adhkar_interval(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._authorized(interaction):
            await interaction.response.send_message(
                "هذا الإعداد مخصص لمالك السيرفر والإدارة فقط.",
                ephemeral=True,
            )
            return
        await interaction.response.send_modal(RexAdhkarIntervalModal(self.bot))




class RexEnglishChannelsConfirmView(discord.ui.View):
    def __init__(self, bot, guild_id: int, user_id: int):
        super().__init__(timeout=60)
        self.bot = bot
        self.guild_id = guild_id
        self.user_id = user_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.guild_id != self.guild_id or interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "هذا التأكيد مخصص للشخص الذي بدأ العملية فقط.", ephemeral=True
            )
            return False
        panel = RexAdminPanelView(self.bot)
        if not await panel._authorized(interaction):
            await interaction.response.send_message(
                "هذا الإجراء لمالك السيرفر والإدارة فقط.", ephemeral=True
            )
            return False
        return True

    @discord.ui.button(
        label="نعم، احذف الرومات الإنجليزية",
        style=discord.ButtonStyle.danger,
        emoji="🗑️",
        custom_id="rex:admin:confirm_remove_english",
    )
    async def confirm_remove(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True, thinking=True)
        cog = self.bot.get_cog("GameCommunityCog")
        if cog is None or interaction.guild is None:
            await interaction.edit_original_response(
                content="تعذر تحميل وحدة إدارة السيرفر.", embed=None, view=None
            )
            return
        try:
            removed = await cog.disable_english_spaces(interaction.guild)
            await interaction.edit_original_response(
                content=(
                    f"تم إيقاف الرومات الإنجليزية وحذف {removed} عنصرًا من قسم English Community. "
                    "لن يعيد البوت إنشاءها تلقائيًا بعد إعادة التشغيل."
                ),
                embed=None,
                view=None,
            )
        except discord.Forbidden:
            await interaction.edit_original_response(
                content="تعذر الحذف. أعطِ البوت صلاحية Manage Channels ورتبته فوق القنوات المطلوبة.",
                embed=None,
                view=None,
            )
        except discord.HTTPException as exc:
            self.bot.logger.exception(
                "Could not disable English channels in guild %s", self.guild_id
            )
            await interaction.edit_original_response(
                content=f"تعذر حذف بعض القنوات: {str(exc)[:250]}",
                embed=None,
                view=None,
            )

    @discord.ui.button(
        label="إلغاء",
        style=discord.ButtonStyle.secondary,
        emoji="↩️",
        custom_id="rex:admin:cancel_remove_english",
    )
    async def cancel_remove(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="تم إلغاء حذف الرومات الإنجليزية. لم يتم تغيير أي شيء.",
            embed=None,
            view=None,
        )


class DeleteChannelsDropdown(discord.ui.Select):
    """Multi-select up to 25 channels on the current page."""
    def __init__(self, parent, channels):
        self.parent_view = parent
        self.page_channel_ids = {channel.id for channel in channels}
        options = []
        for channel in channels:
            category = getattr(channel, "category", None)
            category_name = category.name if category else "بدون تصنيف"
            if isinstance(channel, discord.VoiceChannel):
                kind = "صوتي"
            elif isinstance(channel, discord.StageChannel):
                kind = "منصة"
            elif isinstance(channel, discord.ForumChannel):
                kind = "منتدى"
            elif isinstance(channel, discord.TextChannel):
                kind = "نصي"
            else:
                kind = "قناة"
            description = f"{kind} • {category_name}"[:100]
            options.append(
                discord.SelectOption(
                    label=channel.name[:100],
                    value=str(channel.id),
                    description=description,
                    default=channel.id in parent.selected_channel_ids,
                )
            )
        super().__init__(
            placeholder="اختر قناة أو أكثر من هذه الصفحة",
            min_values=0,
            max_values=max(1, len(options)),
            options=options,
            row=0,
        )

    async def callback(self, interaction: discord.Interaction):
        selected = set(self.parent_view.selected_channel_ids)
        selected.difference_update(self.page_channel_ids)
        selected.update(int(value) for value in self.values)
        self.parent_view.selected_channel_ids = selected
        self.parent_view.refresh_select()
        await interaction.response.edit_message(
            content=self.parent_view.render_text(),
            view=self.parent_view,
        )


class DeleteChannelsConfirmView(discord.ui.View):
    """Second confirmation step for permanent deletion of explicitly selected channels."""
    def __init__(self, guild_id: int, owner_id: int, channel_ids: list[int]):
        super().__init__(timeout=120)
        self.guild_id = guild_id
        self.owner_id = owner_id
        self.channel_ids = list(dict.fromkeys(channel_ids))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if (
            interaction.guild_id != self.guild_id
            or interaction.user.id != self.owner_id
            or interaction.guild is None
            or interaction.guild.owner_id != self.owner_id
        ):
            await interaction.response.send_message(
                "هذا الحذف مخصص لمالك السيرفر الذي بدأ العملية فقط.",
                ephemeral=True,
            )
            return False
        return True

    @discord.ui.button(
        label="تأكيد الحذف النهائي",
        style=discord.ButtonStyle.danger,
        emoji="🗑️",
        row=0,
    )
    async def confirm_delete(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        if guild is None or guild.me is None or not guild.me.guild_permissions.manage_channels:
            await interaction.response.edit_message(
                content="تعذر الحذف: البوت يحتاج صلاحية Manage Channels.",
                view=None,
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        deleted = []
        missing = []
        failed = []
        for channel_id in self.channel_ids:
            channel = guild.get_channel(channel_id)
            if channel is None:
                missing.append(str(channel_id))
                continue
            channel_name = channel.name
            try:
                await channel.delete(
                    reason=f"Channel deletion explicitly confirmed by guild owner {self.owner_id}"
                )
                deleted.append(channel_name)
            except discord.Forbidden:
                failed.append(f"{channel_name}: لا توجد صلاحية كافية")
            except discord.HTTPException as exc:
                failed.append(f"{channel_name}: {str(exc)[:100]}")

        lines = [f"انتهى الحذف. تم حذف **{len(deleted)}** قناة."]
        if deleted:
            lines.append("المحذوفة: " + "، ".join(deleted[:20]))
        if missing:
            lines.append(f"تم تخطي **{len(missing)}** قناة لأنها لم تعد موجودة.")
        if failed:
            lines.append("تعذر حذف: " + "؛ ".join(failed[:10]))
        await interaction.edit_original_response(
            content="\n".join(lines),
            view=None,
        )

    @discord.ui.button(
        label="إلغاء",
        style=discord.ButtonStyle.secondary,
        emoji="↩️",
        row=0,
    )
    async def cancel_delete(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="تم إلغاء الحذف. لم يتم حذف أي قناة.",
            view=None,
        )


class DeleteChannelsPickerView(discord.ui.View):
    """Owner-only paginated multi-select channel picker."""
    PAGE_SIZE = 25

    def __init__(self, guild: discord.Guild, owner_id: int, channels):
        super().__init__(timeout=300)
        self.guild = guild
        self.guild_id = guild.id
        self.owner_id = owner_id
        self.channels = list(channels)
        self.page = 0
        self.selected_channel_ids: set[int] = set()
        self.refresh_select()

    @property
    def page_count(self) -> int:
        return max(1, (len(self.channels) + self.PAGE_SIZE - 1) // self.PAGE_SIZE)

    def current_page_channels(self):
        start = self.page * self.PAGE_SIZE
        return self.channels[start:start + self.PAGE_SIZE]

    def refresh_select(self):
        for child in list(self.children):
            if isinstance(child, DeleteChannelsDropdown):
                self.remove_item(child)
        page_channels = self.current_page_channels()
        if page_channels:
            self.add_item(DeleteChannelsDropdown(self, page_channels))
        self.previous_page.disabled = self.page <= 0
        self.next_page.disabled = self.page >= self.page_count - 1

    def render_text(self) -> str:
        selected_channels = [
            self.guild_channel_name(channel_id)
            for channel_id in self.selected_channel_ids
        ]
        selected_channels = [name for name in selected_channels if name]
        summary = "، ".join(selected_channels[:10])
        if len(selected_channels) > 10:
            summary += f"، و{len(selected_channels) - 10} أخرى"
        if not summary:
            summary = "لم تحدد أي قناة بعد."
        return (
            "### 🗑️ تحديد قنوات للحذف\n"
            "اختر قناة أو أكثر من القائمة، ثم تنقل بين الصفحات عند الحاجة.\n"
            f"الصفحة **{self.page + 1}/{self.page_count}** • "
            f"القنوات المحددة **{len(self.selected_channel_ids)}**\n"
            f"**المحدد:** {summary}\n\n"
            "لن تُحذف أي قناة حتى تضغط زر التأكيد النهائي. الحذف نهائي."
        )

    def guild_channel_name(self, channel_id: int) -> str | None:
        channel = self.channels_by_id.get(channel_id)
        return channel.name if channel else None

    @property
    def channels_by_id(self):
        return {channel.id: channel for channel in self.channels}

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if (
            interaction.guild_id != self.guild_id
            or interaction.user.id != self.owner_id
            or interaction.guild is None
            or interaction.guild.owner_id != self.owner_id
        ):
            await interaction.response.send_message(
                "قائمة الحذف مخصصة لمالك السيرفر الذي فتحها فقط.",
                ephemeral=True,
            )
            return False
        return True

    @discord.ui.button(
        label="السابق",
        style=discord.ButtonStyle.secondary,
        emoji="⬅️",
        row=1,
    )
    async def previous_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.page = max(0, self.page - 1)
        self.refresh_select()
        await interaction.response.edit_message(
            content=self.render_text(),
            view=self,
        )

    @discord.ui.button(
        label="التالي",
        style=discord.ButtonStyle.secondary,
        emoji="➡️",
        row=1,
    )
    async def next_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.page = min(self.page_count - 1, self.page + 1)
        self.refresh_select()
        await interaction.response.edit_message(
            content=self.render_text(),
            view=self,
        )

    @discord.ui.button(
        label="مسح التحديد",
        style=discord.ButtonStyle.secondary,
        emoji="🧹",
        row=2,
    )
    async def clear_selection(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.selected_channel_ids.clear()
        self.refresh_select()
        await interaction.response.edit_message(
            content=self.render_text(),
            view=self,
        )

    @discord.ui.button(
        label="مراجعة الحذف",
        style=discord.ButtonStyle.danger,
        emoji="🗑️",
        row=2,
    )
    async def review_delete(self, interaction: discord.Interaction, button: discord.ui.Button):
        selected = sorted(self.selected_channel_ids)
        if not selected:
            await interaction.response.send_message(
                "حدد قناة واحدة على الأقل أولاً.",
                ephemeral=True,
            )
            return
        names = [
            channel.name
            for channel_id in selected
            if (channel := self.guild.get_channel(channel_id)) is not None
        ]
        if not names:
            await interaction.response.send_message(
                "القنوات المحددة لم تعد موجودة. حدّث القائمة بالأمر من جديد.",
                ephemeral=True,
            )
            return
        preview = "\n".join(f"• {name}" for name in names[:20])
        if len(names) > 20:
            preview += f"\n• ... و{len(names) - 20} قناة أخرى"
        await interaction.response.edit_message(
            content=(
                "⚠️ **تأكيد حذف القنوات التالية نهائيًا؟**\n"
                f"{preview}\n\n"
                "لا يمكن التراجع عن حذف القنوات. اضغط تأكيد الحذف النهائي للمتابعة."
            ),
            view=DeleteChannelsConfirmView(
                self.guild_id,
                self.owner_id,
                [channel_id for channel_id in selected if self.guild.get_channel(channel_id)],
            ),
        )

    @discord.ui.button(
        label="إلغاء",
        style=discord.ButtonStyle.secondary,
        emoji="✖️",
        row=2,
    )
    async def cancel_picker(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="تم إلغاء قائمة الحذف. لم يتم حذف أي قناة.",
            view=None,
        )


class ServerBuildAdminPanelView(discord.ui.View):
    """Persistent controls published by the general /setup server builder."""
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        guild = interaction.guild
        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        if guild is None or member is None:
            return False
        if member.id == guild.owner_id or member.guild_permissions.administrator or member.guild_permissions.manage_guild:
            return True
        if any(role.permissions.manage_guild or role.permissions.administrator for role in member.roles):
            return True
        await interaction.response.send_message(
            "هذه اللوحة لمالك السيرفر والإدارة فقط.", ephemeral=True
        )
        return False

    @discord.ui.button(
        label="إزالة رومات الإنجليزية",
        style=discord.ButtonStyle.danger,
        emoji="🇬🇧",
        custom_id="aqaar:server-admin:remove-english",
        row=0,
    )
    async def remove_english(self, interaction: discord.Interaction, button: discord.ui.Button):
        config = await self.bot.db.get_setting(interaction.guild_id, "rex_setup_config", {})
        if isinstance(config, dict) and config.get("english_channels_enabled") is False:
            await interaction.response.send_message(
                "رومات الإنجليزية متوقفة بالفعل.", ephemeral=True
            )
            return
        await interaction.response.send_message(
            "سيُحذف قسم **English Community** الذي أنشأه البوت فقط، ولن تُحذف أي قناة أخرى. أكّد العملية:",
            ephemeral=True,
            view=RexEnglishChannelsConfirmView(
                self.bot, interaction.guild_id, interaction.user.id
            ),
        )

    @discord.ui.button(
        label="حالة الحماية",
        style=discord.ButtonStyle.secondary,
        emoji="🛡️",
        custom_id="aqaar:server-admin:security-status",
        row=0,
    )
    async def security_status(self, interaction: discord.Interaction, button: discord.ui.Button):
        config = await self.bot.db.get_setting(
            interaction.guild_id, "server_security_config", {}
        )
        enabled = isinstance(config, dict) and bool(config.get("enabled"))
        delay = 10
        ticket = await self.bot.db.get_setting(
            interaction.guild_id, "ticket_auto_reply_config", {}
        )
        if isinstance(ticket, dict):
            delay = int(ticket.get("delay_seconds", 10) or 10)
        await interaction.response.send_message(
            f"حماية السبام: **{'مفعّلة' if enabled else 'متوقفة'}**\n"
            f"الرد التلقائي في التذاكر: **{delay} ثانية**.",
            ephemeral=True,
        )

    @discord.ui.button(
        label="تبديل الحماية",
        style=discord.ButtonStyle.primary,
        emoji="🛡️",
        custom_id="aqaar:server-admin:toggle-security",
        row=0,
    )
    async def toggle_security(self, interaction: discord.Interaction, button: discord.ui.Button):
        config = await self.bot.db.get_setting(
            interaction.guild_id, "server_security_config", {}
        )
        if not isinstance(config, dict):
            config = {}
        config["enabled"] = not bool(config.get("enabled", False))
        config.setdefault("window_seconds", 8)
        config.setdefault("max_messages", 8)
        config.setdefault("mention_limit", 6)
        config.setdefault("timeouts", [60, 300, 3600, 86400])
        await self.bot.db.set_setting(
            interaction.guild_id, "server_security_config", config
        )
        await interaction.response.send_message(
            "تم " + ("تشغيل" if config["enabled"] else "إيقاف") +
            " حماية السبام والتايم آوت.",
            ephemeral=True,
        )


class RexBuildPreviewView(discord.ui.View):
    """A guarded preview. No server changes occur until the requester confirms."""
    def __init__(self, bot, requester_id: int):
        super().__init__(timeout=180)
        self.bot = bot
        self.requester_id = requester_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        guild = interaction.guild
        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        if guild is None or member is None:
            await interaction.response.send_message("افتح المعاينة من داخل السيرفر.", ephemeral=True)
            return False
        if member.id != guild.owner_id:
            await interaction.response.send_message(
                "هذا الإجراء محجوز لمالك السيرفر الأصلي فقط. لا تكفي صلاحية الإدارة أو رتبة المشرف.",
                ephemeral=True,
            )
            return False
        return True

    @discord.ui.button(
        label="تأكيد وبناء السيرفر",
        style=discord.ButtonStyle.success,
        emoji="⚔️",
        custom_id="rex:staybreaks:confirm",
        row=0,
    )
    async def confirm_build(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message("السيرفر غير متاح.", ephemeral=True)
            return
        if interaction.user.id != guild.owner_id:
            await interaction.response.send_message(
                "فقط مالك السيرفر الأصلي يستطيع تأكيد بناء REX.",
                ephemeral=True,
            )
            return
        bot_member = guild.me
        required = (
            "manage_guild", "manage_roles", "manage_channels",
            "manage_messages", "moderate_members",
        )
        missing = [
            name for name in required
            if bot_member is None or not getattr(bot_member.guild_permissions, name, False)
        ]
        if missing:
            await interaction.response.send_message(
                "لا أستطيع البدء قبل منح البوت الصلاحيات التالية: "
                + ", ".join(missing),
                ephemeral=True,
            )
            return
        cog = self.bot.get_cog("GameCommunityCog")
        if cog is None:
            await interaction.response.send_message("وحدة REX غير جاهزة حاليًا.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            if guild.name != "REX":
                await guild.edit(name="REX", reason="Owner requested REX Minecraft community setup")
            channels, categories = await cog.setup_rex(
                guild, interaction.channel, interaction.user
            )
            minecraft_summary = await cog.setup_minecraft_hub(guild)
            extra = await cog.apply_server_defaults(guild, "rex_minecraft")
            problems = extra.get("problems", []) if isinstance(extra, dict) else []
            native_onboarding_summary = ""
            try:
                native_onboarding_summary = await cog.configure_minecraft_native_onboarding(guild)
            except RuntimeError as onboarding_error:
                problems.append(str(onboarding_error))
            except (discord.Forbidden, discord.HTTPException) as onboarding_error:
                self.bot.logger.exception(
                    "Could not enable native Minecraft onboarding in guild %s",
                    guild.id,
                )
                problems.append(
                    f"تعذر تفعيل أسئلة Discord الأصلية: {str(onboarding_error)[:180]}"
                )
            try:
                await interaction.message.edit(view=None)
            except (discord.HTTPException, AttributeError):
                pass
            summary = (
                "✅ **اكتمل تجهيز سيرفر REX لمجتمع Minecraft.**\n"
                f"هيكل REX الأساسي: **{categories} أقسام** • **{channels} قناة نصية**\n"
                "تم إنشاء أقسام Minecraft الإضافية، وقنوات Java وBedrock والمودات والبناء والملصقات والصوت.\n"
                "تم تجهيز التذاكر والرد التلقائي والحماية ولوحة الإدارة والسجلات.\n\n"
                + minecraft_summary
                + ("\n\n" + native_onboarding_summary if native_onboarding_summary else "")
            )
            if problems:
                summary += "\n\n**ملاحظات تحتاج انتباهك:**\n" + "\n".join(
                    f"• {str(problem)[:220]}" for problem in problems[:5]
                )
            await interaction.followup.send(summary, ephemeral=True)
        except Exception as exc:
            self.bot.logger.exception("REX Minecraft build failed in guild %s", guild.id)
            try:
                await interaction.message.edit(view=None)
            except (discord.HTTPException, AttributeError):
                pass
            await interaction.followup.send(
                f"تعذر إكمال البناء: {str(exc)[:450]}",
                ephemeral=True,
            )

    @discord.ui.button(
        label="إلغاء المعاينة",
        style=discord.ButtonStyle.secondary,
        emoji="✖️",
        custom_id="rex:staybreaks:cancel",
        row=0,
    )
    async def cancel_build(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="تم إلغاء المعاينة. لم يتم إنشاء أو تعديل أي شيء.",
            view=None,
        )



ORBS_TRACKER_DB = Path("/data/orbs-tracker.sqlite3")
ORBS_QUEST_HOME_URL = "https://discord.com/quest-home"
ORBS_HELP_URL = "https://support.discord.com/hc/en-us/articles/30593690165783-Discord-Orbs-FAQ"


def _orbs_open_db():
    ORBS_TRACKER_DB.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(ORBS_TRACKER_DB), timeout=10)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS orbs_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            task_name TEXT NOT NULL,
            reward INTEGER NOT NULL CHECK (reward > 0),
            created_at TEXT NOT NULL
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS orbs_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            task_name TEXT NOT NULL,
            reward INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'new',
            created_at TEXT NOT NULL,
            completed_at TEXT
        )
        """
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_orbs_entries_user ON orbs_entries(user_id, id DESC)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_orbs_tasks_user ON orbs_tasks(user_id, status, id DESC)"
    )
    connection.commit()
    return connection


def _orbs_now():
    import datetime as _datetime
    return _datetime.datetime.now(_datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _orbs_record(user_id: int, task_name: str, reward: int) -> None:
    connection = _orbs_open_db()
    try:
        connection.execute(
            "INSERT INTO orbs_entries (user_id, task_name, reward, created_at) VALUES (?, ?, ?, ?)",
            (str(user_id), task_name[:80], int(reward), _orbs_now()),
        )
        connection.commit()
    finally:
        connection.close()


def _orbs_get_progress(user_id: int):
    connection = _orbs_open_db()
    try:
        total = connection.execute(
            "SELECT COALESCE(SUM(reward), 0) FROM orbs_entries WHERE user_id = ?",
            (str(user_id),),
        ).fetchone()[0]
        rows = connection.execute(
            "SELECT task_name, reward, created_at FROM orbs_entries WHERE user_id = ? ORDER BY id DESC LIMIT 10",
            (str(user_id),),
        ).fetchall()
        return int(total or 0), rows
    finally:
        connection.close()


def _orbs_add_task(user_id: int, task_name: str, reward: int = 0) -> int:
    connection = _orbs_open_db()
    try:
        cursor = connection.execute(
            "INSERT INTO orbs_tasks (user_id, task_name, reward, status, created_at) VALUES (?, ?, ?, 'new', ?)",
            (str(user_id), task_name[:100], int(reward), _orbs_now()),
        )
        connection.commit()
        return int(cursor.lastrowid)
    finally:
        connection.close()


def _orbs_list_tasks(user_id: int):
    connection = _orbs_open_db()
    try:
        return connection.execute(
            "SELECT id, task_name, reward, status, created_at FROM orbs_tasks WHERE user_id = ? ORDER BY CASE status WHEN 'new' THEN 0 ELSE 1 END, id DESC LIMIT 25",
            (str(user_id),),
        ).fetchall()
    finally:
        connection.close()


def _orbs_complete_task(user_id: int, task_id: int, reward_received: int = 0):
    connection = _orbs_open_db()
    try:
        row = connection.execute(
            "SELECT task_name, reward, status FROM orbs_tasks WHERE id = ? AND user_id = ?",
            (int(task_id), str(user_id)),
        ).fetchone()
        if not row:
            return None
        task_name, old_reward, status = row
        if status == "completed":
            return (task_name, int(old_reward), True)
        now = _orbs_now()
        actual_reward = max(0, min(10000, int(reward_received)))
        connection.execute(
            "UPDATE orbs_tasks SET status = 'completed', reward = ?, completed_at = ? WHERE id = ? AND user_id = ?",
            (actual_reward, now, int(task_id), str(user_id)),
        )
        if actual_reward > 0:
            connection.execute(
                "INSERT INTO orbs_entries (user_id, task_name, reward, created_at) VALUES (?, ?, ?, ?)",
                (str(user_id), task_name[:80], actual_reward, now),
            )
        connection.commit()
        return (task_name, actual_reward, False)
    finally:
        connection.close()


class OrbsTaskModal(discord.ui.Modal, title="إضافة مهمة إلى قائمتك"):
    task_name = discord.ui.TextInput(
        label="اسم المهمة كما تظهر في Discord",
        placeholder="اكتب اسم المهمة",
        required=True,
        max_length=100,
    )
    reward = discord.ui.TextInput(
        label="المكافأة المتوقعة (اختياري)",
        placeholder="اكتب الرقم أو اتركه فارغاً",
        required=False,
        max_length=6,
    )

    def __init__(self, owner_id: int):
        super().__init__(timeout=180)
        self.owner_id = int(owner_id)

    async def on_submit(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "هذه القائمة مخصصة لحسابك فقط.",
                ephemeral=interaction.guild is not None,
            )
            return
        task = str(self.task_name.value).strip()
        if not task:
            await interaction.response.send_message(
                "اكتب اسم المهمة أولاً.",
                ephemeral=interaction.guild is not None,
            )
            return
        raw_reward = str(self.reward.value or "").strip()
        try:
            amount = int(raw_reward) if raw_reward else 0
        except ValueError:
            await interaction.response.send_message(
                "المكافأة يجب أن تكون رقماً صحيحاً أو تتركها فارغة.",
                ephemeral=interaction.guild is not None,
            )
            return
        if amount < 0 or amount > 10000:
            await interaction.response.send_message(
                "المكافأة يجب أن تكون بين 0 و10000.",
                ephemeral=interaction.guild is not None,
            )
            return
        try:
            task_id = await asyncio.to_thread(
                _orbs_add_task, interaction.user.id, task, amount
            )
        except Exception:
            await interaction.response.send_message(
                "تعذر حفظ المهمة الآن.",
                ephemeral=interaction.guild is not None,
            )
            return
        reward_text = f" والمكافأة المتوقعة **{amount:,} Orbs**" if amount else ""
        await interaction.response.send_message(
            f"✅ أُضيفت المهمة إلى قائمتك برقم **#{task_id}**{reward_text}.",
            ephemeral=interaction.guild is not None,
        )


class OrbsTaskSelect(discord.ui.Select):
    def __init__(self, owner_id: int, tasks):
        self.owner_id = int(owner_id)
        options = [
            discord.SelectOption(
                label=str(row[1])[:100],
                value=str(row[0]),
                description=(f"المكافأة المتوقعة: {int(row[2])} Orbs" if int(row[2]) else "مكافأة غير محددة"),
            )
            for row in tasks if row[3] == "new"
        ][:25]
        super().__init__(
            placeholder="اختر المهمة التي أكملتها",
            min_values=1,
            max_values=1,
            options=options,
            disabled=not options,
        )

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "هذه القائمة مخصصة لصاحبها فقط.",
                ephemeral=interaction.guild is not None,
            )
            return
        self.view.selected_task_id = int(self.values[0])
        await interaction.response.send_message(
            "تم اختيار المهمة. اضغط **تأكيد الإنجاز** بعد التأكد أنك أكملتها فعلاً في Discord.",
            ephemeral=interaction.guild is not None,
        )


class OrbsTaskCompleteModal(discord.ui.Modal, title="تأكيد إنجاز المهمة"):
    reward_received = discord.ui.TextInput(
        label="كم Orbs استلمت فعلياً؟",
        placeholder="اكتب العدد أو اتركه فارغاً إذا لم تستلم مكافأة",
        required=False,
        max_length=6,
    )

    def __init__(self, owner_id: int, task_id: int):
        super().__init__(timeout=180)
        self.owner_id = int(owner_id)
        self.task_id = int(task_id)

    async def on_submit(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "هذا التأكيد مخصص لصاحب القائمة فقط.",
                ephemeral=interaction.guild is not None,
            )
            return
        raw = str(self.reward_received.value or "").strip()
        try:
            amount = int(raw) if raw else 0
        except ValueError:
            await interaction.response.send_message(
                "اكتب عدد Orbs كرقم صحيح أو اتركه فارغاً.",
                ephemeral=interaction.guild is not None,
            )
            return
        if amount < 0 or amount > 10000:
            await interaction.response.send_message(
                "العدد يجب أن يكون بين 0 و10000.",
                ephemeral=interaction.guild is not None,
            )
            return
        try:
            result = await asyncio.to_thread(
                _orbs_complete_task, self.owner_id, self.task_id, amount
            )
        except Exception:
            await interaction.response.send_message(
                "تعذر تحديث حالة المهمة.",
                ephemeral=interaction.guild is not None,
            )
            return
        if result is None:
            response = "المهمة غير موجودة في قائمتك."
        else:
            task_name, actual_reward, already_done = result
            if already_done:
                response = f"المهمة مكتملة مسبقاً: **{discord.utils.escape_markdown(task_name)}**."
            elif actual_reward:
                response = (
                    f"✅ تم تسجيل إنجاز **{discord.utils.escape_markdown(task_name)}**. "
                    f"تمت إضافة **{actual_reward:,} Orbs** إلى مجموعك المسجل."
                )
            else:
                response = (
                    f"✅ تم تسجيل إنجاز **{discord.utils.escape_markdown(task_name)}**. "
                    "لم يُضف رصيد لأنك تركت المكافأة فارغة."
                )
        await interaction.response.send_message(
            response + "\nهذا تسجيل يدوي منك، وليس تحققاً آلياً من Discord.",
            ephemeral=interaction.guild is not None,
        )


class OrbsTaskActionsView(discord.ui.View):
    def __init__(self, owner_id: int, tasks):
        super().__init__(timeout=180)
        self.owner_id = int(owner_id)
        self.selected_task_id = None
        self.add_item(OrbsTaskSelect(owner_id, tasks))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "هذه القائمة مخصصة لصاحبها فقط.",
                ephemeral=interaction.guild is not None,
            )
            return False
        return True

    @discord.ui.button(label="تأكيد الإنجاز", style=discord.ButtonStyle.success, emoji="✅")
    async def confirm_complete(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.selected_task_id is None:
            await interaction.response.send_message(
                "اختر مهمة من القائمة أولاً.",
                ephemeral=interaction.guild is not None,
            )
            return
        await interaction.response.send_modal(
            OrbsTaskCompleteModal(self.owner_id, self.selected_task_id)
        )


class OrbsTrackerView(discord.ui.View):
    def __init__(self, owner_id: int):
        super().__init__(timeout=180)
        self.owner_id = int(owner_id)
        self.add_item(
            discord.ui.Button(
                label="فتح مهام Discord",
                style=discord.ButtonStyle.link,
                url=ORBS_QUEST_HOME_URL,
                emoji="✨",
            )
        )
        self.add_item(
            discord.ui.Button(
                label="دليل Orbs الرسمي",
                style=discord.ButtonStyle.link,
                url=ORBS_HELP_URL,
                emoji="📘",
            )
        )

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "هذه اللوحة مخصصة للشخص الذي فتح أمر /orbs.",
                ephemeral=interaction.guild is not None,
            )
            return False
        return True

    @discord.ui.button(label="إضافة مهمة", style=discord.ButtonStyle.primary, emoji="➕")
    async def add_task(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(OrbsTaskModal(self.owner_id))

    @discord.ui.button(label="مهامي", style=discord.ButtonStyle.secondary, emoji="📋")
    async def show_tasks(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            tasks = await asyncio.to_thread(_orbs_list_tasks, self.owner_id)
        except Exception:
            await interaction.response.send_message(
                "تعذر تحميل قائمتك الآن.",
                ephemeral=interaction.guild is not None,
            )
            return
        if not tasks:
            await interaction.response.send_message(
                "قائمتك فارغة. افتح مهام Discord، ثم أضف المهام التي تظهر لك باستخدام زر **إضافة مهمة**.",
                ephemeral=interaction.guild is not None,
            )
            return
        lines = []
        for task_id, name, reward, status, created_at in tasks:
            state = "✅ مكتملة" if status == "completed" else "🆕 جديدة"
            reward_label = f" — {int(reward):,} Orbs" if int(reward) else ""
            lines.append(
                f"#{task_id} **{discord.utils.escape_markdown(name)}** — {state}{reward_label}"
            )
        embed = discord.Embed(
            title="📋 قائمة مهام Orbs",
            description="\n".join(lines)[:4000],
            colour=discord.Colour(0x7652D6),
        )
        embed.set_footer(text="القائمة التي أضفتها بنفسك؛ ليست قراءة مباشرة من حساب Discord.")
        pending_tasks = [row for row in tasks if row[3] == "new"]
        action_view = OrbsTaskActionsView(self.owner_id, pending_tasks) if pending_tasks else None
        await interaction.response.send_message(
            embed=embed,
            view=action_view,
            ephemeral=interaction.guild is not None,
        )

    @discord.ui.button(label="عرض سجلي", style=discord.ButtonStyle.success, emoji="📊")
    async def show_progress(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            total, rows = await asyncio.to_thread(_orbs_get_progress, self.owner_id)
        except Exception:
            await interaction.response.send_message(
                "تعذر قراءة السجل الآن.",
                ephemeral=interaction.guild is not None,
            )
            return
        if not rows:
            description = "لم تسجل أي مكافآت بعد."
        else:
            lines = [
                f"• **{discord.utils.escape_markdown(name)}** — {int(reward):,} Orbs"
                for name, reward, created_at in rows
            ]
            description = "\n".join(lines)
            description += f"\n\n**إجمالي ما سجلته يدوياً: {total:,} Orbs**"
        embed = discord.Embed(
            title="📊 سجل Orbs الخاص بك",
            description=description,
            colour=discord.Colour(0x7652D6),
        )
        embed.set_footer(text="السجل خاص بك ويعتمد على المكافآت التي سجلتها يدوياً.")
        await interaction.response.send_message(
            embed=embed,
            ephemeral=interaction.guild is not None,
        )


class GameCommunityCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._restored: set[int] = set()
        self._message_bursts = defaultdict(deque)
        self._join_bursts = defaultdict(deque)
        self._bot_avatar_updated = False
        self._bot_banner_updated = False
        self._pending_ticket_replies: dict[int, asyncio.Task] = {}
        self._icon_restore_checked: set[int] = set()
        self._minecraft_post_cooldowns: dict[int, float] = {}
        self._adhkar_tasks: dict[int, asyncio.Task] = {}

    async def cog_load(self):
        self.bot.add_view(TicketPanelView(self.bot))
        self.bot.add_view(TicketCloseView(self.bot))
        self.bot.add_view(TopCraftRatingView(self.bot))
        self.bot.add_view(RexAdminPanelView(self.bot))
        self.bot.add_view(RexJoinQuestionsView(self.bot))
        self.bot.add_view(ServerBuildAdminPanelView(self.bot))

    async def cog_unload(self):
        tasks = tuple(self._pending_ticket_replies.values())
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._pending_ticket_replies.clear()
        adhkar_tasks = tuple(self._adhkar_tasks.values())
        for task in adhkar_tasks:
            task.cancel()
        if adhkar_tasks:
            await asyncio.gather(*adhkar_tasks, return_exceptions=True)
        self._adhkar_tasks.clear()


        @app_commands.command(
        name="orbs",
        description="افتح مهام Discord Orbs وأدر قائمتك وسجّل إنجازاتك",
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.allowed_installs(guilds=True, users=True)
    async def orbs_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="✨ Discord Orbs",
            description=(
                "افتح مهام Discord الرسمية، ثم أضف المهام التي تظهر لك إلى قائمتك. "
                "بعد ما تنفذ المهمة بنفسك، اخترها من قائمة مهامي واضغط تأكيد الإنجاز.\n\n"
                "تنبيه: لا يستطيع البوت قراءة مهام حسابك الخاصة أو تنفيذها نيابةً عنك؛ "
                "زر الفتح ينقلك إلى Discord فقط."
            ),
            colour=discord.Colour(0x7652D6),
        )
        embed.set_footer(text="قائمة وسجل شخصيان لحسابك داخل البوت.")
        await interaction.response.send_message(
            embed=embed,
            view=OrbsTrackerView(interaction.user.id),
            ephemeral=interaction.guild is not None,
        )

    async def _fetch_adhkar_json(self, session: aiohttp.ClientSession, url: str):
        async with session.get(
            url,
            headers={"User-Agent": "AqaarRiyadhBot/1.0 (Hisn Al-Muslim index)"},
        ) as response:
            response.raise_for_status()
            raw = await response.text()
        return json.loads(raw.lstrip("\ufeff"))

    @staticmethod
    def _adhkar_group_for_title(title: str) -> str:
        value = str(title or "").casefold()
        groups = [
            ("أذكار اليوم والليلة", ("الصباح", "المساء", "النوم", "الاستيقاظ", "الوتر", "التسبيح", "التهليل", "التكبير", "الاستغفار", "التوبة")),
            ("الصلاة والطهارة والمسجد", ("الصلاة", "الصلاة", "الوضوء", "الأذان", "الآذان", "الركوع", "السجود", "التشهد", "المسجد")),
            ("البيت والطعام واللباس", ("المنزل", "البيت", "الخلاء", "الطعام", "الشراب", "الثوب", "لبس", "اللباس")),
            ("السفر والحج والمواسم", ("السفر", "المسافر", "الركوب", "القرية", "البلدة", "السوق", "الحج", "العمرة", "عرفة", "الصائم", "إفطار", "المطر", "الريح", "الرعد", "الهلال")),
            ("المرض والهم والحفظ", ("المرض", "المريض", "الهم", "الحزن", "الكرب", "الخوف", "الظلم", "الوسوسة", "الشيطان", "الدين", "المصيبة", "الأولاد", "الفزع", "العين")),
            ("الأسرة والمجتمع والآداب", ("المولود", "المتزوج", "الزواج", "العطاس", "المجلس", "السلام", "المعروف", "المدح", "الحب", "التعزية", "الميت", "القبور")),
        ]
        for group_name, keywords in groups:
            if any(keyword in value for keyword in keywords):
                return group_name
        return "أدعية وأذكار متنوعة"

    async def setup_adhkar_channel(self, guild: discord.Guild) -> str:
        """Create the adhkar room inside the existing Start Here category."""
        bot_member = guild.me
        if bot_member is None or not bot_member.guild_permissions.manage_channels:
            raise PermissionError("البوت يحتاج صلاحية Manage Channels لإنشاء قناة الأذكار.")

        timeout = aiohttp.ClientTimeout(total=25, connect=10)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            catalog = await self._fetch_adhkar_json(
                session, "https://www.hisnmuslim.com/api/ar/husn_ar.json"
            )
        entries = catalog.get("العربية", []) if isinstance(catalog, dict) else []
        valid_entries = []
        for item in entries if isinstance(entries, list) else []:
            try:
                chapter_id = int(item.get("ID", 0))
            except (TypeError, ValueError):
                continue
            title = str(item.get("TITLE", "")).strip()
            if chapter_id > 0 and title:
                valid_entries.append({"id": chapter_id, "title": title})
        if not valid_entries:
            raise RuntimeError("لم أستطع قراءة فهرس حصن المسلم. لم أنشئ قناة فارغة.")

        category = next(
            (
                item for item in guild.categories
                if "البداية والتعريف" in item.name
                or "START HERE" in item.name.upper()
                or "آيات" in item.name
                or "AYAT" in item.name.upper()
            ),
            None,
        )
        if category is None:
            category = await guild.create_category(
                "🧭・البداية والتعريف",
                reason="إنشاء قسم البداية والتعريف لقناة الأذكار",
            )

        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(config, dict):
            config = {}
        saved_channel_id = int(config.get("adhkar_channel_id", 0) or 0)
        channel = guild.get_channel(saved_channel_id) if saved_channel_id else None
        if not isinstance(channel, discord.TextChannel):
            channel = (
                discord.utils.get(category.text_channels, name="الأذكار")
                or discord.utils.get(
                    category.text_channels,
                    name=_topcraft_style_name("أذكار"),
                )
            )
        if not isinstance(channel, discord.TextChannel):
            channel = discord.utils.get(guild.text_channels, name="الأذكار")

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                view_channel=True,
                read_message_history=True,
                send_messages=False,
                add_reactions=False,
            ),
            bot_member: discord.PermissionOverwrite(
                view_channel=True,
                read_message_history=True,
                send_messages=True,
                embed_links=True,
                attach_files=True,
                manage_messages=True,
            ),
        }
        if isinstance(channel, discord.TextChannel):
            await channel.edit(
                category=category,
                overwrites=overwrites,
                topic="أذكار من حصن المسلم • ينشر REX ذكرًا جديدًا حسب الجدول الذي تحدده الإدارة.",
                reason="وضع قناة الأذكار داخل البداية والتعريف",
            )
        else:
            channel = await guild.create_text_channel(
                "الأذكار",
                category=category,
                overwrites=overwrites,
                topic="أذكار من حصن المسلم • ينشر REX ذكرًا جديدًا حسب الجدول الذي تحدده الإدارة.",
                reason="إنشاء قناة الأذكار داخل البداية والتعريف",
            )

        old_message_ids = config.get("adhkar_message_ids", [])
        if isinstance(old_message_ids, list):
            for old_message_id in old_message_ids:
                try:
                    old_message = await channel.fetch_message(int(old_message_id))
                    if self.bot.user and old_message.author.id == self.bot.user.id:
                        await old_message.delete(
                            reason="Replace old static adhkar board with scheduled photo cards"
                        )
                except (ValueError, discord.NotFound, discord.Forbidden, discord.HTTPException):
                    pass
        config["adhkar_message_ids"] = []

        config["adhkar_channel_id"] = channel.id
        config["adhkar_catalog_entries"] = valid_entries
        config.setdefault("adhkar_cursor", 0)
        config["adhkar_source"] = "hisnmuslim"
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)

        intro_id = int(config.get("adhkar_intro_message_id", 0) or 0)
        intro = None
        if intro_id:
            try:
                intro = await channel.fetch_message(intro_id)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                intro = None
        intro_embed = discord.Embed(
            title="🕌 الأذكار اليومية",
            description=(
                "هنا ينشر عقار الرياض ذكرًا جديدًا بصورة تحمل نص الذكر.\n"
                "حدد من لوحة الإدارة **وقت نشر الأذكار** لتحديد الفاصل بين المنشورات.\n"
                "الحد الأدنى دقيقة واحدة، ويمكنك إيقاف النشر بوضع الفاصل 0."
            ),
            colour=discord.Colour(0x176B5B),
        )
        intro_embed.add_field(
            name="المصدر",
            value="[حصن المسلم من أذكار الكتاب والسنة](https://www.hisnmuslim.com/)",
            inline=False,
        )
        intro_embed.set_footer(text="القناة للقراءة • الإعداد من لوحة إدارة REX")
        if intro is not None and intro.author.id == self.bot.user.id:
            await intro.edit(embed=intro_embed)
        else:
            intro = await channel.send(
                embed=intro_embed,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        config["adhkar_intro_message_id"] = intro.id
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
        return (
            f"✅ تم تجهيز {channel.mention} داخل قسم **{category.name}**. "
            f"الفهرس يحتوي على **{len(valid_entries)} بابًا** من حصن المسلم. "
            "حدد الفاصل الزمني من زر «وقت نشر الأذكار» لتبدأ المنشورات المصوّرة."
        )

    async def set_adhkar_schedule(self, guild: discord.Guild, minutes: int) -> str:
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(config, dict):
            config = {}
        channel_id = int(config.get("adhkar_channel_id", 0) or 0)
        channel = guild.get_channel(channel_id) if channel_id else None
        if not isinstance(channel, discord.TextChannel):
            raise RuntimeError("أنشئ قناة الأذكار أولًا من زر «إنشاء قناة الأذكار».")

        if minutes == 0:
            config["adhkar_schedule_enabled"] = False
            await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
            task = self._adhkar_tasks.pop(guild.id, None)
            if task and not task.done():
                task.cancel()
            return "⏸️ تم إيقاف النشر المجدول. القناة والمنشورات السابقة لم تتغير."

        if minutes < 1 or minutes > 10080:
            raise ValueError("اختر عددًا من 1 إلى 10080 دقيقة، أو 0 لإيقاف النشر.")
        config["adhkar_interval_seconds"] = minutes * 60
        config["adhkar_schedule_enabled"] = True
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
        await self._start_adhkar_scheduler(guild)
        if minutes < 60:
            interval_label = f"{minutes} دقيقة"
        elif minutes % 60 == 0:
            interval_label = f"{minutes // 60} ساعة"
        else:
            interval_label = f"{minutes} دقيقة"
        return (
            f"✅ تم تشغيل النشر في {channel.mention} كل **{interval_label}**. "
            "سيبدأ أول منشور بعد انتهاء الفاصل المحدد."
        )

    async def _start_adhkar_scheduler(self, guild: discord.Guild) -> None:
        old_task = self._adhkar_tasks.get(guild.id)
        if old_task and not old_task.done():
            old_task.cancel()
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(config, dict) or not config.get("adhkar_schedule_enabled"):
            self._adhkar_tasks.pop(guild.id, None)
            return
        channel_id = int(config.get("adhkar_channel_id", 0) or 0)
        if not isinstance(guild.get_channel(channel_id), discord.TextChannel):
            self._adhkar_tasks.pop(guild.id, None)
            return
        self._adhkar_tasks[guild.id] = asyncio.create_task(
            self._adhkar_scheduler_loop(guild.id),
            name=f"rex-adhkar-{guild.id}",
        )

    async def _load_adhkar_photo(self, photo_index: int) -> tuple[bytes | None, str]:
        photos = [
            (
                "https://commons.wikimedia.org/wiki/Special:FilePath/Holy%20Kaaba.jpg?width=1600",
                "الكعبة المشرفة • Wikimedia Commons CC0",
            ),
            (
                "https://commons.wikimedia.org/wiki/Special:FilePath/Sultanahmet_mosque.jpg?width=1600",
                "مسجد السلطان أحمد • Wikimedia Commons CC0",
            ),
            (
                "https://commons.wikimedia.org/wiki/Special:FilePath/Mosque%2C%20Paris.jpg?width=1600",
                "صورة مسجد • Wikimedia Commons CC0",
            ),
        ]
        url, credit = photos[photo_index % len(photos)]
        cache = Path("/data/adhkar-backgrounds")
        await asyncio.to_thread(cache.mkdir, parents=True, exist_ok=True)
        target = cache / f"photo-{photo_index % len(photos)}.jpg"
        if target.is_file():
            try:
                raw = await asyncio.to_thread(target.read_bytes)
                with Image.open(io.BytesIO(raw)) as test:
                    test.verify()
                return raw, credit
            except Exception:
                try:
                    await asyncio.to_thread(target.unlink)
                except OSError:
                    pass

        timeout = aiohttp.ClientTimeout(total=22, connect=10)
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(
                    url,
                    headers={"User-Agent": "AqaarRiyadhBot/1.0 (adhkar photo cards)"},
                    allow_redirects=True,
                ) as response:
                    response.raise_for_status()
                    raw = await response.read()
            if not raw or len(raw) > 8 * 1024 * 1024:
                raise ValueError("حجم صورة الخلفية غير صالح.")
            with Image.open(io.BytesIO(raw)) as test:
                if test.format not in {"JPEG", "PNG", "WEBP"}:
                    raise ValueError("صيغة صورة الخلفية غير مدعومة.")
                test.verify()
            await asyncio.to_thread(target.write_bytes, raw)
            return raw, credit
        except Exception:
            self.bot.logger.warning(
                "Could not download Wikimedia photo %s; using local design",
                photo_index % len(photos),
                exc_info=True,
            )
            return None, "تصميم REX"

    async def _fetch_next_adhkar(self, guild_id: int) -> tuple[str, str, int]:
        config = await self.bot.db.get_setting(guild_id, "rex_setup_config", {})
        entries = config.get("adhkar_catalog_entries", []) if isinstance(config, dict) else []
        if not entries:
            raise RuntimeError("فهرس الأذكار غير محفوظ. أعد إنشاء قناة الأذكار.")
        cursor = max(0, int(config.get("adhkar_cursor", 0) or 0))
        timeout = aiohttp.ClientTimeout(total=25, connect=10)
        last_error = None
        for offset in range(min(4, len(entries))):
            entry_index = (cursor + offset) % len(entries)
            entry = entries[entry_index]
            chapter_id = int(entry.get("id", 0) or 0)
            try:
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    data = await self._fetch_adhkar_json(
                        session,
                        f"https://www.hisnmuslim.com/api/ar/{chapter_id}.json",
                    )
                if not isinstance(data, dict) or not data:
                    continue
                chapter_title = next(iter(data.keys()))
                items = data.get(chapter_title, [])
                if not isinstance(items, list) or not items:
                    continue
                item_index = (cursor // max(1, len(entries))) % len(items)
                item = items[item_index]
                quote = str(item.get("ARABIC_TEXT", "")).strip()
                if not quote:
                    continue
                try:
                    repeat = max(1, int(item.get("REPEAT", 1) or 1))
                except (TypeError, ValueError):
                    repeat = 1
                config["adhkar_cursor"] = cursor + offset + 1
                await self.bot.db.set_setting(guild_id, "rex_setup_config", config)
                return quote, str(chapter_title), repeat
            except Exception as exc:
                last_error = exc
                self.bot.logger.warning(
                    "Could not load adhkar chapter %s",
                    chapter_id,
                    exc_info=True,
                )
        raise RuntimeError(f"تعذر تحميل الذكر التالي من حصن المسلم: {last_error or 'لا يوجد نص صالح'}")

    async def _post_next_adhkar(self, guild: discord.Guild) -> None:
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        channel_id = int(config.get("adhkar_channel_id", 0) or 0) if isinstance(config, dict) else 0
        channel = guild.get_channel(channel_id) if channel_id else None
        if not isinstance(channel, discord.TextChannel):
            raise RuntimeError("قناة الأذكار غير موجودة.")
        quote, chapter_title, repeat = await self._fetch_next_adhkar(guild.id)
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        cursor = int(config.get("adhkar_cursor", 0) or 0) if isinstance(config, dict) else 0
        photo, credit = await self._load_adhkar_photo(cursor)
        image_bytes = await asyncio.to_thread(
            make_adhkar_quote_card,
            quote,
            chapter_title,
            photo,
            credit,
        )
        filename = "aqar-adhkar.jpg"
        embed = discord.Embed(
            title=f"🕌 {chapter_title[:240]}",
            description=(
                f"**التكرار: {repeat} مرات**\n"
                "[المصدر: حصن المسلم](https://www.hisnmuslim.com/)"
            ) if repeat > 1 else "[المصدر: حصن المسلم](https://www.hisnmuslim.com/)",
            colour=discord.Colour(0x176B5B),
        )
        embed.set_image(url=f"attachment://{filename}")
        embed.set_footer(text="عقار الرياض • تذكير بالأذكار • صورة الذكر مرفقة")
        await channel.send(
            embed=embed,
            file=discord.File(io.BytesIO(image_bytes), filename=filename),
            allowed_mentions=discord.AllowedMentions.none(),
        )

    async def _adhkar_scheduler_loop(self, guild_id: int) -> None:
        try:
            while not self.bot.is_closed():
                config = await self.bot.db.get_setting(guild_id, "rex_setup_config", {})
                if not isinstance(config, dict) or not config.get("adhkar_schedule_enabled"):
                    return
                interval = max(60, min(604800, int(config.get("adhkar_interval_seconds", 3600) or 3600)))
                await asyncio.sleep(interval)
                config = await self.bot.db.get_setting(guild_id, "rex_setup_config", {})
                if not isinstance(config, dict) or not config.get("adhkar_schedule_enabled"):
                    return
                guild = self.bot.get_guild(guild_id)
                if guild is None:
                    continue
                try:
                    await self._post_next_adhkar(guild)
                    self.bot.logger.info(
                        "REX scheduled adhkar published in guild %s",
                        guild_id,
                    )
                except Exception:
                    self.bot.logger.exception(
                        "REX scheduled adhkar failed in guild %s",
                        guild_id,
                    )
        except asyncio.CancelledError:
            raise
        finally:
            current = self._adhkar_tasks.get(guild_id)
            if current is asyncio.current_task():
                self._adhkar_tasks.pop(guild_id, None)

    async def connect_rex_voice(
        self, guild: discord.Guild, channel: discord.VoiceChannel
    ) -> discord.VoiceClient:
        bot_member = guild.me
        if bot_member is None:
            raise RuntimeError("تعذر العثور على حساب البوت داخل السيرفر.")
        permissions = channel.permissions_for(bot_member)
        if not all((permissions.view_channel, permissions.connect, permissions.speak)):
            raise RuntimeError("البوت يحتاج View Channel وConnect وSpeak في القناة الصوتية.")
        try:
            import nacl  # noqa: F401
        except ImportError as exc:
            raise RuntimeError(
                "مكتبة PyNaCl غير مثبتة. لا يمكن للبوت دخول الصوت حتى يكتمل تثبيت دعم الصوت."
            ) from exc
        try:
            import davey  # noqa: F401
        except ImportError as exc:
            raise RuntimeError(
                "مكتبة DAVE (davey) غير مثبتة. Discord يتطلبها للاتصال الصوتي الآمن."
            ) from exc

        if not discord.opus.is_loaded():
            for opus_name in ("libopus.so.0", "libopus.so", "libopus-0.dll"):
                try:
                    discord.opus.load_opus(opus_name)
                    break
                except OSError:
                    continue
            if not discord.opus.is_loaded():
                raise RuntimeError("لم أستطع تحميل مكتبة Opus. تأكد من تثبيت libopus0.")

        voice_client = guild.voice_client
        if voice_client and voice_client.is_connected():
            if voice_client.channel and voice_client.channel.id != channel.id:
                await voice_client.move_to(channel, timeout=12)
            return voice_client
        try:
            return await channel.connect(
                timeout=15,
                reconnect=False,
                self_deaf=False,
                self_mute=False,
            )
        except asyncio.TimeoutError as exc:
            raise RuntimeError(
                "لم يكتمل اتصال Discord الصوتي خلال 15 ثانية. تأكد من صلاحيات Connect وSpeak وأن القناة ليست ممتلئة."
            ) from exc

    @staticmethod
    def _extract_rex_stream(url: str) -> tuple[str, str, int | None, dict[str, str]]:
        import json
        import urllib.request
        from urllib.parse import urlencode
        import yt_dlp

        parsed = urlsplit(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        is_youtube = host == "youtube.com" or host.endswith(".youtube.com") or host == "youtu.be"
        is_spotify = (
            host == "spotify.com" or host.endswith(".spotify.com")
            or host == "spotify.link" or host.endswith(".spotify.link")
        )

        base_options = {
            "format": "bestaudio[acodec!=none]/best[acodec!=none]",
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "socket_timeout": 20,
            "retries": 2,
            "fragment_retries": 2,
            "extractor_retries": 1,
            "ignoreerrors": False,
        }

        def _valid_entry(info):
            if not isinstance(info, dict):
                return None
            if info.get("entries"):
                for entry in info.get("entries") or []:
                    if isinstance(entry, dict) and entry.get("url"):
                        duration = entry.get("duration")
                        try:
                            duration = int(duration) if duration is not None else None
                        except (TypeError, ValueError):
                            duration = None
                        if duration is None or duration <= 7200:
                            return entry
                return None
            return info if info.get("url") else None

        def _metadata_search_query():
            # Use public oEmbed metadata only. No Spotify audio, DRM, or private
            # playback endpoints are accessed.
            endpoint = (
                "https://open.spotify.com/oembed"
                if is_spotify else "https://www.youtube.com/oembed"
            )
            params = {"url": url}
            if is_youtube:
                params["format"] = "json"
            request_url = endpoint + "?" + urlencode(params)
            request = urllib.request.Request(
                request_url,
                headers={"User-Agent": "Mozilla/5.0 (compatible; AQAR-REX/1.0)"},
            )
            with urllib.request.urlopen(request, timeout=12) as response:
                payload = json.loads(response.read(512 * 1024).decode("utf-8"))
            title = str(payload.get("title") or "").strip()
            author = str(payload.get("author_name") or "").strip()
            if not title:
                raise ValueError("لم أستطع قراءة عنوان المقطع من الرابط.")
            return " ".join(part for part in (title, author) if part).strip()

        info = None
        extraction_errors = []
        if not is_spotify:
            attempts = [base_options]
            if is_youtube:
                # Do not reuse a possibly expired browser session from Railway.
                # Let the installed PO-token provider generate fresh public tokens.
                attempts = []
                for clients in (["mweb"], ["default", "mweb"], ["web_safari"]):
                    attempt = dict(base_options)
                    attempt["extractor_args"] = {
                        "youtube": {"player_client": clients},
                        "youtubepot-bgutilscript": {
                            "server_home": ["/opt/bgutil-ytdlp-pot-provider/server"],
                        },
                    }
                    attempts.append(attempt)

            for attempt_number, options in enumerate(attempts, start=1):
                try:
                    with yt_dlp.YoutubeDL(options) as downloader:
                        candidate = downloader.extract_info(url, download=False)
                    info = _valid_entry(candidate)
                    if info:
                        break
                    extraction_errors.append("لم يُرجع المصدر رابط بث مباشر")
                except Exception as exc:
                    extraction_errors.append(str(exc)[:220])
                    if not is_youtube:
                        break

        # Spotify supplies public item metadata, not a playable full-track
        # stream for third-party Discord bots. If YouTube blocks the host,
        # search a public SoundCloud copy automatically instead of asking the
        # server owner to refresh cookies.
        should_search_soundcloud = is_spotify or (is_youtube and info is None)
        if should_search_soundcloud:
            try:
                query = _metadata_search_query()
                search_options = dict(base_options)
                search_options["noplaylist"] = False
                with yt_dlp.YoutubeDL(search_options) as downloader:
                    search_result = downloader.extract_info(
                        "scsearch5:" + query,
                        download=False,
                    )
                info = _valid_entry(search_result)
                if info:
                    info = dict(info)
                    info["_rex_fallback_source"] = "SoundCloud"
            except Exception as exc:
                extraction_errors.append("SoundCloud fallback: " + str(exc)[:180])

        info = _valid_entry(info)
        if not info:
            if is_youtube:
                raise RuntimeError(
                    "YouTube رفض التشغيل من خادم الاستضافة، ولم أجد نسخة عامة مطابقة في SoundCloud. "
                    "ما يحتاج منك كوكيز أو إعدادات؛ جرّب رابطًا عامًا آخر."
                )
            if is_spotify:
                raise RuntimeError(
                    "لم أجد نسخة عامة لهذا المقطع في SoundCloud. Spotify لا يوفّر بث الأغنية الكامل للبوتات الخارجية."
                )
            detail = extraction_errors[-1] if extraction_errors else "المصدر لم يعط رابط صوت"
            raise RuntimeError(f"تعذر استخراج الصوت من الرابط: {detail[:180]}")

        stream_url = info.get("url")
        if not stream_url:
            raise ValueError("لم أجد رابط بث صوتي لهذا الرابط.")
        duration = info.get("duration")
        try:
            duration = int(duration) if duration is not None else None
        except (TypeError, ValueError):
            duration = None
        if duration is not None and duration > 7200:
            raise ValueError("مدة المقطع تتجاوز ساعتين. اختر مقطعًا أقصر.")

        title = str(info.get("title") or "مقطع صوتي")
        fallback_source = info.get("_rex_fallback_source")
        if fallback_source:
            title = f"{title} (نسخة عامة من {fallback_source})"
        return (
            str(stream_url),
            title,
            duration,
            dict(info.get("http_headers") or {}),
        )

    async def play_rex_media(self, guild: discord.Guild, url: str) -> str:
        parsed = urlsplit(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if parsed.scheme != "https" or not host or parsed.username or parsed.password:
            raise ValueError("استخدم رابط HTTPS عامًا وصحيحًا.")

        allowed_domains = (
            "youtube.com", "youtu.be", "soundcloud.com", "vimeo.com", "twitch.tv",
            "tiktok.com", "instagram.com", "facebook.com", "fb.watch",
            "x.com", "twitter.com", "reddit.com", "redd.it",
            "dailymotion.com", "dai.ly", "bandcamp.com", "mixcloud.com",
            "spotify.com", "spotify.link",
        )
        media_path = (parsed.path or "").lower().split("?", 1)[0]
        direct_audio = media_path.endswith((
            ".mp3", ".m4a", ".aac", ".ogg", ".opus", ".wav", ".flac",
            ".mp4", ".webm", ".m3u8", ".mpd",
        ))
        supported_host = any(
            host == domain or host.endswith("." + domain)
            for domain in allowed_domains
        )
        if not supported_host and not direct_audio:
            raise ValueError(
                "هذا الموقع غير مدعوم بعد. جرّب رابطًا عامًا من TikTok أو SoundCloud "
                "أو Vimeo أو Twitch أو رابط MP3/M4A مباشر."
            )

        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        channel_id = int(config.get("rex_voice_channel_id", 0) or 0) if isinstance(config, dict) else 0
        voice_channel = guild.get_channel(channel_id) if channel_id else None
        if not isinstance(voice_channel, discord.VoiceChannel):
            raise ValueError("حدد القناة الصوتية أولًا من زر تحديد روم صوتي في لوحة الإدارة.")

        voice_client = await self.connect_rex_voice(guild, voice_channel)
        stream_url, title, _duration, stream_headers = await asyncio.to_thread(
            self._extract_rex_stream, url
        )
        if voice_client.is_playing() or voice_client.is_paused():
            voice_client.stop()

        import shlex
        header_lines = "".join(
            f"{key}: {value}\r\n"
            for key, value in stream_headers.items()
            if key and value and not any(char in str(key) + str(value) for char in "\r\n")
        )
        ffmpeg_before_options = (
            "-nostdin -reconnect 1 -reconnect_streamed 1 "
            "-reconnect_at_eof 1 -reconnect_delay_max 5 -rw_timeout 15000000"
        )
        if header_lines:
            ffmpeg_before_options += f" -headers {shlex.quote(header_lines)}"

        stream_host = urlsplit(stream_url).hostname or "unknown"
        self.bot.logger.info(
            "REX audio stream prepared guild=%s host=%s duration=%s headers=%s",
            guild.id, stream_host, _duration, sorted(stream_headers.keys()),
        )
        # Decode public source audio to PCM; discord.py encodes each frame
        # with its loaded Opus library for the Discord voice connection.
        audio_source = discord.FFmpegPCMAudio(
            stream_url,
            before_options=ffmpeg_before_options,
            options="-vn -sn -dn -loglevel warning",
        )

        def after_play(error):
            if error:
                self.bot.logger.error(
                    "REX PCM playback ended with an error in guild %s: %s",
                    guild.id, error,
                )
            else:
                self.bot.logger.info(
                    "REX PCM playback finished normally in guild %s",
                    guild.id,
                )

        voice_client.play(audio_source, after=after_play)
        self.bot.logger.info(
            "REX PCM playback started guild=%s channel=%s connected=%s",
            guild.id, voice_channel.id, voice_client.is_connected(),
        )
        return title

    async def play_rex_voice_test(self, guild: discord.Guild) -> str:
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {}) or {}
        channel_id = int(config.get("rex_voice_channel_id", 0) or 0) if isinstance(config, dict) else 0
        voice_channel = guild.get_channel(channel_id) if channel_id else None
        if not isinstance(voice_channel, discord.VoiceChannel):
            raise ValueError("حدد القناة الصوتية أولًا من زر تحديد روم صوتي في لوحة الإدارة.")

        voice_client = await self.connect_rex_voice(guild, voice_channel)
        if voice_client.is_playing() or voice_client.is_paused():
            voice_client.stop()

        # Local tone: proves Discord voice output independently of YouTube and cookies.
        # Use PCM for the synthetic tone; discord.py encodes it with the
        # installed Opus library. This avoids FFmpeg's Ogg/Opus muxer path.
        source = discord.FFmpegPCMAudio(
            "sine=frequency=880:duration=3",
            before_options="-f lavfi -nostdin",
            options="-vn -loglevel warning",
        )

        def after_test(error):
            if error:
                self.bot.logger.error(
                    "REX voice test tone failed in guild %s: %s",
                    guild.id, error,
                )
            else:
                self.bot.logger.info(
                    "REX voice test tone completed in guild %s",
                    guild.id,
                )

        voice_client.play(source, after=after_test)
        self.bot.logger.info(
            "REX voice test tone started guild=%s channel=%s",
            guild.id, voice_channel.id,
        )
        return voice_channel.name

    async def stop_rex_voice(self, guild: discord.Guild) -> bool:
        voice_client = guild.voice_client
        if voice_client is None or not voice_client.is_connected():
            return False
        if voice_client.is_playing() or voice_client.is_paused():
            voice_client.stop()
            return True
        return False

    async def _load_custom_welcome_background(self, channel: discord.TextChannel) -> bytes | None:
        """Load this guild's own uploaded welcome background, including animated formats."""
        directory=Path("/data/welcome-backgrounds")
        try:
            for extension in (".gif",".webp",".png",".jpg",".jpeg"):
                local_path=directory / f"{channel.guild.id}{extension}"
                if not local_path.is_file():
                    continue
                payload=await asyncio.to_thread(local_path.read_bytes)
                if payload and len(payload)<=8*1024*1024:
                    with Image.open(io.BytesIO(payload)) as check:
                        check.verify()
                    return payload
        except Exception:
            self.bot.logger.exception(
                "Could not read local welcome image for guild %s",
                channel.guild.id,
            )

        # Backward-compatible support for images already configured in the channel topic.
        match = re.search(
            r"\[AQAR_WELCOME_IMAGE=(https://[^\]\s]+)\]",
            str(channel.topic or ""),
        )
        if not match:
            # Generate the default Minecraft-themed welcome background locally.
            return await asyncio.to_thread(make_minecraft_welcome_background)
        url = match.group(1)
        parsed = urlsplit(url)
        hostname = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or not hostname.endswith("blob.vercel-storage.com"):
            return None
        try:
            timeout = aiohttp.ClientTimeout(total=8)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url, allow_redirects=False) as response:
                    if response.status != 200:
                        return None
                    content_type = response.headers.get("Content-Type", "").split(";", 1)[0].lower()
                    if not content_type.startswith("image/"):
                        return None
                    payload = await response.content.read(3 * 1024 * 1024 + 1)
                    if not payload or len(payload) > 3 * 1024 * 1024:
                        return None
                    with Image.open(io.BytesIO(payload)) as check:
                        check.verify()
                    return payload
        except Exception:
            self.bot.logger.exception(
                "Could not load custom REX welcome image for guild %s",
                channel.guild.id,
            )
            return None

    async def _log(self, guild: discord.Guild, text: str):
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
        channel = guild.get_channel(int(config.get("mod_log_channel_id", 0)))
        if isinstance(channel, discord.TextChannel):
            try:
                await channel.send(text, allowed_mentions=discord.AllowedMentions.none())
            except discord.HTTPException:
                pass

    async def ensure_join_language_spaces(self, guild: discord.Guild, config: dict | None = None) -> dict:
        """Create preset onboarding roles and isolate Arabic/English channel visibility."""
        config = config if isinstance(config, dict) else (
            await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
        )
        role_colours = {
            "language_ar": 0x35B9A5, "language_en": 0x5C91E8,
            "edition_bedrock": 0x55B96B, "edition_java": 0xC08A53,
            "device_mobile": 0xA17BEA, "device_pc": 0x638EE8,
            "device_console": 0xD17A9F, "creator": 0xE3A64B,
        }
        role_ids = dict(config.get("onboarding_role_ids", {}))
        roles = {}

        # Keep old members' current access through a legacy role until they pick a language.
        if "legacy_member_role_id" not in config:
            old_member_id = int(config.get("member_role_id", 0) or 0)
            old_member_role = guild.get_role(old_member_id) if old_member_id else None
            old_member_names = {ROLE_NAMES["member"], *OLD_ROLE_NAMES.get("member", [])}
            if old_member_role and old_member_role.name in old_member_names:
                await old_member_role.edit(
                    name="👤・عضو-قديم",
                    reason="REX ترحيل رتبة العضو القديمة دون سحب صلاحيات الأعضاء",
                )
                legacy_role = old_member_role
                new_member_role = await guild.create_role(
                    name=ROLE_NAMES["member"],
                    colour=discord.Colour(0x7B65D8),
                    permissions=discord.Permissions.none(),
                    reason="REX إنشاء رتبة عضوية جديدة بعد تفعيل أسئلة اللغة",
                )
                config["legacy_member_role_id"] = legacy_role.id
                config["member_role_id"] = new_member_role.id
            else:
                config["legacy_member_role_id"] = 0

        for key, colour in role_colours.items():
            role = guild.get_role(int(role_ids.get(key, 0) or 0)) if role_ids.get(key) else None
            if role is None:
                role = discord.utils.get(guild.roles, name=ROLE_NAMES[key])
            if role is None:
                role = await guild.create_role(
                    name=ROLE_NAMES[key], colour=discord.Colour(colour),
                    permissions=discord.Permissions.none(),
                    reason="REX إنشاء رتب أسئلة دخول ماينكرافت",
                )
            roles[key] = role
            role_ids[key] = role.id

        everyone = guild.default_role
        owner_role = guild.get_role(int(config.get("owner_role_id", 0) or 0))
        admin_role = guild.get_role(int(config.get("admin_role_id", 0) or 0))
        moderator_role = guild.get_role(int(config.get("moderator_role_id", 0) or 0))
        bot_member = guild.me

        arabic_overwrites = {
            everyone: discord.PermissionOverwrite(view_channel=False),
            roles["language_ar"]: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                connect=True, speak=True
            ),
        }
        english_overwrites = {
            everyone: discord.PermissionOverwrite(view_channel=False),
            roles["language_en"]: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                connect=True, speak=True
            ),
        }
        legacy_member_role = guild.get_role(int(config.get("legacy_member_role_id", 0) or 0))
        if legacy_member_role:
            arabic_overwrites[legacy_member_role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                connect=True, speak=True
            )
        for overwrites in (arabic_overwrites, english_overwrites):
            for staff_role in (owner_role, admin_role, moderator_role):
                if staff_role:
                    overwrites[staff_role] = discord.PermissionOverwrite(
                        view_channel=True, send_messages=True, read_message_history=True,
                        connect=True, speak=True
                    )
            if bot_member:
                overwrites[bot_member] = discord.PermissionOverwrite(
                    view_channel=True, send_messages=True, manage_channels=True,
                    read_message_history=True, connect=True, speak=True
                )

        arabic_category_names = {
            f"{CATEGORY_EMOJIS['02 • COMMUNITY']}・{AR_CATEGORY_NAMES['02 • COMMUNITY']}",
            f"{CATEGORY_EMOJIS['03 • SURVIVAL & WAR']}・{AR_CATEGORY_NAMES['03 • SURVIVAL & WAR']}",
            "02 • COMMUNITY", "03 • SURVIVAL & WAR",
        }
        for category in guild.categories:
            if category.name in arabic_category_names:
                await category.edit(
                    overwrites=arabic_overwrites,
                    reason="REX تقييد قنوات المجتمع العربي لرتبة اللغة العربية",
                )

        if config.get("english_channels_enabled", True) is False:
            config["onboarding_role_ids"] = role_ids
            config["english_category_id"] = 0
            await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
            return roles

        english_category_name = "🌍・English Community"
        english_category = discord.utils.get(guild.categories, name=english_category_name)
        if english_category is None:
            english_category = await guild.create_category(
                english_category_name, overwrites=english_overwrites,
                reason="REX إنشاء قسم المجتمع الإنجليزي",
            )
        else:
            await english_category.edit(
                overwrites=english_overwrites,
                reason="REX تحديث صلاحيات قسم المجتمع الإنجليزي",
            )

        english_channels = (
            "📜・rules", "📢・announcements", "🧭・server-guide",
            "💬・general-chat", "🙋・introductions", "🖼️・media",
            "🤝・looking-for-team", "🌲・survival-chat", "⚔️・pvp-chat",
            "🗺️・war-planning",
        )
        for channel_name in english_channels:
            channel = discord.utils.get(guild.text_channels, name=channel_name)
            if channel is None:
                await guild.create_text_channel(
                    channel_name, category=english_category,
                    overwrites=english_overwrites,
                    reason="REX إنشاء قناة إنجليزية للأعضاء",
                )
            elif channel.category_id != english_category.id:
                await channel.edit(
                    category=english_category, overwrites=english_overwrites,
                    sync_permissions=True,
                    reason="REX نقل قناة إنجليزية إلى القسم الخاص بها",
                )

        english_voice_name = "🔊・English Voice"
        english_voice = discord.utils.get(guild.voice_channels, name=english_voice_name)
        if english_voice is None:
            await guild.create_voice_channel(
                english_voice_name, category=english_category,
                overwrites=english_overwrites, reason="REX إنشاء صوتية إنجليزية",
            )
        elif english_voice.category_id != english_category.id:
            await english_voice.edit(
                category=english_category, overwrites=english_overwrites,
                sync_permissions=True, reason="REX نقل الصوتية الإنجليزية",
            )

        config["onboarding_role_ids"] = role_ids
        config["english_category_id"] = english_category.id
        config.setdefault("join_questions_enabled", True)
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
        return roles

    async def disable_english_spaces(self, guild: discord.Guild) -> int:
        """Disable and remove only the bot-managed English Community category."""
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
        config["english_channels_enabled"] = False
        category_id = int(config.get("english_category_id", 0) or 0)
        category = guild.get_channel(category_id) if category_id else None
        if not isinstance(category, discord.CategoryChannel):
            category = discord.utils.get(guild.categories, name="🌍・English Community")

        # Save the disabled flag first so a restart never recreates the category
        # if Discord fails halfway through deleting its children.
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
        removed = 0
        if isinstance(category, discord.CategoryChannel):
            for child in tuple(category.channels):
                await child.delete(reason="AQAR تعطيل قسم المجتمع الإنجليزي بطلب الإدارة")
                removed += 1
            await category.delete(reason="AQAR حذف قسم المجتمع الإنجليزي بطلب الإدارة")
            removed += 1
        config["english_category_id"] = 0
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
        return removed

    async def complete_join_onboarding(
        self, guild: discord.Guild, member: discord.Member, answers: dict[str, str]
    ) -> bool:
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
        role_ids = config.get("onboarding_role_ids", {})
        role_keys = (
            "language_ar", "language_en", "edition_bedrock", "edition_java",
            "device_mobile", "device_pc", "device_console", "creator",
        )
        roles = {
            key: guild.get_role(int(role_ids.get(key, 0) or 0))
            for key in role_keys
        } if isinstance(role_ids, dict) else {}
        if any(role is None for role in roles.values()):
            roles = await self.ensure_join_language_spaces(guild, config)

        selected = {
            "language_ar": answers.get("language") == "ar",
            "language_en": answers.get("language") == "en",
            "edition_bedrock": answers.get("edition") == "bedrock",
            "edition_java": answers.get("edition") == "java",
            "device_mobile": answers.get("device") == "mobile",
            "device_pc": answers.get("device") == "pc",
            "device_console": answers.get("device") == "console",
            "creator": answers.get("creator") == "yes",
        }
        groups = (
            ("language_ar", "language_en"),
            ("edition_bedrock", "edition_java"),
            ("device_mobile", "device_pc", "device_console"),
            ("creator",),
        )
        remove_roles, add_roles = [], []
        for group in groups:
            for key in group:
                role = roles.get(key)
                if role is None:
                    continue
                if selected.get(key):
                    if role not in member.roles:
                        add_roles.append(role)
                elif role in member.roles:
                    remove_roles.append(role)

        legacy_member_role = guild.get_role(int(config.get("legacy_member_role_id", 0) or 0))
        if legacy_member_role and legacy_member_role in member.roles:
            remove_roles.append(legacy_member_role)
        member_role_id = int(config.get("member_role_id", 0) or 0)
        member_role = guild.get_role(member_role_id) if member_role_id else None
        if member_role and member_role not in member.roles:
            add_roles.append(member_role)
        try:
            if remove_roles:
                await member.remove_roles(*remove_roles, reason="REX تحديث اختيارات اللاعب")
            if add_roles:
                await member.add_roles(*add_roles, reason="REX إكمال أسئلة دخول Minecraft")
            role_granted = member_role is None or member_role in member.roles or member_role in add_roles
        except (discord.Forbidden, discord.HTTPException):
            self.bot.logger.exception(
                "Could not assign REX onboarding roles to member %s in guild %s",
                member.id, guild.id
            )
            role_granted = False

        await self.bot.db.set_setting(
            guild.id, f"rex_onboarding_member:{member.id}",
            {"answers": dict(answers), "completed_at": int(time.time())},
        )

        log_id = int(config.get("join_log_channel_id", 0) or 0)
        log_channel = guild.get_channel(log_id) if log_id else None
        if isinstance(log_channel, discord.TextChannel):
            language = answers.get("language", "ar")
            values = {
                "language": (("العربية" if answers.get("language") == "ar" else "الإنجليزية")
                             if language == "ar" else
                             ("Arabic" if answers.get("language") == "ar" else "English")),
                "edition": (("بدروك" if answers.get("edition") == "bedrock" else "جافا")
                            if language == "ar" else
                            ("Bedrock" if answers.get("edition") == "bedrock" else "Java")),
                "device": ({"mobile":"جوال","pc":"كمبيوتر","console":"كونسول"}.get(answers.get("device"), "—")
                           if language == "ar" else
                           {"mobile":"Phone","pc":"PC","console":"Console"}.get(answers.get("device"), "—")),
                "creator": (("نعم" if answers.get("creator") == "yes" else "لا")
                            if language == "ar" else
                            ("Yes" if answers.get("creator") == "yes" else "No")),
            }
            labels = (
                {"language":"اللغة","edition":"نسخة اللعبة","device":"الجهاز","creator":"صناعة المحتوى"}
                if language == "ar" else
                {"language":"Language","edition":"Edition","device":"Device","creator":"Content creator"}
            )
            embed = discord.Embed(
                title="📝 إجابات أسئلة دخول REX",
                description=f"العضو: {member.mention}\nالمعرّف: `{member.id}`",
                colour=discord.Colour(0x7652D6),
            )
            for key in ("language", "edition", "device", "creator"):
                embed.add_field(name=labels[key], value=values[key], inline=True)
            try:
                await log_channel.send(
                    embed=embed, allowed_mentions=discord.AllowedMentions.none()
                )
            except discord.HTTPException:
                self.bot.logger.exception("Could not log REX onboarding answers for %s", member.id)
        return role_granted

    async def localize_rex_guild(self, guild: discord.Guild) -> dict[str, int]:
        """Rename only the known REX-managed categories, channels, voice channels and roles."""
        changed = {"categories": 0, "channels": 0, "voice": 0, "roles": 0}
        category_targets = {
            f"{CATEGORY_EMOJIS[key]}・{AR_CATEGORY_NAMES[key]}": {
                key, f"{CATEGORY_EMOJIS[key]}・{key}", AR_CATEGORY_NAMES[key]
            }
            for key in AR_CATEGORY_NAMES
        }
        text_targets = {
            f"{TEXT_EMOJIS[key]}・{AR_TEXT_NAMES[key]}": {
                key, f"{TEXT_EMOJIS[key]}・{key}", AR_TEXT_NAMES[key]
            }
            for key in AR_TEXT_NAMES
        }
        voice_targets = {
            f"{VOICE_EMOJIS[key]}・{AR_VOICE_NAMES[key]}": {
                key, f"{VOICE_EMOJIS[key]}・{key}", AR_VOICE_NAMES[key]
            }
            for key in AR_VOICE_NAMES
        }

        for channel in tuple(guild.categories):
            for target, aliases in category_targets.items():
                if channel.name in aliases and channel.name != target:
                    await channel.edit(name=target, reason="REX تحويل أقسام السيرفر للعربية")
                    changed["categories"] += 1
                    break

        for channel in tuple(guild.text_channels):
            for target, aliases in text_targets.items():
                if channel.name in aliases and channel.name != target:
                    await channel.edit(name=target, reason="REX تحويل قنوات السيرفر للعربية")
                    changed["channels"] += 1
                    break

        for channel in tuple(guild.voice_channels):
            for target, aliases in voice_targets.items():
                if channel.name in aliases and channel.name != target:
                    await channel.edit(name=target, reason="REX تحويل القنوات الصوتية للعربية")
                    changed["voice"] += 1
                    break

        config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
        role_targets = {
            "owner_role_id": ROLE_NAMES["owner"],
            "admin_role_id": ROLE_NAMES["admin"],
            "moderator_role_id": ROLE_NAMES["moderator"],
            "pvp_role_id": ROLE_NAMES["pvp"],
            "war_role_id": ROLE_NAMES["war"],
            "member_role_id": ROLE_NAMES["member"],
        }
        onboarding_ids = config.get("onboarding_role_ids", {})
        for role_key in ("language_ar", "edition_bedrock", "edition_java", "device_mobile", "device_pc", "device_console", "creator"):
            role_id = int(onboarding_ids.get(role_key, 0) or 0) if isinstance(onboarding_ids, dict) else 0
            role = guild.get_role(role_id) if role_id else None
            if role and role.name != ROLE_NAMES[role_key]:
                await role.edit(name=ROLE_NAMES[role_key], reason="REX تعريب أسماء رتب تفضيلات الأعضاء")
                changed["roles"] += 1
        for key, target in role_targets.items():
            role_id = int(config.get(key, 0) or 0)
            role = guild.get_role(role_id) if role_id else None
            if role and role.name != target:
                await role.edit(name=target, reason="REX تحويل أسماء الرتب للعربية")
                changed["roles"] += 1

        # Arabic presence/nickname. Keep the REX server name unchanged.
        bot_member = guild.me
        if bot_member and bot_member.nick != "ريكس・مساعد السيرفر":
            try:
                await bot_member.edit(nick="ريكس・مساعد السيرفر", reason="REX تعريب اسم البوت")
            except discord.Forbidden:
                self.bot.logger.info("Could not change REX bot nickname in guild %s", guild.id)

        await self.bot.db.set_setting(guild.id, "rex_language", "ar")
        return changed

    async def refresh_rex_branding(
        self, guild: discord.Guild, force: bool = False, update_bot_avatar: bool = False
    ) -> dict[str, bool]:
        # Reuse REX artwork already built into this bot for both the icon and animated profile banner.
        icon_data = make_rex_art((1024,1024))
        signature = hashlib.sha256(icon_data).hexdigest()
        # Restore the original pixel-art REX bot avatar; keep the newer server icon.
        bot_icon_data = make_rex_art((1024, 1024), use_custom_asset=False)
        bot_signature = hashlib.sha256(bot_icon_data).hexdigest()
        banner_data = make_rex_gif((800,300), footer="REX • STAY BREAKS • MINECRAFT")
        banner_signature = hashlib.sha256(banner_data).hexdigest()
        result = {
            "server_icon": False,
            "bot_avatar": False,
            "bot_banner": False,
            "application_icon": False,
        }
        stored = await self.bot.db.get_setting(guild.id,"rex_server_icon_signature")
        if force or stored != signature:
            try:
                await guild.edit(
                    icon=icon_data,
                    reason="REX تحديث شعار سيرفر ماينكرافت من التصميم الموجود"
                )
                await self.bot.db.set_setting(guild.id,"rex_server_icon_signature",signature)
                result["server_icon"] = True
            except (discord.Forbidden,discord.HTTPException,ValueError):
                self.bot.logger.exception("Could not update the REX server icon in guild %s",guild.id)

        if update_bot_avatar and self.bot.user is not None:
            if force or not self._bot_avatar_updated:
                stored_bot = await self.bot.db.get_setting(guild.id,"rex_bot_avatar_signature")
                if force or stored_bot != bot_signature:
                    try:
                        await self.bot.user.edit(avatar=bot_icon_data)
                        await self.bot.db.set_setting(guild.id,"rex_bot_avatar_signature",bot_signature)
                        result["bot_avatar"] = True
                    except (discord.Forbidden,discord.HTTPException,ValueError):
                        self.bot.logger.exception("Could not update the global REX bot avatar")
                else:
                    result["bot_avatar"] = True

            # Discord's current-user endpoint accepts a GIF for the bot's global profile banner.
            if force or not self._bot_banner_updated:
                stored_banner = await self.bot.db.get_setting(guild.id,"rex_bot_banner_signature")
                if force or stored_banner != banner_signature:
                    try:
                        updated_user = await self.bot.user.edit(banner=banner_data)
                        if getattr(updated_user,"banner",None) is not None:
                            await self.bot.db.set_setting(guild.id,"rex_bot_banner_signature",banner_signature)
                            result["bot_banner"] = True
                            self._bot_banner_updated = True
                        else:
                            self.bot.logger.warning("Discord did not return a banner for the REX bot profile")
                    except (discord.Forbidden,discord.HTTPException,ValueError,TypeError):
                        self.bot.logger.exception("Could not update the global REX bot profile banner")
                else:
                    result["bot_banner"] = True
                    self._bot_banner_updated = True

            # The Discord application icon is separate from the bot avatar and profile banner.
            stored_app = await self.bot.db.get_setting(guild.id,"rex_application_icon_signature")
            if force or stored_app != bot_signature:
                try:
                    application = self.bot.application
                    if application is None:
                        application = await self.bot.application_info()
                    await application.edit(icon=bot_icon_data,reason="REX application icon branding")
                    await self.bot.db.set_setting(guild.id,"rex_application_icon_signature",bot_signature)
                    result["application_icon"] = True
                except (discord.Forbidden,discord.HTTPException,ValueError,AttributeError):
                    self.bot.logger.exception("Could not update the REX Discord application icon")
            else:
                result["application_icon"] = True
            self._bot_avatar_updated = result["bot_avatar"] and result["application_icon"]
        return result

    async def configure_welcome_channel(
        self, guild: discord.Guild, channel: discord.TextChannel
    ) -> None:
        if not isinstance(channel, discord.TextChannel) or channel.guild.id != guild.id:
            raise ValueError("قناة الترحيب يجب أن تكون قناة نصية من نفس السيرفر.")
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(config, dict):
            config = {}

        previous_channel_id = int(
            config.get("welcome_panel_channel_id")
            or config.get("welcome_channel_id")
            or 0
        )
        previous_message_id = int(config.get("welcome_panel_message_id", 0) or 0)
        if previous_channel_id and previous_channel_id != channel.id:
            previous_channel = guild.get_channel(previous_channel_id)
            if isinstance(previous_channel, discord.TextChannel):
                previous_message = None
                if previous_message_id:
                    try:
                        previous_message = await previous_channel.fetch_message(previous_message_id)
                    except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                        previous_message = None
                if previous_message is None:
                    try:
                        async for candidate in previous_channel.history(limit=50):
                            if candidate.author.id == self.bot.user.id and any(
                                embed.title == "🎉 أهلاً بك في REX"
                                for embed in candidate.embeds
                            ):
                                previous_message = candidate
                                break
                    except discord.HTTPException:
                        pass
                if previous_message is not None and previous_message.author.id == self.bot.user.id:
                    try:
                        await previous_message.delete(
                            reason="REX owner moved the welcome panel to another channel"
                        )
                    except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                        self.bot.logger.warning(
                            "Could not remove the previous REX welcome panel in guild %s",
                            guild.id,
                        )

        config["welcome_channel_id"] = channel.id
        config["welcome_panel_channel_id"] = channel.id
        config["welcome_panel_message_id"] = 0
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
        await self._ensure_welcome_panel(guild, config)

    async def _ensure_welcome_panel(self, guild: discord.Guild, config: dict) -> None:
        """Create or refresh the REX welcome panel in the currently selected welcome channel."""
        channel = guild.get_channel(int(config.get("welcome_channel_id", 0) or 0))
        if not isinstance(channel, discord.TextChannel):
            return

        panel_channel_id = int(
            config.get("welcome_panel_channel_id")
            or config.get("welcome_channel_id")
            or 0
        )
        message_id = int(config.get("welcome_panel_message_id", 0) or 0)
        message = None

        # If the owner changed the destination channel, clean up only our old panel.
        if panel_channel_id and panel_channel_id != channel.id:
            previous_channel = guild.get_channel(panel_channel_id)
            if isinstance(previous_channel, discord.TextChannel) and message_id:
                try:
                    previous_message = await previous_channel.fetch_message(message_id)
                    if (
                        previous_message.author.id == self.bot.user.id
                        and any(embed.title == "🎉 أهلاً بك في REX" for embed in previous_message.embeds)
                    ):
                        await previous_message.delete(
                            reason="REX welcome panel moved by the server owner"
                        )
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    pass
            message_id = 0

        embed = discord.Embed(
            title="🎉 أهلاً بك في REX",
            description=(
                "سيرفر ماينكرافت للبقاء والقتال والحروب والتحالفات.\n"
                "نورت السيرفر، ونتمنى لك تجربة ممتعة!"
            ),
            colour=discord.Colour(0x7652D6),
        )
        embed.set_image(url="attachment://rex-banner.gif")

        if message_id:
            try:
                message = await channel.fetch_message(message_id)
                if message.author.id != self.bot.user.id:
                    message = None
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                message = None
        if message is None:
            try:
                async for candidate in channel.history(limit=60):
                    if candidate.author.id == self.bot.user.id and any(
                        item.title == "🎉 أهلاً بك في REX"
                        for item in candidate.embeds
                    ):
                        message = candidate
                        break
            except discord.HTTPException:
                self.bot.logger.warning(
                    "Could not scan the selected REX welcome channel in guild %s",
                    guild.id,
                )

        banner = discord.File(
            io.BytesIO(make_rex_gif((900, 390), footer="REX • MINECRAFT • PvP")),
            filename="rex-banner.gif",
        )
        if message:
            await message.edit(embed=embed, attachments=[banner], view=None)
        else:
            message = await channel.send(
                embed=embed,
                file=banner,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        config["welcome_panel_message_id"] = message.id
        config["welcome_panel_channel_id"] = channel.id
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)

    async def _ensure_admin_panel(self, guild: discord.Guild, config: dict) -> None:
        """Create or refresh the private admin-only REX control panel on existing servers."""
        admin_role = guild.get_role(int(config.get("admin_role_id", 0) or 0))
        owner_role = guild.get_role(int(config.get("owner_role_id", 0) or 0))
        bot_member = guild.me
        if admin_role is None or owner_role is None:
            self.bot.logger.warning("REX admin panel skipped for guild %s: required roles are missing", guild.id)
            return

        channel_id = int(config.get("admin_panel_channel_id", 0) or 0)
        panel_channel = guild.get_channel(channel_id) if channel_id else None
        if not isinstance(panel_channel, discord.TextChannel):
            staff_category = discord.utils.get(
                guild.categories,
                name=f"🛡️・{AR_CATEGORY_NAMES['05 • STAFF ONLY']}"
            ) or discord.utils.get(
                guild.categories,
                name="🛡️・05 • STAFF ONLY"
            ) or discord.utils.get(
                guild.categories,
                name="05 • STAFF ONLY"
            )
            if staff_category is None:
                self.bot.logger.warning("REX staff category missing in guild %s", guild.id)
                return
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(view_channel=False),
                owner_role: discord.PermissionOverwrite(view_channel=True, send_messages=False, read_message_history=True),
                admin_role: discord.PermissionOverwrite(view_channel=True, send_messages=False, read_message_history=True),
            }
            if bot_member:
                overwrites[bot_member] = discord.PermissionOverwrite(
                    view_channel=True, send_messages=True, manage_channels=True, read_message_history=True
                )
            panel_channel = discord.utils.get(guild.text_channels, name="🎛️・لوحة الإدارة")
            if panel_channel is None:
                panel_channel = await guild.create_text_channel(
                    "🎛️・لوحة الإدارة",
                    category=staff_category,
                    overwrites=overwrites,
                    reason="REX إنشاء لوحة تحكم خاصة بالإدارة",
                )
            else:
                await panel_channel.edit(
                    category=staff_category,
                    overwrites=overwrites,
                    reason="REX تأمين لوحة تحكم الإدارة",
                )
            config["admin_panel_channel_id"] = panel_channel.id

        embed = discord.Embed(
            title="🎛️ لوحة إدارة REX",
            description=(
                "هذه اللوحة مخصصة لمالك السيرفر والإدارة فقط.\n"
                "🇸🇦 **تحويل السيرفر للعربية:** يغيّر أسماء أقسام وقنوات ورتب REX فقط.\n"
                "🔎 **فحص الإعدادات:** يعرض حالة الترحيب والتذاكر والسجلات ولوحة الإدارة.\n"
                "🖼️ **تحديث صور REX:** يحدّث الأيقونة وصورة الحساب والبانر المتحرك من الشعار الموجود.\n"
                "👋 **تحديد روم الترحيب:** اختر القناة التي تستقبل بطاقات الأعضاء الجدد.\n"
                "📝 **أسئلة دخول Discord:** تنشئ أسئلة اللغة والنسخة والجهاز وصناعة المحتوى داخل شاشة الانضمام الأصلية.\n"
                "لا تُحذف القنوات العادية. زر إزالة الإنجليزية يحذف القسم الإنجليزي المخصص فقط بعد التأكيد."
            ),
            colour=discord.Colour(0x7652D6),
        )
        embed.set_footer(text="REX • لوحة تحكم إدارية خاصة")
        panel_message = None
        message_id = int(config.get("admin_panel_message_id", 0) or 0)
        if message_id:
            try:
                panel_message = await panel_channel.fetch_message(message_id)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                panel_message = None
        if panel_message is None:
            try:
                async for candidate in panel_channel.history(limit=30):
                    if candidate.author.id == self.bot.user.id and any(
                        item.title == "🎛️ لوحة إدارة REX" for item in candidate.embeds
                    ):
                        panel_message = candidate
                        break
            except discord.HTTPException:
                pass
        if panel_message:
            await panel_message.edit(embed=embed, view=RexAdminPanelView(self.bot))
            config["admin_panel_message_id"] = panel_message.id
        else:
            panel_message = await panel_channel.send(embed=embed, view=RexAdminPanelView(self.bot))
            config["admin_panel_message_id"] = panel_message.id
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)

    async def _ensure_role(self, guild: discord.Guild, key: str, colour: int, permissions=None):
        name = ROLE_NAMES[key]
        role = discord.utils.get(guild.roles, name=name)
        if role is None:
            for old_name in OLD_ROLE_NAMES.get(key, []):
                role = discord.utils.get(guild.roles, name=old_name)
                if role:
                    break
        if role is None:
            role = await guild.create_role(
                name=name, colour=discord.Colour(colour),
                permissions=permissions or discord.Permissions.none(),
                hoist=key in {"owner","admin","moderator","pvp","war"},
                reason="REX Minecraft community setup"
            )
        else:
            await role.edit(
                name=name, colour=discord.Colour(colour),
                permissions=permissions or discord.Permissions.none(),
                hoist=key in {"owner","admin","moderator","pvp","war"},
                reason="REX separate role setup"
            )
        return role

    async def _ensure_category(self, guild: discord.Guild, name: str, overwrites):
        label = f"{CATEGORY_EMOJIS.get(name,'📁')}・{AR_CATEGORY_NAMES.get(name,name)}"
        old_label = f"{CATEGORY_EMOJIS.get(name,'📁')}・{name}"
        category = (
            discord.utils.get(guild.categories,name=label)
            or discord.utils.get(guild.categories,name=old_label)
            or discord.utils.get(guild.categories,name=name)
        )
        if category is None:
            category = await guild.create_category(label,overwrites=overwrites,reason="REX إعداد أقسام السيرفر")
        else:
            await category.edit(name=label,overwrites=overwrites,reason="REX تحديث الأقسام والصلاحيات")
        return category

    async def _ensure_text(self, guild, category, name, slowmode=0):
        label = f"{TEXT_EMOJIS.get(name,'🎮')}・{AR_TEXT_NAMES.get(name,name)}"
        old_label = f"{TEXT_EMOJIS.get(name,'🎮')}・{name}"
        channel = (
            discord.utils.get(guild.text_channels,name=label)
            or discord.utils.get(guild.text_channels,name=old_label)
            or discord.utils.get(guild.text_channels,name=name)
        )
        created = False
        if channel is None:
            channel = await guild.create_text_channel(
                label,category=category,overwrites=category.overwrites,
                slowmode_delay=slowmode,reason="REX إنشاء قناة"
            )
            created = True
        else:
            changes={}
            if channel.name != label:
                changes["name"]=label
            if channel.category_id != category.id:
                changes["category"]=category
                changes["sync_permissions"]=True
            if changes:
                await channel.edit(reason="REX تحديث اسم القناة والقسم",**changes)
        return channel,created

    async def _ensure_voice(self, guild, category, name):
        label=f"{VOICE_EMOJIS.get(name,'🔊')}・{AR_VOICE_NAMES.get(name,name)}"
        old_label=f"{VOICE_EMOJIS.get(name,'🔊')}・{name}"
        channel=(
            discord.utils.get(guild.voice_channels,name=label)
            or discord.utils.get(guild.voice_channels,name=old_label)
            or discord.utils.get(guild.voice_channels,name=name)
        )
        if channel is None:
            channel=await guild.create_voice_channel(label,category=category,overwrites=category.overwrites,
                                                      reason="REX إنشاء قناة صوتية")
        else:
            changes={}
            if channel.name != label:
                changes["name"]=label
            if channel.category_id != category.id:
                changes["category"]=category
                changes["sync_permissions"]=True
            if changes:
                await channel.edit(reason="REX تحديث اسم القناة الصوتية والقسم",**changes)
        return channel

    async def setup_rex(
        self, guild: discord.Guild,
        announce_channel: discord.abc.Messageable | None = None,
        setup_by: discord.Member | None = None
    ):
        if setup_by is None or setup_by.id != guild.owner_id:
            raise PermissionError("لا يمكن بناء سيرفر REX إلا بواسطة مالك السيرفر الأصلي.")
        me = guild.me
        required = ("manage_guild", "manage_roles", "manage_channels", "manage_messages", "moderate_members")
        missing = [perm for perm in required if not getattr(me.guild_permissions, perm, False)] if me else list(required)
        if missing:
            raise PermissionError("البوت يحتاج هذه الصلاحيات: " + ", ".join(missing))

        owner_role = await self._ensure_role(guild, "owner", 0xF4B942)
        admin_role = await self._ensure_role(
            guild, "admin", 0xA77BFF,
            discord.Permissions(manage_messages=True, manage_channels=True, manage_roles=True,
                                moderate_members=True, view_audit_log=True)
        )
        moderator_role = await self._ensure_role(
            guild, "moderator", 0x42A58B,
            discord.Permissions(manage_messages=True, moderate_members=True, view_audit_log=True)
        )
        pvp_role = await self._ensure_role(guild, "pvp", 0xD94B55)
        war_role = await self._ensure_role(guild, "war", 0xE29B39)
        member_role = await self._ensure_role(guild, "member", 0x7B65D8)
        onboarding_colours = {
            "language_ar": 0x35B9A5, "language_en": 0x5C91E8,
            "edition_bedrock": 0x55B96B, "edition_java": 0xC08A53,
            "device_mobile": 0xA17BEA, "device_pc": 0x638EE8,
            "device_console": 0xD17A9F, "creator": 0xE3A64B,
        }
        onboarding_roles = {
            key: await self._ensure_role(guild, key, colour)
            for key, colour in onboarding_colours.items()
        }
        owner_member = guild.get_member(guild.owner_id)
        if owner_member is None:
            try:
                owner_member = await guild.fetch_member(guild.owner_id)
            except discord.HTTPException:
                owner_member = None
        if owner_member and owner_role not in owner_member.roles:
            await owner_member.add_roles(owner_role, reason="REX actual server owner role")
        if setup_by and setup_by.guild.id == guild.id and setup_by.id != guild.owner_id and admin_role not in setup_by.roles:
            await setup_by.add_roles(admin_role, reason="REX setup administrator")
        # Keep the owner label above the admin role in hierarchy, without granting Administrator.
        try:
            if owner_role.position <= admin_role.position:
                await guild.edit_role_positions(
                    positions={owner_role: admin_role.position + 1},
                    reason="REX owner role hierarchy"
                )
        except (discord.HTTPException, TypeError):
            self.bot.logger.warning("Could not move the REX owner role above admin")

        everyone = guild.default_role
        bot_member = guild.me
        public = {
            everyone: discord.PermissionOverwrite(view_channel=True, send_messages=False, read_message_history=True),
            owner_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            moderator_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            admin_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
        }
        staff = {
            everyone: discord.PermissionOverwrite(view_channel=False),
            owner_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            moderator_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            admin_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
        }
        if bot_member:
            public[bot_member] = discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, read_message_history=True)
            staff[bot_member] = discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, read_message_history=True)
        member_only = {
            everyone: discord.PermissionOverwrite(view_channel=False),
            onboarding_roles["language_ar"]: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True),
            moderator_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True),
            admin_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True),
            owner_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True),
        }
        if bot_member:
            member_only[bot_member] = discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, read_message_history=True, connect=True, speak=True)

        categories = {}
        categories["start"] = await self._ensure_category(guild, CHANNELS["start"]["category"], public)
        categories["community"] = await self._ensure_category(guild, CHANNELS["community"]["category"], member_only)
        categories["pvp"] = await self._ensure_category(guild, CHANNELS["pvp"]["category"], member_only)
        categories["support"] = await self._ensure_category(guild, CHANNELS["support"]["category"], public)
        categories["staff"] = await self._ensure_category(guild, CHANNELS["staff"]["category"], staff)

        channel_map = {}
        for section, spec in CHANNELS.items():
            category = categories[section]
            for name in spec["items"]:
                slowmode = 5 if name in {"general-chat", "survival-chat", "pvp-arena-chat"} else 0
                channel, created = await self._ensure_text(guild, category, name, slowmode=slowmode)
                channel_map[name] = channel
                if created and name == "rules":
                    await channel.send(
                        "**REX • SERVER RULES**\n"
                        "1. الاحترام ممنوع فيه السب والعنصرية والتحرش.\n"
                        "2. ممنوع الغش، X-Ray، الاستغلال أو استخدام الثغرات.\n"
                        "3. ممنوع التخريب خارج الحروب والمناطق المسموحة.\n"
                        "4. لا تسرق أو تقتل داخل مناطق الحماية أو قواعد الهدنة.\n"
                        "5. الحروب تكون وفق إعلانها وقواعدها، ولا تبدأ حرباً عشوائية.\n"
                        "6. ممنوع السبام والإعلانات والروابط المشبوهة.\n"
                        "7. قرارات الإدارة قابلة للمراجعة عبر التذاكر."
                    )
                if created and name == "server-guide":
                    await channel.send(
                        "**REX GUIDE**\n"
                        "ابدأ بالتسجيل، اختر أسلوب لعبك، ثم ادخل قنوات Survival أو PvP. "
                        "الحروب والتحالفات تُنظّم في قنواتها. افتح تذكرة للدعم أو البلاغات."
                    )
                if created and name == "suggestions":
                    await channel.send("اكتب اقتراحك برسالة جديدة. استخدم التفاعلات للتصويت على الاقتراحات.")
        for section, (category_name, names) in VOICE_CHANNELS.items():
            category = categories[section]
            for name in names:
                await self._ensure_voice(guild, category, name)

        admin_panel = channel_map["admin-panel"]
        admin_panel_overwrites = {
            everyone: discord.PermissionOverwrite(view_channel=False),
            owner_role: discord.PermissionOverwrite(view_channel=True, send_messages=False, read_message_history=True),
            admin_role: discord.PermissionOverwrite(view_channel=True, send_messages=False, read_message_history=True),
        }
        if bot_member:
            admin_panel_overwrites[bot_member] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, manage_channels=True, read_message_history=True
            )
        await admin_panel.edit(overwrites=admin_panel_overwrites, reason="REX لوحة خاصة بالمالك والإدارة فقط")

        # Update only the icon of the guild whose owner explicitly ran setup.
        # Never change the shared bot avatar/banner as part of a per-server setup.
        await self.refresh_rex_branding(guild,force=True,update_bot_avatar=False)
        try:
            await guild.edit(
                verification_level=discord.VerificationLevel.high,
                explicit_content_filter=discord.ContentFilter.all_members,
                reason="REX Minecraft PvP server safety defaults",
            )
        except (discord.Forbidden, discord.HTTPException):
            self.bot.logger.warning("Could not apply REX safety defaults in guild %s", guild.id)

        old_config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
        previous_welcome_channel = guild.get_channel(
            int(old_config.get("welcome_channel_id", 0) or 0)
        ) if isinstance(old_config, dict) else None
        welcome_channel_id = (
            previous_welcome_channel.id
            if isinstance(previous_welcome_channel, discord.TextChannel)
            else channel_map["welcome"].id
        )
        config = {
            "owner_role_id": owner_role.id,
            "member_role_id": member_role.id, "pvp_role_id": pvp_role.id, "war_role_id": war_role.id,
            "moderator_role_id": moderator_role.id, "admin_role_id": admin_role.id,
            "welcome_channel_id": welcome_channel_id,
            "ticket_category_id": categories["support"].id,
            "mod_log_channel_id": channel_map["mod-log"].id,
            "join_log_channel_id": channel_map["join-leave-log"].id,
            "ticket_panel_channel_id": channel_map["open-a-ticket"].id,
            "admin_panel_channel_id": channel_map["admin-panel"].id,
            "onboarding_role_ids": {key: role.id for key, role in onboarding_roles.items()},
            "join_questions_enabled": bool(old_config.get("native_onboarding_enabled", False)) if isinstance(old_config, dict) else False,
            "legacy_member_role_id": 0,
            "community_category_id": categories["community"].id,
            "pvp_category_id": categories["pvp"].id,
        }
        preserved_keys = (
            "ticket_panel_message_id", "admin_panel_message_id",
            "welcome_panel_message_id", "welcome_panel_channel_id",
            "onboarding_questions", "native_onboarding_enabled",
            "native_onboarding_prompt_ids", "native_onboarding_default_channel_ids",
            "custom_welcome_message", "custom_welcome_title",
            "custom_welcome_server_name", "custom_welcome_image_enabled",
            "custom_welcome_background_extension",
        )
        for preserved_key in preserved_keys:
            if isinstance(old_config, dict) and old_config.get(preserved_key) is not None:
                config[preserved_key] = old_config[preserved_key]
        if isinstance(old_config, dict) and "english_channels_enabled" in old_config:
            config["english_channels_enabled"] = old_config["english_channels_enabled"]
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
        await self.ensure_join_language_spaces(guild, config)

        admin_panel_embed = discord.Embed(
            title="🎛️ لوحة إدارة REX",
            description=(
                "هذه اللوحة مخصصة لمالك السيرفر والإدارة فقط.\n"
                "🇸🇦 **تحويل السيرفر للعربية:** يغيّر أسماء أقسام وقنوات ورتب REX فقط.\n"
                "🔎 **فحص الإعدادات:** يعرض حالة الترحيب والتذاكر والسجلات ولوحة الإدارة.\n"
                "🖼️ **تحديث صور REX:** يحدّث أيقونة السيرفر وصورة الحساب والبانر المتحرك للبوت.\n"
                "📝 **أسئلة دخول Discord:** فعّل أسئلة اللغة ونسخة Minecraft والجهاز وصناعة المحتوى في شاشة الانضمام الأصلية.\n"
                "لن تُحذف القنوات أو الرتب عند استخدام هذه الأزرار."
            ),
            colour=discord.Colour(0x7652D6)
        )
        admin_panel_embed.set_footer(text="REX • لوحة تحكم إدارية خاصة")
        try:
            old_admin_message = None
            if old_config.get("admin_panel_message_id"):
                try:
                    old_admin_message = await admin_panel.fetch_message(int(old_config["admin_panel_message_id"]))
                except (discord.NotFound, discord.Forbidden, discord.HTTPException, ValueError):
                    old_admin_message = None
            if old_admin_message:
                await old_admin_message.edit(embed=admin_panel_embed, view=RexAdminPanelView(self.bot))
                admin_panel_message_id = old_admin_message.id
            else:
                new_admin_message = await admin_panel.send(
                    embed=admin_panel_embed, view=RexAdminPanelView(self.bot)
                )
                admin_panel_message_id = new_admin_message.id
            config["admin_panel_message_id"] = admin_panel_message_id
            await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
        except discord.HTTPException:
            self.bot.logger.exception("Could not publish REX admin panel")

        ticket_channel = channel_map["open-a-ticket"]
        ticket_embed = discord.Embed(
            title="🎫 REX | مركز التذاكر",
            description=("اختر سبب فتح التذكرة من القائمة.\n"
                         "🚨 بلاغ لاعب  •  🧰 مشكلة تقنية  •  ⚖️ اعتراض على حظر\n"
                         "🛟 مساعدة  •  💡 اقتراح أو شكوى  •  📝 سبب آخر"),
            colour=discord.Colour(0x7652D6)
        )
        ticket_embed.set_image(url="attachment://rex-ticket-panel.gif")
        ticket_panel_id = None
        try:
            old_panel = None
            if old_config.get("ticket_panel_message_id"):
                try:
                    old_panel = await ticket_channel.fetch_message(int(old_config["ticket_panel_message_id"]))
                except (discord.NotFound, discord.Forbidden, discord.HTTPException, ValueError):
                    old_panel = None
            # Migrate the first-generation REX ticket panel that did not save its message ID.
            if old_panel is None:
                try:
                    async for candidate in ticket_channel.history(limit=50):
                        if candidate.author.id != self.bot.user.id:
                            continue
                        if any(
                            embed.title and ("REX SUPPORT" in embed.title or "مركز التذاكر" in embed.title)
                            for embed in candidate.embeds
                        ):
                            old_panel = candidate
                            break
                except discord.HTTPException:
                    self.bot.logger.warning("Could not scan for an older REX ticket panel")
            ticket_file = discord.File(
                io.BytesIO(make_rex_gif((900,390),footer="REX SUPPORT • CHOOSE A REASON")),
                filename="rex-ticket-panel.gif"
            )
            if old_panel:
                await old_panel.edit(embed=ticket_embed,attachments=[ticket_file],view=TicketPanelView(self.bot))
                ticket_panel_id = old_panel.id
            else:
                panel_message = await ticket_channel.send(
                    embed=ticket_embed,file=ticket_file,view=TicketPanelView(self.bot)
                )
                ticket_panel_id = panel_message.id
        except discord.HTTPException:
            self.bot.logger.exception("Could not publish REX ticket reason panel")
        if ticket_panel_id:
            config["ticket_panel_message_id"] = ticket_panel_id
            await self.bot.db.set_setting(guild.id, "rex_setup_config", config)

        welcome = channel_map["welcome"]
        try:
            panel = discord.Embed(
                title="🎉 أهلاً بك في REX",
                description="سيرفر ماينكرافت للبقاء والقتال والحروب والتحالفات.\n"
                            "نورت السيرفر، ونتمنى لك تجربة ممتعة!",
                colour=discord.Colour(0x7652D6)
            )
            panel.set_image(url="attachment://rex-banner.gif")
            old_welcome_panel=None
            if old_config.get("welcome_panel_message_id"):
                try:
                    old_welcome_panel=await welcome.fetch_message(int(old_config["welcome_panel_message_id"]))
                except (discord.NotFound,discord.Forbidden,discord.HTTPException,ValueError):
                    old_welcome_panel=None
            if old_welcome_panel is None:
                try:
                    async for candidate in welcome.history(limit=60):
                        if candidate.author.id==self.bot.user.id and any(
                            embed.title and ("WELCOME TO REX" in embed.title or "أهلاً بك في REX" in embed.title)
                            for embed in candidate.embeds
                        ):
                            old_welcome_panel=candidate
                            break
                except discord.HTTPException:
                    self.bot.logger.warning("Could not scan for the previous REX welcome panel")
            banner_file=discord.File(
                io.BytesIO(make_rex_gif((900,390),footer="REX • MINECRAFT • PvP")),
                filename="rex-banner.gif"
            )
            if old_welcome_panel:
                await old_welcome_panel.edit(embed=panel,attachments=[banner_file],view=None)
                welcome_panel_id=old_welcome_panel.id
            else:
                new_welcome_panel=await welcome.send(
                    embed=panel,file=banner_file,
                    allowed_mentions=discord.AllowedMentions.none()
                )
                welcome_panel_id=new_welcome_panel.id
            config["welcome_panel_message_id"]=welcome_panel_id
            await self.bot.db.set_setting(guild.id,"rex_setup_config",config)
        except discord.HTTPException:
            self.bot.logger.exception("Could not publish REX welcome panel for guild %s",guild.id)

        target = announce_channel or welcome
        try:
            await target.send(
                "✅ **تم تجهيز سيرفر REX**\n"
                "ماينكرافت • البقاء • القتال • الحروب • التحالفات • الدعم • التذاكر والحماية.\n"
                "يختار العضو لغته ونسخة ماينكرافت وجهازه، ثم تُفتح له قنوات لغته المناسبة."
            )
        except discord.HTTPException:
            pass
        await self._log(guild, "🛡️ اكتمل إعداد REX وتفعيل إعدادات الحماية الأساسية.")
        return len(channel_map), len(categories)

    async def _restore_previous_server_icon(self, guild: discord.Guild) -> str:
        """Restore a guild icon only when the latest icon change was made by this bot.

        Discord audit-log entries preserve the previous icon hash. Follow the
        consecutive bot-authored icon changes back to the last non-bot icon.
        Never overwrite a newer icon change made by a server owner/admin.
        """
        if guild.id in self._icon_restore_checked:
            return "already_checked"
        self._icon_restore_checked.add(guild.id)

        if await self.bot.db.get_setting(guild.id, "aqar_icon_restore_done", False):
            return "already_restored"

        bot_member = guild.me
        if bot_member is None or not bot_member.guild_permissions.view_audit_log:
            self.bot.logger.warning(
                "Cannot restore previous server icon in guild %s: missing View Audit Log",
                guild.id,
            )
            return "missing_audit_permission"

        route = Route("GET", "/guilds/{guild_id}/audit-logs", guild_id=guild.id)
        try:
            payload = await self.bot.http.request(
                route, params={"limit": 100, "action_type": 1}
            )
        except (discord.Forbidden, discord.HTTPException):
            self.bot.logger.exception(
                "Could not read icon audit history for guild %s", guild.id
            )
            return "audit_read_failed"

        entries = payload.get("audit_log_entries", []) if isinstance(payload, dict) else []
        icon_events = []
        bot_id = self.bot.user.id if self.bot.user else None
        for entry in entries:
            if str(entry.get("target_id") or "") != str(guild.id):
                continue
            if int(entry.get("action_type", 0) or 0) != 1:
                continue
            icon_change = next(
                (
                    change for change in entry.get("changes", [])
                    if change.get("key") == "icon_hash"
                    and "old_value" in change
                    and "new_value" in change
                ),
                None,
            )
            if icon_change is None:
                continue
            icon_events.append({
                "user_id": str(entry.get("user_id") or ""),
                "old": icon_change.get("old_value"),
                "new": icon_change.get("new_value"),
                "reason": str(entry.get("reason") or ""),
            })

        if not icon_events:
            return "no_icon_history"

        latest = icon_events[0]
        current_hash = guild.icon.key if guild.icon else None
        if latest["user_id"] != str(bot_id):
            return "latest_change_not_by_bot"
        if latest["new"] != current_hash:
            self.bot.logger.warning(
                "Skipping icon restore for guild %s: current icon does not match latest bot audit entry",
                guild.id,
            )
            return "current_icon_mismatch"

        # Only walk backwards through adjacent icon updates made by this bot.
        # The first older non-bot update is the server's last intentional icon.
        bot_streak = []
        for event in icon_events:
            if event["user_id"] != str(bot_id):
                break
            bot_streak.append(event)
        if not bot_streak:
            return "no_bot_icon_change"

        previous_hash = bot_streak[-1]["old"]
        if previous_hash == current_hash:
            return "already_original"

        icon_bytes = None
        if previous_hash is not None:
            is_animated = str(previous_hash).startswith("a_")
            extensions = (
                ["gif", "png", "webp", "jpg", "jpeg"]
                if is_animated else ["png", "webp", "jpg", "jpeg", "gif"]
            )
            timeout = aiohttp.ClientTimeout(total=20)
            try:
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    for host in ("cdn.discordapp.com", "media.discordapp.net"):
                        for extension in extensions:
                            url = (
                                f"https://{host}/icons/{guild.id}/"
                                f"{previous_hash}.{extension}?size=1024"
                            )
                            try:
                                async with session.get(url) as response:
                                    if response.status != 200:
                                        continue
                                    content_type = response.headers.get(
                                        "Content-Type", ""
                                    ).split(";", 1)[0]
                                    if not content_type.startswith("image/"):
                                        continue
                                    candidate = await response.read()
                                    if candidate:
                                        icon_bytes = candidate
                                        break
                            except (aiohttp.ClientError, asyncio.TimeoutError):
                                continue
                        if icon_bytes:
                            break
            except (aiohttp.ClientError, asyncio.TimeoutError):
                self.bot.logger.exception(
                    "Could not download previous icon for guild %s", guild.id
                )
                return "previous_asset_download_failed"
            if not icon_bytes:
                self.bot.logger.warning(
                    "Previous icon asset unavailable for guild %s (hash=%s)",
                    guild.id, previous_hash,
                )
                return "previous_asset_unavailable"

        if not bot_member.guild_permissions.manage_guild:
            return "missing_manage_guild"

        try:
            await guild.edit(
                icon=icon_bytes,
                reason="AQAR_ICON_RESTORE: restore the previous server icon from Discord audit history",
            )
        except (discord.Forbidden, discord.HTTPException, ValueError):
            self.bot.logger.exception(
                "Could not restore previous server icon for guild %s", guild.id
            )
            return "restore_failed"

        await self.bot.db.set_setting(guild.id, "aqar_icon_restore_done", True)
        self.bot.logger.info(
            "Restored the previous server icon in guild %s using Discord audit history",
            guild.id,
        )
        return "restored"

    @commands.Cog.listener()
    async def on_ready(self):
        try:
            await self.bot.change_presence(
                status=discord.Status.online,
                activity=discord.Activity(
                    type=discord.ActivityType.watching,
                    name="سيرفر REX | ماينكرافت"
                ),
            )
        except discord.HTTPException:
            self.bot.logger.warning("Could not update the Arabic REX bot activity")
        for guild in self.bot.guilds:
            try:
                restore_result = await self._restore_previous_server_icon(guild)
                if restore_result not in {"already_checked", "already_restored"}:
                    self.bot.logger.info(
                        "Previous icon recovery for guild %s: %s",
                        guild.id, restore_result,
                    )
            except Exception:
                self.bot.logger.exception(
                    "Unexpected error while recovering previous icon for guild %s",
                    guild.id,
                )
            if guild.id in self._restored:
                continue
            config = await self.bot.db.get_setting(guild.id, "rex_setup_config") or {}
            if config:
                try:
                    await self.ensure_join_language_spaces(guild, config)
                except (discord.Forbidden, discord.HTTPException):
                    self.bot.logger.exception("Could not restore REX onboarding roles/channels in guild %s",guild.id)
                # Deliberately do not refresh branding on startup: this loop visits
                # every configured guild and must never rewrite every server icon.
                try:
                    await self._ensure_welcome_panel(guild,config)
                except (discord.Forbidden,discord.HTTPException):
                    self.bot.logger.exception("Could not ensure the REX welcome panel in guild %s",guild.id)
                try:
                    await self._ensure_admin_panel(guild, config)
                except (discord.Forbidden, discord.HTTPException):
                    self.bot.logger.exception("Could not ensure the private REX admin panel in guild %s", guild.id)
                try:
                    await self._start_adhkar_scheduler(guild)
                except Exception:
                    self.bot.logger.exception(
                        "Could not restore REX adhkar scheduler in guild %s",
                        guild.id,
                    )
                self._restored.add(guild.id)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        config = await self.bot.db.get_setting(member.guild.id, "rex_setup_config") or {}
        if config:
            now=time.monotonic()
            joins=self._join_bursts[member.guild.id]
            joins.append(now)
            while joins and now-joins[0]>20:
                joins.popleft()
            if len(joins)>=6:
                await self._log(member.guild,
                    f"🚨 تنبيه حماية: دخل {len(joins)} أعضاء خلال 20 ثانية. راجع سجل الانضمام.")
                joins.clear()

        # The Discord-native Onboarding flow assigns the member and choice roles before access to the community.
        questions_enabled = bool(config.get("native_onboarding_enabled"))
        member_role_id = int(config.get("member_role_id", 0) or 0)
        member_role = member.guild.get_role(member_role_id) if member_role_id else None
        if not questions_enabled and member_role and member_role not in member.roles:
            try:
                await member.add_roles(member_role, reason="REX welcome auto-role: onboarding disabled")
            except (discord.Forbidden, discord.HTTPException):
                self.bot.logger.exception("Could not assign the REX member role to %s", member.id)

        # Prefer the system channel selected in the AQAR dashboard or via /welcome-channel.
        configured_channel = member.guild.get_channel(int(config.get("welcome_channel_id", 0) or 0))
        welcome = configured_channel if isinstance(configured_channel, discord.TextChannel) else member.guild.system_channel
        if isinstance(welcome, discord.TextChannel):
            # Discord updates member_count for the join event; use it for the
            # member's displayed ordinal and the current server total.
            member_total = int(
                member.guild.member_count or len(member.guild.members) or 1
            )
            member_number = max(1, member_total)
            server_display_name = str(
                config.get("custom_welcome_server_name") or member.guild.name
            ).strip()[:40] or member.guild.name

            # Short, predictable welcome text: three lines, then the member number.
            welcome_text = (
                f"👋 يا هلا {member.mention}!\\n"
                f"💜 نورت سيرفر **{server_display_name}**.\\n"
                "🎮 نتمنى لك وقتًا ممتعًا!\\n\\n"
                f"🏆 أنت العضو رقم **{member_number}**."
            )

            # Keep the Minecraft animation as a clean image. The mention and
            # member ordinal belong in the message text, never baked into the artwork.
            background = await self._load_custom_welcome_background(welcome)
            if not background:
                background = await asyncio.to_thread(
                    _load_topcraft_asset, "topcraft-welcome.jpg.b64"
                )
            if not background:
                background = await asyncio.to_thread(make_minecraft_welcome_background)
            avatar_payload = None
            try:
                avatar_payload = await member.display_avatar.read()
            except (discord.HTTPException, OSError):
                avatar_payload = None
            try:
                welcome_art = await asyncio.to_thread(
                    make_welcome_art,
                    member,
                    avatar_payload,
                    background,
                    None,
                    server_display_name,
                )
            except Exception:
                self.bot.logger.exception(
                    "Could not personalize TOP_CRAFT welcome image for member %s",
                    member.id,
                )
                welcome_art = background
            image_extension = _welcome_image_extension(welcome_art)
            image_filename = f"topcraft-welcome.{image_extension}"
            image_file = discord.File(
                io.BytesIO(welcome_art), filename=image_filename
            )
            card = discord.Embed(colour=discord.Colour(0x7652D6))
            card.set_image(url=f"attachment://{image_filename}")
            card.set_footer(text=server_display_name)

            try:
                await welcome.send(
                    content=welcome_text,
                    embed=card,
                    file=image_file,
                    view=None,
                    allowed_mentions=discord.AllowedMentions(
                        users=True, roles=False, everyone=False
                    ),
                )
                self.bot.logger.info(
                    "REX text welcome sent for member %s in guild %s (member %s/%s)",
                    member.id, member.guild.id, member_number, member_total
                )
            except discord.HTTPException:
                self.bot.logger.exception(
                    "Could not send REX text welcome for member %s", member.id
                )
        if config:
            await self._log(member.guild,f"📥 انضم {member.mention} إلى REX.")

    async def _grant_bot_access_to_all_channels(self, guild: discord.Guild) -> int:
        """Ensure the bot can read and operate in every existing server room."""
        bot_member = guild.me
        if bot_member is None:
            return 0
        changed = 0
        for channel in tuple(guild.channels):
            if isinstance(channel, discord.CategoryChannel):
                required = {
                    "view_channel": True,
                    "manage_channels": True,
                }
            elif isinstance(channel, discord.TextChannel):
                required = {
                    "view_channel": True,
                    "send_messages": True,
                    "read_message_history": True,
                    "attach_files": True,
                    "embed_links": True,
                    "manage_messages": True,
                    "manage_channels": True,
                }
            elif isinstance(channel, (discord.VoiceChannel, discord.StageChannel)):
                required = {
                    "view_channel": True,
                    "connect": True,
                    "speak": True,
                    "manage_channels": True,
                }
            else:
                continue
            current = channel.permissions_for(bot_member)
            if all(getattr(current, key, False) for key in required):
                continue
            overwrite = channel.overwrites_for(bot_member)
            overwrite.update(**required)
            try:
                await channel.set_permissions(
                    bot_member,
                    overwrite=overwrite,
                    reason="عقار الرياض: منح البوت صلاحية العمل في قنوات السيرفر",
                )
                changed += 1
            except (discord.Forbidden, discord.HTTPException):
                self.bot.logger.warning(
                    "Could not grant bot access to channel %s in guild %s",
                    channel.id, guild.id,
                )
        return changed

    async def _ensure_build_admin_panel(self, guild: discord.Guild) -> discord.TextChannel:
        """Create one private admin room for the controls included in /setup."""
        config = await self.bot.db.get_setting(guild.id, "server_build_config", {})
        if not isinstance(config, dict):
            config = {}
        bot_member = guild.me
        owner = guild.get_member(guild.owner_id)
        if owner is None:
            try:
                owner = await guild.fetch_member(guild.owner_id)
            except discord.HTTPException:
                owner = None

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
        }
        if owner is not None:
            overwrites[owner] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True
            )
        staff_roles = [
            role for role in guild.roles
            if not role.is_default()
            and not role.managed
            and (
                role.permissions.administrator
                or role.permissions.manage_guild
            )
        ]
        for role in staff_roles:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=False, read_message_history=True
            )
        if bot_member is not None:
            overwrites[bot_member] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                manage_channels=True, attach_files=True, embed_links=True,
            )

        category = discord.utils.get(guild.categories, name="🛡️・إدارة عقار الرياض")
        if category is None:
            category = await guild.create_category(
                "🛡️・إدارة عقار الرياض",
                overwrites=overwrites,
                reason="إنشاء قسم لوحة إدارة البوت",
            )
        else:
            await category.edit(
                overwrites=overwrites,
                reason="تأمين قسم لوحة إدارة البوت",
            )

        channel_id = int(config.get("admin_panel_channel_id", 0) or 0)
        panel_channel = guild.get_channel(channel_id) if channel_id else None
        if not isinstance(panel_channel, discord.TextChannel):
            panel_channel = discord.utils.get(
                guild.text_channels, name="🎛️・لوحة-إدارة-عقار"
            )
        if not isinstance(panel_channel, discord.TextChannel):
            panel_channel = await guild.create_text_channel(
                "🎛️・لوحة-إدارة-عقار",
                category=category,
                overwrites=overwrites,
                reason="إنشاء لوحة إدارة البوت",
            )
        else:
            await panel_channel.edit(
                category=category,
                overwrites=overwrites,
                reason="تأمين لوحة إدارة البوت",
            )

        message_id = int(config.get("admin_panel_message_id", 0) or 0)
        panel_message = None
        if message_id:
            try:
                panel_message = await panel_channel.fetch_message(message_id)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                panel_message = None
        embed = discord.Embed(
            title="🎛️ لوحة إدارة السيرفر",
            description=(
                "هذه لوحة خاصة بمالك السيرفر والإدارة.\n"
                "🇬🇧 **إزالة رومات الإنجليزية:** يحذف قسم English Community الذي أنشأه البوت فقط.\n"
                "🛡️ **حالة الحماية:** يعرض حالة الحماية والرد التلقائي.\n"
                "⚙️ **تبديل الحماية:** تشغيل أو إيقاف كشف السبام والتايم آوت."
            ),
            colour=discord.Colour(0x7652D6),
        )
        embed.set_footer(text="AQAR RIYADH • SERVER CONTROL")
        if panel_message:
            await panel_message.edit(embed=embed, view=ServerBuildAdminPanelView(self.bot))
        else:
            panel_message = await panel_channel.send(
                embed=embed, view=ServerBuildAdminPanelView(self.bot)
            )
        config["admin_panel_channel_id"] = panel_channel.id
        config["admin_panel_message_id"] = panel_message.id
        await self.bot.db.set_setting(guild.id, "server_build_config", config)
        return panel_channel

    async def apply_server_defaults(
        self, guild: discord.Guild, template_key: str
    ) -> dict:
        """Attach onboarding, tickets, moderation, admin controls and bot access to /setup."""
        result = {"problems": [], "bot_channels_updated": 0}
        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(config, dict):
            config = {}
        config["join_questions_enabled"] = True
        config.setdefault("english_channels_enabled", True)

        welcome = guild.system_channel if isinstance(guild.system_channel, discord.TextChannel) else None
        if welcome is None:
            welcome_names = {
                "الترحيب", "welcome", "ابدأ-هنا", "start-here", "ابدأ", "general",
                "الدردشة العامة", "عام",
            }
            welcome = next(
                (channel for channel in guild.text_channels if channel.name.casefold() in welcome_names),
                None,
            )
        if welcome is not None:
            config["welcome_channel_id"] = welcome.id
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)

        try:
            await self.ensure_join_language_spaces(guild, config)
            result["onboarding"] = "تم تجهيز رتب اللغة وأسئلة الدخول"
        except (discord.Forbidden, discord.HTTPException) as exc:
            result["problems"].append(f"تعذر تجهيز أسئلة الدخول: {str(exc)[:180]}")

        await self.bot.db.set_setting(
            guild.id,
            "ticket_auto_reply_config",
            {
                "enabled": True,
                "delay_seconds": 10,
                "reply_text": (
                    "وصلتنا رسالتك. لم يرد أحد من فريق الدعم خلال 10 ثوانٍ، "
                    "لكن طلبك محفوظ وسيشاهده الفريق. أضف التفاصيل أو صورة للمشكلة."
                ),
            },
        )
        await self.bot.db.set_setting(
            guild.id,
            "server_security_config",
            {
                "enabled": True,
                "window_seconds": 8,
                "max_messages": 8,
                "mention_limit": 6,
                "timeouts": [60, 300, 3600, 86400],
            },
        )
        result["security"] = "حماية السبام والتايم آوت مفعّلة"
        result["ticket_auto_reply"] = "الرد التلقائي بعد 10 ثوانٍ"

        try:
            result["bot_channels_updated"] = await self._grant_bot_access_to_all_channels(guild)
        except (discord.Forbidden, discord.HTTPException) as exc:
            result["problems"].append(f"تعذر تحديث صلاحيات بعض الرومات: {str(exc)[:180]}")

        try:
            panel = await self._ensure_build_admin_panel(guild)
            result["admin_panel"] = panel.mention
        except (discord.Forbidden, discord.HTTPException) as exc:
            result["problems"].append(f"تعذر إنشاء لوحة الإدارة: {str(exc)[:180]}")

        member_perms = guild.me.guild_permissions if guild.me else discord.Permissions.none()
        if not member_perms.moderate_members:
            result["problems"].append(
                "امنح البوت صلاحية Moderate Members حتى يستطيع تنفيذ التايم آوت."
            )
        if welcome is None:
            result["problems"].append(
                "حدد قناة ترحيب أو System Channel حتى تصل أسئلة الدخول للأعضاء الجدد."
            )
        result["systems"] = [
            "أسئلة دخول تفاعلية",
            "قنوات عربية وإنجليزية قابلة للإزالة من لوحة الإدارة",
            "نظام تذاكر ورد بعد 10 ثوانٍ",
            "حماية السبام والتايم آوت التدريجي",
            "صلاحية البوت في الرومات",
            "لوحة إدارة خاصة",
        ]
        return result

    async def _enforce_server_security(self, message: discord.Message) -> None:
        member = message.author
        if not isinstance(member, discord.Member) or member.bot:
            return
        perms = member.guild_permissions
        if member.id == message.guild.owner_id or any((
            perms.administrator, perms.manage_guild, perms.manage_messages,
            perms.moderate_members,
        )):
            return
        config = await self.bot.db.get_setting(
            message.guild.id, "server_security_config", {}
        )
        if not isinstance(config, dict) or not config.get("enabled", False):
            return
        try:
            window_seconds = max(4, min(30, int(config.get("window_seconds", 8))))
            max_messages = max(4, min(20, int(config.get("max_messages", 8))))
            mention_limit = max(3, min(15, int(config.get("mention_limit", 6))))
        except (TypeError, ValueError):
            window_seconds, max_messages, mention_limit = 8, 8, 6

        queue_key = (message.guild.id, member.id)
        now = time.monotonic()
        queue = self._message_bursts[queue_key]
        queue.append(now)
        while queue and now - queue[0] > window_seconds:
            queue.popleft()
        mention_count = len(message.mentions) + len(message.role_mentions)
        mass_ping = "@everyone" in (message.content or "") or "@here" in (message.content or "")
        if len(queue) < max_messages and mention_count < mention_limit and not mass_ping:
            return
        queue.clear()

        try:
            await message.delete()
        except (discord.Forbidden, discord.HTTPException):
            self.bot.logger.warning(
                "Could not remove spam message in guild %s channel %s",
                message.guild.id, message.channel.id,
            )

        strike_key = f"server_security_strikes:{member.id}"
        strike_data = await self.bot.db.get_setting(message.guild.id, strike_key, {})
        if not isinstance(strike_data, dict):
            strike_data = {}
        last_at = float(strike_data.get("last_at", 0) or 0)
        count = int(strike_data.get("count", 0) or 0)
        if time.time() - last_at > 86400:
            count = 0
        count += 1
        timeouts = config.get("timeouts", [60, 300, 3600, 86400])
        if not isinstance(timeouts, list) or not timeouts:
            timeouts = [60, 300, 3600, 86400]
        timeout_seconds = int(timeouts[min(count - 1, len(timeouts) - 1)])
        timeout_seconds = max(60, min(604800, timeout_seconds))
        await self.bot.db.set_setting(
            message.guild.id, strike_key,
            {"count": count, "last_at": time.time()},
        )

        timed_out = False
        bot_member = message.guild.me
        if bot_member is not None and bot_member.guild_permissions.moderate_members:
            try:
                await member.timeout(
                    timedelta(seconds=timeout_seconds),
                    reason="AQAR server security: anti-spam / mention flood",
                )
                timed_out = True
            except discord.Forbidden:
                self.bot.logger.warning(
                    "Security timeout denied for member %s in guild %s",
                    member.id, message.guild.id,
                )
            except discord.HTTPException:
                self.bot.logger.exception(
                    "Security timeout failed for member %s in guild %s",
                    member.id, message.guild.id,
                )
        else:
            self.bot.logger.warning(
                "Missing Moderate Members permission in guild %s",
                message.guild.id,
            )

        duration_text = (
            f"{timeout_seconds // 60} دقيقة"
            if timeout_seconds < 3600
            else f"{timeout_seconds // 3600} ساعة"
        )
        notice = (
            f"{member.mention} تم حذف رسالة السبام. "
            + (f"تم إعطاؤك Timeout لمدة {duration_text}." if timed_out
               else "حُذفت الرسالة، لكن يلزم منح البوت صلاحية Moderate Members لتفعيل Timeout.")
        )
        try:
            await message.channel.send(
                notice,
                delete_after=12,
                allowed_mentions=discord.AllowedMentions(users=True, roles=False, everyone=False),
            )
        except discord.HTTPException:
            pass
        await self._log(
            message.guild,
            f"🛡️ Security: {member.mention} | strike {count} | timeout {timeout_seconds}s",
        )

    @staticmethod
    def _is_ticket_staff(member: discord.Member, config: dict | None = None) -> bool:
        permissions = member.guild_permissions
        if member.id == member.guild.owner_id or any((
            permissions.administrator,
            permissions.manage_guild,
            permissions.manage_channels,
            permissions.manage_messages,
            permissions.moderate_members,
        )):
            return True
        config = config if isinstance(config, dict) else {}
        configured_ids = {
            int(config.get(key, 0) or 0)
            for key in ("owner_role_id", "admin_role_id", "moderator_role_id")
        }
        staff_names = {"الدعم الفني", "الإدارة", "مشرف", "المالك", "مدير", "المشرفين"}
        return any(
            role.id in configured_ids or role.name in staff_names
            for role in member.roles
        )

    async def _handle_ticket_auto_reply(self, message: discord.Message) -> None:
        channel = message.channel
        if not isinstance(channel, discord.TextChannel):
            return
        topic = str(channel.topic or "")
        is_ticket = topic.startswith("rex-ticket:") or "aqaar-ticket-owner=" in topic
        if not is_ticket:
            return

        pending = self._pending_ticket_replies.pop(channel.id, None)
        if pending is not None and not pending.done():
            pending.cancel()

        if message.author.bot:
            return
        member = message.author if isinstance(message.author, discord.Member) else None
        if member is None:
            return

        config = await self.bot.db.get_setting(message.guild.id, "rex_setup_config", {})
        if self._is_ticket_staff(member, config):
            return
        auto_config = await self.bot.db.get_setting(
            message.guild.id, "ticket_auto_reply_config", {}
        )
        if not isinstance(auto_config, dict):
            auto_config = {}
        if auto_config.get("enabled", True) is False:
            return
        try:
            delay = max(10, min(120, int(auto_config.get("delay_seconds", 10))))
        except (TypeError, ValueError):
            delay = 10
        reply_text = str(auto_config.get("reply_text") or (
            "وصلتنا رسالتك. ما ردّ أحد من فريق الدعم خلال 10 ثوانٍ، "
            "لكن رسالتك موجودة في التذكرة وسيشاهدها المشرفون عند عودتهم. "
            "اكتب تفاصيل المشكلة أو أرفق صورة لتسهيل المساعدة."
        )).strip()[:1700]
        if not reply_text:
            reply_text = (
                "وصلتنا رسالتك. ما ردّ أحد من فريق الدعم خلال 10 ثوانٍ، "
                "لكن رسالتك موجودة في التذكرة وسيشاهدها المشرفون عند عودتهم."
            )
        task = asyncio.create_task(
            self._reply_if_ticket_staff_stays_silent(message, delay, reply_text)
        )
        self._pending_ticket_replies[channel.id] = task

    async def _reply_if_ticket_staff_stays_silent(
        self, source_message: discord.Message, delay_seconds: int, reply_text: str
    ) -> None:
        channel_id = source_message.channel.id
        try:
            await asyncio.sleep(delay_seconds)
            channel = source_message.guild.get_channel(channel_id)
            if not isinstance(channel, discord.TextChannel):
                return
            topic = str(channel.topic or "")
            if not (topic.startswith("rex-ticket:") or "aqaar-ticket-owner=" in topic):
                return
            config = await self.bot.db.get_setting(source_message.guild.id, "rex_setup_config", {})
            async for candidate in channel.history(
                after=source_message, limit=100, oldest_first=True
            ):
                if candidate.author.bot:
                    return
                if isinstance(candidate.author, discord.Member) and self._is_ticket_staff(
                    candidate.author, config
                ):
                    return
            await source_message.reply(
                reply_text,
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except asyncio.CancelledError:
            raise
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            self.bot.logger.warning(
                "Ticket auto reply could not run in channel %s", channel_id
            )
        except Exception:
            self.bot.logger.exception(
                "Ticket auto reply failed in channel %s", channel_id
            )
        finally:
            current = self._pending_ticket_replies.get(channel_id)
            if current is asyncio.current_task():
                self._pending_ticket_replies.pop(channel_id, None)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        config = await self.bot.db.get_setting(member.guild.id, "rex_setup_config") or {}
        if config:
            await self._log(member.guild, f"📤 غادر {member.display_name} السيرفر.")


    def _stay_breaks_preview(self):
        embed = discord.Embed(
            title="👑 معاينة سيرفر REX • Minecraft",
            description=(
                "هذه معاينة كاملة قبل التنفيذ. **لن يتغير شيء حتى يضغط مالك السيرفر زر التأكيد.**\n"
                "سيصبح اسم سيرفر Discord الحالي REX، وسأجهّزه كمجتمع Minecraft متكامل. سأحافظ على القنوات والرتب الموجودة ولن أحذفها."
            ),
            colour=discord.Colour(0x7B45F4),
        )
        embed.add_field(
            name="🏰 هيكل السيرفر",
            value="هيكل REX الأساسي + أقسام Minecraft لـ Java وBedrock وSurvival وPvP والمودات والبناء والملصقات • قنوات صوتية • رتب واختيارات دخول",
            inline=False,
        )
        embed.add_field(
            name="⚙️ الأنظمة",
            value=(
                "أسئلة دخول تفاعلية • اختيار اللغة ونسخة Minecraft والجهاز • "
                "نظام تذاكر خاص • رد تلقائي بعد 10 ثوانٍ • سجلات الإدارة • "
                "حماية السبام والمنشنات مع Timeout تدريجي • لوحة تحكم خاصة • "
                "صلاحيات البوت في الرومات"
            ),
            inline=False,
        )
        embed.add_field(
            name="✨ الهوية البصرية",
            value="اسم السيرفر REX • أيقونة REX • صورة حساب البوت • بانر GIF • بطاقات ترحيب وتذاكر متناسقة",
            inline=False,
        )
        embed.add_field(
            name="🔒 قبل التنفيذ",
            value=(
                "يُعاد استخدام الموجود وتُنشأ العناصر الناقصة فقط، دون حذف القنوات أو الرتب. "
                "هذا ينشئ مجتمع Discord لماينكرافت، وليس استضافة عالم Minecraft قابل للعب. يحتاج البوت صلاحيات إدارة السيرفر والقنوات والرتب والرسائل والـ Timeout."
            ),
            inline=False,
        )
        embed.set_thumbnail(url="attachment://rex-server-icon.png")
        embed.set_image(url="attachment://rex-preview.gif")
        bot_embed = discord.Embed(
            title="🛡️ صورة حساب البوت • REX",
            description="هوية منفصلة للبوت، بألوان بنفسجية وذهبية متناسقة مع شعار السيرفر.",
            colour=discord.Colour(0x7B45F4),
        )
        bot_embed.set_image(url="attachment://rex-bot-avatar.png")
        files = [
            discord.File(io.BytesIO(make_rex_gif((900, 390), footer="REX • MINECRAFT • FULL SYSTEM")),
                         filename="rex-preview.gif"),
            discord.File(io.BytesIO(make_rex_art((512, 512))), filename="rex-server-icon.png"),
            discord.File(io.BytesIO(make_rex_bot_art((512, 512))), filename="rex-bot-avatar.png"),
        ]
        return [embed, bot_embed], files, RexBuildPreviewView(self.bot, 0)

    async def _send_stay_breaks_preview(self, destination, requester_id: int):
        embeds, files, view = self._stay_breaks_preview()
        view.requester_id = requester_id
        await destination.send(
            embeds=embeds,
            files=files,
            view=view,
            allowed_mentions=discord.AllowedMentions.none(),
        )

    async def _respond_stay_breaks_preview(self, interaction: discord.Interaction):
        embeds, files, view = self._stay_breaks_preview()
        view.requester_id = interaction.user.id
        await interaction.response.send_message(
            embeds=embeds,
            files=files,
            view=view,
            ephemeral=True,
        )

    async def _handle_topcraft_leveling(
        self, message: discord.Message, config: dict
    ) -> None:
        if config.get("levels_enabled", True) is False:
            return
        if not isinstance(message.author, discord.Member):
            return
        if not isinstance(message.channel, discord.TextChannel):
            return
        record_key = f"topcraft_level_{message.author.id}"
        record = await self.bot.db.get_setting(
            message.guild.id, record_key, {}
        )
        if not isinstance(record, dict):
            record = {}
        now = int(time.time())
        last_award = int(record.get("last_award", 0) or 0)
        if now - last_award < 45:
            return
        level = max(1, int(record.get("level", 1) or 1))
        xp = max(0, int(record.get("xp", 0) or 0)) + 20
        leveled_up = False
        while xp >= level * 100:
            xp -= level * 100
            level += 1
            leveled_up = True
        record.update({
            "level": level,
            "xp": xp,
            "last_award": now,
        })
        await self.bot.db.set_setting(
            message.guild.id, record_key, record
        )
        if not leveled_up:
            return
        levels_channel = message.guild.get_channel(
            int(config.get("levels_channel_id", 0) or 0)
        )
        if not isinstance(levels_channel, discord.TextChannel):
            levels_channel = message.channel
        embed = discord.Embed(
            description=(
                f"🎉 ألف مبروك {message.author.mention}!\n"
                f"وصلت للمستوى **{level}** في TOP_CRAFT.\n"
                f"📊 تقدمك للمستوى التالي: **{xp}/{level * 100} XP**"
            ),
            colour=discord.Colour(0xE6B94F),
        )
        embed.set_thumbnail(url=message.author.display_avatar.url)
        await levels_channel.send(
            embed=embed,
            allowed_mentions=discord.AllowedMentions(
                users=True, roles=False, everyone=False
            ),
        )

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        await self._handle_ticket_auto_reply(message)
        minecraft_config = await self.bot.db.get_setting(
            message.guild.id, "minecraft_hub_config", {}
        )
        if not isinstance(minecraft_config, dict):
            minecraft_config = {}
        await self._handle_topcraft_leveling(message, minecraft_config)
        post_channel_id = int(
            minecraft_config.get("server_posts_channel_id", 0) or 0
        ) if isinstance(minecraft_config, dict) else 0
        if post_channel_id and message.channel.id == post_channel_id:
            try:
                await message.add_reaction("👍")
                await message.add_reaction("🔥")
            except discord.HTTPException:
                self.bot.logger.exception(
                    "Could not add support reactions to Minecraft post in guild %s",
                    message.guild.id,
                )
        text = message.content.strip().casefold()
        if text in {"stay breaks", "staybreaks", "stay_breaks", "ستاى بريكس",
                    "سوي سيرفر ماينكرافت", "سوي سيرفر ماينكرافت بس", "setup rex"}:
            if not isinstance(message.author, discord.Member) or message.author.id != message.guild.owner_id:
                return
            try:
                await self._send_stay_breaks_preview(message.channel, message.author.id)
            except Exception as exc:
                self.bot.logger.exception("Stay Breaks preview failed")
                await message.channel.send(f"تعذر عرض المعاينة: {str(exc)[:250]}")
            return

        await self._enforce_server_security(message)

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        if message.guild and message.author and not message.author.bot:
            content = (message.content or "[رسالة بدون نص]")[:300]
            await self._log(message.guild, f"🧾 حذف رسالة من **{message.author}** في {message.channel.mention}: {discord.utils.escape_markdown(content)}")


    async def setup_minecraft_hub(self, guild: discord.Guild) -> str:
        """Create the complete Minecraft community area inside one existing Discord guild."""
        bot_member = guild.me
        if bot_member is None or not bot_member.guild_permissions.manage_channels:
            raise PermissionError("البوت يحتاج صلاحية Manage Channels لإنشاء أقسام Minecraft.")
        layout = [
            (
                "Public",
                [
                    ("rules", "rules 📜", "text", "قوانين سيرفر TOP_CRAFT."),
                    ("bug_report", "Bug_report 🔧", "text", "بلاغات الأعطال والمشاكل التقنية."),
                    ("quests", "Quests 📜", "text", "مهام المجتمع وروابط المهام الرسمية."),
                    ("welcome", "Welcome 👋", "text", "ترحيب الأعضاء الجدد."),
                    ("memes", "Memes_Minecraft 😂", "text", "ميمز ومقاطع Minecraft."),
                    ("downloads", "Download_Minecraft 📥", "text", "روابط التحميل المعتمدة."),
                    ("tiktok", "TKK-TOK 🐏", "text", "مقاطع قصيرة من مجتمع السيرفر."),
                    ("photo", "photo 📸", "text", "صور الأعضاء ولقطات اللعب."),
                    ("chat", "CHAt 💬", "text", "الدردشة العامة."),
                    ("photo_public", "Photo 📸", "text", "مشاركة الصور."),
                    ("levels", "Levels 📊", "text", "إعلانات المستويات ونقاط النشاط."),
                    ("chat_english", "Chat_english ▫️", "text", "English chat."),
                    ("warning", "Warning 🚨", "text", "تنبيهات وقوانين وإشعارات الإدارة."),
                    ("stage67", "67", "stage", "غرفة فعاليات Stage."),
                ],
            ),
            (
                "News service",
                [
                    ("suggestions", "Suggestions 💡", "text", "اقتراحات تطوير السيرفر."),
                    ("updates", "Updates_تحديثات 📝", "text", "تحديثات TOP_CRAFT الرسمية."),
                ],
            ),
            (
                "Activities",
                [
                    ("news", "اخبار-News 📰", "text", "أخبار المجتمع."),
                    ("marid", "Marid 👻", "text", "فعاليات وأنشطة المجتمع."),
                    ("game", "game 🎮", "text", "نقاشات الألعاب."),
                    ("roles", "Roles 🎭", "text", "معلومات الرتب والاختيارات."),
                ],
            ),
            (
                "Ayat - آيات",
                [
                    ("control_board", "لوحة التحكم 📦", "text", "قناة إرشادات لوحة التحكم."),
                    ("quran_text", "القرآن الكريم 📦", "text", "قناة مخصصة لمشاركة التلاوات والآيات."),
                    ("prayer_times", "موعد-الصلاة", "text", "قناة تذكير بمواعيد الصلاة."),
                    ("athkar", "أذكار", "text", "أذكار من حصن المسلم."),
                    ("quran_voice_ayat", "القرآن الكريم 🔊", "voice", ""),
                ],
            ),
            (
                "الدعم الفني للسيرفر",
                [
                    ("ticket", "Ticket-🎟️", "text", "لوحة فتح التذاكر والدعم الفني."),
                ],
            ),
            (
                "Voice",
                [
                    ("music", "Music 🎵", "text", "أوامر وروابط تشغيل الموسيقى."),
                    ("voice_1", "Voice 1 🔊", "voice", ""),
                    ("voice_2", "Voice 2 🔊", "voice", ""),
                    ("afk", "AFK", "voice", ""),
                    ("quran_voice", "قرآن 🕌", "voice", ""),
                ],
            ),
        ]

        config = await self.bot.db.get_setting(
            guild.id, "minecraft_hub_config", {}
        )
        if not isinstance(config, dict):
            config = {}
        channel_ids = dict(config.get("channels", {}))
        publisher_role = guild.get_role(
            int(config.get("publisher_role_id", 0) or 0)
        )
        if publisher_role is None:
            publisher_role = discord.utils.get(guild.roles, name="ناشر-معتمد")
        problems = []
        if publisher_role is None and bot_member.guild_permissions.manage_roles:
            try:
                publisher_role = await guild.create_role(
                    name="ناشر-معتمد",
                    permissions=discord.Permissions.none(),
                    mentionable=False,
                    hoist=False,
                    reason="إنشاء رتبة نشر معتمدة لسيرفر Minecraft",
                )
            except (discord.Forbidden, discord.HTTPException) as exc:
                problems.append(f"تعذر إنشاء رتبة ناشر معتمد: {str(exc)[:100]}")
        if publisher_role is not None:
            config["publisher_role_id"] = publisher_role.id
        categories_created = 0
        channels_created = 0
        channels_reused = 0
        category_objects = {}
        category_ids = dict(config.get("category_ids", {}))
        category_aliases = {
            "Public": ["💬・مجتمع-ماينكرافت", "📌・البداية"],
            "News service": ["📣・نشر-السيرفرات"],
            "Activities": ["🎨・الإيموجيات-والملصقات"],
            "Ayat - آيات": ["Ayat", "🕌・الآيات"],
            "الدعم الفني للسيرفر": ["04 • SUPPORT", "🎫・الدعم"],
            "Voice": ["🔊・الرومات-الصوتية"],
        }

        for raw_category_name, channel_specs in layout:
            category_name = _topcraft_style_name(raw_category_name)
            saved_category = guild.get_channel(
                int(category_ids.get(raw_category_name, 0) or 0)
            )
            category = (
                saved_category
                if isinstance(saved_category, discord.CategoryChannel)
                else discord.utils.get(guild.categories, name=category_name)
            )
            if category is None:
                for alias in category_aliases.get(raw_category_name, []):
                    category = discord.utils.get(guild.categories, name=alias)
                    if category is not None:
                        break
            if category is None:
                try:
                    category = await guild.create_category(
                        category_name,
                        reason="إعداد قالب TOP_CRAFT المطابق للتصميم المرجعي",
                    )
                    categories_created += 1
                except (discord.Forbidden, discord.HTTPException) as exc:
                    problems.append(
                        f"تعذر إنشاء القسم {category_name}: {str(exc)[:100]}"
                    )
                    continue
            elif category.name != category_name:
                try:
                    await category.edit(
                        name=category_name,
                        reason="توحيد اسم القسم مع قالب TOP_CRAFT",
                    )
                except (discord.Forbidden, discord.HTTPException) as exc:
                    problems.append(
                        f"تعذر تحديث اسم القسم {category_name}: {str(exc)[:100]}"
                    )
            category_objects[raw_category_name] = category
            category_ids[raw_category_name] = category.id

            for key, raw_channel_name, channel_type, topic in channel_specs:
                channel_name = _topcraft_style_name(raw_channel_name)
                existing = guild.get_channel(int(channel_ids.get(key, 0) or 0))
                expected_class = (
                    discord.VoiceChannel if channel_type == "voice"
                    else discord.StageChannel if channel_type == "stage"
                    else discord.TextChannel
                )
                if not isinstance(existing, expected_class):
                    candidates = (
                        category.voice_channels if channel_type == "voice"
                        else category.stage_channels if channel_type == "stage"
                        else category.text_channels
                    )
                    existing = (
                        discord.utils.get(candidates, name=channel_name)
                        or discord.utils.get(candidates, name=raw_channel_name)
                    )

                if existing is not None:
                    changes = {}
                    if existing.name != channel_name:
                        changes["name"] = channel_name
                    if existing.category_id != category.id:
                        changes["category"] = category
                    if isinstance(existing, discord.TextChannel) and topic and existing.topic != topic:
                        changes["topic"] = topic[:1024]
                    if changes:
                        try:
                            await existing.edit(
                                **changes,
                                reason="تنسيق ونقل روم TOP_CRAFT إلى القالب الجديد",
                            )
                        except (discord.Forbidden, discord.HTTPException) as exc:
                            problems.append(
                                f"تعذر تنسيق #{channel_name}: {str(exc)[:100]}"
                            )
                    channels_reused += 1
                    channel_ids[key] = existing.id
                    continue

                try:
                    if channel_type == "voice":
                        created = await guild.create_voice_channel(
                            channel_name,
                            category=category,
                            reason="إنشاء رومات TOP_CRAFT الصوتية",
                        )
                    elif channel_type == "stage":
                        created = await guild.create_stage_channel(
                            channel_name,
                            category=category,
                            topic=topic[:1024],
                            reason="إنشاء مسرح فعاليات TOP_CRAFT",
                        )
                    else:
                        created = await guild.create_text_channel(
                            channel_name,
                            category=category,
                            topic=topic[:1024],
                            reason="إنشاء قناة TOP_CRAFT",
                        )
                    channel_ids[key] = created.id
                    channels_created += 1
                except (discord.Forbidden, discord.HTTPException) as exc:
                    problems.append(
                        f"تعذر إنشاء #{channel_name}: {str(exc)[:100]}"
                    )

        posts_channel_id = int(channel_ids.get("server_posts", 0) or 0)
        posts_channel = guild.get_channel(posts_channel_id) if posts_channel_id else None
        if isinstance(posts_channel, discord.TextChannel):
            try:
                # Everyone can read and react, but only approved publishers can post.
                await posts_channel.set_permissions(
                    guild.default_role,
                    view_channel=True,
                    read_message_history=True,
                    send_messages=False,
                    send_messages_in_threads=False,
                    create_public_threads=False,
                    create_private_threads=False,
                    add_reactions=True,
                    reason="قفل نشر إعلانات السيرفر للأعضاء العاديين",
                )
                await posts_channel.set_permissions(
                    bot_member,
                    view_channel=True,
                    read_message_history=True,
                    send_messages=True,
                    send_messages_in_threads=True,
                    manage_messages=True,
                    reason="السماح لبوت عقار الرياض بإدارة إعلانات السيرفر",
                )
                if publisher_role is not None:
                    await posts_channel.set_permissions(
                        publisher_role,
                        view_channel=True,
                        read_message_history=True,
                        send_messages=True,
                        send_messages_in_threads=True,
                        add_reactions=True,
                        reason="السماح للناشرين المعتمدين بإرسال الإعلانات",
                    )
                rex_config = await self.bot.db.get_setting(
                    guild.id, "rex_setup_config", {}
                )
                admin_role_id = int(
                    rex_config.get("admin_role_id", 0) or 0
                ) if isinstance(rex_config, dict) else 0
                admin_role = guild.get_role(admin_role_id) if admin_role_id else None
                if admin_role is not None:
                    await posts_channel.set_permissions(
                        admin_role,
                        view_channel=True,
                        read_message_history=True,
                        send_messages=True,
                        send_messages_in_threads=True,
                        reason="السماح لإدارة السيرفر بنشر الإعلانات",
                    )
                for manager_role in guild.roles:
                    if manager_role.is_default() or manager_role == publisher_role or manager_role == admin_role:
                        continue
                    if manager_role.permissions.administrator or manager_role.permissions.manage_guild:
                        await posts_channel.set_permissions(
                            manager_role,
                            view_channel=True,
                            read_message_history=True,
                            send_messages=True,
                            send_messages_in_threads=True,
                            reason="السماح لأدوار إدارة السيرفر بنشر الإعلانات",
                        )
                await posts_channel.edit(
                    topic="إعلانات سيرفرات Minecraft الرسمية. النشر للمالك والإدارة والناشرين المعتمدين فقط."
                )
            except (discord.Forbidden, discord.HTTPException) as exc:
                problems.append(
                    f"تعذر قفل صلاحيات روم بوست السيرفرات: {str(exc)[:100]}"
                )
        if isinstance(posts_channel, discord.TextChannel):
            guide = discord.Embed(
                title="📣 لوحة نشر سيرفرات Minecraft",
                description=(
                    "هذه قناة إعلانات السيرفر الرسمية.\n"
                    "النشر متاح لمالك السيرفر والإدارة والناشرين المعتمدين فقط.\n"
                    "استخدم الأمر /minecraft-post لنشر إعلان مرتب. بقية الأعضاء يقدرون المشاهدة والدعم بالتفاعلات 👍 و🔥."
                ),
                colour=discord.Colour(0x3BA55D),
            )
            guide.add_field(
                name="المعلومات المطلوبة",
                value="اسم السيرفر • عنوان IP والمنفذ • الإصدار • Java أو Bedrock • وصف مختصر",
                inline=False,
            )
            guide_message = None
            guide_id = int(config.get("server_posts_guide_id", 0) or 0)
            if guide_id:
                try:
                    guide_message = await posts_channel.fetch_message(guide_id)
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    guide_message = None
            try:
                if guide_message is None:
                    guide_message = await posts_channel.send(
                        embed=guide,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                else:
                    await guide_message.edit(
                        embed=guide,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                config["server_posts_guide_id"] = guide_message.id
                try:
                    await guide_message.pin(reason="دليل نشر سيرفرات Minecraft")
                except discord.HTTPException:
                    pass
            except discord.HTTPException as exc:
                problems.append(f"تعذر نشر دليل بوستات السيرفرات: {str(exc)[:100]}")

        config["channels"] = channel_ids
        config["category_ids"] = category_ids
        config["server_posts_channel_id"] = posts_channel_id
        config["welcome_channel_id"] = int(channel_ids.get("welcome", 0) or 0)
        config["levels_channel_id"] = int(channel_ids.get("levels", 0) or 0)
        config["ticket_channel_id"] = int(channel_ids.get("ticket", 0) or 0)
        config["levels_enabled"] = True
        config["enabled"] = True
        await self.bot.db.set_setting(guild.id, "minecraft_hub_config", config)

        # Connect the existing ticket and welcome handlers to this TOP_CRAFT layout.
        rex_config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(rex_config, dict):
            rex_config = {}
        support_category = category_objects.get("الدعم الفني للسيرفر")
        if support_category is not None:
            rex_config["ticket_category_id"] = support_category.id
        welcome_channel = guild.get_channel(int(channel_ids.get("welcome", 0) or 0))
        if isinstance(welcome_channel, discord.TextChannel):
            rex_config["welcome_channel_id"] = welcome_channel.id

        # Give ticket staff access using existing moderation roles when present.
        staff_roles = [
            role for role in guild.roles
            if not role.is_default()
            and not role.managed
            and (
                role.permissions.administrator
                or role.permissions.manage_guild
                or role.permissions.manage_messages
                or role.permissions.moderate_members
            )
        ]
        if staff_roles:
            rex_config.setdefault("admin_role_id", staff_roles[0].id)
        if len(staff_roles) > 1:
            rex_config.setdefault("moderator_role_id", staff_roles[1].id)
        await self.bot.db.set_setting(guild.id, "rex_setup_config", rex_config)

        async def upsert_topcraft_panel(channel, setting_key, embed, view=None, file=None):
            if not isinstance(channel, discord.TextChannel):
                return
            old_id = int(config.get(setting_key, 0) or 0)
            old_message = None
            if old_id:
                try:
                    old_message = await channel.fetch_message(old_id)
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    old_message = None
            if old_message is not None and self.bot.user and old_message.author.id == self.bot.user.id:
                if file is not None:
                    await old_message.edit(
                        embed=embed,
                        attachments=[file],
                        view=view,
                    )
                else:
                    await old_message.edit(embed=embed, view=view)
                saved_message = old_message
            else:
                kwargs = {
                    "embed": embed,
                    "view": view,
                    "allowed_mentions": discord.AllowedMentions.none(),
                }
                if file is not None:
                    kwargs["file"] = file
                saved_message = await channel.send(**kwargs)
            config[setting_key] = saved_message.id
            await self.bot.db.set_setting(
                guild.id, "minecraft_hub_config", config
            )

        ticket_channel = guild.get_channel(int(channel_ids.get("ticket", 0) or 0))
        ticket_embed = discord.Embed(
            title="🎫 TOP_CRAFT | مركز التذاكر",
            description=(
                "مرحباً بك في الدعم الفني.\n"
                "اختر سبب فتح التذكرة من القائمة بالأسفل، وسيفتح لك روم خاص مع فريق الإدارة.\n\n"
                "🚨 بلاغ لاعب  •  🧰 مشكلة تقنية  •  ⚖️ اعتراض\n"
                "🛟 مساعدة  •  💡 اقتراح  •  📝 سبب آخر"
            ),
            colour=discord.Colour(0x7652D6),
        )
        ticket_art = await asyncio.to_thread(
            _load_topcraft_asset, "topcraft-ticket.jpg.b64"
        )
        ticket_file = (
            discord.File(io.BytesIO(ticket_art), filename="topcraft-ticket.jpg")
            if ticket_art else None
        )
        if ticket_file is not None:
            ticket_embed.set_image(url="attachment://topcraft-ticket.jpg")
        ticket_embed.set_footer(text="TOP_CRAFT SUPPORT • PRIVATE TICKETS")
        await upsert_topcraft_panel(
            ticket_channel, "ticket_panel_message_id",
            ticket_embed, TicketPanelView(self.bot), ticket_file
        )

        if isinstance(welcome_channel, discord.TextChannel):
            rating_embed = discord.Embed(
                title="🌟 TOP_CRAFT | تقييم السيرفر",
                description="نبي نعرف رأيك في تجربتك. اضغط على الزر واختر تقييمك من نجمة إلى خمس نجوم.",
                colour=discord.Colour(0x7652D6),
            )
            rating_embed.set_footer(text="TOP_CRAFT COMMUNITY")
            await upsert_topcraft_panel(
                welcome_channel, "rating_panel_message_id",
                rating_embed, TopCraftRatingView(self.bot)
            )

        quests_channel = guild.get_channel(int(channel_ids.get("quests", 0) or 0))
        quests_embed = discord.Embed(
            title="📜 مهام TOP_CRAFT",
            description=(
                "هنا تجد إعلانات المهام والفعاليات.\n"
                "لفتح مهام Discord الرسمية استخدم [صفحة المهام](https://discord.com/quest-home).\n"
                "ويمكنك استخدام /orbs لتسجيل مهامك وإنجازاتك يدوياً."
            ),
            colour=discord.Colour(0x7652D6),
        )
        await upsert_topcraft_panel(
            quests_channel, "quests_panel_message_id", quests_embed
        )

        bug_channel = guild.get_channel(int(channel_ids.get("bug_report", 0) or 0))
        bug_embed = discord.Embed(
            title="🛠️ TOP_CRAFT | Bug Report",
            description=(
                "اكتب وصف المشكلة، والخطوات التي تسببت بها، وأرفق صورة أو فيديو إن أمكن.\n"
                "للمشاكل الخاصة بحسابك أو عقوباتك افتح تذكرة من روم Ticket."
            ),
            colour=discord.Colour(0xD94B55),
        )
        await upsert_topcraft_panel(
            bug_channel, "bug_panel_message_id", bug_embed
        )

        try:
            await self.setup_adhkar_channel(guild)
        except Exception as exc:
            problems.append(f"لم تكتمل تهيئة قناة الأذكار تلقائياً: {str(exc)[:100]}")

        result = (
            "✅ **تم تجهيز مجتمع ماينكرافت في هذا السيرفر.**\n"
            f"الأقسام الجديدة: **{categories_created}**\n"
            f"القنوات الجديدة: **{channels_created}**\n"
            f"القنوات الموجودة التي تم الإبقاء عليها: **{channels_reused}**\n"
            "روم بوست السيرفرات مقفل للأعضاء العاديين؛ النشر للمالك والإدارة ورتبة ناشر-معتمد فقط.\n"
            f"رتبة النشر المعتمد: **{publisher_role.mention if publisher_role else 'غير متاحة، يلزم Manage Roles'}**\n"
            "أضيفت رومات الإيموجي والملصقات، والبوت يتولى تفاعلات الدعم."
        )
        if problems:
            result += "\n\n**ملاحظات:**\n" + "\n".join(f"• {item}" for item in problems[:8])
        return result

    async def configure_minecraft_native_onboarding(self, guild: discord.Guild) -> str:
        """Configure Discord's own first-join Onboarding flow for the REX Minecraft server."""
        if "COMMUNITY" not in getattr(guild, "features", []):
            raise RuntimeError(
                "لا يمكن تشغيل أسئلة الانضمام الأصلية قبل تفعيل Community في Discord.\n"
                "افتح إعدادات السيرفر > تفعيل المجتمع (Enable Community)، وأكمل خطوات Discord، "
                "ثم اضغط زر «تفعيل أسئلة دخول Discord» من لوحة إدارة REX أو شغّل /onboarding_minecraft مرة أخرى."
            )

        bot_member = guild.me
        if bot_member is None or not (
            bot_member.guild_permissions.manage_guild
            and bot_member.guild_permissions.manage_roles
            and bot_member.guild_permissions.manage_channels
        ):
            raise RuntimeError(
                "البوت يحتاج Manage Server وManage Roles وManage Channels لإعداد Onboarding الأصلي."
            )

        config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
        if not isinstance(config, dict):
            config = {}
        config.setdefault("english_channels_enabled", True)

        roles = await self.ensure_join_language_spaces(guild, config)
        role_ids = config.get("onboarding_role_ids", {})
        member_role = guild.get_role(int(config.get("member_role_id", 0) or 0))
        if member_role is None or not isinstance(role_ids, dict):
            raise RuntimeError("رتب REX غير مكتملة. أعد تجهيز سيرفر REX أولاً.")

        start_category = discord.utils.get(
            guild.categories, name=CHANNELS["start"]["category"]
        )
        if start_category is None:
            start_category = discord.utils.get(
                guild.categories, name=f"{CATEGORY_EMOJIS['01 • START HERE']}・{AR_CATEGORY_NAMES['01 • START HERE']}"
            )
        if start_category is None:
            start_category = await guild.create_category(
                CHANNELS["start"]["category"],
                overwrites={
                    guild.default_role: discord.PermissionOverwrite(
                        view_channel=True,
                        read_message_history=True,
                        send_messages=False,
                    ),
                    bot_member: discord.PermissionOverwrite(
                        view_channel=True,
                        read_message_history=True,
                        send_messages=True,
                        manage_channels=True,
                        attach_files=True,
                        embed_links=True,
                    ),
                },
                reason="REX إعداد قنوات Discord Onboarding",
            )

        async def ensure_default_channel(
            name: str,
            *,
            allow_send: bool,
            topic: str,
            existing: discord.TextChannel | None = None,
        ) -> discord.TextChannel:
            channel = existing
            if not isinstance(channel, discord.TextChannel):
                channel = discord.utils.get(start_category.text_channels, name=name)
            if channel is None:
                overwrites = {
                    guild.default_role: discord.PermissionOverwrite(
                        view_channel=True,
                        read_message_history=True,
                        send_messages=allow_send,
                        send_messages_in_threads=allow_send,
                        create_public_threads=allow_send,
                        attach_files=allow_send,
                        embed_links=allow_send,
                    ),
                    bot_member: discord.PermissionOverwrite(
                        view_channel=True,
                        read_message_history=True,
                        send_messages=True,
                        send_messages_in_threads=True,
                        manage_channels=True,
                        manage_messages=True,
                        attach_files=True,
                        embed_links=True,
                    ),
                }
                channel = await guild.create_text_channel(
                    name,
                    category=start_category,
                    topic=topic[:1024],
                    overwrites=overwrites,
                    reason="REX إنشاء قناة افتراضية لأسئلة الانضمام في Discord",
                )
            else:
                await channel.set_permissions(
                    guild.default_role,
                    view_channel=True,
                    read_message_history=True,
                    send_messages=allow_send,
                    send_messages_in_threads=allow_send,
                    create_public_threads=allow_send,
                    attach_files=allow_send,
                    embed_links=allow_send,
                    reason="REX إعداد قناة افتراضية لأسئلة الانضمام",
                )
            if not channel.permissions_for(guild.default_role).view_channel:
                raise RuntimeError(f"قناة {channel.name} ليست ظاهرة للأعضاء الجدد.")
            if allow_send and not channel.permissions_for(guild.default_role).send_messages:
                raise RuntimeError(f"قناة {channel.name} لا تسمح لـ @everyone بالكتابة.")
            return channel

        welcome_id = int(config.get("welcome_channel_id", 0) or 0)
        welcome_channel = guild.get_channel(welcome_id) if welcome_id else None
        if not isinstance(welcome_channel, discord.TextChannel):
            welcome_channel = discord.utils.get(
                start_category.text_channels, name="welcome"
            ) or discord.utils.get(start_category.text_channels, name="👋・الترحيب")
        if not isinstance(welcome_channel, discord.TextChannel):
            welcome_channel = await guild.create_text_channel(
                "👋・الترحيب",
                category=start_category,
                overwrites={
                    guild.default_role: discord.PermissionOverwrite(
                        view_channel=True,
                        read_message_history=True,
                        send_messages=False,
                    ),
                    bot_member: discord.PermissionOverwrite(
                        view_channel=True,
                        read_message_history=True,
                        send_messages=True,
                        attach_files=True,
                        embed_links=True,
                        manage_channels=True,
                    ),
                },
                reason="REX إنشاء قناة الترحيب الافتراضية",
            )
        # Keep the chosen welcome destination public and readable by new members.
        await welcome_channel.set_permissions(
            guild.default_role,
            view_channel=True,
            read_message_history=True,
            send_messages=False,
            reason="REX إظهار روم الترحيب للأعضاء الجدد",
        )
        bot_overwrite = welcome_channel.overwrites_for(bot_member)
        bot_overwrite.update(
            view_channel=True,
            read_message_history=True,
            send_messages=True,
            attach_files=True,
            embed_links=True,
        )
        await welcome_channel.set_permissions(
            bot_member,
            overwrite=bot_overwrite,
            reason="REX منح البوت صلاحيات إرسال بطاقة الترحيب",
        )
        config["welcome_channel_id"] = welcome_channel.id

        welcome_rules = await ensure_default_channel(
            "📜・قوانين-المجتمع",
            allow_send=False,
            topic="قوانين مجتمع Minecraft REX.",
        )
        open_specs = [
            ("💬・الدردشة-العامة", "الدردشة العامة لأعضاء مجتمع REX."),
            ("👋・التعارف", "عرّف بنفسك وتعرف على بقية اللاعبين."),
            ("⛏️・أسئلة-ماينكرافت", "أسئلة Minecraft والمساعدة التقنية."),
            ("🤝・البحث-عن-لاعبين", "ابحث عن لاعبين وفريق للعب."),
            ("🖼️・صور-ومقاطع", "شارك صورك ومقاطعك من Minecraft."),
        ]
        open_channels = []
        for name, topic in open_specs:
            open_channels.append(
                await ensure_default_channel(name, allow_send=True, topic=topic)
            )

        default_channels = [welcome_channel, welcome_rules, *open_channels]
        default_channel_ids = [str(channel.id) for channel in default_channels]
        sendable_default_channels = [
            channel
            for channel in default_channels
            if channel.permissions_for(guild.default_role).send_messages
        ]
        if len(default_channels) < 7 or len(sendable_default_channels) < 5:
            raise RuntimeError(
                "متطلبات Discord لم تكتمل: يلزم 7 قنوات افتراضية على الأقل، "
                "منها 5 قنوات تسمح لـ @everyone بالكتابة."
            )

        language_ar = guild.get_role(int(role_ids.get("language_ar", 0) or 0))
        language_en = guild.get_role(int(role_ids.get("language_en", 0) or 0))
        edition_bedrock = guild.get_role(int(role_ids.get("edition_bedrock", 0) or 0))
        edition_java = guild.get_role(int(role_ids.get("edition_java", 0) or 0))
        device_mobile = guild.get_role(int(role_ids.get("device_mobile", 0) or 0))
        device_pc = guild.get_role(int(role_ids.get("device_pc", 0) or 0))
        device_console = guild.get_role(int(role_ids.get("device_console", 0) or 0))
        creator = guild.get_role(int(role_ids.get("creator", 0) or 0))
        needed_roles = [
            language_ar, language_en, edition_bedrock, edition_java,
            device_mobile, device_pc, device_console, creator,
        ]
        if any(role is None for role in needed_roles):
            raise RuntimeError("بعض رتب أسئلة Minecraft غير موجودة. أعد إعداد REX.")

        # Discord requires unique snowflake-style IDs when creating onboarding prompts/options.
        epoch_ms = int(time.time() * 1000) - 1420070400000
        snowflake_counter = 0

        def new_snowflake() -> str:
            nonlocal snowflake_counter
            snowflake_counter += 1
            return str((epoch_ms << 22) | ((guild.id & 0x3FF) << 12) | snowflake_counter)

        member_role_id = str(member_role.id)

        def option(title: str, description: str, emoji: str, extra_role=None) -> dict:
            selected_roles = [member_role_id]
            if extra_role is not None:
                selected_roles.append(str(extra_role.id))
            return {
                "id": new_snowflake(),
                "title": title,
                "description": description,
                "emoji_id": None,
                "emoji_name": emoji,
                "emoji_animated": False,
                "role_ids": selected_roles,
                "channel_ids": [],
            }

        rex_prompts = [
            {
                "id": new_snowflake(),
                "title": "وش اللغة اللي تفضلها؟",
                "options": [
                    option("العربية", "قنوات المجتمع باللغة العربية", "🗣️", language_ar),
                    option("English", "English community channels", "🌐", language_en),
                ],
                "single_select": True,
                "required": True,
                "in_onboarding": True,
                "type": 0,
            },
            {
                "id": new_snowflake(),
                "title": "أي نسخة Minecraft تلعب؟",
                "options": [
                    option("Bedrock", "الجوال والكونسول ونسخة Bedrock", "🧱", edition_bedrock),
                    option("Java", "نسخة Minecraft Java للكمبيوتر", "☕", edition_java),
                ],
                "single_select": True,
                "required": True,
                "in_onboarding": True,
                "type": 0,
            },
            {
                "id": new_snowflake(),
                "title": "على أي جهاز تلعب Minecraft؟",
                "options": [
                    option("جوال أو تابلت", "Android أو iPhone أو Tablet", "📱", device_mobile),
                    option("كمبيوتر", "Windows أو macOS أو Linux", "🖥️", device_pc),
                    option("كونسول", "PlayStation أو Xbox أو Switch", "🎮", device_console),
                ],
                "single_select": True,
                "required": True,
                "in_onboarding": True,
                "type": 0,
            },
            {
                "id": new_snowflake(),
                "title": "هل تصنع محتوى عن Minecraft؟",
                "options": [
                    option("نعم، أصنع محتوى", "أصور أو أبث أو أنشر مقاطع", "📸", creator),
                    option("لا، ألعب فقط", "أريد اللعب والمشاركة فقط", "🎮"),
                ],
                "single_select": True,
                "required": True,
                "in_onboarding": True,
                "type": 0,
            },
        ]

        onboarding_get_route = Route(
            "GET",
            "/guilds/{guild_id}/onboarding",
            guild_id=guild.id,
        )
        current_onboarding = await self.bot.http.request(onboarding_get_route)
        current_prompts = (
            current_onboarding.get("prompts", [])
            if isinstance(current_onboarding, dict)
            else []
        )
        old_rex_prompt_ids = {
            str(value)
            for value in config.get("native_onboarding_prompt_ids", [])
        }
        retained_prompts = []
        for prompt in current_prompts if isinstance(current_prompts, list) else []:
            if not isinstance(prompt, dict):
                continue
            if str(prompt.get("id", "")) in old_rex_prompt_ids:
                continue
            if str(prompt.get("title", "")).startswith("REX-MC:"):
                continue
            normalized_prompt = {
                "id": str(prompt.get("id", "")),
                "title": str(prompt.get("title", "")),
                "single_select": bool(prompt.get("single_select", True)),
                "required": bool(prompt.get("required", False)),
                "in_onboarding": bool(prompt.get("in_onboarding", True)),
                "type": int(prompt.get("type", 0) or 0),
                "options": [],
            }
            for old_option in prompt.get("options", []) or []:
                if not isinstance(old_option, dict):
                    continue
                emoji = old_option.get("emoji") or {}
                normalized_prompt["options"].append({
                    "id": str(old_option.get("id", "")),
                    "title": str(old_option.get("title", "")),
                    "description": old_option.get("description"),
                    "emoji_id": old_option.get("emoji_id", emoji.get("id")),
                    "emoji_name": old_option.get("emoji_name", emoji.get("name")),
                    "emoji_animated": bool(old_option.get("emoji_animated", emoji.get("animated", False))),
                    "channel_ids": [str(value) for value in old_option.get("channel_ids", [])],
                    "role_ids": [str(value) for value in old_option.get("role_ids", [])],
                })
            retained_prompts.append(normalized_prompt)
        if len(retained_prompts) + len(rex_prompts) > 5:
            raise RuntimeError(
                "يوجد في إعدادات Discord أكثر من سؤال محفوظ. لا أريد حذف أسئلتك القديمة؛ "
                "احذف أو انقل سؤالًا من إعدادات Onboarding ثم أعد تشغيل الأمر. الحد الأقصى 5 أسئلة."
            )

        # Keep the real REX question labels user-friendly while storing their IDs for safe updates.
        payload = {
            "prompts": retained_prompts + rex_prompts,
            "default_channel_ids": default_channel_ids,
            "enabled": True,
            "mode": 0,
        }
        onboarding_put_route = Route(
            "PUT",
            "/guilds/{guild_id}/onboarding",
            guild_id=guild.id,
        )
        await self.bot.http.request(
            onboarding_put_route,
            json=payload,
            reason="REX إعداد أسئلة انضمام Minecraft الأصلية",
        )

        config["join_questions_enabled"] = True
        config["native_onboarding_enabled"] = True
        config["native_onboarding_prompt_ids"] = [
            prompt["id"] for prompt in rex_prompts
        ]
        config["native_onboarding_default_channel_ids"] = [
            channel.id for channel in default_channels
        ]
        config["welcome_channel_id"] = welcome_channel.id
        await self.bot.db.set_setting(guild.id, "rex_setup_config", config)
        await self._ensure_welcome_panel(guild, config)

        return (
            "✅ تم تفعيل أسئلة الانضمام الأصلية في Discord.\n"
            "ستظهر للعضو ضمن شاشة الانضمام قبل دخوله لقنوات السيرفر، ولن يحتاج إلى الضغط على زر في رسالة الترحيب.\n"
            "الأسئلة: اللغة • Java أو Bedrock • الجهاز • صناعة المحتوى.\n"
            "أُعدّت 7 قنوات افتراضية، منها 5 قنوات عامة تسمح للأعضاء بالكتابة، حتى تستوفي متطلبات Discord."
        )

    @app_commands.command(
        name="minecraft-setup",
        description="إنشاء أقسام وقنوات مجتمع ماينكرافت في هذا السيرفر",
    )
    @app_commands.guild_only()
    async def minecraft_setup_command(self, interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message("هذا الأمر يعمل داخل السيرفر فقط.", ephemeral=True)
            return
        if interaction.user.id != guild.owner_id:
            await interaction.response.send_message(
                "تجهيز مجتمع Minecraft متاح لمالك السيرفر الأصلي فقط.", ephemeral=True
            )
            return
        if guild.me is None or not guild.me.guild_permissions.manage_channels:
            await interaction.response.send_message(
                "امنح البوت صلاحية Manage Channels ثم أعد المحاولة.", ephemeral=True
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            result = await self.setup_minecraft_hub(guild)
            await interaction.followup.send(result, ephemeral=True)
        except (discord.Forbidden, discord.HTTPException, PermissionError) as exc:
            self.bot.logger.exception("Minecraft hub setup failed in guild %s", guild.id)
            await interaction.followup.send(
                f"تعذر تجهيز مجتمع ماينكرافت: {str(exc)[:350]}", ephemeral=True
            )
    @app_commands.command(
        name="minecraft-post",
        description="نشر إعلان منظم لسيرفر Minecraft في روم البوستات",
    )
    @app_commands.guild_only()
    @app_commands.choices(
        platform=[
            app_commands.Choice(name="Java", value="Java"),
            app_commands.Choice(name="Bedrock", value="Bedrock"),
            app_commands.Choice(name="Java + Bedrock", value="Java + Bedrock"),
        ]
    )
    @app_commands.describe(
        server_name="اسم سيرفر Minecraft",
        address="عنوان IP أو الدومين والمنفذ",
        version="إصدار Minecraft",
        platform="نوع السيرفر",
        description="وصف السيرفر وما يميّزه",
        link="رابط الموقع أو Discord اختياري",
    )
    async def minecraft_post_command(
        self,
        interaction: discord.Interaction,
        server_name: str,
        address: str,
        version: str,
        platform: app_commands.Choice[str],
        description: str,
        link: str | None = None,
    ):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                "هذا الأمر يعمل داخل السيرفر فقط.", ephemeral=True
            )
            return
        config = await self.bot.db.get_setting(
            guild.id, "minecraft_hub_config", {}
        )
        if not isinstance(config, dict) or not config.get("enabled"):
            await interaction.response.send_message(
                "جهّز قنوات ماينكرافت أولاً باستخدام /minecraft-setup.",
                ephemeral=True,
            )
            return
        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        publisher_role_id = int(config.get("publisher_role_id", 0) or 0)
        is_approved_publisher = bool(
            member and any(role.id == publisher_role_id for role in member.roles)
        )
        if member is None or not (
            member.id == guild.owner_id
            or member.guild_permissions.administrator
            or member.guild_permissions.manage_guild
            or is_approved_publisher
        ):
            await interaction.response.send_message(
                "نشر إعلان السيرفر محجوز للمالك والإدارة والناشرين المعتمدين فقط.",
                ephemeral=True,
            )
            return
        channel = guild.get_channel(
            int(config.get("server_posts_channel_id", 0) or 0)
        )
        if not isinstance(channel, discord.TextChannel):
            await interaction.response.send_message(
                "روم بوست السيرفرات غير موجود. أعد تشغيل /minecraft-setup.",
                ephemeral=True,
            )
            return

        now = time.monotonic()
        last_post = self._minecraft_post_cooldowns.get(interaction.user.id, 0.0)
        if now - last_post < 600:
            remaining = int(600 - (now - last_post))
            await interaction.response.send_message(
                f"تقدر تنشر إعلانًا جديدًا بعد {remaining // 60} دقيقة تقريبًا.",
                ephemeral=True,
            )
            return
        clean_name = discord.utils.escape_mentions(server_name.strip()[:80])
        clean_address = discord.utils.escape_mentions(address.strip()[:120])
        clean_description = discord.utils.escape_mentions(description.strip()[:900])
        if not clean_name or not clean_address or not clean_description:
            await interaction.response.send_message(
                "اكتب اسم السيرفر والعنوان والوصف بشكل صحيح.",
                ephemeral=True,
            )
            return
        if link and len(link) > 300:
            await interaction.response.send_message(
                "الرابط طويل جدًا.", ephemeral=True
            )
            return

        embed = discord.Embed(
            title=f"🟩 {clean_name}",
            description=clean_description,
            colour=discord.Colour(0x3BA55D),
        )
        embed.add_field(name="عنوان السيرفر", value=f"IP: {clean_address}", inline=False)
        embed.add_field(name="الإصدار", value=version.strip()[:32], inline=True)
        embed.add_field(name="المنصة", value=platform.value, inline=True)
        embed.add_field(name="صاحب الإعلان", value=interaction.user.mention, inline=False)
        if link:
            safe_link = link.strip()
            if safe_link.startswith(("https://", "http://")):
                embed.add_field(name="رابط إضافي", value=safe_link[:300], inline=False)
            else:
                await interaction.response.send_message(
                    "الرابط الإضافي لازم يبدأ بـ https:// أو http://.",
                    ephemeral=True,
                )
                return
        embed.set_footer(text="ادعم السيرفر بتفاعل 👍 أو 🔥 • عقار الرياض")
        await interaction.response.defer(ephemeral=True, thinking=True)
        post = await channel.send(
            embed=embed,
            allowed_mentions=discord.AllowedMentions.none(),
        )
        try:
            await post.add_reaction("👍")
            await post.add_reaction("🔥")
        except discord.HTTPException:
            self.bot.logger.exception("Could not add support reactions to Minecraft server post")
        self._minecraft_post_cooldowns[interaction.user.id] = now
        await interaction.followup.send(
            f"✅ تم نشر إعلان {clean_name} في {channel.mention}.\n{post.jump_url}",
            ephemeral=True,
        )


    @app_commands.command(
        name="minecraft-poster",
        description="السماح لعضو بنشر إعلانات السيرفر أو سحب صلاحية النشر",
    )
    @app_commands.guild_only()
    @app_commands.choices(
        action=[
            app_commands.Choice(name="السماح بالنشر", value="allow"),
            app_commands.Choice(name="إلغاء صلاحية النشر", value="remove"),
        ]
    )
    @app_commands.describe(
        member="العضو الذي تريد تعديل صلاحية نشر الإعلانات له",
        action="السماح بالنشر أو إلغاء الصلاحية",
    )
    async def minecraft_poster_command(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        action: app_commands.Choice[str],
    ):
        guild = interaction.guild
        actor = interaction.user if isinstance(interaction.user, discord.Member) else None
        if guild is None or actor is None or not (
            actor.id == guild.owner_id
            or actor.guild_permissions.administrator
            or actor.guild_permissions.manage_guild
        ):
            await interaction.response.send_message(
                "إدارة صلاحيات النشر متاحة لمالك السيرفر والإدارة فقط.",
                ephemeral=True,
            )
            return
        config = await self.bot.db.get_setting(
            guild.id, "minecraft_hub_config", {}
        )
        if not isinstance(config, dict) or not config.get("enabled"):
            await interaction.response.send_message(
                "جهّز مجتمع ماينكرافت أولاً باستخدام /minecraft-setup.",
                ephemeral=True,
            )
            return
        role = guild.get_role(int(config.get("publisher_role_id", 0) or 0))
        if role is None:
            await interaction.response.send_message(
                "رتبة ناشر-معتمد غير موجودة. أعد تشغيل /minecraft-setup.",
                ephemeral=True,
            )
            return
        if member.id == guild.owner_id or member.bot:
            await interaction.response.send_message(
                "لا يمكن تعديل صلاحية المالك أو حسابات البوتات بهذا الأمر.",
                ephemeral=True,
            )
            return
        try:
            if action.value == "allow":
                await member.add_roles(
                    role, reason=f"Approved by {actor} for Minecraft server posts"
                )
                text = f"✅ تم منح {member.mention} صلاحية نشر إعلانات السيرفر."
            else:
                await member.remove_roles(
                    role, reason=f"Revoked by {actor} for Minecraft server posts"
                )
                text = f"✅ تم سحب صلاحية نشر الإعلانات من {member.mention}."
            await interaction.response.send_message(
                text, allowed_mentions=discord.AllowedMentions.none(), ephemeral=True
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "لا أستطيع تعديل الرتبة. ارفع رتبة البوت فوق رتبة ناشر-معتمد وفعّل Manage Roles.",
                ephemeral=True,
            )
        except discord.HTTPException:
            self.bot.logger.exception(
                "Minecraft publisher role update failed in guild %s", guild.id
            )
            await interaction.response.send_message(
                "تعذر تعديل صلاحية النشر بسبب خطأ من Discord.",
                ephemeral=True,
            )

    @app_commands.command(
        name="delete_channels",
        description="اختر قنوات محددة من السيرفر واحذفها بعد التأكيد",
    )
    @app_commands.guild_only()
    async def delete_channels_command(self, interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None or interaction.user.id != guild.owner_id:
            await interaction.response.send_message(
                "حذف القنوات بهذا الأمر متاح لمالك السيرفر الأصلي فقط.",
                ephemeral=True,
            )
            return
        if guild.me is None or not guild.me.guild_permissions.manage_channels:
            await interaction.response.send_message(
                "امنح البوت صلاحية Manage Channels ثم أعد المحاولة.",
                ephemeral=True,
            )
            return

        channels = [
            channel
            for channel in guild.channels
            if not isinstance(channel, discord.CategoryChannel)
        ]
        channels.sort(
            key=lambda channel: (
                getattr(getattr(channel, "category", None), "position", -1),
                channel.position,
                channel.id,
            )
        )
        if not channels:
            await interaction.response.send_message(
                "لا توجد قنوات قابلة للاختيار في هذا السيرفر.",
                ephemeral=True,
            )
            return

        view = DeleteChannelsPickerView(guild, interaction.user.id, channels)
        await interaction.response.send_message(
            content=view.render_text(),
            view=view,
            ephemeral=True,
        )

    @app_commands.command(
        name="onboarding_minecraft",
        description="تفعيل أسئلة Minecraft في شاشة الانضمام الأصلية في Discord",
    )
    @app_commands.guild_only()
    async def onboarding_minecraft_command(
        self,
        interaction: discord.Interaction,
    ):
        guild = interaction.guild
        if guild is None or interaction.user.id != guild.owner_id:
            await interaction.response.send_message(
                "إعداد أسئلة Minecraft الأصلية متاح لمالك السيرفر فقط.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            result = await self.configure_minecraft_native_onboarding(guild)
            await interaction.followup.send(result, ephemeral=True)
        except RuntimeError as exc:
            await interaction.followup.send(str(exc), ephemeral=True)
        except discord.Forbidden as exc:
            await interaction.followup.send(
                "رفض Discord إعداد Onboarding. تأكد من تفعيل Community ومنح البوت Manage Server وManage Roles وManage Channels.\n"
                + str(exc)[:180],
                ephemeral=True,
            )
        except discord.HTTPException as exc:
            self.bot.logger.exception(
                "Native Minecraft onboarding command failed in guild %s", guild.id
            )
            await interaction.followup.send(
                f"تعذر تفعيل أسئلة الانضمام في Discord: {str(exc)[:260]}",
                ephemeral=True,
            )
        except Exception as exc:
            self.bot.logger.exception(
                "Unexpected native Minecraft onboarding failure in guild %s", guild.id
            )
            await interaction.followup.send(
                f"حدث خطأ أثناء إعداد أسئلة Minecraft: {str(exc)[:220]}",
                ephemeral=True,
            )

    @app_commands.command(name="setup_rex", description="تجهيز سيرفر مجتمع Minecraft باسم REX بالكامل")
    @app_commands.guild_only()
    async def setup_rex_command(self, interaction: discord.Interaction):
        if interaction.guild is None or interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message(
                "أمر إنشاء REX متاح لمالك السيرفر الأصلي فقط.",
                ephemeral=True,
            )
            return
        await self._respond_stay_breaks_preview(interaction)

    @app_commands.command(name="stay_breaks", description="اسم بديل لتجهيز سيرفر REX Minecraft")
    @app_commands.guild_only()
    async def stay_breaks_command(self, interaction: discord.Interaction):
        if interaction.guild is None or interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message(
                "أمر إنشاء Stay Breaks متاح لمالك السيرفر الأصلي فقط.",
                ephemeral=True,
            )
            return
        await self._respond_stay_breaks_preview(interaction)

    @app_commands.command(
        name="welcome_image",
        description="ارفع خلفية ماينكرافت للترحيب؛ سيظهر المنشن ورقم العضو في نص الرسالة",
    )
    @app_commands.guild_only()
    @app_commands.describe(
        image="ارفع GIF متحركًا أو WEBP أو PNG أو JPG كخلفية فقط",
        server_name="اسم السيرفر الذي سيظهر على بطاقة الترحيب",
        message="النص الذي يظهر خارج الصورة. استخدم {name} و{server} و{mention} و{number}",
    )
    async def welcome_image_command(
        self,
        interaction: discord.Interaction,
        image: discord.Attachment,
        server_name: str | None = None,
        message: str = "نورت {server}!",
    ):
        guild = interaction.guild
        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        if guild is None or member is None or not (
            member.id == guild.owner_id
            or member.guild_permissions.administrator
            or member.guild_permissions.manage_guild
        ):
            await interaction.response.send_message(
                "الأمر مخصص لمالك السيرفر أو الإدارة التي تملك صلاحية إدارة السيرفر.",
                ephemeral=True,
            )
            return

        extension = Path(image.filename or "").suffix.lower()
        allowed_extensions = {".gif", ".webp", ".png", ".jpg", ".jpeg"}
        if extension not in allowed_extensions:
            await interaction.response.send_message(
                "ارفع صورة بصيغة GIF أو WEBP أو PNG أو JPG.",
                ephemeral=True,
            )
            return
        if image.size > 8 * 1024 * 1024:
            await interaction.response.send_message(
                "حجم الملف أكبر من 8 ميجابايت.",
                ephemeral=True,
            )
            return

        display_name = (server_name or guild.name).strip()[:40]
        if not display_name:
            display_name = guild.name[:40]
        welcome_message = str(message).strip()[:110] or "نورت {server}!"
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            raw = await image.read()
            if not raw or len(raw) > 8 * 1024 * 1024:
                raise ValueError("حجم الملف غير صالح.")

            with Image.open(io.BytesIO(raw)) as uploaded:
                image_format = str(uploaded.format or "").upper()
                dimensions = uploaded.size
                frame_count = int(getattr(uploaded, "n_frames", 1) or 1)
                if image_format not in {"GIF", "WEBP", "PNG", "JPEG"}:
                    raise ValueError("صيغة الملف غير مدعومة.")
                if dimensions[0] > 4096 or dimensions[1] > 4096:
                    raise ValueError("أبعاد الصورة أكبر من الحد المسموح (4096×4096).")
                if frame_count > 300:
                    raise ValueError("الصورة المتحركة تحتوي على إطارات كثيرة جدًا.")
                uploaded.verify()

            with Image.open(io.BytesIO(raw)) as check:
                check.seek(0)
                check.convert("RGBA").load()

            directory = Path("/data/welcome-backgrounds")
            await asyncio.to_thread(directory.mkdir, parents=True, exist_ok=True)
            target = directory / f"{guild.id}{extension}"
            for old_extension in allowed_extensions - {extension}:
                old_target = directory / f"{guild.id}{old_extension}"
                try:
                    if old_target.exists():
                        await asyncio.to_thread(old_target.unlink)
                except OSError:
                    self.bot.logger.warning(
                        "Could not remove an old welcome background for guild %s",
                        guild.id,
                    )
            await asyncio.to_thread(target.write_bytes, raw)

            config = await self.bot.db.get_setting(guild.id, "rex_setup_config", {})
            if not isinstance(config, dict):
                config = {}
            config.setdefault("join_questions_enabled", False)
            config["custom_welcome_message"] = welcome_message
            config["custom_welcome_title"] = "🎉 أهلاً بك في {server}!"
            config["custom_welcome_server_name"] = display_name
            config["custom_welcome_image_enabled"] = True
            config["custom_welcome_background_extension"] = extension
            if isinstance(interaction.channel, discord.TextChannel):
                config["welcome_channel_id"] = interaction.channel.id
            await self.bot.db.set_setting(guild.id, "rex_setup_config", config)

            preview_filename = f"welcome-preview{extension}"
            preview = discord.File(io.BytesIO(raw), filename=preview_filename)
            embed = discord.Embed(
                title="✅ تم حفظ إعداد الترحيب",
                description=(
                    f"الخلفية: **{'متحركة' if frame_count > 1 else 'ثابتة'}** ({frame_count} إطار).\n"
                    "ستظهر الصورة وحدها دون كتابة أو صورة عضو عليها. "
                    "سيظهر منشن العضو ورقمه في نص رسالة الترحيب خارج الصورة."
                ),
                colour=discord.Colour(0x7652D6),
            )
            embed.set_image(url=f"attachment://{preview_filename}")
            await interaction.followup.send(
                embed=embed, file=preview, ephemeral=True
            )
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            await interaction.followup.send(
                f"الصورة غير صالحة أو تعذر حفظها: {str(exc)[:250]}",
                ephemeral=True,
            )
        except Exception as exc:
            self.bot.logger.exception(
                "Could not save custom welcome image for guild %s", guild.id
            )
            await interaction.followup.send(
                f"تعذر حفظ صورة الترحيب: {str(exc)[:250]}",
                ephemeral=True,
            )


async def setup(bot):
    await bot.add_cog(GameCommunityCog(bot))

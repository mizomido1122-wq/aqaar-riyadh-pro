FROM python:3.12-slim AS unpack
WORKDIR /tmp/unpack
COPY payload /tmp/payload
RUN cat /tmp/payload/part-*.b64 | base64 -d > /tmp/bot.tar.gz \
    && mkdir -p /app \
    && tar -xzf /tmp/bot.tar.gz -C /app

FROM brainicism/bgutil-ytdlp-pot-provider:2.0.2-deno AS potprovider

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    DATABASE_PATH=/data/aqaar.sqlite3 \
    DENO_NO_PROMPT=1 \
    DENO_NO_UPDATE_CHECK=1 \
    DENO_DIR=/opt/bgutil-ytdlp-pot-provider/server/.cache/deno \
    PATH="/usr/local/bin:${PATH}"
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core ffmpeg libopus0 libffi-dev ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=potprovider /usr/bin/deno /usr/local/bin/deno
COPY --from=potprovider /app /opt/bgutil-ytdlp-pot-provider/server
COPY --from=unpack /app/ /app/
COPY legacy-idle-server.py /app/legacy-idle-server.py
COPY aqaar/onboarding.py /app/aqaar/onboarding.py
COPY aqaar/cogs/onboarding.py /app/aqaar/cogs/onboarding.py
COPY aqaar/cogs/onboarding_native.py /app/aqaar/cogs/onboarding.py
COPY aqaar/cogs/game_community.py /app/aqaar/cogs/game_community.py
COPY aqaar/cogs/rex-server-icon.jpg.b64 /app/aqaar/cogs/rex-server-icon.jpg.b64
COPY aqaar/cogs/rex-bot-avatar.jpg.b64 /app/aqaar/cogs/rex-bot-avatar.jpg.b64
COPY patches/admin_mention_reply.py /tmp/admin_mention_reply.py
COPY patches/ai_room_chat.py /tmp/ai_room_chat.py
COPY patches/register_onboarding.py /tmp/register_onboarding.py
COPY patches/native_onboarding_help.py /tmp/native_onboarding_help.py
COPY patches/sync_guild_commands.py /tmp/sync_guild_commands.py
COPY patches/publish_ai_game_commands.py /tmp/publish_ai_game_commands.py
COPY patches/register_game_community.py /tmp/register_game_community.py
COPY patches/topcraft_server_experience.py /tmp/topcraft_server_experience.py
COPY patches/topcraft_channel_systems.py /tmp/topcraft_channel_systems.py
COPY patches/topcraft_font_command.py /tmp/topcraft_font_command.py
COPY patches/rex_dashboard_features.py /tmp/rex_dashboard_features.py
COPY patches/rex_expansion.py /tmp/rex_expansion.py
COPY patches/rex_controls.py /tmp/rex_controls.py
COPY patches/rex_quran.py /tmp/rex_quran.py
COPY patches/rex_profile_adhkar.py /tmp/rex_profile_adhkar.py
COPY patches/rex_ticket_experience.py /tmp/rex_ticket_experience.py
COPY patches/rex_ticket_panel_autocreate.py /tmp/rex_ticket_panel_autocreate.py
COPY patches/ticket_views.py /tmp/ticket_views.py
COPY patches/server_builder_bundle.py /tmp/server_builder_bundle.py
COPY patches/owner_only_server_build.py /tmp/owner_only_server_build.py
COPY patches/register_ai_room.py /tmp/register_ai_room.py
RUN python /tmp/admin_mention_reply.py && python /tmp/ai_room_chat.py && python /tmp/register_onboarding.py && python /tmp/native_onboarding_help.py && python /tmp/sync_guild_commands.py && python /tmp/publish_ai_game_commands.py && python /tmp/register_game_community.py && python /tmp/ticket_views.py && python /tmp/server_builder_bundle.py && python /tmp/owner_only_server_build.py && python /tmp/register_ai_room.py && python /tmp/topcraft_server_experience.py && python /tmp/topcraft_channel_systems.py && python /tmp/topcraft_font_command.py && python /tmp/rex_dashboard_features.py && python /tmp/rex_expansion.py && python /tmp/rex_controls.py && python /tmp/rex_quran.py && python /tmp/rex_profile_adhkar.py && python /tmp/rex_ticket_experience.py && python /tmp/rex_ticket_panel_autocreate.py
RUN pip install --no-cache-dir --upgrade --pre -r requirements.txt "discord.py[voice]>=2.7.1" "PyNaCl>=1.5.0,<1.6" "davey>=0.1.7,<0.2" "mcstatus>=15.0.2,<16" "yt-dlp[default]" "bgutil-ytdlp-pot-provider==2.0.2" "arabic-reshaper>=3.0.0" "python-bidi>=0.6.6" \
    && deno --version \
    && python -m yt_dlp --version \
    && test -f /opt/bgutil-ytdlp-pot-provider/server/src/generate_once.ts
EXPOSE 8080
CMD ["python", "main.py"]

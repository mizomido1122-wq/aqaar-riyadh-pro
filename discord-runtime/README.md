# Aqaar Riyadh Discord Runtime

A persistent Discord Gateway companion for the existing Aqaar Riyadh application.

## Required environment
- `DISCORD_BOT_TOKEN` (secret)
- `BOT_RUNTIME_SECRET` (random secret, minimum 32 characters)
- `PORT` (Railway provides this)
- Mount a persistent Railway volume at `/data`.

Optional:
- `ALLOWED_ORIGINS`: comma-separated dashboard origins.

## Discord Developer Portal
Enable these privileged Gateway intents:
- Server Members Intent (join/welcome events)
- Message Content Intent (text commands and mention detection)

Grant the bot View Channels, Send Messages, Read Message History, Embed Links and Attach Files.

## Text setup commands
Only members with Manage Server can change settings:
- `!مساعدة-عقار`
- `!ترحيب #channel [welcome text]` (attach a background image to the same message)
- `!صورة-ترحيب` (attach a new image)
- `!تشغيل-الترحيب` / `!تعطيل-الترحيب`
- `!دعم-إدارة @role`
- `!مهلة-الدعم 45` (10-600 seconds)
- `!رد-الدعم <text>`
- `!تشغيل-الدعم` / `!تعطيل-الدعم`

After a configured staff role is mentioned, the bot waits the configured delay. If no human staff member replies in that channel, it sends the configured fallback response.

## Protected HTTP API
Send `Authorization: Bearer BOT_RUNTIME_SECRET`.
- `GET /health`
- `GET /api/bot/guilds`
- `GET /api/guilds/:guildId/config`
- `PATCH /api/guilds/:guildId/config`
- `POST /api/guilds/:guildId/welcome-image` (multipart field `image`)
- `DELETE /api/guilds/:guildId/welcome-image`

Config and uploaded welcome images are saved in `/data` and survive redeploys when the volume is mounted.

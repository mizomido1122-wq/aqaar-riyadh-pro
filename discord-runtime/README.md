# Aqaar Riyadh Discord Runtime

Standalone Discord Gateway service for the Aqaar Riyadh Discord Manager.

## Railway

- Set the Railway root directory to `/discord-runtime`.
- Use the Dockerfile at `/Dockerfile`.
- Keep `DISCORD_BOT_TOKEN` and `BOT_RUNTIME_SECRET` in Railway Variables only.
- Keep `DATA_DIR=/data` and mount the persistent volume at `/data`.
- Enable Server Members Intent and Message Content Intent in Discord Developer Portal.
- The service exposes `GET /health` and listens on Railway's `PORT`.

Never commit bot tokens or runtime secrets to GitHub.

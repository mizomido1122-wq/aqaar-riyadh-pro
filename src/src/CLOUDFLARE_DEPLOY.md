# Cloudflare Pages deployment

This repository is prepared for a transitional Cloudflare Pages deployment.

## Cloudflare Pages settings

- Git repository: \`mizomido1122-wq/aqaar-riyadh-pro\`
- Production branch: \`main\`
- Root directory: \`src/src\`
- Framework preset: \`None\`
- Build command: \`exit 0\`
- Build output directory: \`.\`

## What this migration does

- Serves the existing HTML, CSS, and local assets from Cloudflare Pages.
- Uses Pages Functions to forward the existing API paths to their current Vercel API origins.
- Forwards request methods, query strings, request bodies, cookies, authorization headers, and response status/headers.
- Keeps static page and asset requests outside the Functions invocation routes where possible.

## Important limitation

This is a front-end and routing migration, not a complete backend migration. The API handlers and questionnaire storage still run on the existing Vercel deployments and Vercel Blob. Those Vercel services must remain available until their handlers and storage are migrated to Cloudflare Workers/R2 or another backend and tested.

Do not delete the Vercel projects yet. Authentication, image generation, bot management, Discord interactions, and any OAuth callback flows need end-to-end testing on the new Pages domain before changing Discord's interaction URL or OAuth redirect settings.

No secrets are required in the Pages build settings for this proxy setup. Keep all existing API secrets in the backend environment; never commit them to this repository.

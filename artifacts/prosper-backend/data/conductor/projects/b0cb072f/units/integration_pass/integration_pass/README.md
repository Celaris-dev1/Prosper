# Integration Pass for Coin Dash Run

## Setup

1. Ensure Node.js (>=14) and npm are installed.
2. Run `npm install` to get dependencies.
3. Configure environment variables in `.env` (see below).

## Environment Variables (.env)

- `PRODUCTION_MODE=false` for development mode
- `ASSET_BASE_URL=./assets` for local asset serving

## Deploy Guide

1. Build with `npm run build`.
2. Deploy the `dist` folder to your web server.
# Celaris backend scaffold (skill)

A single-process game backend for medium and large builds that need accounts, persistence,
an economy or multiplayer. It is engine-neutral: the client (Godot, three.js, Roblox via HttpService)
talks HTTP + JSON and one WebSocket. The patterns come from Celaris, slimmed from ~45 services and
two databases to one Node process and one SQLite file.

## Modules
| Module | Endpoints / messages | Notes |
|---|---|---|
| accounts | `POST /api/auth/register`, `/login`, `GET /api/me` | scrypt passwords, HS256 JWT, starter wallet + items |
| wallet + inventory | in `/api/me` | credits and item counts are never negative (CHECK + transactions) |
| market | `GET/POST /api/market/orders`, `/mine`, `/:id/cancel`, `/stats`, `/history` | limit orders with escrow, price-time matching, prints at the resting price, no self-trade |
| leaderboards | `POST/GET /api/leaderboard/:board` | personal best only, server-side cap |
| guilds (nations) | `GET/POST /api/guilds`, `/:id/join`, `/leave` | one guild per player, ownership passes on |
| chat | ws `chat` | rate limited, logged |
| rooms | ws `join_room`, `input`, `state`, `presence` | 20 Hz server-authoritative positions; clients send intent only |

## Rules a game built on it must follow
1. **The route table is the contract.** `src/routes.js` declares every endpoint once (body fields, query,
   response). Handlers, validation and `schema/api.json` all come from it. Add an endpoint there, run
   `npm run schema`, and the contract test fails until the checked-in schema matches.
2. **Server decides, client asks.** No endpoint accepts a balance, position, score above the cap or item
   count from the client. Gameplay changes go through an endpoint or ws message the server validates.
3. **Auth over the wire:** `Authorization: Bearer <token>` for HTTP; the first ws message is
   `{type:"auth", data:{token}}`. Never put a token in a URL.
4. **No fallback secrets.** `JWT_SECRET` from the environment, or a random one per process.
5. **Same origin in production.** Serve the web export with `STATIC_DIR` so the page, `/api` and `/ws`
   share an origin (no CORS, no mixed content). Clients derive the base URL from `window.location` on
   the web and fall back to `http://localhost:3000` in the editor.
6. **Extend, do not fork.** New game data goes in new tables and new routes; keep the auth, wallet and
   market modules as they are.

## Not to copy from the original Celaris
Hard-coded `localhost:<port>` for each service, a fallback JWT secret, per-service ports, the token in
the websocket URL, a Godot 3-style request pool that frees its slot before the response, and
`json.parse().error` (not a Godot 4 API).

## Run and test
```
cd backend && npm install && npm test      # 9 tests: accounts, validation, market, boards, guilds, schema, chat, rooms
PORT=3000 JWT_SECRET=... DB_PATH=game.db STATIC_DIR=../web node src/server.js
```
Needs Node >= 22.5 (built-in `node:sqlite`); dependencies are `express` and `ws` only.

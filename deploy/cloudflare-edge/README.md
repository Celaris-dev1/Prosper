# prosper-edge

Tiny Cloudflare Worker in front of the licensing server that runs on the instabox machine.

- proxies `prosper.qzz.io/*` to `BOX_URL`
- cron every 15 min pings `BOX_URL/health` so the machine does not pause for idleness

Deploy: Workers & Pages > Create > Import a repository > Prosper, root directory `deploy/cloudflare-edge`, deploy command `npx wrangler deploy`.
Then Settings > Variables: add plain variable `BOX_URL` = `https://3000-agqunfym4yblbittspn6upofqa.instabox.tech`.
The `routes` entry in `wrangler.jsonc` attaches `prosper.qzz.io`; if `qzz.io` is not the zone name in your account, change `zone_name` (or add the custom domain in the dashboard and delete `routes`).

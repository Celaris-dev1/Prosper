# Setting up the owner server

One Ubuntu 24.04 server runs the licence service: PIN activation, the buy page (`/buy`), card payments (Paystack), bank-transfer payments
(Grey) and customer downloads. A second server, or the same one, compiles releases. `scripts/server/` holds the scripts.

## 1. Point the domain
In Cloudflare DNS for `prosper.qzz.io` add `A` (IPv4) and/or `AAAA` (IPv6) pointing at the server, with the orange cloud ON (proxied).
Cloudflare then serves customers on IPv4 and IPv6 even when the server only has IPv6. In Cloudflare SSL/TLS set the mode to **Full (strict)**.

## 2. Run the bootstrap on the server (web console or SSH, as root)
Save `scripts/server/bootstrap.sh` on the server and run `ROLE=licence bash bootstrap.sh` (ROLE is `licence`, `builder` or `both`).
It (a) makes GitHub reachable from an IPv6-only server through public NAT64 DNS, (b) makes a read-only deploy key and shows it so you can add it
at GitHub, Settings, Deploy keys of the Prosper repository, (c) clones the code, (d) runs `setup.sh`.

`setup.sh` installs Python, the web server (Caddy: automatic HTTPS), the firewall and the service, makes the signing key and the template key if
they do not exist, and asks for the settings (Gmail address and app password, Paystack key, naira rate, Grey details). Enter keeps what is already set.
It is safe to run again.

## 3. After the first run
- **Licence key.** If it printed a new public key, it must replace `core/license_public_key.pem` in the repository before any release is built
  (the customer build trusts only that key). It is not secret.
- **Template key.** `/etc/prosper/keys/content_key.bin` is created once. Back it up off the server. Losing it means shipped templates can never be opened.
- Back up `/etc/prosper/keys` and `/var/lib/prosper` (PIN records, release ledger).
- Paystack dashboard: set the webhook URL to `https://prosper.qzz.io/payments/paystack/webhook`.
- Check: `curl https://prosper.qzz.io/health` and open `https://prosper.qzz.io/buy`.

## 4. Build and publish a release
On a server with the builder role: `prosper-build-release 0.1.0`. It builds the web interface, compiles, runs the smoke test and copies the zip
into `/var/lib/prosper/releases`, where `/download` finds it. A Windows or Mac build must be made on that system and copied into the same folder.

## Everyday
- `prosper-update` pulls the latest code and restarts the service.
- Logs: `journalctl -u prosper-licence -n 100`.
- Change a setting: run `setup.sh` again, or edit `/etc/prosper/prosper.env` and `systemctl restart prosper-licence`.

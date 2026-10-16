#!/usr/bin/env bash
# Prosper server setup for a box that already runs Caddy (run as root).
# Brings up the buy page + payments backend (port 8000) and the activation service (port 8100) as systemd services,
# and puts them behind Caddy. Safe to run again: it never overwrites the signing key, the env file, or existing Caddy blocks.
#
#   BUY_DOMAIN=prosper.qzz.io bash caddy_setup.sh                       (first run: stops and tells you what is missing)
#   BUY_DOMAIN=prosper.qzz.io ACTIVATION_DOMAIN=activation.example.com bash caddy_setup.sh
#
# Variables (all optional except where noted):
#   BUY_DOMAIN          site that serves /buy and /payments/*  (default prosper.qzz.io)
#   ACTIVATION_DOMAIN   site for the activation service; leave empty to keep it on 127.0.0.1 only
#   REPO                git URL (default https://github.com/Celaris-dev1/Prosper.git)
#   BRANCH              branch to deploy (default main)
#   GITHUB_TOKEN        only if the repo is private; used for the clone, never written to disk
#   PRIVATE_KEY_FILE    path to the EXISTING licence private key to install (the one whose public half is core/license_public_key.pem)
#   NEW_KEY=1           make a brand-new signing key. Every licence already sold stops verifying and every release must be rebuilt.
set -euo pipefail

BUY_DOMAIN="${BUY_DOMAIN:-prosper.qzz.io}"
ACTIVATION_DOMAIN="${ACTIVATION_DOMAIN:-}"
REPO="${REPO:-https://github.com/Celaris-dev1/Prosper.git}"
BRANCH="${BRANCH:-main}"
SRC=/opt/prosper-app
BE="$SRC/artifacts/prosper-backend"
VENV=/opt/prosper-venv
DATA=/var/lib/prosper
ENVF=/etc/prosper/prosper.env
KEYDIR=/etc/prosper-activation
KEY="$KEYDIR/private.pem"
CADDYFILE=/etc/caddy/Caddyfile

say() { printf '\n== %s\n' "$*"; }
die() { printf '\nSTOP: %s\n' "$*" >&2; exit 1; }
[ "$(id -u)" = 0 ] || die "run as root"
if [ -n "${GIT_PROXY:-}" ]; then   # e.g. GIT_PROXY=socks5h://127.0.0.1:40000 (Cloudflare WARP proxy mode) for a box that cannot reach github.com directly
  export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.proxy GIT_CONFIG_VALUE_0="$GIT_PROXY"
fi
command -v caddy >/dev/null || die "caddy is not installed on this box. This script is for boxes that already run Caddy (vps_setup.sh is the nginx version)."
[ -f "$CADDYFILE" ] || die "no $CADDYFILE: tell me where this box keeps its Caddy config"

say "packages"
export DEBIAN_FRONTEND=noninteractive
need=""
for pkg in git curl python3 python3-venv python3-pip build-essential cron; do dpkg -s "$pkg" >/dev/null 2>&1 || need="$need $pkg"; done
if [ -n "$need" ]; then apt-get update -y; apt-get install -y $need; else echo "already installed"; fi

id prosper >/dev/null 2>&1 || useradd --system --home "$DATA" --shell /usr/sbin/nologin prosper
mkdir -p "$DATA" /etc/prosper "$KEYDIR" /var/backups/prosper

say "code ($REPO, $BRANCH)"
URL="$REPO"
[ -n "${GITHUB_TOKEN:-}" ] && URL="${REPO/https:\/\//https://x-access-token:${GITHUB_TOKEN}@}"
if [ -d "$SRC/.git" ]; then
  git -C "$SRC" remote set-url origin "$URL"
  git -C "$SRC" fetch --depth 1 origin "$BRANCH"
  git -C "$SRC" checkout -q -B "$BRANCH" FETCH_HEAD
else
  git clone --depth 1 --branch "$BRANCH" "$URL" "$SRC"
fi
git -C "$SRC" remote set-url origin "$REPO"      # do not keep the token in .git/config
[ -f "$BE/main.py" ] || die "$BE/main.py not found: wrong REPO or BRANCH"

say "python packages (a few minutes the first time)"
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
REQSUM="$(sha256sum "$BE/requirements.txt" | cut -d' ' -f1)"
if [ "$(cat "$VENV/.req.sha256" 2>/dev/null)" = "$REQSUM" ]; then
  echo "already installed (requirements unchanged)"
else
  "$VENV/bin/pip" install --quiet -r "$BE/requirements.txt" && echo "$REQSUM" > "$VENV/.req.sha256"
fi

say "licence signing key"
PUB_REPO="$BE/core/license_public_key.pem"
if [ ! -f "$KEY" ]; then
  if [ -n "${PRIVATE_KEY_FILE:-}" ]; then
    [ -f "$PRIVATE_KEY_FILE" ] || die "PRIVATE_KEY_FILE=$PRIVATE_KEY_FILE does not exist"
    install -m 600 "$PRIVATE_KEY_FILE" "$KEY"
  elif [ "${NEW_KEY:-0}" = 1 ]; then
    "$VENV/bin/python" - "$KEY" "$KEYDIR/license_public_key.pem" <<'PY'
import sys
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
k = rsa.generate_private_key(public_exponent=65537, key_size=3072)
open(sys.argv[1], "wb").write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
open(sys.argv[2], "wb").write(k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
PY
    chmod 600 "$KEY"
    echo "NEW KEY MADE. Its public half is $KEYDIR/license_public_key.pem. It does NOT match the key inside the Prosper releases;"
    echo "copy it over core/license_public_key.pem in the repo and rebuild every release, or no customer can activate."
  else
    die "no signing key at $KEY. Put the EXISTING private key on this box and run again with PRIVATE_KEY_FILE=/path/private.pem.
     (NEW_KEY=1 makes a different key, which breaks every licence already sold and every release already built.)"
  fi
fi
chmod 600 "$KEY"; chown prosper "$KEY" "$DATA"
if [ -z "${NEW_KEY:-}" ] && [ -f "$PUB_REPO" ]; then
  "$VENV/bin/python" - "$KEY" "$PUB_REPO" <<'PY' || die "the private key at $KEY does not match core/license_public_key.pem in the repo. Customers' installs would reject its licences.
     Install the right private key, or rebuild the releases with this key's public half."
import sys
from cryptography.hazmat.primitives import serialization
k = serialization.load_pem_private_key(open(sys.argv[1], "rb").read(), None).public_key().public_numbers()
p = serialization.load_pem_public_key(open(sys.argv[2], "rb").read()).public_numbers()
sys.exit(0 if (k.n, k.e) == (p.n, p.e) else 1)
PY
  echo "key matches the public key in the releases"
fi

say "settings file $ENVF"
if [ ! -f "$ENVF" ]; then
  cat > "$ENVF" <<ENV
# Prosper server settings. Fill these in, then: systemctl restart prosper-backend prosper-activation
PROSPER_ENV=production
PROSPER_LICENSE_PRIVATE_KEY_PATH=$KEY
HOME=$DATA
XDG_DATA_HOME=$DATA
# PROSPER_SECRET_KEY=
# PROSPER_OWNER_EMAIL=
# Bank transfer (docs: Docs/OWNER-LICENSING.md)
# BANK_ACCOUNT_HOLDER=
# BANK_ACCOUNT_NUMBER=
# BANK_ROUTING=
# BANK_NAME=
# IMAP_USER=
# IMAP_PASSWORD=
# Paystack
# PAYSTACK_SECRET_KEY=
# Email for PINs: one of
# RESEND_API_KEY=
ENV
  chmod 600 "$ENVF"; chown root:prosper "$ENVF"; chmod 640 "$ENVF"
  echo "wrote a starter settings file. Add your bank / Paystack / email values to it."
else
  echo "kept your existing settings file"
fi

say "services"
cat > /etc/systemd/system/prosper-activation.service <<UNIT
[Unit]
Description=Prosper activation service
After=network-online.target
[Service]
User=prosper
EnvironmentFile=$ENVF
WorkingDirectory=$BE
ExecStart=$VENV/bin/python scripts/run_activation_server.py --host 127.0.0.1 --port 8100
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
UNIT
cat > /etc/systemd/system/prosper-backend.service <<UNIT
[Unit]
Description=Prosper backend (buy page, payments)
After=network-online.target
[Service]
User=prosper
EnvironmentFile=$ENVF
Environment=PORT=8000
WorkingDirectory=$BE
ExecStart=$VENV/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
UNIT
chown -R prosper "$DATA"
systemctl daemon-reload
systemctl enable prosper-activation prosper-backend >/dev/null
systemctl restart prosper-activation prosper-backend

say "Caddy ($CADDYFILE)"
cp -a "$CADDYFILE" "$CADDYFILE.bak.$(date +%s)"
addblock() {  # $1 domain, $2 port
  if grep -qE "^[[:space:]]*(https?://)?$1([[:space:],{]|\$)" "$CADDYFILE"; then
    echo "$1 is already in the Caddyfile: left as it is. Make sure it proxies to 127.0.0.1:$2."
  else
    printf '\n%s {\n\treverse_proxy 127.0.0.1:%s\n}\n' "$1" "$2" >> "$CADDYFILE"; echo "added $1 -> 127.0.0.1:$2"
  fi
}
addblock "$BUY_DOMAIN" 8000
[ -n "$ACTIVATION_DOMAIN" ] && addblock "$ACTIVATION_DOMAIN" 8100
caddy validate --config "$CADDYFILE" --adapter caddyfile || die "Caddy rejected the config; your old file is at $CADDYFILE.bak.*"
systemctl reload caddy

cat > /etc/cron.daily/prosper-backup <<'CRON'
#!/bin/sh
d=/var/backups/prosper
tar -czf "$d/$(date +%F).tgz" /var/lib/prosper /etc/prosper /etc/prosper-activation 2>/dev/null
find "$d" -name '*.tgz' -mtime +14 -delete
CRON
chmod 700 /etc/cron.daily/prosper-backup

say "checks"
sleep 6
for p in 8100:/health 8000:/health 8000:/buy; do
  printf '%s -> ' "127.0.0.1:${p%%:*}${p#*:}"; curl -s -o /dev/null -w '%{http_code}\n' "http://127.0.0.1:${p%%:*}${p#*:}" || true
done
printf 'https://%s/buy -> ' "$BUY_DOMAIN"; curl -s -o /dev/null -m 20 -w '%{http_code}\n' "https://$BUY_DOMAIN/buy" || true
echo
echo "If a check shows 000 or 5xx:  journalctl -u prosper-backend -n 40 --no-pager   (or prosper-activation)"
echo "Back up $KEY OFFLINE. Losing it means re-issuing every licence."

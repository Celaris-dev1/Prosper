#!/usr/bin/env bash
# Set up an owner server (Ubuntu 24.04) for Prosper. Run as root, from the repository copy at /opt/prosper/repo:
#
#   ROLE=licence bash setup.sh      the licence, payments and buy-page service behind HTTPS (default)
#   ROLE=builder bash setup.sh      the tools to compile a release
#   ROLE=both    bash setup.sh      both on one server
#
# Safe to run again: it keeps keys and settings that already exist, and asks again only for what you want to change (press Enter to keep).
# Secrets are typed into the prompts (or given as KEY=value on the command line), never kept in this file or in the repository.
# Any setting below can be given up front instead of asked, for example:  GMAIL_ADDRESS=me@gmail.com BANK_NAME=Lead bash setup.sh
set -euo pipefail

ROLE="${ROLE:-licence}"
DOMAIN="${DOMAIN:-prosper.qzz.io}"
BRANCH="${BRANCH:-claude/prosper-repo-review-hpn2d2}"
REPO_DIR=/opt/prosper/repo
BACKEND="$REPO_DIR/artifacts/prosper-backend"
VENV=/opt/prosper/venv
ETC=/etc/prosper
KEYS=$ETC/keys
ENVF=$ETC/prosper.env
DATA=/var/lib/prosper

say()  { printf '\n\033[1m== %s\033[0m\n' "$*"; }
die()  { printf '\033[31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }
[ "$(id -u)" = 0 ] || die "run as root"
case "$ROLE" in licence|builder|both) ;; *) die "ROLE must be licence, builder or both";; esac
[ -d "$BACKEND" ] || die "the code is not at $REPO_DIR (run the bootstrap first)"
. /etc/os-release; [ "${VERSION_ID:-}" = "24.04" ] || echo "warning: written for Ubuntu 24.04, this is ${PRETTY_NAME:-unknown}"
want_licence() { [ "$ROLE" = licence ] || [ "$ROLE" = both ]; }
want_builder() { [ "$ROLE" = builder ] || [ "$ROLE" = both ]; }

# ── packages ──────────────────────────────────────────────────────────────────────────────────────────────────
say "Packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-dev build-essential git curl ca-certificates ufw openssl >/dev/null
if want_licence; then apt-get install -y -qq caddy >/dev/null; fi
if want_builder; then
  command -v node >/dev/null && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 20 ] || {
    curl -fsSL https://deb.nodesource.com/setup_22.x | bash - >/dev/null; apt-get install -y -qq nodejs >/dev/null; }
  command -v pnpm >/dev/null || npm install -g pnpm >/dev/null 2>&1
fi

# ── user, folders ─────────────────────────────────────────────────────────────────────────────────────────────
say "User and folders"
id prosper >/dev/null 2>&1 || useradd --system --home-dir "$DATA" --shell /usr/sbin/nologin prosper
mkdir -p "$DATA"/{releases,donations} "$ETC" "$KEYS"
chown -R prosper:prosper "$DATA"; chmod 700 "$DATA"
chmod 755 "$ETC"; chown prosper:prosper "$KEYS"; chmod 700 "$KEYS"

# ── python ────────────────────────────────────────────────────────────────────────────────────────────────────
say "Python environment"
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip >/dev/null
if want_licence; then
  "$VENV/bin/pip" install -q fastapi 'uvicorn[standard]' pydantic httpx pyjwt cryptography python-multipart
fi
if want_builder; then
  "$VENV/bin/pip" install -q -r "$BACKEND/requirements.txt" cython setuptools wheel
fi

# ── keys (licence role) ───────────────────────────────────────────────────────────────────────────────────────
if want_licence; then
  say "Keys"
  if [ ! -f "$KEYS/license_private.pem" ]; then
    (cd "$BACKEND/scripts" && "$VENV/bin/python" license_tool.py keygen --private "$KEYS/license_private.pem" --public "$KEYS/license_public.pem")
    NEW_LICENCE_KEY=1
  fi
  if [ ! -f "$KEYS/content_key.bin" ]; then
    (cd "$BACKEND" && "$VENV/bin/python" -c "from pathlib import Path; from core.protected_assets import load_or_create_content_key as f; f(Path('$KEYS/content_key.bin'))")
    NEW_CONTENT_KEY=1
  fi
  chown -R prosper:prosper "$KEYS"; chmod 600 "$KEYS"/*
fi

# ── settings ──────────────────────────────────────────────────────────────────────────────────────────────────
say "Settings"
touch "$ENVF"; chmod 600 "$ENVF"
getkv() { grep -E "^$1=" "$ENVF" 2>/dev/null | head -1 | sed -E 's/^[^=]+="?//; s/"$//' || true; }
setkv() { local k="$1" v="${2//\"/}"; grep -vE "^$k=" "$ENVF" > "$ENVF.tmp" || true; printf '%s="%s"\n' "$k" "$v" >> "$ENVF.tmp"; mv "$ENVF.tmp" "$ENVF"; chmod 600 "$ENVF"; }
# ask KEY "question" [secret]   Enter keeps the current value
ask() {
  local k="$1" q="$2" secret="${3:-}" cur ans=""; cur="$(getkv "$k")"
  if [ -n "${!k:-}" ]; then setkv "$k" "${!k}"; return 0; fi      # given on the command line (KEY=value bash setup.sh): no question
  if [ -r /dev/tty ]; then
    if [ -n "$secret" ]; then
      read -rsp "$q [${cur:+set, Enter keeps it}${cur:-empty}]: " ans </dev/tty || true; echo
    else
      read -rp "$q [${cur:-empty}]: " ans </dev/tty || true
    fi
  fi
  [ -n "$ans" ] && setkv "$k" "$ans"
  return 0
}
if want_licence; then
  setkv PROSPER_LICENSE_PRIVATE_KEY_PATH "$KEYS/license_private.pem"
  setkv PROSPER_CONTENT_KEY_PATH        "$KEYS/content_key.bin"
  setkv PROSPER_RELEASE_DIR             "$DATA/releases"
  setkv PROSPER_DONATIONS_DIR           "$DATA/donations"
  setkv PROSPER_PUBLIC_URL              "https://$DOMAIN"
  setkv PROSPER_SUPPORT_EMAIL           "prosper@omumail.co"
  [ -n "$(getkv BANK_ALERT_SENDERS)" ] || setkv BANK_ALERT_SENDERS "grey.co"
  [ -n "$(getkv PAYSTACK_USD_NGN)" ]   || setkv PAYSTACK_USD_NGN "1600"
  echo "Press Enter to skip anything you will do later. Secrets are hidden as you type."
  ask GMAIL_ADDRESS   "Gmail address used to send PINs and to read Grey's alerts"
  ask GMAIL_APP_PASSWORD "Gmail app password (16 letters, spaces are fine)" secret
  ask PROSPER_OWNER_EMAIL "Where should 'you made a sale' emails go"
  ask PAYSTACK_SECRET_KEY "Paystack secret key (sk_live_... or sk_test_...)" secret
  ask PAYSTACK_USD_NGN "Naira per dollar for card payments"
  ask BANK_ACCOUNT_HOLDER "Grey account holder name"
  ask BANK_ACCOUNT_NUMBER "Grey account number"
  ask BANK_ROUTING        "Grey ACH routing number"
  ask BANK_NAME           "Grey bank name"
  [ -n "$(getkv BANK_ACCOUNT_TYPE)" ] || setkv BANK_ACCOUNT_TYPE "Checking"
  g="$(getkv GMAIL_ADDRESS)"; p="$(getkv GMAIL_APP_PASSWORD | tr -d ' ')"
  if [ -n "$g" ] && [ -n "$p" ]; then
    setkv SMTP_HOST smtp.gmail.com; setkv SMTP_PORT 587; setkv SMTP_USER "$g"; setkv SMTP_PASSWORD "$p"
    setkv IMAP_USER "$g"; setkv IMAP_PASSWORD "$p"; setkv PROSPER_FROM_EMAIL "Prosper <$g>"
    [ -n "$(getkv PROSPER_OWNER_EMAIL)" ] || setkv PROSPER_OWNER_EMAIL "$g"
  fi
fi

# ── service and web server ────────────────────────────────────────────────────────────────────────────────────
if want_licence; then
  say "Service"
  cat > /etc/systemd/system/prosper-licence.service <<UNIT
[Unit]
Description=Prosper licence, payments and buy page
After=network-online.target
Wants=network-online.target

[Service]
User=prosper
Group=prosper
Environment=HOME=$DATA
WorkingDirectory=$BACKEND/scripts
EnvironmentFile=$ENVF
ExecStart=$VENV/bin/uvicorn licence_service:app --host 127.0.0.1 --port 8800 --proxy-headers --forwarded-allow-ips=127.0.0.1
Restart=always
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
ProtectHome=true
ProtectSystem=full
ReadWritePaths=$DATA

[Install]
WantedBy=multi-user.target
UNIT
  systemctl daemon-reload; systemctl enable --now prosper-licence >/dev/null 2>&1; systemctl restart prosper-licence

  say "HTTPS ($DOMAIN)"
  cat > /etc/caddy/Caddyfile <<CADDY
$DOMAIN {
	encode gzip
	request_body {
		max_size 30MB
	}
	header {
		Strict-Transport-Security "max-age=31536000"
		X-Content-Type-Options nosniff
		Referrer-Policy no-referrer
	}
	reverse_proxy 127.0.0.1:8800
}
CADDY
  systemctl enable caddy >/dev/null 2>&1; systemctl reload caddy 2>/dev/null || systemctl restart caddy

  say "Firewall"
  ufw allow 22/tcp >/dev/null; ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null
  ufw --force enable >/dev/null
fi

# ── update and build helpers ──────────────────────────────────────────────────────────────────────────────────
cat > /usr/local/bin/prosper-update <<UPD
#!/usr/bin/env bash
# Pull the latest code and restart. Run as root.
set -euo pipefail
GIT_SSH_COMMAND="ssh -i /root/.ssh/prosper_deploy -o StrictHostKeyChecking=accept-new" git -C $REPO_DIR pull --ff-only
systemctl restart prosper-licence 2>/dev/null || true
echo updated to \$(git -C $REPO_DIR rev-parse --short HEAD)
UPD
chmod +x /usr/local/bin/prosper-update

if want_builder; then
cat > /usr/local/bin/prosper-build-release <<BLD
#!/usr/bin/env bash
# Build the customer release on this server. Usage: prosper-build-release 0.1.0
# Needs the template content key at $KEYS/content_key.bin (made by the licence setup, or copied here once).
set -euo pipefail
V="\${1:?version, for example 0.1.0}"
[ -f $KEYS/content_key.bin ] || { echo "no content key at $KEYS/content_key.bin"; exit 1; }
(cd $BACKEND/prosper-ui-src/artifacts/prosper-ui && pnpm install --frozen-lockfile=false && PORT=5173 BASE_PATH=/ pnpm run build)
cd $BACKEND
OUT=$DATA/build-\$V
rm -rf "\$OUT"
$VENV/bin/python scripts/build_release.py --version "\$V" --content-key-file $KEYS/content_key.bin --out "\$OUT" --jobs "\$(nproc)"
$VENV/bin/python scripts/release_smoke.py "\$OUT/prosper"
cp "\$OUT"/prosper-\$V-*.zip "\$OUT"/prosper-\$V-*.zip.sha256 $DATA/releases/ 2>/dev/null || true
chown -R prosper:prosper $DATA/releases
ls -la $DATA/releases
BLD
chmod +x /usr/local/bin/prosper-build-release
fi

# ── lock down SSH passwords once a key is in place ────────────────────────────────────────────────────────────
if [ -s /root/.ssh/authorized_keys ]; then
  mkdir -p /etc/ssh/sshd_config.d
  printf 'PasswordAuthentication no\nPermitRootLogin prohibit-password\n' > /etc/ssh/sshd_config.d/99-prosper.conf
  systemctl reload ssh 2>/dev/null || systemctl reload sshd 2>/dev/null || true
  echo "SSH: password login is now off (key login only)."
else
  echo "SSH: no key in /root/.ssh/authorized_keys, so password login was left on. Add a key, then run this again."
fi

# ── report ────────────────────────────────────────────────────────────────────────────────────────────────────
say "Result"
if want_licence; then
  sleep 3
  curl -fsS http://127.0.0.1:8800/health && echo || echo "the service did not answer: journalctl -u prosper-licence -n 40"
  echo "Public check (needs the DNS record): curl -I https://$DOMAIN/buy"
  if [ "${NEW_LICENCE_KEY:-}" = 1 ]; then
    echo; echo "NEW LICENCE KEY MADE. Send this PUBLIC key to Claude (it is not secret). It must replace core/license_public_key.pem before any release is built:"
    cat "$KEYS/license_public.pem"
  fi
  if [ "${NEW_CONTENT_KEY:-}" = 1 ]; then
    echo; echo "NEW TEMPLATE KEY MADE at $KEYS/content_key.bin. BACK IT UP NOW outside this server. If it is lost, shipped templates can never be opened."
  fi
  echo; echo "Back up: $KEYS (both keys) and $DATA (PIN records, release ledger)."
fi
if want_builder; then echo; echo "Build a release with:  prosper-build-release 0.1.0"; fi
echo; echo "Update later with:  prosper-update"

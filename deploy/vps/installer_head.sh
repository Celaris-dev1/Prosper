#!/usr/bin/env bash
# Prosper activation service installer (run as root on the VPS).
#   bash vps_setup.sh                      -> service on :8100 (plain HTTP, test only)
#   DOMAIN=activation.example.com bash vps_setup.sh   -> nginx + Let's Encrypt HTTPS
# Generates the RSA signing key ON this server; the private key never leaves it.
set -euo pipefail
APP=/opt/prosper-activation
DATA=/var/lib/prosper-activation
KEY=/etc/prosper-activation/private.pem
[ "$(id -u)" = 0 ] || { echo "run as root"; exit 1; }

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y python3 python3-venv python3-pip nginx certbot python3-certbot-nginx cron

id prosper-act >/dev/null 2>&1 || useradd --system --home "$DATA" --shell /usr/sbin/nologin prosper-act
mkdir -p "$APP" "$DATA" "$(dirname "$KEY")" /var/backups/prosper-activation
sed -n '/^__PAYLOAD__$/,$p' "$0" | tail -n +2 | base64 -d | tar -xz -C "$APP"
python3 -m venv "$APP/venv"
"$APP/venv/bin/pip" install --quiet fastapi uvicorn pydantic "pyjwt[crypto]" cryptography httpx

if [ ! -f "$KEY" ]; then
  "$APP/venv/bin/python" - "$KEY" <<'PY'
import sys
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
k = rsa.generate_private_key(public_exponent=65537, key_size=3072)
open(sys.argv[1], "wb").write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
open("/etc/prosper-activation/license_public_key.pem", "wb").write(k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
PY
fi
chmod 600 "$KEY"; chown prosper-act "$KEY" "$DATA"

cat > /etc/systemd/system/prosper-activation.service <<UNIT
[Unit]
Description=Prosper activation service
After=network-online.target
[Service]
User=prosper-act
Environment=HOME=$DATA
Environment=XDG_DATA_HOME=$DATA
Environment=PROSPER_LICENSE_PRIVATE_KEY_PATH=$KEY
WorkingDirectory=$APP
ExecStart=$APP/venv/bin/python scripts/run_activation_server.py --host 127.0.0.1 --port 8100
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now prosper-activation

if [ -n "${DOMAIN:-}" ]; then
  cat > /etc/nginx/sites-available/prosper-activation <<NGX
server { listen 80; listen [::]:80; server_name $DOMAIN;
  location / { proxy_pass http://127.0.0.1:8100; proxy_set_header Host \$host; proxy_set_header X-Forwarded-For \$remote_addr; } }
NGX
  ln -sf /etc/nginx/sites-available/prosper-activation /etc/nginx/sites-enabled/
  rm -f /etc/nginx/sites-enabled/default
  nginx -t && systemctl reload nginx
  certbot --nginx -d "$DOMAIN" --non-interactive --agree-tos -m "${EMAIL:?set EMAIL=you@example.com}" --redirect
else
  echo "No DOMAIN set: service only on 127.0.0.1:8100. HTTPS needs a domain pointing (AAAA) at this server."
fi

# nightly backup of the payment record (pins.json) and key
cat > /etc/cron.daily/prosper-activation-backup <<'CRON'
#!/bin/sh
d=/var/backups/prosper-activation
tar -czf "$d/$(date +%F).tgz" /var/lib/prosper-activation /etc/prosper-activation 2>/dev/null
find "$d" -name '*.tgz' -mtime +14 -delete
CRON
chmod 700 /etc/cron.daily/prosper-activation-backup

sleep 2
curl -fsS http://127.0.0.1:8100/health && echo
echo "=== PUBLIC KEY (commit as core/license_public_key.pem in the Prosper repo) ==="
cat /etc/prosper-activation/license_public_key.pem
echo "=== done. Private key stays at $KEY. Back it up OFFLINE. ==="
exit 0

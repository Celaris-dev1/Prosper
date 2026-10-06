#!/usr/bin/env bash
# Builds vps_setup.sh: a single self-extracting installer for the activation service.
# Run from anywhere:  bash deploy/vps/build_installer.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
BE="$HERE/../../artifacts/prosper-backend"
TMP="$(mktemp -d)"
mkdir -p "$TMP/app/core" "$TMP/app/scripts"
: > "$TMP/app/core/__init__.py"   # minimal package marker; the full core/__init__ pulls in Godot modules
for f in activation_server pin_generator license_verifier install_paths release activation_client; do cp "$BE/core/$f.py" "$TMP/app/core/"; done
cp "$BE/scripts/run_activation_server.py" "$BE/scripts/license_tool.py" "$TMP/app/scripts/"
{ cat "$HERE/installer_head.sh"; echo "__PAYLOAD__"; tar -C "$TMP/app" -czf - . | base64; } > "$HERE/vps_setup.sh"
chmod +x "$HERE/vps_setup.sh"
echo "wrote $HERE/vps_setup.sh ($(wc -c < "$HERE/vps_setup.sh") bytes)"

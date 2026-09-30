#!/bin/bash
# Install headless Godot 4 plus the export templates (Web export needs them).
# Downloads through downloads.godotengine.org, which redirects to a storage host;
# github.com is not needed. Safe to re-run.
#   bash scripts/install_godot.sh [version]      (default 4.7.2)
set -euo pipefail
VER="${1:-4.7.2}"
BASE="https://downloads.godotengine.org/?version=${VER}&flavor=stable"
TOOLS="${GODOT_TOOLS_DIR:-$HOME/tools/godot}"
# Templates live under a fixed XDG data dir that the pipeline passes to Godot (conductor/godot_play.py):
# the server's home differs from the installing shell's.
DATA_HOME="${GODOT_DATA_HOME:-/home/user/tools/godot-data}"
TPL_DIR="${GODOT_TEMPLATES_DIR:-$DATA_HOME/godot/export_templates/${VER}.stable}"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
BIN="$TOOLS/Godot_v${VER}-stable_linux.x86_64"

if [ ! -x "$BIN" ]; then
  mkdir -p "$TOOLS"
  curl -sSL --retry 3 -o "$TMP/godot.zip" "${BASE}&slug=linux.x86_64.zip"
  unzip -q -o "$TMP/godot.zip" -d "$TOOLS"
  chmod +x "$BIN"
fi
if [ ! -f "$TPL_DIR/web_release.zip" ]; then
  mkdir -p "$TPL_DIR"
  curl -sSL --retry 3 -o "$TMP/templates.tpz" "${BASE}&slug=export_templates.tpz"
  unzip -q -o "$TMP/templates.tpz" -d "$TMP/tpl"
  cp -r "$TMP/tpl/templates/"* "$TPL_DIR/"
fi
for name in godot4 godot; do ln -sf "$BIN" "/usr/local/bin/$name" 2>/dev/null || ln -sf "$BIN" "$HOME/.local/bin/$name"; done
"$BIN" --version --headless

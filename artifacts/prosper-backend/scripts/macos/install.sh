#!/bin/sh
# Installs Prosper on a Mac for the current user: a Prosper app in ~/Applications (Launchpad and Spotlight find it) and a `prosper` command.
# No admin password is needed and nothing system-wide is touched.
#   sh scripts/macos/install.sh            install
#   sh scripts/macos/install.sh --remove   remove the app and the command (your games and settings stay)
set -eu
APP_SRC="$(cd "$(dirname "$0")/../.." && pwd)"
APPS="${PROSPER_APPS_DIR:-$HOME/Applications}"
BUNDLE="$APPS/Prosper.app"
BIN="${PROSPER_BIN_DIR:-$HOME/.local/bin}"

if [ "${1:-}" = "--remove" ]; then
  rm -rf "$BUNDLE"; rm -f "$BIN/prosper"
  echo "Removed the Prosper app and command."
  exit 0
fi

# A downloaded zip is quarantined by macOS; clear it on our own folder so the launcher can run.
xattr -dr com.apple.quarantine "$APP_SRC" 2>/dev/null || true

# The compiled release only runs on the Python minor version it was built with (BUILD.json), so look for that one first.
WANT=""
if [ -f "$APP_SRC/BUILD.json" ]; then
  WANT="$(sed -n 's/.*"python": *"\([0-9]*\.[0-9]*\).*/\1/p' "$APP_SRC/BUILD.json" | head -1)"
fi
PY=""
for c in ${WANT:+python$WANT} python3.12 python3.13 python3.11 python3; do
  for dir in "" /opt/homebrew/bin/ /usr/local/bin/ /Library/Frameworks/Python.framework/Versions/Current/bin/; do
    p="${dir}${c}"
    if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys, venv, ensurepip; sys.exit(0 if sys.version_info >= (3,11) else 1)' 2>/dev/null; then
      if [ -n "$WANT" ] && ! "$p" -c "import sys; sys.exit(0 if '%d.%d' % sys.version_info[:2] == '$WANT' else 1)" 2>/dev/null; then continue; fi
      PY="$(command -v "$p")"; break 2
    fi
  done
done
if [ -z "$PY" ]; then
  V="${WANT:-3.12}"
  if command -v brew >/dev/null 2>&1; then
    echo "Installing Python $V with Homebrew..."
    brew install "python@$V"
    PY="$(brew --prefix "python@$V")/bin/python$V"
  else
    echo "Prosper needs Python $V, and it was not found." >&2
    echo "Install it from https://www.python.org/downloads/macos/ (the macOS installer, version $V), then run this installer again." >&2
    [ -n "${PROSPER_NO_OPEN:-}" ] || open "https://www.python.org/downloads/macos/" 2>/dev/null || true
    exit 1
  fi
fi

mkdir -p "$BUNDLE/Contents/MacOS" "$BUNDLE/Contents/Resources" "$BIN"
cat > "$BUNDLE/Contents/MacOS/Prosper" <<LAUNCH
#!/bin/sh
exec "$PY" "$APP_SRC/scripts/prosper_launcher.py" "\$@"
LAUNCH
chmod +x "$BUNDLE/Contents/MacOS/Prosper"
cat > "$BUNDLE/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Prosper</string>
  <key>CFBundleDisplayName</key><string>Prosper</string>
  <key>CFBundleIdentifier</key><string>dev.prosper.app</string>
  <key>CFBundleExecutable</key><string>Prosper</string>
  <key>CFBundleIconFile</key><string>Prosper</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>LSMinimumSystemVersion</key><string>11.0</string>
  <key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
# Build the icon from the 256 px picture (iconutil and sips ship with macOS).
ICONSET="$(mktemp -d)/Prosper.iconset"
mkdir -p "$ICONSET"
for s in 16 32 64 128 256; do sips -z $s $s "$APP_SRC/assets/brand/prosper-256.png" --out "$ICONSET/icon_${s}x${s}.png" >/dev/null 2>&1 || true; done
cp "$ICONSET/icon_32x32.png" "$ICONSET/icon_16x16@2x.png" 2>/dev/null || true
cp "$ICONSET/icon_64x64.png" "$ICONSET/icon_32x32@2x.png" 2>/dev/null || true
cp "$ICONSET/icon_256x256.png" "$ICONSET/icon_128x128@2x.png" 2>/dev/null || true
rm -f "$ICONSET/icon_64x64.png"
iconutil -c icns "$ICONSET" -o "$BUNDLE/Contents/Resources/Prosper.icns" 2>/dev/null || echo "(no icon: iconutil failed, the app still works)"
touch "$BUNDLE"

cat > "$BIN/prosper" <<LAUNCH
#!/bin/sh
exec "$PY" "$APP_SRC/scripts/prosper_launcher.py" "\$@"
LAUNCH
chmod +x "$BIN/prosper"
case ":$PATH:" in
  *":$BIN:"*) ;;
  *) for rc in "$HOME/.zprofile" "$HOME/.zshrc"; do
       grep -q "# prosper-path" "$rc" 2>/dev/null || printf '\n# prosper-path\nexport PATH="%s:$PATH"\n' "$BIN" >> "$rc"
     done ;;
esac
echo "Installed. Open Prosper from Launchpad or Spotlight, or type:  prosper"
echo "The first start sets itself up (a minute or two), then opens your browser."
[ -n "${PROSPER_NO_OPEN:-}" ] || open "$BUNDLE" 2>/dev/null || true

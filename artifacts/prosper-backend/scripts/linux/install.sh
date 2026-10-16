#!/bin/sh
# Installs the `prosper` command (and an application-menu entry) for the current user. No root needed, nothing system-wide is touched.
#   sh scripts/linux/install.sh            install
#   sh scripts/linux/install.sh --remove   remove the command and the menu entry (your games and settings stay)
# Afterwards, in any terminal:  prosper      (first run sets itself up, then opens the browser)
set -eu
APP="$(cd "$(dirname "$0")/../.." && pwd)"
BIN="${PROSPER_BIN_DIR:-$HOME/.local/bin}"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
DESK="$DATA/applications/prosper.desktop"
ICON="$DATA/icons/hicolor/256x256/apps/prosper.png"
SVG="$DATA/icons/hicolor/scalable/apps/prosper.svg"

if [ "${1:-}" = "--remove" ]; then
  rm -f "$BIN/prosper" "$DESK" "$ICON" "$SVG"
  echo "Removed the prosper command and menu entry."
  exit 0
fi

PY=""
# A release build ships compiled modules for one Python (BUILD.json: "python"); only that exact version can load them.
want=""
if [ -f "$APP/BUILD.json" ]; then want="$(sed -n 's/.*"python": *"\([0-9.]*\)".*/\1/p' "$APP/BUILD.json" | head -1)"; fi
if [ -n "$want" ]; then
  if command -v "python$want" >/dev/null 2>&1 && "python$want" -c 'import venv, ensurepip' 2>/dev/null; then PY="$(command -v "python$want")"
  else
    echo "This copy of Prosper was built for Python $want, and python$want was not found." >&2
    echo "  Debian/Ubuntu: sudo apt install python$want python$want-venv (if your release has no such package: uv python install $want)" >&2
    echo "  Other: install Python $want from python.org, then run this again." >&2
    exit 1
  fi
fi
for c in python3.13 python3.12 python3.11 python3; do
  [ -n "$PY" ] && break
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)' 2>/dev/null; then PY="$(command -v "$c")"; break; fi
done
if [ -z "$PY" ]; then
  echo "Prosper needs Python 3.11 or newer, and none was found." >&2
  echo "  Debian/Ubuntu: sudo apt install python3 python3-venv     Fedora: sudo dnf install python3     Arch: sudo pacman -S python" >&2
  exit 1
fi
if ! "$PY" -c 'import venv, ensurepip' 2>/dev/null; then
  echo "Python is missing its venv module. Debian/Ubuntu: sudo apt install python3-venv" >&2
  exit 1
fi

mkdir -p "$BIN" "$(dirname "$DESK")" "$(dirname "$ICON")" "$(dirname "$SVG")"
cat > "$BIN/prosper" <<LAUNCH
#!/bin/sh
exec "$PY" "$APP/scripts/prosper_launcher.py" "\$@"
LAUNCH
chmod +x "$BIN/prosper"
cp "$APP/assets/brand/prosper-256.png" "$ICON"
cp "$APP/assets/brand/prosper.svg" "$SVG"
cat > "$DESK" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Prosper
GenericName=AI game builder
Comment=Describe a game and Prosper builds it
Exec=$BIN/prosper
Icon=prosper
Terminal=false
Categories=Development;Game;
StartupNotify=true
DESKTOP
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$(dirname "$DESK")" >/dev/null 2>&1 || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t "$DATA/icons/hicolor" >/dev/null 2>&1 || true

# make sure ~/.local/bin is on PATH for new terminals (added once, to the login profile)
case ":$PATH:" in
  *":$BIN:"*) ;;
  *) for rc in "$HOME/.profile" "$HOME/.bashrc" "$HOME/.zshrc"; do
       [ -f "$rc" ] || [ "$rc" = "$HOME/.profile" ] || continue
       grep -q "# prosper-path" "$rc" 2>/dev/null || printf '\n# prosper-path\nexport PATH="%s:$PATH"\n' "$BIN" >> "$rc"
     done
     echo "Added $BIN to your PATH: open a new terminal, or run:  export PATH=\"$BIN:\$PATH\"" ;;
esac
echo "Installed. Type:  prosper"

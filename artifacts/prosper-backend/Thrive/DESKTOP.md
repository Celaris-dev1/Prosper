# Desktop shell (Tauri) — status: blocked on system packages

The web UI at `http://127.0.0.1:8765` implements every screen from
design §12 (Chat, Goals+trace, Approvals, Review feed, Memory,
Identity, Logs, Settings) and works in any browser — including
installed-as-app mode (`chrome://app` / Firefox "Install as web app"),
which is a zero-dependency stand-in for a desktop shell.

## To build the native Tauri wrapper later

This machine lacks the toolchain; install once (requires sudo):

```bash
# rust
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
# tauri system deps (ubuntu)
sudo apt install libwebkit2gtk-4.1-dev build-essential curl \
     wget file libxdo-dev libssl-dev libayatana-appindicator-dev \
     librsvg-dev
npm i -g @tauri-apps/cli
```

Then scaffold inside Thrive:

```bash
npm create tauri-app@latest   # or `tauri init` pointing at:
```

- `frontendDist` / `devUrl` → `http://127.0.0.1:8765` (remote mode),
  so the shell is literally a window onto this control plane and stays
  in sync automatically.
- No Thrive backend changes required — Tauri only wraps the URL.

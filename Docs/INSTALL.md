# Installing Prosper

Prosper runs on your own computer. Nothing is installed system-wide and you never need a terminal.

## Windows

1. Unzip the Prosper folder anywhere.
2. Double-click **Install Prosper** (the `.bat` file next to `main.py`).
3. It finds Python 3.11 or newer, or installs Python 3.12 for your user if there is none, then puts a **Prosper** icon on the Desktop and in the Start menu and starts Prosper.
4. Click the icon any time. The first time, a small window shows progress while Prosper sets up its own private Python environment (a few minutes). After that it opens in a second.

The browser opens on the setup page: enter the licence PIN from your purchase email, paste one AI key, and you are done.

`Install Prosper` again after moving the folder. `powershell -File scripts\windows\install.ps1 -Remove` takes the icons away.

## Linux

```sh
sh scripts/linux/install.sh      # once
prosper                          # start it and open the browser
```

`prosper stop`, `prosper status` and `prosper logs` do what they say. The installer adds the command to `~/.local/bin` (and to your PATH if it was missing) and a **Prosper** entry to your applications menu. Python 3.11 or newer must be installed (`python3 python3-venv` on Debian and Ubuntu). `sh scripts/linux/install.sh --remove` undoes it.

## What happens on first run

`scripts/prosper_launcher.py` (standard library only) creates `.venv` next to the code, installs `requirements.txt` into it, starts the server on `127.0.0.1:8000` (the next free port if 8000 is taken) and opens the browser. A fresh install is sent to `/setup`. Logs are in `~/.prosper/run/`.

Environment, all optional: `PROSPER_PORT`, `PROSPER_VENV`, `PROSPER_SKIP_DEPS=1`, `PROSPER_NO_BROWSER=1`.

## Status

Linux: the command, start, stop, status and a real first run (new environment, packages installed, server up) were tested on Python 3.12 (release builds are compiled for 3.12 and need exactly that version). Windows: the installer and the shortcut are written but have not been run on a Windows machine yet.

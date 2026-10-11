
## Mac

Unzip the release, then double-click `Install Prosper.command`. If macOS says it cannot open the file, right-click it, choose Open, then Open again (the release is not yet signed with an Apple developer certificate, so Gatekeeper asks once).
Or in Terminal: `sh scripts/macos/install.sh`. It adds Prosper to `~/Applications` (Launchpad and Spotlight find it) and a `prosper` command; no admin password is needed.
Prosper needs the same Python version it was built with (see `BUILD.json`). The installer looks for it, and installs it with Homebrew if Homebrew is present; otherwise it opens the python.org download page.
Apple silicon and Intel Macs have separate downloads. To remove: `sh scripts/macos/install.sh --remove`.

# Running Prosper with two cloud sessions

Split the work by what each session is allowed to hold. A session that builds must not be able to issue licences, and a session that issues licences must not run code from outside.

## Session A: licences and the download service (owner side)

**Holds (as environment secrets of that session, never in the repository):** the RS256 signing key, the template content key, the PIN store, payment secrets (Stripe webhook, bank-transfer details), a dedicated SSH key for the VPS.

**Does**
- Deploys and maintains `core/activation_server.py` on the VPS behind HTTPS, with `PROSPER_LICENSE_PRIVATE_KEY_PATH`, `PROSPER_CONTENT_KEY_PATH`, `PROSPER_RELEASE_DIR`.
- Issues, revokes and renews PINs (`scripts/license_tool.py`), checks seats and machines, handles payment-failed and term-ended cases.
- Receives release zips from Session B into `PROSPER_RELEASE_DIR`, checks the SHA-256, and publishes them.
- Looks up a leaked copy: `python scripts/stamp_release.py --find <file>`, then finds the customer in `watermarks.jsonl`.
- Backs up the PIN store, the ledger and the key files.

**Never:** builds, runs customer code, or installs packages from outside.

**Starting brief:** "You maintain Prosper's licence service on the VPS. Read `Docs/OWNER-LICENSING.md`, `Docs/RELEASE-BUILD.md` and `Docs/EULA-draft.md`. Deploy the activation service behind HTTPS, then check the chain with a test PIN. Never print a key. Never write a key into the repository."

## Session B: builds and installs

**Holds:** the template content key as `PROSPER_CONTENT_KEY_B64` (needed to encrypt the template pack). Nothing else secret: no signing key, no PIN store, no ledger.

**Does**
- Builds the release (`scripts/build_release.py`), smoke-tests it (`scripts/release_smoke.py`), runs the test suite.
- Triggers the `release` workflow for Windows and Linux builds, and downloads the artifacts.
- Maintains the launcher, the Linux installer, the Windows installer and `Docs/INSTALL.md`.
- Hands finished zips and their `.sha256` to Session A (upload to the VPS release folder), and says which version and system each one is.

**Never:** issues PINs, touches the signing key, or reads the ledger.

**Starting brief:** "You build and package Prosper. Read `Docs/RELEASE-BUILD.md` and `Docs/INSTALL.md`. Build, smoke-test, and hand the zips to the licence session. Do not touch licensing code paths beyond what a build change needs."

## The handoff between them

1. B builds, runs `release_smoke.py`, and records the zip name and SHA-256.
2. B uploads the zip (and `.sha256`) to the VPS release folder, or hands the file to A.
3. A verifies the hash, publishes, and tests `/download` with a test PIN.
4. A tells B if a customer reports a problem; B reproduces on a clean machine.

## Limits to remember

- A cloud session's container is ephemeral. Anything that must persist (PIN store, ledger, keys) lives on the VPS and in your own backups, not in a session.
- Session B can only build Linux itself. Windows comes from the CI workflow.
- Give Session A a dedicated, revocable SSH key. Never the root password.

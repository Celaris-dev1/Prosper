# Licensing, pack signing and the store

Three separate things protect and sell Prosper; this page says what each does and where it stops.

## 1. The product licence (already in the app)
`core/license_verifier.py`: an RSA-signed token bound to the machine, re-checked online every 72 h with a 7-day grace period. `PROSPER_LICENSE_PUBLIC_KEY` is the verifying key.

## 2. Release builds ignore the developer bypass
`PROSPER_DEV_MODE=true` skips the licence check and the setup wizard (useful on a developer machine). `core/release.py` makes that impossible in a release:

- a build is a **release** when `PROSPER_RELEASE=1` or a file named `RELEASE` sits next to `main.py`;
- in a release `dev_mode()` is always `False` and the attempt is logged; `GET /health` reports `"release": true`;
- `python scripts/make_release.py` refuses (exit 1) when `PROSPER_DEV_MODE` is on in the environment, `.env`, `.env.production` or the compose files, then writes `RELEASE`. Use `--check` for the checks only. Run it in the release pipeline.

`docker-compose.override.yml` and `setup.sh` turn the bypass on for development; they must not be part of a release image.

## 3. Pack signing
The vendor signs what a pack *is* (id, version, kind, engine, content hash, licence, requirements and store terms) with an Ed25519 key; the app verifies with the public key. Tampering with the files, the version, the licence or the price all fail verification, and so does an unsigned pack, a missing key or a different key (it fails closed).

```bash
python -m conductor.packs keygen --out /secure/place      # keep pack_signing_private.pem secret
cp /secure/place/pack_signing_public.pem conductor/packs/pack_signing_public.pem   # ships with the app
python -m conductor.packs sign --key /secure/place/pack_signing_private.pem        # signs every pack (or pass ids)
python -m conductor.packs verify                                                    # checks signatures and that the files still match
```
`python -m conductor.packs validate` also reports a **stale signature** (content changed after signing). Re-sign after every content change, as part of the release.

The public key is read from `--pub`, `PROSPER_PACK_PUBLIC_KEY` (PEM text or a file path) or the embedded file. No private key is in the repository.

## 4. The store index and entitlements
A manifest may carry `"store": {"price_usd": 4.99, "tier": "pro", "sku": "..."}` (no block = free). `tier` is the licence tier a user needs: `free` < `pro` < `studio`; `store.entitled(manifest, user_tier)` is the check.

```bash
python -m conductor.packs index --out index.json --key /secure/place/pack_signing_private.pem [--verified-only]
```
The index lists every installable pack (version, licence summary, verification, hash, size, requirements, store terms, signature) and skips packs that are failing their gate. With a key the whole index is signed, so a client can trust the listing (and its prices) before it downloads anything; `store.verify_index` checks it.

## 5. The installer
`python -m conductor.packs install DIR [--tier pro] [--require-signed] [--pub PUBLIC.pem] [--to PACKS_DIR]` (`conductor/packs/install.py`) installs a pack folder only if every check passes, and copies nothing otherwise:

1. valid manifest, and the files hash to `content.hash`;
2. the user's licence tier covers the pack (`entitled`);
3. a signature is **required** for any paid pack (price above 0 or a tier above free) or with `--require-signed`; a signature that is present must always verify, even on a free pack;
4. the pack's own licences pass the commercial licence policy;
5. every required pack is installed at a version in range;
6. no downgrades; an identical copy is left alone. The copy goes to a staging folder, is re-hashed, then renamed into place.

## What is not built
Checkout and payment, a download server (the installer takes a folder), reading the user's tier from the product licence token automatically (pass `--tier`; `core/license_verifier.LicenseInfo.tier` is the source), and the hosted tier.

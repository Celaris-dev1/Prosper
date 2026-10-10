#!/usr/bin/env python3
"""Give one customer their own copy of a finished release, in seconds, without compiling again.

    python scripts/stamp_release.py prosper-0.1.0-linux-x86_64-cp312.zip --customer ada@example.com --out ada.zip --ledger build/release/watermarks.jsonl
    python scripts/stamp_release.py --find some-file-or-zip      # what mark does this copy carry?

The release is built once with an empty mark (build_release.py, no --customer). This rewrites that one compiled module inside a copy of the zip
so the customer's 20-character mark sits in the code, and records customer -> mark in the ledger. Keep the ledger: it is how a leaked copy is traced.
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.release_stamp import find_in_zip, find_wm, stamp_zip  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", nargs="?")
    ap.add_argument("--customer", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--ledger", default="")
    ap.add_argument("--find", default="", help="a file or zip to read the mark from")
    a = ap.parse_args()
    if a.find:
        p = Path(a.find)
        found = find_in_zip(p) if zipfile.is_zipfile(p) else find_wm(p.read_bytes())
        print("\n".join(found) or "no mark found")
        return 0 if found else 1
    if not (a.src and a.customer and a.out):
        ap.error("src, --customer and --out are required")
    wm = stamp_zip(Path(a.src), Path(a.out), a.customer, Path(a.ledger) if a.ledger else None)
    print(f"wrote {a.out} marked PZWM:{wm}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

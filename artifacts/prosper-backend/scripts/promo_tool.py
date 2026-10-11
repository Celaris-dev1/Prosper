"""Owner tool for the two free PINs. Run it where the activation service's PIN store lives (the VPS).

    python scripts/promo_tool.py lifetime --email ada@example.com            one free-for-life PIN for this person
    python scripts/promo_tool.py lifetime --emails-file applicants.txt       one per line (blank lines and # comments skipped)
    python scripts/promo_tool.py launch --cap 100 --days 60 [--code NAME]    the shared code for the first 100 people, 2 months free
    python scripts/promo_tool.py status LAUNCH-XXXXXX                        how many spots are left
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import pin_generator as pins  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("lifetime"); a.add_argument("--email"); a.add_argument("--emails-file"); a.add_argument("--tier", default="solo")
    b = sub.add_parser("launch"); b.add_argument("--cap", type=int, default=100); b.add_argument("--days", type=int, default=60); b.add_argument("--tier", default="solo"); b.add_argument("--code", default="")
    c = sub.add_parser("status"); c.add_argument("code")
    args = ap.parse_args(argv)
    if args.cmd == "lifetime":
        emails = [args.email] if args.email else []
        if args.emails_file:
            emails += [l.strip() for l in Path(args.emails_file).read_text().splitlines() if l.strip() and not l.lstrip().startswith("#")]
        if not emails:
            ap.error("give --email or --emails-file")
        for e in emails:
            print(f"{e}\t{pins.issue_lifetime_pin(e, args.tier)}")
    elif args.cmd == "launch":
        code = pins.create_launch_code(args.cap, args.days, args.tier, args.code)
        print(f"{code}\tfirst {args.cap} people, {args.days} days free each")
    else:
        s = pins.launch_code_status(args.code.strip().upper())
        print(s if s else "unknown code")
        return 0 if s else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

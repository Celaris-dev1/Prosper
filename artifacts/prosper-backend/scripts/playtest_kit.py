"""Human-playtest kit: one printable sheet per game template, and an aggregator for the filled-in feedback.

  python scripts/playtest_kit.py sheets OUT_DIR            writes one sheet per template plus an index
  python scripts/playtest_kit.py aggregate FEEDBACK.csv    ranks templates by tester scores and lists comments

Feedback CSV columns: template, tester, fun, controls, clarity, performance, bugs, comment (scores 1 to 5).
"""
import csv, json, pathlib, sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCORES = ('fun', 'controls', 'clarity', 'performance')
COMMON = [
    'Does the menu show a clear Play button, and does it start the game?',
    'Do you know what to do within the first 30 seconds without being told?',
    'Do the controls feel responsive? (Phone: do the touch buttons feel fine?)',
    'Can you win and lose? Does the end screen show your score and let you restart?',
    'Do the sounds play, and is the volume comfortable?',
    'Did anything look cut off, overlap, flicker, or stutter?',
]


def packs():
    out = []
    for p in sorted((ROOT / 'conductor' / 'skill_seeds').glob('*/pack.json')):
        d = json.loads(p.read_text())
        if d.get('kind') == 'template':
            out.append(d)
    return out


def sheet(d):
    knobs = d.get('knobs') or {}
    names = list(knobs) if isinstance(knobs, dict) else [k.get('name') for k in knobs if isinstance(k, dict)]
    lines = [f"# Playtest sheet: {d['id']}", '', f"{d.get('name', d['id'])} · v{d.get('version', '?')} · {d.get('engine', '?')} · {d.get('family', '?')} · {d.get('scale', '?')}", '',
             d.get('summary', ''), '', 'Tester: ________   Device: ________   Browser: ________   Date: ________', '', '## Checklist (tick or note)', '']
    lines += [f'- [ ] {q}' for q in COMMON]
    if names:
        lines += ['', '## Try the knobs (edit `asset_manifest/config.json`, reload, check it still plays)', ''] + [f'- [ ] `{n}`' for n in names[:12]]
    lines += ['', '## Scores (1 bad to 5 great)', '', 'Fun: __  Controls: __  Clarity: __  Performance: __', '', '## Bugs (what you did, what happened, what you expected)', '', '', '', '## Comments', '', '']
    return '\n'.join(lines)


def make_sheets(out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    ids = []
    for d in packs():
        (out / f"{d['id']}.md").write_text(sheet(d)); ids.append(d['id'])
    (out / 'INDEX.md').write_text('# Playtest sheets\n\nOne sheet per template. Give each tester 3 to 5; collect scores into a CSV with columns `' + ', '.join(('template', 'tester') + SCORES + ('bugs', 'comment')) + '`.\n\n' + '\n'.join(f'- [{i}]({i}.md)' for i in ids) + '\n')
    print(f'{len(ids)} sheets in {out}')


def aggregate(path):
    rows = list(csv.DictReader(open(path, newline='')))
    by = defaultdict(list)
    for r in rows:
        by[r['template']].append(r)
    table = []
    for t, rs in by.items():
        avg = {}
        for s in SCORES:
            v = [float(r[s]) for r in rs if (r.get(s) or '').strip()]
            avg[s] = round(sum(v) / len(v), 2) if v else None
        got = [v for v in avg.values() if v is not None]
        table.append((t, len(rs), avg, round(sum(got) / len(got), 2) if got else None, [r['bugs'] for r in rs if (r.get('bugs') or '').strip()], [r['comment'] for r in rs if (r.get('comment') or '').strip()]))
    table.sort(key=lambda x: (x[3] is None, x[3] or 0))
    print(f'{len(rows)} responses, {len(table)} templates. Lowest first:\n')
    for t, n, avg, tot, bugs, com in table:
        print(f'{t}  n={n}  overall={tot}  ' + '  '.join(f'{k}={v}' for k, v in avg.items()))
        for b in bugs: print('   BUG:', b)
        for c in com: print('   note:', c)
    weak = [t for t, n, avg, tot, *_ in table if tot is not None and tot < 3.5]
    print('\nNeeds work (overall < 3.5):', ', '.join(weak) or 'none')


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == 'sheets': make_sheets(a[1])
    elif len(a) == 2 and a[0] == 'aggregate': aggregate(a[1])
    else: print(__doc__)

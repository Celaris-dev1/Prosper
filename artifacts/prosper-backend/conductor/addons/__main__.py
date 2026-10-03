"""python -m conductor.addons  — static contract check of every add-on package."""
import sys

from conductor import addons

if sys.argv[1:2] == ["compose"]:
    from conductor.addons import compose
    sys.exit(compose.main(sys.argv[2:]))

problems = addons.lint(sys.argv[1:] or None)
for p in problems:
    print(p)
print(f"{len(problems)} problem(s)" if problems else "add-ons: contracts consistent")
sys.exit(1 if problems else 0)

#!/bin/bash
# One-time setup of a swarm worker session: Python venv, dependencies, provider keys, .env. Safe to run again.
# Needs the key variables from worker_keys.py in the environment (set them as environment secrets, or export them first).
set -e
BACKEND="$(cd "$(dirname "$0")/.." && pwd)"
VENV="${PROSPER_VENV:-/tmp/pv}"
cd "$BACKEND"
if [ ! -x "$VENV/bin/python" ]; then
  python3 -m venv "$VENV"
fi
. "$VENV/bin/activate"
pip install -q --upgrade pip
pip install -q -r requirements.txt || pip install -q -r requirements-prod.txt
# anything main.py still imports but the requirements miss: install it and try again (bounded)
for i in 1 2 3 4 5 6; do
  miss=$(python -c "import main" 2>&1 | sed -n "s/.*No module named '\([A-Za-z0-9_]*\)'.*/\1/p" | tail -1)
  [ -z "$miss" ] && break
  echo "installing missing module: $miss"
  pip install -q "$miss" || break
done
python -c "import main" >/dev/null 2>&1 && echo "backend imports: ok" || echo "WARNING: 'import main' still fails; run: cd $BACKEND && $VENV/bin/python -c 'import main'"
# .env (gitignored): base settings, a random server secret, then the keys
[ -f .env ] || printf 'ENVIRONMENT=development\nDATABASE_URL=sqlite+aiosqlite:///./prosper.db\nPUTER_ENABLED=false\nMISTRAL_MODEL=codestral-latest\n' > .env
grep -q '^SECRET_KEY=' .env || echo "SECRET_KEY=$(python -c 'import secrets;print(secrets.token_hex(24))')" >> .env
grep -q '^PROSPER_SECRET_KEY=' .env || echo "PROSPER_SECRET_KEY=$(python -c 'import secrets;print(secrets.token_hex(16))')" >> .env
python swarm/worker_keys.py
grep '^PROSPER_SECRET_KEY=' .env | cut -d= -f2- > /tmp/prosper_secret
mkdir -p /workspace/swarm
command -v opencode >/dev/null || npm install -g opencode-ai >/dev/null 2>&1 || echo "WARNING: opencode (Jules) is not installed"
echo "setup done. Next: bash swarm/ensure.sh <worker-name> <specs-file>"

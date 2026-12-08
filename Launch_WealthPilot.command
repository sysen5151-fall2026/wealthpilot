#!/bin/zsh
set -e
cd "$(dirname "$0")"
task_python=""
for candidate in python3.12 python3; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; raise SystemExit(sys.version_info[:2] != (3, 12))'; then
    task_python="$candidate"
    break
  fi
done
if [[ -z "$task_python" ]]; then
  echo 'Python 3.12 is required. Install Python, then run this file again.'
  read '?Press Return to close.'
  exit 1
fi
if [[ ! -x .venv/bin/python ]]; then
  "$task_python" -m venv .venv
fi
.venv/bin/python -m pip install -r requirements-dev.txt -c constraints-ci.txt
if [[ -z "${WEALTHPILOT_SNAPSHOT_DIRECTORY:-}" && ! -f data/demo-prices/manifest.json ]]; then
  .venv/bin/python scripts/seed_demo_prices.py
fi
echo ''
echo 'WealthPilot: http://127.0.0.1:8000'
echo 'Keep this Terminal window open while you use WealthPilot. Press Control-C to stop.'
echo 'If the browser opens before the server is ready, refresh once.'
echo 'If port 8000 is occupied, stop the previous WealthPilot server first.'
(sleep 2; open 'http://127.0.0.1:8000') &
exec .venv/bin/python app.py --serve

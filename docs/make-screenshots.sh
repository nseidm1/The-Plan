#!/bin/bash
# make-screenshots.sh - regenerate docs/images/*.png from examples/plans with headless Chrome. Not run in CI.
#   bash docs/make-screenshots.sh            (CHROME=<path> to name the browser)
set -euo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"
CHROME="${CHROME:-}"
for c in "$CHROME" "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" google-chrome chromium; do
  [ -n "$c" ] && command -v "$c" >/dev/null 2>&1 && { CHROME="$c"; break; }
done
[ -n "$CHROME" ] || { echo "no Chrome found: set CHROME=<path>" >&2; exit 1; }
PORT="$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')"
touch "$T/examples/logs/welcome.log"   # (its newest line reads "just now")
PLANS_DIR="$T/examples/plans" PLANS_PS_FILE="$T/examples/ps.txt" python3 "$T/bin/serve.py" --port "$PORT" >/dev/null & pid=$!
trap 'kill $pid 2>/dev/null' EXIT
for _ in $(seq 50); do curl -sf "http://127.0.0.1:$PORT/api/plans" >/dev/null && break; sleep 0.2; done
shot() {   # shot <file> <size> <url hash>
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 --virtual-time-budget=4000 \
    --window-size="$2" --screenshot="$T/docs/images/$1" "http://127.0.0.1:$PORT/$3" >/dev/null 2>&1
}
shot overview.png 900,680 ""
shot every-step.png 900,1250 "#open=onboarding"
shot finished.png 900,930 "#open=#gone"
shot state.png 900,820 "#open=#state"
ls -l "$T/docs/images"

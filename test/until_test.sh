#!/bin/bash
# until_test.sh - A WAIT ON A TIME (2026-12-19: steps held until a usage reset had no wait the Stop hook could test, so a wait on
# their machine was flagged "free now" every turn). until:<time> holds a step: before it nothing else it waits on is checked and no
# free machine is handed to it; once it has come the Stop hook says its wait is over. A temporary plans folder, the example project.
set -uo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
export PLANS_DIR="$tmp/root/.workbench"; mkdir -p "$PLANS_DIR/plans"
cp "$T/examples/plan_project.py" "$PLANS_DIR/plan_project.py"
P() { python3 "$T/bin/plans.py" "$@"; }
fail=0; n=0
has() { local l="$1" pat="$2"; shift 2; n=$((n + 1)); out="$("$@" 2>&1)"
  if printf '%s' "$out" | grep -qE -- "$pat"; then echo "ok   $l"; else fail=$((fail + 1)); echo "FAIL $l: no /$pat/ in: $(printf '%s' "$out" | head -4 | tr '\n' ' ')"; fi; }
hasnot() { local l="$1" pat="$2"; shift 2; n=$((n + 1)); out="$("$@" 2>&1)"
  if printf '%s' "$out" | grep -qE -- "$pat"; then fail=$((fail + 1)); echo "FAIL $l: /$pat/ is there: $(printf '%s' "$out" | grep -E -- "$pat" | head -2 | tr '\n' ' ')"; else echo "ok   $l"; fi; }
now=$(date +%s)
mk() {   # mk <W1's waits (json list)>: a running plan "demo" with one step W1 that needs the box (free: no job-* runs)
  cat > "$PLANS_DIR/plans/demo.json" <<JSON
{"plan": "demo", "state": "running", "title": "demo", "body": "", "log": [{"t": "00:00", "at": $((now + 5)), "text": "W1 held"}], "next": "W1 then", "next_at": $((now + 5)), "updated": $now,
 "steps": [{"id": "W1", "step": "builds on the box", "status": "waiting", "needs": ["box"], "waits": $1, "note": "held", "at": $now}]}
JSON
}
stale() { python3 "$T/bin/turn-end.py" --stale; }
mk '["box"]'
has 'the control: a wait on a free machine is flagged' 'W1 (waits on box, which is free now|needs only)' stale
fut=$(python3 -c 'from datetime import datetime,timedelta,timezone as z; print((datetime.now(z.utc)+timedelta(hours=2)).strftime("%Y-%m-%dT%H:%MZ"))')
past=$(python3 -c 'from datetime import datetime,timedelta,timezone as z; print((datetime.now(z.utc)-timedelta(hours=2)).strftime("%Y-%m-%dT%H:%MZ"))')
mk "[\"until:$fut\", \"box\"]"
hasnot 'until a time to come: the step is not flagged' 'W1' stale
hasnot 'and it is not a wait on nothing' 'WAIT ON NOTHING: demo W1' P running
mk "[\"until:$past\"]"
has 'once the time has come: its wait is over' "W1 waits until $past, which has come: its wait is over" stale
mk '["box"]'
P wait demo W1 until:03:00 'held for the reset' > /dev/null
has 'plans.py wait takes until:HH:MM and stores it absolute' '"until:20[0-9]{2}-[0-9]{2}-[0-9]{2}T03:00Z"' cat "$PLANS_DIR/plans/demo.json"
hasnot 'and the Stop hook leaves it alone' 'W1' stale
P wait demo W1 until:2030-01-02T04:05 'later' > /dev/null
has 'a date-time is taken too' '"until:2030-01-02T04:05Z"' cat "$PLANS_DIR/plans/demo.json"
has 'a time it cannot read is refused' 'until:HH:MM or' P wait demo W1 until:25:00 'bad'
P add demo W2 'another' --waits until:2030-01-02T04:05Z --why 'later' > /dev/null 2>&1
has 'add --waits takes it as well' '"W2".*"until:2030-01-02T04:05Z"' tr -d '\n' < "$PLANS_DIR/plans/demo.json"
echo "$n checks, $fail failed"
exit $((fail > 0))

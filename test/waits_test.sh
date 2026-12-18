#!/bin/bash
# waits_test.sh - A WAIT ON A MACHINE COUNTS ONLY WHILE A RUNNING STEP HOLDS IT (2026-12-18: five steps sat "waits on halo" from a
# training run long finished while the machine idled): a fake ledger and fake processes in a temporary plans folder, the example
# project's machines (box is busy while a process named job-* runs). Read by the Stop hook (--stale), plans.py running and show.
set -uo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"; pids=""
trap 'for p in $pids; do kill "$p" 2> /dev/null; done; rm -rf "$tmp"' EXIT
export PLANS_DIR="$tmp/root/.workbench"; mkdir -p "$PLANS_DIR/plans"
cp "$T/examples/plan_project.py" "$PLANS_DIR/plan_project.py"
P() { python3 "$T/bin/plans.py" "$@"; }
fail=0; n=0
check() { local l="$1"; shift; n=$((n + 1)); if out="$("$@" 2>&1)"; then echo "ok   $l"; else fail=$((fail + 1)); echo "FAIL $l: $(printf '%s' "$out" | tail -2 | tr '\n' ' ')"; fi; }
has() { local l="$1" pat="$2"; shift 2; n=$((n + 1)); out="$("$@" 2>&1)"
  if printf '%s' "$out" | grep -qE -- "$pat"; then echo "ok   $l"; else fail=$((fail + 1)); echo "FAIL $l: no /$pat/ in: $(printf '%s' "$out" | head -4 | tr '\n' ' ')"; fi; }
hasnot() { local l="$1" pat="$2"; shift 2; n=$((n + 1)); out="$("$@" 2>&1)"
  if printf '%s' "$out" | grep -qE -- "$pat"; then fail=$((fail + 1)); echo "FAIL $l: /$pat/ is there: $(printf '%s' "$out" | grep -E -- "$pat" | head -2 | tr '\n' ' ')"; else echo "ok   $l"; fi; }
now=$(date +%s)
echo started > "$tmp/r1.log"
mk() {   # mk <R1's needs (json list)>: a running step R1 (watch: sleep 77, log fresh), a step W1 waiting on the box, a ledger "demo"
  cat > "$PLANS_DIR/plans/demo.json" <<JSON
{"plan": "demo", "state": "running", "title": "demo", "body": "", "log": [], "next": "", "updated": $now,
 "steps": [{"id": "R1", "step": "runs here", "status": "running", "needs": $1, "watch": "sleep 77", "log": "$tmp/r1.log", "at": $now},
           {"id": "W1", "step": "waits for the box", "status": "waiting", "waits": ["box"], "note": "box busy", "at": $now}]}
JSON
}
stale() { python3 "$T/bin/turn-end.py" --stale; }
(exec -a 'sleep 77' sleep 77) 2> /dev/null & pids="$pids $!"; disown
sleep 0.3
# a process named job-q: the example project reads the box as busy while one runs
(exec -a 'sleep 78 job-q' sleep 78) 2> /dev/null & pids="$pids $!"; disown
sleep 0.3
mk '["box"]'
hasnot 'a running step that holds the box: a wait on it counts' 'W1 waits on the build box, but nothing is running there' stale
has 'the use line says what runs there and what waits' 'the build box: runs demo R1; waiting on it: demo W1' P running
mk '["local"]'
has 'nothing holds the box: the Stop hook blocks the wait' 'demo W1 waits on the build box, but nothing is running there' stale
has 'the use line names it' 'the build box: nothing runs; waiting on it: demo W1 \(WAITS ON NOTHING\)' P running
has 'plans.py running says it' 'WAIT ON NOTHING: demo W1 waits on the build box' P running
has 'plans.py show says it' 'WAIT ON NOTHING: demo W1 waits on the build box' P show demo
has 'the wake says it when armed' 'demo W1 waits on the build box, but nothing is running there' perl -e 'alarm 4; exec @ARGV' python3 "$T/bin/plans.py" wake --max 0.01
check 'the wait said again' P wait demo W1 box 'still waiting: the box is held by something unowned'
hasnot 'a wait said again no longer blocks' 'W1 waits on the build box, but nothing is running there' stale
has 'but it is still shown (running)' 'WAIT ON NOTHING: demo W1' P running
check 'a new wait (another why, other machine) is a first one: pending first' P set demo W1 pending 'start it'
check 'wait on the box again, as a first wait' P wait demo W1 box 'waits again'
has 'a first wait on an idle machine blocks again' 'demo W1 waits on the build box, but nothing is running there' stale
mk '["local"]'; python3 - <<PY
import json,os
p=os.environ['PLANS_DIR']+'/plans/demo.json'; L=json.load(open(p)); L['steps'][1]['waits']=['demo:R1']; json.dump(L,open(p,'w'))
PY
hasnot 'a wait on a plan step is unchanged' 'nothing is running there' stale
mk '[]'; python3 - <<PY
import json,os
p=os.environ['PLANS_DIR']+'/plans/demo.json'; L=json.load(open(p)); L['steps'][0]['owns']=['boxjob:x']; json.dump(L,open(p,'w'))
PY
hasnot 'a job it owns on the machine (kind starts with its name) holds it' 'nothing is running there' stale
mk '["box"]'; python3 - <<PY
import json,os
p=os.environ['PLANS_DIR']+'/plans/demo.json'; L=json.load(open(p)); L['steps'][0]['watch']='no-such-process-zz'; json.dump(L,open(p,'w'))
PY
has 'a step whose process is gone holds nothing' 'demo W1 waits on the build box, but nothing is running there' stale
echo "$n checks, $fail failed"
[ "$fail" = 0 ]

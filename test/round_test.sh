#!/bin/bash
# round_test.sh - A ROUND HOLDS ITS MACHINE ALONE (a recording or training round): a step marked as a round (plans.py round) holds
# its machine (ROUND_MACHINES) exclusively - no OTHER step holding the same machine is set running while it runs. A temporary plans
# folder, the example project with ROUND_MACHINES = ('box',), a fake live process for the running round.
set -uo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"; pids=""
trap 'for p in $pids; do kill "$p" 2> /dev/null; done; rm -rf "$tmp"' EXIT
export PLANS_DIR="$tmp/root/.workbench"; mkdir -p "$PLANS_DIR/plans"
cp "$T/examples/plan_project.py" "$PLANS_DIR/plan_project.py"
echo "ROUND_MACHINES = ('box',)" >> "$PLANS_DIR/plan_project.py"
P() { python3 "$T/bin/plans.py" "$@"; }
fail=0; n=0
check() { local l="$1"; shift; n=$((n + 1)); if out="$("$@" 2>&1)"; then echo "ok   $l"; else fail=$((fail + 1)); echo "FAIL $l: $(printf '%s' "$out" | tail -2 | tr '\n' ' ')"; fi; }
has() { local l="$1" pat="$2"; shift 2; n=$((n + 1)); out="$("$@" 2>&1)"
  if printf '%s' "$out" | grep -qE -- "$pat"; then echo "ok   $l"; else fail=$((fail + 1)); echo "FAIL $l: no /$pat/ in: $(printf '%s' "$out" | head -4 | tr '\n' ' ')"; fi; }
hasnot() { local l="$1" pat="$2"; shift 2; n=$((n + 1)); out="$("$@" 2>&1)"
  if printf '%s' "$out" | grep -qE -- "$pat"; then fail=$((fail + 1)); echo "FAIL $l: /$pat/ is there: $(printf '%s' "$out" | grep -E -- "$pat" | head -2 | tr '\n' ' ')"; else echo "ok   $l"; fi; }
now=$(date +%s); echo started > "$tmp/r1.log"; echo started > "$tmp/p1.log"; echo started > "$tmp/p2.log"
mk() {   # a running step R1 on the box (watch: sleep 77, log fresh), P1 pending on the box, P2 pending on local
  cat > "$PLANS_DIR/plans/demo.json" <<JSON
{"plan": "demo", "state": "running", "title": "demo", "body": "", "log": [], "next": "", "updated": $now,
 "steps": [{"id": "R1", "step": "records here", "status": "running", "needs": ["box"], "watch": "sleep 77", "log": "$tmp/r1.log", "at": $now},
           {"id": "P1", "step": "trains on the box", "status": "pending", "needs": ["box"], "watch": "sleep 77", "log": "$tmp/p1.log", "at": $now},
           {"id": "P2", "step": "runs on local", "status": "pending", "needs": ["local"], "watch": "sleep 77", "log": "$tmp/p2.log", "at": $now}]}
JSON
}
(exec -a 'sleep 77' sleep 77) 2> /dev/null & pids="$pids $!"; disown
sleep 0.3
mk
check 'the control: R1 not a round, P1 is set running on the box' P set demo P1 running 'first'
check 'and back to pending' P set demo P1 pending
check 'round demo R1 marks it' P round demo R1
has 'the ledger says it is a round' '"round": true' grep -o '"round": true' "$PLANS_DIR/plans/demo.json"
has 'a running round holds the box: P1 is not set running' 'is a round running there' P set demo P1 running
check 'a step needing a different machine is set running fine' P set demo P2 running
check 'round demo R1 off clears it' P round demo R1 off
hasnot 'the ledger no longer says round' '"round"' grep -o '"round"' "$PLANS_DIR/plans/demo.json"
check 'and P1 is set running again' P set demo P1 running 'after off'
check 'round demo R1 again' P round demo R1
python3 - <<PY
import json, os
p = os.environ['PLANS_DIR'] + '/plans/demo.json'; L = json.load(open(p))
L['steps'][0]['watch'] = 'no-such-process-zz'; json.dump(L, open(p, 'w'))
PY
check 'a round whose watch process is not alive does not block' P set demo P1 running 'dead watch'
echo "$n checks, $fail failed"
[ "$fail" = 0 ]
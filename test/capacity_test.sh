#!/bin/bash
# capacity_test.sh - A RUNNING STEP HOLDS A PLACE ON ITS MACHINE (the person 2026-12-19: "it's a machine with resources"; with an agent
# on the Mac, SHARED let the Stop hook offer the next Mac step, and the next, the whole queue a turn at a time). CAPACITY says how many
# steps a machine holds at once (default 1). A temporary plans folder, the example project, a fake live process for the running step.
set -uo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"; pids=""
trap 'for p in $pids; do kill "$p" 2> /dev/null; done; rm -rf "$tmp"' EXIT
export PLANS_DIR="$tmp/root/.workbench"; mkdir -p "$PLANS_DIR/plans"
fail=0; n=0
has() { local l="$1" pat="$2"; shift 2; n=$((n + 1)); out="$("$@" 2>&1)"
  if printf '%s' "$out" | grep -qE -- "$pat"; then echo "ok   $l"; else fail=$((fail + 1)); echo "FAIL $l: no /$pat/ in: $(printf '%s' "$out" | head -4 | tr '\n' ' ')"; fi; }
hasnot() { local l="$1" pat="$2"; shift 2; n=$((n + 1)); out="$("$@" 2>&1)"
  if printf '%s' "$out" | grep -qE -- "$pat"; then fail=$((fail + 1)); echo "FAIL $l: /$pat/ is there: $(printf '%s' "$out" | grep -E -- "$pat" | head -2 | tr '\n' ' ')"; else echo "ok   $l"; fi; }
now=$(date +%s); echo started > "$tmp/r1.log"
(exec -a 'sleep 79' sleep 79) 2> /dev/null & pids="$pids $!"; disown
# An armed wake, faked as the running step is: without one the Stop check says so first and hides what this test reads (it passed
# only on a machine whose own wake loop was running; CI has none).
(exec -a 'python3 plans.py wake' sleep 79) 2> /dev/null & pids="$pids $!"; disown
sleep 0.3
proj() { sed "s/^CAPACITY = .*/CAPACITY = $1/" "$T/examples/plan_project.py" > "$PLANS_DIR/plan_project.py"; }
mk() {   # mk <R1's status>: R1 on this machine (watch: sleep 79, log fresh), P1 and P2 pending on it
  cat > "$PLANS_DIR/plans/demo.json" <<JSON
{"plan": "demo", "state": "running", "title": "demo", "body": "", "log": [{"t": "00:00", "at": $((now + 5)), "text": "R1 runs"}], "next": "P1 next", "next_at": $((now + 5)), "updated": $now,
 "steps": [{"id": "R1", "step": "runs here", "status": "$1", "needs": ["local"], "watch": "sleep 79", "log": "$tmp/r1.log", "at": $now},
           {"id": "P1", "step": "first here", "status": "pending", "needs": ["local"], "at": $now},
           {"id": "P2", "step": "second here", "status": "pending", "needs": ["local"], "at": $now}]}
JSON
}
stale() { python3 "$T/bin/turn-end.py" --stale; }
proj "{'local': 1}"; mk pending
has 'the control: nothing runs, the machine is offered to one step' 'step (R1|P1) needs only this machine free' stale
mk running
hasnot 'a running step holds the only place: nothing else is offered' 'needs only this machine free' stale
proj "{'local': 2}"
has 'two places, one held: one step is offered the other' 'step P1 needs only this machine free' stale
hasnot 'and only one' 'step P2 needs only' stale
proj "{}"
hasnot 'no CAPACITY: a machine holds one step' 'needs only this machine free' stale
sed "s/^CAPACITY = .*/SHARED = ('local',)/" "$T/examples/plan_project.py" > "$PLANS_DIR/plan_project.py"
hasnot 'an older SHARED is two places, not endless' 'step P2 needs only' stale
echo "$n checks, $fail failed"
exit $((fail > 0))

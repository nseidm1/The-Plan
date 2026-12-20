#!/bin/bash
# lane_test.sh - THE AGENT LANE AND SPEND PER STEP. AGENT_LANE caps the subagent-run steps (an agent recorded, status running) at once
# across all plans: at the cap the Stop hook offers no further step and says so once in its state line, never blocking on it; 0 is no
# cap. plans.py spend appends entries to a step, show totals them, spend --day sums by model, and done with an agent and no spend warns.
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
now=$(date +%s); echo started > "$tmp/a1.log"; echo started > "$tmp/a2.log"
(exec -a 'python3 plans.py wake' sleep 79) 2> /dev/null & pids="$pids $!"; disown
sleep 0.3
proj() { { sed "s/^CAPACITY = .*/CAPACITY = {'local': 5}/; s/^AGENT_LANE = .*/AGENT_LANE = $1/" "$T/examples/plan_project.py"; } > "$PLANS_DIR/plan_project.py"; }
# A1, A2: two agent steps running (a fresh log, agent recorded, no process to match: an agent is a session); P1, P2: pending on the machine
cat > "$PLANS_DIR/plans/demo.json" <<JSON
{"plan": "demo", "state": "running", "title": "demo", "body": "", "log": [{"t": "00:00", "at": $((now + 5)), "text": "A1 runs"}], "next": "P1 next", "next_at": $((now + 5)), "updated": $now,
 "steps": [{"id": "A1", "step": "agent one", "status": "running", "needs": ["local"], "agent": {"repo": "", "branch": "", "base": "main"}, "agent_id": "agent-aaaaaa", "agent_at": $now, "log": "$tmp/a1.log", "at": $now},
           {"id": "A2", "step": "agent two", "status": "running", "needs": ["local"], "agent": {"repo": "", "branch": "", "base": "main"}, "agent_id": "agent-bbbbbb", "agent_at": $now, "log": "$tmp/a2.log", "at": $now},
           {"id": "P1", "step": "first here", "status": "pending", "needs": ["local"], "at": $now},
           {"id": "P2", "step": "second here", "status": "pending", "needs": ["local"], "at": $now}]}
JSON
stale() { python3 "$T/bin/turn-end.py" --stale; }
line() { python3 "$T/bin/turn-end.py" --line; }
proj 0
has 'no AGENT_LANE: the next step is offered beside two agents' 'step P1 needs only this machine free' stale
hasnot 'no AGENT_LANE: no lane note' 'agent lane' line
proj 3
has 'two of three places used: the next step is offered' 'step P1 needs only this machine free' stale
hasnot 'two of three: no lane note' 'agent lane' line
proj 2
hasnot 'lane full at 2/2: nothing is offered' 'needs only this machine free' stale
has 'lane full: the state line says so once, with the count' 'agent lane full \(2/2\): 2 workable' line
n=$((n + 1)); c="$(line | grep -o 'agent lane full' | wc -l | tr -d ' ')"; if [ "$c" = 1 ]; then echo "ok   said once"; else fail=$((fail + 1)); echo "FAIL said $c times"; fi
n=$((n + 1)); echo '{}' | python3 "$T/bin/turn-end.py" > "$tmp/hook.out" 2>&1; if ! grep -q '"decision": "block"' "$tmp/hook.out" || grep -q 'needs only' "$tmp/hook.out"; then echo "ok   the lane note does not block by itself"; else fail=$((fail + 1)); echo "FAIL blocked: $(head -c 300 "$tmp/hook.out")"; fi
has 'the note rides the hook message' 'agent lane full' cat "$tmp/hook.out"
# an agent that ended frees its place
python3 - "$PLANS_DIR/plans/demo.json" <<'PY'
import json, sys
p = sys.argv[1]; L = json.load(open(p)); L['steps'][1]['agent_ended'] = 1; json.dump(L, open(p, 'w'))
PY
has 'an ended agent frees a place: offered again' 'step P1 needs only this machine free' stale
# ---- SPEND
P() { python3 "$T/bin/plans.py" "$@" < /dev/null; }
has 'spend appends an entry' 'A1: spend \$0.40 over 1 entry' P spend demo A1 0.40 --tokens 1200 --model sonnet
has 'a second entry (a Haiku call) adds to the total' 'A1: spend \$0.45 over 2 entries' P spend demo A1 0.05 --model haiku
has 'show prints the step total' 'A1 +running.*spend \$0.45' P show demo
has 'the entry keeps tokens and model' '"tokens": 1200' grep -A8 "\"spend\"" "$PLANS_DIR/plans/demo.json"
has 'a bad amount is refused' 'spend <plan>' P spend demo A1 lots
has 'spend --day: total' 'demo [0-9-]+: \$0.45 in total' P spend demo --day
has 'spend --day: by model' 'sonnet: \$0.40' P spend demo --day
has 'spend --day: other date has none' '\$0.00 in total' P spend demo --day 2001-01-01
P set demo A1 done "ok --no-code" > /dev/null 2>&1; P set demo A1 done "ok" --no-code > /dev/null 2>&1
has 'spend --day: the mean per done step' 'mean per done step: \$0.45 over 1 done' P spend demo --day
hasnot 'done with spend: no warning' 'no spend' P set demo A1 done "again" --no-code
python3 - "$PLANS_DIR/plans/demo.json" <<'PY'
import json, sys
p = sys.argv[1]; L = json.load(open(p)); L['steps'][1].pop('agent_ended'); json.dump(L, open(p, 'w'))
PY
has 'done with an agent and no spend: a one-line warning' 'A2 is set done with an agent recorded and no spend' P set demo A2 done "ok" --no-code
has 'and it is a warning, not a refusal: the step is done' 'A2 +done' P show demo
echo "$n checks, $fail failed"
exit $((fail > 0))

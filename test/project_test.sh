#!/bin/bash
# project_test.sh - A PROJECT FILE EXTENDS THE CORE, AND THE CORE STANDS WITHOUT ONE: examples/plan_project.py, loaded from a
# temporary plans folder, adds resources, an owned kind, a guard, a brief rule, a command, a watch, path prefixes and a landing
# note; with PLANS_PROJECT=none the same commands find none of them. Nothing outside the temporary folder is touched.
set -uo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
export PLANS_DIR="$tmp/root/.workbench"; mkdir -p "$PLANS_DIR"
cp "$T/examples/plan_project.py" "$PLANS_DIR/plan_project.py"
P() { python3 "$T/bin/plans.py" "$@"; }
fail=0; n=0
check() { local l="$1"; shift; n=$((n + 1)); if out="$("$@" 2>&1)"; then echo "ok   $l"; else fail=$((fail + 1)); echo "FAIL $l: $(printf '%s' "$out" | tail -2 | tr '\n' ' ')"; fi; }
refuse() { local l="$1"; shift; n=$((n + 1)); if out="$("$@" 2>&1)"; then fail=$((fail + 1)); echo "FAIL $l (not refused)"; else echo "ok   $l (refused)"; fi; }
has() { local l="$1" pat="$2"; shift 2; n=$((n + 1)); out="$("$@" 2>&1)"
  if printf '%s' "$out" | grep -qE -- "$pat"; then echo "ok   $l"; else fail=$((fail + 1)); echo "FAIL $l: no /$pat/ in: $(printf '%s' "$out" | head -3 | tr '\n' ' ')"; fi; }

R="$tmp/root/Demo"; mkdir -p "$R"; git -C "$R" init -q -b main
git -C "$R" config user.email test@example.invalid; git -C "$R" config user.name Test
echo hi > "$R/a.txt"; git -C "$R" add -A; git -C "$R" commit -q -m 'First'
check 'new' P new demo draft 'Demo' --repos Demo
check 'add' P add demo J1 'build on the box' --needs box
check 'add' P add demo L1 'work here' --needs local
check 'needs a project resource' P needs demo J1 box
refuse 'needs a resource no project names' env PLANS_PROJECT=none python3 "$T/bin/plans.py" needs demo J1 box
check 'owns a project kind' P owns demo J1 job:job-zz
refuse 'that kind without the project' env PLANS_PROJECT=none python3 "$T/bin/plans.py" owns demo J1 job:job-zz
check 'paths with the project prefix' P paths demo J1 box:out/zz
has 'the path prefix is the project'"'"'s' 'not a path under root$' env PLANS_PROJECT=none python3 "$T/bin/plans.py" paths demo J1 box:out/zz
printf 'Do it.\n' > "$tmp/task.md"
check 'brief' P brief demo L1 --task "$tmp/task.md" --log "$tmp/l1.log" --tier local --machine local
has 'the brief carries the project rule' '^THE BOX: long jobs run on the box \(local is' cat "$PLANS_DIR/scratch/briefs/demo-L1.md"
check 'watch (a subagent)' P watch demo L1 --agent none --log "$tmp/l1.log"
check 'agent' P agent demo L1 agent-0001
echo 'not now' > "$PLANS_DIR/HOLD"
has 'the guard refuses set running' 'L1 is not set running: this machine is held \(not now\)' P set demo L1 running
has 'the Stop hook says so' '^HOLD: this machine is held' python3 "$T/bin/turn-end.py" --stale
rm "$PLANS_DIR/HOLD"
echo started > "$tmp/l1.log"
check 'set running once clear' P set demo L1 running
has 'a watch the project adds' 'J1' sh -c "python3 '$T/bin/plans.py' watch demo J1 --job job-zz --log '$tmp/j1.log' && python3 '$T/bin/plans.py' show demo"
has 'a command the project adds' 'no job runs on the box|does not answer' P jobs
has 'no such command without it' 'every plan, one line each' env PLANS_PROJECT=none python3 "$T/bin/plans.py" jobs
has 'the land note' 'changes vendor/' sh -c "printf 'vendor/x\n' | python3 '$T/bin/projectfile.py' land-notes Demo work/x main"
check 'no land window named' test -z "$(python3 "$T/bin/projectfile.py" land-window Demo)"
check 'confirm' P confirm demo 'Go.'
check 'state running' P state demo running
has 'idle work is named with the project label' 'step J1 needs only the build box free' python3 "$T/bin/turn-end.py" --stale
has 'a wait names the project resources' 'wait on is box [|] local [|] person' P wait demo J1 cloud 'why'
check 'plan files in a plans folder of their own need no adopting' sh -c "! python3 '$T/bin/turn-end.py' --stale | grep -q adopt"

echo "$n checks, $fail failed"
[ "$fail" = 0 ]

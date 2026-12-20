#!/bin/bash
# route_test.sh - CODE ROUTE: the project's CODE_ROUTE sentence is a rule of every agent brief, a step with a landed commit is not set done
# unless its result says how the code was written ('code by: route' or 'code by: hand, because ...'), and show counts both. With no
# CODE_ROUTE the core is unchanged. Temporary plans folder only.
set -uo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
export PLANS_DIR="$tmp/root/.workbench"; mkdir -p "$PLANS_DIR"
printf "CODE_ROUTE = 'run route.sh --thinking low (a local model; tunnel: ssh -fN -L 1:1:1 host), specs like specs/*.txt.'\n" > "$PLANS_DIR/plan_project.py"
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
for i in 1 2 3 4; do check "add C$i" P add demo C$i "step $i" --needs person; done
printf 'Do it.\n' > "$tmp/task.md"
check 'brief' P brief demo C1 --task "$tmp/task.md" --log "$tmp/c1.log" --tier local --machine mac
has 'the brief carries the code route rule' "^CODE ROUTE: run route.sh --thinking low .*Your report says 'code by: route' or 'code by: hand, because <why>' for each change" cat "$PLANS_DIR/scratch/briefs/demo-C1.md"
refuse 'a landed commit and no code by: in the result' P set demo C1 done 'did it' --commit abc1234
has 'the refusal says what to add' "code by: route.*code by: hand, because <why>.*--no-code" sh -c "python3 '$T/bin/plans.py' set demo C1 done 'did it' --commit abc1234 2>&1"
refuse 'landed <sha> in the result and no code by:' P set demo C1 done 'landed abc1234 and tested'
check 'code by: route' P set demo C1 done 'landed abc1234; code by: route' --commit abc1234
check 'code by: hand with its why' P set demo C2 done 'landed bcd2345; code by: hand, because it edits the engine core' --commit bcd2345
check 'two changes, both said' P set demo C3 done 'landed cde3456; code by: route; code by: route' --commit cde3456
check 'a step with no code is exempt by --no-code' P set demo C4 done 'a measurement only' --no-code
check 'a step with no commit needs no statement' P add demo C5 'step 5' --needs person
check 'done with no commit' P set demo C5 done 'looked, nothing to change'
has 'show counts route and hand' 'code by: route 3, hand 1' P show demo
# with no CODE_ROUTE the core is unchanged
rm "$PLANS_DIR/plan_project.py"
check 'add (no project)' P add demo C6 'step 6' --needs person
check 'no CODE_ROUTE: a landed commit needs no statement' P set demo C6 done 'landed 1234567' --commit 1234567
n=$((n + 1)); if grep -q 'CODE ROUTE' <(P show demo); then fail=$((fail + 1)); echo 'FAIL show counts without a route'; else echo 'ok   show has no count without a route'; fi
echo "$n checks, $fail failed"
[ "$fail" = 0 ]

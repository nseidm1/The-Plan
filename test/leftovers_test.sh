#!/bin/bash
# leftovers_test.sh - TWO HYGIENE GAPS, IN TEMPORARY FOLDERS ONLY: (1) a wait loop an agent left behind (a backgrounded until-loop on
# the step's log) is reported by agent-ended, refuses set done while alive, and set done passes once it is stopped; (2) a worktree no
# open step owns is listed by the Stop hook's stale checks, and one a step owns is not.
set -uo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"; trap 'kill $LP 2>/dev/null; rm -rf "$tmp"' EXIT
export PLANS_DIR="$tmp/root/.workbench"; mkdir -p "$PLANS_DIR"
P() { python3 "$T/bin/plans.py" "$@"; }
fail=0; n=0
ok() { n=$((n + 1)); echo "ok   $1"; }
bad() { n=$((n + 1)); fail=$((fail + 1)); echo "FAIL $1"; }
R="$tmp/root/Demo"; mkdir -p "$R"; git -C "$R" init -q -b main
git -C "$R" config user.email t@example.invalid; git -C "$R" config user.name T
echo hi > "$R/a.txt"; git -C "$R" add -A; git -C "$R" commit -q -m First
P new demo draft 'A demo plan' --repos Demo > /dev/null; P add demo S1 'first' --needs person > /dev/null; P confirm demo 'Yes, go.' > /dev/null; P state demo running > /dev/null
mkdir -p "$tmp/logs"; echo start > "$tmp/logs/s1.log"; echo task > "$tmp/task.md"
P brief demo S1 --task "$tmp/task.md" --log "$tmp/logs/s1.log" --tier local --machine none > /dev/null
P watch demo S1 --agent none --log "$tmp/logs/s1.log" > /dev/null
P agent demo S1 agent-0001 > /dev/null; P set demo S1 running > /dev/null

# (1) a fake wait loop on the step's log
bash -c "until grep -q NEVER-COMES $tmp/logs/s1.log; do sleep 1; done" &
LP=$!; sleep 1
out="$(P agent-ended agent-0001 'done' 2>&1)"
if printf '%s' "$out" | grep -q "WAIT LOOPS LEFT.*pid $LP"; then ok 'agent-ended reports the wait loop with its pid'; else bad "agent-ended report: $out"; fi
if out="$(P set demo S1 done 'wrote it' 2>&1)"; then bad 'set done should refuse while the loop is alive'; else printf '%s' "$out" | grep -q "pid $LP" && ok 'set done refuses while the loop is alive' || bad "refusal lacks the pid: $out"; fi
if python3 "$T/bin/turn-end.py" --stale 2>&1 | grep -q "wait loop pid $LP"; then ok 'the Stop hook names the loop of an ended agent'; else bad 'the Stop hook did not name the loop'; fi
kill $LP; wait $LP 2>/dev/null; sleep 1
if out="$(P set demo S1 done 'wrote it' 2>&1)"; then ok 'set done passes once the loop is stopped'; else bad "set done after stop: $out"; fi

# (1b) a loop released with a reason does not refuse
echo s > "$tmp/logs/s2.log"; P add demo S2 'second' --needs person > /dev/null; P brief demo S2 --task "$tmp/task.md" --log "$tmp/logs/s2.log" --tier local --machine none > /dev/null
bash -c "until grep -q NEVER $tmp/logs/s2.log; do sleep 1; done" &
LP=$!; sleep 1
P release demo S2 "pid:$LP" 'kept on purpose' > /dev/null
if P set demo S2 done 'x' > /dev/null 2>&1; then ok 'a released loop does not refuse set done'; else bad 'a released loop refused'; fi
kill $LP; wait $LP 2>/dev/null

# (2) worktrees: one unowned, one owned by an open step
mkdir -p "$tmp/root/.worktrees"
git -C "$R" worktree add -q -b work/free "$tmp/root/.worktrees/free/Demo"
git -C "$R" worktree add -q -b work/mine "$tmp/root/.worktrees/mine/Demo"
echo y > "$tmp/root/.worktrees/free/Demo/c.txt"; git -C "$tmp/root/.worktrees/free/Demo" add c.txt; git -C "$tmp/root/.worktrees/free/Demo" commit -qm 'one of its own'
echo x > "$tmp/root/.worktrees/free/Demo/b.txt"
P add demo S3 'third' --needs person > /dev/null; P owns demo S3 worktree:mine > /dev/null
out="$(python3 "$T/bin/turn-end.py" --stale 2>&1)"
if printf '%s' "$out" | grep -q 'worktree free/Demo is owned by no step.*: 1 commit(s) of its own, uncommitted changes'; then ok 'an unowned worktree is listed, with its state'; else bad "unowned worktree not listed: $out"; fi
if printf '%s' "$out" | grep -q 'worktree mine/Demo'; then bad 'an owned worktree was listed'; else ok 'an owned worktree is not listed'; fi
echo "$n checks, $fail failed"; [ "$fail" = 0 ]

#!/bin/bash
# owns_test.sh - owns refuses refs that can never match a process: a <what> with whitespace (two pids in one string), a non-digit pid.
set -uo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
export PLANS_DIR="$tmp/root/.workbench"; mkdir -p "$PLANS_DIR"
P() { python3 "$T/bin/plans.py" "$@"; }
fail=0; n=0
ok() { n=$((n + 1)); echo "ok   $1"; }
bad() { n=$((n + 1)); fail=$((fail + 1)); echo "FAIL $1"; }
R="$tmp/root/Demo"; mkdir -p "$R"; git -C "$R" init -q -b main
git -C "$R" config user.email t@example.invalid; git -C "$R" config user.name T
echo hi > "$R/a.txt"; git -C "$R" add -A; git -C "$R" commit -q -m First
P new demo draft 'A demo plan' --repos Demo > /dev/null; P add demo S1 'first' --needs person > /dev/null; P confirm demo 'Yes, go.' > /dev/null; P state demo running > /dev/null

if ! P owns demo S1 'pid:1503 99359' > /dev/null 2>&1; then ok 'two pids in one string are refused'; else bad 'two pids in one string were accepted'; fi
J="$PLANS_DIR/plans/demo.json"
if ! grep -q 'pid:1503 99359' "$J"; then ok 'the refused ref is not recorded'; else bad 'the refused ref was recorded'; fi
if ! P owns demo S1 pid:abc > /dev/null 2>&1; then ok 'a non-digit pid is refused'; else bad 'a non-digit pid was accepted'; fi
if ! P owns demo S1 'worktree:a b' > /dev/null 2>&1; then ok 'a worktree name with a space is refused'; else bad 'a worktree name with a space was accepted'; fi
if P owns demo S1 'path:/tmp/Application Support/x' > /dev/null 2>&1; then ok 'a path with a space is accepted (macOS folders have them)'; else bad 'a path with a space was refused'; fi
if P owns demo S1 pid:1503 pid:99359 > /dev/null 2>&1; then ok 'two valid pid refs are accepted'; else bad 'two valid pid refs were refused'; fi
if grep -q 'pid:1503' "$J" && grep -q 'pid:99359' "$J"; then ok 'both valid pid refs are recorded'; else bad 'valid pid refs not recorded'; fi
if P owns demo S1 worktree:demo1 > /dev/null 2>&1 && grep -q 'worktree:demo1' "$J"; then ok 'a worktree ref is accepted and recorded'; else bad 'worktree ref refused or not recorded'; fi
echo "$n checks, $fail failed"; [ "$fail" = 0 ]

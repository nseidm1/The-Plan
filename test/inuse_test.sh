#!/bin/bash
# inuse_test.sh - what counts as work running in a worktree (bin/inuse.py, behind `plans.py inuse`, which wt.sh land asks first):
# a fake lsof process table for the reading rules, then real processes in a temp folder laid out as Public is.
#   bash test/inuse_test.sh   (exit 0: all pass)
set -uo pipefail
BIN="$(cd "$(dirname "$0")/../bin" && pwd)"
T="$(mktemp -d)"; pids=""
trap 'for p in $pids; do kill "$p" 2> /dev/null; done; rm -rf "$T"' EXIT
fails=0
check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fails=$((fails + 1)); fi; }
W=/x/.worktrees/ab
printf 'p100\ncsleep\nn%s/Repo\np200\ncother\nn/x/.worktrees/abc/Repo\np999999\ncgone\nn%s/Repo\np400\ncreader\nn/home\nn%s/Repo/f.txt\nn/x/.worktrees/ab\n' "$W" "$W" "$W" > "$T/table"
out="$(python3 "$BIN/inuse.py" "$W" "$T/table")"
check 'the FIRST block of the table is read (its working folder is in the worktree)' 'printf "%s\n" "$out" | grep -q "^100 sleep"'
check 'a pid that cannot be resolved is ignored' '! printf "%s\n" "$out" | grep -q "^300"'
check 'a sibling worktree whose name only starts the same (ab vs abc) is not this one' '! printf "%s\n" "$out" | grep -q "^200"'
check 'an open file inside the worktree counts, and the folder itself counts' 'printf "%s\n" "$out" | grep -q "^400 reader"'
check 'each process is named once' '[ "$(printf "%s\n" "$out" | wc -l | tr -d " ")" = 2 ]'
# real processes
P="$T/Public"; mkdir -p "$P/.workbench" "$P/.worktrees/w1/Repo" "$P/.worktrees/w2/Repo" "$P/other"
export PLANS_DIR="$P/.workbench"; unset PLANS_PROJECT
ask() { local o; o="$(python3 "$BIN/plans.py" inuse "$1" 2>&1)"; printf "%s\n" "$o"; }
said() { ask "$1" | grep -c "$2"; }
check 'a worktree nothing runs in is free' '[ "$(said w1 "nothing runs")" = 1 ]'
(cd "$P/.worktrees/w1/Repo" && exec sleep 60) & pids="$pids $!"
echo f > "$P/.worktrees/w2/Repo/f.txt"
(cd "$P/other" && exec sleep 60 < "$P/.worktrees/w2/Repo/f.txt") & pids="$pids $!"
sleep 1
check 'a process whose working folder is in the worktree holds it' '[ "$(said w1 "1 live process")" = 1 ]'
check 'a process with only an open file in the worktree holds it' '[ "$(said w2 "1 live process")" = 1 ]'
for p in $pids; do kill "$p" 2> /dev/null; done; wait 2> /dev/null; sleep 1
check 'once they are gone the worktrees are free' '[ "$(said w1 "nothing runs")" = 1 ] && [ "$(said w2 "nothing runs")" = 1 ]'
echo "$fails failed"; [ "$fails" = 0 ]

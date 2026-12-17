#!/bin/bash
# wt_test.sh - wt.sh's new, scratch, list, prune, land's refusal of a scratch worktree and WT_LAND_NOW's unqueue of the landing
# window, on throwaway repos in a temp folder laid out as Public is (Public/.workbench/wt.sh linking to Public/The-Plan/bin/wt.sh,
# Public/<repo>). Nothing outside the temp folder is touched. (A project's landing window is that project's own program, named in
# its project file: tested here with a fake one that records its arguments.)
#   bash test/wt_test.sh   (exit 0: all pass)
set -uo pipefail
BIN="$(cd "$(dirname "$0")/../bin" && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t GIT_CONFIG_GLOBAL=/dev/null
P="$T/Public"; mkdir -p "$P/.workbench" "$P/Repo" "$P/Other"; mkdir -p "$P/The-Plan"; cp -R "$BIN" "$P/The-Plan/bin"; ln -s ../The-Plan/bin/wt.sh "$P/.workbench/wt.sh"
for r in Repo Other; do
  git -C "$P/$r" init -q -b main; printf 'build/\n' > "$P/$r/.gitignore"; echo a > "$P/$r/f.txt"
  git -C "$P/$r" add -A; git -C "$P/$r" commit -qm one
done
first="$(git -C "$P/Repo" rev-parse HEAD)"; echo b >> "$P/Repo/f.txt"; git -C "$P/Repo" commit -qam two
unset PLANS_DIR PLANS_PROJECT
wt() { bash "$P/.workbench/wt.sh" "$@"; }
fails=0
check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fails=$((fails + 1)); fi; }
W="$P/.worktrees"

wt scratch Repo base1 > "$T/out" 2>&1
check 'scratch makes a worktree on work/base1 and records it as scratch' \
  '[ -d "$W/base1/Repo" ] && [ -f "$W/base1/.scratch-Repo" ] && grep -q SCRATCH "$T/out" && [ "$(git -C "$W/base1/Repo" symbolic-ref --short HEAD)" = work/base1 ]'
check 'the record is outside the repo tree: no change in the worktree' '[ -z "$(git -C "$W/base1/Repo" status --porcelain)" ]'
mkdir -p "$W/base1/Repo/build"; head -c 2097152 /dev/zero > "$W/base1/Repo/build/app.bin"
wt new Repo real > /dev/null 2>&1
check 'new records nothing' '[ -d "$W/real/Repo" ] && [ ! -e "$W/real/.scratch-Repo" ]'
wt scratch Repo old "$first" > /dev/null 2>&1; mkdir -p "$W/old/Repo/build"; head -c 1048576 /dev/zero > "$W/old/Repo/build/x"
wt scratch Repo dirty > /dev/null 2>&1; echo c >> "$W/dirty/Repo/f.txt"
wt scratch Repo ahead > /dev/null 2>&1; echo d >> "$W/ahead/Repo/f.txt"; git -C "$W/ahead/Repo" commit -qam mine
wt scratch Repo stray > /dev/null 2>&1; echo e > "$W/stray/Repo/new.txt"
wt scratch Other elsewhere > /dev/null 2>&1

wt list Repo > "$T/list" 2>&1
check 'list shows a worktree'"'"'s build/ size and that it is scratch' 'grep -Eq "^work/base1: .*build/ [0-9.]+M, scratch" "$T/list"'
check 'list says a worktree with no build/, not scratch' 'grep -q "^work/real: .*no build/$" "$T/list"'

wt land Repo base1 "A title" > "$T/land" 2>&1; code=$?
check 'land refuses a scratch worktree' '[ $code = 1 ] && grep -q "is scratch" "$T/land" && [ -d "$W/base1/Repo" ]'

wt prune Repo > "$T/prune" 2>&1; code=$?
check 'prune exits 0' '[ $code = 0 ]'
check 'prune removes a clean scratch worktree, its branch and its record, saying what it freed' \
  '[ ! -e "$W/base1" ] && ! git -C "$P/Repo" rev-parse -q --verify refs/heads/work/base1 > /dev/null && grep -q "Pruned work/base1 .*freed 2 MB" "$T/prune"'
check 'and one cut from an older commit with no commit of its own' '[ ! -e "$W/old" ] && grep -q "Pruned work/old" "$T/prune"'
check 'it says the total' 'grep -q "Pruned 2 scratch worktree(s), freed 3 MB" "$T/prune"'
check 'a scratch worktree with a change is kept, saying why' '[ -d "$W/dirty/Repo" ] && grep -q "Kept .*dirty/Repo: it has changes" "$T/prune"'
check 'one with an untracked file is kept' '[ -d "$W/stray/Repo" ] && grep -q "Kept .*stray/Repo: it has changes" "$T/prune"'
check 'one with a commit of its own is kept, branch and all' '[ -d "$W/ahead/Repo" ] && git -C "$P/Repo" rev-parse -q --verify refs/heads/work/ahead > /dev/null && grep -q "Kept .*ahead/Repo: work/ahead has commits" "$T/prune"'
check 'a worktree not made by scratch is never looked at' '[ -d "$W/real/Repo" ] && ! grep -q real "$T/prune"'
check 'prune <repo> leaves another repo'"'"'s scratch alone' '[ -d "$W/elsewhere/Other" ]'
wt prune > "$T/prune2" 2>&1
check 'prune with no repo takes every repo'"'"'s' '[ ! -e "$W/elsewhere" ] && grep -q "Pruned work/elsewhere" "$T/prune2" && [ -d "$W/dirty/Repo" ] && [ -d "$W/real/Repo" ]'
git -C "$W/dirty/Repo" checkout -q -- f.txt
wt drop Repo dirty > /dev/null 2>&1
check 'drop takes a scratch worktree back with its record' '[ ! -e "$W/dirty" ]'

# (A landing that lands at once - WT_LAND_NOW=1, or any landing that gets through - must take its name off the landing
# window's queue, or the window program lands it again later: the project file names a window program that records its
# arguments, and the landing unqueues the name.)
printf 'import sys; open("%s", "a").write(" ".join(sys.argv[1:]) + "\\n")\n' "$T/rsi-args" > "$T/rsi.py"
printf 'LAND_WINDOW = {"Repo": "%s"}\n' "$T/rsi.py" > "$T/plan_project.py"
export PLANS_PROJECT="$T/plan_project.py"
wt new Repo unqueued > /dev/null 2>&1
echo change > "$W/unqueued/Repo/new.txt"
git -C "$W/unqueued/Repo" add -A; git -C "$W/unqueued/Repo" commit -qm "The change"
WT_LAND_NOW=1 wt land Repo unqueued "A title" > "$T/landnow" 2>&1; code=$?
check 'WT_LAND_NOW=1 lands at once, with a landing window named in the project file' \
  '[ $code = 0 ] && [ "$(git -C "$P/Repo" log -1 --format=%s)" = "A title" ]'
check 'the landing unqueues its name from the landing window' '[ -f "$T/rsi-args" ] && grep -qx "unqueue unqueued" "$T/rsi-args"'
unset PLANS_PROJECT

[ "$fails" = 0 ] && echo "all passed" || echo "$fails failed"
exit $((fails > 0))

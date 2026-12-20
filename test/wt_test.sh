#!/bin/bash
# wt_test.sh - wt.sh's new, scratch, list, prune, land's refusal of a scratch worktree and WT_LAND_NOW's unqueue of the landing
# window, on throwaway repos in a temp folder laid out as Public is (Public/.workbench/wt.sh linking to Public/The-Plan/bin/wt.sh,
# Public/<repo>). Nothing outside the temp folder is touched. (A project's landing window is that project's own program, named in
# its project file: tested here with a fake one that records its arguments.)
#   bash test/wt_test.sh   (exit 0: all pass)
set -uo pipefail
# (a landing runs this suite with WT_LAND_NOW=1 in its environment; the queued-landing checks below need it unset, 2026-12-19)
unset WT_LAND_NOW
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
export WT_DERIVED="$T/derived"; mkdir -p "$WT_DERIVED"

# (A CMAKE BUILD DIR is never copied into a new worktree, whichever folder its cache names: a copy fails to build. 2026-12-19)
mkdir -p "$P/.workbench/commits/Repo" "$P/Repo/bstale" "$P/Repo/bgood"
printf 'CMAKE_HOME_DIRECTORY:INTERNAL=%s\n' "$P/.worktrees/other/Repo" > "$P/Repo/bstale/CMakeCache.txt"
printf 'CMAKE_HOME_DIRECTORY:INTERNAL=%s\n' "$P/Repo" > "$P/Repo/bgood/CMakeCache.txt"
printf 'copy bstale\ncopy bgood\n' > "$P/.workbench/commits/Repo/LINKS.txt"
wt new Repo cmk > "$T/cmk" 2>&1
check 'a CMake build dir whose cache names another source dir is not copied, and it says so' \
  '[ ! -e "$W/cmk/Repo/bstale" ] && grep -q "skipped bstale" "$T/cmk"'
check 'nor one whose cache names this repo (a copy would point at main)' '[ ! -e "$W/cmk/Repo/bgood" ] && grep -q "skipped bgood" "$T/cmk"'
git -C "$P/Repo" worktree remove --force "$W/cmk/Repo"; git -C "$P/Repo" branch -q -D work/cmk; rm -rf "$W/cmk" "$P/.workbench/commits" "$P/Repo/bstale" "$P/Repo/bgood"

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

# (DERIVEDDATA OF A REMOVED WORKTREE, WTDERIVEDDATA: a DerivedData folder whose WorkspacePath is inside the removed
# worktree and no longer exists goes; one naming a workspace that still exists, or another worktree sharing the
# name's prefix, stays.)
wt scratch Repo dd > /dev/null 2>&1
mkdir -p "$WT_DERIVED/A" "$WT_DERIVED/B" "$WT_DERIVED/C" "$P/Repo/ios/Runner.xcworkspace"
python3 - "$WT_DERIVED" "$W" "$P" <<'PY'
import sys, plistlib
d, w, p = sys.argv[1], sys.argv[2], sys.argv[3]
for name, wp in (("A", w + "/dd/Repo/ios/Runner.xcworkspace"),
                 ("B", p + "/Repo/ios/Runner.xcworkspace"),
                 ("C", w + "/ddx/Repo/x.xcworkspace")):
    with open(d + "/" + name + "/info.plist", "wb") as f:
        plistlib.dump({"WorkspacePath": wp}, f)
PY
wt drop Repo dd > /dev/null 2>&1
check 'drop removes a DerivedData folder built from the removed worktree' '[ ! -e "$WT_DERIVED/A" ]'
check 'and keeps one whose workspace still exists' '[ -e "$WT_DERIVED/B" ]'
check 'and one naming another worktree that shares the name prefix' '[ -e "$WT_DERIVED/C" ]'
rm -rf "$WT_DERIVED/B" "$WT_DERIVED/C"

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

# (A QUEUED LANDING THAT IS REFUSED SAYS WHAT COMPLETES IT, 2026-12-18: wt.sh land printed the window program's "refused" and stopped,
# leaving a person to find that the program's own `land` retries a refused landing. A fake window program that answers `window` with
# exit 4 (queued behind others) and `land` with a refusal, as the real one does.)
cat > "$T/rsi2.py" <<PYEOF
import sys
a = sys.argv[1:]
if a[0] == 'window': print('Queued behind 1 earlier landing(s), no pass running: landing them in order now (rsi.py land).'); sys.exit(4)
if a[0] == 'land': print('{"queued": ["queuedref"], "refused": "exit 1: does not land cleanly"}'); sys.exit(1)
sys.exit(0)
PYEOF
printf 'LAND_WINDOW = {"Other": "%s"}\n' "$T/rsi2.py" > "$T/plan_project2.py"
export PLANS_PROJECT="$T/plan_project2.py"
wt new Other queuedref > /dev/null 2>&1
echo change > "$W/queuedref/Other/new.txt"; git -C "$W/queuedref/Other" add -A; git -C "$W/queuedref/Other" commit -qm "The change"
wt land Other queuedref "A title" > "$T/queued" 2>&1; code=$?
check 'a queued landing the window program refuses: nonzero, and the branch is kept' '[ $code != 0 ] && [ -d "$W/queuedref/Other" ]'
check 'it says the landing is still queued, that the window program'"'"'s `land` completes it, and how to drop it' \
  'grep -q "still queued" "$T/queued" && grep -q "rsi2.py land" "$T/queued" && grep -q "rsi2.py unqueue queuedref" "$T/queued"'
unset PLANS_PROJECT

# (THE BODY FILE LEFT BEHIND, 2026-12-18: a body file kept in .worktrees/<name>/ beside the checkout stopped the folder from being
# tidied after the landing: it stayed with just that file. A body file inside the landed worktree's own folder goes with it; one
# anywhere else is never touched.)
wt new Repo withbody > /dev/null 2>&1
echo change > "$W/withbody/Repo/body.txt"; git -C "$W/withbody/Repo" add -A; git -C "$W/withbody/Repo" commit -qm "The change"
printf 'Why it changed, in plain words.\n' > "$W/withbody/message.txt"
wt land Repo withbody "A title with a body" "$W/withbody/message.txt" > "$T/withbody" 2>&1; code=$?
check 'a landing with its body file kept in the worktree'"'"'s folder lands' '[ $code = 0 ] && [ "$(git -C "$P/Repo" log -1 --format=%s)" = "A title with a body" ]'
check 'the folder under .worktrees is tidied: the body file goes with it' '[ ! -e "$W/withbody" ]'
check 'the body reached the commit' 'git -C "$P/Repo" log -1 --format=%b | grep -q "Why it changed"'
mkdir -p "$T/elsewhere"; printf 'Kept outside.\n' > "$T/elsewhere/body.txt"
wt new Repo outbody > /dev/null 2>&1
echo change > "$W/outbody/Repo/o.txt"; git -C "$W/outbody/Repo" add -A; git -C "$W/outbody/Repo" commit -qm "The change"
wt land Repo outbody "A title, body elsewhere" "$T/elsewhere/body.txt" > "$T/outbody" 2>&1; code=$?
check 'a body file outside the repository and its worktree folder lands and is left where it is' '[ $code = 0 ] && [ -f "$T/elsewhere/body.txt" ] && [ ! -e "$W/outbody" ]'
(cd "$T/elsewhere" && python3 "$P/The-Plan/bin/public_text.py" message "$T/elsewhere/body.txt" > /dev/null 2>&1)
check 'public_text.py reads a message file from outside any repository' '[ $? = 0 ]'

# (EXTRA FILES LEFT IN THE WORKTREE'S FOLDER, 2026-12-18: files an agent put in .worktrees/<name>/ (msg.txt, body.txt, notes) that
# were not the landing's own body file kept the folder from being tidied. The folder goes with the landing; but a SIBLING repo's
# worktree under the same name, and its scratch record, are never touched.)
wt new Repo extras > /dev/null 2>&1
echo change > "$W/extras/Repo/x.txt"; git -C "$W/extras/Repo" add -A; git -C "$W/extras/Repo" commit -qm "The change"
printf 'title\n' > "$W/extras/msg.txt"; printf 'body\n' > "$W/extras/body.txt"
wt land Repo extras "A title with extras" > "$T/extras" 2>&1; code=$?
check 'a landing with extra files left in the worktree'"'"'s folder lands' '[ $code = 0 ] && [ "$(git -C "$P/Repo" log -1 --format=%s)" = "A title with extras" ]'
check 'the folder is removed with its extra files (msg.txt, body.txt)' '[ ! -e "$W/extras" ]'
wt new Repo twin > /dev/null 2>&1; wt new Other twin > /dev/null 2>&1
echo change > "$W/twin/Repo/y.txt"; git -C "$W/twin/Repo" add -A; git -C "$W/twin/Repo" commit -qm "The change"
printf 'x\n' > "$W/twin/msg.txt"
wt land Repo twin "A title with a twin" > "$T/twin" 2>&1; code=$?
check 'a sibling repo'"'"'s worktree of the same name survives the landing' '[ $code = 0 ] && [ -d "$W/twin/Other" ] && [ ! -e "$W/twin/Repo" ]'
check 'and the folder is kept while it is there' '[ -d "$W/twin" ]'

# (A ONE-WORD BRANCH MESSAGE IS NOT A TITLE, 2026-12-19: a branch whose only message was 'rename' landed with the title
# 'rename'. A blank title argument is refused; with no argument, the branch's newest subject lands only when it has at
# least two words.)
before="$(git -C "$P/Repo" log -1 --format=%s)"
wt new Repo oneword > /dev/null 2>&1
echo change > "$W/oneword/Repo/f.txt"
git -C "$W/oneword/Repo" add -A; git -C "$W/oneword/Repo" commit -qm "rename"
wt land Repo oneword > "$T/oneword" 2>&1; code=$?
check 'a one-word branch message is refused as a title, the branch stays' \
  '[ $code = 1 ] && grep -q "not a title" "$T/oneword" && [ -d "$W/oneword/Repo" ] && [ "$(git -C "$P/Repo" log -1 --format=%s)" = "$before" ]'
wt new Repo twowords > /dev/null 2>&1
echo change > "$W/twowords/Repo/f.txt"
git -C "$W/twowords/Repo" add -A; git -C "$W/twowords/Repo" commit -qm "Rename the thing"
wt land Repo twowords > "$T/twowords" 2>&1; code=$?
check 'a two-word branch message lands as the title' '[ $code = 0 ] && [ "$(git -C "$P/Repo" log -1 --format=%s)" = "Rename the thing" ]'
before="$(git -C "$P/Repo" log -1 --format=%s)"
wt new Repo emptytitle > /dev/null 2>&1
echo change > "$W/emptytitle/Repo/e.txt"
git -C "$W/emptytitle/Repo" add -A; git -C "$W/emptytitle/Repo" commit -qm "The change"
wt land Repo emptytitle "" > "$T/emptytitle" 2>&1; code=$?
check 'an empty title argument is refused, nothing lands' \
  '[ $code = 1 ] && grep -q "title is empty" "$T/emptytitle" && [ "$(git -C "$P/Repo" log -1 --format=%s)" = "$before" ]'

# (FAIL FAST AND BATCH LANDING, 2026-12-20: a wording refusal came only after an eight-minute check run, and each of several
# green branches paid for its own run. The repository's check here is a script that counts its runs in $T/runs and fails while
# $T/failcheck exists, printing what it was told to.)
mkdir -p "$P/.workbench/commits/Repo"
printf '#!/bin/bash\necho run >> "%s/runs"\nif [ -f "%s/failcheck" ]; then cat "%s/failcheck"; exit 1; fi\n' "$T" "$T" "$T" > "$P/.workbench/commits/Repo/check.sh"
runs() { [ -f "$T/runs" ] && wc -l < "$T/runs" | tr -d ' ' || echo 0; }
mkb() { wt new Repo "$1" > /dev/null 2>&1; printf '%s\n' "$2" > "$W/$1/Repo/$3"; git -C "$W/$1/Repo" add -A; git -C "$W/$1/Repo" commit -qm "The change"; }
rm -f "$T/runs"
mkb wordy x wordy.txt
wt land Repo wordy "WIP: not public" > "$T/wordy" 2>&1; code=$?
check 'a refused title is refused BEFORE the repository'"'"'s checks run' '[ $code = 1 ] && grep -q "not a public title" "$T/wordy" && [ "$(runs)" = 0 ]'
printf 'See /Users/someone/private/path for why.\n' > "$T/badbody.txt"
wt land Repo wordy "A plain title" "$T/badbody.txt" > "$T/wordy2" 2>&1; code=$?
check 'a body the public-text check refuses is refused before the checks run too' '[ $code = 1 ] && grep -q "NOT PUBLIC" "$T/wordy2" && [ "$(runs)" = 0 ] && [ -d "$W/wordy/Repo" ]'
wt land Repo wordy "A plain title" > "$T/wordy3" 2>&1; code=$?
check 'the same branch lands once the wording is fixed, with the checks run once' '[ $code = 0 ] && [ "$(runs)" = 1 ]'

# --batch: two green branches, one check run, one commit each with its own title and body
rm -f "$T/runs"; before="$(git -C "$P/Repo" rev-list --count HEAD)"
mkb ba 1 ba.txt; mkb bb 2 bb.txt
printf 'Adds the first thing\n\nIt lets the user do the first thing.\n' > "$W/ba/ba.land.txt"
printf 'Adds the second thing\n\nIt lets the user do the second thing.\n' > "$W/bb/bb.land.txt"
wt land --batch Repo "Fallback title" "$T/none" ba bb > "$T/batch" 2>&1; code=$?
check 'batch lands two branches with ONE check run' '[ $code = 0 ] && [ "$(runs)" = 1 ] && [ "$(git -C "$P/Repo" rev-list --count HEAD)" = $((before + 2)) ]'
check 'one commit per branch, each with its own title and body' \
  '[ "$(git -C "$P/Repo" log -2 --format=%s | tr "\n" "|")" = "Adds the second thing|Adds the first thing|" ] && git -C "$P/Repo" log -1 --format=%b | grep -q "second thing" && [ -f "$P/Repo/ba.txt" ] && [ -f "$P/Repo/bb.txt" ]'
check 'the landed worktrees and branches are gone, main not left half-merged' '[ ! -e "$W/ba" ] && [ ! -e "$W/bb" ] && ! git -C "$P/Repo" rev-parse -q --verify refs/heads/work/ba > /dev/null && [ -z "$(git -C "$P/Repo" status --porcelain)" ] && [ -z "$(ls -d "$W"/batch-* 2> /dev/null)" ]'

# --batch stops at the first branch that does not merge cleanly: the ones before it land, it is reported, the rest stay
rm -f "$T/runs"; before="$(git -C "$P/Repo" rev-list --count HEAD)"
mkb c1 one c1.txt; mkb c2 two clash.txt; mkb c3 three c3.txt
printf 'other\n' > "$P/Repo/clash.txt"; git -C "$P/Repo" add clash.txt; git -C "$P/Repo" commit -qm "Main touches the clash file"; before=$((before + 1))
wt land --batch Repo "Batch title" "$T/none" c1 c2 c3 > "$T/stop" 2>&1; code=$?
check 'batch stops at a branch that does not merge cleanly, landing the ones before it' \
  '[ $code = 1 ] && [ "$(git -C "$P/Repo" rev-list --count HEAD)" = $((before + 1)) ] && [ -f "$P/Repo/c1.txt" ] && [ ! -e "$W/c1" ]'
check 'it names the branch it stopped at; that one and the rest stay, and the check ran once' \
  'grep -q "Stopped at c2" "$T/stop" && [ -d "$W/c2/Repo" ] && [ -d "$W/c3/Repo" ] && [ "$(runs)" = 1 ] && [ -z "$(git -C "$P/Repo" status --porcelain)" ]'
wt drop Repo c2 > /dev/null 2>&1; git -C "$W/c2/Repo" reset -q --hard HEAD~1 2> /dev/null; wt drop Repo c2 > /dev/null 2>&1
git -C "$P/Repo" worktree remove --force "$W/c2/Repo" 2> /dev/null; git -C "$P/Repo" branch -q -D work/c2 2> /dev/null; rm -rf "$W/c2"

# --batch with a failing check lands nothing, exit 1, naming the branch whose paths the failure touches
printf 'FAILED in d2.txt: broken\n' > "$T/failcheck"; rm -f "$T/runs"; before="$(git -C "$P/Repo" rev-list --count HEAD)"
mkb d1 one d1.txt; mkb d2 two d2.txt
wt land --batch Repo "Batch title" "$T/none" d1 d2 > "$T/failb" 2>&1; code=$?
check 'batch with a failing check lands nothing and exits 1' \
  '[ $code = 1 ] && [ "$(git -C "$P/Repo" rev-list --count HEAD)" = "$before" ] && [ -d "$W/d1/Repo" ] && [ -d "$W/d2/Repo" ] && [ "$(runs)" = 1 ] && [ -z "$(ls -d "$W"/batch-* 2> /dev/null)" ]'
check 'it says which branch'"'"'s paths the failure names' 'grep -q "names paths of: d2" "$T/failb"'
rm -f "$T/failcheck"

# --batch: a wording refusal for one branch lands none of them, before any check runs; the scratch guard applies to each
rm -f "$T/runs"; before="$(git -C "$P/Repo" rev-list --count HEAD)"
printf 'WIP: bad\n\nBody.\n' > "$W/d1/d1.land.txt"
wt land --batch Repo "Batch title" "$T/none" d1 d2 > "$T/wordb" 2>&1; code=$?
check 'batch: one non-public title lands none, and no check runs' '[ $code = 1 ] && [ "$(runs)" = 0 ] && [ "$(git -C "$P/Repo" rev-list --count HEAD)" = "$before" ]'
wt scratch Repo sc1 > /dev/null 2>&1
wt land --batch Repo "Batch title" "$T/none" d2 sc1 > "$T/scb" 2>&1; code=$?
check 'batch refuses a scratch branch, landing none' '[ $code = 1 ] && grep -q "is scratch" "$T/scb" && [ "$(runs)" = 0 ] && [ -d "$W/d2/Repo" ]'
rm -rf "$P/.workbench/commits"

[ "$fails" = 0 ] && echo "all passed" || echo "$fails failed"
exit $((fails > 0))

#!/bin/bash
# guard_test.sh - THE MAIN CHECKOUT GUARD: wt.sh guard (the commit guard through bin/githooks, chained to the repo's own hooks),
# wt.sh land's sanctioned commit, a LINKS.txt "copy" line (a build output the worktree gets its own copy of), and
# bin/edit-guard.py (the Claude Code edit hook), on throwaway repos laid out as Public is. Nothing outside the temp folder is touched.
#   bash test/guard_test.sh   (exit 0: all pass)
set -uo pipefail
BIN="$(cd "$(dirname "$0")/../bin" && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t GIT_CONFIG_GLOBAL=/dev/null
P="$T/Public"; mkdir -p "$P/.workbench/commits/Repo" "$P/Repo/.myhooks" "$P/The-Plan"; cp -R "$BIN" "$P/The-Plan/bin"
ln -s ../The-Plan/bin/wt.sh "$P/.workbench/wt.sh"
git -C "$P/Repo" init -q -b main; printf 'build/\nlib\n' > "$P/Repo/.gitignore"; echo a > "$P/Repo/f.txt"
printf '#!/bin/bash\necho ran >> "%s/own-hook-ran"\n' "$T" > "$P/Repo/.myhooks/pre-commit"; chmod +x "$P/Repo/.myhooks/pre-commit"
git -C "$P/Repo" add -A; git -C "$P/Repo" commit -qm one; git -C "$P/Repo" config core.hooksPath .myhooks
mkdir -p "$P/Repo/build" "$P/Repo/lib"; echo main-engine > "$P/Repo/build/engine.so"; echo shared > "$P/Repo/lib/model.bin"
printf '# test\ncopy build\nlib\n' > "$P/.workbench/commits/Repo/LINKS.txt"
unset PLANS_DIR PLANS_PROJECT PLANS_MAIN_COMMIT
wt() { bash "$P/.workbench/wt.sh" "$@"; }
fails=0
check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fails=$((fails + 1)); fi; }
deny() { printf '{"tool_name":"Edit","tool_input":{"file_path":"%s"}}' "$1" | python3 "$P/The-Plan/bin/edit-guard.py" | grep -q '"deny"'; }

check 'not guarded at first' '[ "$(wt guard Repo status)" = "Repo: not guarded" ]'
check 'the edit guard lets an unguarded main checkout be edited' '! deny "$P/Repo/f.txt"'
wt guard Repo on > "$T/on" 2>&1
check 'guard on: guarded, and says its own hooks still run' '[ "$(wt guard Repo status)" = "Repo: guarded" ] && grep -q "its own hooks (.myhooks) still run" "$T/on"'
check 'guard on is idempotent: the chain still names the own hooks' 'wt guard Repo on > /dev/null && [ "$(git -C "$P/Repo" config plans.chainHooksPath)" = .myhooks ]'

echo b >> "$P/Repo/f.txt"
git -C "$P/Repo" commit -qam two > "$T/c1" 2>&1; code=$?
check 'a commit in the main checkout is refused, saying to use a worktree' '[ $code != 0 ] && grep -q "only receives landings" "$T/c1"'
rm -f "$T/own-hook-ran"
PLANS_MAIN_COMMIT=1 git -C "$P/Repo" commit -qam two > /dev/null 2>&1; code=$?
check 'PLANS_MAIN_COMMIT=1 lets it through, and the repo'"'"'s own hook still runs' '[ $code = 0 ] && [ -f "$T/own-hook-ran" ]'

wt new Repo w > "$T/new" 2>&1
D="$P/.worktrees/w/Repo"
check 'new copies a "copy" line and links the rest, and says so' 'grep -q "1 ignored build inputs linked, 1 build outputs copied" "$T/new"'
check 'the build output is a folder of its own, not a link' '[ -d "$D/build" ] && [ ! -L "$D/build" ] && [ "$(cat "$D/build/engine.so")" = main-engine ]'
echo worktree-engine > "$D/build/engine.so"
check 'a build in the worktree does not touch the main checkout'"'"'s' '[ "$(cat "$P/Repo/build/engine.so")" = main-engine ]'
check 'an input line stays a link' '[ -L "$D/lib" ]'

rm -f "$T/own-hook-ran"; echo c >> "$D/f.txt"
git -C "$D" commit -qam three > /dev/null 2>&1; code=$?
check 'a commit in a worktree is allowed, and the own hook runs there too' '[ $code = 0 ] && [ -f "$T/own-hook-ran" ]'
check 'the edit guard refuses a tracked file in the guarded main checkout' 'deny "$P/Repo/f.txt"'
check 'and a new file there' 'deny "$P/Repo/new/thing.txt"'
check 'but not a file git ignores there' '! deny "$P/Repo/build/engine.so"'
check 'nor a file in a worktree' '! deny "$D/f.txt"'
check 'nor a path outside any repository' '! deny "$P/.workbench/notes.md"'
printf '{"tool_name":"NotebookEdit","tool_input":{"notebook_path":"%s"}}' "$P/Repo/n.ipynb" | python3 "$P/The-Plan/bin/edit-guard.py" | grep -q '"deny"'
check 'a notebook in the main checkout is refused too' '[ $? = 0 ]'

wt land Repo w "Three" > "$T/land" 2>&1; code=$?
check 'wt.sh land commits on the guarded main checkout' '[ $code = 0 ] && [ "$(git -C "$P/Repo" log -1 --format=%s)" = Three ]'

wt guard Repo off > /dev/null 2>&1
check 'guard off restores the repo'"'"'s own hooks folder and unmarks it' '[ "$(git -C "$P/Repo" config core.hooksPath)" = .myhooks ] && [ -z "$(git -C "$P/Repo" config --get plans.guard)" ]'
echo d >> "$P/Repo/f.txt"
check 'after off a main checkout commit is allowed again' 'git -C "$P/Repo" commit -qam four > /dev/null 2>&1'
check 'and the edit guard lets it be edited' '! deny "$P/Repo/f.txt"'

[ $fails = 0 ] && echo "all passed" || echo "$fails FAILED"
exit $((fails > 0))

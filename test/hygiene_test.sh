#!/bin/bash
# hygiene_test.sh - THE COMMIT HYGIENE IS ENFORCED: the committed commit-msg hook refuses a message that is not fit for a
# public repository and accepts a plain one; the pre-commit hook refuses a file prettier would change; wt.sh land refuses
# a landing whose title or body is not public and lands one that is. Everything runs in a temporary folder.
set -uo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
fail=0; n=0
ok() { n=$((n + 1)); echo "ok   $1"; }
bad() { n=$((n + 1)); fail=$((fail + 1)); echo "FAIL $1"; }

# (a plans folder with one private step id in it, so the id check has something to find)
W="$tmp/root/.workbench"; mkdir -p "$W/plans"
printf '{"plan":"demo","state":"running","steps":[{"id":"ZQ7","step":"x","status":"running"}]}\n' > "$W/plans/demo.json"
export PLANS_DIR="$W"

R="$tmp/root/Demo"; mkdir -p "$R"; git -C "$R" init -q -b main
git -C "$R" config user.email test@example.invalid; git -C "$R" config user.name Test
mkdir -p "$R/.githooks" "$R/bin"; cp "$T/.githooks/commit-msg" "$R/.githooks/"; cp "$T/bin/public_text.py" "$R/bin/"
git -C "$R" config core.hooksPath .githooks
echo one > "$R/a.txt"; git -C "$R" add -A

try() {   # try <want: refuse|accept> <label> <message>
  printf '%s\n' "$3" > "$tmp/msg"
  if git -C "$R" commit -q --allow-empty -F "$tmp/msg" > "$tmp/out" 2>&1; then got=accept; else got=refuse; fi
  if [ "$got" = "$1" ]; then ok "commit-msg ${1}s $2"; else bad "commit-msg should $1 $2: $(tr '\n' ' ' < "$tmp/out")"; fi
}
try refuse 'a WIP title' 'WIP: half a change'
try refuse 'a Merge title' 'Merge branch work/x'
try refuse 'a Plans: title' 'Plans: demo'
try refuse 'a title that is a file name' 'plans.py: a step can wait'
try refuse 'shell plumbing in the title' 'The wake reads stdin'
try refuse 'a path on one machine' $'A step can wait\n\nMoved from /Users/someone/work.'
try refuse 'a path in the private workspace' $'A step can wait\n\nSee .workbench/notes.'
try refuse 'a Plan-step: trailer' $'A step can wait\n\nPlan-step: demo 3'
try refuse 'a private plan named' $'A step can wait\n\nFrom PLAN-demo.'
try refuse 'a quote of the person' $'A step can wait\n\nAs the person asked.'
try refuse 'a private step id' $'A step can wait\n\nThis finishes ZQ7: the wait.'
try refuse 'a title over 100 characters' "$(printf 'A%.0s' $(seq 1 101))"
try accept 'a plain title and body' $'A step can wait on another plan\n\nA waiting step now names what it waits on, so the turn-end check can test it.\n# a comment line git drops'

# (pre-commit: a JSON file prettier would rewrite is refused, the same file formatted is accepted)
cp "$T/.githooks/pre-commit" "$R/.githooks/"; cp "$T/.prettierrc.json" "$R/"
printf '{"a":1,\n"b":[1,2]}\n' > "$R/x.json"; git -C "$R" add -A
if git -C "$R" commit -q -m 'A file that is not formatted' > "$tmp/out" 2>&1; then bad 'pre-commit should refuse an unformatted file'; else ok 'pre-commit refuses an unformatted file'; fi
(cd "$R" && npx --yes prettier@3.10.2 --write x.json .prettierrc.json > /dev/null 2>&1); git -C "$R" add -A
if git -C "$R" commit -q -m 'A formatted file' > "$tmp/out" 2>&1; then ok 'pre-commit accepts it formatted'; else bad "pre-commit should accept it formatted: $(tr '\n' ' ' < "$tmp/out")"; fi

# (wt.sh land: the landing's own check, on the composed title and body, before anything merges)
git -C "$R" config core.hooksPath /dev/null
bash "$T/bin/wt.sh" new Demo feat > /dev/null || bad 'wt.sh new'
D="$tmp/root/.worktrees/feat/Demo"; echo two > "$D/b.txt"; git -C "$D" add -A; git -C "$D" commit -q -m 'WIP: b'
land() {   # land <want: refuse|land> <label> <title> [<body>]
  b=""; if [ -n "${4:-}" ]; then printf '%s\n' "$4" > "$tmp/body"; b="$tmp/body"; fi
  if bash "$T/bin/wt.sh" land Demo feat "$3" $b > "$tmp/out" 2>&1; then got=land; else got=refuse; fi
  if [ "$got" = "$1" ]; then ok "wt.sh land ${1}s $2"; else bad "wt.sh land should $1 $2: $(tr '\n' ' ' < "$tmp/out")"; fi
}
land refuse 'a WIP title' 'WIP: b'
land refuse 'a body with a private step id' 'A second file' 'It finishes ZQ7: the file.'
land refuse 'a body quoting the console' 'A second file' 'The console asked for it.'
land land 'a plain title and body' 'A second file' 'The demo carries a second file.'
[ "$(git -C "$R" log -1 --format=%s)" = 'A second file' ] && ok 'the landing is one commit with the public title' || bad 'the landed commit title'
[ ! -d "$D" ] && ok 'the landed worktree is removed' || bad 'the landed worktree is still there'

echo "$n checks, $fail failed"
[ "$fail" = 0 ]

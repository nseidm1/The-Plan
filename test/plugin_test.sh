#!/bin/bash
# plugin_test.sh - THE PLUGIN: its manifest and hooks validate, and its hook door (bin/plugin-hook.sh) does what hooks.json
# relies on: the Stop hook makes a plans folder where a project has none and is silent on it (hold_test.sh has the rest), runs the project's own turn-end.py where the plans
# folder holds one (else the plugin's), and the edit hook is the main-checkout guard. Nothing outside a temp folder is touched.
#   bash test/plugin_test.sh   (exit 0: all pass)
set -uo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t GIT_CONFIG_GLOBAL=/dev/null
unset PLANS_DIR
fails=0
check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fails=$((fails + 1)); fi; }
H="$T/bin/plugin-hook.sh"
check 'hooks.json is JSON and names the hook door for Stop and for edits' \
  'python3 -c "import json,sys; d=json.load(open(sys.argv[1]))[\"hooks\"]; assert \"plugin-hook.sh\\\" stop\" in d[\"Stop\"][0][\"hooks\"][0][\"command\"]; assert d[\"PreToolUse\"][0][\"matcher\"]==\"Edit|Write|NotebookEdit\"" "$T/hooks/hooks.json"'
if command -v claude > /dev/null; then check 'claude plugin validate passes' 'claude plugin validate "$T" > "$tmp/v" 2>&1'; fi
mkdir -p "$tmp/none"
out="$(echo '{}' | CLAUDE_PROJECT_DIR="$tmp/none" bash "$H" stop 2>&1)"; code=$?
check 'stop in a project with no plans folder: makes one, silent, exit 0' '[ $code = 0 ] && [ -z "$out" ] && [ -d "$tmp/none/.workbench/plans" ]'
mkdir -p "$tmp/proj/.workbench/plans"; printf 'import os\nprint("PROJECT turn-end", os.environ["PLANS_DIR"])\n' > "$tmp/proj/.workbench/turn-end.py"
out="$(echo '{}' | CLAUDE_PROJECT_DIR="$tmp/proj" bash "$H" stop 2>&1)"
check 'stop runs the project'"'"'s own turn-end.py with PLANS_DIR set' '[ "$out" = "PROJECT turn-end $tmp/proj/.workbench" ]'
mkdir -p "$tmp/bare/.workbench/plans"
out="$(echo '{}' | CLAUDE_PROJECT_DIR="$tmp/bare" bash "$H" stop 2>&1)"; code=$?
check 'stop falls back to the plugin'"'"'s turn-end.py and it runs on an empty plans folder' '[ $code = 0 ] || [ $code = 2 ]'
R="$tmp/proj/Repo"; mkdir -p "$R"; git -C "$R" init -q -b main; echo a > "$R/f.txt"; git -C "$R" add -A; git -C "$R" commit -qm one
deny() { printf '{"tool_name":"Edit","tool_input":{"file_path":"%s"}}' "$1" | bash "$H" edit | grep -q '"deny"'; }
check 'edit: an unguarded repository is not touched' '! deny "$R/f.txt"'
git -C "$R" config plans.guard on
check 'edit: a guarded main checkout is refused' 'deny "$R/f.txt"'
check 'an unknown argument is refused' '! bash "$H" other > /dev/null 2>&1'
[ $fails = 0 ] && echo "all passed" || echo "$fails FAILED"
exit $((fails > 0))

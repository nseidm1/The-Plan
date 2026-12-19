#!/bin/bash
# hold_test.sh - THE STOP HOOK HOLDS ONLY ON WHAT IS NEW, NEVER A CONTEXT-RESET TURN, AND IS ON BY DEFAULT BUT SILENT WHEN EMPTY
# (2026-12-19). The problem used is (4), a turn ending on a question in plain text, read off a transcript written here, so no
# ledger is needed. Nothing outside a temp folder is touched.
#   bash test/hold_test.sh   (exit 0: all pass)
set -uo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
unset PLANS_DIR
fails=0
check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fails=$((fails + 1)); fi; }
H="$T/bin/plugin-hook.sh"; P="$tmp/proj"; mkdir -p "$P"
user() { printf '{"type":"user","message":{"role":"user","content":"%s"}}\n' "$1"; }
says() { printf '{"type":"assistant","message":{"content":[{"type":"text","text":"%s"}]}}\n' "$1"; }
{ user 'go'; says 'Done. Shall I land it?'; } > "$tmp/ask.jsonl"
{ user 'go'; says 'All landed.'; } > "$tmp/plain.jsonl"
{ user 'go'; printf '{"type":"assistant","message":{"content":[{"type":"tool_use","id":"r1","name":"mcp__context-reset__reset","input":{}}]}}\n'
  printf '{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"r1","content":"Reset queued: the conversation clears when this turn ends"}]}}\n'
  says 'Reset queued. Shall I go on after?'; } > "$tmp/reset.jsonl"
stop() { printf '{"session_id":"%s","transcript_path":"%s","stop_hook_active":false}' "$1" "$2" | CLAUDE_PROJECT_DIR="$P" bash "$H" stop 2>&1; }
out="$(stop s1 "$tmp/plain.jsonl")"
check 'on by default: a project with none gets .workbench/plans' '[ -d "$P/.workbench/plans" ]'
check 'and a .gitignore of * in the .workbench it made' '[ "$(cat "$P/.workbench/.gitignore")" = "*" ]'
check 'an empty plans folder with nothing to say: silent' '[ -z "$out" ]'
out="$(stop s1 "$tmp/ask.jsonl")"
check 'a new problem holds the turn' 'echo "$out" | grep -q "\"decision\": \"block\""'
out="$(stop s1 "$tmp/ask.jsonl")"
check 'the same problem again: not held' '! echo "$out" | grep -q "\"decision\""'
check 'and says so in one line' 'echo "$out" | grep -q "unchanged since the last hold: 1 item"'
out="$(stop s2 "$tmp/ask.jsonl")"
check 'another session is held on its own' 'echo "$out" | grep -q "\"decision\": \"block\""'
out="$(stop s3 "$tmp/reset.jsonl")"
check 'a turn that queued a context reset is never held' '! echo "$out" | grep -q "\"decision\""'
check 'and says what waits' 'echo "$out" | grep -q "queued a context reset"'
stop s1 "$tmp/plain.jsonl" > /dev/null
out="$(stop s1 "$tmp/ask.jsonl")"
check 'a problem that cleared and came back is held again' 'echo "$out" | grep -q "\"decision\": \"block\""'
mkdir -p "$tmp/own/.workbench"
CLAUDE_PROJECT_DIR="$tmp/own" bash "$H" stop < /dev/null > /dev/null 2>&1
check 'a .workbench the project already has gets no .gitignore' '[ -d "$tmp/own/.workbench/plans" ] && [ ! -e "$tmp/own/.workbench/.gitignore" ]'
out="$(echo '{}' | PLANS_DIR="$tmp/named" bash "$H" stop 2>&1)"
check 'a PLANS_DIR named by hand that is not there is left alone' '[ -z "$out" ] && [ ! -e "$tmp/named" ]'
[ $fails = 0 ] && echo "all passed" || echo "$fails FAILED"
exit $((fails > 0))

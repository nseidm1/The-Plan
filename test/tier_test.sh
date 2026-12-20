#!/bin/bash
# tier_test.sh - THE TIER RULE (the person 2026-12-20): every agent brief names its tier (local, haiku, sonnet, opus, cheapest
# first); a non-local tier must say why no cheaper tier can do it; the brief carries a TIER line; a brief without it is refused.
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
mkdir -p "$tmp/logs"; echo start > "$tmp/logs/s1.log"; echo task > "$tmp/task.md"

if out="$(P brief demo S1 --task "$tmp/task.md" --log "$tmp/logs/s1.log" 2>&1)"; then bad 'brief with no --tier should fail'; else printf '%s' "$out" | grep -q -- '--tier local|haiku|sonnet|opus' && ok 'brief with no --tier fails and names the tiers' || bad "no-tier message: $out"; fi
if out="$(P brief demo S1 --task "$tmp/task.md" --log "$tmp/logs/s1.log" --tier gpt 2>&1)"; then bad 'brief --tier gpt should fail'; else printf '%s' "$out" | grep -q -- '--tier local|haiku|sonnet|opus' && ok 'brief --tier gpt fails' || bad "gpt message: $out"; fi
if out="$(P brief demo S1 --task "$tmp/task.md" --log "$tmp/logs/s1.log" --tier sonnet 2>&1)"; then bad 'brief --tier sonnet with no --why should fail'; else printf '%s' "$out" | grep -q 'why local, haiku cannot do it' && ok 'brief --tier sonnet with no --why fails and names the cheaper tiers' || bad "sonnet-no-why message: $out"; fi

if out="$(P brief demo S1 --task "$tmp/task.md" --log "$tmp/logs/s1.log" --tier local 2>&1)"; then
  bp="$PLANS_DIR/scratch/briefs/demo-S1.md"
  grep -q 'TIER: local' "$bp" && grep -q 'why not cheaper: it is local' "$bp" && ok 'brief --tier local succeeds and carries the TIER line' || bad "local brief content: $(cat "$bp")"
else bad "brief --tier local failed: $out"; fi

if out="$(P brief demo S1 --task "$tmp/task.md" --log "$tmp/logs/s1.log" --tier sonnet --why 'serves a model on the Halo' 2>&1)"; then
  bp="$PLANS_DIR/scratch/briefs/demo-S1.md"
  grep -q 'TIER: sonnet' "$bp" && grep -q 'why not cheaper: serves a model on the Halo' "$bp" && ok 'brief --tier sonnet --why succeeds and carries the TIER line' || bad "sonnet brief content: $(cat "$bp")"
  if python3 -c "
import json, sys
L = json.load(open(sys.argv[1]))
s = [x for p in L['plans'] if p['plan'] == 'demo' for x in p['steps'] if x['id'] == 'S1'][0]
assert s['tier'] == 'sonnet' and s['tier_why'] == 'serves a model on the Halo', s
" "$PLANS_DIR/plans.json" 2>/dev/null; then ok "plans.json records the step's tier and why"; else bad "plans.json lacks tier/tier_why"; fi
else bad "brief --tier sonnet --why failed: $out"; fi

bp="$PLANS_DIR/scratch/briefs/demo-S1.md"
sed -i '' '/^TIER:/d' "$bp" 2>/dev/null || sed -i '/^TIER:/d' "$bp"
if out="$(P watch demo S1 --agent none --log "$tmp/logs/s1.log" 2>&1)"; then bad 'watch --agent should refuse a brief without the TIER line'; else printf '%s' "$out" | grep -q 'TIER:' && ok 'watch --agent refuses a brief missing the TIER line' || bad "refusal lacks TIER: $out"; fi

echo "$n checks, $fail failed"; [ "$fail" = 0 ]
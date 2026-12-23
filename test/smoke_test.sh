#!/bin/bash
# smoke_test.sh - THE PLAN TOOLS END TO END, AGAINST A TEMPORARY PLANS FOLDER (PLANS_DIR): a plan is made, given steps,
# confirmed (plan-check.sh), its steps waited, briefed, watched, set running and done, shown, resumed; the Stop hook reads it.
# Nothing outside the temporary folder is read or written but the process list.
set -uo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
export PLANS_DIR="$tmp/root/.workbench"; mkdir -p "$PLANS_DIR"
P() { python3 "$T/bin/plans.py" "$@"; }
fail=0; n=0
check() {   # check <label> <command...>: the command must succeed
  local l="$1"; shift; n=$((n + 1))
  if out="$("$@" 2>&1)"; then echo "ok   $l"; else fail=$((fail + 1)); echo "FAIL $l: $(printf '%s' "$out" | tail -3 | tr '\n' ' ')"; fi
}
refuse() {   # refuse <label> <command...>: the command must fail
  local l="$1"; shift; n=$((n + 1))
  if out="$("$@" 2>&1)"; then fail=$((fail + 1)); echo "FAIL $l (it was not refused): $(printf '%s' "$out" | tail -2 | tr '\n' ' ')"; else echo "ok   $l (refused)"; fi
}
has() {   # has <label> <pattern> <command...>: its output matches
  local l="$1" pat="$2"; shift 2; n=$((n + 1))
  out="$("$@" 2>&1)"
  if printf '%s' "$out" | grep -qE -- "$pat"; then echo "ok   $l"; else fail=$((fail + 1)); echo "FAIL $l: no /$pat/ in: $(printf '%s' "$out" | head -5 | tr '\n' ' ')"; fi
}

# (a repository the plan names, clean, so plan-check.sh passes)
R="$tmp/root/Demo"; mkdir -p "$R"; git -C "$R" init -q -b main
git -C "$R" config user.email test@example.invalid; git -C "$R" config user.name Test
echo hi > "$R/a.txt"; git -C "$R" add -A; git -C "$R" commit -q -m 'First'

refuse 'new needs --repos' P new demo
check 'new' P new demo draft 'A demo plan' --repos Demo
has 'the list shows it, numbered' '^ 1\. demo +draft' P
refuse 'add with neither needs nor waits' P add demo S0 'nothing said'
refuse 'add with waits and no why' P add demo S0 'nothing said' --waits person
refuse 'add with a need that is no resource' P add demo S0 'nothing said' --needs spaceship
check 'add' P add demo S1 'write the first thing' --group 'Stage 1' --needs person
check 'add another' P add demo S2 'write the second thing' --waits demo:S1 --why 'it builds on S1'
has 'add --waits records the wait' 'S2 +waiting .*waits on demo:S1' P show demo
refuse 'add running' P add demo S3 'third' running
refuse 'state running on a draft' P state demo running
check 'confirm (plan-check.sh passes)' P confirm demo 'Yes, go.'
has 'the Confirmed line' '^Confirmed: [0-9-]+ "Yes, go\."' cat "$PLANS_DIR/PLAN-demo.md"
check 'state running' P state demo running
# (a plan whose work is not in a repository says so, Repos: none: confirmed and run like any other; a name that is no repository, none
#  beside another name, and a plan with no Repos line at all are still refused)
check 'new, a plan with no code' P new videos draft 'No code' --repos none
refuse 'a plan with no code is not running before it is confirmed' P state videos running
check 'confirm a plan with Repos: none' P confirm videos 'Confirm and start'
has 'it is confirmed with the words' '^Confirmed: [0-9-]+ "Confirm and start"' cat "$PLANS_DIR/PLAN-videos.md"
check 'and it runs' P state videos running
check 'shelved again' P state videos shelved 'only a check'
P new typo draft 'A typo' --repos Dmeo > /dev/null; refuse 'confirm with a repository that is not there' P confirm typo 'Yes'
P new both draft 'Both' --repos 'none Demo' > /dev/null; refuse 'confirm with none beside a repository' P confirm both 'Yes'
printf '# A plan\n\nConfirmed: 2026-01-01 "Yes"\n' > "$PLANS_DIR/PLAN-bare.md"
refuse 'plan-check with no Repos line' bash "$T/bin/plan-check.sh" bare
rm -f "$PLANS_DIR/PLAN-bare.md" "$PLANS_DIR"/PLAN-{typo,both,videos}.md "$PLANS_DIR"/plans/{typo,both,videos}.json
check 'needs' P needs demo S1 person
check 'wait' P wait demo S2 demo:S1 'it builds on S1' --next 'S1: write the first thing'
has 'show' 'S2 +waiting .*waits on demo:S1' P show demo
check 'next' P next demo 'S1: write the first thing'
refuse 'set running unwatched' P set demo S1 running
printf 'Write the first thing.\n' > "$tmp/task.md"
check 'brief' P brief demo S1 --task "$tmp/task.md" --log "$tmp/s1.log" --tier local --machine none
has 'the brief carries the standing rules' 'MONITORABLE:.*s1\.log' cat "$PLANS_DIR/scratch/briefs/demo-S1.md"
check 'watch (an agent with no worktree)' P watch demo S1 --agent none --log "$tmp/s1.log" --quiet 30
mkdir -p "$PLANS_DIR/scratch/w"
check 'a log relative to the plans folder is stored where it is' P watch demo S2 'no-such-job-xyz' --log scratch/w/s2.log --later 1
has 'stored absolute' "\"log\": ?\"$PLANS_DIR/scratch/w/s2.log\"" cat "$PLANS_DIR/plans/demo.json"
refuse 'a log whose folder is nowhere' P watch demo S2 'no-such-job-xyz' --log nowhere/s2.log --later 1
refuse 'watch with too long a quiet' P watch demo S2 --agent none --log "$tmp/s2.log" --quiet 90
refuse 'set running with no agent recorded' P set demo S1 running
check 'agent' P agent demo S1 agent-0001
has 'a recorded, watched agent step is running by itself (a launch says itself)' 'S1 +running' P show demo
echo "$(date -u +%FT%TZ) started" > "$tmp/s1.log"
check 'set running' P set demo S1 running
has 'running (the resume view)' 'demo S1: write the first thing' P running
check 'then' P then demo S1 'land it, then start S2'
has 'the resume view shows then' 'then land it, then start S2' P running
echo "$(date -u +%FT%TZ) DONE: wrote it" >> "$tmp/s1.log"
check 'a live agent reads its own end line: not yet ended' sh -c "! python3 '$T/bin/turn-end.py' --stale | grep -q 'S1 is running in its ledger'"
check 'agent-ended (its job ended before)' P agent-ended agent-0001 'wrote it'
has 'a job that ended is not running, and says its then' 'step S1 is running in its ledger but its job ended: .*DONE: wrote it.*THEN \(its own next part\): land it' python3 "$T/bin/turn-end.py" --stale
echo "$(date -u +%FT%TZ) more work after the agent ended" >> "$tmp/s1.log"
check 'an ended agent whose job still writes its log is still running' sh -c "! python3 '$T/bin/turn-end.py' --stale | grep -q 'S1 is running in its ledger\|S1 STALLED'"
refuse 'order with a step the plan does not have' P order demo 'S1,ZZ' 'do these'
refuse 'order without the person'"'"'s words' P order demo 'S2,S1' ''
check 'order' P order demo 'S2,S1' 'do these, in this order' --cap 75
refuse 'a rule needs its words' P rule demo ''
check 'rule' P rule demo 'Treat my bars as trade-offs, not gates'
has 'rules lists it with the order' '^1\. [0-9-]+ "Treat my bars as trade-offs, not gates"' P rules demo
has 'rules shows the standing order and cap' 'standing order: S2, S1; Opus cap \$75' P rules demo
has 'the plan file shows the rules' '^1\. [0-9-]+: "Treat my bars as trade-offs, not gates"' P md demo
check 'a brief after the rule' P brief demo S2 --task "$tmp/task.md" --log "$tmp/s2b.log" --tier local --machine none
has 'every brief carries the rules and the order' 'DIRECTION .*Treat my bars as trade-offs, not gates.*standing order: S2, S1.*cap \$75' cat "$PLANS_DIR/scratch/briefs/demo-S2.md"
has 'every brief says a recommendation becomes a step' '^RECOMMEND: ' cat "$PLANS_DIR/scratch/briefs/demo-S2.md"
has 'every brief carries PROOF (a fix with a test that fails without it)' '^PROOF: a fix lands with a test that fails without it' cat "$PLANS_DIR/scratch/briefs/demo-S2.md"
has 'every brief carries LIVE CHECK' '^LIVE CHECK: a change people will see' cat "$PLANS_DIR/scratch/briefs/demo-S2.md"
check 'unrule' P unrule demo 1
has 'withdrawn' 'no rules|standing order' P rules demo
has 'the order is in the ledger with its cap' '"order": ?\["S2", ?"S1"\].*"spend_cap": ?75' python3 -c "import json,os;print(json.dumps(json.load(open(os.environ['PLANS_DIR']+'/plans/demo.json'))))"
has 'the order is in the Status log' 'Standing order: S2, S1 \(Opus cap \$75 a step\)' P md demo
check 'owns a path' P owns demo S1 "path:$tmp/made"
mkdir -p "$tmp/made"
refuse 'set done while it owns something still there' P set demo S1 done 'wrote it'
rmdir "$tmp/made"
check 'set done once clean' P set demo S1 done 'wrote it' --commit abc1234
check 'log' P log demo 'S1 landed.'
has 'export (plans.json)' '"plan": ?"demo"' cat "$PLANS_DIR/plans.json"
has 'md' '^- \[x\] S1: write the first thing \[abc1234\] - wrote it' P md demo
has 'show by number' '^1\. demo \(running\)' P show 1
check 'agent-ended' P agent-ended agent-0001 'all done'
check 'inuse (nothing runs in a missing worktree)' P inuse nothing-here
has 'the Stop hook reads the plans (--stale)' 'demo: |the plans say what is true|SWAP|HYGIENE' python3 "$T/bin/turn-end.py" --stale
has 'the Stop hook state line' '^STATE: ' python3 "$T/bin/turn-end.py" --line
has 'the Stop hook form (JSON)' '"systemMessage"' sh -c "echo '{}' | python3 '$T/bin/turn-end.py'"
check 'rm' P rm demo S2
has 'the Stop hook names a plan ready to close, with the command' 'plan demo: every step is done.*ready to close: plans.py state demo done "A demo plan: complete"' python3 "$T/bin/turn-end.py" --stale
refuse 'done needs an outcome' P state demo done
refuse 'shelved needs an outcome' P state demo shelved
check 'state done with an outcome' P state demo done 'Shipped; the demo works'
has 'the export carries outcome and finished_at' '"outcome": ?"Shipped; the demo works".*"finished_at": ?[0-9]' python3 -c "import json,os;print(json.dumps(json.load(open(os.environ['PLANS_DIR']+'/plans.json'))['plans'][0]))"
check 'state shelved with an outcome' P state demo shelved 'Dropped for now'
has 'shelved is recorded' '"state": ?"shelved"' cat "$PLANS_DIR/plans.json"
refuse 'a name that is not a plan name' P show 'Not A Name'
[ ! -e "$T/plans" ] && [ ! -e "$T/bin/PLAN-demo.md" ] && { n=$((n + 1)); echo "ok   nothing was written beside the tools"; } || { n=$((n + 1)); fail=$((fail + 1)); echo 'FAIL something was written beside the tools'; }

echo "$n checks, $fail failed"
[ "$fail" = 0 ]

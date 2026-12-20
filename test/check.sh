#!/bin/bash
# check.sh - EVERY CHECK OF THIS REPOSITORY, in order: the scripts parse, formatting (prettier, pinned), the smoke test of the
# plan tools against a temporary plans folder, the project file test, the commit hygiene test, the leftovers test (wait loops, unowned worktrees), the code route test (CODE_ROUTE: brief rule, done needs code by:, counts), the waits test (a wait counts only while a running step holds the machine), the until test (a wait on a time), the capacity test (a running step holds a place on its machine), the in-use test (what holds a worktree), the worktree script test, the hold test (the Stop hook holds only on what is new, never a context-reset turn, silent when empty), the read-only dashboard test, and the Python tests (test/*_test.py: the code route's warm copy and its end-to-end run against stubs). Exit 1 if any fails. wt.sh land runs it on a
# branch's own tree before landing.
set -uo pipefail
cd "$(dirname "$0")/.."
rc=0; pf="$(mktemp)"
for f in bin/*.py; do python3 -c "import ast,sys; ast.parse(open(sys.argv[1]).read())" "$f" || { echo "== $f does not parse"; rc=1; }; done
for f in bin/*.sh test/*.sh .githooks/*; do bash -n "$f" || { echo "== $f does not parse"; rc=1; }; done
npx --yes prettier@3.10.2 --check . > "$pf" 2>&1 && echo "prettier: clean" || { echo "== prettier"; cat "$pf"; rc=1; }
rm -f "$pf"
for t in test/smoke_test.sh test/project_test.sh test/hygiene_test.sh test/leftovers_test.sh test/inuse_test.sh test/wt_test.sh test/guard_test.sh test/plugin_test.sh test/hold_test.sh test/serve_test.sh test/waits_test.sh test/until_test.sh test/capacity_test.sh test/round_test.sh test/route_test.sh test/lane_test.sh test/tier_test.sh; do
  out="$(env -u PLANS_DIR bash "$t" 2>&1)" && echo "$t: $(printf '%s' "$out" | tail -1)" || { echo "== $t FAILED"; printf '%s\n' "$out" | grep -v '^ok ' ; rc=1; }
done
for t in test/*_test.py; do
  out="$(env -u PLANS_DIR python3 "$t" 2>&1)" && echo "$t: $(printf '%s' "$out" | tail -1)" || { echo "== $t FAILED"; printf '%s\n' "$out" | grep -v '^ok ' ; rc=1; }
done
exit $rc

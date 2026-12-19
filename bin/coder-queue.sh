#!/bin/bash
# coder-queue.sh - THE CODER'S QUEUE: work for the local coding model (route.sh), one route at a time. Every folder
# <plans folder>/scratch/coder/<STEP>/ that holds spec.txt (the task, in full), repo (a repository folder beside the plans folder)
# and check (the command whose exit says done) and no result.json yet is run through route.sh, oldest first; its patch, the
# model's answer and the verdict land in <STEP>/result.json/. Nothing is applied or landed here: read the patch, apply it in a
# worktree (wt.sh new), prove it red/green, land it (wt.sh land), and say "code by: route".
#   bash coder-queue.sh          run the queue until it is empty (start it in the background)
#   bash coder-queue.sh list     what waits, runs and finished, with each verdict
# (the plan hands a step to the coder by `plans.py needs <plan> <id> coder` where the project lists 'coder' in RESOURCES; the
# person, 2026-12-18: "if we can complete tasks using free local, why not? And if we can the plan should encourage accordingly")
src="$0"; while [ -L "$src" ]; do t="$(readlink "$src")"; case "$t" in /*) src="$t";; *) src="$(dirname "$src")/$t";; esac; done
SELF="$(cd "$(dirname "$src")" && pwd)"
WB="${PLANS_DIR:-$(cd "$SELF/../.." && pwd)/.workbench}"; WB="$(cd "$WB" && pwd)"; ROOT="$(dirname "$WB")"
Q="$WB/scratch/coder"; L="$Q/queue.log"; mkdir -p "$Q"
verdict() { python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('verdict',''))" "$1/result.json/result.json" 2>/dev/null; }
if [ "${1:-}" = list ]; then
  for d in $(ls -tr -d "$Q"/*/ 2>/dev/null); do
    id="$(basename "$d")"
    if [ -e "$d/RUNNING" ]; then echo "$id: running"; elif [ -e "$d/result.json" ]; then echo "$id: $(verdict "$d" || echo ended)"; else echo "$id: waiting"; fi
  done
  exit 0
fi
log() { echo "$(date -u +%FT%TZ) $*" >> "$L"; }
cd "$ROOT"
while true; do
  next=""
  for d in $(ls -tr -d "$Q"/*/ 2>/dev/null); do
    d="${d%/}"
    [ -f "$d/spec.txt" ] && [ -f "$d/repo" ] && [ -f "$d/check" ] && [ ! -e "$d/result.json" ] && [ ! -e "$d/RUNNING" ] && { next="$d"; break; }
  done
  [ -n "$next" ] || { log "queue empty"; break; }
  chk="$(bash "$SELF/route.sh" --check-only 2>&1)"; rc=$?
  if [ $rc -ne 0 ]; then line="$(printf '%s\n' "$chk" | head -1)"; log "route not ready, nothing started: $line"; echo "$line"; break; fi
  id="$(basename "$next")"; touch "$next/RUNNING"; log "start $id"
  bash "$SELF/route.sh" --repo "$(cat "$next/repo")" --prompt-file "$next/spec.txt" --check "$(cat "$next/check")" --thinking low \
    --out "$next/result.json" > "$next/route.log" 2>&1
  rc=$?; rm -f "$next/RUNNING"; log "end $id rc $rc verdict $(verdict "$next" || echo none)"
done

#!/bin/bash
# plan-check.sh <plan name> - THE PLAN'S HYGIENE, CHECKED AT THE START AND END OF EVERY LOOP ITERATION (.workbench/PLAN.md: the
# person, 2026-12-09, "part of that Plan is hygiene"). Reads .workbench/PLAN-<name>.md and refuses (exit 1, one line a finding)
# where:
#   - the plan has no "Confirmed:" line with the person's words (the loop never starts on an unconfirmed plan);
#   - a repository named on its "Repos:" line has a main checkout that is not clean: a tracked file modified, or a file untracked
#     that is not on its "Known untracked:" line, or a tracked file changed that is not on its "Known changed:" line (work is
#     made in worktrees; main only receives merges; a known entry is a file the person keeps as it is, a patch they hold for one);
#   - a main checkout is mid-merge;
#   ("Repos: none" says the plan's work is in no repository: only its Confirmed line is asked for)
#   - a worktree under <root>/.worktrees is left over: no branch work/<its name>, or nothing ahead of main and not in progress
#     (wt.sh list names the open ones);
#   - the handoff (.claude/HANDOFF.md, else .workbench/HANDOFF.md) is older than the newest landing on a named repository.
# Prints "PLAN CHECK <name>: clean" and exits 0 where nothing is found.
set -uo pipefail
# (the plans folder: PLANS_DIR, which plans.py passes, else this script's own folder, as it was when it lived there)
HERE="$(cd "${PLANS_DIR:-$(dirname "$0")}" && pwd)"; PUB="$(cd "$HERE/.." && pwd)"
name="${1:-}"; [ -n "$name" ] || { echo "plan-check.sh <plan name>   (reads .workbench/PLAN-<name>.md)" >&2; exit 2; }
P="$HERE/PLAN-$name.md"; [ -f "$P" ] || { echo "no plan: $P" >&2; exit 2; }
bad=()
grep -qE '^Confirmed: .*"[^"]+"' "$P" || bad+=("the plan is not confirmed: no 'Confirmed: <date> \"<the person's words>\"' line")
repos="$(sed -nE 's/^Repos: *//p' "$P" | head -1)"; [ -n "$repos" ] || bad+=("the plan names no repository (a 'Repos:' line; 'Repos: none' for a plan with no code)")
[ "$repos" = none ] && repos=""   # (work that is in no repository, videos or research: nothing to find clean)
known="$(sed -nE 's/^Known untracked: *//p' "$P" | head -1)"; [ "$known" = none ] && known=""
kchg="$(sed -nE 's/^Known changed: *//p' "$P" | head -1)"; [ "$kchg" = none ] && kchg=""
# (tracked changes not on the Known changed line, one "  <status line>" each; a function, because bash 3.2 misreads a case
#  pattern's ")" inside $( ))
unknown_changes() { local l f k ok; while IFS= read -r l; do f="${l:3}"; ok=0
  for k in $kchg; do case "$f" in "$k"|"$k"/*) ok=1;; esac; done; [ "$ok" = 1 ] || echo "  $l"; done; }
newest=0
for r in $repos; do
  M="$PUB/$r"; [ -d "$M/.git" ] || { bad+=("$r: no repository at $M"); continue; }
  [ -f "$M/.git/MERGE_HEAD" ] && bad+=("$r: the main checkout is mid-merge")
  mod="$(git -C "$M" status --porcelain --untracked-files=no | unknown_changes | head -5)"
  [ -n "$mod" ] && bad+=("$r: the main checkout has changes not committed (work is made in worktrees):"$'\n'"$mod")
  while IFS= read -r u; do
    [ -z "$u" ] && continue
    ok=0; for k in $known; do case "$u" in "$k"|"$k"/*) ok=1;; esac; done
    [ "$ok" = 1 ] || bad+=("$r: untracked in the main checkout and not on the plan's known list: $u")
  done < <(git -C "$M" status --porcelain --untracked-files=normal | sed -n 's/^?? //p')
  t="$(git -C "$M" log -1 --merges --format=%ct 2> /dev/null || echo 0)"; [ "${t:-0}" -gt "$newest" ] && newest="$t"
  owned="$(python3 -c 'import glob,json,os,sys
for f in glob.glob(os.path.join(sys.argv[1], "*.json")):
    try: L = json.load(open(f))
    except (OSError, ValueError): continue
    for s in L.get("steps", []):
        if s.get("status") in ("done", "failed", "dropped"): continue
        for o in s.get("owns") or []:
            if o.startswith("worktree:"): print(o[9:])' "$HERE/plans" | tr '\n' ' ')"
  for d in "$PUB"/.worktrees/*/"$r"; do
    [ -d "$d" ] || continue
    w="$(basename "$(dirname "$d")")"
    # (a worktree a step still owns (plans.py owns ... worktree:<name>, on a step not yet ended) is that step's live work, not a
    #  leftover: THK's detached engine build, an agent's fresh branch with nothing ahead yet. 2026-12-16)
    case " $owned " in *" $w "*) continue;; esac
    git -C "$M" show-ref --verify -q "refs/heads/work/$w" || { bad+=("$r: a worktree with no branch is left over: $d"); continue; }
    ahead="$(git -C "$M" rev-list --count "HEAD..work/$w")"; dirty="$(git -C "$d" status --porcelain | head -1)"
    [ "$ahead" = 0 ] && [ -z "$dirty" ] && bad+=("$r: worktree $w has nothing in it and nothing ahead of main: remove it (git worktree remove)")
  done
done
H="$PUB/.claude/HANDOFF.md"; [ -f "$H" ] || H="$HERE/HANDOFF.md"
if [ -f "$H" ] && [ "$newest" -gt 0 ]; then
  ht="$(stat -f %m "$H" 2> /dev/null || stat -c %Y "$H")"
  [ "$ht" -lt "$newest" ] && bad+=("the handoff ($H) is older than the newest landing: rewrite it")
fi
if [ ${#bad[@]} -eq 0 ]; then echo "PLAN CHECK $name: clean"; exit 0; fi
echo "PLAN CHECK $name: ${#bad[@]} to put right"; for b in "${bad[@]}"; do echo "- $b"; done; exit 1

#!/bin/bash
# wt.sh - WORK ON A BRANCH IN A WORKTREE OF ITS OWN, AND LAND IT AS ONE COMMIT. The agent commits on the branch itself and lands
# it on the local working branch; nothing is ever pushed here. <repo> is a repository folder beside the plans folder.
#   bash wt.sh new  <repo> <name> [<base>]   a branch work/<name> cut from the working branch (or from the commit <base>), in
#                                        <root>/.worktrees/<name>/<repo>
#   bash wt.sh path <repo> <name>        where that worktree is
#   bash wt.sh land <repo> <name> "<title>" [<body file>]   the repo's checks (<plans folder>/commits/<repo>/check.sh, where it
#                                        is) run IN THE WORKTREE, then work/<name> lands as ONE commit on the working branch
#                                        (squashed), its public title and description (public_text.py checks both); the worktree
#                                        and branch are then removed. A repository whose project file names a landing window
#                                        (LAND_WINDOW) lands only when its program says so: while its own long run goes, the
#                                        landing is QUEUED, says so and exits 0, and the program lands the queue later.
#                                        WT_LAND_NOW=1 lands at once regardless. A queued landing the window program then refuses
#                                        is said to be still queued: its own `land` completes it, its `unqueue <name>` drops it. A body
#                                        file kept in the worktree's own folder (.worktrees/<name>/) goes with the landing
#   bash wt.sh land --batch <repo> "<title>" <body file> <name1> <name2> ...   SEVERAL GREEN BRANCHES, ONE CHECK RUN (2026-12-20): each
#                                        branch is squash-merged in the order given into a temporary integration branch (stopping at
#                                        the first that does not merge cleanly: the ones before it still land, it and the rest are
#                                        reported), the repo's checks run ONCE on the integrated tree, then main moves to it with one
#                                        commit per branch. A branch's own title and body are its file <name>.land.txt beside its
#                                        worktree (.worktrees/<name>/<name>.land.txt: first line the title, then the body); one
#                                        without takes the given title and body file. Every wording check runs first and any refusal
#                                        lands nothing; on a failing check nothing lands, exit 1, saying which branches' paths the
#                                        failure names. The landing window, the in-use and scratch guards apply to every branch.
#   bash wt.sh scratch <repo> <name> [<base>]   as new, for a worktree that is NEVER landed (a measurement's baseline, a build to
#                                        try): recorded as scratch (.worktrees/<name>/.scratch-<repo>: the commit it was cut from),
#                                        so prune can take it back; land refuses it
#   bash wt.sh list <repo>               the open work branches, each with its commits ahead of the working branch, the size of its
#                                        worktree's build/ and whether it is scratch
#   bash wt.sh drop <repo> <name>        a worktree never landed (cut to build or try something), removed with its branch, only
#                                        when it has no change and no commit of its own
#   bash wt.sh guard <repo> [on|off|status]   THE MAIN CHECKOUT GUARD: the repo's hooks go through bin/githooks, which refuse a
#                                        commit made in its main checkout (not a worktree) unless PLANS_MAIN_COMMIT=1 says it is a
#                                        sanctioned one (wt.sh land sets it); its own hooks still run after (plans.chainHooksPath).
#                                        bin/edit-guard.py, a Claude Code hook, refuses an Edit or Write there too. off undoes both
#   bash wt.sh prune [<repo>]            every SCRATCH worktree with no commit and no change of its own removed with its branch,
#                                        saying what each freed (du); a scratch one that has either is kept, saying why, and a
#                                        worktree not made by scratch is never looked at
# WHY A WORKTREE AND NOT A BRANCH IN THE MAIN CHECKOUT: long runs work in the main checkout and rewrite files there, and two
# pieces of work sharing one tree stop each other. Each piece of work has its own tree; the main checkout only ever receives
# finished landings.
# WHAT A WORKTREE BORROWS: what git ignores but a build needs and no branch changes - libraries, model files, signing keys
# (<plans folder>/commits/<repo>/LINKS.txt, one path a line), LINKED. A line "copy <path>" is a BUILD OUTPUT the worktree's own
# build rewrites (a build folder, built libraries): it is COPIED (an APFS clone where it can be: instant, no space until it is
# written), so the build stays warm but writes its own copy. (2026-12-18: a linked native/build-android-npu let a worktree's
# engine build overwrite the main checkout's engine.)
set -euo pipefail
# (WHERE THINGS ARE: SELF is this script's own folder, through any link to it (plans.py and public_text.py are beside it);
# HERE is the plans folder, PLANS_DIR, else .workbench in the folder the repositories sit in; PUB is that folder)
src="$0"; while [ -L "$src" ]; do t="$(readlink "$src")"; case "$t" in /*) src="$t";; *) src="$(dirname "$src")/$t";; esac; done
SELF="$(cd "$(dirname "$src")" && pwd)"
HERE="${PLANS_DIR:-$(cd "$SELF/../.." && pwd)/.workbench}"
HERE="$(cd "$HERE" && pwd)"
PUB="$(cd "$HERE/.." && pwd)"
export PLANS_DIR="$HERE"
what="${1:-}"; repo="${2:-}"; name="${3:-}"; at="${4:-}"
usage() { echo "bash wt.sh new|scratch|path|land|drop <repo> <name>   |   bash wt.sh land --batch <repo> \"<title>\" <body file> <name>...   |   bash wt.sh list <repo>   |   bash wt.sh guard <repo> [on|off|status]   |   bash wt.sh prune [<repo>]" >&2; exit 2; }
[ -n "$what" ] || usage
if [ "$what" = land ] && [ "$repo" = --batch ]; then :   # (land --batch <repo> ...: read below, before the case)
elif [ "$what" != prune ] || [ -n "$repo" ]; then [ -n "$repo" ] && [ -d "$PUB/$repo/.git" ] || usage; fi
MAIN="$PUB/$repo"
base="$([ -n "$repo" ] && git -C "$MAIN" symbolic-ref --short HEAD || true)"
# (THE WORKTREE SITS AS THE CLONE DOES, <root>/<repo>, one level down: .worktrees/<name>/<repo>, with the plans folder linked
# beside it as .workbench. A repository's tools that find themselves and the plans folder by walking up from where they are
# then resolve inside the worktree unchanged.)
dir="$PUB/.worktrees/$name/$repo"
br="work/$name"
links="$HERE/commits/$repo/LINKS.txt"
# (A SCRATCH WORKTREE'S RECORD sits beside it, outside the repo's tree, so no commit can carry it: hygiene, 2026-12-14, when
# baselines cut to measure against were left with their builds, gigabytes each, and nothing said which could go)
mark="$PUB/.worktrees/$name/.scratch-$repo"
# (DERIVEDDATA OF A REMOVED WORKTREE, WTDERIVEDDATA: building a worktree's iOS app leaves an Xcode DerivedData folder
# (~87 MB each) whose info.plist names the workspace it was built from (key WorkspacePath, a path inside the worktree).
# Once the worktree is gone nothing can use that folder again: 614 such folders (30 GB) were found by hand and cleared
# 2026-12-19. derived_clear removes the ones naming the given folder, only when that path no longer exists.)
derived_clear() { local dir="${WT_DERIVED:-$HOME/Library/Developer/Xcode/DerivedData}" f
  [ -d "$dir" ] || return 0
  python3 - "$dir" "$1" <<'PY' | while read -r f; do rm -rf "$f"; done
import os, sys, plistlib
dirp, top = sys.argv[1], sys.argv[2]
try:
    entries = os.listdir(dirp)
except OSError:
    sys.exit(0)
for e in entries:
    try:
        with open(os.path.join(dirp, e, "info.plist"), "rb") as f:
            wp = plistlib.load(f).get("WorkspacePath", "")
    except Exception:
        continue
    if (wp == top or wp.startswith(top.rstrip("/") + "/")) and not os.path.exists(wp):
        print(os.path.join(dirp, e))
PY
}
# (the link to .workbench goes with the last worktree under .worktrees/<name>, and the folder with it)
tidy() { local top="$PUB/.worktrees/$1"
  derived_clear "$top"
  [ -n "$(find "$top" -mindepth 1 -maxdepth 1 ! -name .workbench 2> /dev/null)" ] || { rm -f "$top/.workbench"; rmdir "$top" 2> /dev/null || true; }; }


# ---- land --batch: several green branches, ONE check run (2026-12-20) ----------------------------------------------------------
if [ "$what" = land ] && [ "$repo" = --batch ]; then
  [ "$#" -ge 6 ] || usage
  brepo="$3"; btitle="$4"; bbody="$5"; shift 5; names=("$@")
  [ -d "$PUB/$brepo/.git" ] || usage
  M="$PUB/$brepo"; bbase="$(git -C "$M" symbolic-ref --short HEAD)"; seen=" "
  lm="$(mktemp -d)"; integ="batch-$$"; idir="$PUB/.worktrees/$integ/$brepo"; made=0
  cleanup_integ() {
    if [ "$made" = 1 ]; then
      git -C "$M" worktree remove --force "$idir" 2> /dev/null || true
      git -C "$M" branch -q -D "work/$integ" 2> /dev/null || true
      rm -f "$PUB/.worktrees/$integ/.scratch-$brepo"; tidy "$integ"
    fi
    rm -r "$lm" 2> /dev/null || true
  }
  bfail() { echo "Refusing: $*; nothing landed." >&2; cleanup_integ; exit 1; }
  # (1. the cheap guards, every branch, before any work: a refusal of one lands none)
  for n in "${names[@]}"; do
    case "$seen" in *" $n "*) bfail "$n is named twice";; esac; seen="$seen$n "
    d="$PUB/.worktrees/$n/$brepo"; b="work/$n"
    if [ "${WT_LAND_BUSY:-}" != 1 ] && ! python3 "$SELF/plans.py" inuse "$n" > /dev/null 2>&1; then
      python3 "$SELF/plans.py" inuse "$n" >&2 || true; bfail "work still runs in $n's worktree (stop it first, or WT_LAND_BUSY=1)"; fi
    [ -d "$d" ] || bfail "no worktree $d"
    [ ! -f "$PUB/.worktrees/$n/.scratch-$brepo" ] || bfail "$b is scratch (a baseline, never landed)"
    [ -z "$(git -C "$d" status --porcelain --untracked-files=normal)" ] || bfail "$d has changes not committed on $b"
    [ "$(git -C "$M" rev-list --count "$bbase..$b")" -gt 0 ] || bfail "$b has no commit ahead of $bbase"
  done
  # (2. every message composed and read by the wording checks, so a wording refusal costs seconds, not a suite)
  for n in "${names[@]}"; do
    f="$PUB/.worktrees/$n/$n.land.txt"; b="work/$n"; ttl="$btitle"; bdy=""
    if [ -s "$f" ]; then ttl="$(head -1 "$f")"; bdy="$(tail -n +2 "$f" | sed '1{/^[[:space:]]*$/d;}')"
    elif [ -n "$bbody" ] && [ -s "$bbody" ]; then bdy="$(cat "$bbody")"
    else bdy="$(git -C "$M" log --reverse --format='- %s' "$bbase..$b" | sed -E 's/^- WIP: /- /')"; fi
    case "$ttl" in *[![:space:]]*) ;; *) bfail "$n's title is empty";; esac
    case "$ttl" in WIP*|Merge*|Plans:*) bfail "\"$ttl\" ($n) is not a public title (no WIP, Merge or Plans:)";; esac
    { echo "$ttl"; echo; printf '%s\n' "$bdy"; } > "$lm/$n.msg"
    if [ -f "$SELF/public_text.py" ] && ! python3 "$SELF/public_text.py" message "$lm/$n.msg" >&2; then
      bfail "$n's message is not public (above): give it a plain title and body, in $f or the given ones"; fi
  done
  # (3. the landing window: each branch asks; a queued one drops out of this batch, any other answer refuses the batch)
  rsi="$(python3 "$SELF/projectfile.py" land-window "$brepo" 2> /dev/null || true)"; keepn=()
  for n in "${names[@]}"; do
    if [ -n "$rsi" ] && [ -f "$rsi" ] && [ -z "${WT_LAND_HELD:-}" ] && [ "${WT_LAND_NOW:-}" != 1 ]; then
      wcode=0; wline="$(python3 "$rsi" window "$brepo" "$n" "$(head -1 "$lm/$n.msg")" "$lm/$n.msg" --pid $$ --wt "$HERE/wt.sh" 2>&1)" || wcode=$?
      case "$wcode" in
        0) echo "$wline"; trap 'python3 "$rsi" release --pid '"$$"' > /dev/null 2>&1 || true' EXIT ;;
        3|4) echo "$wline"; echo "$n: queued by the landing window, left out of this batch (wt.sh land $brepo $n completes it)"; continue ;;
        *) echo "$wline" >&2; bfail "the landing window could not be read for $n ($rsi window, exit $wcode); WT_LAND_NOW=1 lands regardless" ;;
      esac
    fi
    keepn+=("$n")
  done
  names=("${keepn[@]+"${keepn[@]}"}")
  [ "${#names[@]}" -gt 0 ] || { echo "Every branch of the batch is queued by the landing window; nothing to land now."; cleanup_integ; exit 0; }
  # (4. integration: each branch squash-merged in order into a scratch branch; the first that does not merge cleanly stops it)
  bash "$SELF/wt.sh" scratch "$brepo" "$integ" > /dev/null || bfail "the integration worktree could not be made"; made=1
  ok=(); shas=(); stopped=""; why=""
  for n in "${names[@]}"; do
    if ! out="$(git -C "$idir" merge --squash -q "work/$n" 2>&1)"; then
      git -C "$idir" reset -q --hard 2> /dev/null || true; stopped="$n"; why="does not merge cleanly onto the branches before it"; break; fi
    if ! PLANS_MAIN_COMMIT=1 git -C "$idir" commit -q -F "$lm/$n.msg" > /dev/null 2>&1; then
      git -C "$idir" reset -q --hard 2> /dev/null || true; stopped="$n"; why="adds nothing to the branches before it"; break; fi
    ok+=("$n"); shas+=("$(git -C "$idir" rev-parse HEAD)")
  done
  [ "${#ok[@]}" -gt 0 ] || bfail "$stopped $why"
  # (5. the repository's checks, ONCE, on the integrated tree)
  if [ -f "$HERE/commits/$brepo/check.sh" ]; then
    echo "Running $brepo's checks ONCE on the integration of ${#ok[@]} branch(es): ${ok[*]} ..."
    cout="$lm/check.out"; ccode=0
    (cd "$idir" && bash "$HERE/commits/$brepo/check.sh") > "$cout" 2>&1 || ccode=$?
    cat "$cout"
    if [ "$ccode" != 0 ]; then
      touched=""
      for n in "${ok[@]}"; do
        while IFS= read -r pth; do
          if [ -n "$pth" ] && grep -qF -- "$pth" "$cout"; then touched="$touched $n"; break; fi
        done < <(git -C "$M" diff --name-only "$bbase...work/$n")
      done
      echo "The checks failed on the integrated tree. The failure names paths of:${touched:- none of the branches (see the output above)}." >&2
      bfail "the checks failed (exit $ccode); every branch stays"
    fi
  fi
  # (6. main moves to the integration: a fast-forward when main has not moved, else the commits are picked onto it; the main
  # checkout's own copies of WT_KEEP_LOCAL files are kept across it, as in a single landing)
  keep="$(mktemp -d)"; kept=()
  for p in ${WT_KEEP_LOCAL:-}; do
    [ -n "$(git -C "$M" status --porcelain -- "$p")" ] || continue
    mkdir -p "$keep/$(dirname "$p")"; [ -e "$M/$p" ] && cp -p "$M/$p" "$keep/$p"; kept+=("$p")
    if git -C "$M" ls-files --error-unmatch -- "$p" > /dev/null 2>&1; then git -C "$M" checkout -q -- "$p"; else rm -f "$M/$p"; fi
  done
  put_back() { for p in "${kept[@]+"${kept[@]}"}"; do if [ -e "$keep/$p" ]; then cp -p "$keep/$p" "$M/$p"; fi; done; rm -r "$keep" 2> /dev/null || true; }
  if ! PLANS_MAIN_COMMIT=1 git -C "$M" merge --ff-only -q "work/$integ" > /dev/null 2>&1; then
    if ! PLANS_MAIN_COMMIT=1 git -C "$M" cherry-pick "$bbase..work/$integ" > /dev/null 2>&1; then
      git -C "$M" cherry-pick --abort 2> /dev/null || true; git -C "$M" reset -q --merge 2> /dev/null || true; put_back
      bfail "the checked integration does not land on $bbase (it moved, or a file it writes is changed in the main checkout); the branches stay"
    fi
  fi
  put_back
  # (7. what landed is tidied as a single landing does, one branch at a time; cherry-picked commits have new ids, so each
  # is found again by its subject among the newest)
  for i in "${!ok[@]}"; do
    n="${ok[$i]}"; d="$PUB/.worktrees/$n/$brepo"
    sub="$(git -C "$M" log -1 --format=%s "${shas[$i]}")"
    land_sha="$(git -C "$M" log -n "${#ok[@]}" --format='%H %s' | awk -v s="$sub" -v t=" " '{h=$1; $1=""; sub(/^ /,""); if ($0 == s) {print h; exit}}')"
    echo "Landed: $(git -C "$M" log --oneline -1 "${land_sha:-${shas[$i]}}")"
    [ -d "$PUB/.workbench" ] && printf '{"repo":"%s","sha":"%s","branch":"work/%s","at":%s}\n' "$brepo" "${land_sha:-${shas[$i]}}" "$n" "$(date +%s)" >> "$PUB/.workbench/landings.jsonl"
    if [ -n "${rsi:-}" ] && [ -f "$rsi" ]; then python3 "$rsi" unqueue "$n" > /dev/null 2>&1 || true; fi
    git -C "$M" worktree remove --force "$d"
    case "$bbody" in "$PUB/.worktrees/$n/"*) rm -f "$bbody" ;; esac
    find "$PUB/.worktrees/$n" -mindepth 1 -maxdepth 1 -type f ! -name '.scratch-*' -delete 2> /dev/null || true
    tidy "$n"; git -C "$M" branch -q -D "work/$n"
  done
  cleanup_integ
  echo "Not pushed: $(git -C "$M" rev-list --count "@{upstream}..HEAD" 2> /dev/null || echo '?') commit(s) on $bbase wait for the person's push."
  if [ -n "$stopped" ]; then
    echo "Stopped at $stopped: $why. Not landed: $stopped and every branch after it, which stay. Landed: ${ok[*]}." >&2; exit 1
  fi
  exit 0
fi

case "$what" in
  new|scratch)
    [ -n "$name" ] || usage
    [[ "$name" =~ ^[a-z0-9][a-z0-9-]*$ ]] || { echo "A name is lower case, digits and dashes: $name" >&2; exit 2; }
    [ -e "$dir" ] && { echo "Already there: $dir" >&2; exit 1; }
    mkdir -p "$(dirname "$dir")"
    git -C "$MAIN" worktree add -q -b "$br" "$dir" "${at:-$base}"
    [ -L "$PUB/.worktrees/$name/.workbench" ] || ln -s "$HERE" "$PUB/.worktrees/$name/.workbench"
    if [ "$what" = scratch ]; then
      printf 'repo=%s\nbase=%s\nat=%s\n' "$repo" "$(git -C "$dir" rev-parse HEAD)" "$(date +%s)" > "$mark"
    fi
    n=0; c=0
    if [ -f "$links" ]; then
      while IFS= read -r p; do
        [ -z "$p" ] || [ "${p#\#}" != "$p" ] && continue
        mode=link; case "$p" in "copy "*) mode=copy; p="${p#copy }";; esac
        [ -e "$MAIN/$p" ] || continue
        # (A CMAKE BUILD DIR IS NEVER COPIED: its cache names the folder it was made in, so a copy anywhere else fails. Main's
        # native/build-host once held a cache made in a sibling worktree, and every native host test failed "rebuilding build.ninja"
        # on landing; a cache made in main fails the same way once copied ("build.ninja still dirty after 100 tries", measured).
        # The worktree makes its own. 2026-12-19)
        if [ "$mode" = copy ] && [ -f "$MAIN/$p/CMakeCache.txt" ]; then
          echo "skipped $p: a CMake build dir is made fresh in the worktree (its cache names $(sed -n 's/^CMAKE_CACHEFILE_DIR:INTERNAL=//p' "$MAIN/$p/CMakeCache.txt" | head -1))" >&2
          continue
        fi
        mkdir -p "$dir/$(dirname "$p")"
        rm -rf "${dir:?}/${p:?}"
        if [ "$mode" = copy ]; then cp -cR "$MAIN/$p" "$dir/$p" 2> /dev/null || cp -R "$MAIN/$p" "$dir/$p"; c=$((c + 1))
        else ln -s "$MAIN/$p" "$dir/$p"; n=$((n + 1)); fi
      done < "$links"
    fi
    echo "$br in $dir (from ${at:+the commit }${at:-$base} at $(git -C "$MAIN" rev-parse --short "${at:-$base}"); $n ignored build inputs linked$([ "$c" -gt 0 ] && echo ", $c build outputs copied"))$([ "$what" = scratch ] && echo "; SCRATCH: never landed, wt.sh prune takes it back")"
    ;;
  path) [ -n "$name" ] || usage; echo "$dir" ;;
  drop)
    # (A WORKTREE CUT ONLY TO BUILD OR TRY SOMETHING, never landed: removed with its branch, and only when nothing would be lost:
    # no change in it beyond what git ignores, and no commit on its branch that the working branch lacks; else it says why)
    [ -n "$name" ] && [ -d "$dir" ] || { echo "No worktree $dir" >&2; exit 1; }
    [ -z "$(git -C "$dir" status --porcelain --untracked-files=no)" ] || { echo "Refusing: $dir has changes" >&2; exit 1; }
    ahead=$(git -C "$MAIN" rev-list --count "$base..$br")
    [ "$ahead" = 0 ] || { echo "Refusing: $br has $ahead commit(s) not on $base" >&2; exit 1; }
    git -C "$MAIN" worktree remove --force "$dir" && git -C "$MAIN" branch -q -D "$br"
    rm -f "$mark"; tidy "$name"
    echo "Dropped $br and $dir"
    ;;
  list)
    trees="$(git -C "$MAIN" worktree list --porcelain | awk '/^worktree /{p=substr($0,10)} /^branch /{print substr($0,8) "\t" p}')"
    git -C "$MAIN" for-each-ref --format='%(refname:short)' refs/heads/work/ | while read -r b; do
      p="$(printf '%s\n' "$trees" | awk -F'\t' -v r="refs/heads/$b" '$1 == r {print $2}')"
      if [ -z "$p" ]; then where="no worktree"
      elif [ -d "$p/build" ]; then where="build/ $(du -sh "$p/build" 2> /dev/null | cut -f1)"
      else where="no build/"; fi
      [ -f "$PUB/.worktrees/${b#work/}/.scratch-$repo" ] && where="$where, scratch"
      echo "$b: $(git -C "$MAIN" rev-list --count "$base..$b") commit(s) ahead of $base; $where"
    done
    ;;
  prune)
    # (ONLY what scratch recorded is looked at: a marker names the worktree; it goes only with no change in it (untracked files
    # count, ignored ones such as build/ do not: they are what is freed) and no commit on its branch past the one it was cut from)
    shopt -s nullglob; n=0; freed=0
    for m in "$PUB"/.worktrees/*/.scratch-*; do
      nm="$(basename "$(dirname "$m")")"; rp="${m##*/.scratch-}"
      [ -z "$repo" ] || [ "$rp" = "$repo" ] || continue
      d="$PUB/.worktrees/$nm/$rp"; b="work/$nm"; M="$PUB/$rp"; cut="$(sed -n 's/^base=//p' "$m")"; why=""
      if [ ! -d "$M/.git" ]; then why="no repo $M"
      elif [ ! -d "$d" ]; then why="no worktree at $d"
      elif [ -n "$(git -C "$d" status --porcelain --untracked-files=normal 2> /dev/null || echo unreadable)" ]; then why="it has changes"
      elif [ "$(git -C "$d" symbolic-ref -q --short HEAD 2> /dev/null)" != "$b" ]; then why="it is not on $b"
      elif [ -z "$cut" ] || [ "$(git -C "$M" rev-list --count "$cut..$b" 2> /dev/null || echo '?')" != 0 ]; then why="$b has commits of its own"
      fi
      if [ -n "$why" ]; then echo "Kept $d: $why"; continue; fi
      k="$(du -sk "$d" | cut -f1)"
      git -C "$M" worktree remove --force "$d" && git -C "$M" branch -q -D "$b"
      rm -f "$m"; tidy "$nm"
      echo "Pruned $b ($d): freed $((k / 1024)) MB"; n=$((n + 1)); freed=$((freed + k))
    done
    echo "Pruned $n scratch worktree(s), freed $((freed / 1024)) MB"
    ;;
  land)
    # (DURABILITY 2026-12-16: a landing removed work/fmeasure's worktree under its running plays; never land a worktree work still runs in)
    if [ "${WT_LAND_BUSY:-}" != 1 ] && ! python3 "$SELF/plans.py" inuse "$3" >/dev/null 2>&1; then
      python3 "$SELF/plans.py" inuse "$3"; echo "wt.sh land: refused, work still runs in the worktree (stop it first, or WT_LAND_BUSY=1 to land anyway)"; exit 1
    fi
    [ -n "$name" ] && [ -d "$dir" ] || usage
    [ ! -f "$mark" ] || { echo "Refusing: $br is scratch (a baseline, never landed); wt.sh drop or prune takes it back" >&2; exit 1; }
    [ -z "$(git -C "$dir" status --porcelain --untracked-files=normal)" ] || {
      echo "Refusing: $dir has changes not committed on $br:" >&2; git -C "$dir" status --short >&2; exit 1; }
    ahead="$(git -C "$MAIN" rev-list --count "$base..$br")"
    [ "$ahead" -gt 0 ] || { echo "Nothing to land: $br has no commit ahead of $base." >&2; exit 1; }
    # (what the project file says of the paths the branch changes, e.g. a build made through links that wants rebuilding)
    git -C "$MAIN" diff --name-only "$base...$br" | python3 "$SELF/projectfile.py" land-notes "$repo" "$br" "$base" >&2 || true
    # (THE LANDING WINDOW, 2026-12-14, for a repository whose project file names a window program (LAND_WINDOW): a landing
    # while that repository's own long run goes (a training pass, say) would stop the run or change its scripts under it. So
    # the program is asked first: "<program> window <repo> <name> <title> <body> --pid <pid> --wt <wt.sh>". Exit 3: something
    # runs or another landing holds the window, so this one is QUEUED, and the program lands it later; exit 4: queued behind
    # others with nothing running, so the program lands the queue now ("<program> land"). Exit 0: this landing holds the
    # window until it exits, landed or not (the trap gives it back: "<program> release --pid <pid>"). WT_LAND_HELD: the program
    # is landing its queue and holds the window itself. WT_LAND_NOW=1: skipped, for a person who knows.)
    rsi="$(python3 "$SELF/projectfile.py" land-window "$repo" 2> /dev/null || true)"
    if [ -n "$rsi" ] && [ -f "$rsi" ] && [ -z "${WT_LAND_HELD:-}" ] && [ "${WT_LAND_NOW:-}" != 1 ]; then
      wcode=0; wline="$(python3 "$rsi" window "$repo" "$name" "${4:-}" "${5:-}" --pid $$ --wt "$HERE/wt.sh" 2>&1)" || wcode=$?
      case "$wcode" in
        0) echo "$wline"; trap 'python3 "$rsi" release --pid '"$$"' > /dev/null 2>&1 || true' EXIT ;;
        3) echo "$wline"; exit 0 ;;
        # (EXIT 4, THE QUEUE DRAINED NOW: the program's `land` is run here, and where it leaves this landing queued (it exits
        # nonzero: refused, or a pass still running; its own output above says which) the next step is said, 2026-12-18: the
        # bare "refused" left a person to find that `land` is also what retries a refused landing)
        4) echo "$wline"; lcode=0; python3 "$rsi" land || lcode=$?
           if [ "$lcode" != 0 ]; then
             echo "wt.sh land: $name is still queued, not merged (the line above says why: refused, or a pass still running). Fix that, then 'python3 $rsi land' completes it (it retries a refused landing); 'python3 $rsi unqueue $name' drops it. The branch stays at $dir." >&2
           fi
           exit "$lcode" ;;
        *) echo "$wline" >&2; echo "Refusing: the landing window could not be read ($rsi window, exit $wcode); nothing landed. WT_LAND_NOW=1 lands regardless." >&2; exit 1 ;;
      esac
    fi
    # (FAIL FAST, 2026-12-20: the title and its public-text check run BEFORE the repository's checks, so a wording refusal costs
    # seconds, not a suite: one landing was refused twice for wording only after an eight-minute check run.)
    # (ONE COMMIT PER LANDING, A PUBLIC TITLE AND DESCRIPTION The branch's own commits (WIP and all) are
    # squashed into one commit on main: its title says what changed for someone using the app, its body why, in plain words, no
    # plan ids, no "WIP", no trailers. The title is $4; the body is the file $5, else the branch's own subjects as a list.
    # workbench/public_text.py reads the composed message and the landing is refused, nothing merged, when it is not fit
    # for a public repository: a private plan or step id, a path on one machine, a WIP/Merge/Plans: title.)
    title="${4:-}"
    # (2026-12-19: a branch whose only message was the one word 'rename' landed with the title 'rename'. A title argument that
    # was GIVEN but is blank is refused; with none given, the branch's newest subject - as the training lander (tool/training/
    # branch.py) writes it, a plain line such as "The model is b" - is used only when it has at least two words, else refused.
    # WIP/Merge/Plans: still refused)
    if [ "$#" -ge 4 ]; then
      case "$title" in *[![:space:]]*) ;; *) echo "Refusing: the landing's title is empty: wt.sh land <Repo> <name> \"<title>\" [<body file>]" >&2; exit 1;; esac
    else
      title="$(git -C "$MAIN" log -1 --format=%s "$br")"
      if [ "$(printf '%s' "$title" | wc -w)" -lt 2 ]; then
        echo "Refusing: the branch's newest message \"$title\" is not a title: give one: wt.sh land <Repo> <name> \"<title>\" [<body file>]" >&2; exit 1
      fi
    fi
    case "$title" in WIP*|Merge*|Plans:*) echo "Refusing: \"$title\" is not a public title (no WIP, Merge or Plans:)" >&2; exit 1;; esac
    msg="$(mktemp)"
    { echo "$title"; echo
      if [ -n "${5:-}" ] && [ -s "$5" ]; then cat "$5"
      else git -C "$MAIN" log --reverse --format='- %s' "$base..$br" | sed -E 's/^- WIP: /- /'; fi; } > "$msg"
    pt="$SELF/public_text.py"
    if [ ! -f "$pt" ]; then echo "(public text check skipped: no $pt here)" >&2
    elif ! python3 "$pt" message "$msg" >&2; then
      rm -f "$msg"
      echo "Refusing: the message is not public (above). Give a plain title and a body file: wt.sh land <Repo> <name> \"<title>\" <body file>. The branch stays at $dir." >&2
      exit 1
    fi
    # (the same checks a snapshot had to pass, on the branch's own tree)
    if [ -x "$HERE/commits/$repo/check.sh" ] || [ -f "$HERE/commits/$repo/check.sh" ]; then
      echo "Running $repo's checks in the worktree ..."
      (cd "$dir" && bash "$HERE/commits/$repo/check.sh") || { rm -f "$msg"; exit 1; }
    fi
    # (a file the merge would write that is changed but not committed in the main checkout stops it: git says which)
    # (A MERGE THAT CONFLICTS IS UNDONE AT ONCE: the main checkout is where training runs, and it is never left half-merged. The
    # branch and its worktree stay, named, for a person: found 2026-12-09 when a training cycle's change began landing by merge.)
    # (WT_KEEP_LOCAL="<path> ...": the main checkout's own uncommitted copies of these files are kept. An engine candidate's patch
    # stays on the source for days with a newer one, not yet measured, on the same files; the branch commits only the measured
    # one. Just before the merge those copies are saved and put back to HEAD, and right after it, landed or not, they are laid
    # back: the window is the merge itself, under a second.)
    keep="$(mktemp -d)"; kept=()
    for p in ${WT_KEEP_LOCAL:-}; do
      [ -n "$(git -C "$MAIN" status --porcelain -- "$p")" ] || continue
      mkdir -p "$keep/$(dirname "$p")"; [ -e "$MAIN/$p" ] && cp -p "$MAIN/$p" "$keep/$p"; kept+=("$p")
      if git -C "$MAIN" ls-files --error-unmatch -- "$p" > /dev/null 2>&1; then git -C "$MAIN" checkout -q -- "$p"; else rm -f "$MAIN/$p"; fi
    done
    put_back() { for p in "${kept[@]+"${kept[@]}"}"; do if [ -e "$keep/$p" ]; then cp -p "$keep/$p" "$MAIN/$p"; fi; done; rm -rf "$keep"; }
    if ! out="$(git -C "$MAIN" merge --squash -q "$br" 2>&1)" || ! PLANS_MAIN_COMMIT=1 git -C "$MAIN" commit -q -F "$msg" 2>> /dev/null; then
      git -C "$MAIN" reset -q --merge 2> /dev/null || true
      put_back; rm -f "$msg"
      echo "$out" >&2
      echo "Refusing: $br does not land on $base cleanly; nothing landed, the main checkout as it was. The branch stays at $dir." >&2
      exit 1
    fi
    rm -f "$msg"
    put_back
    echo "Landed: $(git -C "$MAIN" log --oneline -1)"
    # (A landing that got through leaves its name in the landing window's queue, which would try to land it again: take it off
    # there, best effort, and never fail the landing over it. rsi is the project file's window program, set above even when
    # WT_LAND_NOW=1 skipped the window.)
    if [ -n "${rsi:-}" ] && [ -f "$rsi" ]; then python3 "$rsi" unqueue "$name" > /dev/null 2>&1 || true; fi
    # (a squashed landing is one plain commit on main, with no trailer saying so: the workspace's ledger records which commit
    # each worktree landed as, so the training board's Review tab can say "landed from work/<name>"; a clone has no ledger)
    [ -d "$PUB/.workbench" ] && printf '{"repo":"%s","sha":"%s","branch":"%s","at":%s}\n' "$repo" "$(git -C "$MAIN" rev-parse HEAD)" "$br" "$(date +%s)" >> "$PUB/.workbench/landings.jsonl"
    git -C "$MAIN" worktree remove --force "$dir"
    # (a body file kept in this worktree's own folder, beside the checkout, goes with it: it would keep the folder from being tidied)
    case "${5:-}" in "$PUB/.worktrees/$name/"*) rm -f "$5" ;; esac
    # (and any other loose file an agent put in that folder - msg.txt, body.txt, notes - goes too, 2026-12-18: each kept the folder
    # from being tidied. Only plain files at the folder's top: a sibling repo's worktree (a folder) and any .scratch-* record are
    # never touched, and the folder is then removed by tidy only when nothing else is left in it)
    find "$PUB/.worktrees/$name" -mindepth 1 -maxdepth 1 -type f ! -name '.scratch-*' -delete 2> /dev/null || true
    tidy "$name"
    git -C "$MAIN" branch -q -D "$br"   # (squashed: its commits are not on main by name)
    echo "Not pushed: $(git -C "$MAIN" rev-list --count "@{upstream}..HEAD" 2> /dev/null || echo '?') commit(s) on $base wait for the person's push."
    ;;
  guard)
    # (THE MAIN CHECKOUT GUARD (the person, 2026-12-18, "All three"): the main checkout only receives landings, and now it is
    #  enforced, not only written down. core.hooksPath points at bin/githooks; the repo's own hooks folder, if it had one, is
    #  kept in plans.chainHooksPath and still runs after. plans.guard marks the repo for bin/edit-guard.py)
    hooks="$SELF/githooks"; cur="$(git -C "$MAIN" config --get core.hooksPath || true)"
    case "${name:-on}" in
      on)
        if [ "$cur" != "$hooks" ]; then
          if [ -n "$cur" ]; then git -C "$MAIN" config plans.chainHooksPath "$cur"; else git -C "$MAIN" config --unset plans.chainHooksPath 2> /dev/null || true; fi
          git -C "$MAIN" config core.hooksPath "$hooks"
        fi
        git -C "$MAIN" config plans.guard on
        echo "$repo: main checkout guarded (commits need wt.sh land or PLANS_MAIN_COMMIT=1; edits go to a worktree)$(git -C "$MAIN" config --get plans.chainHooksPath > /dev/null && echo "; its own hooks ($(git -C "$MAIN" config --get plans.chainHooksPath)) still run")" ;;
      off)
        ch="$(git -C "$MAIN" config --get plans.chainHooksPath || true)"
        if [ "$cur" = "$hooks" ]; then
          if [ -n "$ch" ]; then git -C "$MAIN" config core.hooksPath "$ch"; else git -C "$MAIN" config --unset core.hooksPath || true; fi
        fi
        git -C "$MAIN" config --unset plans.chainHooksPath 2> /dev/null || true
        git -C "$MAIN" config --unset plans.guard 2> /dev/null || true
        echo "$repo: main checkout not guarded" ;;
      status) [ "$cur" = "$hooks" ] && [ "$(git -C "$MAIN" config --get plans.guard || true)" = on ] && echo "$repo: guarded" || echo "$repo: not guarded" ;;
      *) usage ;;
    esac ;;
  *) usage ;;
esac

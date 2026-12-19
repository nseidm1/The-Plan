#!/bin/bash
# plugin-hook.sh <stop|edit> - THE PLUGIN'S HOOKS (hooks/hooks.json), one door for both, so a project that does not use The Plan
# is never touched. stdin is the hook's JSON, passed on as it is.
#   stop  the turn-end check (turn-end.py), ON BY DEFAULT (2026-12-19): a project with no plans folder gets one
#         ($CLAUDE_PROJECT_DIR/.workbench/plans; a .workbench it makes carries a .gitignore of "*", so it never shows in a
#         repository's status), and on an empty plans folder turn-end.py prints nothing. A PLANS_DIR set by hand that does not
#         exist is left alone. It runs the project's own turn-end.py
#         when the plans folder holds one (a link to a checkout of this repository: the repository stays the source, so an
#         installed copy that lags it cannot hold a turn on old rules), else the one beside this script.
#   edit  the main-checkout edit guard (edit-guard.py): it acts only on a repository a person guarded (wt.sh guard), so it
#         needs no plans folder.
# (2026-12-18: the Stop hook was wired by hand in a settings file that became a dangling link when the tools moved, and it did
# not run for two days; installed as a plugin, the hooks come with the install.)
here="$(cd "$(dirname "$0")" && pwd)"
case "${1:-}" in
  stop)
    wb="${PLANS_DIR:-${CLAUDE_PROJECT_DIR:-$PWD}/.workbench}"
    if [ ! -d "$wb/plans" ]; then
      [ -n "${PLANS_DIR:-}" ] && exit 0   # (a plans folder named by hand is the person's to make)
      [ -d "$wb" ] || { mkdir -p "$wb" && printf '*\n' > "$wb/.gitignore"; } || exit 0
      mkdir -p "$wb/plans" || exit 0
    fi
    t="$wb/turn-end.py"; [ -f "$t" ] || t="$here/turn-end.py"
    PLANS_DIR="$wb" exec python3 "$t" ;;
  edit) exec python3 "$here/edit-guard.py" ;;
  *) echo "plugin-hook.sh stop|edit" >&2; exit 2 ;;
esac

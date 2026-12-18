#!/usr/bin/env python3
"""edit-guard.py - THE MAIN CHECKOUT GUARD, AT EDIT TIME: a Claude Code PreToolUse hook (Edit, Write, NotebookEdit). It refuses a
write to a file in a repository's MAIN checkout when that repository is guarded (`wt.sh guard <repo>` sets git config plans.guard
on), so the edit goes to a worktree and lands through wt.sh, as the main checkout only receives landings. Allowed: a worktree (its
.git is a file), an unguarded repository, a path outside any repository, and a file git ignores there (build outputs, data).
(2026-12-18: an agent edited a main checkout by mistake and only its own care moved the work to a worktree.)

Wire it in the project's .claude/settings.json:
  {"hooks": {"PreToolUse": [{"matcher": "Edit|Write|NotebookEdit",
     "hooks": [{"type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/The-Plan/bin/edit-guard.py\""}]}]}}
A shell command (sed -i, a redirect) is not seen here: the commit guard (githooks) still refuses its commit."""
import json, os, subprocess, sys


def repo_of(path):
    """(top, is_main) for the repository holding path: the nearest folder upward with a .git; is_main when .git is a folder"""
    d = os.path.dirname(os.path.abspath(path))
    while d and d != os.path.dirname(d):
        g = os.path.join(d, '.git')
        if os.path.isdir(g): return d, True
        if os.path.isfile(g): return d, False
        d = os.path.dirname(d)
    return None, False


def verdict(path):
    """None to allow, or the reason to refuse"""
    if not path: return None
    top, main = repo_of(path)
    if not top or not main: return None
    git = lambda *a: subprocess.run(['git', '-C', top, *a], capture_output=True, text=True)
    if git('config', '--get', 'plans.guard').stdout.strip() != 'on': return None
    rel = os.path.relpath(os.path.abspath(path), top)
    if git('check-ignore', '-q', '--', rel).returncode == 0: return None
    repo = os.path.basename(top)
    return (f'{rel} is in the main checkout of {repo}, which only receives landings. Make the change in a worktree: '
            f'bash .workbench/wt.sh new {repo} <name>, edit the file under .worktrees/<name>/{repo}/, then wt.sh land.')


def main():
    try: e = json.load(sys.stdin)
    except ValueError: return 0
    ti = e.get('tool_input') or {}
    why = verdict(ti.get('file_path') or ti.get('notebook_path') or '')
    if why:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                                 'permissionDecisionReason': why}}))
    return 0


if __name__ == '__main__':
    sys.exit(main())

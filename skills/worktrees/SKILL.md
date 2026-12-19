---
name: worktrees
description: Use before changing code in any repository a plan names, and when landing a change. Work happens on a branch in its own worktree and lands as one commit; the main checkout only receives landings, and a guarded one refuses edits and commits.
---

# Worktrees and landing

- Start: `bash .workbench/wt.sh new <repo> <name>`: branch `work/<name>` in `.worktrees/<name>/<repo>`. Edit there, never in the
  main checkout (a guarded one refuses an Edit or Write there, and a commit). Ignored inputs are linked from the main checkout;
  build outputs (a `copy <path>` line in `<plans folder>/commits/<repo>/LINKS.txt`) are the worktree's own copy.
- Commit on the branch, then land: write the body to a file, check it with
  `python3 The-Plan/bin/public_text.py message <file>` (title, blank line, body: a digit right before `,` `)` or `: ` reads as a
  step id, and plan words are refused), then `bash .workbench/wt.sh land <repo> <name> "<title>" <body file>`. It runs the
  repository's checks in the worktree, squashes the branch onto main as one commit, and removes the worktree. It never pushes:
  pushing is the person's.
- A landing that queues behind a running program says so; `rsi.py land` (where the project has one) completes it.
- `wt.sh guard <repo> on|off|status` turns the main-checkout guard on or off; `wt.sh list <repo>`, `drop`, `prune` tidy.

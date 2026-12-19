---
description: What was started and never cleaned up - servers, jobs, worktrees, files on other machines - and what to do with each
---

Run `python3 .workbench/turn-end.py --stale` and list each item it names, grouped: servers and jobs, worktrees, files on other
machines, steps owed a start or a question. For each, say what it is and propose stop, remove (saving what must be kept), own
(`plans.py owns <plan> <id> <kind>:<what>` or `plans.py job add ... --owns`), or keep with a reason. Ask before deleting
anything.

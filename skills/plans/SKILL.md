---
name: plans
description: Use when work is bigger than a handful of edits, when the person asks to plan, start, pause, check on or close work, or asks "status?" / "what's running?" / "what's next?". Plans live as ledgers that plans.py keeps; every running step is watched and every step ends clean.
---

# Plans: the ledger, run step by step

The plans folder is `PLANS_DIR`, else `.workbench/` in the project. Every command is `python3 .workbench/plans.py ...`
(a link to The-Plan's `bin/plans.py`). Read `docs/GUIDE.md` in The-Plan for the whole table; the ones used every day:

- `plans.py` lists every plan; `show <plan>` its steps; `running` every running step with its watch and its log's newest line
  (read it after any restart, never memory).
- A new plan: `new <name> draft "<title>" --repos "<repo ...>"`, then `add <name> <id> "<step>" --needs halo|phone|mac|coder|person`
  or `--waits <on> --why "<why>"`. It is confirmed only with the person's own words: `confirm <name> "<their words>"`.
- Starting a step: write its log, `watch <name> <id> "<process regex>" --log <log> --quiet <min>`, then `set <name> <id> running`.
  A subagent's step: `brief`, launch, `agent <name> <id> <agent id>`; its report: `agent-ended <agent id>`.
- Ending one: `set <name> <id> done "<result>" --commit <sha>`; a step with landed code says `code by: route` or
  `code by: hand, because <why>`. Waiting: `wait <name> <id> <on> "<why>"`. The next step in words: `next <name> "<text>"`.
- A direction from the person is a rule: `rule <name> "<their words>"`.
- What runs in the background is the export's `background` (the dashboard's State card); a long-lived server or tunnel is
  registered: `job add <name> "<what it is for>" --check "<process regex>" | --url <health address> --owns "server:<port>"`.

The Stop hook (`turn-end.py`, wired by this plugin) holds a turn whose plans do not say what is true: a step that changed and
was not logged, something left running that no step owns, a free machine with a step waiting for it, a question owed to the
person. It holds a turn once; act on it, or say why not.

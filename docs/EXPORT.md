# The export: `plans.json`

`python3 bin/plans.py export` writes `plans.json` into the plans folder (`PLANS_DIR`) and prints its path. It is rebuilt from the
ledgers (`<plans folder>/plans/*.json`) every time a plan changes, so it is always as new as the last command. The read-only
dashboard (`bin/serve.py`) serves the same data at `GET /api/plans`, with one extra field, `now`. This is the contract for any
richer dashboard: read this JSON, never the ledgers.

## Top level

| Field   | Type   | Meaning                                                                                                           |
| ------- | ------ | ----------------------------------------------------------------------------------------------------------------- |
| `at`    | number | Unix time (seconds) the export was built. A page can warn when it is old.                                         |
| `plans` | array  | One object per plan, sorted: running, ready to close, the rest open, then done and shelved newest finished first. |
| `now`   | number | Only from `/api/plans`: the server's clock, so "2 h ago" is right even if the browser's clock is not.             |

`background` (array) lists what runs in the background right now, for a "State" card: one object per agent at work on steps,
running step watched by a process, standing job (`plans.py job add <name> "<what it is for>" [--plan P] [--step S] [--machine M]
[--check "<process regex>"] [--log <path>]`) and the wake loop. Fields: `kind` (`agent`, `process`, `job`, `wake`), `id`, `what`
(its purpose), `steps` (`plan`, `num`, `id`, `step`, `status` of each step it serves), `machine`, `since`, `log`, `last` (the
log's newest line), `log_at`, and `live` (`true`, `false`, or `null` when it cannot be checked from this machine).

## A plan

| Field            | Type    | Meaning                                                                                                                        |
| ---------------- | ------- | ------------------------------------------------------------------------------------------------------------------------------ |
| `plan`           | string  | The plan's name, its key everywhere (`plans.py show <plan>`). Unique.                                                          |
| `num`            | number  | The plan's number, how people refer to it. May be missing on a very old ledger.                                                |
| `title`          | string  | The plan's title.                                                                                                              |
| `file`           | string  | The plan's Markdown file, relative to the plans folder (`done/PLAN-x.md` once finished).                                       |
| `ledger`         | boolean | Always `true` today: the plan has a step ledger.                                                                               |
| `state`          | string  | One of `draft`, `confirmed`, `running`, `paused`, `done`, `shelved`. `draft` is not yet agreed with the person.                |
| `confirmed`      | string  | The "Confirmed:" line from the top of the plan's body (who agreed, when, to what); empty if none.                              |
| `next`           | string  | What happens next, one line. Empty when the plan is done.                                                                      |
| `latest`         | string  | The newest log entry, as `<title> <text>`, flattened to one line and cut at 600 characters.                                    |
| `md_next`        | string  | Kept for old readers; always empty.                                                                                            |
| `updated`        | number  | Unix time of the last change to the ledger.                                                                                    |
| `steps`          | array   | The plan's steps in order (below).                                                                                             |
| `outcome`        | string  | One line on how a `done` or `shelved` plan ended; empty while it is open. `plans.py state <plan> done "<outcome>"` (required). |
| `finished_at`    | number  | Unix time a `done` or `shelved` plan closed (its last log entry's time on an older ledger); `null` while open.                 |
| `ready_to_close` | boolean | True for an open plan whose every step is done or dropped (one done): it only waits to be closed.                              |
| `count`          | object  | Steps per status: `pending`, `running`, `waiting`, `blocked`, `done`, `dropped`. Every key is always present.                  |

The number of steps that count is `len(steps) - count.dropped`; a progress bar is `count.done` of that.

## A step

| Field    | Type   | Meaning                                                                                                                                       |
| -------- | ------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`     | string | The step's id within its plan (`"6"`, or a name). Unique in the plan.                                                                         |
| `step`   | string | What the step is, one line.                                                                                                                   |
| `status` | string | `pending` (not started), `running`, `waiting` (on something outside it), `blocked` (needs the person), `done`, `dropped` (cut from the plan). |
| `note`   | string | A short note on the step's state: why it waits, what is being tried. May be empty.                                                            |
| `commit` | string | The commit that finished the step, if any. Show the first 8 characters.                                                                       |
| `group`  | string | A heading the step sits under. Consecutive steps with the same `group` form one section. May be empty.                                        |
| `at`     | number | Unix time of the step's last status change; `0` if never changed.                                                                             |

Other fields may appear on steps and plans (a project can add its own). Readers ignore what they do not know and never
require more than the fields above.

## Build your own view: a short guide for an agent

1. Fetch `/api/plans` (or read `plans.json`). Treat a failed fetch as "out of date", not as "no plans".
2. Split `plans` into outstanding (`state` not `done` or `shelved`) and finished. Show outstanding first, in the given order; a `ready_to_close` plan gets a pill saying so, and finished plans fold into one row each (title, Done or Shelved, `finished_at`, `count.done` of the total, `outcome`).
3. Per plan: show `num` and `title`, the `state` as a pill, `count.done` of `len(steps) - count.dropped`, and a bar made of
   `count` in the order done, running, waiting, blocked, pending.
4. Show what needs attention: steps with `status` `running` ("Now") and `blocked` ("Needs you"), then `next`, then `latest`.
5. Offer every step grouped by `group`, with a mark per `status` and `commit[:8]` when set.
6. Redraw only when the data changed (compare the JSON text, plus the minute if you print "ago" words), keep what the reader
   opened open, and poll every few seconds. The view only ever reads: all changes go through `plans.py`.

`web/app.js` is a complete example of these six steps in about a hundred lines of plain JavaScript.

# The project file

The core tools know plans, steps, watches, worktrees and commit hygiene, and nothing about any one project. What only your
project has — a remote machine steps run on, phones, a guard that stops new work on a machine short of memory, model
servers, processes worth naming at the end of a turn, a window in which landings may happen — goes in a project file: a
Python file the core loads when it is there.

- `PLANS_PROJECT=<file>` names it; `PLANS_PROJECT=none` turns it off.
- Otherwise it is `<plans folder>/plan_project.py`, where that exists.
- With no project file, every feature below is off and the core works alone.

Keep the project file with the project, not in this repository. [examples/plan_project.py](../examples/plan_project.py) is
one to start from. Every name is optional. Functions take the core module as their first argument: `P` is `plans.py`
(`P.WB` the plans folder, `P.ROOT` its parent, `P.LEDGERS`, `P.step`, `P.die`, `P.shlex_q`, `P.monitorable`), `T` is
`turn-end.py` (`T.sh`, `T.PUB`, `T.WB`, `T.plans()`, `T.handoff_notice()`).

## Read by plans.py

| Name                             | What it is                                                                                                                                                                                                                                                                         |
| -------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `RESOURCES`                      | what a step can need or wait on (`plans.py needs`, `wait`), `person` included                                                                                                                                                                                                      |
| `ROUND_MACHINES`                 | machines a step marked as a round (`plans.py round`) holds alone while it runs: no other step holding one is set running                                                                                                                                                           |
| `guard(P)`                       | `''` when new work may start on this machine, else why not                                                                                                                                                                                                                         |
| `GUARD_RESOURCE`                 | `set running` is guarded for a step that needs this resource, or needs nothing                                                                                                                                                                                                     |
| `GUARD_REFUSAL`                  | the refusal, a format string with `{sid}`, `{g}`, `{plan}`                                                                                                                                                                                                                         |
| `GUARD_WAKE`, `GUARD_TURN`       | what the wake and the Stop hook say when the guard refuses (`{g}`)                                                                                                                                                                                                                 |
| `OWN_KINDS`, `OWN_LABELS`        | the kinds a step can own (`plans.py owns`), in order, and how the agent brief names each                                                                                                                                                                                           |
| `owned_live(P, kind, what)`      | is a thing of the project's own kind still there; `None` for a kind that is not the project's                                                                                                                                                                                      |
| `orphans(P)`                     | what is left behind that no step owns: each a line the Stop hook holds the turn for                                                                                                                                                                                                |
| `COMMANDS`, `READ_ONLY_COMMANDS` | `{name: fn(P, args)}`: commands the project adds; read-only ones take no lock                                                                                                                                                                                                      |
| `WATCH`                          | `{name: fn(P, L, step id, value, options)}`: `plans.py watch <plan> <id> --<name> <value>`                                                                                                                                                                                         |
| `PATH_PREFIX`, `PATH_HELP`       | a prefix `plans.py paths` accepts for paths elsewhere (`box:`), and how its refusal says so                                                                                                                                                                                        |
| `BRIEF_SCOPE`                    | the brief's SCOPE rule, a format string with `{root}` and `{land}`                                                                                                                                                                                                                 |
| `BRIEF_RULES`                    | `[(MARK, text)]`: rules every agent brief carries after MONITORABLE (`{P} {wb} {root} {machine} {plan} {sid} {log}`)                                                                                                                                                               |
| `CODE_ROUTE`                     | a sentence: the project's cheap way to write code (the command, when to use it). Briefs carry it as `CODE ROUTE:`; a step with a landed commit is not set done unless its result says `code by: route` or `code by: hand, because <why>` (`--no-code` exempts); `show` counts both |

## Read by turn-end.py

| Name                          | What it is                                                                                                                                               |
| ----------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `resources(T, ps)`            | `{resource: what of it is free}`, `''` for none; a `MULTI` resource lists its free ones                                                                  |
| `MULTI`, `CAPACITY`, `LABELS` | resources with several of themselves; how many running steps a machine holds at once (default 1; each running step that needs it takes one place); names |
| `PRIORITY`                    | plan names, first first, when two plans want one resource                                                                                                |
| `running(T)`                  | what runs that is worth naming at a turn's end                                                                                                           |
| `snapshots(T)`                | what waits on the console                                                                                                                                |
| `notices(T)`                  | notices; call `T.handoff_notice()` to keep the handoff-age notice                                                                                        |
| `leftovers(T)`                | what a turn left behind in a repository (a stash, a landed branch): each holds the turn                                                                  |

## Read by wt.sh

| Name                                    | What it is                                                                                 |
| --------------------------------------- | ------------------------------------------------------------------------------------------ |
| `LAND_WINDOW`                           | `{repo: program}` (a path under the root): landings of that repository wait for its window |
| `land_notes(repo, branch, base, paths)` | lines to say before a landing, from the paths the branch changes                           |

A landing-window program is asked `<program> window <repo> <name> <title> <body> --pid <pid> --wt <wt.sh>` before a
landing. Exit 0: the landing holds the window, given back with `<program> release --pid <pid>` when wt.sh exits. Exit 3:
the landing is queued and the program lands it later. Exit 4: queued behind others with nothing running, so wt.sh runs
`<program> land` at once. Anything else refuses the landing. `WT_LAND_NOW=1` skips the window.

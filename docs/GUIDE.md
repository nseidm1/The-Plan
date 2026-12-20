# The Plan: setup and reference

Everything needed to install, wire and run The Plan. The [README](../README.md) shows what it does.

## The workflow, in full

1. **Ask.** The person directing the work (the console) asks the agent to start a plan.
2. **Draft.** The agent drafts it: the goal, what already exists, the rules every piece keeps, and stages of items, each
   with _Done when_ (what a person would see, or a test would prove) and _Checked by_ (the suite, a device, a measured
   number). See [PLAN.md](PLAN.md) and [PLAN-TEMPLATE.md](PLAN-TEMPLATE.md).
3. **Iterate.** The agent and the console revise it together. A plan is numbered and stays mutable toward its goal.
4. **Review.** The agent shows the plan for review.
5. **Accept.** Only once the console accepts it does the agent record the acceptance, in the console's own words
   (`plans.py confirm`), and start working the steps. `confirm` runs `plan-check.sh` first and refuses a plan that is not
   ready to run.
6. **Steps are watched.** Every running step has a progress log and a quiet limit (`plans.py watch`). A step whose
   process ended, or whose log went quiet past its limit, wakes the agent (`plans.py wake`); a step is set running only
   once it is watched. A step's job that wrote its end line (`ENDED`, `FAILED`, a stamped `DONE`) is not running, even
   while its log stays fresh; `plans.py then` records what comes after it, and the wake and the Stop hook say it.
   The wake also returns when a machine frees for a step waiting on it, and when the machine guard starts refusing and
   holds for two checks (not while it already refuses, and not when it clears: a machine that frees wakes the agent
   through the step waiting on it).
7. **Standing order.** `plans.py order` records the steps the console ordered and a spend cap. When a machine frees,
   the next step of that order waiting on it is started without asking, and reported; a step outside the order, spend
   past the cap, a landing or a push is still asked first.
8. **End clean.** A step registers what it starts that outlives a command (a server, a worktree, a path, a process:
   `plans.py owns`), and cannot be set done while any of it is still there, unless it is released with a reason.

The **Stop hook** (`bin/turn-end.py`) runs at the end of every agent turn. It reads the plans against the machine and holds
the turn, with the reasons, while the plans say something untrue: a step that changed with no status entry, a running step
whose process is gone, a stalled log, a step blocked on the console that was never asked, idle work that could run, steps
running with no wake armed. It holds a turn only for something new since its last hold in that session; the same problems
again end the turn with one line (`unchanged since the last hold: N item(s): ...`). It never holds the turn that queued a
context reset (the context-reset plugin's `reset`), so the two plugins work together: a hold would delay the clear and suppress
that plugin's advice, which steps aside when another Stop hook blocked. On an empty plans folder it prints nothing.

## Quick start

Lay the folders out like this (the plans folder sits beside your repositories):

```
work/
  .workbench/          the plans folder: plans/ (one JSON ledger per plan), plans.json, PLAN-<name>.md
  The-Plan/            this repository
  YourRepo/            a repository your plans change
```

```bash
cd work
git clone https://github.com/nseidm1/The-Plan.git
mkdir -p .workbench
P="python3 The-Plan/bin/plans.py"

$P new search draft "Search that finds by meaning" --repos YourRepo
$P add search S1 "index the documents" --group "Stage 1"
$P add search S2 "answer a query from the index"
$P show search                      # or: $P show 1 (plans are numbered)
$P confirm search "Looks right, go."  # once the console has accepted it
```

The plans folder can live anywhere: set `PLANS_DIR` to it. Every tool reads the same variable.

## The commands

`python3 bin/plans.py` with no arguments lists every plan, one line each. The full reference is in the tool's own help
(the top of `bin/plans.py`); the ones used every day:

| Command                                                                                          | What it does                                                                                                                                                                                    |
| ------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `new <name> draft "<title>" --repos "<repo ...>"`                                                | a new plan, always a draft                                                                                                                                                                      |
| `add <name> <id> "<step>" --needs R \| --waits ON --why W`                                       | a step, with what it runs on or waits on                                                                                                                                                        |
| `confirm <name> "<the console's words>"`                                                         | the plan is accepted; refused unless `plan-check.sh` passes                                                                                                                                     |
| `show <name>` / `md <name>`                                                                      | its steps / its markdown, generated from the ledger                                                                                                                                             |
| `log <name> "<entry>"` / `next <name> "<text>"`                                                  | a status entry / the plan's next step, in words                                                                                                                                                 |
| `watch <name> <id> "<regex>" --log <path> --quiet <min>`                                         | the process and the progress log that cover a running step                                                                                                                                      |
| `watch <name> <id> --agent <repo>:<branch>\|none --log <path>`                                   | a step a subagent works                                                                                                                                                                         |
| `brief <name> <id> --task <file> --log <path> --tier local\|haiku\|sonnet\|opus [--why "<why>"]` | a subagent's brief: its task, its tier (local first: a tier above local says why no cheaper one can do it) and the standing rules                                                               |
| `set <name> <id> <status> ["<note>"] [--commit SHA]`                                             | pending, running, waiting, blocked, done or dropped                                                                                                                                             |
| `wait <name> <id> <on> "<why>"`                                                                  | the step waits, on something the Stop hook can test: a resource, `<plan>:<step>`, `plan:<plan>`, `person`, or `until:HH:MM` (UTC; or `until:YYYY-MM-DDTHH:MM`), which holds the step until then |
| `owns` / `release`                                                                               | what a step started and must leave clean / one kept on purpose, with why                                                                                                                        |
| `running`                                                                                        | every running step, its watch, its log's newest line: read after a restart                                                                                                                      |
| `rule <name> "<words>"` / `rules <name>` / `unrule <name> <n>`                                   | a direction, kept in the ledger and carried by every brief                                                                                                                                      |
| `then <name> <id> "<what next>"`                                                                 | what comes when the step's job ends                                                                                                                                                             |
| `order <name> "<ID,ID>" "<the console's words>" [--cap USD]`                                     | the standing order: worked as machines free, unasked                                                                                                                                            |
| `wake`                                                                                           | run in the background: returns when a watched step ends or goes quiet                                                                                                                           |
| `agent <name> <id> <agent id>` / `agent-ended <agent id>`                                        | the agent that works a step, recorded at launch / its report arrived                                                                                                                            |
| `job add <name> "<what>" [--check RE] [--url URL]` / `job rm`                                    | a standing job (a model server, a tunnel) on the State card                                                                                                                                     |

`python3 bin/plans.py export` also writes `background`, what runs right now, which the dashboard's State card shows: agents
from `agent`, background shells (a wait loop that can never end is marked stale), standing jobs and the wake. A job is live by
its `--check` (a process regex on this machine) or its `--url` (a health address that answers 2xx, for a job on another
machine reached through a tunnel). `PLANS_PS_FILE` names a fixed process list instead of `ps`, as the examples do.

Code for a step can be written by a local model: `bin/route.sh` sends a spec to it in a throwaway copy, and the spec's own
test decides (`route.py --help`). A step whose landed commit has code says how it was written: `code by: route` or
`code by: hand, because <why>`.

Work happens on branches, in worktrees, and lands as one commit:

```bash
bash The-Plan/bin/wt.sh new YourRepo index          # branch work/index in .worktrees/index/YourRepo
bash The-Plan/bin/wt.sh land YourRepo index "Search finds documents by meaning" body.txt
```

`wt.sh land` runs the repository's checks in the worktree (`.workbench/commits/<repo>/check.sh`, where there is one),
refuses a title or description that is not fit for a public repository, and squashes the branch into one commit. It never
pushes.

**The main checkout is guarded** once you turn it on per repository: `bash The-Plan/bin/wt.sh guard YourRepo` (`off` undoes
it, `status` says which). A commit made in the main checkout is then refused unless `PLANS_MAIN_COMMIT=1` marks it
sanctioned (`wt.sh land` sets it); the repository's own hooks still run, chained after the guard. Wire `bin/edit-guard.py` as a
Claude Code `PreToolUse` hook on `Edit|Write|NotebookEdit` (its docstring has the snippet) and an edit there is refused too,
pointing at a worktree; a file git ignores stays writable. In `LINKS.txt`, a line `copy <path>` marks a build output: each
worktree gets its own copy (an APFS clone where it can), so its build cannot overwrite the main checkout's.

## When the console says ...

What an agent does with each kind of instruction in the README's "Talking to the agent". The instruction's own words are
what gets recorded, never a paraphrase.

| The console says                                                                        | The agent runs                                                                                 |
| --------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| "Make a plan to ..."                                                                    | `new <name> draft "<title>" --repos "..."`, then `add` each step with `--needs` or `--waits`   |
| "Yes, go" (any clear acceptance)                                                        | `confirm <name> "<their words>"` (refused unless `plan-check.sh` passes)                       |
| "Do A, then B, then C"                                                                  | `order <name> "A,B,C" "<their words>"`                                                         |
| "Keep paid spend under $N a step"                                                       | `order <name> ... --cap N` (the order and cap are written together)                            |
| A direction: "land more aggressively", "treat my bars as trade-offs", "X is a big deal" | `rule <name> "<their words>"`, then `add` the steps it implies                                 |
| "Start X now"                                                                           | `brief`, launch the agent, `agent`, `watch`, `set X running`                                   |
| "Pause X", "drop X", "wait on X until ..."                                              | `wait <name> X <on> "<why>"`, or `set X dropped "<why>"`                                       |
| "Status?", "Is X still going?"                                                          | `running` and each step's log, never memory                                                    |
| "Do a hygiene pass"                                                                     | the owned and left-behind things the Stop hook names: stop, remove, or `release` with a reason |
| A finding worth following up (the agent's own)                                          | `add` it as a step; never leave it only in a reply                                             |

Withdraw a rule with `unrule <name> <n>` when the console withdraws it; `rules <name>` lists them with the standing order.

## Wiring the Stop hook

The plugin wires it (`/plugin install the-plan --marketplace nseidm1/The-Plan`, or `claude --plugin-dir The-Plan` for one
session): its `hooks/hooks.json` runs `bin/plugin-hook.sh stop` at every turn's end and `bin/plugin-hook.sh edit` before an Edit or
Write. Wire it by hand only where the plugin is not installed, as below; never both, or each check runs twice.

### By hand

Add a Stop hook to your project's `.claude/settings.json` (a copy is in
[../examples/claude-settings.json](../examples/claude-settings.json)):

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.workbench/turn-end.py\"", "timeout": 15 }]
      }
    ]
  }
}
```

with `.workbench/turn-end.py` (and `plans.py`, `wt.sh`, `plan-check.sh` beside it) linked to this repository's `bin/`:

```bash
for f in plans.py turn-end.py wt.sh plan-check.sh; do ln -s ../The-Plan/bin/$f .workbench/$f; done
```

or call `The-Plan/bin/turn-end.py` directly. Run `python3 .workbench/turn-end.py --stale` by hand to see what it would
hold a turn for, and `--line` for its one-line state.

## Your project's own parts

The core knows nothing of any one project. What only yours has — a remote machine steps run on, phones, a guard that stops
new work on a machine short of memory, model servers, processes worth naming at the end of a turn, a landing window — goes
in a project file, `.workbench/plan_project.py` (or `PLANS_PROJECT=<file>`), which the tools load when it is there. Without
one, those features are off. [PROJECT.md](PROJECT.md) lists every name the tools read, and
[../examples/plan_project.py](../examples/plan_project.py) is one to start from. Keep yours with your project, not here.

## Commit hygiene

Every commit title and message here is checked by `bin/public_text.py`: a plain title that says what changed, no
`WIP`/`Merge`/`Plans:` titles, no private plan or step ids, no quotes of the console, no paths on one machine, no
`Plan-step:` trailers. It is enforced by the committed hooks in `.githooks/` (turn them on once per clone):

```bash
git config core.hooksPath .githooks
```

`commit-msg` runs the message check, `pre-commit` runs `npx prettier@3.10.2 --check .`, and `wt.sh land` runs the same
message check on every landing.

## Dashboard

```bash
python3 bin/serve.py            # http://127.0.0.1:8765/ ; --host and --port change it
PLANS_DIR=examples/plans python3 bin/serve.py   # the three example plans
```

Read-only and standard library only. It reads the plans folder (`PLANS_DIR`) through `plans.py`'s own export, refreshes
every few seconds, writes nothing, and refuses any request but GET. The JSON behind it is documented in
[EXPORT.md](EXPORT.md). `bash docs/make-screenshots.sh` redraws the README's pictures from `examples/plans` with headless
Chrome.

## Tests

```bash
bash test/check.sh
```

runs the parse checks, prettier, `test/smoke_test.sh` (every plan command against a temporary plans folder),
`test/project_test.sh` (a project file extends the core, and the core stands without one) and
`test/hygiene_test.sh` (the hooks and `wt.sh land` refuse a bad message and accept a good one) and
`test/serve_test.sh` (the dashboard serves the example plans, refuses writes and binds 127.0.0.1).

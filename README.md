# The Plan

[![check](https://github.com/nseidm1/The-Plan/actions/workflows/check.yml/badge.svg)](https://github.com/nseidm1/The-Plan/actions/workflows/check.yml)

**Plan big work with an AI coding agent, then watch it get done.** You and the agent agree on a plan first; the agent works
it step by step; every running step is watched, and nothing is left running when a step ends.

![The workflow: ask, draft, iterate and review, accept, run each step watched, end clean; a Stop hook checks the plans at
every turn](docs/images/workflow.svg)

## See every plan at a glance

Each plan shows its state, how far along it is, what is running now, what comes next and the latest news.

![The dashboard: the folded State card, then two plans, each with a state, a progress bar, Now, Next and Latest](docs/images/overview.png)

## See what runs in the background

The State card on top, folded until opened, lists everything running right now: each agent at work with the plan steps it
serves and its log's newest line, each background shell (a wait that can never end is marked stale), each standing job such
as a model server, and the wake loop. A dot says running, not running, stale, or not checkable from this machine.

![The State card open: an agent, two shell tasks (one stale), two standing jobs and the wake loop](docs/images/state.png)

## Open a plan to see every step

Steps are grouped by stage, each with its status, a note, and the commit that finished it.

![One plan opened: its steps by stage, done, running, waiting, pending and dropped](docs/images/every-step.png)

## Finished plans fold away

![The fold of finished plans open: one row each with Done or Shelved, the finish date, steps done and the outcome](docs/images/finished.png)

Finished plans fold into one row each, with how they ended. A plan whose steps are all done says so and waits to be closed.

## Cap the agents, count what they cost

Set `AGENT_LANE = 6` in the project file to cap the subagent-run steps (an agent recorded with `plans.py agent`, status running) at once across all plans. The Stop hook keeps offering the next workable step on a free place only while fewer than that many agent steps run. At the cap it offers nothing more and says so once in its state line (`agent lane full (6/6): 2 workable step(s) wait for a place`); it never blocks the turn on that. `0`, or no setting, is no cap.

Record what a step cost with `plans.py spend <plan> <id> <usd> [--tokens N] [--model M]`. Each call adds one entry, so an agent, its Haiku calls and a rerun can each have one. `plans.py show` prints a step's total, and `plans.py spend <plan> --day [YYYY-MM-DD]` prints the day's total by model and the mean per done step. Setting a step done with an agent recorded and no spend entry prints a one-line warning; it is not a refusal.

## Install it in Claude Code

The Plan is a Claude Code plugin. Install it once and its hooks come with it, with no settings to wire:

```
/plugin install the-plan --marketplace nseidm1/The-Plan
```

It adds the turn-end Stop hook, the main-checkout edit guard, three skills (plans, worktrees, the local coder) and three
commands (`/plan-status`, `/plan-hygiene`, `/coder-queue`). The Stop hook is on by default: in a project with no plans folder
it makes one (`.workbench/plans/`, with a `.gitignore` of `*` in the `.workbench` it makes, so it never shows in a repository's
status), and while the plans folder is empty it says nothing. Where the plans folder holds its own `turn-end.py` (a link to a
checkout of this repository), that one runs, so the repository stays the source.

It works beside the context-reset plugin: the Stop hook never holds the turn that queued a reset, and it
holds a turn only for something new since its last hold (the same problems again end the turn with one line), so the reset
plugin's own advice, which steps aside when another Stop hook blocks, still gets through.

## Try it

```bash
git clone https://github.com/nseidm1/The-Plan.git && cd The-Plan
PLANS_DIR=examples/plans PLANS_PS_FILE=examples/ps.txt python3 bin/serve.py    # open http://127.0.0.1:8765/
```

Python 3 and Bash only: nothing to install, no build step.

## Talking to the agent

You steer in plain words; the agent keeps the plan's ledger in step with what you say. A few phrasings that work well:

**Start and shape a plan**

- _"Make a plan to ship offline sync"_: the agent drafts the goal, what exists, the rules, and stages of steps, each with
  how it is checked. Nothing runs yet.
- _"Split stage 2"_, _"drop the export step"_, _"add a step to measure battery first"_: the draft changes; ask to see it
  again whenever you like.
- _"Yes, go"_ (or any clear acceptance, in your own words): the plan is confirmed with your words recorded, and work
  starts.

**Set the order and the limits**

- _"Do A first, then B, then C"_: this becomes the **standing order**. When a machine frees, the next step of it that can
  run there starts without asking, and the agent tells you it started.
- _"Keep paid spend under $75 a step"_: a cap; past it the agent asks first.
- _"Land and enable changes more aggressively"_ or _"ask me before anything lands"_: how much the agent may land on its
  own. Pushing is always yours.
- _"Treat my bars as trade-offs, not gates"_: speed, quality and cost targets are weighed against each other instead of
  each one blocking.

**Check in**

- _"Status?"_: what runs on which machine, how far each step is, what finished and what it found.
- _"What's next?"_ or _"why is the box idle?"_: what the plan would start next and what holds it.
- _"Is X still going?"_: the agent reads the step's log and process, not its memory.
- _"What's running?"_: the State card, or the agent reads the same list: every agent, shell, standing job and the wake.

**Change course**

- _"Start X now"_ or _"start X and Y too"_: run steps now, on whatever is free.
- _"Pause X"_, _"drop X"_, _"wait on X until the box is free"_: the step's status changes, with your reason.
- _"X is a big deal"_ or _"we'll trade speed for quality here"_: a direction. The agent records it as a standing rule and
  turns it into steps.
- _"Do a hygiene pass"_: what started and was never cleaned up, and the disk it holds, is found and freed or explained.

**What the agent brings back to you**

- A finding with a follow-up becomes a plan step, so a recommendation is never lost in a reply.
- A question you need to answer is asked once, with a recommended option, and the step waits on you.
- Every step ends clean: what it started is stopped, or kept with a stated reason.

## For AI agents setting it up

Point your agent at these:

- [docs/GUIDE.md](docs/GUIDE.md): install, the commands, wiring the Stop hook into Claude Code, worktrees and landing,
  commit hygiene, tests
- [docs/PLAN.md](docs/PLAN.md) and [docs/PLAN-TEMPLATE.md](docs/PLAN-TEMPLATE.md): how a plan is drafted, discussed,
  accepted and run
- [docs/PROJECT.md](docs/PROJECT.md): adding your project's own machines and rules through a project file
- [docs/EXPORT.md](docs/EXPORT.md): the plans JSON, for building your own dashboard

## License

MIT. See [LICENSE](LICENSE).

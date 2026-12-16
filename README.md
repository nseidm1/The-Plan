# The Plan

[![check](https://github.com/nseidm1/The-Plan/actions/workflows/check.yml/badge.svg)](https://github.com/nseidm1/The-Plan/actions/workflows/check.yml)

**Plan big work with an AI coding agent, then watch it get done.** You and the agent agree on a plan first; the agent works
it step by step; every running step is watched, and nothing is left running when a step ends.

![The workflow: ask, draft, iterate and review, accept, run each step watched, end clean; a Stop hook checks the plans at
every turn](docs/images/workflow.svg)

## See every plan at a glance

Each plan shows its state, how far along it is, what is running now, what comes next and the latest news.

![The dashboard: two plans, each with a state, a progress bar, Now, Next and Latest](docs/images/overview.png)

## Open a plan to see every step

Steps are grouped by stage, each with its status, a note, and the commit that finished it.

![One plan opened: its steps by stage, done, running, waiting, pending and dropped](docs/images/every-step.png)

## Finished plans fold away

![The fold of finished plans open: one row each with Done or Shelved, the finish date, steps done and the outcome](docs/images/finished.png)

Finished plans fold into one row each, with how they ended. A plan whose steps are all done says so and waits to be closed.

## Try it

```bash
git clone https://github.com/nseidm1/The-Plan.git && cd The-Plan
PLANS_DIR=examples/plans python3 bin/serve.py    # open http://127.0.0.1:8765/
```

Python 3 and Bash only: nothing to install, no build step.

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

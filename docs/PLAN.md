# The Plan workflow (the agent's standing way of working)

There is always a Plan, discussed until the person directing the work (the console) confirms it is ready; its steps are
broken into stages, a loop executes them end to end, and hygiene is part of every plan.

Every piece of work bigger than a handful of edits goes through four phases, in order. A phase is never skipped, and the loop
never starts on a plan the person has not confirmed.

## 1. Draft

Copy `.workbench/PLAN-TEMPLATE.md` to `.workbench/PLAN-<name>.md` and fill every section:

- **Goal**: what the person will have when it is done, in their words where they gave them.
- **What already exists (do not rebuild)**: read the code first; name the files.
- **Rules every piece keeps**: the product's own rules (motion, heat, accessibility, ...), with where each came from.
- **Stages**: the work broken into stages, each into items. Every item has _Done when_ (what a person would see or a test
  would prove) and _Checked by_ (the analyzer, the suite, a scene golden, the device, a measured number).
- **Tracks**: work that runs beside the items (a long training run, a migration), each with its own _Done when_ and what one
  iteration does for it.
- **Hygiene**: the standing section below, copied whole, plus anything this plan adds.
- **Status**: empty at first; one entry per landed item or track step.

## 2. Discuss until the person confirms

Show the plan in a few lines and ask what should change. Revise until the person says it is ready. Then confirm it with

    python3 .workbench/plans.py confirm <name> "<the person's words>" [--known-changed "<paths>"] [--known-untracked "<paths>"]

which writes, at the top of the plan, `Confirmed: <date> "<the person's words>"` and runs `plan-check.sh`.

**A confirmed plan is ready for the loop, always (the person, 2026-12-13: "a created plan should assuredly be ready for the
loop").** `plans.py new <name> --repos "<repo ...>"` makes a draft that already names its repositories; `confirm` refuses, and
undoes itself, while `plan-check.sh` finds anything to put right, and prints it; `plans.py state <name> confirmed|running` refuses
the same way, and refuses a draft outright. A plan whose work is in no repository (videos, research) says `--repos none`: only its
`Confirmed:` line is then asked for. So no plan reads confirmed or running that the loop would refuse at its first step.
What the person keeps as it is in a main checkout (a patch they hold, a file someone else is working on) goes on the plan's
`Known changed:` / `Known untracked:` lines, through `confirm`'s options, with the person's say-so: never cleaned up to pass.
(Found on a plan written and set running by hand: it had no Repos line and its repository's main checkout was not clean, so
the loop could not have started on it.)

`plan-check.sh` refuses a plan with no `Confirmed:` line, and so the loop does too.

## 3. Execute: one loop, end to end

The loop prompt has a fixed shape (fill in the plan's name, repository and stop condition):

    /loop Execute .workbench/PLAN-<name>.md end to end for <repo>: run bash .workbench/plan-check.sh <name> first;
    check each track and take one step of it; then build the next unbuilt item in plan order (one item per iteration) on its
    own branch in its own worktree (bash .workbench/wt.sh new <repo> <name>-<n>-<slug>), test it (the item's Checked by),
    check it on the device where it has one, commit on the branch, land it with bash .workbench/wt.sh land (never push),
    update the plan's Status and the handoff, run plan-check.sh again, and stop the loop when every item and track is done.

- One item per iteration. An iteration that cannot land its item says why in Status and the handoff, and the next one picks
  it up.
- **What the person asks mid-loop is folded into the plan**, never run as a side path: a new item or track, or a change to a
  rule, written into the plan first (with their words), then worked in plan order. A question gets answered; a correction is
  applied and recorded.
- Long commands run in the background; the loop waits on their result file, never on a foreground sleep.

## 4. End

When every item and track meets its _Done when_: stop the loop (ScheduleWakeup stop), send a one-line push notification, and
report what was built, what was measured, and what is still unmeasured. The plan's Status says the same.

## Hygiene (copied into every plan)

- **Every change is made in its own worktree from the first edit** (`bash .workbench/wt.sh new <repo> <name>`). Nothing is
  drafted in the scratchpad or in the main checkout, then moved: found 2026-12-09, a file written into the main checkout by
  mistake and another drafted in the scratchpad.
- **The main checkout only ever receives merges** (`wt.sh land`: the checks in the worktree, then a --no-ff merge; a merge
  that conflicts is undone). The agent commits; it never pushes.
- **The scratchpad holds logs, screenshots and probes only**, never a piece of the product.
- **A process is stopped by its exact id or task id, never by name**: found 2026-12-09, a `pkill -f "flutter test"` that
  could have stopped another session's run.
- **Files the person may be using** (their phone's text box, their own folders) are left as they were found: what a check
  types or changes, it takes back.
- **A shared device is held before it is used**: a plan takes a phone's or a machine's hold before it installs on or drives
  it, waits while other work holds it, and lets go when done, so plan work and the project's own long runs go side by side.
  The project says how a hold is taken (its project file: docs/PROJECT.md).
- **plan-check.sh at the start and end of every iteration**, and the loop stops on a refusal: the main checkout of each
  repository named is clean (nothing modified, nothing untracked beyond its known list), no worktree is left over that no
  item names, the plan is confirmed, and the handoff is newer than the last landing.
- **The handoff is rewritten each iteration** (the exact next step first), and the plan's Status gets one entry per landed
  item or track step: what was built, its commit, what was checked and how, and what was not.

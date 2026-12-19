---
name: coder
description: Use when a step's code can be said in a spec - one or two files and the test that decides - and the project has a local coding model (a step that needs "coder", or the person asks to use local or free compute). The local model writes it at no cost; you write the spec, read the patch and land it.
---

# The coder: free local code

The local coding model behind `The-Plan/bin/route.sh` takes a spec and a check, works in a throwaway copy of the repository,
and returns a patch only when the check passes. It costs nothing; your spec and your review are the cost, so give it work a
spec can say exactly.

1. Write `<plans folder>/scratch/coder/<STEP>/spec.txt`: the files to create or edit (and that no other file changes), the
   exact names and signatures, each test case, how to run the test, and "When done, say in two lines what you changed". Put
   the repository's name in `repo` and the check command in `check` beside it.
2. Run the queue in the background: `bash The-Plan/bin/coder-queue.sh` (one route at a time; `coder-queue.sh list` shows each
   verdict). Watch the step on `<STEP>/route.log` and set it running.
3. When it passes: read `<STEP>/result.json/patch.diff`, apply it in a worktree, prove it red/green yourself (undo only the
   behaviour and see the new test fail), land with wt.sh, and set the step done with `code by: route`.

Sizes seen: a small Python check, 2 minutes; a Dart change with its widget tests, 30-40 minutes. A Flutter task needs the warm
copy route.py makes. Split bigger work into several specs, each landing before the next.

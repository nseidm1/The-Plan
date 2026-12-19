---
description: What every plan is doing now - running steps, their logs, what runs in the background, what waits on you
---

Run `python3 .workbench/plans.py` and `python3 .workbench/plans.py running`, and read `.workbench/plans.json`'s `background`.
Then say, in a few short lines: what runs where (each running step, its machine, its log's newest line and how old it is), what
finished since the last status, what waits on the person (name each step id), and what is next. Read logs, not memory.

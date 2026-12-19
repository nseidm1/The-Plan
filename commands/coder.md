---
description: The local coder's queue - what waits, runs and passed - and start it if work waits
---

Run `bash The-Plan/bin/coder-queue.sh list` and show each entry with its verdict. If any waits and none runs, start the queue
in the background (`bash The-Plan/bin/coder-queue.sh`). For each passed entry not yet landed, say so and offer to review and
land it.

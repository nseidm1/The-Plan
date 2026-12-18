#!/bin/bash
# route.sh: Mac-local omp + Qwen4 under config B for one checkable task; exit 0 pass, 1 fail (fall back to Claude), 2 not run.
# Usage and contract: see route.py's docstring (same folder). The old command .workbench/scratch/loca/route.sh runs this.
exec python3 "$(cd "$(dirname "$0")" && pwd)/route.py" "$@"

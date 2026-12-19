#!/usr/bin/env python3
"""projectfile.py - THE PROJECT FILE: what one project adds to the plan core, kept with the project, never here.

The core (plans.py, turn-end.py, wt.sh) knows plans, steps, watches, worktrees and commit hygiene. What only one project has
(a remote machine its steps run on, phones, a memory guard for the local machine, model servers, its own processes worth
naming at a turn's end, a landing window) lives in a Python file the core loads when it is there:

  PLANS_PROJECT=<file>          that file; PLANS_PROJECT=none for no project file at all
  otherwise                     <plans folder>/plan_project.py, where it exists

With no project file every such feature is off and the core works alone. docs/PROJECT.md lists every name the core reads,
and examples/plan_project.py is a small one to start from.

wt.sh asks through this file's command line (bash cannot import Python):
  python3 projectfile.py land-window <repo>                 the repository's landing-window program, or nothing
  python3 projectfile.py land-notes <repo> <branch> <base>  lines to say before a landing (the changed paths on stdin)
"""
import importlib.util, os, sys

_cache = {}


def path(wb):
    """the project file's path ('' for none named)"""
    p = os.environ.get('PLANS_PROJECT')
    if p is not None: return '' if p in ('', 'none') else os.path.abspath(p)
    return os.path.join(wb, 'plan_project.py')


def load(wb):
    """the project module, or None when there is no project file"""
    p = path(wb)
    if not p or not os.path.isfile(p): return None
    if p in _cache: return _cache[p]
    # (COMPILED FROM ITS SOURCE EVERY TIME, never a __pycache__ copy: the cache is trusted by the file's mtime in whole seconds and
    #  its size, so a project file rewritten within the same second at the same size ran the old one; CI caught it, CAPACITY 1 read
    #  after it was set to 2, where a Mac with PYTHONDONTWRITEBYTECODE never wrote a cache to go stale)
    spec = importlib.util.spec_from_file_location('plan_project', p)
    m = importlib.util.module_from_spec(spec)
    sys.modules['plan_project'] = m
    with open(p, encoding='utf-8') as fh: src = fh.read()
    exec(compile(src, p, 'exec'), m.__dict__)
    _cache[p] = m
    return m


def get(m, name, default=None):
    return getattr(m, name, default) if m is not None else default


def _wb():
    here = os.path.dirname(os.path.realpath(__file__))
    return os.path.abspath(os.environ.get('PLANS_DIR') or os.path.join(os.path.dirname(os.path.dirname(here)), '.workbench'))


def main(a):
    wb = _wb(); m = load(wb)
    if len(a) == 2 and a[0] == 'land-window':
        w = (get(m, 'LAND_WINDOW') or {}).get(a[1])
        if w: print(w if os.path.isabs(w) else os.path.join(os.path.dirname(wb), w))
        return 0
    if len(a) == 4 and a[0] == 'land-notes':
        fn = get(m, 'land_notes')
        if fn:
            for x in fn(a[1], a[2], a[3], [l.strip() for l in sys.stdin if l.strip()]): print(x)
        return 0
    print(__doc__.split('wt.sh asks')[1].split('\n', 1)[1], file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

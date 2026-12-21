#!/usr/bin/env python3
"""ownglob_test.py - A STEP OWNS BY PATTERN (2026-12-20): <what> may hold * and ? (fnmatch), so one owns cb-* or halo:friends-*-ks10*
covers every name a pass or agent creates by itself. Checks owns_match() in plans.py, the owns command (a pattern naming only wildcards
is refused, a pid never takes a wildcard), owned_live() for a worktree pattern, and turn-end's leftover check, against a temporary
plans folder only. Prints 'ok <label>' / 'FAIL <label>' per check; exit 1 on any failure."""
import importlib.util, json, os, subprocess, sys, tempfile, time

T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tmp = tempfile.mkdtemp()
os.environ['PLANS_DIR'] = os.path.join(tmp, 'root', '.workbench')
os.makedirs(os.path.join(os.environ['PLANS_DIR'], 'plans'))
sys.path.insert(0, os.path.join(T, 'bin'))
import plans as P  # noqa: E402  (reads PLANS_DIR at import)

fail = n = 0


def check(label, ok, got=''):
    global fail, n
    n += 1
    if ok: print('ok  ', label)
    else: fail += 1; print('FAIL', label, '-', str(got)[:300])


# 1-5: owns_match()
check('owns_match: an exact ref hits its own name', P.owns_match(['worktree:cb-one'], 'worktree', 'cb-one') is True)
check('owns_match: an exact ref misses another name', P.owns_match(['worktree:cb-one'], 'worktree', 'cb-two') is False)
pat = ['worktree:cb-*']
check('owns_match: worktree:cb-* matches cb-haiku-codetwin and not cc9-base',
      P.owns_match(pat, 'worktree', 'cb-haiku-codetwin') is True and P.owns_match(pat, 'worktree', 'cc9-base') is False)
check('owns_match: halo:friends-*-ks10* matches friends-ho-ks10px30-498fb9e829-p3',
      P.owns_match(['halo:friends-*-ks10*'], 'halo', 'friends-ho-ks10px30-498fb9e829-p3') is True)
check('owns_match: a ref of another kind never matches', P.owns_match(['halo:cb-*', 'path:cb-one'], 'worktree', 'cb-one') is False)

# the owns command, as a subprocess against the temporary folder
LEDGER = os.path.join(P.LEDGERS, 'demo.json')
json.dump({'plan': 'demo', 'num': 7, 'state': 'running', 'steps': [
    {'id': 'A1', 'step': 'a pass that starts Halo jobs and worktrees', 'status': 'running', 'needs': ['mac']}]}, open(LEDGER, 'w'))


def owns(*refs):
    r = subprocess.run([sys.executable, os.path.join(T, 'bin', 'plans.py'), 'owns', 'demo', 'A1', *refs],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL, env=dict(os.environ))
    return r.returncode, (r.stdout + r.stderr).strip()


def owned_refs():
    return json.load(open(LEDGER))['steps'][0].get('owns') or []


code, out = owns('worktree:*')
check('owns refuses worktree:* (wildcards only)', code != 0 and 'must name something besides wildcards' in out and owned_refs() == [], out)
code, out = owns('pid:12*')
check('owns refuses pid:12* (a pid never takes a wildcard)', code != 0 and owned_refs() == [], out)
code, out = owns('worktree:cb-*')
check('owns accepts worktree:cb-* and records it', code == 0 and owned_refs() == ['worktree:cb-*'], out + ' ' + str(owned_refs()))

# owned_live(): a worktree pattern is live while a folder in .worktrees matches it
root = os.path.join(tmp, 'root')
os.makedirs(os.path.join(root, '.worktrees', 'cb-one'))
check('owned_live: worktree:cb-* is live while a cb- folder exists', P.owned_live('worktree:cb-*') is True and P.owned_live('worktree:zz-*') is False)

# turn-end's leftover check: a worktree owned by a pattern is not reported, one no pattern owns is
os.makedirs(os.path.join(root, '.worktrees', 'zz-two', 'Repo', '.git'))
os.makedirs(os.path.join(root, '.worktrees', 'cb-one', 'Repo', '.git'))
spec = importlib.util.spec_from_file_location('turn_end', os.path.join(T, 'bin', 'turn-end.py'))
TE = importlib.util.module_from_spec(spec); sys.modules['turn_end'] = TE; spec.loader.exec_module(TE)
json.dump({'plan': 'demo', 'num': 7, 'state': 'running', 'steps': [
    {'id': 'A1', 'step': 'a pass that starts worktrees', 'status': 'running', 'owns': ['worktree:cb-*'], 'needs': ['mac']}]}, open(LEDGER, 'w'))
probs = TE.leftover_problems()
named = ' '.join(probs)
check('turn-end: a pattern-owned worktree is not reported, an unowned one is',
      'zz-two' in named and 'cb-one' not in named, named[:300])

print(f'{n} checks, {fail} failed')
sys.exit(1 if fail else 0)

#!/usr/bin/env python3
"""lander_test.py - bin/lander.py writes a lander brief: for each step its brief, worktree and log, and the checklist."""
import json, os, subprocess, sys, tempfile

BIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'bin', 'lander.py')
T = tempfile.mkdtemp()
WB = os.path.join(T, 'Public', '.workbench'); os.makedirs(WB)
steps = [{'id': 'ALPHA', 'step': 'do alpha', 'status': 'done', 'note': 'code by: route',
          'brief': os.path.join(WB, 'scratch', 'briefs', 'demo-ALPHA.md'),
          'log': '.workbench/scratch/alpha/alpha.log', 'agent': {'repo': '/x/Public/Proj', 'branch': 'work/alpha'}},
         {'id': 'BETA', 'step': 'do beta', 'status': 'done'}]
json.dump({'plans': [{'plan': 'demo', 'num': 7, 'steps': steps}]}, open(os.path.join(WB, 'plans.json'), 'w'))
env = dict(os.environ, PLANS_DIR=WB)
fails = 0


def check(what, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + what)
    if not ok: fails += 1


r = subprocess.run([sys.executable, BIN, 'demo', 'ALPHA', 'BETA'], capture_output=True, text=True, env=env)
o = r.stdout
check('it runs and exits 0', r.returncode == 0)
check('each step names its brief, worktree and log', os.path.join(WB, 'scratch', 'briefs', 'demo-ALPHA.md') in o
      and os.path.join(T, 'Public', '.worktrees', 'alpha', 'Proj') in o and os.path.join(T, 'Public', '.workbench', 'scratch', 'alpha', 'alpha.log') in o)
check('a step with no recorded agent falls back to the briefs folder and a worktree named for it', 'demo-BETA.md' in o and '.worktrees/beta/' in o)
for words in ('READ THE DIFF AGAINST THE STEP', 'RERUN EVERY RED/GREEN', 'FORMAT AND ANALYZE', 'WRITE A PUBLIC TITLE AND BODY',
              'NO plan or step ids', 'the user', 'KEEPING BOTH SIDES', 'land --batch', 'plans.py set', '--commit', 'ESCALATE'):
    check('the checklist says: ' + words, words in o)
out = os.path.join(T, 'brief.txt')
r2 = subprocess.run([sys.executable, BIN, 'demo', 'ALPHA', '--out', out], capture_output=True, text=True, env=env)
check('--out writes the brief to the file', r2.returncode == 0 and 'STEP ALPHA' in open(out).read() and 'STEP BETA' not in open(out).read())
r3 = subprocess.run([sys.executable, BIN, 'demo', 'NOPE'], capture_output=True, text=True, env=env)
check('an unknown step is refused', r3.returncode != 0 and 'NOPE' in r3.stderr)
print('all passed' if not fails else f'{fails} failed')
sys.exit(1 if fails else 0)

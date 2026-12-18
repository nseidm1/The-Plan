#!/usr/bin/env python3
"""state_test.py - THE STATE CARD'S DATA (plans.py background() and export's 'background'): every agent with its steps, a watched
process, a standing job and the wake loop, against a temporary plans folder and a fake process list. Exit 1 on any failure."""
import json, os, subprocess, sys, tempfile, time

T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tmp = tempfile.mkdtemp()
os.environ['PLANS_DIR'] = os.path.join(tmp, '.workbench')
os.makedirs(os.path.join(os.environ['PLANS_DIR'], 'plans'))
sys.path.insert(0, os.path.join(T, 'bin'))
import plans as P  # noqa: E402  (reads PLANS_DIR at import)

fail = n = 0


def check(label, ok, got=''):
    global fail, n
    n += 1
    if ok: print('ok  ', label)
    else: fail += 1; print('FAIL', label, '-', str(got)[:300])


now = time.time()
log = os.path.join(tmp, 'a.log'); open(log, 'w').write('first line\n\n2026 step two is going\n')
L = {'plan': 'demo', 'num': 7, 'state': 'running', 'steps': [
    {'id': 'A1', 'step': 'measure the thing', 'status': 'running', 'agent_id': 'agentone1', 'agent_at': now - 600, 'log': log, 'needs': ['mac']},
    {'id': 'A2', 'step': 'then fix it', 'status': 'pending', 'agent_id': 'agentone1', 'agent_at': now - 300},
    {'id': 'B1', 'step': 'done long ago', 'status': 'done', 'agent_id': 'oldagent', 'agent_at': now - 3 * 86400},
    {'id': 'C1', 'step': 'ended agent', 'status': 'running', 'agent_id': 'endedone', 'agent_at': now - 60, 'agent_ended': now - 30},
    {'id': 'W1', 'step': 'a long training run', 'status': 'running', 'watch': r'train\.py --run', 'at': now - 100},
    {'id': 'W2', 'step': 'a dead watch', 'status': 'running', 'watch': r'nothing-like-this', 'at': now - 100},
]}
json.dump(L, open(os.path.join(P.LEDGERS, 'demo.json'), 'w'))
json.dump({'plan': 'old', 'state': 'done', 'steps': [{'id': 'Z', 'step': 'z', 'status': 'running', 'agent_id': 'zzzzzzzz'}]},
          open(os.path.join(P.LEDGERS, 'old.json'), 'w'))
json.dump([{'name': 'coder', 'what': 'the local coding model', 'check': r'ssh .*8980', 'machine': 'halo', 'plan': 'demo', 'step': 'A1'},
           {'name': 'remote', 'what': 'a job not checkable here'}], open(P.JOBS, 'w'))
ps = 'python3 train.py --run x\nssh -fN -L 127.0.0.1:8980:127.0.0.1:8987 host\npython3 .workbench/plans.py wake --max 50\n'

rows = P.background(ps=ps, now=now)
by = {r['id']: r for r in rows}
a = by.get('agentone1')
check('an agent is one row with both its steps', a and [s['id'] for s in a['steps']] == ['A1', 'A2'], a)
check('its purpose names its open steps', a and 'measure the thing' in a['what'] and 'then fix it' in a['what'], a)
check('its log newest non-empty line', a and a.get('last') == '2026 step two is going', a)
check('its since is the earliest launch', a and abs(a['since'] - (now - 600)) < 1, a)
check('its machine from needs', a and a['machine'] == 'mac', a)
check('an agent whose log moved this hour reads live', a and a['live'] is True, a)
check('an agent-ended step is not listed', 'endedone' not in by, list(by))
check('a lost agent, all done days ago, is not listed', 'oldagent' not in by, list(by))
check('a done plan contributes nothing', 'zzzzzzzz' not in by, list(by))
check('a watched process, live', by.get('demo:W1', {}).get('live') is True, by.get('demo:W1'))
check('a dead watch reads not live', by.get('demo:W2', {}).get('live') is False, by.get('demo:W2'))
check('a job with a check, live, tied to its step', by.get('coder', {}).get('live') is True and by['coder']['steps'][0]['id'] == 'A1', by.get('coder'))
check('a job with no check is unknown', 'remote' in by and by['remote']['live'] is None, by.get('remote'))
check('the wake loop is listed', by.get('wake', {}).get('kind') == 'wake', list(by))
check('agents first, wake last', rows[0]['kind'] == 'agent' and rows[-1]['kind'] == 'wake', [r['kind'] for r in rows])
check('no wake row without a wake process', all(r['kind'] != 'wake' for r in P.background(ps='', now=now)))

P.export()
D = json.load(open(P.OUT))
check('export carries background', isinstance(D.get('background'), list) and any(r['id'] == 'agentone1' for r in D['background']), D.get('background'))

run = lambda *a: subprocess.run([sys.executable, os.path.join(T, 'bin', 'plans.py'), *a], capture_output=True, text=True)
r = run('job', 'add', 'tunnel', 'the Mac tunnel to the coding model', '--check', '8980:127', '--machine', 'mac')
check('job add', r.returncode == 0, r.stdout + r.stderr)
check('job add rejects a bad option', run('job', 'add', 'x', 'y', '--colour', 'red').returncode != 0)
check('job add rejects a bad regex', run('job', 'add', 'x', 'y', '--check', '(').returncode != 0)
check('job lists it', 'tunnel: the Mac tunnel' in run('job').stdout)
check('job add replaces by name', run('job', 'add', 'tunnel', 'renamed').returncode == 0 and run('job').stdout.count('tunnel:') == 1)
check('job rm', run('job', 'rm', 'tunnel').returncode == 0 and 'tunnel:' not in run('job').stdout)

print(f'{n - fail} of {n} passed' if not fail else f'{fail} of {n} FAILED')
sys.exit(1 if fail else 0)

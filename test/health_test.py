#!/usr/bin/env python3
"""health_test.py - plans.py HEALTH: a step that needs a resource whose health check fails is refused when set running (with the
check's own words), `health` shows every check and exits 1 while any fails, and a project with no HEALTH says so and exits 0.
Temporary plans folder, plan_project.py with HEALTH on 'box'.
python3 test/health_test.py (exit 0: all pass)"""
import os, subprocess, sys, tempfile

T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = 0
def check(what, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + what); fails += 0 if ok else 1

tmp = tempfile.mkdtemp(prefix='health-test-')
wb = os.path.join(tmp, 'root', '.workbench'); os.makedirs(wb)
open(os.path.join(wb, 'plan_project.py'), 'w').write(
    "RESOURCES = ('box', 'person')\n"
    f"HEALTH = {{'box': 'test -e {tmp}/box-ok || {{ echo \"box is signed out\"; exit 3; }}'}}\n")

def P(*args, env=wb):
    return subprocess.run([sys.executable, os.path.join(T, 'bin', 'plans.py')] + list(args),
                          env=dict(os.environ, PLANS_DIR=env), capture_output=True, text=True, timeout=60)

r = P('new', 'demo', 'draft', 'Demo', '--repos', 'Demo')
check('the plan is made', r.returncode == 0)
r = P('add', 'demo', 'S1', 'step that needs box', '--needs', 'box')
check('the box step is added', r.returncode == 0)
r = P('add', 'demo', 'S2', 'step that needs person', '--needs', 'person')
check('the person step is added', r.returncode == 0)
task = os.path.join(tmp, 'task.md'); open(task, 'w').write('Do it.\n')
r = P('brief', 'demo', 'S1', '--task', task, '--log', os.path.join(tmp, 's1.log'), '--tier', 'local', '--machine', 'none')
check('S1 is briefed', r.returncode == 0)
r = P('watch', 'demo', 'S1', '--agent', 'none', '--log', os.path.join(tmp, 's1.log'))
check('S1 is watched with a log', r.returncode == 0)
r = P('agent', 'demo', 'S1', 'agent-0001')
check('S1 has its agent recorded', r.returncode == 0)
open(os.path.join(tmp, 's1.log'), 'w').write('started\n')

r = P('set', 'demo', 'S1', 'running')
check('(a) set running with box signed out: refused, says the check\'s words',
      r.returncode != 0 and 'box is signed out' in r.stdout + r.stderr)

r = P('health')
check('(b) health with box signed out: exit 1, "box: box is signed out"',
      r.returncode == 1 and 'box: box is signed out' in r.stdout)

open(os.path.join(tmp, 'box-ok'), 'w').write('')
r = P('health')
check('(c) health with box ok: exit 0, "box: ok"', r.returncode == 0 and 'box: ok' in r.stdout)

r = P('set', 'demo', 'S1', 'running')
check('(d) set running with box ok: succeeds', r.returncode == 0)

r = P('brief', 'demo', 'S2', '--task', task, '--log', os.path.join(tmp, 's2.log'), '--tier', 'local', '--machine', 'none')
r = P('watch', 'demo', 'S2', '--agent', 'none', '--log', os.path.join(tmp, 's2.log'))
r = P('agent', 'demo', 'S2', 'agent-0002')
open(os.path.join(tmp, 's2.log'), 'w').write('started\n')
os.remove(os.path.join(tmp, 'box-ok'))
r = P('set', 'demo', 'S2', 'running')
check('(e) a step that needs only person is not refused for a health reason', r.returncode == 0)

wb2 = os.path.join(tmp, 'root2', '.workbench'); os.makedirs(wb2)
open(os.path.join(wb2, 'plan_project.py'), 'w').write("RESOURCES = ('person',)\n")
r = P('health', env=wb2)
check('(f) no HEALTH in the project file: exit 0, says so',
      r.returncode == 0 and 'no health checks in the project file' in r.stdout)

sys.exit(1 if fails else 0)
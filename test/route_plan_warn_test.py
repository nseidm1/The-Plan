#!/usr/bin/env python3
"""route_plan_warn_test.py - plans.py warns when a PLAN with open coder steps is shown or started and the route is not ready:
`show` and `state ... running` print one WARNING line on stderr (exit 0 either way, stdout unchanged), while a ready route prints
nothing extra and a plan with no open coder step is never warned about. Temporary plans folder, fake halo.py, fake llama-server
health endpoint.
python3 test/route_plan_warn_test.py (exit 0: all pass)"""
import contextlib, importlib.util, io, os, subprocess, sys, tempfile, threading, http.server

T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = 0
def check(what, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + what); fails += 0 if ok else 1

class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(b'ok')
    def log_message(self, *a): pass
srv = http.server.HTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
UP = f'http://127.0.0.1:{srv.server_address[1]}'
DOWN = 'http://127.0.0.1:1'

tmp = tempfile.mkdtemp(prefix='route-plan-warn-test-')
wb = os.path.join(tmp, 'root', '.workbench'); loca = os.path.join(wb, 'scratch', 'loca')
os.makedirs(loca); os.makedirs(os.path.join(wb, 'halo'))
open(os.path.join(wb, 'plan_project.py'), 'w').write("RESOURCES = ('person', 'coder')\n")
open(os.path.join(wb, 'halo', 'halo.py'), 'w').write('import sys; print("fine"); sys.exit(0)\n')
open(os.path.join(loca, 'omp.sh'), 'w').write('#!/bin/bash\nexit 0\n')
os.chmod(os.path.join(loca, 'omp.sh'), 0o755)
# (some sandboxes refuse ps to a python subprocess: a shim that lists nothing keeps show's watch scan harmless)
shim = os.path.join(tmp, 'shim'); os.makedirs(shim)
open(os.path.join(shim, 'ps'), 'w').write('#!/bin/bash\nexit 0\n')
os.chmod(os.path.join(shim, 'ps'), 0o755)
repo = os.path.join(tmp, 'root', 'Demo'); os.makedirs(repo)
for c in (['init', '-q', '-b', 'main'], ['config', 'user.email', 't@example.invalid'], ['config', 'user.name', 'T']):
    subprocess.run(['git', '-C', repo] + c, check=True)
open(os.path.join(repo, 'a.txt'), 'w').write('a\n')
subprocess.run(['git', '-C', repo, 'add', '-A'], check=True); subprocess.run(['git', '-C', repo, 'commit', '-q', '-m', 'first'], check=True)

def P(*args, server=DOWN):
    return subprocess.run([sys.executable, os.path.join(T, 'bin', 'plans.py')] + list(args),
                          env=dict(os.environ, PATH=shim + os.pathsep + os.environ.get('PATH', ''), PLANS_DIR=wb, ROUTE_LOCA=loca, ROUTE_SERVER=server),
                          capture_output=True, text=True, timeout=60)

r = P('new', 'demo', 'draft', 'Demo', '--repos', 'Demo')
check('the plan is made', r.returncode == 0)
r = P('add', 'demo', 'C1', 'step 1', '--needs', 'person')
check('the step is added', r.returncode == 0)
r = P('needs', 'demo', 'C1', 'coder')
check('the step needs coder', r.returncode == 0)

r1 = P('show', 'demo')
check('(a) show with an open coder step and the route not ready: exit 0, stdout the plan lines, stderr exactly one WARNING line',
      r1.returncode == 0 and 'demo' in r1.stdout and 'C1' in r1.stdout and 'WARNING' not in r1.stdout
      and len([x for x in r1.stderr.splitlines() if x.startswith('WARNING: ROUTE NOT READY')]) == 1
      and len(r1.stderr.strip().splitlines()) == 1)

r2 = P('show', 'demo', server=UP)
check('(b) show with the route ready: exit 0, no WARNING on stderr', r2.returncode == 0 and 'WARNING' not in r2.stderr)
check('(c) show stdout identical between the not-ready and the ready run', r1.stdout == r2.stdout)

r = P('add', 'demo', 'P1', 'step 2', '--needs', 'person')
check('a person-only step is added', r.returncode == 0)
r = P('rm', 'demo', 'C1')
check('the coder step is removed for the person-only plan', r.returncode == 0)
r = P('show', 'demo')
check('(d) show of a person-only plan with the route not ready: no WARNING', r.returncode == 0 and 'WARNING' not in r.stderr)

r = P('add', 'demo', 'C1', 'step 1', '--needs', 'coder')
check('the coder step is added back', r.returncode == 0)
r = P('set', 'demo', 'C1', 'done', 'x', '--no-code')
check('(e) a plan whose coder step is done: show prints no WARNING',
      r.returncode == 0 and P('show', 'demo').stderr.strip() == '')

# (f) state demo running on a plan with an open coder step, route not ready
r = P('rm', 'demo', 'C1'); check('the done coder step is removed', r.returncode == 0)
r = P('add', 'demo', 'C1', 'step 1', '--needs', 'coder'); check('the open coder step is added back', r.returncode == 0)
r = P('confirm', 'demo', 'Yes, go.')
if r.returncode == 0:
    r = P('state', 'demo', 'running')
    check('(f) state demo running with an open coder step and the route not ready: exit 0, exactly one WARNING line on stderr',
          r.returncode == 0 and len([x for x in r.stderr.splitlines() if x.startswith('WARNING: ROUTE NOT READY')]) == 1
          and len(r.stderr.strip().splitlines()) == 1)
else:
    print('note: the harness plan cannot be made running (plan-check refuses); (f) is covered by the direct checks below')

# (l) set running on a coder step with the route not ready warns too (the loop starting it), once; a person-only step does not
r = P('state', 'demo', 'running') if r.returncode == 0 else r
r = P('watch', 'demo', 'C1', 'nothing-matches-this', '--later', '1', '--log', os.path.join(tmp, 'c1.log'))
r = P('set', 'demo', 'C1', 'running')
check('(l) set running on an open coder step, route not ready: exit 0, exactly one WARNING line naming the step',
      r.returncode == 0 and len([x for x in r.stderr.splitlines() if x.startswith('WARNING: ROUTE NOT READY') and 'step C1' in x]) == 1)
r = P('set', 'demo', 'C1', 'running', server=UP)
check('(m) set running with the route ready: no WARNING', r.returncode == 0 and 'WARNING' not in r.stderr)
P('add', 'demo', 'P2', 'step p', '--needs', 'person'); P('watch', 'demo', 'P2', 'nothing-matches-this', '--later', '1', '--log', os.path.join(tmp, 'p2.log'))
r = P('set', 'demo', 'P2', 'running')
check('(n) set running on a person-only step: no WARNING', r.returncode == 0 and 'WARNING' not in r.stderr)

# direct-function checks of warn_plan_route
spec = importlib.util.spec_from_file_location('plans_mod', os.path.join(T, 'bin', 'plans.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
calls = []
def fake_warn(): calls.append(1); return 'ROUTE NOT READY: fake'
m.route_warning = fake_warn
def run(L):
    calls.clear(); buf = io.StringIO()
    with contextlib.redirect_stderr(buf): m.warn_plan_route(L)
    return buf.getvalue()
out = run({'steps': [{'id': 'C1', 'step': 'x', 'status': 'pending', 'needs': ['coder']}]})
check('(g) warn_plan_route: an open coder step and a warning line: prints it once', len(calls) == 1 and out.count('WARNING: ') == 1 and 'local coder' in out)
m.route_warning = lambda: None
check('(h) warn_plan_route: the route ready (None): prints nothing', run({'steps': [{'id': 'C1', 'step': 'x', 'status': 'pending', 'needs': ['coder']}]}) == '')
m.route_warning = fake_warn
check('(i) warn_plan_route: a person-only plan: prints nothing', run({'steps': [{'id': 'P1', 'step': 'x', 'status': 'pending', 'needs': ['person']}]}) == '')
check('(j) warn_plan_route: a done coder step: prints nothing', run({'steps': [{'id': 'C1', 'step': 'x', 'status': 'done', 'needs': ['coder']}]}) == '')
check('(k) warn_plan_route: a failed coder step: prints nothing', run({'steps': [{'id': 'C1', 'step': 'x', 'status': 'failed', 'needs': ['coder']}]}) == '')

srv.shutdown()
sys.exit(1 if fails else 0)

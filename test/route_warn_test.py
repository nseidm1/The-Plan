#!/usr/bin/env python3
"""route_warn_test.py - plans.py warns when a step is handed to the local coder and the route is not ready: `needs ... coder` and
`brief` print one WARNING line on stderr (exit 0 either way, stdout unchanged), while a ready route prints nothing extra and a
`person` step is never warned about. Temporary plans folder, fake halo.py, fake llama-server health endpoint.
python3 test/route_warn_test.py (exit 0: all pass)"""
import os, subprocess, sys, tempfile, threading, http.server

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

tmp = tempfile.mkdtemp(prefix='route-warn-test-')
wb = os.path.join(tmp, 'root', '.workbench'); loca = os.path.join(wb, 'scratch', 'loca')
os.makedirs(loca); os.makedirs(os.path.join(wb, 'halo'))
open(os.path.join(wb, 'plan_project.py'), 'w').write("RESOURCES = ('person', 'coder')\n")
open(os.path.join(wb, 'halo', 'halo.py'), 'w').write('import sys; print("fine"); sys.exit(0)\n')
open(os.path.join(loca, 'omp.sh'), 'w').write('#!/bin/bash\nexit 0\n')
os.chmod(os.path.join(loca, 'omp.sh'), 0o755)
repo = os.path.join(tmp, 'root', 'Demo'); os.makedirs(repo)
for c in (['init', '-q', '-b', 'main'], ['config', 'user.email', 't@example.invalid'], ['config', 'user.name', 'T']):
    subprocess.run(['git', '-C', repo] + c, check=True)
open(os.path.join(repo, 'a.txt'), 'w').write('a\n')
subprocess.run(['git', '-C', repo, 'add', '-A'], check=True); subprocess.run(['git', '-C', repo, 'commit', '-q', '-m', 'first'], check=True)
task = os.path.join(tmp, 'task.md'); open(task, 'w').write('Do it.\n')

def P(*args, server=DOWN):
    return subprocess.run([sys.executable, os.path.join(T, 'bin', 'plans.py')] + list(args),
                          env=dict(os.environ, PLANS_DIR=wb, ROUTE_LOCA=loca, ROUTE_SERVER=server),
                          capture_output=True, text=True, timeout=60)

r = P('new', 'demo', 'draft', 'Demo', '--repos', 'Demo')
check('the plan is made', r.returncode == 0)
r = P('add', 'demo', 'C1', 'step 1', '--needs', 'person')
check('the step is added', r.returncode == 0)

r = P('needs', 'demo', 'C1', 'coder')
check('(a) needs coder with the route not ready: exit 0, stderr warns ROUTE NOT READY', r.returncode == 0 and 'WARNING: ROUTE NOT READY' in r.stderr)

r = P('brief', 'demo', 'C1', '--task', task, '--log', os.path.join(tmp, 'c1.log'), '--tier', 'local', '--machine', 'mac')
check('(b) brief for a step that needs coder: exit 0, stdout only the brief path, stderr warns', r.returncode == 0
      and len(r.stdout.strip().splitlines()) == 1 and r.stdout.strip().endswith('demo-C1.md') and 'WARNING: ROUTE NOT READY' in r.stderr)

r = P('needs', 'demo', 'C1', 'coder', server=UP)
check('(c) needs coder with the route ready: exit 0, no WARNING on stderr', r.returncode == 0 and 'WARNING' not in r.stderr)

r = P('needs', 'demo', 'C1', 'person')
check('(d) needs person with the route not ready: exit 0, no WARNING on stderr', r.returncode == 0 and 'WARNING' not in r.stderr)

srv.shutdown()
sys.exit(1 if fails else 0)
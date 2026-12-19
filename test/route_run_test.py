#!/usr/bin/env python3
"""route_run_test.py - bin/route.py runs one routed task end to end from the repository, against stubs: a fake llama-server health
endpoint, a fake halo.py (memory gate), a fake omp.sh that writes a file into the throwaway copy, in a temporary plans folder.
It proves the tool finds the workbench's local-model setup from where it now lives (PLANS_DIR / ROUTE_LOCA), passes and fails on its
check, reports not-run (exit 2) with the server down, and that bin/route.sh and the old .workbench/scratch/loca/route.sh style
wrapper reach it. python3 test/route_run_test.py (exit 0: all pass)"""
import json, os, shutil, subprocess, sys, tempfile, threading, http.server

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

tmp = tempfile.mkdtemp(prefix='route-test-')
wb = os.path.join(tmp, '.workbench'); loca = os.path.join(wb, 'scratch', 'loca'); os.makedirs(loca); os.makedirs(os.path.join(wb, 'halo'))
open(os.path.join(wb, 'halo', 'halo.py'), 'w').write('import sys; print("fine"); sys.exit(0)\n')
# the fake omp: finds --cwd, writes made.txt there, prints one assistant message_end line
open(os.path.join(loca, 'omp.sh'), 'w').write('''#!/bin/bash
while [ $# -gt 0 ]; do [ "$1" = --cwd ] && { cd "$2"; echo made > made.txt; }; shift; done
echo '{"type":"turn_start"}'
echo '{"type":"message_end","message":{"role":"assistant","usage":{"input":7,"output":3},"content":[{"type":"text","text":"done"}]}}'
''')
os.chmod(os.path.join(loca, 'omp.sh'), 0o755)
repo = os.path.join(tmp, 'repo'); os.makedirs(repo)
for c in (['init', '-q', '-b', 'main'], ['config', 'user.email', 't@example.invalid'], ['config', 'user.name', 'T']):
    subprocess.run(['git', '-C', repo] + c, check=True)
open(os.path.join(repo, 'a.txt'), 'w').write('a\n')
subprocess.run(['git', '-C', repo, 'add', '-A'], check=True); subprocess.run(['git', '-C', repo, 'commit', '-q', '-m', 'first'], check=True)
prompt = os.path.join(tmp, 'p.txt'); open(prompt, 'w').write('make made.txt')
env = dict(os.environ, PLANS_DIR=wb, ROUTE_SERVER=UP)

def route(check_cmd, e=env, cmd=None):
    r = subprocess.run(cmd or [sys.executable, os.path.join(T, 'bin', 'route.py')] + ['--repo', repo, '--prompt-file', prompt, '--check', check_cmd, '--out', os.path.join(tmp, 'out')],
                       env=e, capture_output=True, text=True, timeout=120)
    try: j = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: j = {}
    return r.returncode, j

rc, j = route('test -f made.txt')
check('a routed task passes on its check (exit 0, verdict pass, turns and tokens counted)', rc == 0 and j.get('verdict') == 'pass' and j.get('turns') == 1 and (j.get('tokens_in'), j.get('tokens_out')) == (7, 3))
check('the patch holds the file the agent made', 'made.txt' in open(j.get('patch', os.devnull)).read() if j.get('patch') else False)
check('the run folders are made in the workbench\'s scratch/loca, not in the repository', os.path.isdir(os.path.join(loca, 'wt')) and not os.path.exists(os.path.join(T, 'wt')))
rc, j = route('test -f nothere.txt')
check('a failing check gives exit 1 and verdict fail', rc == 1 and j.get('verdict') == 'fail')
rc, j = route('true', e=dict(env, ROUTE_SERVER='http://127.0.0.1:1'))
check('a server that is down is not-run (exit 2)', rc == 2 and j.get('verdict') == 'not-run')
co = [sys.executable, os.path.join(T, 'bin', 'route.py'), '--check-only']
r = subprocess.run(co, env=env, capture_output=True, text=True, timeout=30)
check('--check-only with the server up: exit 0, one line ROUTE READY: with the server URL', r.returncode == 0 and len(r.stdout.strip().splitlines()) == 1 and r.stdout.startswith('ROUTE READY:') and UP in r.stdout)
r = subprocess.run(co, env=dict(env, ROUTE_SERVER='http://127.0.0.1:1'), capture_output=True, text=True, timeout=30)
line = r.stdout.strip()
check('--check-only with the server down: exit 2, says the coding server does not answer and how to open the tunnel', r.returncode == 2 and line.startswith('ROUTE NOT READY: the coding server') and 'does not answer' in line and 'ssh -fN -L' in line)
omp = os.path.join(loca, 'omp.sh'); os.rename(omp, omp + '.away')
r = subprocess.run(co, env=env, capture_output=True, text=True, timeout=30)
os.rename(omp + '.away', omp)
check('--check-only with omp.sh missing: exit 2, says the local model setup is missing', r.returncode == 2 and 'the local model setup is missing' in r.stdout)
r = subprocess.run(['bash', os.path.join(T, 'bin', 'route.sh'), '--check-only'], env=env, capture_output=True, text=True, timeout=30)
check('bin/route.sh --check-only reaches it (exit 0 when up)', r.returncode == 0 and r.stdout.startswith('ROUTE READY:'))
r = subprocess.run([sys.executable, os.path.join(T, 'bin', 'route.py'), '--repo', repo, '--check', 'true'], env=env, capture_output=True, text=True, timeout=30)
check('a normal run with no --check-only and no --prompt-file still exits non-zero', r.returncode != 0)
tmp2 = tempfile.mkdtemp(prefix='route-queue-test-')
wb2 = os.path.join(tmp2, '.workbench'); q2 = os.path.join(wb2, 'scratch', 'coder', 'STEP1')
os.makedirs(os.path.join(wb2, 'scratch', 'loca')); os.makedirs(os.path.join(wb2, 'halo')); os.makedirs(q2)
shutil.copy(os.path.join(loca, 'omp.sh'), os.path.join(wb2, 'scratch', 'loca', 'omp.sh'))
shutil.copy(os.path.join(wb, 'halo', 'halo.py'), os.path.join(wb2, 'halo', 'halo.py'))
open(os.path.join(q2, 'spec.txt'), 'w').write('make made.txt')
open(os.path.join(q2, 'repo'), 'w').write(repo)
open(os.path.join(q2, 'check'), 'w').write('true')
ql = os.path.join(wb2, 'scratch', 'coder', 'queue.log')
r = subprocess.run(['bash', os.path.join(T, 'bin', 'coder-queue.sh')], env=dict(env, PLANS_DIR=wb2, ROUTE_SERVER='http://127.0.0.1:1'), capture_output=True, text=True, timeout=60)
check('coder-queue stops before starting a step when the route is not ready (exit 0, line echoed, no result.json, logged)', r.returncode == 0 and 'ROUTE NOT READY' in r.stdout and not os.path.exists(os.path.join(q2, 'result.json')) and 'route not ready, nothing started' in open(ql).read())
r = subprocess.run(['bash', os.path.join(T, 'bin', 'coder-queue.sh')], env=dict(env, PLANS_DIR=wb2), capture_output=True, text=True, timeout=120)
check('coder-queue runs the step when the route is ready (result.json made, end STEP1 logged)', r.returncode == 0 and os.path.exists(os.path.join(q2, 'result.json')) and 'end STEP1' in open(ql).read())
rc, j = route('test -f made.txt', cmd=['bash', os.path.join(T, 'bin', 'route.sh'), '--repo', repo, '--prompt-file', prompt, '--check', 'test -f made.txt', '--out', os.path.join(tmp, 'out2')])
check('bin/route.sh reaches it', rc == 0 and j.get('verdict') == 'pass')
check('the worktree it cut is gone', subprocess.run(['git', '-C', repo, 'worktree', 'list'], capture_output=True, text=True).stdout.count('\n') == 1)
srv.shutdown()
sys.exit(1 if fails else 0)

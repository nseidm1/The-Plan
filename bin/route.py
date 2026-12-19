#!/usr/bin/env python3
"""route.py: run ONE task on Mac-local omp + Qwen4-35B-A3B under config B, return pass/fail so the caller can fall back to Claude.

  route.py --repo <git repo> [--base <rev>] --prompt-file <f> --check '<shell cmd>' [--thinking low|high] [--wall 5400] [--out <dir>]
  route.py --folder <dir> --prompt-file <f> --check '<shell cmd>' ...          (read-only work, e.g. log reading: copied, no context files)
  route.py --check-only    (no task needed: run only the readiness checks, print one line, exit 0 ready / 2 not ready; no lock, no worktree, no writes)

Config B (LOCB, 2026-12-17): llama-server :8980 at -c 65536 -np 1 --cache-ram 2048; omp contextWindow 57344, maxTokens 16384
(.workbench/scratch/loca/omp/home/.omp/agent/models.yml); omp sandboxed to loopback by scratch/loca/net-local.sb; one run at a time.
The tool is in the repository (The-Plan/bin); the local model setup it drives (omp.sh, the models, the run folders) stays in the
workbench's scratch/loca, found through PLANS_DIR else the .workbench beside the repository (ROUTE_LOCA names another folder,
ROUTE_SERVER another llama-server). The old command .workbench/scratch/loca/route.sh runs this file.

The check runs with cwd = the throwaway copy and env ROUTE_WT (the copy), ROUTE_BASE (base rev), ROUTE_ANSWER (file holding the
agent's final message). Exit 0 = pass.

Output: one JSON line on stdout {verdict, why, wall_s, turns, tokens_in, tokens_out, patch, answer, out}; on a pass with --repo,
<out>/patch.diff holds the change (git apply it in your own checkout). The throwaway worktree is always removed.
A Flutter repo (pubspec.yaml) is made test-ready in the copy (warm.py, result field warm) and the prompt gets a line saying so. HOW TO SPLIT
A DART SPEC: one widget file plus its one test file per task, the exact class API and each test case written out (as spec-swap.txt does);
bigger work is several routes, each one landing before the next. A task that only reads SDK source past ~10 turns is a bad spec.
Exit codes: 0 pass, 1 fail (fall back to Claude), 2 not run (server down, memory pressure, another route run holds the lock).
Only the one call above runs it; nothing else calls it.
"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import warm as _warm
import argparse, fcntl, json, os, shutil, signal, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
WB = os.path.abspath(os.environ.get('PLANS_DIR') or os.path.join(HERE, '..', '..', '.workbench'))   # (the plans folder, as wt.sh finds it)
L = os.path.abspath(os.environ.get('ROUTE_LOCA') or os.path.join(WB, 'scratch', 'loca'))   # (omp.sh, the models, the run folders)
SERVER = os.environ.get('ROUTE_SERVER') or 'http://127.0.0.1:8980'

ap = argparse.ArgumentParser()
g = ap.add_mutually_exclusive_group()
g.add_argument('--repo'); g.add_argument('--folder')
ap.add_argument('--base', default='HEAD')
ap.add_argument('--prompt-file')
ap.add_argument('--check')
ap.add_argument('--check-only', action='store_true')
ap.add_argument('--thinking', choices=['low', 'high'], default=None)
ap.add_argument('--wall', type=int, default=90 * 60)
ap.add_argument('--turns', type=int, default=160)
ap.add_argument('--out')
a = ap.parse_args()

def done(code, **r):
    print(json.dumps(r)); sys.exit(code)

if not a.check_only:   # the task arguments are required for a real run, not for --check-only
    if not (a.repo or a.folder): ap.error('one of the arguments --repo --folder is required')
    if not a.prompt_file: ap.error('the following arguments are required: --prompt-file')
    if not a.check: ap.error('the following arguments are required: --check')

if a.check_only:   # readiness only: no lock, no worktree, no writes; one line on stdout, exit 0 ready / 2 not ready
    if not os.path.isfile(f'{L}/omp.sh'):
        print(f'ROUTE NOT READY: the local model setup is missing: {L}/omp.sh (ROUTE_LOCA / PLANS_DIR name where it lives)'); sys.exit(2)
    try: urllib.request.urlopen(SERVER + '/health', timeout=5).read()
    except Exception as e:
        print(f'ROUTE NOT READY: the coding server {SERVER} does not answer ({" ".join(str(e).split())[:120]}): open the tunnel first: ssh -fN -L 127.0.0.1:8980:127.0.0.1:8992 192.168.50.2'); sys.exit(2)
    mem = subprocess.run(['python3', f'{WB}/halo/halo.py', 'mac', '4'], capture_output=True, text=True)
    if mem.returncode != 0:
        print('ROUTE NOT READY: memory: ' + (mem.stdout + mem.stderr).strip().splitlines()[-1][:200]); sys.exit(2)
    print(f'ROUTE READY: route.sh starts and the coding server {SERVER} answers'); sys.exit(0)

# gates: server, memory, one run at a time
try: urllib.request.urlopen(SERVER + '/health', timeout=5).read()
except Exception as e: done(2, verdict='not-run', why=f'llama-server ({SERVER}) not healthy: {e}')
mem = subprocess.run(['python3', f'{WB}/halo/halo.py', 'mac', '4'], capture_output=True, text=True)
if mem.returncode != 0: done(2, verdict='not-run', why='memory: ' + (mem.stdout + mem.stderr).strip().splitlines()[-1][:200])
lockf = open(f'{L}/.route.lock', 'w')
try: fcntl.flock(lockf, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError: done(2, verdict='not-run', why='another route run holds the lock (one run at a time)')

stamp = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
out = os.path.abspath(a.out or f'{L}/route-runs/{stamp}'); os.makedirs(out, exist_ok=True)
wt = f'{L}/wt/route-{stamp}'
prompt = open(a.prompt_file).read()
if a.repo:
    base = subprocess.run(['git', '-C', a.repo, 'rev-parse', a.base], capture_output=True, text=True, check=True).stdout.strip()
    subprocess.run(['git', '-C', a.repo, 'worktree', 'add', '-q', '--detach', wt, base], check=True)
else:
    base = ''; shutil.copytree(a.folder, wt)
warmed = bool(a.repo) and _warm.warm(a.repo, wt)   # a Flutter checkout is made test-ready (warm.py); else the agent and check start cold
if warmed: prompt += _warm.HINT

def cleanup():
    if a.repo: subprocess.run(['git', '-C', a.repo, 'worktree', 'remove', '--force', wt], capture_output=True)
    shutil.rmtree(wt, ignore_errors=True)

cmd = [f'{L}/omp.sh', '-p', '--mode', 'json', '--max-time', str(a.wall), '--cwd', wt, '--no-session']
if not a.repo: cmd.append('--no-context-files')
if a.thinking: cmd += ['--thinking', a.thinking]
t0 = time.time(); turns = 0; tin = tout = 0; final = ''; killed = ''
try:
    p = subprocess.Popen(cmd + [prompt], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=open(f'{out}/omp.err', 'w'),
                         cwd=wt, text=True, start_new_session=True)
    raw = open(f'{out}/omp.jsonl', 'w')
    for line in p.stdout:
        if '"message_update"' in line[:40] or '"tool_execution_update"' in line[:50]: continue
        raw.write(line)
        try: d = json.loads(line)
        except Exception: continue
        if d.get('type') == 'turn_start':
            turns += 1
            if turns > a.turns: killed = 'turn cap'; os.killpg(p.pid, signal.SIGTERM); break
        elif d.get('type') == 'message_end' and d.get('message', {}).get('role') == 'assistant':
            m = d['message']; u = m.get('usage') or {}; tin += u.get('input', 0) or 0; tout += u.get('output', 0) or 0
            txt = ''.join(c.get('text', '') for c in m.get('content', []) if c.get('type') == 'text')
            if txt.strip(): final = txt
        if time.time() > t0 + a.wall + 60: killed = 'wall'; os.killpg(p.pid, signal.SIGTERM); break
    try: p.wait(timeout=30)
    except Exception: os.killpg(p.pid, signal.SIGKILL); p.wait()
    raw.close()
    wall = round(time.time() - t0)
    open(f'{out}/answer.txt', 'w').write(final)
    patch = ''
    if a.repo:
        subprocess.run(['git', '-C', wt, 'add', '-A', '-N'], capture_output=True)
        diff = subprocess.run(['git', '-C', wt, 'diff', base], capture_output=True, text=True).stdout
        patch = f'{out}/patch.diff'; open(patch, 'w').write(diff)
    env = dict(os.environ, ROUTE_WT=wt, ROUTE_BASE=base, ROUTE_ANSWER=f'{out}/answer.txt')
    chk = subprocess.run(['bash', '-c', a.check], cwd=wt, env=env, capture_output=True, text=True, timeout=1800)
    open(f'{out}/check.out', 'w').write(chk.stdout + chk.stderr)
    tail = ((chk.stdout + chk.stderr).strip().splitlines() or [''])[-1][:300]
    verdict = 'pass' if chk.returncode == 0 else 'fail'
    r = dict(verdict=verdict, why=(killed + ': ' if killed else '') + tail, wall_s=wall, turns=turns, tokens_in=tin, tokens_out=tout,
             warm=warmed, patch=patch, answer=f'{out}/answer.txt', out=out)
    open(f'{out}/result.json', 'w').write(json.dumps(r) + '\n')
finally:
    cleanup()
done(0 if verdict == 'pass' else 1, **r)

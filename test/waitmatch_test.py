#!/usr/bin/env python3
"""waitmatch_test.py - step_keys does not add a log's folder as a key when that folder holds any sub-folder (a shared parent,
e.g. the local coder's queue.log in scratch/coder/ with one sub-folder per step), so another step's process is never reported as
this step's leftover wait loop; a log's own folder with no sub-folder still counts, by command line and by working directory.
Temporary plans folder, fake snapshot, no real process. python3 test/waitmatch_test.py (exit 0: all pass)"""
import os, sys, tempfile, importlib.util

T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = 0
def check(what, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + what); fails += 0 if ok else 1

tmp = tempfile.mkdtemp(prefix='waitmatch-test-')
wb = os.path.join(tmp, 'root', '.workbench')
coder = os.path.join(wb, 'scratch', 'coder'); plantier = os.path.join(coder, 'PLANTIER')
solo = os.path.join(wb, 'scratch', 'solo')
for d in (coder, plantier, solo): os.makedirs(d)
queue_log = os.path.join(coder, 'queue.log'); land_out = os.path.join(plantier, 'land.out'); solo_log = os.path.join(solo, 'solo.log')
for f in (queue_log, land_out, solo_log): open(f, 'w').write('x\n')

os.environ['PLANS_DIR'] = wb
spec = importlib.util.spec_from_file_location('plans', os.path.join(T, 'bin', 'plans.py'))
plans = importlib.util.module_from_spec(spec); spec.loader.exec_module(plans)

A = (101, 60, f'bash {plantier}/land-plantier.sh', '/tmp')
B = (102, 60, f'bash -c until grep -q DONE {queue_log}; do sleep 5; done', '/tmp')
C = (103, 60, 'bash x', solo)
stepQ = {'id': 'Q', 'log': queue_log}
stepP = {'id': 'P', 'log': land_out}
stepS = {'id': 'S', 'log': solo_log}

check('(a) the shared folder no longer claims another step\'s script', [p for p, _, _ in plans.wait_loops(stepQ, [A])] == [])
check('(b) a step\'s own folder with no sub-folder still counts', [p for p, _, _ in plans.wait_loops(stepP, [A])] == [101])
check('(c) a loop naming the step\'s own log file still counts', [p for p, _, _ in plans.wait_loops(stepQ, [B])] == [102])
check('(d) a folder with no sub-folder still counts by working directory', [p for p, _, _ in plans.wait_loops(stepS, [C])] == [103])

sys.exit(1 if fails else 0)
#!/usr/bin/env python3
"""fsmon_test.py - a git fsmonitor daemon is a cache, not work (bin/inuse.py, the reader wt.sh land asks)."""
import importlib.util, os, sys, types

here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('inuse', os.path.join(here, '..', 'bin', 'inuse.py'))
inuse = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inuse)

fails = 0
def check(what, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + what)
    if not ok: fails += 1

text = 'p101\ncgit\nn/tmp/wt/The-Plan\np102\ncpython3\nn/tmp/wt/The-Plan/x.py\n'
res = inuse.find('/tmp/wt', text, is_alive=lambda p: True,
                 args_of=lambda p: {'101': '/opt/homebrew/bin/git -c x=y fsmonitor--daemon run',
                                    '102': 'python3 x.py'}[p])
check('the fsmonitor daemon is left out, real work kept', res == [('102', 'python3')])

res = inuse.find('/tmp/wt', text, is_alive=lambda p: True, args_of=lambda p: 'git status')
check('an ordinary git is still work', res == [('101', 'git'), ('102', 'python3')])

check('full_command returns the stripped command line',
      inuse.full_command(101, run=lambda *a, **k: types.SimpleNamespace(stdout='git fsmonitor--daemon run\n'))
      == 'git fsmonitor--daemon run')

def boom(*a, **k): raise OSError()
check('full_command returns "" where the command line cannot be read', inuse.full_command(101, run=boom) == '')

print(f'{fails} failed')
sys.exit(1 if fails else 0)
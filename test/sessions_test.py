#!/usr/bin/env python3
# sessions_test.py - SESSIONS SIDE BY SIDE (2026-12-21): a session takes a name against the app's host session id, a plan's owner
# is the session that made it ('main' when none), `own` moves it, and the Stop hook (turn-end.py) reads only the calling session's
# plans and counts only its own wake. Everything runs against a temporary plans folder.
#   python3 test/sessions_test.py   (exit 0: all pass)
import importlib.util, json, os, subprocess, sys, tempfile

T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(T, 'bin')
tmp = tempfile.mkdtemp()
fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += 0 if ok else 1


def env(host=None, **kw):
    e = {k: v for k, v in os.environ.items() if k not in ('PLANS_SESSION', 'CLAUDE_CODE_HOST_SESSION_ID', 'CLAUDE_CODE_SESSION_ID')}
    e['PLANS_DIR'] = tmp
    if host: e['CLAUDE_CODE_HOST_SESSION_ID'] = host
    e.update(kw)
    return e


def plans(*a, host=None, **kw):
    r = subprocess.run([sys.executable, os.path.join(BIN, 'plans.py'), *a], capture_output=True, text=True, env=env(host, **kw))
    return r.returncode, r.stdout + r.stderr


def owner(name):
    return json.load(open(os.path.join(tmp, 'plans', name + '.json'))).get('owner')


os.makedirs(os.path.join(tmp, 'plans'), exist_ok=True)
rc, out = plans('new', 'first', '--repos', 'X', host='h1')
check('a plan made by an unnamed session is main\'s', rc == 0 and owner('first') == 'main')
rc, out = plans('session', 'b', host='h2')
check('a session takes a name', rc == 0 and "this session is 'b'" in out)
check('sessions.json holds it against the host id', json.load(open(os.path.join(tmp, 'sessions.json')))['b']['host'] == 'h2')
rc, out = plans('session', 'B!', host='h2')
check('a bad name is refused', rc != 0)
rc, out = plans('new', 'second', '--repos', 'X', host='h2')
check('a plan made by session b is b\'s', rc == 0 and owner('second') == 'b')
rc, out = plans('sessions', host='h2')
check('sessions marks this one', '* b ' in out and '  main ' in out)
rc, out = plans('session', 'c', host='h2')
check('renaming a session drops its old name', 'b' not in json.load(open(os.path.join(tmp, 'sessions.json'))))
plans('session', 'b', host='h2')
rc, out = plans('own', 'first', 'b', host='h1')
check('own moves a plan', rc == 0 and owner('first') == 'b')
plans('own', 'first', 'main', host='h1')
rc, out = plans('new', 'third', '--repos', 'X', host='h9', PLANS_SESSION='z')
check('PLANS_SESSION overrides', owner('third') == 'z')

# the Stop hook's own reads
os.environ.update({'PLANS_DIR': tmp})
for k in ('PLANS_SESSION', 'CLAUDE_CODE_HOST_SESSION_ID', 'CLAUDE_CODE_SESSION_ID'): os.environ.pop(k, None)
sys.path.insert(0, BIN)
sp = importlib.util.spec_from_file_location('turn_end_t', os.path.join(BIN, 'turn-end.py'))
te = importlib.util.module_from_spec(sp); sys.modules['turn_end_t'] = te; sp.loader.exec_module(te)
base = lambda fs: sorted(os.path.basename(f)[:-5] for f in fs)
os.environ['CLAUDE_CODE_HOST_SESSION_ID'] = 'h1'
check('main\'s hook reads only main\'s plans', base(te.mine_files()) == ['first'])
os.environ['CLAUDE_CODE_HOST_SESSION_ID'] = 'h2'
check('b\'s hook reads only b\'s plans', base(te.mine_files()) == ['second'])
os.environ.pop('CLAUDE_CODE_HOST_SESSION_ID')
d = json.load(open(os.path.join(tmp, 'sessions.json'))); d['b']['session'] = 'sid-b'; json.dump(d, open(os.path.join(tmp, 'sessions.json'), 'w'))
te.SID = 'sid-b'
check('the hook\'s session_id names the session too', base(te.mine_files()) == ['second'])
te.SID = None
view = [{'driven': ['x'], 'stalled': []}]
te.sh = lambda c: 'python3 .workbench/plans.py wake --max 50\n'
check('main\'s wake counts for main', te.wake_problems(view) == [])
os.environ['CLAUDE_CODE_HOST_SESSION_ID'] = 'h2'
w = te.wake_problems(view)
check('main\'s wake does not count for b, and b is told its own command', len(w) == 1 and '--session b' in w[0])
te.sh = lambda c: 'python3 .workbench/plans.py wake --max 50 --session b\n'
check('b\'s own wake counts for b', te.wake_problems(view) == [])
os.environ.pop('CLAUDE_CODE_HOST_SESSION_ID')
check('and b\'s wake does not count for main', len(te.wake_problems(view)) == 1)

print('all pass' if not fails else f'{fails} failed')
sys.exit(1 if fails else 0)

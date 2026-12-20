"""plan_project.py - AN EXAMPLE PROJECT FILE. Copy it to <plans folder>/plan_project.py (or point PLANS_PROJECT at it) and
change what your project needs; delete what it does not. Every name is optional: the core works with none of them.
docs/PROJECT.md describes each one.

This example's project has a build box reached over ssh (a resource steps can need, where steps start jobs), a hold file
that stops new work on this machine, a command that lists the jobs, and a landing note for one folder.
"""
import os, re, subprocess

BOX = '<build box ssh name>'   # (placeholder: the ssh host of your build box)

# ---- plans.py
RESOURCES = ('box', 'local', 'person')   # (what a step can need or wait on: plans.py needs/wait)
GUARD_RESOURCE = 'local'                 # (set running is guarded for a step that needs this, or needs nothing)
GUARD_REFUSAL = '{sid} is not set running: {g}. Clear the hold first, or say the step runs only on the box: plans.py needs {plan} {sid} box'
GUARD_WAKE = 'WAKE: {g}'
GUARD_TURN = 'HOLD: {g}: stop new work on this machine'

OWN_KINDS = ('server', 'job', 'worktree', 'path', 'pid')   # (what a step can own: plans.py owns; the core's four plus job)
OWN_LABELS = {'job': '<job on the box>'}

PATH_PREFIX = 'box:'                     # (plans.py paths: box:<path> is a path on the box)
PATH_HELP = ' or box:<path on the box>'

BRIEF_SCOPE = ('you work for the session that launched you, only under {root}/, never git push. {land} Work files go in the folder '
               'of your log below.')
BRIEF_RULES = [   # (rules every agent brief carries after MONITORABLE: plans.py watch --agent refuses a brief without them)
    ('THE BOX:', 'long jobs run on the box ({machine} is this step\'s machine); start them with nohup and register each: {P} owns '
     '{plan} {sid} job:<name>.'),
]


def guard(P):
    """'' when new work may start on this machine, else why not: here, a HOLD file in the plans folder"""
    f = os.path.join(P.WB, 'HOLD')
    return f'this machine is held ({open(f).read().strip() or "no reason given"})' if os.path.exists(f) else ''


def _box(cmd):
    r = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5', BOX, cmd], capture_output=True, text=True, timeout=20)
    return r.returncode, r.stdout


def owned_live(P, kind, what):
    """is a thing of the project's own kind still there? None for a kind that is not the project's"""
    if kind != 'job': return None
    try: code, out = _box(f'pgrep -f {P.shlex_q(what)} > /dev/null && echo THERE || echo GONE')
    except Exception: return True   # (a box that does not answer cannot prove the job gone)
    return 'GONE' not in out


def orphans(P):
    """what is left behind that no step owns (the Stop hook's HYGIENE lines); this example checks nothing"""
    return []


def cmd_jobs(P, a):
    """plans.py jobs: the jobs running on the box"""
    try: code, out = _box('pgrep -fl job-')
    except Exception as e: P.die(f'the box does not answer ({e})')
    print(out.strip() or 'no job runs on the box')


COMMANDS = {'jobs': cmd_jobs}
READ_ONLY_COMMANDS = ('jobs',)


def watch_job(P, L, sid, job, o):
    """plans.py watch <plan> <id> --job <name> --log <a local copy of its log>: a job on the box"""
    if not re.fullmatch(r'[A-Za-z0-9_.-]+', job): P.die(f'--job takes a job name, not "{job}"')
    P.monitorable(o)
    s = P.step(L, sid); s['watch'] = re.escape(f'tail-box {job}'); s['log'] = o['log']; s['quiet'] = float(o.get('quiet') or 20)
    s['owns'] = sorted(set((s.get('owns') or []) + [f'job:{job}']))


WATCH = {'job': watch_job}

# ---- turn-end.py
PRIORITY = ()          # (plan names, first first, when two plans want one resource)
MULTI = ()             # (a resource with several of itself, e.g. phones)
CAPACITY = {'local': 2}   # (how many running steps a machine holds at once; any other resource holds 1)
AGENT_LANE = 0         # (the most subagent-run steps (agent recorded, running) at once across all plans; 0 = no cap)
LABELS = {'box': 'the build box', 'local': 'this machine'}


def resources(T, ps):
    """{resource: what of it is free ('' = none)}"""
    return {'person': '', 'box': '' if 'job-' in ps else 'the build box', 'local': '' if T.plans().guard() else 'this machine'}


def running(T):
    """what runs that is worth naming at a turn's end"""
    return [l.split(None, 1)[1][:80] for l in T.sh('ps -axo pid=,command=').splitlines() if 'tail-box ' in l]


def notices(T):
    return T.handoff_notice()


# ---- wt.sh
LAND_WINDOW = {}   # ({repo: its landing-window program, under the root}: see docs/PROJECT.md)


def land_notes(repo, branch, base, paths):
    """lines said before a landing, from the paths the branch changes"""
    return [f'Note: {branch} changes vendor/: run the vendor check after landing.'] if any(p.startswith('vendor/') for p in paths) else []

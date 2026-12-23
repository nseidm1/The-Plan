#!/usr/bin/env python3
"""plans.py - EVERY PLAN'S PROGRESS, ONE JSON LEDGER PER PLAN.

ONE JSON PER PLAN: <plans folder>/plans/<name>.json holds the whole plan, its words, steps, Status log and Next;
PLAN-<name>.md is generated from it (see "ONE JSON PER PLAN" below). The agent keeps the ledger in step with the work: a step
goes running when work on it starts and done when it lands (with its commit), and the plan's next step is rewritten. Every
write also rewrites <plans folder>/plans.json, one file a dashboard can read: every plan with its steps, and each plan's title,
Confirmed line, newest Status entry and Next line. The plans folder is PLANS_DIR, else .workbench in the folder this tool's
repository sits in. What one project adds (its machines, a guard, its own commands and watches) is its project file
(projectfile.py); the commands marked [project] below are there only when the project file gives them.

A ledger: {"plan": "speed", "file": "PLAN-speed.md", "state": "running", "next": "...", "updated": <epoch>,
           "steps": [{"id": "R6", "step": "keep the brief's fixed part", "status": "done", "note": "...", "commit": "1a735a18",
                      "group": "Track READ", "at": <epoch of its last change>}]}
  plan states:  draft (not confirmed) | confirmed (not started) | running | paused | done | shelved
  step statuses: pending | running | waiting (on something outside the step) | blocked (on the person) | done | dropped

  python3 plans.py                                  every plan, one line each, by its number
  A PLAN HAS A NUMBER (the person, 2026-12-15: "number the plans so I can more clearly reference them"): given once, the
  next after the highest any ledger holds, never reused or changed; wherever a command takes <name> its number serves too
  ("plans.py show 1"). python3 plans.py number gives one to each ledger without, oldest first
  python3 plans.py show <name>                      one plan's steps
  python3 plans.py new <name> [draft] ["<title>"] --repos "<repo ...>"   a new plan, no steps yet, its Repos line written (none:
                                                    its work is in no repository; its
                                                    words: edit the generated .md, then absorb). Always a draft: a plan becomes
                                                    confirmed only through confirm, so it is ready for the loop the moment it is
  python3 plans.py confirm <name> "<the person's words>" [--known-untracked "<p ...>"] [--known-changed "<p ...>"]
                                                    THE PERSON CONFIRMED IT (the person, 2026-12-13: "a created plan should
                                                    assuredly be ready for the loop"): writes its Confirmed line with their words
                                                    and today's date, sets it confirmed, and runs plan-check.sh; a refusal undoes
                                                    both and prints what to put right. The known lists name what the person keeps
                                                    as it is in a main checkout (the D6 patch), so the check passes without it
  python3 plans.py log <name> "<entry>"             its Status entry, stamped HH:MM (the hand-appended "- HH:MM ..." line, retired)
  python3 plans.py md <name>                        its markdown, generated from the ledger (also written to PLAN-<name>.md)
  python3 plans.py absorb <name>                    a hand edit of PLAN-<name>.md (title, words, Status, Next) back into the ledger
  python3 plans.py detail <name> <id> "<prose>"     a step's own words, shown under it in the generated .md
  python3 plans.py migrate                          once: every PLAN-*.md into its ledger
  python3 plans.py add <name> <id> "<step>" [status] (--needs <res>[,...] | --waits <on> --why "<why>") [--group G] [--note N]
                                                    a pending or waiting step says what it needs or waits on, so a free
                                                    machine is handed to it (refused without, 2026-12-17)
  python3 plans.py set <name> <id> <status> [note] [--commit SHA] [--no-code]
                                                    CODE ROUTE (the project's CODE_ROUTE, a sentence): its briefs carry it as a rule, and a step with a
                                                    landed commit (--commit, or "landed <sha>" in its result) is not set done unless the result says
                                                    "code by: route" or "code by: hand, because <why>" per change (--no-code: it has no code); show counts both
  python3 plans.py note <name> <id> "<note>"
  python3 plans.py rule <name> "<the direction, in the words it was given>"   A DIRECTION IS A RULE OF THE PLAN (2026-12-17):
                                                    kept in the ledger, shown in the plan file, carried by every agent brief.
                                                    plans.py rules <name> lists them (and the standing order); unrule <name> <n>
  python3 plans.py then <name> <id> "<what next>"   WHAT COMES WHEN ITS JOB ENDS (also watch ... --then): the wake and the Stop
                                                    hook say it with the end (2026-12-17)
  python3 plans.py order <name> "<ID,ID,...>" "<the person's words>" [--cap <USD>]   THE STANDING ORDER (the person, 2026-12-17):
                                                    when a machine frees, the next step of it that waits for that machine is
                                                    started without asking, and reported; asked first: a step outside it, Opus
                                                    spend past the cap, a landing or a push. The wake fires on a machine
                                                    freeing for a waiting step, a step's job ending, and the swap guard CHANGING
  python3 plans.py state <name> <state>            confirmed or running only while plan-check.sh passes (else refused)
  python3 plans.py state <name> done|shelved "<outcome>"   CLOSING IS EXPLICIT: done (it did what it set out to) or shelved (stopped
                                                    short: held long, or dropped) takes a one-line outcome, REFUSED without one;
                                                    it records outcome and finished_at on the plan (the export carries both)
  python3 plans.py next <name> "<the next step, in words>"
  python3 plans.py rm <name> <id>
  python3 plans.py asked <name> <id> ["<q>"]          the person was ASKED about a blocked step (AskUserQuestion); the Stop
                                                    hook stamps this itself when a question names the step's id, and
                                                    blocks a turn end while a blocked step is not asked since it changed
  python3 plans.py watch <name> <id> --session <uuid> [--quiet <min>]   a step a CHILD SESSION runs: its own process (the
                                                    --session-id=<uuid> on its command line) and its transcript as the log, so
                                                    the wake fires when that session ends or goes quiet
  python3 plans.py watch <name> <id> "<regex>" --log <path> [--quiet <min>]   the process that covers a running step AND
                                                    the log it writes (a path under the root, or absolute). turn-end.py counts
                                                    the step as running only while both hold: a live process matches, and
                                                    the log grew in the last <min> minutes (20 by default; a stage known to
                                                    be quiet longer says so). A process with a still log is STALLED.
  python3 plans.py watch <name> <id> --agent <repo>:<branch>|none --log <path> [--quiet <min>]   a step a SUBAGENT works (none: no worktree):
                                                    running while its progress log (or worktree) grows; it ends its own step
                                                    (plans.py set). EVERY watch needs --log and a --quiet of at most 60 min,
                                                    and a step is set running only once watched: ANY ACTIVE PLAN WORK MUST
                                                    BE MONITORABLE (the person, 2026-12-16)
  python3 plans.py watch <name> <id> --<watch> <what> [--quiet <min>]   [project] a watch the project file adds (WATCH), e.g.
                                                    a job on a remote machine whose log is mirrored to a local log
  python3 plans.py health                           each project health check (HEALTH in the project file): ok, or why not
  python3 plans.py running                          THE RESUME VIEW: every running step, its watch, its log's newest line,
                                                    what it owns and its brief (read after a context reset)
  python3 plans.py inuse <worktree name>            exit 1 while a process works in that worktree (wt.sh land asks first)
  (DURABILITY, the person 2026-12-16: one writer at a time (plans/.lock), unique temp files, a wake that reports a
   watch it cannot read instead of crashing and ends when plans.py changes)
  python3 plans.py brief <name> <id> --task <file> --log <path> --tier local|haiku|sonnet|opus [--why "<why no cheaper tier>"] [--machine <where>] [--worktree <repo>:<name>]
                                                    THE AGENT BRIEF (the person 2026-12-16): the task plus the standing rules
                                                    (scope, monitorable, the project's own, hygiene, measure, end), written to
                                                    scratch/briefs/<plan>-<id>.md; send its text as the agent's prompt. watch
                                                    --agent refuses a step whose brief lacks a rule
  python3 plans.py agent <name> <id> <agent id>     AGENT OWNERSHIP (the person 2026-12-16): the agent that works the step,
                                                    recorded at launch; an agent-watched step is set running only once it is
  python3 plans.py spend <name> <id> <usd> [--tokens N] [--model M]   what a step cost: one entry per agent, Haiku call or rerun, summed on show
  python3 plans.py spend <name> --day [YYYY-MM-DD]   the day's spend by model and the mean per done step (default today)
  python3 plans.py agent-ended <agent id> ["<report>"]   its report arrived: a step it leaves running wakes and holds the turn
  (LEFT BEHIND: what the project file counts as left behind with no step owning it (orphans) holds the turn)
  python3 plans.py owns <name> <id> <kind>:<what>...   what a step started: server:<port> worktree:<name> path:<path> pid:<pid>,
                                                    and any kind the project file adds. HYGIENE (the person 2026-12-16): the
                                                    step is not set done/failed/dropped while any is still there
  python3 plans.py release <name> <id> <kind>:<what> "<why>"   handed on or kept on purpose, said
  python3 plans.py <command> ...                    [project] a command the project file adds (COMMANDS), e.g. a registry
                                                    of the model servers up
  (THE GUARD: where the project file has one, a step that uses its guarded machine is not set running while it refuses, and
   the wake fires when it does, e.g. a machine short of memory)
  python3 plans.py wait <name> <id> <on>[,<on>] "<why>"   the step waits, and on what, in a form the Stop hook checks: a
                                                    resource (flagged while it is free), <plan>:<step> (flagged once that step
                                                    is done or dropped), plan:<plan> (flagged once that plan is done),
                                                    until:<time> (UTC, HH:MM or YYYY-MM-DDTHH:MM: the step is held, nothing else
                                                    checked, until then; flagged once it has come), person
                                                    (must be asked, AskUserQuestion naming the id, since the step last changed).
                                                    A wait writes its own Status entry; --next "<text>" writes the Next line too
                                                    A MACHINE WAIT COUNTS ONLY WHILE A RUNNING STEP HOLDS THE MACHINE (its machine field, a need of
                                                    it, or a job it owns there, its watch live): a wait on an idle machine is shown at every wake
                                                    and in running/show, with one use line per machine, and blocks the turn (turn-end.py) until the
                                                    step is set pending or the wait is said again with this command
  python3 plans.py needs <name> <id> <res>[,<res>]   what a step needs to be worked: person, or a resource the project file
                                                    names (RESOURCES). turn-end.py's idle check: EVERY pending or not-running
                                                    step whose needs are free blocks a turn end; each free resource goes to one
                                                    plan, by the project's PRIORITY; a waiting step is checked by its "waits"
  python3 plans.py round <name> <id> [off]           a step that is a ROUND (a recording or training round) holds its machine
                                                    (ROUND_MACHINES) alone while it runs: no OTHER step holding the same machine
                                                    is set running until it ends; "off" clears it
  python3 plans.py paths <name> <id> <path>[,<path>...] | none   what a step MADE on disk, a path under the root (".workbench/x"),
                                                    or with the project's prefix (PATH_PREFIX) elsewhere. --add appends
  python3 plans.py session <name>                   SESSIONS SIDE BY SIDE (the person 2026-12-21): this session takes a name (kept in
                                                    sessions.json against the app's host session id, so a context reset keeps it);
                                                    no name: 'main'. A plan's owner is the session that made it ('main' if none)
  python3 plans.py sessions                         every session name, its open plans, * on this one
  python3 plans.py own <name> [<session>]           the plan moves to a session (default this one): only its owner's Stop hook
                                                    and wake read it
  python3 plans.py wake [--max <min>] [--session <s>]  THE LOOP'S WAKE (only this session's plans; --session names it in ps for the Stop hook): run with Bash run_in_background, it returns when the work
                                                    changes, so the harness wakes the session to go on: a running step of an
                                                    active plan whose watched process ended, whose log went quiet past its
                                                    quiet minutes, or <max> minutes (default 50) for a fresh look. turn-end.py
                                                    blocks a turn end while steps run and no wake is armed
  python3 plans.py adopt <PLAN-name.md>             a plan file written in the plans folder moves to where the plan files
                                                    live (beside the ledgers, through a link) and is linked back; turn-end.py blocks a turn
                                                    end while a PLAN-*.md there is not adopted
  python3 plans.py export                           plans.json again"""
import glob, json, os, re, sys, time

# (THE TOOLS AND THE PLANS ARE APART: this file, turn-end.py and wt.sh live in The Plan's bin/; the plans folder may link
# its plans/ into a repository's folder, where turn-end.py records the plan files on their own ref when they change.)
REPO = os.path.dirname(os.path.realpath(__file__))
# (THE PLANS FOLDER: PLANS_DIR names it; by default it is .workbench beside the folder this tool's repository sits in, as it
# always was. It holds plans/ (the ledgers), plans.json, scratch/briefs/. Its parent is the root every relative log path and
# .worktrees/ are read under. A test points PLANS_DIR at a temporary folder and touches nothing else.)
WB = os.path.abspath(os.environ.get('PLANS_DIR') or os.path.join(os.path.dirname(os.path.dirname(REPO)), '.workbench'))
ROOT = os.path.dirname(WB)
LEDGERS = os.path.join(WB, 'plans')
# (WHERE THE PLAN FILES LIVE (PLAN-<name>.md, done/): beside the ledgers, resolved through a link: when plans/ links into a
# repository's folder, the generated .md files are written there and linked back into the plans folder)
HOME = os.path.dirname(os.path.realpath(LEDGERS))
OUT = os.path.join(WB, 'plans.json')
# (THE PROJECT FILE: what one project adds - its machines, its guard, its own kinds of owned thing, its brief rules, its
# commands - in <plans folder>/plan_project.py or PLANS_PROJECT; projectfile.py says how. None: those features are off)
sys.path.insert(0, REPO)
import projectfile
PROJECT = projectfile.load(WB)
_pj = lambda name, default=None: projectfile.get(PROJECT, name, default)
PLAN_STATES = ('draft', 'confirmed', 'running', 'paused', 'done', 'shelved')
STEP_STATUSES = ('pending', 'running', 'waiting', 'blocked', 'done', 'dropped')
RESOURCES = tuple(_pj('RESOURCES') or ('person',))   # (what a step can need or wait on; the person always)
ROUND_MACHINES = tuple(_pj('ROUND_MACHINES') or ())   # (machines a step marked as a round holds alone while it runs)
SKIP = {'PLAN.md', 'PLAN-TEMPLATE.md'}


def die(msg):
    sys.exit('plans.py: ' + msg)


def route_warning():
    """(THE ROUTE CHECK AT HAND-OFF: bin/route.sh --check-only says in one line whether the local coder's route is ready.
    None when it is; else the line route.sh printed. It reads no plan and writes nothing.)"""
    import subprocess
    try:
        r = subprocess.run(['bash', os.path.join(REPO, 'route.sh'), '--check-only'], capture_output=True, text=True, timeout=20,
                           env=dict(os.environ, PLANS_DIR=WB))
    except Exception as e:
        why = str(e).strip().splitlines()
        return 'ROUTE NOT READY: route.sh --check-only could not run: ' + (why[0] if why else type(e).__name__)
    if r.returncode == 0: return None
    text = (r.stdout or r.stderr or '').strip()
    return text.splitlines()[0] if text else 'ROUTE NOT READY: route.sh --check-only gave no line'


def warn_plan_route(L):
    """(THE SAME WARNING WHEN A PLAN IS SHOWN OR STARTED, not only at hand-off: a step still open for the local coder and the route
    is not ready: one line on stderr, at most once per command. Warning only: exit code and stdout are untouched.)"""
    if any('coder' in (s.get('needs') or []) and s.get('status') not in ('done', 'failed') for s in L.get('steps') or []):
        w = route_warning()
        if w: print('WARNING: ' + w + ' (this plan has steps for the local coder; open the route before they run)', file=sys.stderr)


def nums():
    """{number: plan name} over every ledger that has one"""
    out = {}
    for lp in glob.glob(os.path.join(LEDGERS, '*.json')):
        L = json.load(open(lp))
        if L.get('num'): out[int(L['num'])] = L['plan']
    return out


def named(name):
    """a plan's name from its name or its number"""
    if re.fullmatch(r'\d+', name or ''):
        n = nums().get(int(name))
        if not n: die(f'no plan is number {name}: python3 plans.py lists them')
        return n
    return name


def path(name):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', name): die(f'"{name}" is not a plan name (PLAN-<name>.md)')
    return os.path.join(LEDGERS, name + '.json')


def load(name):
    p = path(name)
    if not os.path.exists(p): die(f'no ledger for {name}: python3 plans.py new {name}')
    return json.load(open(p))


def set_line(body, key, value):
    """the plan's "<key>: <value>" line in its words, replaced where it is, else put after any lines like it at the top"""
    lines = (body or '').split('\n'); line = f'{key}: {value}'
    for i, x in enumerate(lines):
        if x.startswith(key + ':'): lines[i] = line; return '\n'.join(lines)
    i = 0
    while i < len(lines) and re.match(r'^(Confirmed|Confirmed \(revision\)|Repos|Known untracked|Known changed): ', lines[i]): i += 1
    return '\n'.join(lines[:i] + [line] + lines[i:])


def loop_ready(n):
    """plan-check.sh's findings for the plan as it is on disk now (empty: ready for the loop)"""
    import subprocess
    r = subprocess.run(['bash', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'plan-check.sh'), n], capture_output=True, text=True,
                       env=dict(os.environ, PLANS_DIR=WB))
    return '' if r.returncode == 0 else (r.stdout + r.stderr).strip()


def save(L):
    L['updated'] = time.time()
    if not L.get('num'): L['num'] = max([k for k, v in nums().items() if v != L['plan']] or [0]) + 1
    os.makedirs(LEDGERS, exist_ok=True)
    L['md_sha'] = write_md(L)
    p = path(L['plan']); tmp = f'{p}.{os.getpid()}.tmp'
    json.dump(L, open(tmp, 'w'), indent=1, ensure_ascii=False)
    os.replace(tmp, p)
    export()


# (A WAIT ON A TIME, the person 2026-12-19: steps held until a usage reset at 03:00 UTC had no wait the Stop hook could test - a
#  wait on their machine was flagged "free now" every turn. until:<time> holds the step until then: before it, nothing else it waits
#  on is checked and no free machine is handed to it; once it has come, the Stop hook and the wake say its wait is over. The time is
#  UTC: HH:MM (the next one), or YYYY-MM-DDTHH:MM[Z]; it is stored as until:YYYY-MM-DDTHH:MMZ.)
def until_norm(x):
    """'until:<time>' -> 'until:YYYY-MM-DDTHH:MMZ', or None where x is not a time wait it can read"""
    from datetime import datetime, timedelta, timezone
    m = re.fullmatch(r'until:(?:(\d{4}-\d{2}-\d{2})T)?(\d{1,2}):(\d{2})Z?', x or '')
    if not m: return None
    h, mi = int(m.group(2)), int(m.group(3))
    if h > 23 or mi > 59: return None
    now = datetime.now(timezone.utc)
    if m.group(1):
        try: t = datetime.strptime(m.group(1), '%Y-%m-%d').replace(hour=h, minute=mi, tzinfo=timezone.utc)
        except ValueError: return None
    else:
        t = now.replace(hour=h, minute=mi, second=0, microsecond=0)
        if t <= now: t += timedelta(days=1)
    return 'until:' + t.strftime('%Y-%m-%dT%H:%MZ')


def until_at(st):
    """the epoch a step's until: wait comes at, or None where it has none"""
    from datetime import datetime, timezone
    for x in st.get('waits') or []:
        if x.startswith('until:'):
            try: return datetime.strptime(x[6:], '%Y-%m-%dT%H:%MZ').replace(tzinfo=timezone.utc).timestamp()
            except ValueError: return None
    return None


def held_until(st):
    """True while a step waits on a time still to come"""
    t = until_at(st)
    return t is not None and time.time() < t


def wait_on(on, flag='wait on'):
    """the waits a command was given, checked, with any until: made absolute"""
    out = []
    for x in on:
        if x.startswith('until:'):
            n = until_norm(x)
            if not n: die(f'{flag} until:<time> is until:HH:MM or until:YYYY-MM-DDTHH:MM (UTC), not "{x}"')
            out.append(n)
        elif x in RESOURCES or re.fullmatch(r'plan:[a-z0-9-]+|[a-z0-9-]+:[A-Za-z0-9-]+', x): out.append(x)
        else: die(f'{flag} is {" | ".join(RESOURCES)} | <plan>:<step> | plan:<plan> | until:<time>, not "{x}"')
    return out


def step(L, sid):
    for s in L['steps']:
        if s['id'].lower() == sid.lower(): return s
    die(f'{L["plan"]} has no step "{sid}" (its steps: {", ".join(s["id"] for s in L["steps"]) or "none"})')


def opts(a, names):
    """--name value pairs out of a, the rest left in order"""
    got, rest, i = {}, [], 0
    while i < len(a):
        if a[i].startswith('--') and a[i][2:] in names and i + 1 < len(a): got[a[i][2:]] = a[i + 1]; i += 2
        else: rest.append(a[i]); i += 1
    return got, rest


# ---- ONE JSON PER PLAN: the ledger holds the plan whole: its title, its words
# ("body", the markdown under the title, kept as written), its steps, its Status log ("log": {"t": "HH:MM", "at": <epoch>,
# "text"}) and its Next. PLAN-<name>.md is GENERATED from it on every save (and plans.py md <name> prints it); a hand edit to
# the .md is taken back in with plans.py absorb <name>, and turn-end.py flags an .md that no longer matches what was generated.

GEN_MARK = '<!-- generated by plans.py from plans/{n}.json: edit it, then python3 plans.py absorb {n} -->'
ENTRY = re.compile(r'^(\d{1,2}:[0-9x]{2}(?:-\d{1,2}:[0-9x]{2})?)\s+(.*)$', re.S)


def parse_md(text):
    """(title, body, log entries, next) out of a plan's markdown, the generated form or one written by hand"""
    lines = text.rstrip('\n').split('\n')
    title = lines[0].lstrip('# ').strip() if lines else ''
    rest = [l for l in lines[1:] if not l.startswith('<!-- generated by plans.py')]
    st = next((i for i, l in enumerate(rest) if l.startswith('## Status')), None)
    body_l, sec = (rest, []) if st is None else (rest[:st], rest[st + 1:])
    # (the generated Progress section is the ledger's steps, never words: dropped on the way back in)
    out, skip = [], False
    for l in body_l:
        if l.startswith('## '): skip = l.startswith('## Progress')
        if not skip: out.append(l)
    body = '\n'.join(out).strip('\n')
    log, nxt, cur, mode = [], [], None, 'log'
    for l in sec:
        if l.startswith('## Next'): mode, cur = 'next', None; continue
        if l.startswith('Next:'): nxt.append(l[5:].strip()); mode, cur = 'nextline', None; continue
        if mode == 'nextline' and not l.startswith('  '): mode = 'log'   # (a "Next:" paragraph ends at its first unindented line)
        if not l.strip(): cur = None if mode == 'log' else cur; continue
        if l.startswith('- ') or (mode == 'log' and re.match(r'^[A-Z0-9]', l)):
            mode = 'log'; cur = [l[2:].strip() if l.startswith('- ') else l.strip()]; log.append(cur); continue
        if l.startswith('  ') and mode == 'nextline': nxt.append(l.strip()); continue
        if mode == 'next': nxt.append(l.strip()); continue
        if cur is not None: cur.append(l.strip()); continue
        cur = [l.strip()]; log.append(cur)
    entries = []
    for e in log:
        text = '\n'.join(e); m = ENTRY.match(text)
        entries.append({'t': m.group(1), 'text': m.group(2)} if m else {'t': '', 'text': text})
    return title, body, entries, ' '.join(x for x in nxt if x)


GLYPHS = {'done': 'x', 'running': '>', 'waiting': '~', 'blocked': '!', 'pending': ' ', 'dropped': '-'}


def gen_md(L):
    n = L['plan']; out = [(f"# {L['num']}. " if L.get('num') else '# ') + (L.get('title') or 'PLAN-' + n)]
    if L.get('body'): out += ['', L['body']]
    if L.get('rules') or L.get('order'):
        out += ['', f'## Rules (generated: plans.py rule {n} "<words>")']
        out += [f"{i}. {r['date']}: \"{r['words']}\"" for i, r in enumerate(L.get('rules') or [], 1)]
        if L.get('order'):
            out.append(f"- Standing order: {', '.join(L['order'])}" + (f" (paid spend cap ${L['spend_cap']:g} a step)" if L.get('spend_cap') else ''))
    if L.get('steps'):
        out += ['', f"## Progress (generated: plans.py show {n})"]
        for s in L['steps']:
            out.append(f"- [{GLYPHS.get(s['status'], '?')}] {s['id']}: {s['step']}" + (f" ({s['status']})" if s['status'] not in ('done', 'pending') else '')
                       + (f" [{s['commit']}]" if s.get('commit') else '') + (f" - {s['note']}" if s.get('note') else ''))
            if s.get('detail'): out += ['  ' + x for x in s['detail'].split('\n')]
    out += ['', '## Status']
    for e in L.get('log') or []:
        t = e['text'].split('\n')
        out.append('- ' + (e['t'] + ' ' if e.get('t') else '') + t[0]); out += ['  ' + x for x in t[1:]]
    if L.get('next'): out += ['', '## Next', L['next']]
    out += ['', GEN_MARK.format(n=n)]
    return '\n'.join(out) + '\n'


def md_path(L):
    """where its generated .md lives: beside the ledgers (HOME; done/ for a finished plan's file), linked from the plans folder"""
    f = L.get('file') or f"PLAN-{L['plan']}.md"
    return os.path.join(HOME, f)


def write_md(L):
    import hashlib
    text = gen_md(L); p = md_path(L)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f'{p}.{os.getpid()}.tmp'; open(tmp, 'w', encoding='utf-8').write(text); os.replace(tmp, p)
    link = os.path.join(WB, L.get('file') or os.path.basename(p))
    if '/' not in (L.get('file') or '') and not os.path.lexists(link): os.symlink(p, link)
    return hashlib.sha1(text.encode()).hexdigest()


def absorb(L, text):
    """the .md's words back into the ledger: title, body, log and Next; the steps stay the ledger's"""
    title, body, entries, nxt = parse_md(text)
    old = {(e.get('t', ''), e['text']): e.get('at') for e in L.get('log') or []}
    L['title'], L['body'] = re.sub(r'^\d+\. ', '', title or ''), body   # (the generated heading leads with the number)
    L['log'] = [dict(e, **({'at': old[(e['t'], e['text'])]} if old.get((e['t'], e['text'])) else {})) for e in entries]
    if nxt and nxt != L.get('next'):
        if not L.get('next'): L['next'] = nxt
        elif nxt not in L['next']: L['log'].append({'t': '', 'text': 'Next (from the markdown, before the ledger): ' + nxt})


def facts(L):
    """what the Plans tab reads from a plan's words (once read from the .md, now from the ledger)"""
    head = (L.get('body') or '').split('\n')[:12]
    conf = next((l[len('Confirmed:'):].strip() for l in head if l.startswith('Confirmed:')), '')
    lg = L.get('log') or []
    return {'title': L.get('title', ''), 'confirmed': conf, 'latest': ((lg[-1].get('t', '') + ' ') if lg and lg[-1].get('t') else '').lstrip()
            + (lg[-1]['text'].replace('\n', ' ')[:600] if lg else ''), 'md_next': ''}


def ready_to_close(L):
    """every step done or dropped (and one done), the plan not yet closed: it waits only for plans.py state <plan> done|shelved"""
    st = [s['status'] for s in L.get('steps') or []]
    return L.get('state') in ('confirmed', 'running', 'paused') and 'done' in st and all(x in ('done', 'dropped') for x in st)


def finished_at(L):
    """when a closed plan finished: its own finished_at, else (an older ledger) the time of its last log entry, else its last change"""
    if L.get('state') not in ('done', 'shelved'): return None
    return L.get('finished_at') or max([e.get('at') or 0 for e in L.get('log') or []] + [0]) or L.get('updated', 0)


def export_rank(p):
    """the dashboard's order: running with a step running, running otherwise (waiting), ready to close, the rest held
    (confirmed, paused, draft), then done and shelved (newest finished first)"""
    if p['state'] in ('done', 'shelved'): return (4, -p['finished_at'])
    if p['ready_to_close']: return (2, -p['updated'])
    run = p['state'] == 'running'
    return ((0 if p['count']['running'] else 1) if run else 3, -p['updated'])


JOBS = os.path.join(WB, 'jobs.json')


def job_owns():
    """every <kind>:<what> a registered standing job owns (jobs.json, plans.py job add --owns): hygiene counts these owned"""
    return {r for j in jobs_load() for r in j.get('owns') or []}


def jobs_load():
    try: return json.load(open(JOBS))
    except (OSError, ValueError): return []


def tail_line(path, size=8192):
    """the newest non-empty line of a log, one line, cut at 240 characters; '' when it cannot be read"""
    try:
        with open(path, 'rb') as f:
            f.seek(0, 2); f.seek(max(0, f.tell() - size)); lines = f.read().decode('utf-8', 'replace').splitlines()
    except OSError: return ''
    for l in reversed(lines):
        if l.strip(): return ' '.join(l.split())[:240]
    return ''


def url_ok(url, timeout=2.0):
    """does a health address answer 2xx within the timeout"""
    import urllib.request
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r: return 200 <= r.status < 300
    except Exception: return False


def background(ps=None, now=None, procs=None):
    """THE STATE CARD (the person, 2026-12-18: "a card on top of plan called state that express all ongoing background tasks, what
    their purpose is, and what plan step they are associated with"). One row per thing running in the background:
      agent    a subagent working steps (agent_id recorded at launch, no agent-ended yet), grouped by agent: every step it holds
      process  a running step watched by a process regex (no agent): live when the regex matches a process
      job      a standing job registered with `plans.py job add` (a model server, a tunnel): live by its --check regex, or unknown
      wake     the plan wake loop itself (plans.py wake), when one runs
    Each row: kind, id, what (its purpose), steps [{plan, id, step, status}], machine, since, log, last (the log's newest line),
    log_at, live (true, false, or null when it cannot be checked from here)."""
    import subprocess
    fx = os.environ.get('PLANS_PS_FILE')   # (a fixed process list, 'pid etime command' a line: the examples and the screenshots)
    if fx and procs is None:
        procs = []
        for l in open(fx).read().splitlines():
            f = l.split(None, 2)
            if len(f) == 3 and f[0].isdigit(): procs.append((int(f[0]), etime_s(f[1]), f[2]))
        if ps is None: ps = '\n'.join(c for _, _, c in procs)
    if ps is None: ps = subprocess.run(['ps', '-axo', 'command='], capture_output=True, text=True).stdout
    now = now or time.time()
    rows, agents = [], {}
    for lp in sorted(glob.glob(os.path.join(LEDGERS, '*.json'))):
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        if L.get('state') in ('done', 'shelved'): continue
        for st in L.get('steps') or []:
            ref = {'plan': L['plan'], 'num': L.get('num'), 'id': st['id'], 'step': st.get('step', ''), 'status': st.get('status', '')}
            aid = st.get('agent_id')
            if aid and not st.get('agent_ended'):
                r = agents.setdefault(aid, {'kind': 'agent', 'id': aid, 'what': '', 'steps': [], 'machine': '', 'since': 0, 'log': '', 'live': None})
                r['steps'].append(ref)
                r['since'] = min(x for x in (r['since'], st.get('agent_at') or 0) if x) if (r['since'] or st.get('agent_at')) else 0
                if not r['log'] and st.get('log'): r['log'] = st['log']
                if not r['machine']: r['machine'] = st.get('machine') or ','.join(st.get('needs') or [])
            elif st.get('status') == 'running' and st.get('watch'):
                try: live = bool(re.search(st['watch'], ps))
                except re.error: live = None
                rows.append({'kind': 'process', 'id': f"{L['plan']}:{st['id']}", 'what': st.get('step', ''), 'steps': [ref],
                             'machine': st.get('machine') or ','.join(st.get('needs') or []), 'since': st.get('at') or 0,
                             'log': st.get('log', ''), 'live': live})
    for r in agents.values():
        # (THE CARD IS LIVE WORK ONLY (the person, 2026-12-19: "the point of state is live ... what's currently ongoing"): an agent
        #  whose every step is closed is finished, whether or not its end was recorded; it used to stay a day and the card read 53)
        if all(s['status'] in ('done', 'dropped') for s in r['steps']): continue
        open_ = [s for s in r['steps'] if s['status'] not in ('done', 'dropped')] or r['steps']
        r['what'] = '; '.join(s['step'] for s in open_)[:400]
        rows.append(r)
    for j in jobs_load():
        live = None
        if j.get('check'):
            try: live = bool(re.search(j['check'], ps))
            except re.error: live = None
        if j.get('url') and live is not False:
            # (A JOB ON ANOTHER MACHINE (the Halo's coding model): the Mac cannot see its process, but can ask it. --url is a health
            #  address reached from here (a tunnel's local port): live when it answers 2xx within 2 s, not live when it does not)
            live = url_ok(j['url'])
        rows.append({'kind': 'job', 'id': j['name'], 'what': j.get('what', ''), 'machine': j.get('machine', ''), 'since': j.get('since') or 0,
                     'log': j.get('log', ''), 'live': live,
                     'steps': [{'plan': j['plan'], 'id': j.get('step', ''), 'step': '', 'status': ''}] if j.get('plan') else []})
    # (SHELL TASKS (the person, 2026-12-18: "the board shows 5 but the Claude app shows 11"): a session's background shell - a wait
    #  loop, a long run - is a process started through the session's shell snapshot. Each is a row with its command, linked to the
    #  running step whose log it names. STALE when it can never end: a wait on pgrep -f whose pattern is in its own command line
    #  (it always finds itself; seven such loops sat 3 to 29 h today), or a wait loop older than 6 h)
    if procs is None:
        procs = []
        for l in subprocess.run(['ps', '-axo', 'pid=,etime=,command='], capture_output=True, text=True).stdout.splitlines():
            f = l.split(None, 2)
            if len(f) == 3: procs.append((int(f[0]), etime_s(f[1]), f[2]))
    logs = {}
    for lp in sorted(glob.glob(os.path.join(LEDGERS, '*.json'))):
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        for st in L.get('steps') or []:
            if st.get('status') == 'running' and st.get('log'):
                logs[st['log']] = {'plan': L['plan'], 'num': L.get('num'), 'id': st['id'], 'step': st.get('step', ''), 'status': 'running'}
    mine, x = set(), (1 if fx else os.getpid())   # (the shell running this very export is not a background task)
    while x > 1 and x not in mine:
        mine.add(x)
        try: x = int(subprocess.run(['ps', '-o', 'ppid=', '-p', str(x)], capture_output=True, text=True).stdout.strip() or 1)
        except ValueError: break
    for pid, age, cmd in procs:
        if 'shell-snapshots/snapshot-bash-' not in cmd or pid in mine: continue
        m = re.search(r"eval '(.*)' < /dev/null", cmd, re.S) or re.search(r'eval (.*)', cmd, re.S)
        body = (m.group(1) if m else cmd).replace("'\"'\"'", "'")
        if re.search(r'plans\.py wake', body): continue  # (the wake has its own row)
        selfmatch = any(p in body for p in re.findall(r'pgrep -f[l]* "([^"]+)"', body))
        loop = bool(re.search(r'\b(until|while)\b', body))
        stale = ('never ends: it waits on pgrep -f for a pattern in its own command line, so it always finds itself' if selfmatch and loop
                 else f'a wait loop running {age // 3600} h' if loop and age > 6 * 3600 else '')
        steps = [s for lg, s in logs.items() if lg and lg in body]
        rows.append({'kind': 'shell', 'id': f'pid {pid}', 'what': ' '.join(body.split())[:300], 'steps': steps, 'machine': 'this machine',
                     'since': now - age, 'log': '', 'live': True, 'stale': stale})
    if re.search(r'plans\.py wake', ps):
        rows.append({'kind': 'wake', 'id': 'wake', 'what': 'Wakes the agent when a step ends, a machine frees for a waiting step, '
                     'or a watched log goes quiet', 'steps': [], 'machine': 'this machine', 'since': 0, 'log': '', 'live': True})
    for r in rows:
        if r.get('log'):
            p = r['log'] if os.path.isabs(r['log']) else os.path.join(ROOT, r['log'])
            r['last'] = tail_line(p)
            try: r['log_at'] = os.path.getmtime(p)
            except OSError: r['log_at'] = 0
            # (an agent is a session, not a process the Mac can see: it reads live while its log moved in the last hour)
            if r['kind'] == 'agent' and r['log_at'] and now - r['log_at'] < 3600: r['live'] = True
    order = {'agent': 0, 'process': 1, 'shell': 2, 'job': 3, 'wake': 4}
    rows.sort(key=lambda r: (order.get(r['kind'], 9), -(r.get('since') or 0)))
    return rows


def export():
    plans = []
    for lp in sorted(glob.glob(os.path.join(LEDGERS, '*.json'))):
        L = json.load(open(lp)); n = L['plan']
        steps = L.get('steps', [])
        count = {k: sum(1 for s in steps if s['status'] == k) for k in STEP_STATUSES}
        plans.append({
            'plan': n, 'num': L.get('num'), 'file': L.get('file', ''), 'ledger': True,
            'state': L.get('state', 'draft'), 'next': L.get('next', ''), 'updated': L.get('updated', 0),
            'steps': steps, 'count': count, **facts(L),
            'ready_to_close': ready_to_close(L), 'outcome': L.get('outcome', ''), 'finished_at': finished_at(L),
        })
    plans.sort(key=lambda p: (export_rank(p), p.get('num') or 1e9))
    tmp = f'{OUT}.{os.getpid()}.tmp'
    try: bg = background()
    except Exception as e: bg = [{'kind': 'error', 'id': 'state', 'what': f'the state could not be read: {type(e).__name__}: {e}'[:200], 'steps': [], 'live': None}]
    json.dump({'at': time.time(), 'plans': plans, 'background': bg}, open(tmp, 'w'), ensure_ascii=False)
    os.replace(tmp, OUT)
    return plans


def line(p):
    c = p['count']; total = sum(c.values()) - c['dropped']
    run = [s['id'] for s in p['steps'] if s['status'] == 'running']
    return (f"{p.get('num') or '-':>2}. {p['plan']:<12} {p['state']:<9} {c['done']}/{total} done" + (f", running {', '.join(run)}" if run else '')
            + (f", blocked {c['blocked']}" if c['blocked'] else '') + (f" · next: {p['next'][:90]}" if p['next'] else ''))


ACTIVE_PLANS = ('confirmed', 'running', 'paused')
MACHINES = tuple(r for r in RESOURCES if r != 'person')


def step_holds(st, m):
    """does a RUNNING step hold the machine m? its machine field, a need of it, or a job it owns there (halo:, halopath:,
    haloport: hold the halo; phone: the phone; a server: the mac). A live process its watch names is read by the caller (live)"""
    if st.get('machine') == m or m in (st.get('needs') or []): return True
    return any(k == m or (k.startswith(m) and k != m) or (m == 'mac' and k == 'server')
               for k in (r.partition(':')[0] for r in st.get('owns') or []))


# (SESSIONS SIDE BY SIDE, the person 2026-12-21: "can we accommodate multiple sessions ... so I can multitask?". A plan has an OWNER,
#  the name of the session that works it (no owner: 'main', so every plan made before this stays the first session's). A session
#  learns its name from sessions.json in the plans' folder, where `session <name>` records the app's host session id (it survives a
#  context reset) and the transcript id; PLANS_SESSION overrides; neither: 'main'. The Stop hook and the wake read only the plans
#  the calling session owns, so one session is never held for another's steps. The machines stay shared: ps sees every job)
SESSIONS = os.path.join(WB, 'sessions.json')


def sessions():
    try:
        d = json.load(open(SESSIONS))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}


def session_name(sid=None):
    """this session's name: PLANS_SESSION, else the entry in sessions.json holding this host session id or transcript id, else 'main'"""
    n = os.environ.get('PLANS_SESSION')
    if n: return n
    host = os.environ.get('CLAUDE_CODE_HOST_SESSION_ID') or ''
    sid = sid or os.environ.get('CLAUDE_CODE_SESSION_ID') or ''
    for name, e in sessions().items():
        if isinstance(e, dict) and ((host and e.get('host') == host) or (sid and e.get('session') == sid)): return name
    return 'main'


def owner_of(L):
    return L.get('owner') or 'main'


def mine(L, sid=None):
    return owner_of(L) == session_name(sid)


def all_ledgers():
    out = []
    for lp in sorted(glob.glob(os.path.join(LEDGERS, '*.json'))):
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        if L.get('state') in ACTIVE_PLANS: out.append(L)
    return out


def watch_live(ps):
    """live(st) for a running step: its watch matches a process (a subagent's step, or one with no watch, is live while running)"""
    def live(st):
        w = st.get('watch')
        if not w or st.get('agent'): return True
        try: return bool(re.search(w, ps))
        except re.error: return True
    return live


def machine_use(Ls, live=None):
    """(WHAT RUNS WHERE, 2026-12-18: five steps sat 'waits on halo' from a training run long finished while the Halo GPU idled.)
    {machine: {'running': [<plan> <id>], 'waits': [(plan, step)]}} over the active plans; a machine wait counts only while a
    RUNNING step (live) holds that machine: step_holds"""
    use = {m: {'running': [], 'waits': []} for m in MACHINES}
    for L in Ls:
        for st in L.get('steps') or []:
            if st.get('status') == 'running' and (live is None or live(st)):
                for m in MACHINES:
                    if step_holds(st, m): use[m]['running'].append(f"{L['plan']} {st['id']}")
            elif st.get('status') == 'waiting' and not held_until(st):
                for m in st.get('waits') or []:
                    if m in use: use[m]['waits'].append((L['plan'], st))
    return use


def idle_waits(Ls, live=None):
    """[(plan, step, machine)]: a step waiting on a machine that no running step holds (the wait is on nothing)"""
    use = machine_use(Ls, live)
    return [(n, st, m) for m, u in use.items() if not u['running'] for n, st in u['waits']]


def round_blocker(Ls, plan, st, live=None):
    """A ROUND HOLDS ITS MACHINE ALONE: None, or one line, when st holds a machine of ROUND_MACHINES that some OTHER step of an
    active ledger already runs there as a round (status running, "round" true, live when live is given)"""
    for m in ROUND_MACHINES:
        if not step_holds(st, m): continue
        for L in Ls:
            for o in L.get('steps') or []:
                if o.get('status') == 'running' and o.get('round') and (live is None or live(o)) \
                        and not (L['plan'] == plan and o['id'] == st['id']) and step_holds(o, m):
                    return (f"{st['id']} holds {m} and {L['plan']} {o['id']} is a round running there: a round holds the machine alone. "
                            f"Make it wait (plans.py wait {plan} {st['id']} {m} \"<why>\") or pause it")
    return None


def idle_wait_text(n, st, m):
    lab = (_pj('LABELS') or {}).get(m, 'the ' + m)
    return (f"{n} {st['id']} waits on {lab}, but nothing is running there: set it pending (plans.py set {n} {st['id']} pending) and start it, "
            f"or, if something unowned really holds {lab}, own it to a step (plans.py owns) and say the wait again (plans.py wait {n} {st['id']} {m} \"<why>\")")


def use_lines(Ls, live=None):
    """one line per machine, at each wake: what runs there (plan step), what waits on it, and which waits are on nothing"""
    out = []
    for m, u in machine_use(Ls, live).items():
        lab = (_pj('LABELS') or {}).get(m, 'the ' + m)
        w = ', '.join(f"{n} {st['id']}" for n, st in u['waits'])
        alone = m in ROUND_MACHINES and u['running'] and any(
            o.get('round') and o.get('status') == 'running' and (live is None or live(o)) and step_holds(o, m)
            for L in Ls for o in L.get('steps') or [])
        out.append(f"{lab}: " + (f"runs {', '.join(u['running'])}" if u['running'] else 'nothing runs')
                   + (' (a round: holds it alone)' if alone else '')
                   + (f"; waiting on it: {w}" + ('' if u['running'] else ' (WAITS ON NOTHING)') if w else ''))
    return out


def wake(a):
    """returns (prints why) when a watched running step of a running or confirmed plan ended or went quiet, or after --max minutes"""
    import subprocess
    mx = float(a[a.index('--max') + 1]) * 60 if '--max' in a else 50 * 60
    if '--session' in a: os.environ['PLANS_SESSION'] = a[a.index('--session') + 1]   # (the Stop hook knows a session's wake by it)
    t0 = time.time()
    me = os.path.abspath(__file__); born = os.path.getmtime(me)
    def watched():
        ps = subprocess.run(['ps', '-axo', 'command='], capture_output=True, text=True).stdout
        ps = '\n'.join(l for l in ps.splitlines() if 'plans.py wake' not in l and 'turn-end.py' not in l)
        out = {}
        for lp in glob.glob(os.path.join(LEDGERS, '*.json')):
            try: L = json.load(open(lp))
            except (OSError, ValueError): continue
            if L.get('state') not in ('running', 'confirmed') or not mine(L): continue
            for st in L.get('steps') or []:
                if st.get('status') != 'running' or not (st.get('watch') or st.get('agent')): continue
                key = f"{L['plan']} {st['id']}"
                try: out[key] = one(L, st, ps)
                except Exception as e: out[key] = f'its watch could not be read ({type(e).__name__}: {str(e)[:80]})'
        return out
    def one(L, st, ps):
        if st.get('agent_ended') and not st.get('log'): return 'its agent ended: read its report and set the step' + then_text(st)
        if st.get('agent'):
            k, why = agent_state(st, float(st.get('quiet') or 20))
            return 'running' if k == 'running' else why + then_text(st)
        if not re.search(st['watch'], ps):
            # (its log's last end line, so a failure says so: "PA18 ENDED (install failed)" woke as "its process ended")
            end = ''
            lg = st.get('log')
            if lg:
                try:
                    with open(lg if os.path.isabs(lg) else os.path.join(os.path.dirname(WB), lg), 'rb') as fh:
                        fh.seek(0, 2); fh.seek(max(0, fh.tell() - 4096))
                        ends = [l.strip() for l in fh.read().decode('utf-8', 'replace').splitlines() if re.search(r'\bENDED\b|\bFAILED\b|^Traceback', l)]
                        end = ends[-1] if ends else ''
                except OSError: pass
            return 'its process ended' + (f': "{end[:120]}"' if end else ' (its log says no end)') + then_text(st)
        lg = st.get('log')
        if lg:
            lp_ = lg if os.path.isabs(lg) else os.path.join(os.path.dirname(WB), lg)
            q = (time.time() - os.path.getmtime(lp_)) / 60 if os.path.exists(lp_) else 0
            if q > float(st.get('quiet') or 20): return f'its log quiet {int(q)} min' + then_text(st)
        return 'running'
    def problems():
        # (WHAT THE STOP HOOK WOULD HOLD THE TURN FOR, keyed so a duration in its words is not news: a machine freed beside a
        #  step waiting on it, a step that ended or stalled. The wake fires when one APPEARS that was not there when it was armed;
        #  the Halo sat free for hours on 2026-12-17 with OT3, LONGT and PKT waiting on it and nothing woke the session)
        try:
            import importlib.util
            sp = importlib.util.spec_from_file_location('turn_end_for_wake', os.path.join(REPO, 'turn-end.py'))
            te = importlib.util.module_from_spec(sp); sp.loader.exec_module(te)
            out = {}
            for x in te.idle_problems(te.ledger_view(te.work_ps())):
                m = re.match(r'([a-z0-9-]+): step ([A-Za-z0-9-]+) (needs only|STALLED|is running in its ledger|waits until|waits on ([a-z0-9:-]+))', x)
                if m: out[(m.group(1), m.group(2), m.group(3).split(',')[0])] = x
            return out
        except Exception: return {}
    def machines_now():
        # (EACH WAKE SAYS WHAT RUNS WHERE AND WHAT WAITS ON IT, so a wait on a machine that nothing uses is seen, 2026-12-18)
        try:
            import subprocess
            Ls = all_ledgers(); lv = watch_live(subprocess.run(['ps', '-axo', 'command='], capture_output=True, text=True).stdout)
            for x in use_lines(Ls, lv): print('  ' + x, flush=True)
            for n_, st_, m_ in idle_waits(Ls, lv): print('  ' + idle_wait_text(n_, st_, m_), flush=True)
        except Exception as e: print(f'  (machine use could not be read: {type(e).__name__})', flush=True)
    first = watched()
    live = {k for k, v in first.items() if v == 'running'}
    base = problems()
    g0 = bool(guard())
    print(f"WAKE armed over {', '.join(sorted(live)) or 'no running step'}; also on a machine freeing for a waiting step, a step "
          f"ending, and the swap guard changing (it {'refuses' if g0 else 'is clear'} now)", flush=True)
    machines_now()
    n = 0; held_bad = False
    while time.time() - t0 < mx:
        time.sleep(20); n += 1
        now = watched()
        changed = [f'{k}: {now.get(k, "no longer running in its ledger")}' for k in sorted(live) if now.get(k) != 'running']
        if changed: print('WAKE: ' + '; '.join(changed)); machines_now(); return
        g = guard()
        # (EDGE, NOT LEVEL: a level guard woke the session every time it was armed while the Mac paged, so the wake was left
        #  unarmed and nothing else could wake it, 2026-12-16. And only clear -> refusing, held two checks: at the floor it flipped
        #  both ways every few minutes, 2026-12-17; a machine that frees wakes through the step waiting on it, not the guard)
        bad = bool(g) and not g0
        # (AT MOST ONE GUARD WAKE AN HOUR (2026-12-17): at the floor the guard cleared and refused again every half hour while
        #  every step held back as its brief says, so each wake was a turn spent on nothing to do)
        stamp = os.path.join(WB, '.guard-woke')
        recent = os.path.exists(stamp) and time.time() - os.path.getmtime(stamp) < 3600
        if bad and held_bad and not recent:
            open(stamp, 'w').write(str(time.time()))
            print(_pj('GUARD_WAKE', 'WAKE: {g}').format(g=g)); machines_now(); return
        held_bad = bad
        if not g: g0 = False
        if n % 3 == 0:
            new = [v for k, v in problems().items() if k not in base]
            if new: print('WAKE: ' + ' | '.join(new)); machines_now(); return
        if os.path.getmtime(me) != born: print('WAKE: plans.py changed since this wake was armed: arm it again (python3 .workbench/plans.py wake)'); return
    print(f'WAKE: {int(mx / 60)} min with nothing ended: look again')


def guard():
    """the project's machine guard (a step that uses the guarded machine is not set running, and the wake fires, while it
    refuses): '' when safe or when the project has none, else why not"""
    g = _pj('guard')
    return g(sys.modules[__name__]) if g else ''


mac_guard = guard   # (its name before the project file: a caller that imports it still finds it)


def orphans():
    """HYGIENE: what is left behind that no step owns, as the project counts it ([] with no project file)"""
    o = _pj('orphans')
    return o(sys.modules[__name__]) if o else []


OWN_KINDS = tuple(_pj('OWN_KINDS') or ('server', 'worktree', 'path', 'pid'))
OWN_LABELS = {'server': '<port>', 'worktree': '<name>', 'path': '<path>', 'pid': '<pid>', **(_pj('OWN_LABELS') or {})}


def owns_match(refs, kind, name):
    """(2026-12-20, the person: a pass or agent creates Halo jobs and worktrees by itself, so a step owns a PATTERN once) does any
    ref in refs own <kind>:<name>? A ref holds the name exactly, or shell-style wildcards (* and ?, fnmatch) that match it"""
    import fnmatch
    for r in refs:
        k, _, x = r.partition(':')
        if k != kind or not x: continue
        if x == name or (any(c in x for c in '*?') and fnmatch.fnmatchcase(name, x)): return True
    return False


def owned_live(r):
    """is a resource a step owns still there? r is <kind>:<what>: server:<port> (a process listens there), worktree:<name>
    (<root>/.worktrees/<name>), path:<path> (exists here), pid:<pid>; the project file answers for its own kinds.
    (2026-12-20) A <what> with wildcards is live when any name matches: a worktree pattern when a folder in .worktrees does;
    any other kind with a pattern is not live (no such thing can be asked by pattern)"""
    import fnmatch, subprocess
    k, _, w = r.partition(':')
    wild = any(c in w for c in '*?')
    if k == 'server' and not wild:
        return bool(subprocess.run(['lsof', '-nP', f'-iTCP:{w}', '-sTCP:LISTEN', '-t'], capture_output=True, text=True).stdout.strip())
    pl = _pj('owned_live')
    if pl:
        got = pl(sys.modules[__name__], k, w)
        if got is not None: return got
    if wild:
        if k != 'worktree': return False
        wd = os.path.join(os.path.dirname(WB), '.worktrees')
        return any(fnmatch.fnmatchcase(f, w) for f in (os.listdir(wd) if os.path.isdir(wd) else []))
    if k == 'worktree':
        return os.path.isdir(os.path.join(os.path.dirname(WB), '.worktrees', w))
    if k == 'path':
        return os.path.exists(w if os.path.isabs(w) else os.path.join(os.path.dirname(WB), w))
    if k == 'pid':
        try: os.kill(int(w), 0); return True
        except (OSError, ValueError): return False
    return False


def etime_s(t):
    """ps etime ([[dd-]hh:]mm:ss) in seconds"""
    d, _, r = t.rpartition('-'); x = [int(v) for v in r.split(':')]
    while len(x) < 3: x.insert(0, 0)
    return (int(d or 0) * 24 + x[0]) * 3600 + x[1] * 60 + x[2]


def step_keys(st):
    """what a step's own processes name: its log file, the folder of that log, its brief, its worktree(s)"""
    ks = set()
    def ab(x): return x if os.path.isabs(x) else os.path.join(ROOT, x)
    if st.get('log'):
        ks.add(ab(st['log'])); d = os.path.dirname(ab(st['log']))
        # (NOT A SHARED FOLDER (2026-12-19): a log that is a Claude session's task output (<session>/tasks/<id>.output) sits in the folder
        #  that holds every background command of that session, so its folder named each live agent's wait as this step's: one fresh
        #  wait was reported under eight finished steps of two other plans. Such a step is known by its own file only)
        shared = os.path.basename(d) == 'tasks' and st['log'].endswith('.output')
        # (NOT A PARENT FOLDER (2026-12-20): a log whose folder holds any sub-folder is a shared parent - the local coder's queue
        #  log <plans>/scratch/coder/queue.log sits in scratch/coder/, whose sub-folders are one per coder step, so that folder
        #  key matched every coder step's processes: one landing script was reported as the leftover wait loop of every finished
        #  coder step whose log was queue.log. Such a step is known by its log file, its brief and its worktrees only)
        if not shared:
            try: shared = any(e.is_dir() for e in os.scandir(d))
            except OSError: pass
        if d not in ('/', ROOT, WB, os.path.join(ROOT, '.worktrees')) and not shared: ks.add(d.rstrip('/') + '/')
    if st.get('brief'):
        ks.add(ab(st['brief']))
        try: ks.update(re.findall(r'Your worktree: (\S+?)(?: \(|\. )', open(st['brief']).read()))
        except OSError: pass
    for r in st.get('owns') or []:
        if r.startswith('worktree:'): ks.add(os.path.join(ROOT, '.worktrees', r[9:]) + '/')
    return {k for k in ks if k}


def loop_snapshot(ps=None):
    """every live wait loop on the machine: [(pid, seconds alive, command, working directory)], one ps and one lsof. This process
    and its ancestors are never one"""
    import subprocess
    rows = {}
    for l in (ps if ps is not None else subprocess.run(['ps', '-axo', 'pid=,ppid=,etime=,command='], capture_output=True, text=True).stdout.splitlines()):
        f = l.split(None, 3)
        if len(f) == 4 and f[0].isdigit() and f[1].isdigit():
            try: rows[int(f[0])] = (int(f[1]), etime_s(f[2]), f[3])
            except ValueError: pass
    skip, x = set(), os.getpid()
    while x > 1 and x not in skip:
        skip.add(x); x = rows.get(x, (1,))[0]
    sleepers = {pp for pid, (pp, _, c) in rows.items() if re.match(r'(/\S*/)?sleep \d', c)}
    cands = [(pid, age, ' '.join(c.split())) for pid, (pp, age, c) in sorted(rows.items())
             if pid not in skip and not re.match(r'(/\S*/)?(sleep|ps|lsof|u?grep|pgrep|rg)\b', c) and 'plans.py' not in c and 'turn-end.py' not in c
             and (pid in sleepers or (re.search(r'\bsleep\b', c) and re.search(r'\b(until|while|for)\b', c)))]
    cwd, cur = {}, None
    if cands:
        try:
            for l in subprocess.run(['lsof', '-nP', '-d', 'cwd', '-Fpn'], capture_output=True, text=True, timeout=20).stdout.splitlines():
                if l[:1] == 'p': cur = int(l[1:])
                elif l[:1] == 'n' and cur: cwd[cur] = l[1:]
        except Exception: pass
    return [(pid, age, c, cwd.get(pid, '')) for pid, age, c in cands]


def wait_loops(st, snap=None):
    """WAIT LOOPS an agent left behind (2026-12-16: ten sat up to 40 h, each waiting for a line that never came): live processes
    whose command line or working directory names the step's log, its log's folder, its brief or its worktree, and that wait
    (a shell whose command has sleep inside until/while/for, or whose child is a sleep). [(pid, seconds alive, command)];
    one the step released (pid:<n>) is left out"""
    keys = step_keys(st)
    if not keys: return []
    gone = {r[4:] for r in st.get('released') or [] if r.startswith('pid:')}
    return [(pid, age, c) for pid, age, c, w in (snap if snap is not None else loop_snapshot())
            if str(pid) not in gone and (any(k in c for k in keys) or any((w + '/').startswith(k) for k in keys if k.endswith('/')))]


def wait_loop_text(loops):
    return '; '.join(f"pid {p} ({a // 3600}h{a % 3600 // 60:02d}m): {c[:110]}" for p, a, c in loops)


def shlex_q(x):
    import shlex
    return shlex.quote(x)


BRIEFS = os.path.join(WB, 'scratch', 'briefs')
BRIEF_RULES = list(_pj('BRIEF_RULES') or [])   # (the project's own rules, (MARK:, text), after MONITORABLE)
CODE_ROUTE = (_pj('CODE_ROUTE') or '').strip()   # (the project's cheap way to write code: a sentence, the command and when to use it)
BRIEF_MARKS = ('TIER:', 'SCOPE:', 'MONITORABLE:', 'WAITING:') + tuple(m for m, _ in BRIEF_RULES) + ('HYGIENE:', 'MEASURE:', 'PROOF:', 'LIVE CHECK:') + (('CODE ROUTE:',) if CODE_ROUTE else ()) + ('END:',)

CODE_BY = re.compile(r'code by:\s*(route|hand)\b', re.I)
LANDED = re.compile(r'\blanded\s+[0-9a-f]{7,40}\b', re.I)


def code_counts(L):
    """(route, hand): how many changes the plan's done steps say were written by the route and by hand ('code by: route|hand')"""
    c = {'route': 0, 'hand': 0}
    for s in L.get('steps') or []:
        if s.get('status') == 'done':
            for m in CODE_BY.findall(s.get('note') or ''): c[m.lower()] += 1
    return c['route'], c['hand']

# (PROOF and LIVE CHECK, the person 2026-12-17, "add both": a local model's test passed with its fix reverted (it proved nothing), and two UI
#  changes passed every test and screenshot while one of them did not work in the running app. The rule is The-Plan's; how a project checks
#  its running product is the project's LIVE_CHECK, added to the rule's sentence)
LIVE_CHECK = _pj('LIVE_CHECK') or ''
HEALTH = dict(_pj('HEALTH') or {})   # (resource -> shell command; exit 0 = usable now. The project's own checks, e.g. a CLI login)


def health(res, run=None):
    """None where res has no HEALTH check or its check passes now, else the reason: the check's last output line (or 'exit <n>')"""
    import subprocess
    cmd = HEALTH.get(res)
    if not cmd: return None
    run = run or subprocess.run
    try:
        r = run(cmd, shell=True, capture_output=True, text=True, timeout=120)
    except (subprocess.TimeoutExpired, OSError) as e:
        return f"{res}: its health check did not answer ({e.__class__.__name__})"
    if r.returncode == 0: return None
    lines = [x for x in ((r.stdout or '') + (r.stderr or '')).splitlines() if x.strip()]
    return f"{res}: " + (lines[-1][:240] if lines else f"exit {r.returncode}")
BRIEF_SCOPE = _pj('BRIEF_SCOPE') or ('you work for the session that launched you, only under {root}/, never git push. {land} '
                                     'Work files go in the folder of your log below.')


def brief_rules(plan, sid, log, machine, wt):
    """THE STANDING RULES EVERY AGENT BRIEF CARRIES (the person, 2026-12-16: "make agent briefs a plan rule enforced by plans.py").
    Each paragraph is a rule the person set that day or before; a brief without one is refused by plans.py watch --agent"""
    P = f'python3 {WB}/plans.py'
    land = (f"Your worktree: {ROOT}/.worktrees/{wt.split(':')[1]}/{wt.split(':')[0]} (branch work/{wt.split(':')[1]}). "
            f"Land with bash {WB}/wt.sh land {wt.split(':')[0]} {wt.split(':')[1]} \"<plain title>\" <body file>; "
            "landing bodies carry no plan ids and no \"the person\"; .md/.json/.yaml pass npx --yes prettier@3.10.2 --check (run --write first). "
            "Never git push; commit only on your branch.") if wt else "You have no worktree: write no code into any repository, commit nothing."
    scope = BRIEF_SCOPE.format(root=ROOT, land=land)
    extra = ''.join(f"{m} {t.format(P=P, wb=WB, root=ROOT, machine=machine, plan=plan, sid=sid, log=log)}\n" for m, t in BRIEF_RULES)
    kinds = ' | '.join(f'{k}:{OWN_LABELS.get(k, "<what>")}' for k in OWN_KINDS)
    try: Lp = load(plan)
    except SystemExit: Lp = {}
    rl = Lp.get('rules') or []
    direction = ('DIRECTION (the plan\'s rules, in the words they were given; they outrank your own defaults): '
                 + ' | '.join(f"{r['date']}: \"{r['words']}\"" for r in rl)
                 + (f" | standing order: {', '.join(Lp['order'])}" if Lp.get('order') else '')
                 + (f" | paid spend cap ${Lp['spend_cap']:g} a step: stop and report before passing it" if Lp.get('spend_cap') else '') + '\n') if rl or Lp.get('order') else ''
    return f"""
---- STANDING RULES (plan {plan}, step {sid}; written by plans.py brief) ----
SCOPE: {scope}
MONITORABLE: append a timestamped line (date -u +%Y-%m-%dT%H:%M:%SZ) to {log} at each meaningful step and at least every 15 minutes, also while a long job runs (what runs, how far, spend so far). The plan watches that file; quiet past the step's limit reads as stalled.
WAITING: a long job (a queue of plays, a benchmark, a training run, a build) runs as a script in the background that writes its own progress lines and, last, an end line (DONE, or the error). Wait on it with ONE background command that returns only when that end line or a failure appears (an until-loop on the log, or the job runner's wait), then end your turn while it runs. Never wait with repeated short checks or sleeps: every wakeup costs a whole turn of context.
{direction}{extra}RECOMMEND: a follow-up you recommend is a line of its own in your report, named so it can become a plan step; never leave one only in prose.
HYGIENE: register everything you start that outlives a command, the moment it exists: {P} owns {plan} {sid} {kinds}. Stop and remove it before you end; one that must stay is released with its reason: {P} release {plan} {sid} <kind>:<what> "<why>". The step cannot be set done while anything it owns is still there.
MEASURE: never quote a number from an unfinished run; give n and spread (se or a 95% interval); time or measure the unchanged thing twice where noise matters; say the spend.
PROOF: a fix lands with a test that fails without it: revert the fix, see the test fail, restore it, see it pass, and say so in the report; a test that passes either way proves nothing.
LIVE CHECK: a change people will see or use is checked in the running product before it lands, not only in tests or test pictures; say what you saw.{(' ' + LIVE_CHECK) if LIVE_CHECK else ''}
{('CODE ROUTE: ' + CODE_ROUTE.rstrip('.') + ". Your report says 'code by: route' or 'code by: hand, because <why>' for each change; the step cannot be set done with a landed commit and no 'code by:' in its result." + chr(10)) if CODE_ROUTE else ''}END: {P} set {plan} {sid} done "<one-line result>" (or failed "<why>"); retry once on FileNotFoundError on plans.json.tmp. Your final message is the report: plain English, numbers with n and spread, what landed (commit) or not, what you recommend next.
"""


def brief_ok(path):
    """[missing marks] of a brief file (empty when every standing rule is in it)"""
    try: t = open(path).read()
    except OSError: return list(BRIEF_MARKS)
    return [m for m in BRIEF_MARKS if m not in t]


QUIET_MAX = 60   # (minutes: a watch quieter than this cannot show a stall in time; the work writes progress lines more often)


def monitorable(o):
    """ANY ACTIVE PLAN WORK MUST BE MONITORABLE (the person, 2026-12-16): every watch carries a progress log that grows while the
    work goes on, and a quiet limit short enough that a stall shows. A final report or a worktree that only changes at the end is
    not a watch (RES and NEVR were first watched on an empty report file, and a subagent's tooling commit read as its end)"""
    if not o.get('log'):
        die('a watch needs --log <its progress log>: a file the work appends a timestamped line to at each meaningful step and at '
            'least every 15 minutes, also while a long job runs (ANY ACTIVE PLAN WORK MUST BE MONITORABLE)')
    # (A LOG PATH THAT POINTS NOWHERE (2026-12-17): four steps were watched on "scratch/<x>.log", read under the root, while the
    #  logs were in the plans folder's scratch/; each read as stalled, and the wake never watched them. A relative path is read
    #  under the root; one whose folder is not there but is under the plans folder is stored as that absolute path; else refused)
    lg = o['log']
    if not os.path.isabs(lg) and not os.path.isdir(os.path.dirname(os.path.join(ROOT, lg)) or ROOT):
        alt = os.path.join(WB, lg)
        if os.path.isdir(os.path.dirname(alt)): o['log'] = alt
        else: die(f'--log {lg}: no folder {os.path.dirname(os.path.join(ROOT, lg))} (a relative log is read under {ROOT}); give a path whose folder exists')
    if 'quiet' in o and float(o['quiet']) > QUIET_MAX:
        die(f'--quiet {o["quiet"]} is longer than {QUIET_MAX} min: a stall would not show in time. Have the work log more often '
            f'(a mirror of a remote job\'s log counts: halo/mirror.sh)')


END_LINE = re.compile(r'\b(ENDED|FAILED)\b|^\S+\s+DONE\b|^Traceback')


def log_end(lp):
    """the log's LAST line when it ends a job (ENDED, FAILED, a stamped DONE, a Traceback), else ''"""
    try:
        with open(lp, 'rb') as fh:
            fh.seek(0, 2); fh.seek(max(0, fh.tell() - 2048)); lines = fh.read().decode('utf-8', 'replace').strip().splitlines()
    except OSError: return ''
    return lines[-1].strip() if lines and END_LINE.search(lines[-1].strip()) else ''


def then_text(st):
    return f"; then: {st['then']}" if st.get('then') else ''


def launched(L, s):
    """A LAUNCH SAYS ITSELF (the person, 2026-12-17: "Plan 25 says nothing is going on now? I'm counting on you and The-Plan to
    express state well given how fast you're iterating."): three steps ran for an hour as pending/waiting because their agents were
    recorded and watched but never set running, and the Next line, older than no step change, was never flagged stale. A step whose
    agent is recorded (not ended) and watched with a log is RUNNING, set here by whichever of agent / watch --agent comes second; its
    changed time makes turn-end.py's (7) ask for a fresh Next line"""
    if s.get('status') not in ('pending', 'waiting') or not s.get('agent_id') or s.get('agent_ended') or not s.get('log'): return
    if _pj('GUARD_RESOURCE') in (s.get('needs') or []) or not s.get('needs'):
        g = guard()
        if g: print(f'{s["id"]} launched but not set running: {g}', file=sys.stderr); return
    import subprocess
    w = round_blocker(all_ledgers(), L['plan'], s, watch_live(subprocess.run(['ps', '-axo', 'command='], capture_output=True, text=True).stdout))
    if w: print(f'{s["id"]} launched but not set running: {w}', file=sys.stderr); return
    now = time.time(); s['status'] = 'running'; s['at'] = now; s.pop('waits', None)
    L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': now, 'text': f"{s['id']} running: agent {s['agent_id']}"})
    print(f'{s["id"]} running (agent {s["agent_id"]}); rewrite the Next line: plans.py next {L["plan"]} "<who runs where, what is next>"')


def agent_state(st, quiet=20):
    """(state, why) of a step a SUBAGENT works (plans.py watch <plan> <id> --agent <repo>:<branch>), the one reading the Stop hook
    and the wake share: 'ended' once the branch has a commit of its own (a subagent commits when it is done), 'quiet' when its
    worktree has not changed for `quiet` minutes, else 'running'. A subagent runs inside this session's own process, so no
    process can be watched for it; before this a scratch waiter script stood in for one, written by hand twice on 2026-12-15"""
    import subprocess
    ag = st.get('agent') or {}; repo, br, base = ag.get('repo', ''), ag.get('branch', ''), ag.get('base', 'main')
    if st.get('log'):
        # (MONITORABLE: the progress log is the pulse, and the worktree's changes count too; a commit is NOT the end - a
        #  subagent commits tooling mid-run (work/fmeasure 2026-12-16) - the subagent ends its step with plans.py set)
        lp = st['log'] if os.path.isabs(st['log']) else os.path.join(os.path.dirname(WB), st['log'])
        newest = os.path.getmtime(lp) if os.path.exists(lp) else 0
        if br and repo:
            for blk in subprocess.run(['git', '-C', repo, 'worktree', 'list', '--porcelain'], capture_output=True, text=True).stdout.split('\n\n'):
                if f'branch refs/heads/{br}' in blk:
                    wt = blk.split('\n')[0].split(' ', 1)[1]
                    if os.path.exists(wt): newest = max(newest, os.path.getmtime(wt))
        if not newest: return 'quiet', f'its log {st["log"]} is not there'
        # (A JOB THAT ENDED IS NOT RUNNING (2026-12-17): JUDGE8's training wrote "j8train2 ENDED 0" at 07:35Z and its step read as
        #  running for hours, the Halo idle beside steps waiting on it. Once the step's agent has ended (or none is recorded), the
        #  log's last line ending the job ends the step's run; while its agent lives, the agent reads its own log)
        end = log_end(lp)
        alive = st.get('agent_id') and not st.get('agent_ended')
        if end and not alive: return 'ended', f'its job ended: "{end[:100]}"'
        q = (time.time() - newest) / 60
        if q > quiet: return 'quiet', f'its log has not grown for {int(q)} min'
        return 'running', ''
    git = lambda *x, cwd=repo: subprocess.run(['git', '-C', cwd, *x], capture_output=True, text=True).stdout.strip()
    done = git('log', '--format=%h %s', '-1', f'{base}..{br}')
    if done: return 'ended', f'it committed: "{done[:100]} ENDED"'
    wt = ''
    for blk in git('worktree', 'list', '--porcelain').split('\n\n'):
        if f'branch refs/heads/{br}' in blk: wt = blk.split('\n')[0].split(' ', 1)[1]
    if not repo or not br: return 'gone', 'a subagent step with no worktree is watched on its progress log (--log)'
    if not wt or not os.path.exists(wt): return 'gone', f'no worktree has {br} and it has no commit'
    newest = os.path.getmtime(wt)
    for f in git('status', '--porcelain', '--untracked-files=all', cwd=wt).splitlines():
        fp = os.path.join(wt, f[3:].split(' -> ')[-1])
        if os.path.exists(fp): newest = max(newest, os.path.getmtime(fp))
    q = (time.time() - newest) / 60
    if q > quiet: return 'quiet', f'its worktree has not changed for {int(q)} min'
    return 'running', ''


READ_ONLY = ('wake', 'sessions', 'rules', 'show', 'md', 'export', 'running', 'inuse', 'log-tail') + tuple(_pj('READ_ONLY_COMMANDS') or ())


def lock():
    """DURABILITY (the person, 2026-12-16: "add other updates to plans.py ... relevant to durability of plan execution"): ONE WRITER
    AT A TIME. Several agents and this session write the ledgers at once; two that load, change and save each keep only their own
    change (a lost update), and two that shared one .tmp name failed with FileNotFoundError (the 'retry once' in every brief). An
    exclusive lock on plans/.lock is held from the command's load to its save; a reader takes none"""
    import fcntl
    os.makedirs(LEDGERS, exist_ok=True)
    fh = open(os.path.join(LEDGERS, '.lock'), 'w')
    t0 = time.time()
    while True:
        try: fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB); return fh
        except BlockingIOError:
            if time.time() - t0 > 60: die('the plans are locked by another writer for over 60 s: try again')
            time.sleep(0.2)


def step_spend(s):
    """total usd of a step's spend entries"""
    return sum(float(e.get('usd') or 0) for e in s.get('spend') or [])


def spend_cmd(a):
    """SPEND PER STEP: spend <plan> <id> <usd> [--tokens N] [--model M] appends an entry (an agent, its Haiku calls and a rerun are
    each one); spend <plan> --day [YYYY-MM-DD] prints the day's total by model and the mean per done step"""
    use = 'spend <plan> <id> <usd> [--tokens N] [--model M]  |  spend <plan> --day [YYYY-MM-DD]'
    if not a: die(use)
    if '--day' in a:
        i = a.index('--day'); day = a[i + 1] if len(a) > i + 1 else time.strftime('%Y-%m-%d')
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', day): die(use)
        L = load(a[0]); by, per = {}, {}
        for s in L['steps']:
            for e in s.get('spend') or []:
                if time.strftime('%Y-%m-%d', time.localtime(e.get('at') or 0)) != day: continue
                m = e.get('model') or 'unknown'; by[m] = by.get(m, 0) + float(e.get('usd') or 0)
                if s.get('status') == 'done': per[s['id']] = per.get(s['id'], 0) + float(e.get('usd') or 0)
        print(f"{L['plan']} {day}: ${sum(by.values()):.2f} in total")
        for m, v in sorted(by.items(), key=lambda x: -x[1]): print(f"  {m}: ${v:.2f}")
        print(f"  mean per done step: " + (f"${sum(per.values()) / len(per):.2f} over {len(per)} done step(s) with spend" if per else 'no done step has spend that day'))
        return
    o, a = opts(a, {'tokens', 'model'})
    if len(a) != 3: die(use)
    try: usd = float(a[2].lstrip('$')); tok = int(o['tokens']) if o.get('tokens') else None
    except ValueError: die(use)
    if usd < 0: die('spend is not negative')
    L = load(a[0]); s = step(L, a[1])
    e = {'usd': usd, 'at': time.time()}
    if tok is not None: e['tokens'] = tok
    if o.get('model'): e['model'] = o['model']
    s.setdefault('spend', []).append(e); save(L)
    print(f"{s['id']}: spend ${step_spend(s):.2f} over {len(s['spend'])} entr{'y' if len(s['spend']) == 1 else 'ies'}")


def main(a):
    _held = lock() if a and a[0] not in READ_ONLY else None
    if a and a[0] == 'wake': wake(a[1:]); return
    if a and a[0] == 'spend':
        spend_cmd(a[1:]); return
    if a and a[0] == 'agent-ended':
        # (its report arrived: every step that agent works is marked, and a step it leaves running says so to the wake and the Stop hook)
        if len(a) < 2: die('agent-ended <agent id> ["<what it reported>"]')
        hit, left = [], []
        for lp in sorted(glob.glob(os.path.join(LEDGERS, '*.json'))):
            L = json.load(open(lp)); ch = False
            for st in L.get('steps') or []:
                if st.get('agent_id') == a[1] and not st.get('agent_ended'):
                    st['agent_ended'] = time.time(); ch = True; hit.append(f"{L['plan']} {st['id']} ({st['status']})")
                    wl = wait_loops(st)
                    if wl: left.append(f"WAIT LOOPS LEFT by {L['plan']} {st['id']}: {wait_loop_text(wl)}: stop them (kill <pid>), or release one: plans.py release {L['plan']} {st['id']} pid:<n> \"<why>\"")
                    L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': time.time(),
                                                    'text': f"{st['id']}: its agent ended" + (f": {a[2][:200]}" if len(a) > 2 else '')})
            if ch: save(L)
        print('agent ended; its steps: ' + (', '.join(hit) or 'none recorded'))
        for l in left: print(l)
        return
    if a and a[0] == 'job':
        # (A STANDING JOB on the state card: something that runs for hours and belongs to no one agent - a model server, a tunnel.
        #  job add <name> "<what it is for>" [--plan P] [--step S] [--machine M] [--check "<process regex>"] [--url <health address>] [--owns "<kind>:<what> ..."] [--log <path>]; job rm <name>; job)
        J = jobs_load()
        if len(a) == 1:
            for j in J: print(f"{j['name']}: {j.get('what', '')}" + (f" ({j['plan']} {j.get('step', '')})" if j.get('plan') else ''))
            if not J: print('no standing jobs')
            return
        if a[1] == 'rm' and len(a) > 2:
            J = [j for j in J if j['name'] != a[2]]
        elif a[1] == 'add' and len(a) > 3 and a[3].strip():
            jo = dict(zip(a[4::2], a[5::2]))
            bad = [k for k in jo if k not in ('--plan', '--step', '--machine', '--check', '--log', '--url', '--owns')]
            if bad or len(a[4:]) % 2: die('job add <name> "<what>" [--plan P] [--step S] [--machine M] [--check "<regex>"] [--log <path>]')
            if '--check' in jo:
                try: re.compile(jo['--check'])
                except re.error as e: die(f'--check is not a regex: {e}')
            # (--owns "<kind>:<what> ...": what the job holds (a server:<port>, a halo:<job>), so hygiene counts it owned while
            #  the job is registered, as a running step's owns are; the person, 2026-12-18: "Yes" to JOBSOWNED)
            ow = jo.pop('--owns', '').split()
            if any(':' not in x for x in ow): die('--owns takes "<kind>:<what> ...", e.g. --owns "server:8952 halo:qwen4-omp2"')
            J = [j for j in J if j['name'] != a[2]] + [{'name': a[2], 'what': a[3], 'since': time.time(),
                                                        **{k[2:]: v for k, v in jo.items()}, **({'owns': ow} if ow else {})}]
        else: die('job add <name> "<what it is for>" [--plan P] [--step S] [--machine M] [--check "<regex>"] [--log <path>] | job rm <name> | job')
        tmp = f'{JOBS}.{os.getpid()}.tmp'; json.dump(J, open(tmp, 'w'), indent=1); os.replace(tmp, JOBS)
        export(); print(f'{len(J)} standing job(s)'); return
    if a and a[0] == 'rules':
        if len(a) < 2: die('rules <plan>')
        L = load(a[1])
        for i, r in enumerate(L.get('rules') or [], 1): print(f"{i}. {r['date']} \"{r['words']}\"")
        if L.get('order'): print(f"standing order: {', '.join(L['order'])}" + (f"; Opus cap ${L['spend_cap']:g} a step" if L.get('spend_cap') else ''))
        if not L.get('rules') and not L.get('order'): print('no rules and no standing order')
        return
    if a and a[0] == 'health':
        if not HEALTH: print('no health checks in the project file'); return
        bad = 0
        for r in HEALTH:
            why = health(r)
            print(f"{r}: ok" if not why else why); bad += 1 if why else 0
        sys.exit(1 if bad else 0)
    if a and a[0] == 'running':
        # (THE RESUME VIEW: after a context reset, every running step with its watch, the newest line of its log, what it owns and its
        #  brief, read from the ledgers rather than remembered; the handoff points here)
        for lp in sorted(glob.glob(os.path.join(LEDGERS, '*.json'))):
            try: L = json.load(open(lp))
            except (OSError, ValueError): continue
            for st in L.get('steps') or []:
                if st.get('status') != 'running': continue
                tail = ''
                lg = st.get('log')
                if lg:
                    try:
                        with open(lg if os.path.isabs(lg) else os.path.join(os.path.dirname(WB), lg), 'rb') as fh:
                            fh.seek(0, 2); fh.seek(max(0, fh.tell() - 2048)); tail = fh.read().decode('utf-8', 'replace').strip().splitlines()[-1][:160]
                    except (OSError, IndexError): pass
                print(f"{L['plan']} {st['id']}: {st['step'][:70]}")
                print(f"   watch {st.get('watch') or ('agent ' + ((st.get('agent') or {}).get('branch') or 'none'))}  log {lg}  quiet {st.get('quiet')}")
                if tail: print(f'   last: {tail}')
                if st.get('owns'): print(f"   owns {', '.join(st['owns'])}")
                if st.get('brief'): print(f"   brief {st['brief']}")
                if st.get('then'): print(f"   then {st['then']}")
        import subprocess
        Ls = all_ledgers(); lv = watch_live(subprocess.run(['ps', '-axo', 'command='], capture_output=True, text=True).stdout)
        for x in use_lines(Ls, lv): print(x)
        for n_, st_, m_ in idle_waits(Ls, lv): print('WAIT ON NOTHING: ' + idle_wait_text(n_, st_, m_))
        return
    if a and a[0] == 'inuse':
        # (DURABILITY: a landing removed a worktree under running plays, 2026-12-16 (work/fmeasure); wt.sh land asks this first)
        import subprocess
        wt = os.path.join(os.path.dirname(WB), '.worktrees', a[1])
        pids, anc, x = [], set(), os.getpid()
        while x > 1:   # (the landing's own chain - the shell that ran wt.sh from inside the worktree - is not work in it)
            anc.add(str(x))
            try: x = int(subprocess.run(['ps', '-o', 'ppid=', '-p', str(x)], capture_output=True, text=True).stdout.strip() or 1)
            except ValueError: break
        kids = set(subprocess.run(['pgrep', '-P', str(os.getpid())], capture_output=True, text=True).stdout.split())
        import inuse
        lo = subprocess.Popen(['lsof', '-nP', '-Fpcn'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True); kids.add(str(lo.pid))
        lo_out = lo.communicate()[0]
        # (a process counts when it is alive and its working folder or an open file is inside the worktree: bin/inuse.py)
        pids = [p for p, c in inuse.find(os.path.realpath(wt), lo_out, skip=anc | kids, vm_idle=inuse.containers_running() is False)] if os.path.isdir(wt) else []
        if pids:
            print(f'{a[1]}: {len(pids)} live process(es) work in {wt} (pids {", ".join(pids[:8])}): it is in use'); sys.exit(1)
        print(f'{a[1]}: nothing runs in it'); return
    if a and a[0] in (_pj('COMMANDS') or {}):
        # (a command the project file adds, e.g. a registry of the servers up: it is given this module and its arguments)
        _pj('COMMANDS')[a[0]](sys.modules[__name__], a[1:]); return
    if a and a[0] == 'session':
        # (this session takes a name: recorded against the app's host session id and the transcript id, so a context reset keeps it)
        if len(a) < 2 or not re.fullmatch(r'[a-z][a-z0-9-]{0,23}', a[1]): die('session <name>: lower-case letters, digits and -, up to 24')
        host, sid = os.environ.get('CLAUDE_CODE_HOST_SESSION_ID') or '', os.environ.get('CLAUDE_CODE_SESSION_ID') or ''
        if not (host or sid): die('session: no CLAUDE_CODE_HOST_SESSION_ID or CLAUDE_CODE_SESSION_ID here: run it from the session itself')
        d = sessions(); was = d.get(a[1]) or {}
        for k in [k for k, e in d.items() if k != a[1] and isinstance(e, dict) and host and e.get('host') == host]: del d[k]
        d[a[1]] = {'host': host, 'session': sid, 'at': time.time()}
        tmp = f'{SESSIONS}.{os.getpid()}.tmp'; json.dump(d, open(tmp, 'w'), indent=1); os.replace(tmp, SESSIONS)
        took = was.get('host') and was.get('host') != host
        print(f"this session is '{a[1]}'" + (f" (taken over from host session {was['host']})" if took else '')
              + f"; it owns {sum(1 for L in all_ledgers() if owner_of(L) == a[1])} open plan(s)"); return
    if a and a[0] == 'sessions':
        me = session_name(); d = sessions(); names = sorted(set(d) | {owner_of(L) for L in all_ledgers()} | {'main'})
        for n in names:
            own = [L['plan'] for L in all_ledgers() if owner_of(L) == n]
            print(f"{'*' if n == me else ' '} {n:<12} {len(own)} open plan(s){': ' + ', '.join(own) if own else ''}"
                  + (f"  (last start {time.strftime('%m-%d %H:%M', time.localtime(d[n]['at']))})" if isinstance(d.get(n), dict) and d[n].get('at') else ''))
        return
    if a and a[0] == 'adopt':
        src = os.path.join(WB, os.path.basename(a[1]))
        if os.path.islink(src) or not os.path.isfile(src): die(f'{src} is not a plan file of its own (a link is adopted already)')
        dst = os.path.join(HOME, os.path.basename(src))
        if os.path.exists(dst): die(f'{dst} is there already')
        os.replace(src, dst); os.symlink(dst, src); print(f'adopted: {dst} (linked from {src})'); return
    if not a:
        for p in export(): print(line(p))
        return
    cmd, a = a[0], a[1:]
    if cmd == 'number':
        have = nums(); top = max(have or [0]); given = []
        def born(L): return min([e['at'] for e in L.get('log') or [] if e.get('at')] + [s['at'] for s in L.get('steps') or [] if s.get('at')] + [L.get('updated') or time.time()])
        todo = [json.load(open(lp)) for lp in glob.glob(os.path.join(LEDGERS, '*.json'))]
        for L in sorted((L for L in todo if not L.get('num')), key=born):
            top += 1; L['num'] = top; given.append(f"{top}. {L['plan']}")
            u = L.get('updated'); save(L); L['updated'] = u or L['updated']   # (a number is not news: keep its updated time)
            json.dump(L, open(path(L['plan']), 'w'), indent=1, ensure_ascii=False)
        export(); print('\n'.join(given) or 'every plan has its number'); return
    if a and cmd != 'new': a = [named(a[0])] + a[1:]
    if cmd == 'own':
        # (a plan moves to a session: its Stop hook and wake then follow it, and no other session's do)
        L = load(a[0]); to = a[1] if len(a) > 1 else session_name()
        if not re.fullmatch(r'[a-z][a-z0-9-]{0,23}', to): die('own <plan> [<session name>]')
        was = owner_of(L); L['owner'] = to; save(L); print(f"{L['plan']}: owned by '{to}' (was '{was}')"); return
    if cmd == 'export': export(); print(OUT); return
    if cmd == 'md': sys.stdout.write(gen_md(load(a[0]))); return
    if cmd == 'migrate':
        # (once: every PLAN-*.md (+ done/) into its ledger, a ledger made where there was none; the .md is then generated)
        for f in sorted(glob.glob(os.path.join(HOME, 'PLAN-*.md')) + glob.glob(os.path.join(HOME, 'done', 'PLAN-*.md'))):
            b = os.path.basename(f)
            if b in SKIP or '.before-' in b: continue
            n = b[5:-3]; rel = os.path.relpath(f, HOME)
            L = json.load(open(path(n))) if os.path.exists(path(n)) else {'plan': n, 'state': 'done' if rel.startswith('done/') else 'draft', 'next': '', 'steps': []}
            if 'body' in L and '--again' not in a: print(f'{n}: migrated already'); continue
            text = open(f, encoding='utf-8').read()
            absorb(L, text); L['file'] = rel
            save(L)
            print(f"{n}: {len(L['log'])} log entries, body {len(L['body'])} chars, next {'yes' if L.get('next') else 'no'}")
        return
    if cmd == 'absorb':
        L = load(a[0]); absorb(L, open(md_path(L), encoding='utf-8').read()); save(L); print(f'{a[0]}: the .md taken back in'); return
    if cmd == 'log':
        # (the plan's Status entry, once appended to its .md by hand: "- HH:MM ...")
        L = load(a[0]); L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': time.time(), 'text': a[1]}); save(L); return
    if cmd == 'show':
        L = load(a[0]); print(f"{L.get('num', '-')}. {L['plan']} ({L['state']}) next: {L.get('next', '')}")
        if CODE_ROUTE:
            r_, h_ = code_counts(L); print(f"  code by: route {r_}, hand {h_}")
        for s in L['steps']:
            print(f"  {s['id']:<6} {s['status']:<8} {s['step']}" + (f"  <{','.join(s['needs'])}>" if s.get('needs') else '') + (f"  (waits on {','.join(s['waits'])})" if s.get('waits') else '') + (f"  [{s['commit']}]" if s.get('commit') else '') + (f"  - {s['note']}" if s.get('note') else '') + (f"  spend ${step_spend(s):.2f}" if s.get('spend') else ''))
        import subprocess
        for n_, st_, m_ in idle_waits(all_ledgers(), watch_live(subprocess.run(['ps', '-axo', 'command='], capture_output=True, text=True).stdout)):
            if n_ == L['plan']: print('  WAIT ON NOTHING: ' + idle_wait_text(n_, st_, m_))
        warn_plan_route(L)
        return
    if cmd == 'new':
        o, a = opts(a, {'repos'})
        if os.path.exists(path(a[0])): die(f'{a[0]} has a ledger already')
        if a[0].isdigit(): die('a plan name is not only digits: digits name a plan by its number')
        if not o.get('repos'): die('new needs --repos "<repo ...>": the repositories the plan changes (plan-check.sh reads them; the loop refuses a plan with no Repos line), or none when its work is in no repository')
        st = a[1] if len(a) > 1 else 'draft'
        if st != 'draft': die('a new plan is a draft: confirm it with plans.py confirm <name> "<the person\'s words>" once they have (that also checks it is ready for the loop)')
        save({'plan': a[0], 'owner': session_name(), 'file': f'PLAN-{a[0]}.md', 'state': st, 'title': a[2] if len(a) > 2 else f'PLAN-{a[0]}',
              'body': set_line('', 'Repos', o['repos']), 'log': [], 'next': '', 'steps': []}); return
    if cmd == 'confirm':
        o, a = opts(a, {'known-untracked', 'known-changed'})
        if len(a) < 2 or not a[1].strip(): die('confirm <name> "<the person\'s words>": their words, as they gave them')
        L = load(a[0]); before = (L.get('body', ''), L['state'])
        if not re.search(r'^Repos: *\S', L.get('body', ''), re.M): die(f'{a[0]} has no Repos line: add it first, "Repos: none" when its work is in no repository (the .md, then absorb)')
        words = a[1].replace('"', "'")
        b = set_line(L.get('body', ''), 'Confirmed', time.strftime('%Y-%m-%d') + f' "{words}"')
        if 'known-untracked' in o: b = set_line(b, 'Known untracked', o['known-untracked'] or 'none')
        if 'known-changed' in o: b = set_line(b, 'Known changed', o['known-changed'] or 'none')
        L['body'] = b; L['state'] = 'confirmed' if L['state'] in ('draft', 'confirmed') else L['state']; save(L)
        why = loop_ready(a[0])
        if why:
            L['body'], L['state'] = before; save(L)
            die(f'{a[0]} is NOT confirmed: it is not ready for the loop. Put right, then confirm again:\n{why}')
        L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': time.time(), 'text': f'Confirmed by the person: "{words}"; plan-check clean, ready for the loop.'}); save(L)
        print(f'{a[0]}: confirmed, and ready for the loop (plan-check clean)'); return
    o, a = opts([{'--add': '--add=1', '--no-code': '--no-code=1'}.get(x, x) for x in a], {'group', 'note', 'commit', 'log', 'quiet', 'later', 'session', 'next', 'agent', 'task', 'machine', 'worktree', 'brief', 'then', 'cap', 'needs', 'waits', 'why', 'tier'} | set(_pj('WATCH') or {}))
    if '--add=1' in a: a.remove('--add=1'); o['add'] = '1'
    if '--no-code=1' in a: a.remove('--no-code=1'); o['no-code'] = '1'
    if not a: die(__doc__.split('\n\n')[-1])   # (a command with no plan named: its usage, never a traceback)
    L = load(a[0])
    warn = cmd == 'state' and len(a) > 1 and a[1] == 'running'   # (a plan started: warn about the coder route after it is saved)
    if cmd == 'add':
        sid, text = a[1], a[2]; status = a[3] if len(a) > 3 else 'pending'
        if status not in STEP_STATUSES: die('status is one of ' + ', '.join(STEP_STATUSES))
        if any(s['id'].lower() == sid.lower() for s in L['steps']): die(f'{L["plan"]} has a step "{sid}" already')
        # (A STEP SAYS WHAT IT NEEDS OR WAITS ON WHEN IT IS ADDED (2026-12-17): seven steps were added with neither, so no free
        #  machine was ever handed to them and the check could only say "waiting with nothing the check can test" once a turn)
        if status in ('pending', 'waiting') and not (o.get('needs') or o.get('waits')):
            die(f'add says what the step needs or waits on: --needs <{"|".join(RESOURCES)}>[,...] (a machine or the person), '
                f'or --waits <{"|".join(RESOURCES)}|<plan>:<step>|plan:<plan>> --why "<why>"')
        if o.get('waits') and not (o.get('why') or '').strip(): die('--waits needs its --why, in words')
        if status == 'running': die(f'a step is added pending or waiting, then watched (plans.py watch ... --log <its progress log>), then set running: '
                                     f'ANY ACTIVE PLAN WORK MUST BE MONITORABLE')
        st_ = {'id': sid, 'step': text, 'status': status, 'note': o.get('note', ''), 'commit': o.get('commit', ''),
               'group': o.get('group', ''), 'at': time.time()}
        if o.get('needs'):
            nd = [x.strip() for x in o['needs'].split(',') if x.strip()]
            bad = [x for x in nd if x not in RESOURCES]
            if bad: die(f'--needs takes {", ".join(RESOURCES)}, not {", ".join(bad)}')
            st_['needs'] = nd
        if o.get('waits'):
            on = wait_on([x for x in o['waits'].split(',') if x], '--waits')
            st_['status'] = 'waiting'; st_['waits'] = on; st_['note'] = o['why']
        L['steps'].append(st_)
    elif cmd == 'set':
        s = step(L, a[1])
        if a[2] not in STEP_STATUSES: die('status is one of ' + ', '.join(STEP_STATUSES))
        if a[2] in ('done', 'failed', 'dropped') and s.get('owns'):
            live = [r for r in s['owns'] if owned_live(r)]
            if live: die(f'{s["id"]} is not set {a[2]}: it still has {", ".join(live)}. HYGIENE (the person, 2026-12-16): a step ends '
                         f'clean: stop or remove them, or plans.py release {L["plan"]} {s["id"]} <kind>:<what> "<why it stays>"')
            s['owns'] = []
        if a[2] in ('done', 'failed', 'dropped'):
            wl = wait_loops(s)
            if wl: die(f'{s["id"]} is not set {a[2]}: wait loops of its agent are still alive: {wait_loop_text(wl)}. Stop them (kill <pid>), or '
                       f'plans.py release {L["plan"]} {s["id"]} pid:<n> "<why it stays>"')
        if a[2] == 'running':
            import subprocess
            w = round_blocker(all_ledgers(), L['plan'], s, watch_live(subprocess.run(['ps', '-axo', 'command='], capture_output=True, text=True).stdout))
            if w: die(w)
        if a[2] == 'running':
            for r in (s.get('needs') or []):
                if r in HEALTH:
                    why = health(r)
                    if why: die(f"{s['id']} is not set running: {why} (the project's health check for {r}; fix it, then set it running again)")
        if a[2] == 'running' and (_pj('GUARD_RESOURCE') in (s.get('needs') or []) or not s.get('needs')):
            g = guard()
            if g: die(_pj('GUARD_REFUSAL', '{sid} is not set running: {g}').format(sid=s['id'], g=g, plan=L['plan']))
        if a[2] == 'running' and s.get('agent') and not s.get('agent_id'):
            die(f'{s["id"]} is watched as an agent step and no agent is recorded for it: launch the agent with its brief, then '
                f'plans.py agent {L["plan"]} {s["id"]} <agent id>, then set it running (AGENT OWNERSHIP, the person 2026-12-16)')
        if a[2] == 'running' and s.get('agent_ended'):
            die(f'{s["id"]}: its agent {s.get("agent_id")} has ended; record the agent that works it now (plans.py agent ...)')
        if a[2] == 'running' and not s.get('log'):
            die(f'{s["id"]} has no watch with a log: ANY ACTIVE PLAN WORK MUST BE MONITORABLE (the person, 2026-12-16). Watch it first:\n'
                f'  plans.py watch {L["plan"]} {s["id"]} "<regex of its process>" --log <its progress log> [--quiet <min, <= {QUIET_MAX}>]\n'
                f'  plans.py watch {L["plan"]} {s["id"]} --agent <repo>:<branch>|none --log <its progress log> [--quiet <min>]   (a subagent)\n'
                f'  plans.py watch {L["plan"]} {s["id"]} --session <uuid>   (a child session: its transcript is the log)\n'
                f'then set it running.')
        if a[2] == 'done' and CODE_ROUTE and 'no-code' not in o:
            res = a[3] if len(a) > 3 else (s.get('note') or '')
            if (o.get('commit') or s.get('commit') or LANDED.search(res)) and not CODE_BY.search(res):
                die(f"{s['id']} is not set done: it has a landed commit and its result does not say how the code was written (CODE ROUTE). "
                    "Add, for each change, 'code by: route' or 'code by: hand, because <why>' to the result; a step with no code of its own: --no-code")
        if a[2] == 'done' and s.get('agent_id') and not s.get('spend'):
            print(f"warning: {s['id']} is set done with an agent recorded and no spend: plans.py spend {L['plan']} {s['id']} <usd> [--tokens N] [--model M]", file=sys.stderr)
        s['status'] = a[2]; s['at'] = time.time()
        if len(a) > 3: s['note'] = a[3]
        if 'commit' in o: s['commit'] = o['commit']
        if a[2] != 'waiting': s.pop('waits', None)   # (a wait ends with the status: the next waiting says its own "on")
    elif cmd == 'note': step(L, a[1])['note'] = a[2]
    elif cmd == 'rule':
        # (A DIRECTION IS A RULE OF THE PLAN, IN THE WORDS IT WAS GIVEN (2026-12-17): "treat my bars as trade-offs", "land more
        #  aggressively", "quality on the surface, speed in the engine" lived in one project's notes, so an agent briefed from
        #  this plan never saw them. Kept in the ledger, shown in the plan file, carried by every agent brief)
        words = ' '.join(' '.join(a[1:]).split())
        if not words: die('rule <plan> "<the direction, in the words it was given>"')
        if len(words) > 600: die('a rule is a direction, at most 600 characters: say the rest in the plan\'s words')
        L.setdefault('rules', []).append({'at': time.time(), 'date': time.strftime('%Y-%m-%d'), 'words': words})
        L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': time.time(), 'text': f'Rule: "{words[:200]}"'})
    elif cmd == 'unrule':
        rs = L.get('rules') or []
        try: i = int(a[1]) - 1; gone = rs.pop(i)
        except (IndexError, ValueError): die(f'unrule <plan> <n>: the rule\'s number in plans.py rules {L["plan"]} (1 to {len(rs)})')
        L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': time.time(), 'text': f'Rule withdrawn: "{gone["words"][:200]}"'})
    elif cmd == 'then':
        # (WHAT COMES WHEN A RUNNING STEP'S JOB ENDS (2026-12-17): the wake and the Stop hook say it with the end, so the next part
        #  is not held only in a session's memory, where JUDGE8's part 2 sat for hours after its training ended)
        if len(a) < 3 or not a[2].strip(): die('then <plan> <id> "<what to do when its job ends>"')
        step(L, a[1])['then'] = a[2]
    elif cmd == 'order':
        # (THE STANDING ORDER (the person, 2026-12-17): the steps they ordered, worked in that order: when a machine frees, the
        #  next step of it waiting for that machine is started without asking, and reported. Asked first, still: a step outside
        #  it, Opus spend past the cap, a landing or a push)
        if len(a) < 3: die('order <plan> "<ID,ID,...>" "<the person\'s words>" [--cap <USD of Opus spend a step may take unasked>]')
        ids = [x.strip() for x in a[1].split(',') if x.strip()]
        for x in ids: step(L, x)
        if not a[2].strip(): die('the order carries the person\'s words')
        L['order'] = [step(L, x)['id'] for x in ids]; L['order_words'] = a[2]; L['order_at'] = time.time()
        if 'cap' in o:
            try: L['spend_cap'] = float(o['cap'])
            except ValueError: die('--cap takes a number of US dollars')
        L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': time.time(), 'text': f"Standing order: {', '.join(L['order'])}" + (f" (Opus cap ${L['spend_cap']:g} a step)" if L.get('spend_cap') else '') + f': "{a[2][:160]}"'})
    elif cmd == 'detail': step(L, a[1])['detail'] = a[2]
    elif cmd == 'asked':
        s = step(L, a[1]); s['asked'] = time.time()
        if len(a) > 2: s['question'] = a[2]
    elif cmd == 'watch' and set(o) & set(_pj('WATCH') or {}):
        # (a watch the project file adds, e.g. a job on a remote machine whose log is mirrored here: --<its name> <what>)
        k = next(k for k in (_pj('WATCH') or {}) if k in o)
        _pj('WATCH')[k](sys.modules[__name__], L, a[1], o[k], o)
    elif cmd == 'watch' and 'agent' in o:
        monitorable(o)
        bp = o.get('brief') or step(L, a[1]).get('brief') or os.path.join(BRIEFS, f"{L['plan']}-{step(L, a[1])['id']}.md")
        miss = brief_ok(bp)
        if miss: die(f'{a[1]} has no complete agent brief ({bp}: missing {", ".join(miss)}). AGENT BRIEFS ARE A PLAN RULE (the person, '
                     f'2026-12-16): write it with plans.py brief {L["plan"]} {a[1]} --task <file> --log <progress log> [--machine ...] '
                     f'[--worktree <repo>:<name>], send its text as the agent\'s prompt, then watch')
        step(L, a[1])['brief'] = bp
        if o['agent'] == 'none':   # (a subagent with no worktree of its own: research, an audit; its log is its only pulse)
            s = step(L, a[1]); s['agent'] = {'repo': '', 'branch': '', 'base': 'main'}
        else:
            repo, _, br = o['agent'].rpartition(':')
            repo = os.path.abspath(repo or '.')
            import subprocess
            if subprocess.run(['git', '-C', repo, 'rev-parse', '--verify', '-q', f'refs/heads/{br}'], capture_output=True).returncode:
                die(f'--agent takes <repo>:<branch> of the subagent\'s worktree (or none); {repo} has no branch "{br}"')
            s = step(L, a[1]); s['agent'] = {'repo': repo, 'branch': br, 'base': 'main'}
        s['watch'] = ''; s['log'] = o['log']; s['quiet'] = float(o.get('quiet') or 20)
        if 'then' in o: s['then'] = o['then']
        launched(L, s)
    elif cmd == 'watch':
        if 'session' in o:
            # (a child session's step: 'MacOS/claude --output-format stream-json' matched every Claude process on the Mac, this
            # session's too, so the wake could never see a child end, only its transcript go quiet, 2026-12-13. Each child's
            # command line carries its own --session-id=<uuid>; its transcript is ~/.claude/projects/*/<uuid>.jsonl)
            u = o['session']
            if not re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', u):
                die(f'--session takes the session uuid on its process command line (--session-id=<uuid>), not "{u}"')
            tr = glob.glob(os.path.expanduser(f'~/.claude/projects/*/{u}.jsonl'))
            if not tr: die(f'no transcript ~/.claude/projects/*/{u}.jsonl')
            a[2:3] = [re.escape(f'--session-id={u}')]
            o.setdefault('log', tr[0])
        monitorable(o)
        re.compile(a[2])
        # (a watch matches a PROCESS, never log text: C10 was watched with 'CYCLE 14 (end|ENDED)...', matched nothing, and the stop
        # hook read the running cycle as idle and said start it, 2026-12-11. Refused unless a live process, not a shell of this
        # session nor a search, matches it now; --later for a step whose process starts after)
        import subprocess
        ps = '\n'.join(l for l in subprocess.run(['ps', '-axo', 'command='], capture_output=True, text=True).stdout.splitlines()
                       if 'shell-snapshots' not in l and 'plans.py' not in l and not re.search(r'\b(u?grep|pgrep|rg)\b', l))
        if not re.search(a[2], ps) and 'later' not in o:
            die(f"no live process matches {a[2]!r}: a watch matches the step's process (its script's name), not its log's text; "
                f"--later 1 if it starts after")
        s = step(L, a[1]); s['watch'] = a[2]; s.pop('agent', None)
        if 'then' in o: s['then'] = o['then']
        if 'log' in o: s['log'] = o['log']
        if 'quiet' in o: s['quiet'] = float(o['quiet'])
    elif cmd == 'wait':
        on = wait_on([x for x in a[2].split(',') if x])
        if len(a) < 4 or not a[3].strip(): die('wait needs its why, in words')
        # (ONE COMMAND FOR ONE CHANGE, 2026-12-15: a wait used to take three more turn ends - the Stop hook then asked for a Status
        #  entry, then a Next line, one at a time. A wait now writes its own Status entry, and --next writes the Next line with it)
        now = time.time()
        s = step(L, a[1])
        # (A WAIT SAID AGAIN is the answer to "waits on a machine nothing runs on": it stamps wait_ack, which the Stop hook reads; a first wait does not)
        again = s.get('status') == 'waiting' and sorted(s.get('waits') or []) == sorted(on)
        s['status'] = 'waiting'; s['waits'] = on; s['note'] = a[3]; s['at'] = now
        if again: s['wait_ack'] = now
        else: s.pop('wait_ack', None)
        L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': now, 'text': f"{s['id']} waits on {', '.join(on)}: {a[3]}"})
        if 'next' in o: L['next'] = o['next']; L['next_at'] = now
    elif cmd == 'brief':
        # (THE AGENT BRIEF: the step's task (--task <file>) and the standing rules, written to scratch/briefs/<plan>-<id>.md; the
        #  consultant sends that file's text as the agent's prompt. plans.py watch --agent refuses a step whose brief is missing a rule)
        if 'log' not in o or 'task' not in o: die('brief <plan> <id> --task <file with the task> --log <progress log> --tier local|haiku|sonnet|opus [--why "<why no cheaper tier>"] [--machine mac|halo|phone|none] [--worktree <repo>:<name>]')
        tier = o.get('tier', '')
        if tier not in ('local', 'haiku', 'sonnet', 'opus'): die('brief needs --tier local|haiku|sonnet|opus: the cheapest that can do the step (local first, the person 2026-12-20)')
        why = (o.get('why') or '').strip()
        if tier != 'local' and not why:
            die(f'--tier {tier} needs --why "<why local' + (', haiku' if tier in ('sonnet', 'opus') else '') + (', sonnet' if tier == 'opus' else '') + ' cannot do it>"')
        try: task = open(o['task']).read().strip()
        except OSError: die(f'no task file {o["task"]}')
        wt = o.get('worktree', '')
        if wt and ':' not in wt: die('--worktree takes <repo>:<name>, e.g. MyRepo:fix')
        s = step(L, a[1]); os.makedirs(BRIEFS, exist_ok=True)
        bp = os.path.join(BRIEFS, f"{L['plan']}-{s['id']}.md")
        open(bp, 'w').write(task + '\n' + f'TIER: {tier} (local first, the person 2026-12-20: start on the cheapest rung that can do the step); why not cheaper: {why or "it is local"}\n' + brief_rules(L['plan'], s['id'], o['log'], o.get('machine', 'mac'), wt))
        s['brief'] = bp; s['tier'] = tier; s['tier_why'] = why; print(bp)
        if 'coder' in (s.get('needs') or []) or o.get('machine') == 'coder':
            w = route_warning()
            if w: print('WARNING: ' + w + ' (the step is still handed to the coder; open the route before it runs)', file=sys.stderr)
    elif cmd == 'agent':
        # (AGENT OWNERSHIP (the person, 2026-12-16): the step records the agent that works it, the moment it is launched. One live
        #  agent per step; one agent may work several steps. plans.py agent-ended closes the record when its report arrives)
        s = step(L, a[1]); aid = a[2] if len(a) > 2 else ''
        if not re.fullmatch(r'[A-Za-z0-9_-]{6,64}', aid): die('agent <plan> <id> <agent id>')
        if s.get('agent_id') and s['agent_id'] != aid and not s.get('agent_ended'):
            die(f'{s["id"]} is already worked by agent {s["agent_id"]}, not ended: plans.py agent-ended {s["agent_id"]} first')
        s['agent_id'] = aid; s['agent_at'] = time.time(); s.pop('agent_ended', None)
        launched(L, s)
    elif cmd == 'owns':
        # (HYGIENE: what a step started and must leave clean: server:<port> worktree:<name> path:<path> pid:<pid>, and the project's kinds)
        rs = [x for x in a[2:] if x]
        def _bad_ref(x):
            k, _, w = x.partition(':')
            if k not in OWN_KINDS or not w: return True
            # (a pid, a port, a worktree name never has whitespace: 'pid:1503 99359' from pgrep was once recorded as one ref no process
            # matches, so its step could never end clean; a path may hold a space, as macOS folders do)
            if k not in ('path', 'halopath') and any(c.isspace() for c in w): return True
            return k == 'pid' and not w.isdigit()
        bad = [x for x in rs if _bad_ref(x)]
        if not rs or bad: die('owns takes <kind>:<what> ..., kind one of ' + ', '.join(OWN_KINDS) + (f'; not {bad}' if bad else ''))
        # (2026-12-20: <what> may be a pattern, worktree:cb-* or halo:friends-*-ks10*; a pattern of wildcards alone would own everything of its kind)
        for x in rs:
            if any(c in x.partition(':')[2] for c in '*?') and not x.partition(':')[2].strip('*?'):
                die(f'owns: a pattern must name something besides wildcards ({x})')
        s = step(L, a[1]); s['owns'] = sorted(set((s.get('owns') or []) + rs))
    elif cmd == 'release':
        # (a resource handed on, kept on purpose with its reason, or already gone)
        if len(a) < 4 or not a[3].strip(): die('release <plan> <id> <kind>:<what> "<why it may stay, or where it went>"')
        s = step(L, a[1]); s['owns'] = [x for x in s.get('owns') or [] if x != a[2]]
        if a[2].startswith('pid:'): s['released'] = sorted(set((s.get('released') or []) + [a[2]]))
        L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': time.time(), 'text': f"{s['id']} released {a[2]}: {a[3]}"})
    elif cmd == 'round':
        s = step(L, a[1])
        if len(a) > 2 and a[2] == 'off':
            s.pop('round', None)
            L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': time.time(), 'text': f"{s['id']} is no longer a round"})
        else:
            s['round'] = True
            ms = ', '.join(m for m in ROUND_MACHINES if step_holds(s, m)) or 'no machine'
            L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': time.time(), 'text': f"{s['id']} is a round: it holds {ms} alone while it runs"})
    elif cmd == 'needs':
        r = [x for x in a[2].split(',') if x]
        if not r or any(x not in RESOURCES for x in r): die('needs is one or more of ' + ', '.join(RESOURCES))
        step(L, a[1])['needs'] = r
        if 'coder' in r:
            w = route_warning()
            if w: print('WARNING: ' + w + ' (the step is still handed to the coder; open the route before it runs)', file=sys.stderr)
    elif cmd == 'paths':
        if a[2] == 'none': s = step(L, a[1]); s['paths'] = []; s['made_nothing'] = True; save(L); return   # (it made nothing on disk: said, so hygiene does not ask)
        ps_ = [x.strip() for x in a[2].split(',') if x.strip()]
        for x in ps_:
            pre = re.escape(_pj('PATH_PREFIX') or '')
            if x.startswith('/') or '..' in x or not re.fullmatch((f'({pre})?' if pre else '') + r'[A-Za-z0-9_.~/-]+', x):
                die(f'"{x}" is not a path under {os.path.basename(ROOT)}{_pj("PATH_HELP", "")}')
        s = step(L, a[1]); s['paths'] = (s.get('paths') or []) + ps_ if 'add' in o else ps_
    elif cmd == 'rm': L['steps'].remove(step(L, a[1]))
    elif cmd == 'state':
        if a[1] not in PLAN_STATES: die('state is one of ' + ', '.join(PLAN_STATES))
        if a[1] in ('confirmed', 'running'):
            # (a plan said confirmed or running is one the loop can run: never set while plan-check.sh refuses it. A draft is
            #  confirmed with plans.py confirm, which writes the person's words.)
            if L['state'] == 'draft': die(f'{a[0]} is a draft: confirm it with plans.py confirm {a[0]} "<the person\'s words>"')
            why = loop_ready(a[0])
            if why: die(f'{a[0]} stays {L["state"]}: not ready for the loop. Put right, then set it again:\n{why}')
        if a[1] in ('done', 'shelved'):
            outcome = ' '.join(' '.join(a[2:]).split())
            if not outcome: die(f'{a[1]} needs a one-line outcome: plans.py state {a[0]} {a[1]} "<what came of it>"')
            if len(outcome) > 300: die('the outcome is one line: at most 300 characters')
            L['outcome'] = outcome; L['finished_at'] = time.time()
        else: L.pop('outcome', None); L.pop('finished_at', None)   # (reopened: it is not finished)
        L['state'] = a[1]
    elif cmd == 'next': L['next'] = a[1]; L['next_at'] = time.time()  # (turn-end.py's (7): a Next older than a step change is stale)
    else: die(__doc__.split('\n\n')[-1])
    save(L)
    if warn: warn_plan_route(L)
    # (THE LOOP STARTS A CODER STEP (2026-12-19): set running, watch and agent are how a step starts; the same warning as at show, once)
    elif cmd in ('set', 'watch', 'agent') and len(a) > 1 and (cmd != 'set' or (len(a) > 2 and a[2] == 'running')):
        st_ = next((x for x in L.get('steps') or [] if x['id'].lower() == a[1].lower()), None)
        if st_ and st_.get('status') == 'running' and 'coder' in (st_.get('needs') or []):
            w = route_warning()
            if w: print('WARNING: ' + w + f' (step {st_["id"]} runs on the local coder; open the route before it works)', file=sys.stderr)


if __name__ == '__main__':
    main(sys.argv[1:])

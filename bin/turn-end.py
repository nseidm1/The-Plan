#!/usr/bin/env python3
"""turn-end.py - THE STATE AT THE END OF A TURN, read off the machine. Run by a Claude Code Stop hook (README: "Wiring the Stop
hook"); prints one JSON object whose systemMessage the app shows under the turn. No model, no network of its own, about a second.
The agent's own reply carries what only it knows (what was done, what is next, what needs the console); this carries what the
machine knows, so neither is guessed. Sections with nothing in them are left out. What one project adds - the processes worth
naming, work waiting on the person, notices, its machines and how free they are, its guard and what it counts as left behind -
comes from its project file (projectfile.py); without one those parts are empty.
THE HOOK PRINTS ONE LINE. one_line() packs the state: each running plan from its ledger (what runs, what stalled, what is idle),
what else runs, what waits on the person, notices. The whole block is --text.
  python3 .workbench/turn-end.py            (the hook's form: JSON, one line)
  python3 .workbench/turn-end.py --line     (that line, as text)
  python3 .workbench/turn-end.py --text     (the whole block, to read by hand)
  python3 .workbench/turn-end.py --stale    (the blocking checks below, as text)
THE PLANS MUST SAY WHAT IS TRUE, AND THIS CHECK BLOCKS. stale() reads the plan ledgers (.workbench/plans/*.json, plans.py) against the machine: (1) a step changed state
after its last Status entry (plans.py log; the ledger's "log", which the Plans tab's "Latest" reads; once the .md's mtime), or
its generated PLAN-<name>.md was edited by hand and not absorbed; (2) a commit in the
last 24 h names "PLAN-<name>" and the ledger has not changed since it; (3) a step running 2 h untouched with no live process
matching its watch (plans.py watch). And (4): a turn whose last line asks a question in
plain text. And (5): a step
BLOCKED on the person that has not been put to them with AskUserQuestion since it last changed. asked_stamp() reads this
session's AskUserQuestion calls and stamps a blocked step asked (plans.py asked) when a question names its id ("Speed W1: ...");
a question asked some other way is stamped by hand. Any of these BLOCKS the turn once, with the reason, and only when
something in it is NEW since this session's last hold (else one non-blocking line), never in a turn that queued a context reset
(reset_turn); never twice in a row (the hook's stop_hook_active: the second
stop is let through, the problems then in the state line). And (6) IDLE CAPACITY: a
workable step whose needs are free (plans.py needs: the resources the project file names), every step of every running plan, each free Halo or phone
handed to one step in PRIORITY order; a running step whose process runs but whose log stopped growing (STALLED); a waiting step
whose "on" (plans.py wait) is free, ended, or the person unasked - see ledger_view() and
idle_problems(). The state line shows each running plan from its ledger: what runs, what stalled, what is IDLE with what free.
And (7) a stale Next line, (8) a choice for the person left in a Next line's prose with no blocked step, (9) a step still blocked
after its AskUserQuestion was answered - see next_problems() and answered_problems()."""
import glob, json, os, re, subprocess, sys, time

PUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))   # (<repo>/bin/turn-end.py: the folder the repositories sit in)
REPO_WB = os.path.dirname(os.path.realpath(__file__))   # (this file's folder: plans.py is beside it)
# (THE PLANS FOLDER, as plans.py reads it: PLANS_DIR names it, else .workbench in that folder; its parent is then the root)
if os.environ.get('PLANS_DIR'): PUB = os.path.dirname(os.path.abspath(os.environ['PLANS_DIR']))
WB = os.path.abspath(os.environ.get('PLANS_DIR') or f'{PUB}/.workbench')
# (THE PROJECT FILE, as plans.py loads it: one module, shared; its turn-end hooks take this module (T) for sh, PUB, WB, plans())
sys.path.insert(0, REPO_WB)
import projectfile
PROJECT = projectfile.load(WB)
_pj = lambda name, default=None: projectfile.get(PROJECT, name, default)
T = sys.modules[__name__]


def plans():
    """plans.py, beside this file"""
    import plans as p
    return p


# (SESSIONS SIDE BY SIDE, 2026-12-21: every check here reads only the plans THIS session owns (plans.py session/own); the hook's
#  session_id names it, else the app's host session id in the environment. A ledger that cannot be read counts as nobody's)
SID = None


def mine_files():
    out = []
    for lp in glob.glob(f'{LEDGERS}/*.json'):
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        if plans().mine(L, SID): out.append(lp)
    return out


def sh(cmd):
    try: return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=8).stdout
    except Exception: return ''


def running():
    """what runs that is worth naming at a turn's end (the project's running())"""
    f = _pj('running')
    return f(T) if f else []


def snapshots():
    """what waits on the person (the project's snapshots())"""
    f = _pj('snapshots')
    return f(T) if f else []


def handoff_notice():
    """the agent's handoff (.claude/HANDOFF.md, else the plans folder's HANDOFF.md) more than 3 h old"""
    # (the consultant's handoff moved to .claude/HANDOFF.md, where the context-reset resume reads it; the newer of the two counts)
    hs = [h for h in (f'{PUB}/.claude/HANDOFF.md', f'{WB}/HANDOFF.md') if os.path.exists(h)]
    if hs:
        age = (time.time() - max(os.path.getmtime(h) for h in hs)) / 3600
        if age > 3: return [f'the handoff is {age:.0f} h old: rewrite it at the next safe break']
    return []


def notices():
    """the project's notices (which say the handoff's age where they want it), else the handoff's age alone"""
    f = _pj('notices')
    return f(T) if f else handoff_notice()


GLYPH = {'done': '✓', 'running': '▶', 'waiting': '·', 'pending': '·', 'blocked': '✗', 'dropped': '–'}


def ago(t):
    m = int((time.time() - t) // 60)
    return f'{m} min' if m < 120 else f'{m // 60} h {m % 60:02d}'


def live(s, ps):
    """what the machine says of a running step: None when it agrees, else a short warning"""
    w = s.get('watch') or {}
    log = w.get('log') and os.path.join(PUB, w['log'])
    tail = ''
    if log and os.path.exists(log):
        try:
            with open(log, 'rb') as f:
                f.seek(max(0, os.path.getsize(log) - 200000)); tail = f.read().decode('utf-8', 'replace')
        except OSError: tail = ''
        if w.get('since'):
            hits = [m.end() for m in re.finditer(w['since'], tail)]
            tail = tail[hits[-1]:] if hits else ''
        if w.get('failed'):
            m = re.search(w['failed'], tail)
            if m:
                line = tail[tail.rfind('\n', 0, m.start()) + 1:].split('\n', 1)[0]
                return f'FAILED per its log: {line.strip()[:110]}'
        if w.get('ended') and re.search(w['ended'], tail):
            return 'its log says it ENDED: read it and update the plan'
        quiet = (time.time() - os.path.getmtime(log)) / 60
        if quiet > w.get('silent', 15):
            return f'log silent {int(quiet)} min: look at it'
    elif log:
        return f'its log {w["log"]} is not there'
    if w.get('proc') and not any(re.search(w['proc'], l) for l in ps.splitlines() if 'turn-end.py' not in l):
        return 'no process of it is running' + ('' if log else ': update the plan')
    return None


def plan_lines():
    """(regexes of Running lines the plan accounts for, the PLAN section's lines); ([], []) with no plan.json"""
    try: p = json.load(open(f'{WB}/plan.json'))
    except (OSError, ValueError): return [], []
    steps = p.get('steps') or []
    ps = sh('ps -axo pid=,etime=,command=')
    done = sum(s.get('status') == 'done' for s in steps)
    out = [f"PLAN ({done} of {len(steps)} done){': ' + p['title'] if p.get('title') else ''}"]
    covers = []
    for s in steps:
        st = s.get('status', 'pending')
        w = s.get('watch') or {}
        if w.get('covers'): covers.append(w['covers'])
        g, extra = GLYPH.get(st, '?'), ''
        if st == 'running':
            warn = live(s, ps)
            if warn: g, extra = '!', f'  << {warn}'
            elif s.get('started'): extra = f'  ({ago(s["started"])})'
        note = s.get('note', '')
        out.append(f" {g} {s['step']}" + (f' - {note}' if note else '') + extra)
    if p.get('updated') and time.time() - p['updated'] > 2 * 3600:
        out.append(f" (plan.json last changed {ago(p['updated'])} ago: is it still the plan?)")
    return covers, out


def one_line(plan, S, view=()):
    """the whole state in one line: what changed hands is the detail, never a section (see the head)"""
    bits = []
    for v in view:  # (the plan ledgers, one bit a running plan: what runs, what stalled, what could run and does not)
        b = [f"▶ {','.join(v['driven'])}"] if v['driven'] else []
        b += [f"STALLED {i}" for i, _ in v['stalled']] + [f"IDLE {st['id']} ({why})" for st, why in v['idle'][:2]]
        if v.get('agent'): b.append(f"YOURS {v['agent']['id']}")
        bits.append(f"{v['plan']} " + (' '.join(b) or 'waiting'))
    if plan:
        m = re.match(r'PLAN \((\d+ of \d+) done\)', plan[0])
        bits.append(f'plan {m.group(1)}' if m else 'plan')
        for l in plan[1:]:
            if l.startswith(' ! '):
                step, _, warn = l[3:].partition('  << ')
                bits.append(f'! {step.split(" - ")[0][:50]}: {warn[:90]}')
            elif l.startswith(f' {GLYPH.get("running", "")} '):
                step, _, t = l[3:].rpartition('  (')
                bits.append(f'running {(step or t).split(" - ")[0][:50]}' + (f' ({t}' if step else ''))
            elif l.startswith(' (plan.json'): bits.append('plan.json is old')
    for k, v in S:
        if k == 'Waiting on you':
            w = [re.sub(r'^(\w+): (\d+) snapshot.*', r'\1 \2', x) if 'snapshot' in x else x[:60] for x in v]
            bits.append('waiting on you: ' + ', '.join(w) + (' staged' if any('snapshot' in x for x in v) else ''))
        elif k == 'Notices': bits.append('; '.join(x[:70] for x in v))
        else: bits.append(f'{"also " if plan else ""}running: ' + '; '.join(x[:60] for x in v[:2]) + (f' +{len(v) - 2}' if len(v) > 2 else ''))
    return ' · '.join(bits)


# ---- (6) IDLE CAPACITY. Each
# ledger step may say what it needs (plans.py needs): halo, phone, mac, person. A RUNNING plan with nothing of it running (no
# running step whose watch matches a live process) whose first workable step needs only free resources blocks the turn end:
# start it, or set it waiting with the reason. Person-needs are never free here: they go through check (5).


def work_ps():
    """the process list as work: not this hook, not a search, and not the session's own shell commands (the app runs each
    in "/bin/bash -c source .../shell-snapshots/...", whose text names whatever the command names: a waiter on a log, a grep
    for a script, read as that script running - magic's ad2 showed driven from a ps grep while its generator was paused)"""
    return '\n'.join(l for l in sh('ps -axo pid=,command=').splitlines()
                     if 'turn-end.py' not in l and 'shell-snapshots' not in l and not re.search(r'\b(u?grep|pgrep|rg)\b', l))


def resources(ps):
    """{resource: what of it is free ('' = none)}: the project's machines; the person is never free here"""
    f = _pj('resources')
    return f(T, ps) if f else {'person': ''}


# ---- (6), REWORKED: (a) EVERY step is checked, not one a plan: a plan with one step running could leave another idle beside
# free machines; (b) each free Halo or phone goes to ONE step, plans in PRIORITY order (two plans were each told to start on the
# same free Fold2; the person: the friends cycle is correctness's priority on the phones), the Mac to one new step a check (shared,
# its load decides it is free at all); (c) a step counts as running only while a process matches its watch AND its log grew in its
# last quiet minutes (plans.py watch --log --quiet): a waiter sleeping in a loop, or a hung run, matched as "running"; (d) a
# waiting step carries what it waits on (plans.py wait), and that is checked: a resource it waits on that is free, a step or plan
# it waits on that has ended, the person not asked since it changed. "waiting" with no "on" exempted any step, unread.
# (10) ACTIVE, AND WORK THAT IS THE CONSULTANT'S OWN: a CONFIRMED plan is as live as a running one
# (ipad sat unread by every check); a step that needs no machine and no person is the consultant's own work, workable now, so
# it holds the turn as an idle machine does; and the turn is held again, past stop_hook_active, while the ledgers keep moving
# (see progressed()): a stop the ledgers did not move since the last hold is let through, so the bound is "nothing new", not a count.
ACTIVE = ('running', 'confirmed')
PRIORITY = tuple(_pj('PRIORITY') or ())   # (where two plans want one machine; others after, by name)
RESOURCES = tuple(_pj('RESOURCES') or ('person',))
MULTI = tuple(_pj('MULTI') or ())     # (a resource with several of itself: a step takes one, the one its words name if free)
# (EVERY MACHINE HAS ROOM FOR SO MANY STEPS, the person 2026-12-19: "it's a machine with resources". SHARED used to name machines a
#  running step never held, so with an agent on the Mac the hook offered the next Mac step, and the next, the whole queue one turn at
#  a time. Now each running step holds one of its machine's places: CAPACITY {resource: steps at once} (default 1); the machine is
#  free while it reads free (resources()) AND has a place left. A SHARED left in an older project file is read as 2 places.)
CAPACITY = {**{r: 2 for r in (_pj('SHARED') or ())}, **dict(_pj('CAPACITY') or {})}
LABELS = _pj('LABELS') or {}
# (THE AGENT LANE (2026-12-20): steps run a median 0.6 h and waited a median 4 h to start, ~4 at once. AGENT_LANE is the most
#  subagent-run steps (an agent recorded, status running) at once across ALL plans; 0 = no cap, as before. At the cap the hook offers no
#  further step and says so ONCE in its state line (LANE_NOTE), never blocking the turn on it: the next place that frees is offered.)
try: AGENT_LANE = max(0, int(_pj('AGENT_LANE') or 0))
except (TypeError, ValueError): AGENT_LANE = 0
LANE_NOTE = []
ON = '|'.join(RESOURCES)
QUIET_MIN = 20


# (2)/(4) A RUNNING STEP WHOSE PROCESS IS GONE: it was read as idle and the turn
# told to START it - C10's watch matched no process (its regex was log text) while cycle 14 ran, and "start it" would have run a
# second cycle - and a step that ended in failure ("PA18 ENDED (install failed)") read the same as one that ended well. Now a
# step the ledger calls running is never offered to start: its log's last end line says ended or failed, or the watch is dead.
END = re.compile(r'\bENDED\b|\bFAILED\b|^Traceback', re.M)
FAILED = re.compile(r'\(.*fail|\bFAILED\b|failed|Traceback|\berror\b', re.I)


def ended_line(log):
    if not log: return ''
    lp = log if os.path.isabs(log) else os.path.join(PUB, log)
    try:
        with open(lp, 'rb') as fh:
            fh.seek(0, 2); fh.seek(max(0, fh.tell() - 4096)); tail = fh.read().decode('utf-8', 'replace')
    except OSError: return ''
    ends = [l.strip() for l in tail.splitlines() if END.search(l)]
    return ends[-1] if ends else ''


def step_live(s, ps):
    """(state, why) of a step the ledger calls running: driven | nolog (driven, but no log to read) | stalled | gone"""
    # (an agent that ended with its job still running in the background (a training chain) leaves the step driven by its log;
    #  the log's end line or quiet ends it, 2026-12-17)
    if s.get('agent_ended') and not s.get('log'): return 'stalled', f"its agent {s.get('agent_id')} ended and the step still says running: read its report, set the step"
    if s.get('agent') and not s.get('log'): return 'nolog', ''   # (MONITORABLE, 2026-12-16: a subagent's step is watched on its progress log)
    if s.get('agent'):   # (a subagent's step, plans.py watch --agent: its progress log (and worktree) is its pulse)
        if REPO_WB not in sys.path: sys.path.insert(0, REPO_WB)   # (plans.py beside this file: one version of agent_state)
        import plans
        k, why = plans.agent_state(s, float(s.get('quiet') or QUIET_MIN))
        if k == 'running': return 'driven', ''
        if s.get('agent_ended') and k == 'quiet': return 'stalled', f"its agent {s.get('agent_id')} ended and {why}: read its report, set the step"
        return {'quiet': ('stalled', why)}.get(k, (k, why))
    w = s.get('watch')
    if not w: return 'gone', 'no watch set (plans.py watch)'
    if not re.search(w, ps):
        end = ended_line(s.get('log'))
        if end and FAILED.search(end): return 'failed', f'it ended in failure: "{end[:100]}"'
        if end: return 'ended', f'it ended: "{end[:100]}"'
        return 'gone', f'no live process matches its watch {w!r} and its log says no end'
    if not s.get('log'): return 'nolog', ''
    lp = s['log'] if os.path.isabs(s['log']) else os.path.join(PUB, s['log'])
    if not os.path.exists(lp): return 'stalled', f'its log {s["log"]} is not there'
    q = (time.time() - os.path.getmtime(lp)) / 60
    if q > float(s.get('quiet') or QUIET_MIN): return 'stalled', f'its process runs but its log has not grown for {int(q)} min'
    return 'driven', ''


def standing(v, sid):
    """THE STANDING ORDER (the person, 2026-12-17): a step in the plan's order is started without asking, and reported"""
    od = v.get('order') or []
    if sid not in od: return ''
    cap = v.get('cap')
    return (f"it is #{od.index(sid) + 1} of the STANDING ORDER: start it now without asking, and report that it started"
            + (f" (ask first only for Opus spend past ${cap:g}, a landing or a push)" if cap else " (ask first only for a landing or a push)"))


def ledger_view(ps):
    """[{plan, driven, stalled, nolog, idle: [(step, why)], agent: step|None, waits: [problem], noneeds}] for every ACTIVE ledger, plans in
    PRIORITY order, the free machines handed out as they are claimed"""
    Ls = []
    for lp in mine_files():
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        if L.get('state') in ACTIVE: Ls.append(L)
    if not Ls: return []
    allp = {}
    for lp in glob.glob(f'{LEDGERS}/*.json'):
        try: x = json.load(open(lp)); allp[x.get('plan') or os.path.basename(lp)[:-5]] = x
        except (OSError, ValueError): pass
    rank = lambda L: (PRIORITY.index(L.get('plan')) if L.get('plan') in PRIORITY else len(PRIORITY), L.get('plan') or '')
    Ls.sort(key=rank)
    f = resources(ps)
    pool = {r: ([x.strip() for x in (f.get(r) or '').split(',') if x.strip()] if r in MULTI else (int(CAPACITY.get(r, 1)) if f.get(r) else 0))
            for r in RESOURCES if r != 'person'}
    has = lambda r: bool(pool.get(r)) if r != 'person' else False
    def claim(needs):
        for r in needs or []:
            if r in pool: pool[r] = [] if r in MULTI else max(0, pool[r] - 1)   # (a step's MULTI resource is not told which: taken whole)
    views = []
    lane_used = sum(1 for L in Ls for st in L.get('steps') or [] if st.get('status') == 'running' and st.get('agent_id') and not st.get('agent_ended'))
    lane_full = bool(AGENT_LANE) and lane_used >= AGENT_LANE
    held_back = 0
    for L in Ls:   # (first, what runs holds what it needs, whatever its plan's rank)
        v = {'plan': L.get('plan'), 'driven': [], 'stalled': [], 'nolog': [], 'idle': [], 'waits': [], 'noneeds': False, 'dead': [], 'busy': set(),
             'order': L.get('order') or [], 'cap': L.get('spend_cap'), 'then': {x['id']: x.get('then') for x in L.get('steps') or [] if x.get('then')}}
        for st in L.get('steps') or []:
            if st.get('status') != 'running': continue
            k, why = step_live(st, ps)
            v['busy'].add(st['id'])
            if k in ('gone', 'ended', 'failed'): v['dead'].append((st['id'], k, why))
            if k in ('driven', 'nolog', 'stalled'):
                (v['driven'] if k != 'stalled' else v['stalled']).append(st['id'] if k != 'stalled' else (st['id'], why))
                if k == 'nolog': v['nolog'].append(st['id'])
                if st.get('needs'): claim([r for r in st['needs'] if r not in MULTI])   # (one of its machine's places: CAPACITY)
                # (A RUNNING STEP HOLDS ITS PHONE TOO, the one its words name, else the first free one (2026-12-17): a phone was read free
                #  between a step's start and its first adb command, and offered to the next phone step in the order)
                for r in (st.get('needs') or []):
                    if r in MULTI and pool.get(r):
                        x = next((y for y in pool[r] if re.search(rf'\b{re.escape(y)}\b', st.get('step', ''), re.I)), pool[r][0])
                        pool[r] = [y for y in pool[r] if y != x]
        views.append(v)
    for L, v in zip(Ls, views):   # (then each workable step, in rank, takes what is free)
        steps = L.get('steps') or []
        busy = v['busy']
        nx = re.match(r'\s*([A-Za-z0-9-]+)\b', L.get('next') or '')
        od = v['order']
        for st in sorted(steps, key=lambda x: (not (nx and x['id'].lower() == nx.group(1).lower()), od.index(x['id']) if x['id'] in od else len(od))):
            # (A STEP WAITING ONLY ON MACHINES IS IN THE QUEUE FOR THEM, by the same order (2026-12-17): PKT, #3 of the order, waited on
            #  the Halo while ONET, #9, needed it, and ONET was handed the free Halo because waits were read after needs)
            res_wait = st.get('status') == 'waiting' and st.get('waits') and all(x in RESOURCES for x in st['waits'])
            if st.get('status') == 'waiting' and any(x.startswith('until:') for x in st.get('waits') or []): continue   # (held until a time, or over: said below)
            if res_wait and not st.get('needs'): st = {**st, 'needs': [x for x in st['waits'] if x != 'person']}
            if (st.get('status') not in ('pending', 'running') and not res_wait) or st['id'] in busy or not st.get('needs'): continue
            if lane_full:
                held_back += all(has(r) for r in st['needs']); continue   # (the agent lane is full: this one waits for a place)
            if all(has(r) for r in st['needs']):
                # (ONE phone per step, the one its words name if free (pa20 "Razr voice notes"), else the first: the pool was taken
                # whole, so pa18 on the Fold2 left the Razr idle beside three pending phone steps, 2026-12-11)
                pick = {r: next((x for x in pool[r] if re.search(rf'\b{re.escape(x)}\b', st.get('step', ''), re.I)), pool[r][0] if pool[r] else '')
                        for r in st['needs'] if r in MULTI}
                v['idle'].append((st, ' + '.join(('the ' + pick[r]) if r in MULTI else LABELS.get(r, 'the ' + r) for r in st['needs']) + ' free'))
                claim([r for r in st['needs'] if r not in MULTI])
                for r, x in pick.items(): pool[r] = [y for y in pool[r] if y != x]
        # (the plan's own next step that needs no machine and no person: the consultant's work, by Next first, then in order)
        agent_c = next((st for st in sorted(steps, key=lambda x: not (nx and x['id'].lower() == nx.group(1).lower()))
                        if st.get('status') in ('pending', 'running') and st['id'] not in busy and not st.get('needs')), None)
        v['agent'] = None if lane_full else agent_c
        if lane_full and agent_c: held_back += 1
        v['noneeds'] = not busy and not agent_c and not any(x.get('needs') for x in steps if x.get('status') in ('pending', 'running')) \
            and not any(x.get('waits') for x in steps if x.get('status') == 'waiting')
    LANE_NOTE[:] = [f'agent lane full ({lane_used}/{AGENT_LANE}): {held_back} workable step(s) wait for a place'] if lane_full and held_back else []
    for L, v in zip(Ls, views):   # (last, every waiting step against what it waits on, with the machines as handed out)
        n = v['plan']
        od = v['order']
        for st in sorted(L.get('steps') or [], key=lambda x: od.index(x['id']) if x['id'] in od else len(od)):
            if st.get('status') != 'waiting': continue
            on = st.get('waits')
            if not on:
                v['waits'].append(f"{n}: step {st['id']} is waiting with nothing the check can test: plans.py wait {n} {st['id']} "
                                  f"<{ON}|plan:step|plan:name|until:HH:MM> '<why>'" + (f" ({standing(v, st['id'])} once it says what it waits on)" if standing(v, st['id']) else '')); continue
            ut = next((x for x in on if x.startswith('until:')), None)
            if ut:   # (A WAIT ON A TIME holds the step until then, nothing else checked; once it has come, its wait is over)
                if not _plans().held_until(st):
                    v['waits'].append(f"{n}: step {st['id']} waits until {ut[6:]}, which has come: its wait is over"
                                      + (f"; {standing(v, st['id'])}" if standing(v, st['id']) else f": set it pending (plans.py set {n} {st['id']} pending), or wait on what holds it now"))
                continue
            for x in on:
                if x in pool and has(x):
                    v['waits'].append(f"{n}: step {st['id']} waits on {x}, which is free now: " + (standing(v, st['id']) or "start it, or wait on what really holds it"))
                elif x == 'person' and st.get('asked', 0) < st.get('at', 0):
                    v['waits'].append(f"{n}: step {st['id']} waits on the person and was not asked since it changed: put it to them "
                                      f"with AskUserQuestion (the facts, the recommended option first; name {st['id']} in the question)")
                elif x.startswith('plan:') and (allp.get(x[5:]) or {}).get('state') in ('done', 'shelved'):
                    v['waits'].append(f"{n}: step {st['id']} waits on plan {x[5:]}, which is {allp[x[5:]]['state']}: its wait is over")
                elif ':' in x and not x.startswith('plan:'):
                    pn, sid = x.split(':', 1)
                    t = next((y for y in (allp.get(pn) or {}).get('steps') or [] if y['id'].lower() == sid.lower()), None)
                    if t is None: v['waits'].append(f"{n}: step {st['id']} waits on {x}, which no ledger has: name a real step")
                    elif t.get('status') in ('done', 'dropped'):
                        so = standing(v, st['id'])
                        v['waits'].append(f"{n}: step {st['id']} waits on {x}, which is {t['status']}: its wait is over" + (
                            f"; {so} once what it needs is free (plans.py needs {n} {st['id']} <{ON}>, then it is handed a free machine)" if so else
                            f": plans.py needs {n} {st['id']} <{ON}> (what it runs on), or wait on what really holds it"))
    return views


def _plans():
    if REPO_WB not in sys.path: sys.path.insert(0, REPO_WB)
    import plans
    return plans


def handed_off(step_id, fresh_min=15):
    """A STEP HANDED TO THE NEXT CONTEXT IS NOT IDLE (the person, 2026-12-13: "we should optimize for context efficiency"): when
    a handoff rewritten in the last fresh_min minutes names the step in its first section ("THE NEXT STEP, FIRST"), a context
    reset is queued and the work goes on from a fresh context, so the session is not held at a long context to start it
    (this check once kept a queued reset from running by demanding the step be worked first)"""
    for h in (f'{PUB}/.claude/HANDOFF.md', f'{WB}/HANDOFF.md'):
        try:
            if time.time() - os.path.getmtime(h) > fresh_min * 60: continue
            head = next((b for b in open(h).read().split('\n\n') if 'THE NEXT STEP' in b), '')
            if re.search(r'\b' + re.escape(step_id) + r'\b', head): return True
        except (OSError, IndexError): continue
    return False


def idle_problems(view):
    out = []
    for v in view:
        n = v['plan']
        for st, why in v['idle']:
            so = standing(v, st['id'])
            out.append(f"{n}: step {st['id']} needs only {why} ({st['step'][:60]}): " + (so + "; " if so else "") + f"start it in the background as a script file "
                       f"(an inline command is the session's own shell, which this check does not count) and plans.py watch it "
                       f"--log <its log>, or plans.py wait {n} {st['id']} <on> '<why>'")
        for i, why in v['stalled']:
            out.append(f"{n}: step {i} STALLED: {why}: read its log; if that stage is quiet that long by design, plans.py watch "
                       f"{n} {i} <regex> --log <log> --quiet <min>")
        for i, k, why in v.get('dead', []):
            nxt = (v.get('then') or {}).get(i)
            out.append(f"{n}: step {i} is running in its ledger but {why}: " + (f"THEN (its own next part): {nxt}; " if nxt and 'then:' not in why else '') + ("record it: plans.py set " + n + " " + i + " done|failed \"<what it showed>\", or, where a later stage holds the step "
                        "(its check passed, its landing waits): plans.py wait " + n + " " + i + " <" + ON + "|<plan>:<step>|plan:<plan>> "
                        "\"<why>\" --next \"<what is next>\" (one command: it writes the Status entry and the Next line too)"
                       if k != 'gone' else "if it runs under another name, fix the watch (plans.py watch " + n + " " + i + " <regex matching its process> --log <log>); if it ended, set its status"))
        for i in v['nolog']:
            out.append(f"{n}: step {i} runs with no log the check can read (ANY ACTIVE PLAN WORK MUST BE MONITORABLE): plans.py watch {n} {i} <regex>|--agent <repo>:<branch>|none --log <its progress log> --quiet <=60")
        out += v['waits']
        a = v.get('agent')
        if a and handed_off(a['id']): a = None
        if a: out.append(f"{n}: step {a['id']} is your own work, workable now ({a['step'][:60]}): work it, or say what holds it "
                         f"(plans.py needs {n} {a['id']} <{ON}>, or plans.py wait {n} {a['id']} <on> '<why>')")
        if v['noneeds']: out.append(f"{n}: nothing of it is running and no step says what it needs or waits on: plans.py needs/wait")
    return out


LEDGERS = f'{WB}/plans'
HOME = os.path.dirname(os.path.realpath(LEDGERS))   # (where the PLAN-*.md files live: plans.py's HOME)
GRACE = 120  # s: a ledger write and its Status entry are two commands, in either order


def stale():
    out = []
    ps = work_ps()
    commits = {}
    for g in glob.glob(f'{PUB}/*/.git'):
        log = sh(f'git -C "{os.path.dirname(g)}" log --since=24.hours --format=%ct%x1f%h%x1f%B%x1e')
        for c in log.split('\x1e'):
            f = c.strip().split('\x1f')
            if len(f) < 3: continue
            for n in set(re.findall(r'PLAN-([a-z0-9][a-z0-9-]*)', f[2])):
                if int(f[0]) > commits.get(n, (0, ''))[0]: commits[n] = (int(f[0]), f[1])
    for lp in sorted(mine_files()):
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        n = L.get('plan') or os.path.basename(lp)[:-5]
        if L.get('state') in ('done', 'shelved'): continue
        steps = L.get('steps') or []
        last = max(steps, key=lambda s: s.get('at', 0), default=None)
        # (ONE JSON PER PLAN, 2026-12-11: the Status log is the ledger's "log", written by plans.py log; the .md is generated)
        logged = max((e.get('at', 0) for e in L.get('log') or []), default=0)
        if 'log' in L and last and last.get('at', 0) > logged + GRACE:
            out.append(f"{n}: step {last['id']} went {last['status']} after its last Status entry: python3 .workbench/plans.py log {n} \"<what happened>\"")
        md = os.path.join(HOME, L.get('file') or f'PLAN-{n}.md')
        if L.get('md_sha') and os.path.exists(md):
            import hashlib
            if hashlib.sha1(open(md, 'rb').read()).hexdigest() != L['md_sha']:
                out.append(f"{n}: PLAN-{n}.md was edited by hand and the ledger does not have it: python3 .workbench/plans.py absorb {n}")
        if n in commits and commits[n][0] > L.get('updated', 0) + GRACE:
            out.append(f"{n}: commit {commits[n][1]} names PLAN-{n} and the ledger has not changed since: set its step (plans.py set)")
        for s in steps:
            if s.get('status') == 'blocked' and s.get('asked', 0) < s.get('at', 0):
                out.append(f"{n}: step {s['id']} needs the person and was not asked since it went blocked: put it to them with "
                           f"AskUserQuestion now (the measured facts, the recommended option first; name {s['id']} in the question)")
        if L.get('state') not in ACTIVE: continue
        for s in steps:
            if s.get('status') != 'running' or time.time() - s.get('at', 0) < 2 * 3600: continue
            w = s.get('watch')
            if w and re.search(w, ps): continue
            if s.get('agent') and step_live(s, ps)[0] == 'driven': continue   # (a subagent's step lives on its log, 2026-12-17)
            out.append(f"{n}: step {s['id']} running {ago(s.get('at', 0))} untouched and no live process covers it"
                       + (f' (watch {w!r} matches none)' if w else ' (no watch set: plans.py watch)') + ': update it')
    # (A WAIT ON A MACHINE NOTHING RUNS ON blocks the turn like an unasked blocked step, 2026-12-18: five steps sat "waits on halo" from a
    #  training run long finished. Cleared by setting the step pending, or by saying the wait again (plans.py wait: wait_ack). A machine the
    #  project calls free is the "free now" line of ledger_view's own)
    try:
        pl = plans(); Ls = [L for L in pl.all_ledgers() if L.get('state') in ACTIVE and pl.mine(L, SID)]
        free = resources(ps)
        for n, st, m in pl.idle_waits(Ls, lambda x: step_live(x, ps)[0] in ('driven', 'nolog', 'stalled')):
            if free.get(m) or (st.get('wait_ack') and st['wait_ack'] >= st.get('at', 0)): continue
            out.append(pl.idle_wait_text(n, st, m))
    except Exception as e: out.append(f'the machine-wait check could not run ({type(e).__name__}: {str(e)[:80]})')
    return out + leftover_problems()


def leftover_problems():
    """GAP 1 and GAP 2 (2026-12-16): (a) a wait loop an agent started and never stopped, named once its step is no longer running,
    or when it is older than a day; (b) a worktree under .worktrees/<name>/<repo> that no step not yet ended owns (worktree:<name>)"""
    out = []
    p = plans()
    snap = p.loop_snapshot()
    refs, seen = [], set()
    for lp in sorted(mine_files()):
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        for s in L.get('steps') or []:
            if s.get('status') in ('pending', 'running', 'waiting', 'blocked') and not s.get('agent_ended'):
                refs.extend(r for r in s.get('owns') or [] if r.startswith('worktree:'))
            for pid, age, c in p.wait_loops(s, snap):
                if pid in seen: continue
                run = s.get('status') == 'running' and not s.get('agent_ended')
                if run and age <= 86400: continue
                seen.add(pid)
                out.append(f"{L.get('plan')}: step {s['id']} {'runs' if run else 'is no longer running'} and its wait loop pid {pid} (alive {age // 3600} h) still waits: "
                           f"{c[:110]}: kill {pid}, or plans.py release {L.get('plan')} {s['id']} pid:{pid} \"<why it stays>\"")
    for wd in sorted(glob.glob(f'{PUB}/.worktrees/*/*/')):
        wd = wd.rstrip('/'); name = os.path.basename(os.path.dirname(wd))
        if p.owns_match(refs, 'worktree', name) or not os.path.exists(os.path.join(wd, '.git')): continue
        ahead = sh(f'git -C "{wd}" rev-list --count HEAD --not $(git -C "{wd}" for-each-ref "--format=%(refname)" refs/heads/main refs/heads/master) 2>/dev/null').strip() or '0'
        dirty = sh(f'git -C "{wd}" status --porcelain').strip()
        out.append(f"worktree {name}/{os.path.basename(wd)} is owned by no step not yet ended: {ahead} commit(s) of its own, "
                   f"{'uncommitted changes' if dirty else 'no uncommitted changes'}: own it (plans.py owns <plan> <id> worktree:{name}), land it "
                   f"(wt.sh land), or remove it after saving its diff (git -C {wd} diff > a file; wt.sh drop)")
    return out


# ---- (7) (8) (9)
# (7) STALE NEXT: a plan's Next line (plans.py next, stamped next_at) older than its latest step change, or opening on a step
# that is done. (8) A DECISION IN PROSE: a plan with nothing running whose Next hands a choice to the person, with no blocked step
# for it, so (5) never asks it: make it a blocked step (needs person). (9) AN ANSWERED ASK LEFT BLOCKED: a step still blocked
# after an AskUserQuestion naming it was answered: record the answer on the step (set waiting/done/running, their words).
PROSE_ASK = re.compile(r"put (it|this|that)? ?to the person|ask the person|for the person to (choose|decide|say)|the person "
                       r"(decides|chooses)|needs the person|if [^.;]{0,60}\bwanted\b|on (their|the person's) word", re.I)


def next_problems():
    out = []
    for lp in sorted(mine_files()):
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        if L.get('state') not in ACTIVE: continue
        n = L.get('plan') or os.path.basename(lp)[:-5]; steps = L.get('steps') or []; nx = L.get('next') or ''
        last = max(steps, key=lambda s: s.get('at', 0), default=None)
        if last and last.get('at', 0) > L.get('next_at', 0) + GRACE:
            out.append(f"{n}: step {last['id']} went {last['status']} after the Next line was last written: say what is next now "
                       f"(plans.py next {n} \"...\")")
        else:
            m = re.match(r'\s*([A-Za-z0-9-]+)\s*:', nx)
            s = next((s for s in steps if m and s['id'].lower() == m.group(1).lower()), None)
            if s and s.get('status') in ('done', 'dropped'):
                out.append(f"{n}: the Next line opens on step {s['id']}, which is {s['status']}: say what is next now")
        if not any(s.get('status') in ('running', 'blocked') for s in steps) and PROSE_ASK.search(nx):
            out.append(f"{n}: its Next hands the person a choice in prose (\"{PROSE_ASK.search(nx).group(0)}\") and no step is blocked "
                       f"on it: add it as a step, needs person, blocked (plans.py add/needs/set), so it is asked")
    return out


def answered_problems(hook):
    """(9): AskUserQuestion calls this session that came back answered, against blocked steps they name"""
    try: rows = open(hook.get('transcript_path') or '', encoding='utf-8').read().splitlines()[-4000:]
    except OSError: return []
    asks, answered = {}, {}
    for l in rows:
        if 'AskUserQuestion' not in l and 'have been answered' not in l: continue
        try: r = json.loads(l)
        except ValueError: continue
        for b in (r.get('message') or {}).get('content') or []:
            if not isinstance(b, dict): continue
            if b.get('type') == 'tool_use' and b.get('name') == 'AskUserQuestion':
                asks[b.get('id')] = json.dumps(b.get('input') or {}, ensure_ascii=False)
            elif b.get('type') == 'tool_result' and b.get('tool_use_id') in asks:
                c = b.get('content'); c = c if isinstance(c, str) else json.dumps(c)
                if 'have been answered' in c:
                    try:
                        from datetime import datetime
                        answered[b['tool_use_id']] = datetime.fromisoformat(str(r.get('timestamp', '')).replace('Z', '+00:00')).timestamp()
                    except ValueError: answered[b['tool_use_id']] = time.time()
    out = []
    for lp in sorted(mine_files()):
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        for s in L.get('steps') or []:
            if s.get('status') != 'blocked': continue
            for i, t in answered.items():
                if t > s.get('at', 0) and re.search(rf"(?<![A-Za-z0-9]){re.escape(s['id'])}(?![A-Za-z0-9])", asks[i], re.I):
                    out.append(f"{L.get('plan')}: step {s['id']} was answered at {time.strftime('%H:%M', time.localtime(t))} and is "
                               f"still blocked: record the answer (plans.py set {L.get('plan')} {s['id']} <status> \"<their words>\")")
                    break
    return out


def asked_stamp(hook):
    """(5)'s other half: each AskUserQuestion this session put to the person, read off the transcript, stamps a BLOCKED step
    asked when its text names the step's id as a word ("Speed W1: ...", "Magic tl5 ...") and it came after the step changed"""
    try: rows = open(hook.get('transcript_path') or '', encoding='utf-8').read().splitlines()[-4000:]
    except OSError: return
    asked = []  # (when, the question's words)
    for l in rows:
        if 'AskUserQuestion' not in l: continue
        try: r = json.loads(l)
        except ValueError: continue
        if r.get('type') != 'assistant': continue
        for b in (r.get('message') or {}).get('content') or []:
            if isinstance(b, dict) and b.get('type') == 'tool_use' and b.get('name') == 'AskUserQuestion':
                try:
                    from datetime import datetime
                    t = datetime.fromisoformat(str(r.get('timestamp', '')).replace('Z', '+00:00')).timestamp()
                except ValueError:
                    t = time.time()
                asked.append((t, json.dumps(b.get('input') or {}, ensure_ascii=False)))
    if not asked: return
    for lp in mine_files():
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        changed = False
        for s in L.get('steps') or []:
            if not (s.get('status') == 'blocked' or (s.get('status') == 'waiting' and 'person' in (s.get('waits') or []))) or s.get('asked', 0) >= s.get('at', 0): continue
            for t, q in asked:
                if t >= s.get('at', 0) - 5 and re.search(rf"(?<![A-Za-z0-9]){re.escape(s['id'])}(?![A-Za-z0-9])", q, re.I):
                    s['asked'] = t; changed = True; break
        if changed:
            if REPO_WB not in sys.path: sys.path.insert(0, REPO_WB)
            import plans  # (its save keeps plans.json, the board's file, in step)
            plans.save(L)


def asks_in_text(hook):
    """the last line of the turn's own words where it is a question (the head's (4)); '' otherwise"""
    try: rows = open(hook.get('transcript_path') or '', encoding='utf-8').read().splitlines()[-300:]
    except OSError: return ''
    for l in reversed(rows):
        try: r = json.loads(l)
        except ValueError: continue
        content = (r.get('message') or {}).get('content')
        blocks = content if isinstance(content, list) else []
        if r.get('type') == 'user':
            return ''  # (a tool's result, or the person speaking after the turn's last words: nothing of this turn to read)
        if r.get('type') != 'assistant': continue
        texts = [b.get('text', '') for b in blocks if isinstance(b, dict) and b.get('type') == 'text' and b.get('text', '').strip()]
        if not texts: return ''  # (the turn's last act was a tool call, the question UI's included)
        lines = [x for x in texts[-1].strip().splitlines() if x.strip()]
        tail = lines[-1].strip() if lines else ''
        return tail if tail.rstrip('*_ )"').endswith('?') else ''
    return ''


HOLD = f'{WB}/.turn-end-hold.json'


def ledgers_sig():
    """what the plans say now, as one stamp: every ledger's bytes (a step set, a note, a Next) and every PLAN-*.md's"""
    import hashlib
    h = hashlib.sha1()
    for f in sorted(mine_files() + glob.glob(f'{WB}/PLAN-*.md')):
        try: h.update(f.encode() + open(f, 'rb').read())
        except OSError: pass
    return h.hexdigest()


# (HOLD ONLY ON WHAT IS NEW, the person 2026-12-19: a hold every turn re-dumps its reasons into context, and it suppresses the
#  context-reset plugin's own Stop advice, which steps aside when another Stop hook blocked. The hold file keeps, per session, the
#  problems last held for, keyed with their numbers blanked so a duration is not news; problems that are all among those end the
#  turn with one non-blocking line instead. A turn with no problems forgets them, so one that comes back is held again.)
def hold_key(x):
    return re.sub(r'\d+(\.\d+)?', '#', x)


def _holds():
    try: d = json.load(open(HOLD))
    except (OSError, ValueError): return {}
    return d if isinstance(d, dict) and 'session' not in d else {}   # (the old one-session form is let go)


def last_hold(hook):
    return _holds().get(str(hook.get('session_id')))


def progressed(hook):
    """True where this session's turn was held before and the plans moved since: the loop goes on while there is something new"""
    last = last_hold(hook)
    return bool(last) and last.get('sig') != ledgers_sig()


def held(hook, problems=()):
    d = _holds()
    d[str(hook.get('session_id'))] = {'sig': ledgers_sig(), 'at': time.time(), 'keys': sorted({hold_key(x) for x in problems})}
    try: json.dump(d, open(HOLD, 'w'))
    except OSError: pass


def forget_hold(hook):
    d = _holds()
    if d.pop(str(hook.get('session_id')), None) is not None:
        try: json.dump(d, open(HOLD, 'w'))
        except OSError: pass


def unchanged(hook, problems):
    """the problems are all among the ones this session was last held for: nothing new to hold the turn on"""
    last = last_hold(hook)
    return bool(last) and {hold_key(x) for x in problems} <= set(last.get('keys') or [])


def reset_turn(hook):
    """True where THIS turn called the context-reset plugin's reset and it answered "Reset queued": holding it would delay the
    clear, and the context it would add is about to be dropped (the person, 2026-12-19)"""
    try: rows = open(hook.get('transcript_path') or '', encoding='utf-8').read().splitlines()[-600:]
    except OSError: return False
    results = {}
    for l in reversed(rows):
        try: r = json.loads(l)
        except ValueError: continue
        content = (r.get('message') or {}).get('content')
        blocks = [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []
        if r.get('type') == 'user':
            res = [b for b in blocks if b.get('type') == 'tool_result']
            if not res:
                if r.get('isMeta'): continue
                return False   # (the person's prompt: the turn began here, and it called no reset)
            for b in res:
                c = b.get('content')
                results[b.get('tool_use_id')] = c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
        elif r.get('type') == 'assistant':
            for b in blocks:
                n = b.get('name') or ''
                if b.get('type') == 'tool_use' and 'context-reset' in n and n.endswith('reset') and 'Reset queued' in results.get(b.get('id'), ''):
                    return True
    return False


# (16) THE PROJECT'S GUARD (the person, 2026-12-16, swap safety on the Mac): a guard that refuses holds the turn; and HYGIENE: what
# the project counts as left behind with no step owning it (a model server, a file on a phone or a remote box) holds it too
def swap_problems():
    p = plans()
    g = p.guard()
    out = [_pj('GUARD_TURN', '{g}').format(g=g)] if g else []
    return out + ['HYGIENE: ' + o for o in p.orphans()]


# (11) THE PLAN'S OWN STATE SAYS WHAT ITS STEPS SAY: a plan with a step running is running; a running or confirmed plan whose every step is done or
# dropped is done (the person's own steps included: a plan is complete only when they are).
def state_problems():
    out = []
    for lp in sorted(mine_files()):
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        n, st, steps = L.get('plan') or os.path.basename(lp)[:-5], L.get('state'), L.get('steps') or []
        if st in ('done', 'shelved') or not steps: continue
        run = [s['id'] for s in steps if s.get('status') == 'running']
        if run and st != 'running':
            out.append(f"plan {n} is {st} while step(s) {', '.join(run)} run: plans.py state {n} running")
        if all(s.get('status') in ('done', 'dropped') for s in steps) and st in ('running', 'confirmed', 'paused'):
            t = ' '.join(str(L.get('title') or n).replace('"', "'").replace('$', '').replace('`', '').split())[:120]
            out.append(f"plan {n}: every step is done or dropped, ready to close: plans.py state {n} done \"{t}: complete\" (or shelved, with what came of it; the outcome is one line)")
    return out


# (12) THE LOOP GOES ON UNTIL THE PLANS ARE COMPLETE: a turn
# may end while work runs, but only with a wake armed (plans.py wake under Bash run_in_background), which returns when a watched
# step ends or goes quiet, so the harness wakes the session to take the next step. A job started with nohup wakes nobody.
def wake_problems(view):
    if not any(v['driven'] or v['stalled'] for v in view): return []
    me = plans().session_name(SID)
    wakes = re.findall(r'plans\.py wake.*', sh('ps -axo command='))
    if any(((m.group(1) if (m := re.search(r'--session (\S+)', w)) else 'main') == me) for w in wakes): return []
    return ["steps run and no wake is armed, so nothing brings this session back when they end: arm it with Bash "
            f"run_in_background, python3 .workbench/plans.py wake{'' if me == 'main' else ' --session ' + me} (it returns when a watched step's process ends or its log goes "
            "quiet, or after 50 min)"]


# (13) THE PLANS ARE TRACKED: where the plan files live in a repository (plans/ links there), a PLAN-*.md written in the plans folder is not in the repo until adopted (plans.py adopt), and every change to the plan
# files (workbench/PLAN-*.md, done/, plans/*.json) is committed in the main checkout at the turn's end, those paths only, never
# during a merge (landing) or while git holds its lock. A record of state, as the board's own sync is: not work, so no branch.
def track_problems():
    out = []
    if os.path.realpath(HOME) == os.path.realpath(WB): return out   # (the plan files live in the plans folder itself: nothing to adopt)
    for f in sorted(glob.glob(f'{WB}/PLAN-*.md')):
        if not os.path.islink(f): out.append(f"{os.path.basename(f)} is in {os.path.basename(PUB)}/{os.path.basename(WB)}, not the repo: python3 .workbench/plans.py adopt {os.path.basename(f)}")
    return out


# (14) LEFT BEHIND AT EVERY TURN END: what a turn itself leaves behind, as the project's leftovers() counts it (a stash, a branch
# already landed, a junk file); none without a project file
def hygiene_problems():
    f = _pj('leftovers')
    return f(T) if f else []


def commit_plans():
    """PLAN STATE GOES TO ITS OWN REF, refs/heads/plans, NEVER MAIN. A plumbing commit through a private index: no checkout, no branch
    switch, main and every worktree untouched. The files stay where they are (workbench/plans, done, PLAN-*.md), untracked on
    main; one commit on the ref per turn that changed them, pushed with main when the person pushes."""
    # (the repository the plan files' folder is in; the folder's path in it leads each path. No repository: nothing recorded)
    g = sh(f'git -C "{HOME}" rev-parse --show-toplevel').strip()
    gd = sh(f'git -C "{HOME}" rev-parse --absolute-git-dir').strip()
    if not g or not gd: return ''
    rel = os.path.relpath(HOME, os.path.realpath(g))
    pre = '' if rel == '.' else rel + '/'
    paths = f'{pre}plans {pre}done {pre}PLAN*.md'
    idx = f'{gd}/plans.index'
    env = f'GIT_INDEX_FILE="{idx}"'
    parent = sh(f'git -C "{g}" rev-parse -q --verify refs/heads/plans').strip()
    sh(f'cd "{g}" && {env} git read-tree {parent or "--empty"} && {env} git add -A -f -- {paths}')
    tree = sh(f'cd "{g}" && {env} git write-tree').strip()
    if not tree or (parent and sh(f'git -C "{g}" rev-parse {parent}^{{tree}}').strip() == tree): return ''
    ch = sh(f'cd "{g}" && {env} git diff --cached --name-only {parent or "4b825dc642cb6eb9a060e54bf8d69288fbee4904"} -- {paths}')
    names = sorted({re.sub(r'^PLAN-|\.(md|json)$', '', os.path.basename(l.strip())) for l in ch.splitlines() if l.strip()})
    msg = 'Plans: ' + (', '.join(names)[:180] or 'state')
    c = sh(f'cd "{g}" && git commit-tree {tree} {"-p " + parent if parent else ""} -m "{msg}"').strip()
    if not re.fullmatch(r'[0-9a-f]{40}', c): return ''
    sh(f'git -C "{g}" update-ref refs/heads/plans {c} {parent}')
    return 'plans recorded on refs/heads/plans: ' + ', '.join(names)


def main():
    global SID
    hook = {}
    if not any(f in sys.argv for f in ('--stale', '--text', '--line')):
        try: hook = json.loads(sys.stdin.read() or '{}') if not sys.stdin.isatty() else {}
        except ValueError: hook = {}
        SID = hook.get('session_id') or None
    covers, plan = plan_lines()
    view = ledger_view(work_ps())
    run = [r for r in running() if not any(re.search(c, r) for c in covers)]
    S = [('Also running (not in the plan)' if plan else 'Running', run), ('Waiting on you', snapshots()), ('Notices', notices())]
    S = [(k, v) for k, v in S if v]
    if '--stale' in sys.argv:
        print('\n'.join(swap_problems() + track_problems() + state_problems() + stale() + idle_problems(view) + next_problems() + wake_problems(view) + hygiene_problems()) or 'the plans say what is true'); return
    text = '\n'.join(plan + [f'{k}\n' + '\n'.join(f'- {x}' for x in v) for k, v in S])
    if '--text' in sys.argv: print(text)
    elif '--line' in sys.argv: print('STATE: ' + one_line(plan, S, view) + ''.join(f' · {x}' for x in LANE_NOTE))
    else:
        asked_stamp(hook)
        cm = commit_plans()
        problems = swap_problems() + track_problems() + state_problems() + stale() + idle_problems(view) + next_problems() + answered_problems(hook) + wake_problems(view) + hygiene_problems()
        q = asks_in_text(hook)
        if q: problems.append(f'the turn ends on a question in plain text ("{q[:80]}"): ask it with AskUserQuestion, multiple '
                              'choice, the recommended option first and marked (Recommended)')
        msg = 'STATE: ' + one_line(plan, S, view) + (f' · {cm}' if cm else '') + ''.join(f' · {x}' for x in LANE_NOTE)
        if not problems:
            forget_hold(hook)
            if msg.strip() != 'STATE:': print(json.dumps({'systemMessage': msg}))   # (an empty plans folder: silent)
            return
        if reset_turn(hook):
            print(json.dumps({'systemMessage': msg + f' · not held: this turn queued a context reset ({len(problems)} item(s) wait)'}))
        elif unchanged(hook, problems):
            ids = ', '.join(dict.fromkeys(x.split(':')[0][:40] for x in problems))
            print(json.dumps({'systemMessage': msg + f' · unchanged since the last hold: {len(problems)} item(s): {ids}'}))
        elif not hook.get('stop_hook_active') or progressed(hook):
            held(hook, problems)
            print(json.dumps({'decision': 'block', 'reason': 'Before this turn ends: ' + ' | '.join(problems), 'systemMessage': msg}))
        else:
            print(json.dumps({'systemMessage': msg + ' · NOT FIXED: ' + ' | '.join(x[:90] for x in problems)}))

if __name__ == '__main__':
    try: main()
    except Exception as e:  # (a state line that broke must never stop a turn ending)
        print(json.dumps({'systemMessage': f'STATE: turn-end.py could not read the state ({str(e)[:120]})'}))

#!/usr/bin/env python3
"""plans.py - EVERY PLAN'S PROGRESS, KEPT WHERE THE TRAINING BOARD'S PLANS TAB READS IT.

ONE JSON PER PLAN (2026-12-11): .workbench/plans/<name>.json holds the whole plan, its words, steps, Status log and Next;
PLAN-<name>.md is generated from it (see "ONE JSON PER PLAN" below). Before that, a plan's words stayed in its .md and only
its progress was kept in the ledger, because
the plans write their steps in different ways (numbered items, tracks, stages) and no parser reads all of them reliably. The
consultant keeps the ledger in step with the work at the same moments as the app's task list: a step goes running when work
on it starts and done when it lands (with its commit), and the plan's next step is rewritten. Every write also rewrites
.workbench/plans.json, the one file the board reads (tool/trainboard: GET /api/state?part=plans). That file also carries each
plan file's title, Confirmed line, newest Status entry and Next line, read from the markdown at export time.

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
  python3 plans.py new <name> [draft] ["<title>"] --repos "<repo ...>"   a new plan, no steps yet, its Repos line written (its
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
  python3 plans.py add <name> <id> "<step>" [status] [--group G] [--note N]
  python3 plans.py set <name> <id> <status> [note] [--commit SHA]
  python3 plans.py note <name> <id> "<note>"
  python3 plans.py state <name> <state>            confirmed or running only while plan-check.sh passes (else refused)
  python3 plans.py next <name> "<the next step, in words>"
  python3 plans.py rm <name> <id>
  python3 plans.py asked <name> <id> ["<q>"]          the person was ASKED about a blocked step (AskUserQuestion); the Stop
                                                    hook stamps this itself when a question names the step's id, and
                                                    blocks a turn end while a blocked step is not asked since it changed
  python3 plans.py watch <name> <id> --session <uuid> [--quiet <min>]   a step a CHILD SESSION runs: its own process (the
                                                    --session-id=<uuid> on its command line) and its transcript as the log, so
                                                    the wake fires when that session ends or goes quiet
  python3 plans.py watch <name> <id> "<regex>" --log <path> [--quiet <min>]   the process that covers a running step AND
                                                    the log it writes (a path under Public or absolute). turn-end.py counts
                                                    the step as running only while both hold: a live process matches, and
                                                    the log grew in the last <min> minutes (20 by default; a stage known to
                                                    be quiet longer says so). A process with a still log is STALLED.
  python3 plans.py watch <name> <id> --agent <repo>:<branch>|none --log <path> [--quiet <min>]   a step a SUBAGENT works (none: no worktree):
                                                    running while its progress log (or worktree) grows; it ends its own step
                                                    (plans.py set). EVERY watch needs --log and a --quiet of at most 60 min,
                                                    and a step is set running only once watched: ANY ACTIVE PLAN WORK MUST
                                                    BE MONITORABLE (the person, 2026-12-16)
  python3 plans.py watch <name> <id> --halo <job> [--quiet <min>]   a Halo job: starts halo/mirror.sh (its newest log line to a
                                                    local log every 5 min), owns the job, needs halo
  python3 plans.py running                          THE RESUME VIEW: every running step, its watch, its log's newest line,
                                                    what it owns and its brief (read after a context reset)
  python3 plans.py inuse <worktree name>            exit 1 while a process works in that worktree (wt.sh land asks first)
  (DURABILITY, the person 2026-12-16: one writer at a time (plans/.lock), unique temp files, a wake that reports a
   watch it cannot read instead of crashing and ends when plans.py changes)
  python3 plans.py brief <name> <id> --task <file> --log <path> [--machine mac|halo|phone|none] [--worktree <repo>:<name>]
                                                    THE AGENT BRIEF (the person 2026-12-16): the task plus the standing rules
                                                    (scope, monitorable, swap, engine sharing, hygiene, measure, end), written to
                                                    scratch/briefs/<plan>-<id>.md; send its text as the agent's prompt. watch
                                                    --agent refuses a step whose brief lacks a rule
  python3 plans.py agent <name> <id> <agent id>     AGENT OWNERSHIP (the person 2026-12-16): the agent that works the step,
                                                    recorded at launch; an agent-watched step is set running only once it is
  python3 plans.py agent-ended <agent id> ["<report>"]   its report arrived: a step it leaves running wakes and holds the turn
  (HALO FILE CLEANUP, the person 2026-12-16: an entry in the Halo's ~/crew-consult that is not shared tooling (HALO_SHARED) and
   no open step owns (halopath:crew-consult/<entry>), or a running Halo job no running step owns (halo:<job>), holds the turn)
  (PHONE FILE CLEANUP, the person 2026-12-16: a file in a phone's /data/local/tmp that no open step owns holds the turn)
  python3 plans.py owns <name> <id> <kind>:<what>...   what a step started: server:<port> halo:<job> halopath:<path> haloport:<port> phone:<path> worktree:<name>
                                                    path:<path> pid:<pid>. HYGIENE (the person 2026-12-16): the step is not set
                                                    done/failed/dropped while any is still there, and a model server no running
                                                    step owns is an orphan that holds the turn
  python3 plans.py release <name> <id> <kind>:<what> "<why>"   handed on or kept on purpose, said
  python3 plans.py engines [<model name part>]   the model servers up on the Mac (port, model, build, GB); with a model, the
                                                    port to SHARE (exit 1 if none). ENGINE SHARING (the person 2026-12-16): one
                                                    server per model file; arms and agents are its clients. Two of one model
                                                    refuse set running, fire the wake and hold the turn, as swap does
  (SWAP SAFETY, the person 2026-12-16: a step that uses the Mac is not set running while macOS reports under 35% free or more
   than 3 model servers are up; the wake fires when either happens, and the Stop hook says so)
  python3 plans.py wait <name> <id> <on>[,<on>] "<why>"   the step waits, and on what, in a form the Stop hook checks
: halo | phone | mac (flagged while that is
                                                    free), <plan>:<step> (flagged once that step is done or dropped),
                                                    plan:<plan> (flagged once that plan is done), person (must be asked,
                                                    AskUserQuestion naming the id, since the step last changed). A wait writes its own
                                                    Status entry; --next "<text>" writes the Next line with it
  python3 plans.py needs <name> <id> <res>[,<res>]   what a step needs to be worked: halo | phone | mac | person (turn-end.py's
                                                    idle check: EVERY pending or not-running step whose needs are free
                                                    blocks a turn end; each free phone or Halo goes to one plan, by
                                                    PRIORITY in turn-end.py; a waiting step is checked by its "waits")
  python3 plans.py paths <name> <id> <path>[,<path>...] | none   what a step MADE on disk, a path under Public (".workbench/x") or on
                                                    the Halo ("Halo:crew-consult/x"). hygiene.py reads it: a path
                                                    only dropped steps name is freeable, said with the step; one a live step
                                                    also names is kept. --add appends to what is there
  python3 plans.py wake [--max <min>]               THE LOOP'S WAKE: run with Bash run_in_background, it returns when the work
                                                    changes, so the harness wakes the session to go on: a running step of an
                                                    active plan whose watched process ended, whose log went quiet past its
                                                    quiet minutes, or <max> minutes (default 50) for a fresh look. turn-end.py
                                                    blocks a turn end while steps run and no wake is armed
  python3 plans.py adopt <PLAN-name.md>             a plan file written in Public/.workbench moves into the repo
                                                    (AndroidCrew/workbench) and is linked back; turn-end.py blocks a turn
                                                    end while a PLAN-*.md there is not adopted
  python3 plans.py export                           plans.json again (the board asks for it when it is over 20 s old)"""
import glob, json, os, re, sys, time

# (TRACKED IN THE ANDROIDCREW REPO, workbench/: this file, turn-end.py, wt.sh, every PLAN-*.md and ledger live in AndroidCrew/workbench, and Public's
# .workbench links to them (plans/, done/, each PLAN-*.md, the scripts). Paths stay Public/.workbench/..., so every caller and
# the Stop hook read as before; turn-end.py commits the plan files when they change.)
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
PLAN_STATES = ('draft', 'confirmed', 'running', 'paused', 'done', 'shelved')
STEP_STATUSES = ('pending', 'running', 'waiting', 'blocked', 'done', 'dropped')
RESOURCES = ('halo', 'phone', 'mac', 'person')
SKIP = {'PLAN.md', 'PLAN-TEMPLATE.md'}


def die(msg):
    sys.exit('plans.py: ' + msg)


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
    """where its generated .md lives: the repo's workbench (done/ for a finished plan's file), linked from Public/.workbench"""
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
        })
    order = {'running': 0, 'paused': 1, 'confirmed': 2, 'draft': 3, 'done': 4, 'shelved': 5}
    plans.sort(key=lambda p: (order.get(p['state'], 9), p.get('num') or 1e9))
    tmp = f'{OUT}.{os.getpid()}.tmp'
    json.dump({'at': time.time(), 'plans': plans}, open(tmp, 'w'), ensure_ascii=False)
    os.replace(tmp, OUT)
    return plans


def line(p):
    c = p['count']; total = sum(c.values()) - c['dropped']
    run = [s['id'] for s in p['steps'] if s['status'] == 'running']
    return (f"{p.get('num') or '-':>2}. {p['plan']:<12} {p['state']:<9} {c['done']}/{total} done" + (f", running {', '.join(run)}" if run else '')
            + (f", blocked {c['blocked']}" if c['blocked'] else '') + (f" · next: {p['next'][:90]}" if p['next'] else ''))


def wake(a):
    """returns (prints why) when a watched running step of a running or confirmed plan ended or went quiet, or after --max minutes"""
    import subprocess
    mx = float(a[a.index('--max') + 1]) * 60 if '--max' in a else 50 * 60
    t0 = time.time()
    me = os.path.abspath(__file__); born = os.path.getmtime(me)
    def watched():
        ps = subprocess.run(['ps', '-axo', 'command='], capture_output=True, text=True).stdout
        ps = '\n'.join(l for l in ps.splitlines() if 'plans.py wake' not in l and 'turn-end.py' not in l)
        out = {}
        for lp in glob.glob(os.path.join(LEDGERS, '*.json')):
            try: L = json.load(open(lp))
            except (OSError, ValueError): continue
            if L.get('state') not in ('running', 'confirmed'): continue
            for st in L.get('steps') or []:
                if st.get('status') != 'running' or not (st.get('watch') or st.get('agent')): continue
                key = f"{L['plan']} {st['id']}"
                try: out[key] = one(L, st, ps)
                except Exception as e: out[key] = f'its watch could not be read ({type(e).__name__}: {str(e)[:80]})'
        return out
    def one(L, st, ps):
        if st.get('agent_ended'): return 'its agent ended: read its report and set the step'
        if st.get('agent'):
            k, why = agent_state(st, float(st.get('quiet') or 20))
            return 'running' if k == 'running' else why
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
            return 'its process ended' + (f': "{end[:120]}"' if end else ' (its log says no end)')
        lg = st.get('log')
        if lg:
            lp_ = lg if os.path.isabs(lg) else os.path.join(os.path.dirname(WB), lg)
            q = (time.time() - os.path.getmtime(lp_)) / 60 if os.path.exists(lp_) else 0
            if q > float(st.get('quiet') or 20): return f'its log quiet {int(q)} min'
        return 'running'
    first = watched()
    live = {k for k, v in first.items() if v == 'running'}
    if not live: print('WAKE: no watched step is running: ' + ('; '.join(f'{k}: {v}' for k, v in first.items()) or 'none')); return
    print(f"WAKE armed over {', '.join(sorted(live))}", flush=True)
    while time.time() - t0 < mx:
        time.sleep(20)
        now = watched()
        changed = [f'{k}: {now.get(k, "no longer running in its ledger")}' for k in sorted(live) if now.get(k) != 'running']
        if changed: print('WAKE: ' + '; '.join(changed)); return
        g = mac_guard()
        if g: print('WAKE: SWAP SAFETY: ' + g + ': stop or share model servers now'); return
        if os.path.getmtime(me) != born: print('WAKE: plans.py changed since this wake was armed: arm it again (python3 .workbench/plans.py wake)'); return
    print(f'WAKE: {int(mx / 60)} min with nothing ended: look again')


MAC_SERVERS_MAX = 3   # (model servers on the Mac at once: crew_serve, llama-server, mlx; parallel arms share an engine)
MAC_PRESSURE_MIN = 35   # (% of memory macOS reports free, memory_pressure; under it the Mac pages)


def engines():
    """[{pid, model, port, build, gb}] for every model server up on the Mac (crew_serve <model> <port> ..., llama-server -m <model>
    --port <port>, mlx_lm.server --model <model> --port <port>), the registry an agent reads to SHARE an engine (plans.py engines)"""
    import subprocess
    out = []
    for l in subprocess.run(['ps', '-axo', 'pid=,rss=,command='], capture_output=True, text=True).stdout.splitlines():
        if 'grep' in l or not re.search(r'(crew_serve|llama-server|mlx_lm\.server|ollama serve)\s', l): continue
        pid, rss, cmd = l.split(None, 2)
        a = cmd.split()
        model = port = ''
        if 'crew_serve' in a[0]:
            model, port = (a[1] if len(a) > 1 else ''), (a[2] if len(a) > 2 else '')
        else:
            for i, x in enumerate(a[:-1]):
                if x in ('-m', '--model'): model = a[i + 1]
                if x == '--port': port = a[i + 1]
        out.append({'pid': int(pid), 'model': model, 'port': port, 'build': os.path.basename(os.path.dirname(a[0])) or a[0], 'gb': int(rss) / 1048576})
    return out


def shared_problem():
    """ENGINE SHARING (the person, 2026-12-16, "make engine sharing a plan rule enforced by plans.py"): two servers of one model file
    on the Mac is a waste that becomes swap (seven copies of one 1.7B took swap to 13 GB that day). '' or why"""
    by = {}
    for e in engines(): by.setdefault(os.path.realpath(e['model']) if e['model'] else e['pid'], []).append(e)
    dup = [v for v in by.values() if len(v) > 1]
    return '; '.join(f"{len(v)} servers of {os.path.basename(v[0]['model'])} (ports {', '.join(x['port'] for x in v)}): share one"
                     for v in dup)


OWN_KINDS = ('server', 'halo', 'halopath', 'haloport', 'phone', 'worktree', 'path', 'pid')


def owned_live(r):
    """is a resource a step owns still there? r is <kind>:<what>: server:<port> (a process listens there), halo:<job> (running on the
    Halo), halopath:<path> and haloport:<port> (on the Halo, over ssh), phone:<path> (exists on the attached phone), worktree:<name> (Public/.worktrees/<name>), path:<path> (exists here), pid:<pid>"""
    import subprocess
    k, _, w = r.partition(':')
    if k == 'server':
        return bool(subprocess.run(['lsof', '-nP', f'-iTCP:{w}', '-sTCP:LISTEN', '-t'], capture_output=True, text=True).stdout.strip())
    if k == 'halo':
        hp = os.path.join(WB, 'halo')
        if hp not in sys.path: sys.path.insert(0, hp)
        try:
            import halo
            return halo.state(w) == 'running'
        except Exception: return False
    if k in ('halopath', 'haloport'):
        # (on the Halo, read over ssh: halopath:<path> (absolute, or under ~), haloport:<port> (a process listens there). A Halo that
        #  does not answer counts as still there: a step is never closed on a check that could not be made)
        hp = os.path.join(WB, 'halo')
        if hp not in sys.path: sys.path.insert(0, hp)
        try:
            import halo
            if k == 'halopath':
                code, out = halo.there(f'test -e {shlex_q(w) if w.startswith("/") else "~/" + shlex_q(w)} && echo THERE || echo GONE')
            else:
                if not w.isdigit(): return True
                code, out = halo.there(f'ss -ltn 2>/dev/null | grep -q ":{w} " && echo THERE || echo GONE')
            return 'GONE' not in out
        except Exception: return True
    if k == 'phone':
        # (every attached phone: a path left on any of them is still there; no phone attached cannot prove it gone)
        ds = phones()
        if not ds: return True
        return any(subprocess.run(['adb', '-s', d, 'shell', f'ls -d {shlex_q(w)}'], capture_output=True, text=True, timeout=20).returncode == 0
                   for d in ds)
    if k == 'worktree':
        return os.path.isdir(os.path.join(os.path.dirname(WB), '.worktrees', w))
    if k == 'path':
        return os.path.exists(w if os.path.isabs(w) else os.path.join(os.path.dirname(WB), w))
    if k == 'pid':
        try: os.kill(int(w), 0); return True
        except (OSError, ValueError): return False
    return False


PHONE_TMP = '/data/local/tmp'
PHONE_NOT_OURS = {'.studio', 'dalvik-cache', 'vysor.pwd'}   # (Android Studio's, the runtime's, Vysor's: on the phone before any of our runs)


def phones():
    """serials of the attached phones (adb devices), [] when none or adb is missing"""
    import subprocess
    try: out = subprocess.run(['adb', 'devices'], capture_output=True, text=True, timeout=8).stdout
    except (OSError, subprocess.TimeoutExpired): return []
    return [l.split()[0] for l in out.splitlines()[1:] if l.strip().endswith('device')]


def phone_orphans():
    """PHONE FILE CLEANUP (the person, 2026-12-16: "make phone file cleanup a plan rule enforced by plans.py"): entries in the phones'
    /data/local/tmp that no open step owns (plans.py owns <plan> <id> phone:<path>; an open step is any not done or dropped, so a
    waiting step keeps its bench files on purpose). Found that day: 2.6 GB of earlier runs (ks13b, ellama69, bb-head, bb-pin) that no
    plan named. [why], empty when clean"""
    import subprocess
    ds = phones()
    if not ds: return []
    owned = set()
    for lp in glob.glob(os.path.join(LEDGERS, '*.json')):
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        for st in L.get('steps') or []:
            if st.get('status') in ('done', 'dropped'): continue
            for r in st.get('owns') or []:
                if r.startswith('phone:' + PHONE_TMP + '/'): owned.add(r[len('phone:' + PHONE_TMP + '/'):].split('/')[0])
    out = []
    for d in ds:
        try: ls = subprocess.run(['adb', '-s', d, 'shell', f'ls -A {PHONE_TMP}'], capture_output=True, text=True, timeout=15).stdout.split()
        except subprocess.TimeoutExpired: continue
        for e in ls:
            if e not in owned and e not in PHONE_NOT_OURS:
                out.append(f"phone {d}: {PHONE_TMP}/{e} is owned by no open step: remove it (pull what must be kept first), or plans.py owns <plan> <step> phone:{PHONE_TMP}/{e}")
    return out


HALO_SHARED = {   # (the Halo's ~/crew-consult entries that are shared tooling or stores, kept on purpose, each with why)
    'bin': 'helper binaries', 'gguf-py': 'gguf conversion library', 'llama-latest': 'llama.cpp head build (servers, converters)',
    'logs': 'every Halo job log (halo.py)', 'throttle.sh': 'load throttle', 'train-venv': 'the training environment',
    'vulkan-sdk': 'Vulkan SDK for builds', 'native': 'the engine build the Halo twin plays with', 'train': 'the trainers',
    'loop': 'the RSI loop', 'loopdata': 'the RSI loop data', 'ggufs': 'the model store (every model file the plays use)',
}


def halo_orphans():
    """HALO FILE CLEANUP (the person, 2026-12-16: "make halo file cleanup a plan rule enforced by plans.py"): every top-level entry
    in the Halo's ~/crew-consult is shared tooling (HALO_SHARED) or owned by an open step (plans.py owns <plan> <id>
    halopath:crew-consult/<entry>), and every Halo job still running is owned by a RUNNING step (halo:<job>). Found that day: an ASAN
    build (2.3 GB), an old HVX build, a FLUX bridge and the parked Majorana (5.6 GB) that no plan named. [why]; [] when the Halo
    does not answer (no claim either way)"""
    owned, jobs = set(), set()
    for lp in glob.glob(os.path.join(LEDGERS, '*.json')):
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        for st in L.get('steps') or []:
            if st.get('status') in ('done', 'dropped'): continue
            for r in st.get('owns') or []:
                k, _, w = r.partition(':')
                if k == 'halopath':
                    w = re.sub(r'^/home/[^/]+/', '', w).lstrip('~/')
                    if w.startswith('crew-consult/'): owned.add(w[len('crew-consult/'):].split('/')[0])
                if k == 'halo' and st.get('status') == 'running': jobs.add(w)
    hp = os.path.join(WB, 'halo')
    if hp not in sys.path: sys.path.insert(0, hp)
    try:
        import halo
        code, out = halo.there('cd ~/crew-consult 2>/dev/null && ls -A; echo @@JOBS; cd logs 2>/dev/null && for p in *.pid; do '
                               'j=${p%.pid}; [ -f $j.exit ] || { kill -0 $(cat $p) 2>/dev/null && echo $j; }; done', timeout=20)
    except Exception: return []
    if '@@JOBS' not in out: return []
    ents, _, js = out.partition('@@JOBS')
    why = [f"Halo: ~/crew-consult/{e} is owned by no open step: remove it (pull what must be kept first), or plans.py owns <plan> "
           f"<step> halopath:crew-consult/{e}" for e in ents.split() if e not in HALO_SHARED and e not in owned]
    why += [f"Halo: job {j} runs and no running step owns it: stop it (halo.py stop {j}), or plans.py owns <plan> <step> halo:{j}"
            for j in js.split() if j not in jobs]
    return why


def shlex_q(x):
    import shlex
    return shlex.quote(x)


def orphans():
    """HYGIENE (the person, 2026-12-16: "make server cleanup a plan rule enforced by plans.py ... more broadly, hygiene"): model
    servers up on the Mac that no RUNNING step owns (plans.py owns <plan> <id> server:<port>). A server outlives its work when its
    step ends without stopping it; seven did that day. [why], empty when clean"""
    owned = set()
    for lp in glob.glob(os.path.join(LEDGERS, '*.json')):
        try: L = json.load(open(lp))
        except (OSError, ValueError): continue
        for st in L.get('steps') or []:
            if st.get('status') == 'running':
                owned |= {r.split(':', 1)[1] for r in st.get('owns') or [] if r.startswith('server:')}
    return [f"server :{e['port']} ({os.path.basename(e['model'])}, {e['gb']:.1f} GB, pid {e['pid']}) is owned by no running step: "
            f"stop it, or plans.py owns <plan> <step> server:{e['port']}" for e in engines() if e['port'] not in owned]


BRIEFS = os.path.join(WB, 'scratch', 'briefs')
BRIEF_MARKS = ('SCOPE:', 'MONITORABLE:', 'SWAP SAFETY:', 'ENGINE SHARING:', 'HYGIENE:', 'MEASURE:', 'END:')


def brief_rules(plan, sid, log, machine, wt):
    """THE STANDING RULES EVERY AGENT BRIEF CARRIES (the person, 2026-12-16: "make agent briefs a plan rule enforced by plans.py").
    Each paragraph is a rule the person set that day or before; a brief without one is refused by plans.py watch --agent"""
    P = f'python3 {WB}/plans.py'
    land = (f"Your worktree: {ROOT}/.worktrees/{wt.split(':')[1]}/{wt.split(':')[0]} (branch work/{wt.split(':')[1]}). "
            f"Land with bash {WB}/wt.sh land {wt.split(':')[0]} {wt.split(':')[1]} \"<plain title>\" <body file>; "
            "landing bodies carry no plan ids and no \"the person\"; .md/.json/.yaml pass npx --yes prettier@3.10.2 --check (run --write first). "
            "Never git push; commit only on your branch.") if wt else "You have no worktree: write no code into any repository, commit nothing."
    return f"""
---- STANDING RULES (plan {plan}, step {sid}; written by plans.py brief) ----
SCOPE: you work for the consultant session, only under {ROOT}/: no board cards, no tools of the parent repo, never git push. {land} CONSULTANT.md there holds standing knowledge (166 KB+): grep it, never read it whole. Work files go in the folder of your log below.
MONITORABLE: append a timestamped line (date -u +%Y-%m-%dT%H:%M:%SZ) to {log} at each meaningful step and at least every 15 minutes, also while a long job runs (what runs, how far, spend so far). The plan watches that file; quiet past the step's limit reads as stalled.
SWAP SAFETY: before starting anything heavy on the Mac, python3 {WB}/halo/halo.py mac 4 must pass (it refuses under 35% free by memory pressure). Never start work while it refuses; long runs go in the background; no foreground sleep. This step's machine: {machine}.
ENGINE SHARING: one model server per model file on the Mac. Before starting a server run {P} engines <model name part>: use the port it prints as a client (at most 4 requests in flight, never stop it); start one only if none is up and halo.py mac passes, then register it (HYGIENE). The Halo: python3 {WB}/halo/halo.py status|fits|run|log|wait|stop, low priority, only under ~/crew-consult.
HYGIENE: register everything you start that outlives a command, the moment it exists: {P} owns {plan} {sid} server:<port> | halo:<job> | halopath:<path on the Halo> | haloport:<port on the Halo> | phone:<path> | worktree:<name> | path:<path> | pid:<pid>. Stop and remove it before you end; one that must stay is released with its reason: {P} release {plan} {sid} <kind>:<what> "<why>". The step cannot be set done while anything it owns is still there.
MEASURE: never quote a number from an unfinished run; give n and spread (se or a 95% interval); time or measure the unchanged thing twice where noise matters; say the spend.
END: {P} set {plan} {sid} done "<one-line result>" (or failed "<why>"); retry once on FileNotFoundError on plans.json.tmp. Your final message is the report: plain English, numbers with n and spread, what landed (commit) or not, what you recommend next.
"""


def brief_ok(path):
    """[missing marks] of a brief file (empty when every standing rule is in it)"""
    try: t = open(path).read()
    except OSError: return list(BRIEF_MARKS)
    return [m for m in BRIEF_MARKS if m not in t]


def mac_guard():
    """SWAP SAFETY ON THE MAC (the person, 2026-12-16: "careful with swap on the mac", then "make swap safety a plan rule enforced
    by plans.py"): '' when the Mac is safe, else why not. That day seven copies of one 1.7B (~3 GB each) and the picker (7 GB) took
    swap to 13 GB while the free-page count said 10 GB free. Two readings: macOS's own memory pressure (swap "used" only falls as old
    pages are read back, so it is reported, not gated), and the number of model servers up"""
    import subprocess
    why = []
    out = subprocess.run(['memory_pressure'], capture_output=True, text=True).stdout
    m = re.search(r'free percentage: ([0-9]+)%', out)
    if m and int(m.group(1)) < MAC_PRESSURE_MIN:
        why.append(f'the Mac is paging ({m.group(1)}% free by memory pressure, floor {MAC_PRESSURE_MIN}%)')
    ps = subprocess.run(['ps', '-axo', 'rss=,command='], capture_output=True, text=True).stdout.splitlines()
    srv = [l for l in ps if re.search(r'(crew_serve|llama-server|mlx_lm\.server|ollama serve)\s', l) and 'grep' not in l]
    if len(srv) > MAC_SERVERS_MAX:
        gb = sum(int(l.split()[0]) for l in srv) / 1048576
        why.append(f'{len(srv)} model servers are up ({gb:.0f} GB; at most {MAC_SERVERS_MAX}: parallel arms share an engine)')
    sp = shared_problem()
    if sp: why.append('ENGINE SHARING: ' + sp)
    return '; '.join(why)


QUIET_MAX = 60   # (minutes: a watch quieter than this cannot show a stall in time; the work writes progress lines more often)


def monitorable(o):
    """ANY ACTIVE PLAN WORK MUST BE MONITORABLE (the person, 2026-12-16): every watch carries a progress log that grows while the
    work goes on, and a quiet limit short enough that a stall shows. A final report or a worktree that only changes at the end is
    not a watch (RES and NEVR were first watched on an empty report file, and a subagent's tooling commit read as its end)"""
    if not o.get('log'):
        die('a watch needs --log <its progress log>: a file the work appends a timestamped line to at each meaningful step and at '
            'least every 15 minutes, also while a long job runs (ANY ACTIVE PLAN WORK MUST BE MONITORABLE)')
    if 'quiet' in o and float(o['quiet']) > QUIET_MAX:
        die(f'--quiet {o["quiet"]} is longer than {QUIET_MAX} min: a stall would not show in time. Have the work log more often '
            f'(a mirror of a remote job\'s log counts: halo/mirror.sh)')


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


READ_ONLY = ('wake', 'engines', 'show', 'md', 'export', 'running', 'inuse', 'log-tail')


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


def main(a):
    _held = lock() if a and a[0] not in READ_ONLY else None
    if a and a[0] == 'wake': wake(a[1:]); return
    if a and a[0] == 'agent-ended':
        # (its report arrived: every step that agent works is marked, and a step it leaves running says so to the wake and the Stop hook)
        if len(a) < 2: die('agent-ended <agent id> ["<what it reported>"]')
        hit = []
        for lp in sorted(glob.glob(os.path.join(LEDGERS, '*.json'))):
            L = json.load(open(lp)); ch = False
            for st in L.get('steps') or []:
                if st.get('agent_id') == a[1] and not st.get('agent_ended'):
                    st['agent_ended'] = time.time(); ch = True; hit.append(f"{L['plan']} {st['id']} ({st['status']})")
                    L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': time.time(),
                                                    'text': f"{st['id']}: its agent ended" + (f": {a[2][:200]}" if len(a) > 2 else '')})
            if ch: save(L)
        print('agent ended; its steps: ' + (', '.join(hit) or 'none recorded'))
        return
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
        lo = subprocess.Popen(['lsof', '-nP', '-d', 'cwd', '-Fpn'], stdout=subprocess.PIPE, text=True); kids.add(str(lo.pid))
        lo_out = lo.communicate()[0]
        for l in (lo_out.split('\np')[1:] if os.path.isdir(wt) else []):
            pid, _, rest = l.partition('\n')
            if (f'n{wt}\n' in rest + '\n' or f'n{wt}/' in rest) and pid.strip('p') not in anc and pid.strip('p') not in kids: pids.append(pid.strip('p'))
        if pids:
            print(f'{a[1]}: {len(pids)} process(es) have their working folder in {wt} (pids {", ".join(pids[:8])}): it is in use'); sys.exit(1)
        print(f'{a[1]}: nothing runs in it'); return
    if a and a[0] == 'engines':
        # (the registry: which model servers are up, so work SHARES one; with a model name, the port to use, exit 1 if none)
        es = engines()
        want = a[1] if len(a) > 1 else ''
        hit = [e for e in es if want and want in os.path.basename(e['model'])]
        for e in (hit if want else es): print(f"port {e['port'] or '?'}  {os.path.basename(e['model'])}  build {e['build']}  {e['gb']:.1f} GB  pid {e['pid']}")
        if not es: print('no model server is up')
        g = mac_guard()
        if g: print('NOT SAFE: ' + g)
        if want and not hit:
            print(f'no server of {want} is up: start ONE only if halo.py mac passes, and say its port so the rest share it')
            sys.exit(1)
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
        for s in L['steps']:
            print(f"  {s['id']:<6} {s['status']:<8} {s['step']}" + (f"  <{','.join(s['needs'])}>" if s.get('needs') else '') + (f"  (waits on {','.join(s['waits'])})" if s.get('waits') else '') + (f"  [{s['commit']}]" if s.get('commit') else '') + (f"  - {s['note']}" if s.get('note') else ''))
        return
    if cmd == 'new':
        o, a = opts(a, {'repos'})
        if os.path.exists(path(a[0])): die(f'{a[0]} has a ledger already')
        if a[0].isdigit(): die('a plan name is not only digits: digits name a plan by its number')
        if not o.get('repos'): die('new needs --repos "<repo ...>": the repositories the plan changes (plan-check.sh reads them; the loop refuses a plan with none)')
        st = a[1] if len(a) > 1 else 'draft'
        if st != 'draft': die('a new plan is a draft: confirm it with plans.py confirm <name> "<the person\'s words>" once they have (that also checks it is ready for the loop)')
        save({'plan': a[0], 'file': f'PLAN-{a[0]}.md', 'state': st, 'title': a[2] if len(a) > 2 else f'PLAN-{a[0]}',
              'body': set_line('', 'Repos', o['repos']), 'log': [], 'next': '', 'steps': []}); return
    if cmd == 'confirm':
        o, a = opts(a, {'known-untracked', 'known-changed'})
        if len(a) < 2 or not a[1].strip(): die('confirm <name> "<the person\'s words>": their words, as they gave them')
        L = load(a[0]); before = (L.get('body', ''), L['state'])
        if not re.search(r'^Repos: *\S', L.get('body', ''), re.M): die(f'{a[0]} names no repository: add its Repos line first (the .md, then absorb)')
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
    o, a = opts([x if x != '--add' else '--add=1' for x in a], {'group', 'note', 'commit', 'log', 'quiet', 'later', 'session', 'next', 'agent', 'task', 'machine', 'worktree', 'brief', 'halo'})
    if '--add=1' in a: a.remove('--add=1'); o['add'] = '1'
    L = load(a[0])
    if cmd == 'add':
        sid, text = a[1], a[2]; status = a[3] if len(a) > 3 else 'pending'
        if status not in STEP_STATUSES: die('status is one of ' + ', '.join(STEP_STATUSES))
        if any(s['id'].lower() == sid.lower() for s in L['steps']): die(f'{L["plan"]} has a step "{sid}" already')
        if status == 'running': die(f'a step is added pending or waiting, then watched (plans.py watch ... --log <its progress log>), then set running: '
                                     f'ANY ACTIVE PLAN WORK MUST BE MONITORABLE')
        L['steps'].append({'id': sid, 'step': text, 'status': status, 'note': o.get('note', ''), 'commit': o.get('commit', ''),
                           'group': o.get('group', ''), 'at': time.time()})
    elif cmd == 'set':
        s = step(L, a[1])
        if a[2] not in STEP_STATUSES: die('status is one of ' + ', '.join(STEP_STATUSES))
        if a[2] in ('done', 'failed', 'dropped') and s.get('owns'):
            live = [r for r in s['owns'] if owned_live(r)]
            if live: die(f'{s["id"]} is not set {a[2]}: it still has {", ".join(live)}. HYGIENE (the person, 2026-12-16): a step ends '
                         f'clean: stop or remove them, or plans.py release {L["plan"]} {s["id"]} <kind>:<what> "<why it stays>"')
            s['owns'] = []
        if a[2] == 'running' and ('mac' in (s.get('needs') or []) or not s.get('needs')):
            g = mac_guard()
            if g: die(f'{s["id"]} is not set running: {g}. SWAP SAFETY (the person, 2026-12-16): stop or share model servers first '
                      f'(a step that runs only on the Halo or the phone says so: plans.py needs {L["plan"]} {s["id"]} halo|phone)')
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
        s['status'] = a[2]; s['at'] = time.time()
        if len(a) > 3: s['note'] = a[3]
        if 'commit' in o: s['commit'] = o['commit']
        if a[2] != 'waiting': s.pop('waits', None)   # (a wait ends with the status: the next waiting says its own "on")
    elif cmd == 'note': step(L, a[1])['note'] = a[2]
    elif cmd == 'detail': step(L, a[1])['detail'] = a[2]
    elif cmd == 'asked':
        s = step(L, a[1]); s['asked'] = time.time()
        if len(a) > 2: s['question'] = a[2]
    elif cmd == 'watch' and 'halo' in o:
        # (A HALO JOB WATCHED HERE: its log lives on the Halo, out of the Stop hook's reach; halo/mirror.sh copies its newest line to a
        #  local log every 5 min. Started here, detached, and owned by the step (HYGIENE), so a watch can never be set without its mirror)
        import subprocess
        job = o['halo']
        if not re.fullmatch(r'[A-Za-z0-9_.-]+', job): die(f'--halo takes a job name, not "{job}"')
        lg = os.path.join(WB, 'scratch', 'halo-mirror', f'{job}.log'); os.makedirs(os.path.dirname(lg), exist_ok=True)
        rx = f'mirror\\.sh {re.escape(job)} '
        ps_ = subprocess.run(['ps', '-axo', 'pid=,command='], capture_output=True, text=True).stdout
        if not re.search(rx, ps_):
            subprocess.Popen(['bash', os.path.join(WB, 'halo', 'mirror.sh'), job, lg, '5'], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, start_new_session=True)
            time.sleep(1)
        s = step(L, a[1]); s['watch'] = rx; s['log'] = lg; s['quiet'] = float(o.get('quiet') or 20); s.pop('agent', None)
        s['needs'] = sorted(set((s.get('needs') or []) + ['halo']))
        s['owns'] = sorted(set((s.get('owns') or []) + [f'halo:{job}']))
        print(f'{s["id"]} watched on the Halo job {job} through {lg}')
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
        if 'log' in o: s['log'] = o['log']
        if 'quiet' in o: s['quiet'] = float(o['quiet'])
    elif cmd == 'wait':
        on = [x for x in a[2].split(',') if x]
        for x in on:
            if not (x in RESOURCES or re.fullmatch(r'plan:[a-z0-9-]+|[a-z0-9-]+:[A-Za-z0-9-]+', x)):
                die(f'wait on is halo | phone | mac | person | <plan>:<step> | plan:<plan>, not "{x}"')
        if len(a) < 4 or not a[3].strip(): die('wait needs its why, in words')
        # (ONE COMMAND FOR ONE CHANGE, 2026-12-15: a wait used to take three more turn ends - the Stop hook then asked for a Status
        #  entry, then a Next line, one at a time. A wait now writes its own Status entry, and --next writes the Next line with it)
        now = time.time()
        s = step(L, a[1]); s['status'] = 'waiting'; s['waits'] = on; s['note'] = a[3]; s['at'] = now
        L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': now, 'text': f"{s['id']} waits on {', '.join(on)}: {a[3]}"})
        if 'next' in o: L['next'] = o['next']; L['next_at'] = now
    elif cmd == 'brief':
        # (THE AGENT BRIEF: the step's task (--task <file>) and the standing rules, written to scratch/briefs/<plan>-<id>.md; the
        #  consultant sends that file's text as the agent's prompt. plans.py watch --agent refuses a step whose brief is missing a rule)
        if 'log' not in o or 'task' not in o: die('brief <plan> <id> --task <file with the task> --log <progress log> [--machine mac|halo|phone|none] [--worktree <repo>:<name>]')
        try: task = open(o['task']).read().strip()
        except OSError: die(f'no task file {o["task"]}')
        wt = o.get('worktree', '')
        if wt and ':' not in wt: die('--worktree takes <repo>:<name>, e.g. AndroidCrew:hvx')
        s = step(L, a[1]); os.makedirs(BRIEFS, exist_ok=True)
        bp = os.path.join(BRIEFS, f"{L['plan']}-{s['id']}.md")
        open(bp, 'w').write(task + '\n' + brief_rules(L['plan'], s['id'], o['log'], o.get('machine', 'mac'), wt))
        s['brief'] = bp; print(bp)
    elif cmd == 'agent':
        # (AGENT OWNERSHIP (the person, 2026-12-16): the step records the agent that works it, the moment it is launched. One live
        #  agent per step; one agent may work several steps. plans.py agent-ended closes the record when its report arrives)
        s = step(L, a[1]); aid = a[2] if len(a) > 2 else ''
        if not re.fullmatch(r'[A-Za-z0-9_-]{6,64}', aid): die('agent <plan> <id> <agent id>')
        if s.get('agent_id') and s['agent_id'] != aid and not s.get('agent_ended'):
            die(f'{s["id"]} is already worked by agent {s["agent_id"]}, not ended: plans.py agent-ended {s["agent_id"]} first')
        s['agent_id'] = aid; s['agent_at'] = time.time(); s.pop('agent_ended', None)
    elif cmd == 'owns':
        # (HYGIENE: what a step started and must leave clean: server:<port> halo:<job> phone:<path> worktree:<name> path:<path> pid:<pid>)
        rs = [x for x in a[2:] if x]
        bad = [x for x in rs if x.partition(':')[0] not in OWN_KINDS or not x.partition(':')[2]]
        if not rs or bad: die('owns takes <kind>:<what> ..., kind one of ' + ', '.join(OWN_KINDS) + (f'; not {bad}' if bad else ''))
        s = step(L, a[1]); s['owns'] = sorted(set((s.get('owns') or []) + rs))
    elif cmd == 'release':
        # (a resource handed on, kept on purpose with its reason, or already gone)
        if len(a) < 4 or not a[3].strip(): die('release <plan> <id> <kind>:<what> "<why it may stay, or where it went>"')
        s = step(L, a[1]); s['owns'] = [x for x in s.get('owns') or [] if x != a[2]]
        L.setdefault('log', []).append({'t': time.strftime('%H:%M'), 'at': time.time(), 'text': f"{s['id']} released {a[2]}: {a[3]}"})
    elif cmd == 'needs':
        r = [x for x in a[2].split(',') if x]
        if not r or any(x not in RESOURCES for x in r): die('needs is one or more of ' + ', '.join(RESOURCES))
        step(L, a[1])['needs'] = r
    elif cmd == 'paths':
        if a[2] == 'none': s = step(L, a[1]); s['paths'] = []; s['made_nothing'] = True; save(L); return   # (it made nothing on disk: said, so hygiene does not ask)
        ps_ = [x.strip() for x in a[2].split(',') if x.strip()]
        for x in ps_:
            if x.startswith('/') or '..' in x or not re.fullmatch(r'(Halo:)?[A-Za-z0-9_.~/-]+', x): die(f'"{x}" is not a path under Public or Halo:<path under ~>')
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
        L['state'] = a[1]
    elif cmd == 'next': L['next'] = a[1]; L['next_at'] = time.time()  # (turn-end.py's (7): a Next older than a step change is stale)
    else: die(__doc__.split('\n\n')[-1])
    save(L)


if __name__ == '__main__':
    main(sys.argv[1:])

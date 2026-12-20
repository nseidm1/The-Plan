#!/usr/bin/env python3
"""lander.py - THE LANDER BRIEF: what a Sonnet agent needs to review and land finished steps, so the consultant keeps only
judgement calls and the person's questions (2026-12-20: every step's review and landing went through one session, serially).

  python3 lander.py <plan> <id> [<id> ...] [--out <file>]

Writes the brief to stdout, or to --out. For each step it names the brief, the worktree and the log (read from plans.json, the
plans folder's PLANS_DIR else .workbench beside The-Plan's folder), then the checklist the lander follows. Nothing here edits a
plan or a repository: the brief is text the lander agent is handed."""
import json, os, sys

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
WB = os.path.abspath(os.environ.get('PLANS_DIR') or os.path.join(os.path.dirname(REPO), '.workbench'))
ROOT = os.path.dirname(WB)

CHECKLIST = """\
YOU ARE THE LANDER. Your job: review each finished step below, prove it, give it a public title and body, land it, and record the
landing. You land work that is green and does what its brief says; you ESCALATE everything else. You never push.

FOR EACH STEP, IN THE ORDER GIVEN:
 1. READ THE DIFF AGAINST THE STEP'S BRIEF. `git -C <worktree> diff main...HEAD` (and `git -C <worktree> log main..HEAD`). The diff
    must do what the brief says: no more (an unrelated edit, a file the brief did not name, a bin/ file another step owns) and no
    less (a part of the brief not done, a test not written). A diff that does MORE or LESS than its brief is NOT landed: ESCALATE it
    (see below).
 2. RERUN EVERY RED/GREEN THE REPORT CLAIMS. The step's report says which tests fail without its change and pass with it. For each:
    swap main's version of the changed (non-test) files into the worktree (`git -C <worktree> checkout main -- <those files>`), run
    the test, see it FAIL; restore the branch's files (`git -C <worktree> checkout HEAD -- <those files>`), run it, see it PASS.
    Finish with `git -C <worktree> status --porcelain` empty: the tree is clean again. A claimed red that passes on main, or a
    green that fails, is an ESCALATION.
 3. RUN THE REPOSITORY'S FORMAT AND ANALYZE (the project's own: e.g. `npx --yes prettier@3.10.2 --check` after `--write` for
    .md/.json/.yaml; `dart format` and `flutter analyze` where the repository is Dart; the repository's test/check.sh where it has
    one). Fix formatting yourself and commit it on the step's branch. A real analyzer error is not yours to fix: ESCALATE.
 4. WRITE A PUBLIC TITLE AND BODY, in <worktree>/../<name>.land.txt (first line the title, a blank line, then the body). Public means
    fit for a public repository and a stranger: say what changed for the user and why, in plain words. NO plan or step ids (an
    upper-case step name such as a plan's step id), NO bare numbers that read as ids (a lone "25" or "2" standing for a plan or a
    ticket; write the count with its noun, "two branches", or leave it out), NO file paths of one machine, NO "WIP", "Merge" or
    "Plans:" opening the title, NO trailers. Say "the user", never "the person". The wording check (bin/public_text.py) refuses
    otherwise, and it runs BEFORE the checks, so a refusal costs seconds: read its reasons and reword.
 5. A CONFLICT IN AN APPEND-ONLY LIST (a test list in check.sh, a changelog, an index of entries, a list of names where each step
    adds a line): resolve it by KEEPING BOTH SIDES, in either order, never dropping a line. Any other conflict is an ESCALATION.
 6. LAND. Where several steps are green, land them together with ONE check run:
      bash <plans folder>/wt.sh land --batch <Repo> "<title>" <body file> <name1> <name2> ...
    (each branch's own <name>.land.txt supplies its title and body; the given title and body are only for a branch without one).
    A single step: bash <plans folder>/wt.sh land <Repo> <name> "<title>" <body file>. It stops at the first branch that does not
    merge cleanly and lands the ones before it: resolve that one (point 5) and land the rest again. The landing-window, in-use and
    scratch guards stay: a refusal is read, never forced (no WT_LAND_NOW, no WT_LAND_BUSY).
 7. RECORD IT. For each landed step: python3 <plans folder>/plans.py set <plan> <id> done "<one-line result; code by: route|hand,
    because ...>" --commit <the landed sha> </dev/null. The sha is the one wt.sh printed ("Landed: <sha> ..."). The result keeps the
    step's own "code by:" line.

ESCALATE, DO NOT LAND, when: the diff does more or less than its brief; a claimed red/green does not reproduce; the analyzer fails
for a real reason; the checks fail on the integrated tree for a reason in a branch's own paths; a conflict is not an append-only
list; the step touches a file a brief says is another step's. Leave its worktree and branch untouched, leave the step as it is, and
report it in one line: the step, what is wrong, the evidence (the command and its last lines). Never fix a step's logic yourself.

STANDING RULES: write only a landing's own files (the .land.txt, formatting); never git push; run long commands in the background
and wait on them with one command; add </dev/null to every plans.py call; a number you quote has its n and spread.

END WITH A REPORT: per step, LANDED (sha, the title) or ESCALATED (why, the evidence), the red/green you reran with what you saw,
and what you changed (formatting, conflict resolutions).
"""


def load():
    p = os.path.join(WB, 'plans.json')
    try: return json.load(open(p))
    except (OSError, ValueError) as e: sys.exit(f'lander.py: cannot read {p}: {e}')


def steps_of(d, plan):
    for L in d.get('plans', []):
        if isinstance(L, dict) and (L.get('plan') == plan or str(L.get('num')) == plan): return L
    sys.exit(f'lander.py: no plan "{plan}" in {os.path.join(WB, "plans.json")}')


def step_block(plan, st):
    sid = st['id']; ag = st.get('agent') or {}
    br = ag.get('branch') or 'work/' + sid.lower()
    name = br.split('/', 1)[-1]
    repo = os.path.basename((ag.get('repo') or '').rstrip('/')) or '<Repo>'
    wt = os.path.join(ROOT, '.worktrees', name, repo)
    brief = st.get('brief') or os.path.join(WB, 'scratch', 'briefs', f'{plan}-{sid}.md')
    log = st.get('log') or ''
    if log and not os.path.isabs(log): log = os.path.join(ROOT, log)
    out = [f'== STEP {sid} (plan {plan}, status {st.get("status", "?")})',
           f'   what:     {st.get("step", "")}',
           f'   brief:    {brief}',
           f'   worktree: {wt}   (branch {br}, repo {repo}, worktree name {name})',
           f'   log:      {log or "(none recorded)"}']
    if st.get('note'): out.append(f'   result:   {st["note"]}')
    out.append(f'   land as:  wt.sh land {repo} {name} ...   (title and body in {os.path.join(ROOT, ".worktrees", name, name + ".land.txt")})')
    return '\n'.join(out)


def main(a):
    out = None
    if '--out' in a:
        i = a.index('--out')
        if i + 1 >= len(a): print(__doc__); return 2
        out = a[i + 1]; a = a[:i] + a[i + 2:]
    if len(a) < 2: print(__doc__); return 2
    plan, ids = a[0], a[1:]
    L = steps_of(load(), plan); by = {s['id']: s for s in L.get('steps', [])}
    missing = [i for i in ids if i not in by]
    if missing: sys.exit(f'lander.py: plan {plan} has no step {", ".join(missing)}')
    text = 'LANDER BRIEF - plan ' + plan + ', steps ' + ', '.join(ids) + '\n\n' + '\n\n'.join(step_block(plan, by[i]) for i in ids) \
        + '\n\n' + CHECKLIST.replace('<plans folder>', WB)
    if out:
        open(out, 'w', encoding='utf-8').write(text); print(out)
    else: sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

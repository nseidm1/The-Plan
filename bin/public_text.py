#!/usr/bin/env python3
"""public_text.py - IS THIS TEXT FIT FOR A PUBLIC REPOSITORY? Commit titles and bodies are read by anyone who clones the
repository, so they say what changed for someone using the app, in plain words, and carry nothing private: no quote of the
person directing the work, no id of a private plan step, no WIP/Merge/Plans: titles, no Plan-step: trailers, no path on one
machine. wt.sh land runs it on every landing's message and refuses one that fails; the hygiene check runs it over the
commits not yet pushed.

  python3 public_text.py message <file>          a commit message (title = first line); exit 1 with the reasons
  python3 public_text.py commits <range>         every commit in a git range (e.g. origin/main..main); exit 1 if any fail
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.realpath(__file__))
WHO = r'(?:the person|the console)'
DATE = r'\d{4}-\d\d-\d\d'


def plan_ids():
    """Step ids of the private plans, where this machine has them: the workspace beside the repository keeps them
    (../../.workbench/plans/*.json, as plans.py reads them); a clone has none, and the other checks still run."""
    ids = set()
    dirs = [os.path.join(os.path.dirname(os.path.dirname(HERE)), '.workbench', 'plans'), os.path.join(HERE, 'plans')]
    if os.environ.get('PLANS_DIR'): dirs.insert(0, os.path.join(os.environ['PLANS_DIR'], 'plans'))   # (the plans folder, where named)
    for d in dirs:
        try: names = os.listdir(d)
        except OSError: continue
        for n in names:
            if not n.endswith('.json'): continue
            try: ids |= {s['id'] for s in json.load(open(os.path.join(d, n))).get('steps', []) if re.search(r'\d', s.get('id', ''))}
            except (OSError, ValueError, KeyError, TypeError): pass
    return ids


def problems(msg, ids=None):
    ids = plan_ids() if ids is None else ids
    title = msg.split('\n', 1)[0].strip()
    out = []
    if not title: out.append('no title')
    if re.match(r'(?i)(wip\b|merge\b|plans:)', title): out.append(f'title starts with WIP, Merge or Plans: ("{title[:60]}")')
    if len(title) > 100: out.append(f'title is {len(title)} characters (100 at most)')
    # (a title says what changed in plain words, as the log's others do: "pickeval.py: the picker server starts with stdin from
    # /dev/null" passed every check here and was the one title in the log a reader could not follow, 2026-12-13)
    if re.match(r'[\w./-]+\.(py|sh|dart|mjs|js|json|cpp|h|kt|md)\b', title): out.append(f'title starts with a file name ("{title[:60]}"): say what changed')
    if re.search(r'/dev/null|\bstdin\b|\bstdout\b|\bstderr\b|\bpkill\b|\bnohup\b|\bssh\b', title): out.append(f'title names shell plumbing ("{title[:60]}"): say what changed for the reader')
    for pat, why in [
        (r'(?im)^\s*Plan-step:', 'a Plan-step: trailer (plan ids stay in the plans)'),
        (r'\bPLAN-[\w-]+', 'a private plan named (PLAN-...)'),
        (r'(?i)\b' + WHO + r'\b', '"the person"/"the console" (say "the user", or say what changed)'),
        (r'(?i)\bconsole\b[^.\n]{0,20}' + DATE, 'a console instruction cited by date'),
        (r'/Users/[A-Za-z]', 'a path on one machine (/Users/...)'),
        (r'\.workbench/', 'a path in the private workspace (.workbench/)'),
    ]:
        m = re.search(pat, msg)
        if m: out.append(f'{why}: "...{msg[max(0, m.start() - 20):m.end() + 20].strip()}..."')
    for i in sorted(ids):
        m = re.search(r'(?<![\w-])\(?' + re.escape(i) + r'(?:[,)]|:\s)', msg)
        if m: out.append(f'a plan step id ({i}): "...{msg[max(0, m.start() - 20):m.end() + 20].strip()}..."')
    return out


def main(a):
    if len(a) == 2 and a[0] == 'message':
        msg = open(a[1], encoding='utf-8').read()
        p = problems(msg)
        for x in p: print('NOT PUBLIC:', x)
        return 1 if p else 0
    if len(a) == 2 and a[0] == 'commits':
        shas = subprocess.run(['git', 'rev-list', '--reverse', a[1]], capture_output=True, text=True, cwd=os.getcwd()).stdout.split()
        ids, bad = plan_ids(), 0
        for s in shas:
            msg = subprocess.run(['git', 'log', '-1', '--format=%B', s], capture_output=True, text=True).stdout
            p = problems(msg, ids)
            if p:
                bad += 1; print(f'{s[:8]} {msg.splitlines()[0][:70] if msg else ""}')
                for x in p: print('    NOT PUBLIC:', x)
        print(f'{len(shas)} commit(s) read, {bad} not public')
        return 1 if bad else 0
    print(__doc__); return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

#!/bin/bash
# serve_test.sh - THE READ-ONLY DASHBOARD (bin/serve.py) against examples/plans on a free port: the JSON has the 3 plans with the
# right counts, the page and its assets are served, POST/PUT/DELETE are refused, it binds 127.0.0.1 by default, and the plans
# folder is not written. No browser.
set -uo pipefail
T="$(cd "$(dirname "$0")/.." && pwd)"
export PLANS_DIR="$T/examples/plans"
before="$(find "$PLANS_DIR" -type f | sort | xargs cat | shasum)"
python3 - "$T" <<'PY'
import json, os, sys, threading, urllib.request, urllib.error, http.client
T = sys.argv[1]; sys.path.insert(0, os.path.join(T, 'bin'))
import serve
n = 0; bad = 0
def check(label, ok):
    global n, bad
    n += 1
    if ok: print('ok   ' + label)
    else: bad += 1; print('FAIL ' + label)
s = serve.make_server()                       # (default host, port 0: a free one)
check('binds 127.0.0.1 by default', s.server_address[0] == '127.0.0.1')
port = s.server_address[1]; threading.Thread(target=s.serve_forever, daemon=True).start()
get = lambda p: urllib.request.urlopen(f'http://127.0.0.1:{port}{p}')
d = json.load(get('/api/plans'))
ps = {p['plan']: p for p in d['plans']}
check('the endpoint returns the 6 plans', sorted(ps) == ['docs-site', 'migrate-db', 'mobile-app', 'onboarding', 'release-notes', 'retire-cron'] and 'now' in d and 'at' in d)
check('onboarding counts', ps['onboarding']['count'] == {'pending': 4, 'running': 1, 'waiting': 1, 'blocked': 0, 'done': 5, 'dropped': 1} and ps['onboarding']['state'] == 'running')
check('migrate-db counts', ps['migrate-db']['count']['done'] == 6 and ps['migrate-db']['count']['waiting'] == 1 and ps['migrate-db']['state'] == 'paused')
check('docs-site counts', ps['docs-site']['count']['done'] == 6 and ps['docs-site']['state'] == 'done')
check('order: running, ready to close, paused, then closed newest first', [p['plan'] for p in d['plans']] == ['onboarding', 'release-notes', 'migrate-db', 'retire-cron', 'mobile-app', 'docs-site'])
check('release-notes is ready to close, the others not', ps['release-notes']['ready_to_close'] and not any(p['ready_to_close'] for p in d['plans'] if p['plan'] != 'release-notes'))
rows = [p for p in d['plans'] if p['state'] in ('done', 'shelved')]
check('compact rows have outcome, finished_at, counts', len(rows) == 3 and all(p['outcome'] and p['finished_at'] and p['count']['done'] for p in rows)
      and [p['finished_at'] for p in rows] == sorted((p['finished_at'] for p in rows), reverse=True) and ps['mobile-app']['state'] == 'shelved')
check('an open plan has no outcome or finish time', ps['onboarding']['outcome'] == '' and ps['onboarding']['finished_at'] is None)
for path, word in (('/', '<title>Plans'), ('/app.js', 'api/plans'), ('/style.css', '.pl-card'), ('/app.js', 'ready to close'), ('/app.js', 'pl-row')):
    r = get(path); check(f'serves {path}', r.status == 200 and word in r.read().decode())
try: get('/../bin/serve.py'); check('no path escape', False)
except urllib.error.HTTPError as e: check('no path escape', e.code == 404)
for m in ('POST', 'PUT', 'DELETE', 'PATCH'):
    c = http.client.HTTPConnection('127.0.0.1', port); c.request(m, '/api/plans', body='{}'); check(f'{m} is refused', c.getresponse().status == 405)
s.shutdown()
sys.exit(1 if bad else 0)
PY
rc=$?
after="$(find "$PLANS_DIR" -type f | sort | xargs cat | shasum)"
[ "$before" = "$after" ] && echo "ok   the plans folder is not written" || { echo "FAIL the plans folder changed"; rc=1; }
[ $rc = 0 ] && echo "serve_test: all checks passed" || echo "serve_test: FAILED"
exit $rc

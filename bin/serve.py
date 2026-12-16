#!/usr/bin/env python3
"""serve.py - A READ-ONLY PLANS DASHBOARD. Standard library only, no build step.

  python3 bin/serve.py [--host 127.0.0.1] [--port 8765]

Serves web/ (one page, plain JS) and GET /api/plans, the JSON that `plans.py export` builds (docs/EXPORT.md). The plans folder
is PLANS_DIR, else plans.py's default. Nothing is written to it: the export goes to a temporary file. Any method but GET and
HEAD is refused with 405. It binds 127.0.0.1 unless told otherwise."""
import argparse, json, os, sys, tempfile, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.realpath(__file__))
WEB = os.path.join(os.path.dirname(HERE), 'web')
sys.path.insert(0, HERE)
TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8'}


def load_plans(plans_dir=None):
    """plans.py's own export, read from the plans folder; the file it writes goes to a temporary folder, not the plans folder"""
    if plans_dir: os.environ['PLANS_DIR'] = plans_dir
    import plans
    with tempfile.TemporaryDirectory() as t:
        plans.OUT = os.path.join(t, 'plans.json')
        plans.export()
        return json.load(open(plans.OUT))


class Handler(BaseHTTPRequestHandler):
    server_version = 'plans-ui'

    def send(self, code, body, ctype, head=False):
        self.send_response(code)
        self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        if not head: self.wfile.write(body)

    def get(self, head=False):
        path = self.path.split('?')[0]
        if path == '/api/plans':
            try: d = load_plans(); d['now'] = time.time(); self.send(200, json.dumps(d, ensure_ascii=False).encode(), 'application/json', head)
            except Exception as e: self.send(500, json.dumps({'error': str(e)}).encode(), 'application/json', head)
            return
        name = 'index.html' if path == '/' else path.lstrip('/')
        f = os.path.realpath(os.path.join(WEB, name))
        if os.path.dirname(f) != os.path.realpath(WEB) or not os.path.isfile(f):
            return self.send(404, b'not found', 'text/plain', head)
        self.send(200, open(f, 'rb').read(), TYPES.get(os.path.splitext(f)[1], 'application/octet-stream'), head)

    def do_GET(self): self.get()
    def do_HEAD(self): self.get(True)

    def refuse(self):
        self.send(405, b'read-only', 'text/plain')
        self.close_connection = True
    do_POST = do_PUT = do_DELETE = do_PATCH = refuse

    def log_message(self, *a): pass


def make_server(host='127.0.0.1', port=0): return ThreadingHTTPServer((host, port), Handler)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='read-only plans dashboard')
    ap.add_argument('--host', default='127.0.0.1'); ap.add_argument('--port', type=int, default=8765)
    a = ap.parse_args()
    load_plans()   # (fails at once, with the reason, if the plans folder cannot be read)
    s = make_server(a.host, a.port)
    print(f'plans dashboard on http://{a.host}:{s.server_address[1]}/', flush=True)
    try: s.serve_forever()
    except KeyboardInterrupt: pass

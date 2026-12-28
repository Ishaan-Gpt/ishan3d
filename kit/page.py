"""Opens the kit's page in a hidden browser: with Page(w,h) as p: p.run('film','still',{...}); p.save('x.png'). Playwright's own Chromium, or Chrome/Edge that is already on the machine."""
import base64, functools, http.server, os, threading
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
class Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript', '.mjs': 'text/javascript', '.gz': 'application/octet-stream', '.json': 'application/json'}
    def log_message(self, *a): pass
    def end_headers(self): self.send_header('Cache-Control', 'no-store'); super().end_headers()
def serve(port=0, root=HERE):
    s = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Quiet, directory=root)); threading.Thread(target=s.serve_forever, daemon=True).start(); return s
class Page:
    def __init__(self, quiet=False): self.quiet = quiet
    def __enter__(self):
        self.srv = serve(); self.pw = sync_playwright().start(); soft = os.environ.get('SOFT', '1' if os.name != 'nt' and os.uname().sysname == 'Linux' else '')
        args = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] if soft else ['--ignore-gpu-blocklist', '--enable-gpu', '--use-angle=d3d11'] if os.name == 'nt' else ['--ignore-gpu-blocklist', '--enable-gpu']; err = None
        for k in ([dict(executable_path=os.environ['CHROME'])] if os.environ.get('CHROME') else []) + ([dict(executable_path='/opt/pw-browsers/chromium')] if os.path.exists('/opt/pw-browsers/chromium') else []) + [{}, dict(channel='chrome'), dict(channel='msedge')]:
            try: self.b = self.pw.chromium.launch(headless=True, args=args, **k); break
            except Exception as e: err = e
        else: raise err
        self.p = self.b.new_page(); self.p.set_default_timeout(0)
        if not self.quiet: self.p.on('console', lambda m: print('page:', m.text)); self.p.on('pageerror', lambda e: print('page error:', e))
        self.p.goto('http://127.0.0.1:%d/index.html' % self.srv.server_address[1]); self.p.wait_for_function('window.up'); return self
    def __exit__(self, *a):
        try: self.b.close(); self.pw.stop()
        finally: self.srv.shutdown()
    def run(self, mod, fn, q=None): return self.p.evaluate('([m,f,q])=>run(m,f,q)', [mod, fn, q or {}])
    def shot(self, q=.95, png=False): return base64.b64decode(self.p.evaluate("([t,q])=>document.querySelector('canvas').toDataURL(t,q).split(',')[1]", ['image/png' if png else 'image/jpeg', q]))
    def save(self, path, q=.95):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True); open(path, 'wb').write(self.shot(q, path.endswith('.png')))

"""Render the Three.js stage on loopback. The renderer advances by frame, never wall time."""
import sys,json,time,threading,argparse,base64,subprocess,mimetypes
from contextlib import contextmanager
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
PROOFS=ROOT/'proofs'
PROOFS.mkdir(exist_ok=True)
class Handle(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        if self.headers.get('Host')!=self.server.url[7:]: return self.send_error(403)
        location=urlparse(self.path).path.lstrip('/')
        p=(ROOT.parent/location).resolve()
        if not (p.is_file() and (p.parent==ROOT and p.suffix in ('.html','.js') or p.is_relative_to(ROOT/'assets') or p.is_relative_to(ROOT.parent/'vendor') or p==ROOT.parent/'car.js')):return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',mimetypes.guess_type(p.name)[0] or 'application/octet-stream')
        self.send_header('Content-Length',str(p.stat().st_size))
        self.end_headers()
        with p.open('rb') as f:
            while block:=f.read(262144):
                self.wfile.write(block)

@contextmanager
def stage(opts,handler=Handle):
    ThreadingHTTPServer.request_queue_size=64
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as web:
        web.url='http://127.0.0.1:'+str(web.server_port)
        threading.Thread(target=web.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(channel='chrome',args=['--enable-gpu','--disable-background-timer-throttling'])
                pg=browser.new_page()
                errors=[]
                def msg(m):
                    if m.type=='error':errors.append(m.text)
                    if m.type in ('error','warning','log'):print(m.text[:2500],flush=True)
                pg.on('pageerror',lambda e:errors.append(str(e)))
                pg.on('console',msg)
                pg.goto(web.url+'/continuous/stage.html')
                if errors:raise RuntimeError(errors)
                print(pg.evaluate('args=>setup(args)',opts),flush=True)
                yield pg,web,errors
                browser.close()
        finally:web.shutdown()
def frames(opts,ts,name):
    with stage(opts) as (pg,srv,errors):
        start=time.monotonic()
        for i,t in enumerate(ts):
            payload=pg.evaluate('''t=>{frame(t);return document.querySelector('canvas').toDataURL("image/png").split(",")[1]}''',t)
            if errors:raise RuntimeError(errors)
            (PROOFS/f'{name}-{t:g}.png').write_bytes(base64.b64decode(payload))
        print(len(ts),'frames',round(time.monotonic()-start,2),'s')
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('name')
    cli.add_argument('ts',nargs='+',type=float)
    cli.add_argument('--opts',default='{}')
    args=cli.parse_args()
    frames({'w':1024,'h':552,'mode':'bench',**json.loads(args.opts)},args.ts,args.name)

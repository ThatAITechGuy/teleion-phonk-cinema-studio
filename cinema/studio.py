"""Local-only studio and deterministic WebGL -> FFmpeg exporter."""
import tracks
import argparse, base64, json, mimetypes, subprocess, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'renders'
OUT.mkdir(exist_ok=True)
MEDIA={'relay.wav':ROOT/'music/relay.wav','relay.json':ROOT/'music/relay.json'}
TRACKS=['relay']
if (ROOT/'music/afterlight.json').is_file() and (ROOT/'music/afterlight.wav').is_file():
    TRACKS.append('afterlight')
    for ext in ['.json','.wav']:
        MEDIA['afterlight'+ext]=ROOT/('music/afterlight'+ext)
if (ROOT/'music/signal.json').is_file() and (ROOT/'music/signal.wav').is_file():
    TRACKS.append('signal')
    for ext in ['.json','.wav']:
        MEDIA['signal'+ext]=ROOT/('music/signal'+ext)
for f in sorted((ROOT.parent/'out').glob('*_beat_grid.json')):
    name=f.stem.removesuffix('_beat_grid')
    if f.with_name(name+'.wav').exists():
        TRACKS.append(name)
        MEDIA[name+'.json']=f
        MEDIA[name+'.wav']=f.with_name(name+'.wav')
for meta in sorted(tracks.LIB.glob('*.json')):
    if meta.with_suffix('.wav').is_file():
        TRACKS.append(meta.stem)
        MEDIA[meta.name]=meta
        MEDIA[meta.stem+'.wav']=meta.with_suffix('.wav')
for film in ('last_tram','night_collector'):
    for ext in ('.wav','.json'):
        MEDIA[film+ext]=ROOT/('music/'+film+ext)
for original in ('godot-tram-cpu-90s.mp4','cinema_observatory-narrated-90s.mp4'):
    MEDIA[original]=ROOT.parent.parent/'motion-lab-2026-11-08-studio/films'/original
EXPORT_TRACKS=TRACKS+['last_tram','night_collector']
LOOKS=['story','harbor','tunnel','bridge']
SIZES={'720p':(1280,720),'1080p':(1920,1080),'4K':(3840,2160),'vertical':(1080,1920),'preview':(768,432)}
job={'state':'idle'}
lock=threading.Lock()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,data,mime='application/json'):
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        try: self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError): pass  # browser switched assets
    def do_GET(self):
        if 'http://'+self.headers.get('Host','')!=self.server.url: return self.send_error(403)
        route=urlsplit(self.path).path.lstrip('/') or 'index.html'
        if route=='status':
            return self.send(json.dumps(job).encode())
        if route=='tracks':
            return self.send(json.dumps(TRACKS).encode())
        file=MEDIA.get(route[6:]) if route.startswith('media/') else (ROOT/route).resolve()
        if not file or not file.is_file() or not (file in MEDIA.values() or
           file in [ROOT/'blender/Underpass.mp4', ROOT/'blender/Underpass.png', ROOT/'music/relay.mp3',ROOT/'music/afterlight.mp3',ROOT/'music/signal.mp3'] or
           (file.parent==ROOT and file.suffix in ('.html','.js','.css','.md')) or
           (file.is_relative_to(ROOT/'vendor') and file.suffix=='.js') or
           (file.parent==OUT and file.suffix in ('.mp4','.jpg','.glb','.png'))):
            return self.send_error(404)
        mime=mimetypes.guess_type(file)[0] or 'application/octet-stream'
        if file.suffix not in ('.mp4','.mp3'): return self.send(file.read_bytes(),mime)
        # Range requests keep the screening player seekable without buffering a whole master.
        total=file.stat().st_size
        start,end=0,total-1
        part=self.headers.get('Range')
        if part:
            try:
                unit,span=part.split('=')
                first,last=span.split('-')
                start=int(first) if first else max(0,total-int(last))
                if first and last: end=min(end,int(last))
                if unit!='bytes' or not 0<=start<=end: raise ValueError
            except ValueError: return self.send_error(416)
        self.send_response(206 if part else 200)
        self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(end-start+1))
        if part: self.send_header('Content-Range',f'bytes {start}-{end}/{total}')
        self.end_headers()
        try:
            with file.open('rb') as inp:
                inp.seek(start)
                while inp.tell()<=end:
                    block=inp.read(min(1024*256,end-inp.tell()+1))
                    if not block: break
                    self.wfile.write(block)
        except (BrokenPipeError,ConnectionResetError): pass
    def do_POST(self):
        if self.headers.get('Origin')!=self.server.url: return self.send_error(403)
        if self.path=='/track':
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=8640000: return self.send_error(413)
            if not lock.acquire(False): return self.send_error(409)
            try:
                data=self.rfile.read(length)
                bpm=int(self.headers.get('X-Tempo') or 0) or None
                if self.headers.get('Content-Type')=='application/octet-stream':
                    name,wav,meta=tracks.new_track(None,bpm,None,data)
                else:
                    params=json.loads(data)
                    name,wav,meta=tracks.new_track(params['style'],bpm,int(params['seconds']))
                MEDIA[name+'.wav']=wav
                MEDIA[name+'.json']=meta
                TRACKS.append(name)
                return self.send(json.dumps(dict(name=name)).encode())
            except (ValueError,KeyError,TypeError): return self.send_error(400)
            finally: lock.release()
        if self.path!='/render' or self.headers.get('Content-Type')!='application/json':
            return self.send_error(403)
        try:
            cfg=json.loads(self.rfile.read(min(int(self.headers['Content-Length']),1024)))
            track,look,size,fx=[cfg[k] for k in ('track','look','size','fx')]
            if track not in TRACKS or look not in LOOKS or size not in SIZES or not 0<=fx<=1.5:
                raise ValueError
        except (TypeError,ValueError,KeyError): return self.send_error(400)
        if not lock.acquire(False): return self.send_error(409)
        job.clear()
        job.update(state='rendering',progress=0)
        def export():
            try:
                name=f'{track}-{look}-{size}-{time.time_ns()}'
                render(self.server.url,track,look,size,name,fx)
                job.update(state='ready',file='renders/'+name+'.mp4')
            except Exception as e:
                job.update(state='error',message=str(e)[:250])
            finally: lock.release()
        threading.Thread(target=export).start()
        self.send(b'{}')

def render(url,track,look,size,name,fx=1,stills=None,glb=False,limit=None):
    w,h=SIZES[size]
    errors=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='chrome',args=['--enable-gpu'])
        page=browser.new_page()
        page.on('pageerror',lambda e: errors.append(str(e)))
        def report(msg):
            if msg.type=='error' and 'favicon' not in msg.location.get('url',''):
                errors.append(msg.text)
        page.on('console',report)
        page.goto(url+'/stage.html')
        if errors: raise RuntimeError(errors)
        if glb:
            data=page.evaluate('()=>window.coupe()')
            (OUT/'coupe.glb').write_bytes(base64.b64decode(data))
            print('Exported coupe.glb')
            return
        duration=page.evaluate('args=>window.setup(...args)',[w,h,track,dict(look=look,fx=fx)])
        def get_frame(t,fmt='image/jpeg'):
            data=page.evaluate('a=>window.frame(...a)',[t,fmt])
            if errors: raise RuntimeError(errors)
            return base64.b64decode(data)
        if stills:
            for t in stills:
                (OUT/f'{name}-{t:g}.png').write_bytes(get_frame(t,'image/png'))
            return
        frames=round(min(duration,limit or duration)*30)
        target=OUT/(name+'.mp4')
        temp=target.with_suffix('.partial.mp4')
        cmd=['ffmpeg','-v','error','-y','-f','image2pipe','-framerate','30','-vcodec','mjpeg','-i','-',
             '-i',str(MEDIA[track+'.wav']),'-t',str(frames/30),'-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p',
             '-c:v','libx264','-threads','5','-preset','veryfast','-crf','16','-colorspace','bt709','-color_primaries','bt709',
             '-color_trc','bt709','-c:a','aac','-b:a','256k','-movflags','+faststart',str(temp)]
        start=time.monotonic()
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for i in range(frames):
                proc.stdin.write(get_frame(i/30))
                job['progress']=(i+1)/frames
                if i%90==0: print(name,i,frames,round(time.monotonic()-start,1),'s',flush=True)
        if proc.returncode: raise RuntimeError('FFmpeg export failed')
        temp.replace(target)
        print(target,flush=True)

def main():
    a=argparse.ArgumentParser()
    a.add_argument('action',choices=['serve','render','glb','batch'],nargs='?',default='serve')
    a.add_argument('--port',type=int,default=0)
    a.add_argument('--open',action='store_true')
    a.add_argument('--track',choices=EXPORT_TRACKS,default='relay')
    a.add_argument('--look',choices=LOOKS,default='story')
    a.add_argument('--size',choices=SIZES,default='1080p')
    a.add_argument('--name',default='night-relay')
    a.add_argument('--stills',type=float,nargs='+')
    a.add_argument('--limit',type=float)
    a.add_argument('--fx',type=float,default=1)
    args=a.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',args.port),Handler) as server:
        server.url='http://127.0.0.1:'+str(server.server_port)
        if args.action=='serve':
            print(server.url,flush=True)
            if args.open: webbrowser.open(server.url)
            server.serve_forever()
        else:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            try:
                for track in (TRACKS if args.action=='batch' else [args.track]):
                    name=args.name if args.action!='batch' else args.name+'-'+track
                    render(server.url,track,args.look,args.size,name,args.fx,args.stills,args.action=='glb',args.limit)
            finally: server.shutdown()
if __name__=='__main__': main()

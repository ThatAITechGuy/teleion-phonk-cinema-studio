"""Render independent, resumable camera sections. A failed GPU context only costs
one piece. Stalled encoder recovery is limited to processes started here."""
import json,os,signal,sys,subprocess,time,shutil
from pathlib import Path
from master import C,D
presets={
'lowbeam':(600,48,6.8,dict(mode='film',w=1920,h=816,fps=24,samples=6,key=.59,ambient=.155,reflect=.56,ev=1.22,cube=192,mirror=.65,shutter=.51,grain=.55,wb=[.967,1.007,1.064])),
'vector':(40,40,9,dict(mode='film',cut='vector',w=1080,h=1920,fps=30,samples=6,key=.66,ambient=.19,reflect=.52,ev=1.27,cube=192,mirror=.68,shutter=.45,grain=.59,wb=[.9,.974,1.11])),
'storm':(240,40,8.8,dict(mode='film',weather=True,w=1920,h=1080,fps=24,samples=3,key=.59,ambient=.185,reflect=.59,ev=1.14,cube=160,mirror=.68,shutter=.61,grain=.62,wb=[.88,.988,1.11])),
'vespera':(86.4,86.4,6.8,dict(mode='vespera',w=1920,h=1080,fps=25,samples=1))
}
def probe(f):
 try:return json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(f)],stderr=subprocess.DEVNULL))['streams'][0]
 except Exception:return {}
def complete(f,frames):
 data=probe(f)
 return int(data.get('nb_frames',-1))==frames and data['has_b_frames']==0
def run_segment(tag,at,dur,rate,opt,gop):
 fps=opt['fps'];seconds=round(dur*fps)
 name=tag+'-'+('%04d'%int(at))
 dest=C/(name+'.mp4')
 if dest.is_file() and complete(dest,seconds):return dest
 log=C/(name+'.log')
 for i in range(10):
    options={**opt}
    if i>0:options.update(cube=144,mirror=.53,samples=max(1,opt['samples']-i*2))
    command=[sys.executable,'render.py',name,str(dur),'--start',str(at),'--rate',str(rate),'--gop',str(gop),'--opts',json.dumps(options)]
    print('Section',name,dur,'attempt',i+1,flush=True)
    with log.open('w') as f:
      p=subprocess.Popen(command,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,cwd=D)
      while p.poll() is None:
        text=log.read_text()[-400:]
        if 'Context Lost' in text or time.time()-log.stat().st_mtime>145:
            os.killpg(p.pid,signal.SIGTERM)
            p.wait();break
        try:p.wait(timeout=5)
        except subprocess.TimeoutExpired:pass
    if p.returncode==0 and complete(dest,seconds):return dest
    print(log.read_text()[-640:],flush=True)
 raise RuntimeError('Section failed '+name)
def assemble(tag):
 dur,stride,rate,opt=presets[tag]
 gop=1.8 if tag=='vespera' else 2
 fps=opt['fps'];frames=round(dur*fps)
 whole=C/(tag+'.mp4')
 if whole.exists() and complete(whole,frames):return
 parts=[];at=0
 while at<dur:
    seconds=min(dur-at,stride)
    parts.append(run_segment(tag,at,seconds,rate,opt,gop))
    at+=seconds
    print('Finished',tag,at,'of',dur,flush=True)
 if len(parts)==1:parts[0].replace(whole)
 else:
    playlist=C/(tag+'.txt')
    playlist.write_text(''.join("file '"+str(p.name)+"'\n" for p in parts))
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','1','-i',str(playlist),'-map','0:v','-an','-c','copy','-tag:v','hvc1','-video_track_timescale',str(fps*512),str(whole)],check=True)
 if not complete(whole,frames):raise RuntimeError('Frame count mismatch')
 info=probe(whole)
 print('Final',tag,info['nb_frames'],info['duration'],whole.stat().st_size,flush=True)
 (C/(tag+'.json')).write_text(json.dumps(dict(settings=opt,metadata=info,duration=dur,rate=rate),indent=2))
 for p in parts:
    if p.exists():p.unlink()
if __name__=='__main__':
 for key in sys.argv[1:]:assemble(key)

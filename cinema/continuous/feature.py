"""Render a native one-hour movie with 86,400 independently sampled frames.
60 resumable one-minute sections. The final MP4 has ordinary interleaved, flat
media (no duplicate sample offsets). The final seek and frame tests run locally.
"""
from sections import run_segment,complete,probe
from master import D,C,OUT
from pathlib import Path
import sys,os,shutil,json,subprocess,time,zlib,hashlib
from finish import credit,home
from datetime import datetime,timezone
from fractions import Fraction
profiles={'rain':('Rain Glass',5.95,dict(mode='film',weather=True,w=1920,h=1080,fps=24,samples=1,key=.59,ambient=.155,reflect=.56,ev=1.15,cube=100,mirror=.43,shutter=.57,grain=.39,wb=[.88,.997,1.10])),
          'willow':('Willow Run',4.65,dict(mode='brook',continuous=True,w=1920,h=1080,fps=24,samples=1,ev=1.05,wave=.74,clarity=.78,foam=.32,glisten=.93,reflection=.75,wb=[1.065,1.06,.99]))}
def use_flow(minute):
 base=D/'worker/current'
 manifest=json.loads((base/'index.json').read_text())
 i,size,zbytes,digest=manifest[minute]
 assert i==minute and size==241*112*224*4
 data=zlib.decompress((base/f'{i:02}.z').read_bytes())
 assert len(data)==size and hashlib.sha256(data).hexdigest()==digest
 if minute>0:
    prior=zlib.decompress((base/f'{minute-1:02}.z').read_bytes())
    extra=prior[-33*112*224*4:-112*224*4]
 else: extra=data[:112*224*4]*32
 (D/'assets/active-flow.bin').write_bytes(extra+data)
def render(tag,upto=60):
 name,rate,settings=profiles[tag]
 chunks=[]
 goal=60
 final=OUT/(tag+'.mp4')
 if final.is_file() and complete(final,86400):return
 for minute in range(upto):
    if tag=='willow':use_flow(minute)
    path=run_segment(tag,minute*60,60,rate,{**settings,'minute':minute},2)
    chunks.append(path)
    now=datetime.now(timezone.utc).isoformat(timespec='seconds')
    print(now,name,'finished',minute+1,'of',goal,flush=True)
    if shutil.disk_usage(D).free<600000000:raise RuntimeError('Pausing at a section boundary, disk low')
 if upto!=60:return
 size=sum(c.stat().st_size for c in chunks)
 if shutil.disk_usage(D).free<500000000: raise RuntimeError('Need space for final assembly')
 index=C/(tag+'-list.txt')
 index.write_text(''.join(f"file '{file.name}'\n" for file in chunks))
 audio=C/('storm.m4a' if tag=='rain' else 'willow.m4a')
 src=credit if tag=='rain' else 'Night Relay. 876,000 step D2Q9 creek simulation. Poly Haven scanned stones, roots, ferns, textures and forest illumination. Stereo creek sound designed from original generated ambience.'
 tmp=C/(tag+'-flat.mp4')
 if shutil.disk_usage(D).free<size+720000000:
    from linear import join_parts
    join_parts(chunks,audio,name,src,tmp)
 else:
    subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-f','concat','-safe','1','-i',index,'-i',audio,'-map','0:v:0','-map','1:a:0','-t','3600','-c','copy','-tag:v','hvc1','-movflags','+faststart','-metadata','title='+name,'-metadata','artist=Night Relay','-metadata','comment='+src,tmp],check=True)
 info=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',tmp]))['streams']
 assert complete(tmp,86400) and len(info)==2 and all(abs(float(s['duration'])-3600)<.05 for s in info)
 with (D/'measurements'/(tag+'.log')).open('w') as log:
    subprocess.run(['/tmp/relay-verify',tmp],stdout=log,check=True)
    subprocess.run([sys.executable,str(D/'check_player.py'),tmp],stdout=log,check=True)
 tmp.replace(final)
 (D/'measurements'/(tag+'-timeline.json')).write_text(json.dumps(dict(title=name,source='60 independently rendered segments',frames_per_second=24,video_frames=86400,duration=info[0]['duration'],audio_duration=info[1]['duration'],size=final.stat().st_size),indent=2))
 link=home/(name+' — 1 hour.mp4')
 if not link.exists():link.hardlink_to(final)
 for file in chunks:file.unlink(missing_ok=True)
 if tag=='willow':(D/'assets/active-flow.bin').unlink(missing_ok=True)
 print(link,flush=True)
if __name__=='__main__':render(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 60)

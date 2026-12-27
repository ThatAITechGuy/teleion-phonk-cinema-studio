from pathlib import Path
import sys, random, json, subprocess,os,datetime
from master import OUT,C,D,build
home=Path.home()/'Movies'/'Night Relay'/'Hour Editions'
home.mkdir(exist_ok=True,parents=True)
credit='BMW M4 Competition M Package by SRT Performance (https://sketchfab.com/TheRealSRT), https://sketchfab.com/3d-models/bmw-m4-competition-m-package-5c0a2dafb1ad408d9fc9eeef9aee531b, CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ . Adapted paint, geometry, lights and wheel animation. Original scenes and music by Night Relay.'
def deliver(tag,name,seq,notes,fps=24,release=None):
    target=OUT/(tag+'.mp4')
    assert sum(b-a for a,b in seq)>=3600*fps
    build(C/(tag+'.mp4'),C/(tag+'.m4a'),target,seq,name,notes,fps)
    log=D/'measurements'/(tag+'.log')
    with log.open('w') as f:
        subprocess.run(['/tmp/relay-verify',target],stdout=f,check=True)
        subprocess.run([sys.executable,str(D/'check_player.py'),target],stdout=f,check=True)
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',target]))['streams']
    link=home/((release or name)+' — 1 hour.mp4')
    if link.exists() and not os.path.samefile(link,target):raise FileExistsError(link)
    if not link.exists():link.hardlink_to(target)
    (D/'measurements'/(tag+'-timeline.json')).write_text(json.dumps(dict(title=name,source_gop_sequence=seq,frames_per_second=fps,
       duration=info[0]['duration'],video_frames=info[0]['nb_frames'],audio_duration=info[1]['duration'],size=target.stat().st_size),indent=2))
    print(link,flush=True)
    for suffix in ['.m4a','.mp4']:(C/(tag+suffix)).unlink()
if __name__=='__main__' and sys.argv[1]=='brook':
    order=[0,2,1,5,4,3,2,0,4,1,3,5,0,1,3,2,5,4,1,0,2,4,5,3,4,2,3,1,5,0]
    seq=[(i*576,(i+1)*576) for i in order for j in range(5)]
    deliver('brook','Fernwater',seq,'A shallow woodland stream. Native Three.js, D2Q9 flow, scanned stones from Poly Haven, original generated stereo creek ambience. Reprises of six views.')

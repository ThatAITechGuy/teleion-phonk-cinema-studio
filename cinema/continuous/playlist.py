"""Assemble the hour-long editions. A film's camera cuts, artworks and music stay together."""
import math, subprocess,sys,json
from pathlib import Path
from master import C,D,OUT,build
from finish import deliver,credit
base=D/'worker/music'
s=D/'audio/.state'
def audio(tag):
    intro={'lowbeam':(['km1','km2','km3','km4'],300),'vector':(['vector'],38.4),'vespera':(['vespera'],86.4),'contact':(['contact'],103.44828)}[tag]
    parts,dur=intro
    mix=base/(tag+'-bed.m4a')
    if not mix.is_file(): raise FileNotFoundError(mix)
    args=['ffmpeg','-y','-nostdin','-v','error']
    for p in parts:args+=['-i',s/(p+'.wav')]
    k=len(parts)
    args+=['-i',mix]
    # Keep the original Sound section; the last half-second blends into the
    # separately sequenced instrumental set. Preserve the shared quarter-note clock.
    trim=.42
    first=''.join('[%d:a]'%i for i in range(k))
    join=f'{first}concat=n={k}:v=0:a=1,atrim=end={dur},asetpts=PTS-STARTPTS,volume=-1dB[left];'
    db={'lowbeam':-2.15,'vector':-4.1,'vespera':-2.65,'contact':-1.2}[tag]
    second=f'[{k}:a]atrim=start=0,asetpts=PTS-STARTPTS,volume={db}dB,adelay=420:all=1[right];'
    combine=f'[left][right]acrossfade=d={trim}:c1=qsin:c2=qsin,atrim=end=3600,afade=t=out:st=3594:d=6[mix]'
    if tag=='lowbeam':
        # The motion pass comes from the same integrator used to position the chassis.
        road=C/'road-acoustics.m4a'
        if road.exists():
            args+=['-i',road]
            combine+=';[mix]['+str(k+1)+':a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.86:level=false:latency=1[out]'
    args+=['-filter_complex',join+second+combine,'-map','[out]' if combine.endswith('[out]') else '[mix]','-ar','48000','-t','3600','-c:a','aac','-b:a','160k','-threads','2',C/(tag+'.m4a')]
    subprocess.run(args,check=True)
def contact():
    v=C/'contact.mp4'
    if not v.exists():
        subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-loop','1','-framerate','24','-i','assets/contact.png','-t','6','-vf','scale=1920:1080:flags=lanczos:out_color_matrix=bt709,format=yuv420p','-an','-c:v','libx264','-bf','0','-threads','3','-preset','fast','-crf','11','-g','144','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',v],check=True)
    deliver('contact','Contact',[(0,144)]*600,'One hour of atmospheric phonk with a single held, original AI-generated photo sleeve. Music created with Sound and the Night Relay sequencer.')
def edit(tag):
    if tag!='storm' and not (C/(tag+'.m4a')).exists():audio(tag)
    if tag=='contact':contact()
    elif tag=='vector':
        # Two-bar camera units grouped into different runs of 40 seconds.
        import random
        rng=random.Random(772)
        seq=[]
        for j in range(90):
            order=[0,1,2,3,4,5,6,7,8,9]
            if j: rng.shuffle(order)
            seq.extend((120*x,120*(x+1)) for x in order)
        deliver(tag,'Apex',seq,credit,30)
    elif tag=='lowbeam':
        seq=[]
        # Two separately shot camera runs. Cut between them on exact 2s GOPs.
        import random
        rng=random.Random(11713)
        marks=[0,16,28,40,52,68,82,92,108,122,136,156,174,188,200,212,228,240,258,274,286,300]
        for lap in range(12):
            selected=lap%2
            for j,(a,b) in enumerate(zip(marks,marks[1:])):
                if lap>=2 and rng.random()<.47:selected=1-selected
                if j==0 or j==len(marks)-2:selected=0
                if lap==11 and j==len(marks)-2:selected=0
                seq.append(((300*selected+a)*24,(300*selected+b)*24))
        deliver(tag,'Low Beam',seq,credit)
    elif tag=='vespera':
        deliver(tag,'Vespera',[(0,2160)]*41+[(0,1440)],'Three original manga panels. Artwork generated with ImageGen, music by Sound and the Night Relay sequencer.',25)
    elif tag=='storm':
        deliver(tag,'Rain Glass',[(0,240*24)]*15,credit)
if __name__=='__main__':
 for name in sys.argv[1:]:edit(name)

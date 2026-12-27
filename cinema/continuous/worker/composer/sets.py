"""Original instrumental suites. Standalone CPU renderer, no network or datasets.
Three-octave FM / subtractive synth, octave-wrapped portamento sub, modal bell,
clocked drum machine, chord inversions and two feedback taps. Stereo 48k AAC.
"""
from pathlib import Path
import numpy as np,math,os,sys,time,subprocess,shutil,json
from functools import lru_cache
from scipy.signal import butter,sosfilt
root=Path('/kaggle/working') if Path('/kaggle/working').exists() else Path.cwd()
ff=shutil.which('ffmpeg')
if not ff:
    import imageio_ffmpeg
    ff=imageio_ffmpeg.get_ffmpeg_exe()
SR=32000
TAU=math.pi*2
def f(n):return 440*2**((n-69)/12)
def at(seconds):return np.arange(round(SR*seconds),dtype='f')/SR
def filt(a,hz,kind='lowpass'):
    return sosfilt(butter(2,hz,fs=SR,btype=kind,output='sos'),a,axis=0).astype('f')
def gate(t,a,r):
    return np.minimum(1,t/max(.0001,a))*np.clip((t[-1]-t)/max(.0001,r),0,1)
@lru_cache(maxsize=350)
def note(n,kind,length=0):
    hz=f(n)
    if kind=='pad':
       t=at(length+.88)
       v=t*hz*TAU+.019*np.sin(t*24.)
       return np.stack([(.73*np.sin(v*(1+.0016*d))+.24*np.sin(2*v+.6*d)+.09*np.sin(3.005*v)+.078*np.sin(5*v+.17*d))*gate(t,.29,.78) for d in [-1,1]],axis=1).astype('f')
    if kind=='sub':
       t=at(length)
       v=(t+.0038*(1-np.exp(-t/.014)))*TAU*hz
       x=np.sin(v)
       drive=np.tanh((x+.21*np.sin(v*2+.78))*3.39)
       a=.57*x+.37*drive+.11*np.sin(2*v+.41)
       return (a*gate(t,.006,.021)*np.exp(-.42*t)).astype('f')
    t=at(.84)
    v=hz*TAU*t+.048*np.sin(t*36)
    if kind=='fm':
       x=np.sin(v+np.sin(v*2.003)*2.3*np.exp(-10*t))+.41*np.sin(2.0016*v+.12)+.14*np.sin(v*4.99)*np.exp(-5*t)
       return (filt(x,4390)*np.exp(-4.6*t)*gate(t,.002,.076)).astype('f')
    if kind=='saw':
       voice=.64*np.arcsin(np.sin(v))+.28*np.arcsin(np.sin(v*1.006))+.16*np.arcsin(np.sin(v*.996))
       voice+=.31*np.sin(3*v+.4*np.sin(6*v))+.31*np.sin(2*v)
       return (filt(np.tanh(voice*2.43),2230)*np.exp(-5.3*t)*gate(t,.012,.095)).astype('f')
    if kind=='toll':
       wave=np.sin(v)+.47*np.sin(v*1.482)+.19*np.sin(2.97*v)*np.exp(-t*18)
       x=np.tanh(2.64*wave)*np.exp(-10.9*t)+.28*np.sin(v)*np.exp(-4*t)
       return (filt(x,3850)*gate(t,.0008,.046)).astype('f')
    if kind=='pluck':
       wave=np.sin(v+.44*np.sin(.5*v)+np.sin(3*v)*.89*np.exp(-13*t))+.26*np.sin(v*2.002)
       return (wave*np.exp(-7.3*t)*gate(t,.001,.072)).astype('f')
    if kind=='brass':
       v=v*(1-.034*np.exp(-t*29))+.12*np.sin(t*45.)
       x=np.tanh(1.78*np.sin(v)+.71*np.sin(2*v)+.84*np.sin(3.002*v)+.37*np.sin(4*v))
       return (filt(x,1840)*np.exp(-8.1*t)*gate(t,.006,.046)).astype('f')
    raise KeyError(kind)
def kit(r,zone):
    t=at(.52);g=r.uniform(39.6,49.7)
    a=TAU*(g*t+2.8*(1-np.exp(-t/.018))+3.5*(1-np.exp(-t/.122)))
    hit=np.sin(a)*np.exp(-t*10.88)+.24*r.normal(0,1,len(t))*np.exp(-t*520)
    kick=filt(np.tanh((2.9 if zone in ('vector','vespera') else 1.96)*hit)*gate(t,.0004,.12),6450)
    n=r.normal(0,1,len(t));a=TAU*t*r.uniform(155,244)
    crack=filt(n,1520,'highpass')*np.exp(-t*18)*.32+np.sin(a+.32*np.sin(3*a))*.38*np.exp(-t*22)
    clap=np.zeros(len(n))
    for delay in [0,.007,.021,.025]:
        b=np.maximum(t-delay,0)
        clap+=filt(n,1180,'highpass')*.195*np.exp(-b*60)*(t>delay)
    snare=(np.tanh((crack+clap)*1.9)*gate(t,.0004,.08)).astype('f')
    metal=sum(np.sin(v*t*TAU) for v in [4735,5963,7301,8609,9963,11327])*.18
    raw=filt((metal+.48*n),6900,'highpass')
    hat=(raw*np.exp(-t*55)*gate(t,.00022,.07)).astype('f')
    op=(raw*np.exp(-t*14)*gate(t,.0011,.09)).astype('f')
    rim=((np.sin(TAU*588*t)+.38*np.sin(TAU*1547*t))*np.exp(-t*38)*gate(t,.00025,.1)).astype('f')
    return kick,snare,hat,op,rim
def panmix(buf,src,offset,gain,pan):
    n=min(len(src),len(buf)-offset)
    if n<1:return
    if src.ndim==1:
        buf[offset:offset+n,0]+=src[:n]*(gain*math.sqrt(1-pan))
        buf[offset:offset+n,1]+=src[:n]*(gain*math.sqrt(1+pan))
    else:buf[offset:offset+n]+=src[:n]*gain
def song(zone,idx,secs):
    jazz=zone=='contact'; club=zone=='vector'; baile=zone=='vespera'; wave=zone=='lowbeam';retro=zone=='interstate'
    r=np.random.default_rng(873151+idx*551+sum(map(ord,zone))*77)
    bpm=(133+1/3 if baile else 150 if club else (120 if wave else 104 if retro else 116))
    # Keep sample boundaries exact even with non-integral sixteenth lengths.
    bars=round(secs*bpm/240)
    total=round(secs*SR)
    B=total/bars;L=round(B/SR,4)
    seedroot=[31,29,32,28,33,30,29,32,31,28,30,33,31][idx%13]
    patterns=[(0,-2,-4,-2),(0,3,-2,5),(0,0,3,1),(0,7,5,3),(0,-2,3,5),(0,3,7,5),(0,-4,-2,5),(0,0,5,-2)]
    sequence=patterns[(idx+int(baile)*2)%len(patterns)]
    chord2=patterns[(idx+3)%len(patterns)]
    rhythmic=[[0,3,6,10,12,14],[0,1.5,3,6,8,11,12,15],[0,2,4,7,8,10,13],[0,3,5,8,10,12,15],[0,1,4,6,9,11,14],[0,2,3.5,6,7,10,13,15],[0,3,5,6,8,11.5,14]]
    times=rhythmic[idx%len(rhythmic)]
    degrees=[0,2,3,5,7,10,12,14,15,17,19,22]
    voice=list(r.choice([0,1,2,4,4,5,6,7],size=len(times)))
    voice[0]=[0,2,4,6][idx%4];voice[-1]=(voice[0]+2)%7
    reply=voice[::-1]
    if club:lead=['toll','saw','toll','toll','brass'][idx%5]
    if baile:lead=['brass','toll','brass','saw','pluck'][idx%5]
    if wave:lead=['pluck','fm','toll','saw','pluck'][idx%5]
    if jazz:lead=['fm','toll','pluck','fm','saw'][idx%5]
    if retro:lead=['saw','fm','pluck'][idx%3]
    kick,snare,hat,opened,rim=kit(r,zone)
    step=lambda x:int(round(B*x/16))
    A,D,R,V,E=[np.zeros((int(B*4),2),'f') for _ in range(5)]
    sus=[0,4,8,12]
    beats=[[0,3,7,10,14],[0,3,6,8,11],[0,6,7.5,10],[0,6,10,13,14],[0,4,8,11,14],[0,2.5,6,9,12,14]]
    swing=.023 if not baile else .066
    dt=np.arange(int(B)+2)/SR
    for b in range(bars):
      start=round(B*b);n=round(B*(b+1))-start
      phrase=b%32
      quiet=b<4 or 16<=phrase<20 or (b>=bars-3)
      build=phrase in (6,7,22,23)
      full=phrase>=24 or 8<=phrase<=15
      if club:quiet=phrase in (0,1,12,13) or b>=bars-2;build=phrase in (2,3,14,15);full=not(quiet or build)
      if baile:
         j=b%48;quiet=j<4 or 20<=j<26;build=j in (2,3,26,27);full=j>=28 or 4<=j<20
      if jazz or wave or retro:quiet=quiet or (64<=b%128<68)
      eighth=b%8
      diff=(chord2 if (b//32)%3==1 else sequence)[(b//2)%4]
      if baile:diff=[0,0,3,0,0,5,3,-2][b%8] if idx%3==0 else diff
      root=seedroot+diff
      if root<26:root+=12
      if root>38:root-=12
      third=4 if diff in (-4,-2,3) else 3
      def put(buf,pos,a,vol,pan=0,echo=0):
          panmix(buf,a,step(pos+(swing if pos%2 else 0)),vol,pan)
          if echo:
             for i in (1,2,3,4):panmix(E,a,step(pos+3*i),vol*echo*.54**(i-1),.61*(-1)**i)
      if not baile or quiet:
       for j,off in enumerate([0,7,12+third,19+(3 if idx%3==1 else 0)]):
        put(A,0,note(root+12+off,'pad',L),(.069 if wave or jazz or retro else .036)*(1-.14*j))
      if quiet or (jazz and b%4<2) or (retro and b%8<5):
       for j,pos in enumerate([0,3,6,10,14]):
         pitch=root+36+([7,12,third,10,7] if b%2 else [0,third,7,12,third+12])[j]
         put(A,pos,note(pitch,'fm'),.082 if quiet else .049,.34*math.cos(j),.26)
      for j,pos in enumerate(times):
        if quiet and (j%3 or b%2):continue
        if build and b%2 and pos>=11:continue
        if not full and not quiet and j%3==1:continue
        if eighth in [3,7] and j==len(times)-2:continue
        interval=degrees[(reply if b%4==3 or b%8==5 else voice)[j]]
        if interval in (3,15) and third==4:interval+=1
        high=12 if full and (b//8+idx)%3==1 and j in (1,3,5) else 0
        pitch=root+36+interval+high
        vel=(.18 if club or baile else .113 if wave or jazz else .129)*(.91+r.random()*.15)
        put(V,pos,note(pitch,lead),vel*(.41 if quiet else 1),.124*math.sin(j+idx),.17 if baile else .28)
        if full and j%3==0:put(V,pos,note(pitch-12,'saw' if club else 'pluck'),vel*.49,-.23)
      if club or retro:kicks=sus if not full or b%8!=7 else [0,4,8,11,12,14]
      elif wave:kicks=sus if idx%3 else beats[(idx+1)%len(beats)]
      elif baile:kicks=[[0,3,6,8,11,14],[0,6,8,10,13],[0,3,6,9,12,14]][(idx+b//4)%3]
      else:kicks=beats[(idx+int(eighth==7))%len(beats)]
      if quiet:kicks=[] if b%2 or b>=bars-2 else [0]
      if build:kicks=[0,4,8] if b%2 else [0,4,8,12]
      duck=np.ones(n,'f')
      for j,k in enumerate(kicks):
        vol=.26 if quiet else .84 if j==0 else .73
        put(D,k,kick,vol)
        a=step(k);q=dt[:n-a]
        duck[a:]=np.minimum(duck[a:],1-.89*np.exp(-q/.106))
        until=kicks[j+1] if j<len(kicks)-1 else (10 if build and b%2 else 16)
        pitch=root+(12 if j>0 and eighth in (2,7) and j==len(kicks)-1 else 0)
        put(R,k,note(pitch,'sub',round((until-k-.085)*L/16,4)),.25 if quiet else .53 if full else .448)
      if not quiet:
        for pos in ([8] if jazz or (wave and b%8>=6) else [3,6,11,14] if baile else [4,12]):
           if build and b%2 and pos>10:continue
           put(D,pos,snare,.257 if baile else .356)
           put(D,pos+.067,snare,.086,.28,.115)
        for j in range(8):
          if build and b%2 and j>5:continue
          put(D,j*2,opened if (j%4==1 and (full or retro)) else hat,.146 if j%2 else .053,.233*math.sin(j*PI/3))
        if build or eighth in (3,7):
           for j in range(6):put(D,10+j*.5 if build else 13+j*.5,hat if not build else snare,.051+.021*j,.4*math.sin(j))
        if baile or (club and b%4>1):
           for j,pos in enumerate([1,3,5.5,7,9,11,14]):
             put(D,pos,rim,.188 if j%3 else .09,.18*math.cos(j))
      x=A[:n]*(.29+.71*duck[:,None])+R[:n]*duck[:,None]+V[:n]*(.67+.33*duck[:,None])+D[:n]+E[:n]
      mix=np.tanh(x*(1.36 if retro or jazz or wave else 1.53))*.64
      # Sample-aligned 48k encoder output and short fades for playlist changes.
      if b<1:mix*=np.minimum(1,dt[:n]*4)[:,None]
      if b==bars-1:mix*=np.minimum(1,(L-dt[:n])*.93)[:,None]
      yield mix.astype('f')
      for buf in (A,D,R,V,E):buf[:-n]=buf[n:];buf[-n:]=0
PI=math.pi
def create(zone,limit=None):
    # Segment lengths are chosen to fit the rhythmic grid and a full hour.
    secs={'contact':180,'lowbeam':300,'vector':160,'vespera':172.8,'interstate':240}[zone]
    path=root/(zone+'-bed.m4a')
    target=limit if limit else 3600
    start=time.monotonic();tot=0;idx=0
    with subprocess.Popen([ff,'-hide_banner','-loglevel','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','pipe:0','-ar','48000','-c:a','aac','-b:a','152k','-threads','1','-movflags','+faststart',str(path)],stdin=subprocess.PIPE) as proc:
      while tot<target*SR:
       for mix in song(zone,idx,secs):
          n=min(target*SR-tot,len(mix))
          proc.stdin.write(mix[:n].tobytes());tot+=n
          if tot==target*SR:break
       note.cache_clear();idx+=1
       print(zone,round(tot/SR,2),round(time.monotonic()-start,2),flush=True)
    if proc.returncode:raise RuntimeError(proc.returncode)
    print('Finished',path.name,path.stat().st_size,flush=True)
if __name__=='__main__':
    for zone in ['contact','vector','vespera','lowbeam','interstate']:create(zone)

"""Afterlight • original 180-bar score. Run with cinema/.venv/bin/python.
The 80,000-sample bar clock maps exactly to 50 video frames. Long notes, room
tails and delays cross bar and chapter boundaries in a rolling mix buffer.
"""
from functools import lru_cache
from pathlib import Path
import json, sys, wave
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import phonk_audio as p

SR, BAR, STEP, FPS = 48000, 80000, 5000, 30
BEAT = 60/144
TAU = np.pi*2
DROPS = [i*30+j for i in range(6) for j in (6,22)]
ROOTS = [30,28,31,26,31,30]
# Bass paths comprise two four-bar phrases in each movement.
PATHS = [
    [0,0,-2,-4,0,3,-2,1],
    [0,3,5,3,0,7,5,1],
    [0,0,3,1,0,5,3,-2],
    [0,7,3,5,0,3,8,7],
    [0,1,0,7,0,-2,3,1],
    [0,0,-2,-4,0,3,5,7],
]
# Positions are sixteenth notes. Intervals follow each changing bass root.
CELLS = [
    [(0,7),(2,12),(3,7),(6,3),(8,0),(10,7),(11,0),(14,3)],
    [(0,0),(1.5,12),(3,7),(5,3),(7,10),(8,7),(10,3),(12,0),(14,7),(15,3)],
    [(0,12),(3,12),(5.5,7),(7,0),(9,3),(10.5,7),(12,3),(14,0)],
    [(0,3),(3,7),(6,10),(10,7),(12,12),(15,10)],
    [(0,0),(1,7),(3,0),(5,3),(6,7),(8,12),(11,7),(12,3),(14,7),(15,12)],
    [(0,7),(2,12),(3,7),(6,3),(7,0),(8,12),(10,15),(11,12),(13,7),(14,3),(15,7)],
]
KICKS = [
    [[0,4,8,12],[0,4,7,10,12]],
    [[0,3,6,10,12],[0,3,6,8,11,14]],
    [[0,3,7,10,14],[0,2,6,9,12]],
    [[0,7,10],[0,3,6,12,14]],
    [[0,4,8,12,14],[0,3,4,8,11,12]],
    [[0,4,8,12],[0,3,6,8,10,12,15]],
]
def shape(t,attack,release):
    return np.minimum(t/attack,1)*np.minimum((t[-1]-t)/release,1)

@lru_cache(maxsize=50)
def pad(midi,bright):
    # Detuned harmonic stack, low-pass motion through the sustain.
    t=np.arange(BAR+38400)/SR
    freq=p.midi_to_hz(midi)
    a=TAU*freq*t+.035*np.sin(30*t)
    e=shape(t,.21,.87)
    channels=[]
    for j in (-1,1):
        x=a*(1+j*.0028)
        channels.append(e*(np.sin(x)+.48*np.sin(a+.6*j)+(.14+.28*bright)*np.sin(2*x+.1*j)+
            (.07+.15*bright)*np.sin(3*x)+.13*np.sin(5*a+.48*j)*np.exp(-2*t)))
    return np.stack(channels,axis=1).astype('f')

@lru_cache(maxsize=70)
def keys(midi):
    # FM glass piano with inharmonic hammer and a blurred stereo release.
    t=np.arange(BAR)/SR
    a=TAU*p.midi_to_hz(midi)*t
    e=shape(t,.002,.35)*np.exp(-3.8*t)
    x=a+1.36*np.sin(a*2.011)*np.exp(-11*t)
    return np.stack([e*(np.sin(x)+.38*np.sin(x*(1+.0027*j)+.12*j)+
                  .32*np.sin(2.007*a)*np.exp(-4.5*t)) for j in (-1,1)],axis=1).astype('f')

@lru_cache(maxsize=128)
def lead(midi,dur,soft):
    b=p.synth_cowbell_note(midi, duration_s=dur,brightness=.98,grit=2.1)
    t=np.arange(len(b))/SR
    # Add a lower analogue layer so deep pitches read on laptop speakers.
    x=TAU*p.midi_to_hz(midi-12)*t
    tone=np.tanh(2*np.sin(x)+.46*np.sin(3*x))*np.exp(-t/.15)*shape(t,.002,.06)
    v=p.biquad_filter(b*.71+tone*.39,'lowpass',1150 if soft else 5500)
    return (v*shape(t,.001,.016)).astype('f')

@lru_cache(maxsize=96)
def sub(midi,steps,glide):
    t=np.arange(round(STEP*steps))/SR
    f0=p.midi_to_hz(midi)
    f=f0*(1+(.68 if glide else .14)*np.exp(-t/(.059 if glide else .013)))
    a=TAU*np.cumsum(f)/SR
    e=shape(t,.003,.022)*np.exp(-.74*t)
    # The parallel path leaves the fundamental clear of the heavy clipping.
    wave=np.sin(a)
    upper=np.tanh(4.4*wave+.72*np.sin(a*2)+.2)-.03
    return ((.57*wave+.46*upper+.11*np.sin(a*2))*e).astype('f')

def compose():
    rng=np.random.default_rng(486341)
    music=HERE/'music'
    music.mkdir(exist_ok=True)
    kick=p.synth_kick(f_start=202,f_end=46,decay_s=.103,drive=2.65,rng=rng)
    snare=p.synth_snare(tone_hz=254,decay_s=.111,crunch=1.84,rng=rng)
    clap=p.biquad_filter(p.synth_snare(tone_hz=327,decay_s=.073,crunch=1.77,rng=rng),'highpass',650)
    rim=p.synth_perc_rim(pitch_hz=441)
    hat=p.synth_hihat(rng=rng)
    opened=p.synth_hihat(True,rng=rng)
    n=BAR*3
    drums,bells,low,back,snares,air,fx=[np.zeros((n,2),dtype='f') for _ in range(7)]
    stems=[drums,bells,low,back,snares,air,fx]
    frames=[]
    # Wide highway wash, pre-drop reverse swells and booming downbeats.
    sweeps=[]
    for i in range(3):
        sweep=p.render_riser_and_impact(BAR*2,[BAR/SR],BEAT,rng=rng)
        sweep[:BAR]*=(.50,.31,.67)[i]
        sweep[BAR:]*=.50
        sweep[-1800:]*=np.linspace(1,0,1800)[:,None]
        sweeps.append(sweep)
    temp=music/'afterlight.wav.partial'
    with wave.open(str(temp),'wb') as out:
        out.setparams((2,2,SR,0,'NONE',''))
        for bar in range(180):
            c,b=divmod(bar,30)
            i=(b-6)%8
            root=ROOTS[c]
            delta=PATHS[c][i] if b>=6 else [0,0,3,-2,0,0][b]
            if bar>=178: delta=0
            base=root+delta
            while base<26: base+=12
            major=delta in (-4,-2,3,1,8)
            third=4 if major else 3
            tones=[0,third,7,12,third+12]
            fill=i in (3,7)
            drop=bar in DROPS
            build=b in (4,5,20,21)
            quiet=(b<4 and c in (0,3,5)) or (c==3 and 12<=b<=19) or bar>=178
            half=(b<4 or 18<=b<20 or c in (2,3))
            hot=b>=22 or (6<=b<14)
            swing=[.017,.054,.071,.048,.01,.024][c]
            def at(s):
                return round(STEP*(s+(swing if .9<=s%2<=1.1 else 0)))
            def put(dst,s,source,gain,pan=0,echo=False):
                p._mix_into(dst,source,at(s),gain,pan)
                if echo:
                    for k,level in enumerate((.24,.126,.061,.038,.021),1):
                        p._mix_into(back,source,at(s+3*k),gain*level,(-1)**k*.61)
            # Pad voicing is kept in the mid register above the mono 808.
            for j,d in enumerate([0,7,12+third,22 if not major else 19]):
                put(back,0,pad(base+12+d,int(hot)),(.070 if quiet else .042)*[1.12,.89,.75,.57][j])
            if quiet or (b in (0,1,2,3,14,16,18,19)) or c in (3,5):
                for j,s in enumerate(([0,3,6,10,14] if half else [1,5,9,13])):
                    degree=tones[([1,2,4,3,2] if bar%2 else [3,1,2,0,2])[j]]
                    put(back,s,keys(base+36+degree),(.158 if quiet else .062)*(.89+.10*np.cos(j)),echo=True)
            if b in (5,21):
                put(fx,0,sweeps[(c+int(b==21))%3],.94)
            if b in (0,14,22):
                put(fx,0,opened,.35)
            if b in (0,15,19,29):
                put(fx,8,snare[::-1],.10,-.25)
            # Short shapes alternate with an inverted call, high answers, and rests.
            for j,(s,d) in enumerate(CELLS[c]):
                if quiet and (c==3 or j%3): continue
                if build and b%2 and s>=11: continue
                if b in (14,15,18,19) and j%2: continue
                if b<4 and j%2 and c!=1: continue
                if fill and s>=10: d=[7,3,0,12][j%4]
                if i in (1,5) and d==7 and j%2: d=10 if not major else 12
                if major and d in (3,15): d+=1
                if i==2 and j<3: d+=12
                length=.231 if j==0 or (s%4==0 and not fill) else .121
                pitch=base+36+d
                v=(.27 if hot else .205) * (1 if j==0 else .81+rng.random()*.16)
                if quiet: v*=.6
                if c==5 and b>=22: v*=1.1
                put(bells,s,lead(pitch,length,quiet or b<3),v,.15*np.sin(j*1.49),echo=True)
                if b>=22 and c in (1,4,5) and s%4==0:
                    put(bells,s,lead(pitch+12,.121,False),v*.41,-.33)
            if quiet:
                kicks=[0] if bar%2==0 and bar!=178 else []
            elif build:
                kicks=[0,4,8,12] if b%2==0 else [0,4,8]
            elif b<4:
                kicks=[0,6,10]
            else:
                kicks=KICKS[c][int(fill or i==2 or (b>=22 and i%2))]
            if bar==177: kicks=[0,4,8]
            for j,s in enumerate(kicks):
                put(drums,s,kick,(.41 if quiet else 1.13 if s==0 else .97))
            if quiet:
                put(low,0,sub(base,15,False),.28)
            else:
                for j,s in enumerate(kicks):
                    until=kicks[j+1] if j+1<len(kicks) else 16
                    if b in (5,21) and s==8: until=10
                    note=base+(12 if j==len(kicks)-1 and i in (2,6) else 0)
                    if i==7 and j==len(kicks)-1: note=base+7
                    put(low,s,sub(note,until-s-.05,j==2 or (drop and j==0)),.72 if hot else .58)
            if not quiet:
                for s in ([8] if half else [4,12]):
                    if b in (5,21) and s>10: continue
                    put(snares,s,snare,.65 if half else .54)
                    put(snares,s+.064,clap,.27,.28)
                    put(back,s+2.98,clap,.056,-.55)
                if b in (5,21):
                    for j,s in enumerate([0,2,4,6,8,9,10,11,12,12.5,13,13.5]):
                        put(snares,s,clap,.12+.022*j,.47*np.sin(j))
                elif fill:
                    put(snares,15,clap,.23,-.45)
                if c in (1,4) or (c==5 and b>=22):
                    for j,s in enumerate([1,3,5.5,7,11,14]):
                        put(air,s,rim,.19 if j%2 else .115,.38*np.cos(j))
                for j in range(8):
                    if b in (5,21) and j>=6: continue
                    if j%2 and (hot or c in (1,4)):
                        put(air,j*2,opened,.176,.27)
                    put(air,j*2,hat,.27 if j%2 else .144,-.16)
                if fill or b>=22:
                    for j in range(6):
                        put(air,13+j*.5,hat,.13+.023*j,-.52+.19*j)
            duck=p._compute_sidechain_env([at(k)/SR for k in kicks],BAR,SR,.89,.105)[:,None]
            bass=low[:BAR]*duck
            signal=(drums[:BAR]+bass+back[:BAR]*(.38+.62*duck)+snares[:BAR]+air[:BAR]+
                    bells[:BAR]*(.62+.38*duck)+fx[:BAR])
            signal+=rng.normal(0,.00195,signal.shape)
            # Soft clipping gives the drum hits room and bounds peaks without
            # resetting a compressor or normalizing independently at each bar.
            master=.915*np.tanh(signal*1.38)
            if bar==0: master[:5000]*=np.linspace(0,1,5000)[:,None]
            if bar>=178:
                fade=np.arange(BAR,dtype=float)+(bar-178)*BAR
                master*=np.cos(.5*np.pi*fade/(2*BAR-1))[:,None]**1.45
            out.writeframes((master*(10**(-4/20))*32767).astype('<i2').tobytes())
            levels={}
            for key,buf,ref in [('kick_energy',drums,.63),('snare_energy',snares,.29),('bass_energy',bass,.49),('cowbell_energy',bells,.17),('rms',master,.56)]:
                values=np.sqrt((buf[:BAR].reshape(50,-1)**2).mean(axis=1))
                levels[key]=np.minimum(1,values/ref)
            for j in range(50):
                frame=bar*50+j
                frames.append(dict(frame=frame,time=round(frame/30,5),beat=round(frame*.08,4),bar=bar,
                    phase_in_beat=round((frame*2%25)/25,4),
                    section='drop' if drop else 'break' if quiet else 'build' if build else 'groove',
                    drop_impact=round(float(np.exp(-j/4.5)),4) if drop else 0,
                    **{k:round(float(v[j]),4) for k,v in levels.items()}))
            for stem in stems:
                stem[:-BAR]=stem[BAR:]
                stem[-BAR:]=0
            if b==29: print('Movement',c+1,'complete',flush=True)
    grid=dict(preset='afterlight',name='Night Relay — Afterlight',style='DRIFT / BAILE / MEMPHIS',
        bpm=144,duration_s=300,fps=30,sample_rate=SR,num_frames=len(frames),
        drop_times_s=[round(d*BAR/SR,5) for d in DROPS],frames=frames)
    meta=music/'afterlight.json.partial'
    meta.write_text(json.dumps(grid,separators=(',',':')))
    temp.replace(music/'afterlight.wav')
    meta.replace(music/'afterlight.json')

if __name__=='__main__':
    compose()

"""Signal. 5 x 36 bars. Reuse the studio's instrument definitions and mix in a rolling buffer."""
from afterlight_score import BAR,SR,TAU,STEP,BEAT,keys,lead,sub,pad,p,shape,HERE
from functools import lru_cache
import numpy as np, json, wave
roots=[31,31,29,29,31]
paths=[[0,0,3,3,-2,-2,-4,-2],[0,0,-4,-4,3,1,0,7],[0,0,5,5,3,3,-2,-2],[0,3,5,7,0,-2,3,-2],[0,0,-2,-2,3,5,-4,-2]]
riffs=[
 [(0,0),(3,7),(5,10),(6,12),(10,3),(12,7),(15,5)],
 [(0,12),(2,7),(3,5),(5,3),(6,0),(8,0),(11,7),(12,10),(14,7)],
 [(0,7),(3,10),(6,14),(8,19),(11,15),(14,12)],
 [(0,0),(2,12),(3,10),(6,7),(8,0),(10,3),(11,7),(14,2)],
 [(0,0),(1.5,7),(3,10),(4,12),(6,15),(7,12),(8,7),(11,3),(12,7),(14,5),(15,3)]]
patterns=[[0,3,6,11,14],[0,4,8,12],[0,7,10],[0,3,5,8,11,14],[0,4,7,8,12,14]]
drops=[36*c+b for c in range(5) for b in (8,24)]
@lru_cache(maxsize=40)
def wire(midi):
    t=np.arange(BAR*2)/SR
    a=TAU*p.midi_to_hz(midi)*t
    w=a+.053*np.sin(TAU*4.5*t)
    airy=np.stack([np.sin(w*det)+.3*np.sin(w*2)+.22*np.cos(w*3.004)+.15*np.sin(4*w*det) for det in (.998,1.002)],1)
    return (airy*shape(t,.49,1.46)[:,None]).astype('f')
def compose():
    rng=np.random.default_rng(728034)
    kick=p.synth_kick(f_start=184,f_end=45,decay_s=.136,drive=3.2,rng=rng)
    snare=p.synth_snare(tone_hz=226,decay_s=.131,crunch=2.14,rng=rng)
    clap=p.biquad_filter(p.synth_snare(tone_hz=335,decay_s=.085,crunch=2,rng=rng),'highpass',920)
    closed=p.synth_hihat(rng=rng);opened=p.synth_hihat(True,rng=rng)
    click=p.synth_perc_rim(pitch_hz=528)
    sweep=p.render_riser_and_impact(2*BAR,[BAR/SR],BEAT,rng=rng)*.24
    sweep[-1800:]*=np.linspace(1,0,1800)[:,None]
    buffers=[np.zeros((BAR*4,2),'f') for _ in range(6)]
    drum,bass,hats,claps,leadline,room=buffers
    frames=[]
    with wave.open(str(HERE/'music/signal.wav'),'wb') as wav:
        wav.setparams((2,2,SR,0,'NONE',''))
        for bar in range(180):
            chapter,b=divmod(bar,36)
            accent=b in (8,24)
            active=8<=b<16 or 24<=b<34
            muted=b<4 or (16<=b<20 and chapter in (0,2,3)) or bar>=178
            tension=b in (6,7,22,23)
            last=b in (7,23)
            offset=paths[chapter][b%8] if bar<178 else 0
            root=roots[chapter]+offset
            if root<26: root+=12
            major=offset in (-4,-2,3)
            third=4 if major else 3
            def at(s):return round((s+(.04 if s%2==1 else 0))*STEP)
            def put(track,s,src,gain,pan=0,echo=0):
                p._mix_into(track,src,at(s),gain,pan)
                if echo:
                    for i in range(1,5):p._mix_into(room,src,at(s+3*i),gain*echo*.57**(i-1),.66*(-1)**i)
            for j,interval in enumerate((0,7,12+third,19)):
                put(room,0,pad(root+12+interval,active),(.055 if active else .081)*(1-.16*j))
            if b%2==0:
                put(room,0,wire(roots[chapter]+36+[7,10,5,3][b//2%4]),.057 if muted else .021)
            if last: put(room,0,sweep,1)
            if muted or b%4==3 or chapter==2:
                for j,s in enumerate([0,3,6,10,12]):
                    note=[12,7,third,14,10][j] if b%2==0 else [7,12,19,12+third,14][j]
                    put(room,s,keys(root+36+note),.122 if muted else .059,.22*sinpan(j),.35)
            for j,(s,interval) in enumerate(riffs[chapter]):
                if muted and j%4 or last and s>9 or not active and j%2:continue
                if major and interval in (3,15):interval+=1
                if b%4==3 and s>=10:interval=[12,10,7,5][j%4]
                if b>=24 and j in (1,3):interval+=12
                if b%8==6 and s<4:interval-=5
                pitch=root+36+interval
                gain=(.11 if muted else .268 if active else .185)*(.86+.14*rng.random())
                put(leadline,s,lead(pitch,.23 if s%4==0 else .133,muted or not active),gain,.19*sinpan(j),.25)
                if active and s%4==0:put(room,s,lead(pitch-12,.21,True),gain*.59)
            hits=([0] if b%2==0 and bar<178 else []) if muted else [0,4,8] if last else [0,4,8,12] if tension else patterns[chapter]
            if active and b%4==3:hits=[0,3,6,8,11,12,14]
            for j,s in enumerate(hits):
                put(drum,s,kick,.54 if muted else 1.16 if s==0 else .95)
                until=hits[j+1] if j+1<len(hits) else 10 if last else 16
                shift=12 if j>0 and b%4==2 and s>=12 else 7 if b%4==3 and s>=12 else 0
                put(bass,s,sub(root+shift,until-s-.07,accent or j==2),.29 if muted else .78 if active else .59)
            if not muted:
                for s in ([8] if chapter in (0,2) and b<24 else [4,12]):
                    if last and s>8:continue
                    put(claps,s,snare,.57);put(claps,s+.057,clap,.29,-.21,.15)
                for i in range(8):
                    if last and i>5:continue
                    put(hats,i*2,opened if active and i%4==1 else closed,.18 if i%2 else .124,.29*sinpan(i))
                if last or b%4==3:
                    for j in range(8):put(hats,10+j*.5,closed,.14+.011*j,.51*sinpan(j))
                if tension:
                    for j in range(12):put(claps,4+j*(.8 if last else 1),clap,.085+.018*j)
                if chapter in (1,3,4):
                    for j,s in enumerate([3,6,9.5,11,15]):put(hats,s,click,.106,.4*sinpan(j))
            duck=p._compute_sidechain_env([at(s)/SR for s in hits],BAR,SR,.85,.113)[:,None]
            low=bass[:BAR]*duck
            mix=drum[:BAR]+claps[:BAR]+low+hats[:BAR]+room[:BAR]*(.51+.49*duck)+leadline[:BAR]*(.71+.29*duck)
            mix=np.tanh(mix*1.41)*.579
            if bar==0:mix[:8000]*=np.linspace(0,1,8000)[:,None]
            if bar>=178:mix*=np.cos((np.arange(BAR)+(bar-178)*BAR)/(2*BAR-1)*np.pi*.5)[:,None]**1.4
            wav.writeframes((mix*32767).astype('<i2').tobytes())
            levels={}
            for key,stem,ref in [('kick_energy',drum,.6),('snare_energy',claps,.3),('bass_energy',low,.47),('cowbell_energy',leadline,.15),('rms',mix,.33)]:
                levels[key]=np.minimum(1,np.sqrt((stem[:BAR].reshape(50,-1)**2).mean(axis=1))/ref)
            for j in range(50):
                frames.append(dict(frame=len(frames),time=round(len(frames)/30,5),bar=bar,beat=len(frames)*.08,
                    drop_impact=round(float(np.exp(-j/5)),4) if accent else 0,
                    **{key:round(float(v[j]),4) for key,v in levels.items()}))
            for buf in buffers:buf[:-BAR]=buf[BAR:];buf[-BAR:]=0
            if b==35:print('Movement',chapter+1,flush=True)
    data=dict(preset='signal',name='Night Relay — Signal',bpm=144,duration_s=300,fps=30,sample_rate=SR,num_frames=9000,drop_times_s=[round(b*5/3,5) for b in drops],frames=frames)
    (HERE/'music/signal.json').write_text(json.dumps(data,separators=(',',':')))
def sinpan(i):return float(np.sin(i*1.8))
if __name__=='__main__':compose()

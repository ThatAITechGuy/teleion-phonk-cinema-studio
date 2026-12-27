"""Create the studio score using the parent project's local synth and stem envelopes."""
from pathlib import Path
import json, sys, tempfile, wave
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from phonk_audio import generate_phonk_audio, AUDIO_PRESETS

# Original three-movement cue, 9 bars each. A staggered three-note call
# passes between the high bell, the low octave and the bass over the cuts.
def compose():
    music=ROOT/'music'
    music.mkdir(exist_ok=True)
    frames, drops, parts = [],[],[]
    for i, style in enumerate(['drift_tokyo','brazilian_chrome','memphis_night']):
        key = [76, 76, 79][i]
        def riff(seq):
            return [(s,key+n-[12,0,12][i],d,v*[.72,.58,.68][i]) for s,n,d,v in seq]
        a=riff([(0,0,2,.92),(2,7,.7,.63),(3,3,1,.74),(6,1,1.6,.85),(8,0,2,1),(11,-5,.9,.67),(12,-2,1.3,.85),(14,1,.6,.77)])
        b=riff([(0,12,1,.93),(1.5,7,.8,.76),(3,3,1.2,.8),(5,0,.9,.6),(6,7,1.3,.95),(8,6,1,.89),(10,3,1,.74),(11,1,.8,.71),(12,0,2,.95),(15,-5,.9,.75)])
        if i==1:
            a=[((s+1)%16,n,d,v) for s,n,d,v in a]
        if i==2:
            a,b=b,a
        AUDIO_PRESETS['relay']=dict(AUDIO_PRESETS[style], name='Night Relay',drop_bars=[[3,7],[1,5],[2,6]][i],
            cowbell_riff_a=a,cowbell_riff_b=b,cowbell_grit=[2.3,2.15,2.6][i],
            bass_pattern=[(0,3,key-48,.99,None),(3,3,key-48,.91,None),(6,2,key-47,.95,key-48),
                          (8,4,key-48,.98,None),(12,2,key-41,.96,key-48),(14,2,key-45,.96,None)])
        with tempfile.TemporaryDirectory() as d:
            clip=Path(d)/'part.wav'
            g=generate_phonk_audio('relay',clip,duration_override=15,bpm_override=144,fps=30,seed=194+i)
            with wave.open(str(clip),'rb') as w:
                parts.append(np.frombuffer(w.readframes(w.getnframes()),'<i2'))
        drops += [round(t+i*15,4) for t in g['drop_times_s']]
        for f in g['frames']:
            f['frame']+=450*i
            f['time']=round(f['frame']/30,5)
            f['bar']+=9*i
            f['beat']+=36*i
            frames.append(f)
    with wave.open(str(music/'relay.wav'),'wb') as w:
        w.setparams((2,2,48000,0,'NONE','not compressed'))
        # Stereo engine climbs between the first three shifts and on the two
        # later launches. Keep the tire wash behind the musical transients.
        mix=np.concatenate(parts).astype(float).reshape(-1,2)/32768*.69
        from phonk_audio import biquad_filter
        rng=np.random.default_rng(322)
        for start,end,lo,hi,level in [(0,2.46,1460,5100,.1),(2.46,3.33,3830,5710,.07),(3.33,5.1,4370,7170,.09),
                                       (11.4,13.9,5250,6900,.054),(15,16.7,2220,6590,.085),
                                       (29.9,33.31,2550,6830,.091),(42.4,44.93,4620,7420,.071)]:
            ix,jx=round(start*48000),round(end*48000)
            u=np.arange(jx-ix)/(jx-ix)
            hz=(lo+(hi-lo)*(1-(1-u)**1.5)+33*np.sin(65*u))/60
            phi=np.cumsum(hz)*(2*np.pi/48000)
            motor=np.tanh(.52*np.sin(phi*1.5)+.9*np.sin(phi*3)+.42*np.sin(phi*6)+.22*np.sin(phi*9)+.2*np.sin(phi*12))
            air=biquad_filter(rng.normal(size=(len(u),2)), 'lowpass',2200,48000,.7)
            amp=np.minimum(np.minimum(1,u*12),(1-u)*7)*level
            mix[ix:jx]+=amp[:,None]*(motor[:,None]+air*.47)
        w.writeframes((np.clip(mix,-.97,.97)*32767).astype('<i2').tobytes())
    g.update(duration_s=45,frames=frames,num_frames=len(frames),style='DRIFT / BAILE / MEMPHIS',drop_times_s=drops)
    g.pop('audio_stats')
    (music/'relay.json').write_text(json.dumps(g,separators=(',',':')))
    print('Night Relay', drops)
if __name__=='__main__':
    compose()

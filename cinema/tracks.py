"""Local beat builder and analysis of decoded 48 kHz stereo PCM."""
import json, sys, time, wave
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
LIB=ROOT/'music'/'custom'
sys.path.insert(0,str(ROOT.parent))
from phonk_audio import generate_phonk_audio, AUDIO_PRESETS

def analyse(pcm,bpm=None):
    """Estimate low-frequency and transient energy, tempo and drop candidates.

    These are proxies on a full mix. The parent synth supplies actual stem
    envelopes for scores built from its sequencer.
    """
    if not 4*48000<=len(pcm)<=45*48000:
        raise ValueError("Use a clip between 4 and 45 seconds.")
    mono=pcm.astype(np.float32).mean(axis=1)/32768
    frames=len(mono)//1600
    pad=np.pad(mono,(1248,4096))
    window=np.hanning(4096)
    fft=np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(pad,4096)[::1600][:frames]*window))
    rms=np.sqrt(np.mean(mono[:frames*1600].reshape(-1,1600)**2,axis=1))
    def normalize(x):
        return np.clip(x/max(1e-6,np.percentile(x,97)),0,1)
    def flux(x):
        return np.maximum(0,np.diff(x,axis=0,prepend=x[:1]))
    bass=normalize(np.linalg.norm(fft[:,3:12],axis=1))
    kick=normalize(np.convolve(flux(bass),[.45,1,.7,.32,.14],mode='same'))
    hat=normalize(flux(fft[:,200:930]).sum(axis=1))
    bell=normalize(np.linalg.norm(fft[:,35:190],axis=1))
    accent=.6*kick+.4*hat
    if bpm is None:
        tempos=np.arange(90,191)
        lags=1800/tempos
        ac=np.correlate(accent-accent.mean(),accent-accent.mean(),'full')[frames-1:]
        score=sum(weight*np.interp(lags*n,np.arange(frames),ac) for n,weight in [(1,1),(2,.8),(4,.65),(8,.4)])
        bpm=int(tempos[score.argmax()]) if score.max()>0 else 140
    if not 70<=bpm<=210: raise ValueError("Choose 70 to 210 BPM.")
    # Rank increases in bass energy over equal windows either side of a hit.
    s=np.pad(bass,(24,24))
    avg=np.convolve(s,np.ones(24)/24,'valid')
    rank=(avg[24:-1]-avg[:-25])+.18*accent
    drops=[]
    for i in np.argsort(-rank):
        if 26<i<frames-16 and all(abs(i-d)>100 for d in drops):
            drops.append(int(i))
        if len(drops)>=max(1,round(frames/215)): break
    impact=np.zeros(frames)
    for d in drops: impact[d:d+15]=np.exp(-np.arange(15)/4)
    data=[dict(zip(('rms','kick_energy','snare_energy','bass_energy','cowbell_energy','drop_impact'),map(float,row)))
          for row in zip(normalize(rms),kick,hat,bass,bell,impact)]
    return dict(frames=data,num_frames=frames,bpm=bpm,fps=30,duration_s=frames/30,
                drop_times_s=[round(d/30,4) for d in sorted(drops)])

def new_track(style,bpm,seconds,raw=None):
    LIB.mkdir(parents=True,exist_ok=True)
    if raw is not None:
        pcm=np.frombuffer(raw,dtype='<i2').reshape(-1,2)
        grid=analyse(pcm,bpm)
        style='import'
        bpm=grid['bpm']
    elif style not in AUDIO_PRESETS or not bpm or not 70<=bpm<=210 or not 4<=seconds<=45:
        raise ValueError('Invalid synth settings.')
    seed=time.time_ns()%100000000
    name=f'{style}_{bpm}_{seed:08}'
    wav=LIB/(name+'.wav')
    meta=LIB/(name+'.json')
    if raw is None:
        generate_phonk_audio(style,wav,meta,duration_override=seconds,bpm_override=bpm,fps=30,seed=seed)
    else:
        with wave.open(str(wav),'wb') as w:
            w.setparams((2,2,48000,0,'NONE',''))
            w.writeframes(raw[:grid['num_frames']*6400])
        meta.write_text(json.dumps(grid,separators=(',',':')))
    return name,wav,meta

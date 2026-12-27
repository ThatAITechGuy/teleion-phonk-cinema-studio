"""A reproducible search over simplified windshield film response.
Runs standalone on a CPU in Python with NumPy. No external files or networking.
"""
from pathlib import Path
import numpy as np, json, csv, time
from itertools import product
out=Path('/kaggle/working') if Path('/kaggle/working').is_dir() else Path.cwd()
n=4096
def halton(base):
    i=np.arange(1,n+1)
    result=np.zeros(n)
    scale=1
    while i.max():
        scale/=base;result+=(i%base)*scale;i//=base
    return result
# A finite-volume coverage proxy in sixteen strips. Rain flux, surfactant
# runoff and blade efficiency vary separately. All acceptance windows are
# artistic constraints for legibility, not a vehicle safety specification.
rain=.12+.98*halton(2)
drain=.13+1.58*halton(3)
clear=.7+.293*halton(5)
freq=.68+.64*halton(7)
slip=.03+.72*halton(11)
fog=.02+.18*halton(13)
levels=[.22,.97,.53]
score=np.zeros(n)
fields=[]
for level in levels:
    x=np.arange(16)[None,:]
    t=np.zeros((n,16),'f')
    haze=np.zeros_like(t)
    pressure=(1.23-.38*np.cos(x*.31))
    prior=0
    collection=[]
    for k in range(24*20):
        u=k/24
        rate=freq*(.35+level*.74)
        pos=.5-.5*np.cos(2*np.pi*u*rate[:,None])
        flux=rain[:,None]*level*pressure*(.83+.24*np.sin(1.73*u+x*.57)+.09*np.sin(5.38*u+x*.39))
        t+=((1.-t)*flux-drain[:,None]*t**2)*.0416667
        crossed=(((x+.5)/16-prior)*((x+.5)/16-pos)<=0)
        haze+=(fog[:,None]*t-.51*haze)*.0416667
        # Blades leave a small smear and sweep water sideways.
        swept=t*crossed*clear[:,None]
        t-=swept
        t[:,1:]+=swept[:,:-1]*slip[:,None]*.38
        np.clip(t,0,.98,out=t)
        if k>=7*24:collection.append((t[:,3:13]+haze[:,3:13]).mean(axis=1).copy())
        prior=pos
    a=np.array(collection)
    m=a.mean(axis=0);v=a.std(axis=0);q=np.quantile(a,.95,axis=0)
    ideal=.055+.156*level
    score+=((m-ideal)/.041)**2+((v-(.017+.064*level))/.028)**2+(np.maximum(q-.42,0)/.04)**2
    fields.extend([m,v,q])
score+=((freq-1.05)/.28)**2+((clear-.942)/.058)**2+((drain-.74)/.42)**2
order=np.argsort(score)
names=['rain','drain','clear','freq','slip','fog','light_mean','light_sd','light_high','storm_mean','storm_sd','storm_high','return_mean','return_sd','return_high','score']
table=np.stack([rain,drain,clear,freq,slip,fog,*fields,score],axis=1)
np.savetxt(out/'profiles.csv',table[order],header=','.join(names),comments='',fmt='%.7f',delimiter=',')
best=dict(zip(names,[float(v) for v in table[order[0]]]))
best.update(candidates=n,steps_per_candidate=1440,independent_strip_updates=n*1440*16)
(out/'selected.json').write_text(json.dumps(best,indent=2))
print('Finite results',np.isfinite(table).all(),n,best)

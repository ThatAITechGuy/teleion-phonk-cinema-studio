"""An hour of stereo ambience built from two original generated sound beds.
The finer layer shifts between the two banks, with asynchronous crossfades."""
from long_audio import source,enc
from master import C,D
import numpy as np
def loop(a,t,fade):
 n=len(a)-fade
 u=t%n
 y=a[u].copy()
 sel=u<fade
 angle=u[sel,None]*(np.pi*.5/fade)
 y[sel]=y[sel]*np.sin(angle)+a[u[sel]+n]*np.cos(angle)
 return y
def mix():
 one=source('riffle');two=source('brook');sr=48000
 # Remove the startup and tail of each generated source from the looping region.
 one=one[2*sr:-sr];two=two[3*sr:-2*sr]
 frames=np.arange(sr)
 x=frames.astype('f')/sr
 with enc(C/'willow.m4a',150) as p:
    for sec in range(3600):
       t=x+sec
       a=loop(one,frames+sec*sr+16*sr,237600)
       b=loop(two,frames+sec*sr+22*sr,174400)
       v=.21*np.sin(.025*t)+.09*np.cos(.087*t)+.054*np.cos(.16*t)
       l=.88+.07*np.sin(.096*t)+.04*np.cos(.17*t)
       k=np.stack((l+v*.37,l-v*.37),axis=1)
       m=a*k*5.7+b[:,::-1]*(.48+v[:,None])*10.3
       m=.86*np.tanh(m)
       m*=np.clip(np.minimum(t/2,(3600-t)/4),0,1)[:,None]
       p.stdin.write(m.astype('<f4').tobytes())
       if sec%600==599:print('Audio seconds',sec+1,flush=True)
 if p.returncode:raise RuntimeError('ffmpeg did not finish')
if __name__=='__main__':mix()

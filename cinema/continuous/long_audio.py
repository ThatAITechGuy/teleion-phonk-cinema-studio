"""Streaming one-hour ambience. Two overlapping asynchronous beds, shaped and panned
over time. Crossfades never run both layers through the same loop point."""
from pathlib import Path
import numpy as np, subprocess,wave,sys
root=Path(__file__).resolve().parent
from master import C
def source(name):
 with wave.open(str(root/'audio/.state'/(name+'.wav')),'r') as w:
    assert w.getframerate()==48000 and w.getnchannels()==2
    return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype('f')/32768
def enc(file,rate=112):
 return subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','f32le','-ac','2','-ar','48000','-i','-','-c:a','aac','-b:a',str(rate)+'k','-threads','2',file],stdin=subprocess.PIPE)
def ambience(name):
 raw=source(name)
 with enc(C/(name+'.m4a'),108) as proc:
    def bed(t,start,end,overlap):
       length=end-start-overlap
       index=t%length
       a=raw[start+index].copy()
       sel=index<overlap
       p=(index[sel]/overlap)[:,None]*np.pi/2
       a[sel]=np.sin(p)*a[sel]+np.cos(p)*raw[start+length+index[sel]]
       return a
    for i in range(3600):
       t=np.arange(i*48000,(i+1)*48000)
       sec=(t/48000).astype('f')
       primary=bed(t,0,len(raw)-2400,48000*3)
       spare=bed(t+1538000,241000,4649000,48000*4)[:,::-1]
       m=(.27+.094*np.cos(.027*sec)+.058*np.sin(.173*sec))[:,None]
       gain=(.84+.044*np.cos(.181*sec)+.038*np.sin(.047*sec))[:,None]
       field=(primary*(1-m*.54)+spare*m)*gain
       field[:,1]*=1+.043*np.sin(.087*sec)
       field[:,0]*=1-.043*np.sin(.087*sec)
       if i<2 or i>=3597:field*=np.clip(np.minimum(sec*.5,(3600-sec)/3),0,1)[:,None]
       proc.stdin.write((.82*np.tanh(field*16)).astype('<f4').tobytes())
 if proc.returncode:raise RuntimeError('Audio encoder failed')
if __name__=='__main__':ambience(sys.argv[1])

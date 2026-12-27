"""Quantize diagnostic features only. Reference pixels never enter a production frame."""
import json,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
def measure(rgb):
 a=rgb.astype('f')/255.
 y=a@np.array([.2126,.7152,.0722],'f')
 p=np.percentile(y,[5,25,50,80,95,99])
 c=(a.max(axis=-1)-a.min(axis=-1))
 # Chroma, luma and edge metrics are on decoded, display-referred RGB.
 out=dict(zip(['q05','q25','q50','q80','q95','q99'],p))
 out.update(mean=y.mean(),range=y.std(),high=(y>.93).mean(),dark=(y<.06).mean(),chroma=c.mean(),edge=np.abs(np.diff(y,axis=-1)).mean())
 if rgb.ndim==4:
    delta=np.abs(np.diff(y,axis=0)).mean((1,2))
    out.update(temporal=delta.mean(),motion95=np.percentile(delta,95))
 return {k:round(float(v),5) for k,v in out.items()}
def film(path,t=0,seconds=8):
 raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-ss',str(t),'-i',str(path),'-an','-t',str(seconds),'-vf','fps=24,scale=256:144:flags=area','-pix_fmt','rgb24','-f','rawvideo','-'])
 return measure(np.frombuffer(raw,np.uint8).reshape(-1,144,256,3))
def thumb(file):
 im=Image.open(file).convert('RGB')
 if im.size==(480,360):im=im.crop((0,45,480,315))
 a=np.asarray(im)
 keep=np.where(a.mean((1,2))>5)[0]
 if len(keep)>im.height//2:im=im.crop((0,int(keep[0]),im.width,int(keep[-1])+1))
 return measure(np.array(im.resize((256,144),Image.Resampling.LANCZOS)))
def refs():
 d=Path('/tmp/relay-baselines')
 files={name:film(d/name) for name in ['creek.webm','river.webm']}
 for folder in (d,Path('/tmp/nightref'),Path('/tmp/style-refs')):
    for f in folder.glob('*.jpg'):
      if 'webm' not in f.name:files[f.name]=thumb(f)
 (HERE/'sources/reference_metrics.json').write_text(json.dumps(files,indent=2))
 for n in ['creek.webm','river.webm','4LVMU_RyZwg_hqdefault.jpg','mlyRnRVD3Ao_hq2.jpg','FscD3-HOU-o_hq2.jpg','b9XY3-SEJ-c_hq3.jpg','x9fB-2OOHFo_hq1.jpg']:
    print(n,files.get(n))
if __name__=='__main__':refs()

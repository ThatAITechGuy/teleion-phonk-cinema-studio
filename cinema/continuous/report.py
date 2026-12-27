"""Read every shot bank and check the delivery timeline. Generate review posters
and feature metrics from decoded video only, never from the 3D viewport."""
from pathlib import Path
import json,subprocess,re
from PIL import Image,ImageDraw
from compare import film
from master import *
spot={'lowbeam':[4,9,33,60.8,78.3,95,132.7,159,225,297,472,615,949,1375,1782,2027,2418,3232,3599.1],
'vector':[1.81,14,21.2,25.83,66,726,1499,2246,3116,3599.2],
'contact':[0,745,1552,2193,3232,3599.2],'vespera':[3.4,10.2,19.8,54,67.6,177.1,623,1249,1778,2440,3098,3599.1],
'brook':[17,137,301,455,670,988,1171,1470,1687,2111,2268,2448,2809,3022,3376,3599.1],
'rain':[9,12,26.21,53,84,93,562,843,1177,1451,1673,1873,2308,2784,3325,3599.15],
'willow':[27,211,460,544,722,1014,1291,1536,1805,1931,2378,2470,2665,2980,3251,3599.1],
'interstate':[18,31,87,126,300,625,1050,2018,3096,3599.3],
'tape':[3,14,36,52,85,341,677,1350,1982,2352,3164,3599.2]}
covers={'lowbeam':64.58,'brook':7.1,'vector':8.2,'vespera':9.23,'contact':3,'rain':34.15,'willow':368.4,'interstate':29,'tape':15.33}
def probe(file):
 return json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams','-show_format',file]))
def review(tag):
 f=OUT/(tag+'.mp4')
 if not f.is_file():return
 meta=probe(f);v,a=meta['streams'][:2];w,h=[v[k] for k in ('width','height')]
 assert min(float(x['duration']) for x in (a,v))>=3600-.001 and w*h>0
 def jpeg(t,file,width):
    subprocess.run(['ffmpeg','-threads','1','-v','error','-nostdin','-xerror','-y','-ss',str(t),'-i',f,'-an','-vf',f'scale={width}:-2:flags=lanczos','-frames:v','1','-c:v','mjpeg','-q:v','2','-threads','1',file],check=True)
    assert file.stat().st_size>800
 jpeg(covers[tag],OUT/(tag+'.jpg'),min(w,1600))
 cols=5 if tag=='vector' else 4
 width=182 if tag=='vector' else 330
 height=round(h*width/w)
 times=spot[tag]
 overview=Image.new('RGB',(width*cols,(height+19)*math.ceil(len(times)/cols)),(15,19,19))
 c=ImageDraw.Draw(overview)
 import tempfile
 with tempfile.TemporaryDirectory() as folder:
    tmp=Path(folder)/'view.jpg'
    for i,t in enumerate(times):
       jpeg(t,tmp,width)
       im=Image.open(tmp)
       x=(i%cols)*width;y=(i//cols)*(height+19)
       overview.paste(im,(x,y))
       c.text((x+5,y+height+4),f'{int(t//60):02d}:{int(t%60):02d}',fill='#e7d9b9')
 overview.save(OUT/(tag+'-frames.jpg'),quality=91)
 tests=spot[tag][:4] if tag!='contact' else [0]
 stats={str(t):film(f,t,1.25) for t in tests}
 (D/'measurements'/(tag+'-decoded.json')).write_text(json.dumps(dict(time=stats,video=v,audio=a),indent=2))
 print(tag,'frames at',times,'verified',flush=True)
if __name__=='__main__':
 for tag in sys.argv[1:] or list(spot):review(tag)

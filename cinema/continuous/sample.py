"""Seek into an edit at chosen instants. No frames imported into the production."""
from pathlib import Path
import sys,subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
import io
path=Path(sys.argv[1])
cols=int(sys.argv[2]);w=int(sys.argv[3])
times=[float(s) for s in sys.argv[4:]]
def get(t):
  try:
    d=subprocess.check_output(['ffmpeg','-nostdin','-threads','1','-v','error','-xerror','-ss',str(t),'-i',path,'-frames:v','1','-an','-vf',f'scale={w}:-2:flags=lanczos','-c:v','mjpeg','-threads','1','-q:v','2','-f','image2pipe','pipe:1'])
    return Image.open(io.BytesIO(d))
  except Exception as exc: print(t,exc);raise
with ThreadPoolExecutor(2) as pool:
 photos=list(pool.map(get,times))
h=photos[0].height
layout=Image.new('RGB',(w*cols,(h+20)*((len(times)+cols-1)//cols)),'#141517')
draw=ImageDraw.Draw(layout)
for i,t in enumerate(times):
 x,y=(i%cols)*w,(h+20)*(i//cols)
 layout.paste(photos[i],(x,y))
 draw.text((x+4,y+h+3),'%02d:%02d'%(int(t//60),int(t%60)),fill='#daddda')
layout.save('proofs/'+path.stem+'-selection.jpg',quality=92)

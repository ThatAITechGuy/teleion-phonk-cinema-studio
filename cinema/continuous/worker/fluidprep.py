"""Stage a standalone Python kernel. Carry only the binary waterline mask."""
from pathlib import Path
import json,zlib,base64
base=Path(__file__).resolve().parent
D=base.parent
s=(D/'brook.cpp').read_text()
s=s.replace('cycles=240*120','cycles=240*3600').replace('if(n%2400==0)','if(n%14400==0)')
s=s.replace('sum/=points.size();m/=points.size();','''sum/=points.size();m/=points.size();
     // Control floating point mass drift every quarter-second.
     const float inv=1./m;
     for (const auto& v:points) for(int q=0;q<9;q++)src[v.i].p[q]*=inv;''')
s=s.replace('target*(1.f+.043f*sin(n*.0011f)+.028f*cos(n*.0039f))','target*(.973f+.048f*sin(n*.0011f)+.016f*cos(n*.0039f)+.051f*sin(n*.000081f)+.027f*cos(n*.000319f))')
p=base/'fluid'
kernel=("""from pathlib import Path
import base64,hashlib,subprocess,zlib,tempfile,json,shutil
cpp="""+repr(s)+"\nshoreline="+repr(base64.b64encode(zlib.compress((D/'assets/islands.bin').read_bytes(),9)).decode())+"""
def run():
  target=Path('/kaggle/working') if Path('/kaggle/working').exists() else Path.cwd()
  with tempfile.TemporaryDirectory() as folder:
    d=Path(folder);(d/'assets').mkdir(); (d/'sources').mkdir()
    (d/'assets/islands.bin').write_bytes(zlib.decompress(base64.b64decode(shoreline)))
    (d/'fluid.cpp').write_text(cpp)
    subprocess.run(['g++','-O3','-ffp-contract=fast','-march=native','-std=c++17','fluid.cpp','-o','solver'],cwd=d,check=True)
    subprocess.run(['./solver','.525','.052'],cwd=d,check=True)
    raw=d/'assets/flow.bin'
    frame=112*224*4
    assert raw.stat().st_size==frame*(3600*4+1)
    manifest=[]
    with raw.open('rb') as data:
       for i in range(60):
          data.seek(i*240*frame)
          block=data.read(241*frame)
          zipped=zlib.compress(block,2)
          (target/f'{i:02}.z').write_bytes(zipped)
          manifest.append([i,len(block),len(zipped),hashlib.sha256(block).hexdigest()])
    (target/'index.json').write_text(json.dumps(manifest))
    shutil.copyfile(d/'sources/flow.csv',target/'hydro.csv')
    print('Stored 14401 frames from 876000 steps')
if __name__=='__main__':run()
""")
(p/'river.py').write_text(kernel)
meta=json.loads((base/'fit/kernel-metadata.json').read_text());meta.update(id=meta['id'].split('/')[0]+'/willow-current-hour-1227',title='Willow Current Hour 1227',code_file='river.py',is_private=True,enable_internet=False,enable_gpu=False)
(p/'kernel-metadata.json').write_text(json.dumps(meta,indent=2))

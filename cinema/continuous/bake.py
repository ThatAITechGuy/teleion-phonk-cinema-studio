"""Cross-mesh AO bake. The asset keeps the author's GLB intact."""
import numpy as np
from pathlib import Path
import json,struct,subprocess,tempfile
here=Path(__file__).resolve().parent
raw=(here/'assets/m4.glb').read_bytes()
size=struct.unpack_from('<I',raw,12)[0]
g=json.loads(raw[20:20+size]);buf=memoryview(raw)[28+size:]
def read(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
 t={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]
 n={'SCALAR':1,'VEC3':3,'VEC2':2}[a['type']]
 return np.frombuffer(buf,t,count=n*a['count'],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)
def bake():
 pos=[];nor=[];ids=[];count=0
 for m in g['meshes']:
    p=m['primitives'][0];a=p['attributes']
    v=read(a['POSITION'])
    pos.append((v-[285.696,-165.4,0])*.2424)
    nor.append(read(a['NORMAL']))
    if p['material'] not in [7,19,22]:ids.append(read(p['indices'])+count)
    count+=len(v)
 with tempfile.TemporaryDirectory() as d:
    exe=Path(d)/'bake'
    subprocess.run(['clang++','-O3','-std=c++17','-ffast-math',str(here/'bake.cpp'),'-o',exe],check=True)
    pack=struct.pack('<ii',count,sum(map(len,ids))//3)+b''.join(np.concatenate(a).astype(t).tobytes() for a,t in [(pos,'<f4'),(nor,'<f4'),(ids,'<u4')])
    out=subprocess.check_output([exe],input=pack)
    assert len(out)==count
    (here/'assets/occlusion.bin').write_bytes(out)
 print('Baked',count,'vertices')
if __name__=='__main__':bake()

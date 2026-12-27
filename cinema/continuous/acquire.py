"""Download only the credited, open-licence materials for the scene."""
from pathlib import Path
import json,subprocess,hashlib,concurrent.futures
here=Path(__file__).resolve().parent
def get(url,path):
    subprocess.run(['curl','-fLsS','--retry','2','-A','NightRelay/1.0','--max-time','90',url,'-o',str(path)],check=True)
def acquire(task):
    name,parts=task
    data=here/'sources'/f'{name}.json'
    if not data.is_file(): get('https://api.polyhaven.com/files/'+name,data)
    files=json.loads(data.read_text())
    for kind,res,ext in parts:
        rec=files[kind][res][ext] if res else files[kind]
        path=here/'assets'/rec['url'].split('/')[-1]
        if not path.is_file(): get(rec['url'],path)
        assert hashlib.md5(path.read_bytes()).hexdigest()==rec['md5'],path
        print(path.name,rec['size'],flush=True)
def main():
    tasks=[('shanghai_bund',[('tonemapped','',''),('hdri','2k','hdr')]),('modern_buildings_night',[('tonemapped','',''),('hdri','1k','hdr')]),('metro_noord',[('hdri','1k','hdr')])]
    for name in ['asphalt_02','concrete_wall_009','garage_floor','concrete_slab_wall_02']:
        tasks.append((name,[(k,'2k' if name=='asphalt_02' else '1k','jpg') for k in ['Diffuse','nor_gl','Rough']]))
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for _ in pool.map(acquire,tasks):pass
    m4=here/'assets/m4.glb'
    if not m4.exists():get('https://raw.githubusercontent.com/lukaizj/car-mod-saas/main/public/models/bmw-m4.glb',m4)
    assert hashlib.sha256(m4.read_bytes()).hexdigest()=='913ac951ba2645777c91393b86aed2def2433a807e57e626b203908aa474b8fb'
if __name__=='__main__': main()

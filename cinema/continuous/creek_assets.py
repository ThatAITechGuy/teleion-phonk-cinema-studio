from acquire import *
def get_model(name,res='2k'):
    data=here/'sources'/f'{name}.json'
    if not data.exists():get('https://api.polyhaven.com/files/'+name,data)
    f=json.loads(data.read_text())['gltf'][res]['gltf']
    for file,rec in [(f['url'].split('/')[-1],f),*f['include'].items()]:
        out=here/'assets'/name/file
        out.parent.mkdir(parents=True,exist_ok=True)
        if not out.exists():get(rec['url'],out)
        assert hashlib.md5(out.read_bytes()).hexdigest()==rec['md5']
    print(name,res,'verified',flush=True)
def do(job):
    if job[0]=='gltf':get_model(*job[1:])
    else:acquire(job)
jobs=[('gltf','rock_moss_set_01','4k'),('gltf','rock_moss_set_02','4k'),('gltf','fern_02','2k'),('gltf','grass_medium_01','1k'),('gltf','pine_roots','1k'),('mossy_forest',[('hdri','2k','hdr')]),('monbachtal_riverbank',[('hdri','1k','hdr')])]
jobs.extend([('fern_02',[('Alpha','2k','jpg')]),('grass_medium_01',[('Alpha','1k','jpg')]),('gltf','dead_tree_trunk','1k'),('bark_willow',[('Diffuse','1k','jpg'),('nor_gl','1k','jpg')])])
for n in ['dry_river_pebbles','ganges_river_pebbles','forest_ground_04','mossy_rock']:
    jobs.append((n,[(k,'2k' if n in ['dry_river_pebbles','forest_ground_04'] else '1k','jpg') for k in ['Diffuse','nor_gl','Rough','Displacement']]))
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for _ in pool.map(do,jobs):pass

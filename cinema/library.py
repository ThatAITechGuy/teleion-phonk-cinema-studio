"""Package the user's own Motion Lab geometry, caption cues and original mixes."""
import json, re, shutil
from pathlib import Path
root=Path(__file__).resolve().parent
lab=root.parent.parent/'motion-lab-2026-11-08-studio'
town=json.loads((lab/'scenes/godot_tram/world.json').read_text())
route=json.loads((lab/'research/godot-route.json').read_text())
assert route['after']==[2,1,0,7,6,5,4]
(root/'town.js').write_text('export const town='+json.dumps(town['boxes'],separators=(',',':'))+'\nexport const route='+json.dumps(route['points'])+'\n')
def seconds(s):
 h,m,t=s.replace(',','.').split(':')
 return float(t)+60*int(m)+3600*int(h)
for tag,wav,sub,name in [('last_tram','godot_tram','godot-tram-cpu-90s','The Last Tram'),('night_collector','cinema_observatory','cinema_observatory','The Night Collector')]:
    shutil.copyfile(lab/'audio'/(wav+'.wav'),root/'music'/(tag+'.wav'))
    text=(lab/'films'/(sub+'.srt')).read_text()
    cues=[]
    for row in re.split(r'\n\s*\n',text.strip()):
        ix,times,words=row.split('\n',2)
        start,end=map(seconds,times.split(' --> '))
        cues.append([start,end,words.replace('\n',' ')])
    g=dict(preset=tag,name=name,fps=30,duration_s=90,num_frames=2700,subs=cues)
    (root/'music'/(tag+'.json')).write_text(json.dumps(g))
    print(tag,len(cues))

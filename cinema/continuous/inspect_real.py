"""Extract visual measurements from short decoded, silent reference samples.
These clips and the review frames are deliberately outside the rendered edit."""
from compare import *
d=Path('/tmp/relay-baselines')
facts={}
for name in ['traffic4','storm4','falls4','potomac8']:
 path=d/(name+'.webm')
 if not path.is_file(): continue
 spec=json.loads(subprocess.check_output(['ffprobe','-v','quiet','-show_entries','stream=width,height,r_frame_rate','-of','json',str(path)]))['streams'][0]
 proc=subprocess.run(['ffmpeg','-nostdin','-threads','1','-v','quiet','-i',str(path),'-an','-frames:v','12','-vf','scale=256:144:flags=area','-pix_fmt','rgb24','-threads','1','-f','rawvideo','-'],stdout=subprocess.PIPE)
 data=np.frombuffer(proc.stdout,'u1').reshape(-1,144,256,3)
 if len(data)<2:continue
 facts[name]=dict(stream=spec,frames=len(data),stats=measure(data),source=(d/(name+'.link')).read_text())
 print(name,spec,len(data),facts[name]['stats'],flush=True)
 subprocess.run(['ffmpeg','-nostdin','-threads','1','-v','quiet','-y','-i',str(path),'-an','-frames:v','1','-vf','scale=600:338:flags=lanczos','-q:v','2','-threads','1',d/(name+'.jpg')],check=True)
 Path('sources/reference_video.json').write_text(json.dumps(facts,indent=2))

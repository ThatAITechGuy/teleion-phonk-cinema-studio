from playlist import *
for tag in ['vector','vespera','lowbeam']:
 print('Recording',tag,flush=True)
 if tag=='lowbeam':
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',C/'road-acoustics.m4a']))['streams'][0]
    assert float(info['duration'])>=3599.97
 if not (C/(tag+'.m4a')).is_file():audio(tag)
 if (C/(tag+'.mp4')).is_file():edit(tag)
 print('Audio complete',tag,flush=True)

"""Check the seven distributed edits and the offline screening page."""
import json, subprocess, wave
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
import numpy as np
import tracks
ROOT=Path(__file__).resolve().parent
films=[('renders/signal.mp4',1920,1080,9000,30),('renders/the-last-tram.mp4',1920,1080,2700,30),('renders/the-night-collector.mp4',1920,1080,2700,30),('renders/afterlight.mp4',1920,1080,9000,30),('renders/night-relay.mp4',1920,1080,1350,30),('renders/midnight-drift-portrait.mp4',1080,1920,480,30),('blender/Underpass.mp4',816,348,122,24)]
for path,w,h,n,fps in films:
    stats=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',ROOT/path]))
    video,audio=stats['streams']
    assert (video['codec_name'],video['width'],video['height'],int(video['nb_frames']),video['r_frame_rate'])==('h264',w,h,n,f'{fps}/1')
    assert audio['codec_name']=='aac' and abs(float(audio['duration'])-n/fps)<1/fps
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',ROOT/path,'-f','null','-'],check=True)
    print(path, 'OK')
grid=json.loads((ROOT/'music/relay.json').read_text())
assert len(grid['frames'])==1350 and grid['drop_times_s']==[5,11.6667,16.6667,23.3333,33.3333,40]
with wave.open(str(ROOT/'music/relay.wav'),'rb') as w:
    assert w.getnframes()==45*w.getframerate()
    data=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
    assert 0.4<np.max(np.abs(data))/32768<.98
    assert len(tracks.analyse(data,144)['frames'])==1350
for still in (ROOT/'renders').glob('still-*.png'):
    with Image.open(still) as im:
        assert im.size==(3840,2160)
        assert np.std(np.array(im.resize((80,45))))>10
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    page=b.new_page()
    page.goto((ROOT/'Screening.html').as_uri())
    page.evaluate("document.querySelector('video').muted=true")
    for i,(_,w,*_) in enumerate(films):
        page.locator('nav button').nth(i).click()
        page.wait_for_function('w=>{let v=document.querySelector("video");return v.videoWidth===w && v.currentTime>0}',arg=w)
    page.locator('button[data-second="30"]').click()
    page.wait_for_function('document.querySelector("video").currentTime>=30 && document.querySelector("video").readyState>=2')
    page.locator('nav button').nth(3).click()
    page.locator('button[data-time="250"]').click()
    page.wait_for_function('document.querySelector("video").currentTime>=250 && document.querySelector("video").readyState>=2')
    for i in (1,2):
        page.locator('nav button').nth(i).click()
        page.locator('#compare').click()
        page.locator('video').first.evaluate('(v)=>v.currentTime=43')
        page.wait_for_function('()=>{const [a,b]=document.querySelectorAll("video");return a.currentTime>=43 && b.readyState>=2 && !b.paused && Math.abs(a.currentTime-b.currentTime)<.17}')
    page.locator('nav button').first.click()
    page.locator('[data-signal="180"]').click()
    page.wait_for_function('document.querySelector("video").currentTime>=180 && document.querySelector("video").readyState>=2')
    b.close()
print('Score, 4K frames and local player OK')

from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
def check(video,page):
 page.goto('about:blank')
 page.goto(video.resolve().as_uri())
 page.wait_for_selector('video')
 page.locator('video').evaluate('v=>{v.muted=true;v.pause()}')
 page.wait_for_function('document.querySelector("video").readyState>=1')
 print(video.name,page.locator('video').evaluate('v=>[v.duration,v.videoWidth,v.videoHeight,v.error?.message]'),flush=True)
 for x in [0,7.76,60,99,1799.7,3000,3599]:
  page.locator('video').evaluate('(v,x)=>{v.currentTime=x;v.play()}',x)
  page.wait_for_function('x=>{let v=document.querySelector("video");return v.currentTime>x+.38&&!v.seeking&&v.readyState>=2}',arg=x,timeout=12000)
  page.locator('video').evaluate('v=>v.pause()')
 if page.locator('video').evaluate('v=>v.error!==null'):raise ValueError('Player error')
 print('Playback and seeks OK',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  b=pw.chromium.launch(channel='chrome')
  pg=b.new_page()
  for f in sys.argv[1:]:check(Path(f),pg)
  b.close()

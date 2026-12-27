"""Direct WebGL to VideoToolbox via Chrome's WebCodecs API. No JPEG stage."""
import argparse
import json
from pathlib import Path
import subprocess
import threading
import time
from http.server import ThreadingHTTPServer

from playwright.sync_api import sync_playwright
from studio import Handler, OUT, EXPORT_TRACKS, MEDIA

FPS = 30
GOP = 60

# Annexe B access units are drained in presentation order. Retrying a segment
# starts at an IDR frame, so the muxer never receives an incomplete sequence.
ENCODER = r"""
async ({track, bitrate, fx}) => {
  const config = {
    codec: 'avc1.64002a', width:1920, height:1080, bitrate, framerate:30,
    hardwareAcceleration:'prefer-hardware', latencyMode:'realtime',
    avc:{format:'annexb'}
  }
  if (!window.VideoEncoder || !(await VideoEncoder.isConfigSupported(config)).supported)
    throw Error("Hardware H.264 encoding is unavailable in this Chrome session.")
  const duration = await window.setup(1920,1080,track,{look:'story',fx})
  const canvas = document.querySelector('canvas')
  const stamp = i => Math.round(i*1e6/30)
  let encoder, failure, units
  function begin() {
    failure=null
    encoder = new VideoEncoder({
      error:e=>{failure=e},
      output:chunk=>{
        const bytes = new Uint8Array(chunk.byteLength)
        chunk.copyTo(bytes)
        units.push({pts:chunk.timestamp, intra:chunk.type==='key', bytes})
      }
    })
    encoder.configure(config)
  }
  begin()
  window.segment = async ([start,end]) => {
    for (const depth of [7,2,1]){
      units=[]
      for(let i=start;i<end;i++){
        if(failure)throw failure
        window.frame(i/30,'raw')
        const frame = new VideoFrame(canvas, {
          timestamp:stamp(i),duration:stamp(i+1)-stamp(i),alpha:'discard'
        })
        try {encoder.encode(frame,{keyFrame:i===start})}
        finally {frame.close()}
        if(depth===1)await encoder.flush()
        else if(encoder.encodeQueueSize>=depth){
          await new Promise(resolve=>{
            const ready=()=>{encoder.removeEventListener('dequeue',ready);resolve()}
            encoder.addEventListener('dequeue',ready,{once:true})
            setTimeout(ready,80)
          })
        }
      }
      await encoder.flush()
      if(failure)throw failure
      if(units.length===end-start && units[0].intra &&
           units.every((u,i)=>u.pts===stamp(start+i))){
        const res=await fetch('/annexb',{
          method:'POST',headers:{'X-Start':String(start),'X-End':String(end)},
          body:new Blob(units.map(u=>u.bytes),{type:'application/octet-stream'})
        })
        if(!res.ok) throw Error("Mux failed, status "+res.status)
        return depth
      }
      encoder.close()
      begin()
    }
    throw Error("Codec dropped or reordered frames at "+start)
  }
  window.closeEncoder=()=>encoder.close()
  return duration
}
"""


class MuxHandler(Handler):
    def do_POST(self):
        if self.path!='/annexb' or self.headers.get('Origin')!=self.server.url:
            return self.send_error(403)
        start=int(self.headers['X-Start'])
        end=int(self.headers['X-End'])
        length=int(self.headers['Content-Length'])
        if start!=self.server.next_frame or not 0<end-start<=GOP or not 0<length<32*1024**2:
            return self.send_error(400)
        data=self.rfile.read(length)
        if len(data)!=length or not data.startswith((b'\x00\x00\x01',b'\x00\x00\x00\x01')):
            return self.send_error(422)
        self.server.sink.write(data)
        self.server.next_frame=end
        self.send(b'{}')


def verify(path, frames):
    probe=json.loads(subprocess.check_output([
        'ffprobe','-v','error','-of','json','-show_streams',str(path)]))
    video,audio=probe['streams'][:2]
    if video['codec_name']!='h264' or audio['codec_name']!='aac' or (
        int(video.get('nb_frames',-1))!=frames or video['r_frame_rate']!='30/1'
        or (video['width'],video['height'])!=(1920,1080)
        or abs(float(video['duration'])-frames/FPS)>.001
        or abs(float(audio['duration'])-frames/FPS)>1/FPS):
        raise ValueError(f'Unexpected streams for {frames} frames: {probe}')
    print('Verified',video['nb_frames'],'frames, video',video['duration'],'audio',audio['duration'],flush=True)


def encode(server,args):
    target=OUT/(args.name+'.mp4')
    temporary=target.with_suffix('.partial.mp4')
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='chrome',args=['--enable-gpu','--disable-background-timer-throttling'])
        page=browser.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        def report(msg):
            if msg.type=='error' and 'favicon' not in msg.location.get('url',''):
                errors.append(msg.text)
        page.on('console',report)
        page.goto(server.url+'/stage.html')
        duration=page.evaluate(ENCODER,dict(track=args.track,bitrate=round(args.mbps*1e6),fx=args.fx))
        frames=round(min(duration,args.limit)*FPS)
        if frames<1: raise ValueError('Choose at least one frame')
        cmd=['ffmpeg','-v','error','-y','-r',str(FPS),'-f','h264','-i','pipe:0',
             '-i',str(MEDIA[args.track+'.wav']),'-t',str(frames/FPS),'-c:v','copy',
             '-c:a','aac','-b:a','256k','-movflags','+faststart',str(temporary)]
        start=time.monotonic()
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            server.sink=proc.stdin
            server.next_frame=0
            for first in range(0,frames,GOP):
                end=min(first+GOP,frames)
                depth=page.evaluate('span=>window.segment(span)',[first,end])
                if errors or server.next_frame!=end:
                    raise RuntimeError(f'Failed at {first}: {errors}')
                elapsed=time.monotonic()-start
                print(f'{end}/{frames} · {elapsed:.1f}s · {end/elapsed:.2f} fps · queue {depth}',flush=True)
            page.evaluate('window.closeEncoder()')
        browser.close()
    if proc.returncode: raise RuntimeError('FFmpeg muxer failed')
    verify(temporary,frames)
    temporary.replace(target)
    print(target,flush=True)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--track',choices=EXPORT_TRACKS,default='afterlight')
    cli.add_argument('--name',default='afterlight')
    cli.add_argument('--limit',type=float,default=float('inf'),help='Limit output to N seconds')
    cli.add_argument('--mbps',type=float,default=18)
    cli.add_argument('--fx',type=float,default=1)
    args=cli.parse_args()
    if args.name.endswith('.mp4'): args.name=args.name[:-4]
    if not args.name or Path(args.name).name!=args.name:
        cli.error('Use a file stem, relative to renders/')
    with ThreadingHTTPServer(('127.0.0.1',0),MuxHandler) as server:
        server.url=f'http://127.0.0.1:{server.server_port}'
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try: encode(server,args)
        finally: server.shutdown()


if __name__=='__main__': main()

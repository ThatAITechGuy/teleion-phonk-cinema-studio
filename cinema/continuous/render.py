"""Hardware WebCodecs stage, lossless compressed-packet transfer to local FFmpeg.
Only run on 127.0.0.1. Encodes complete independently decodable camera blocks.
"""
from shoot import *
from collections import Counter
from datetime import datetime
import shutil
OUT=ROOT/'cache'
OUT.mkdir(exist_ok=True)
class Movie(Handle):
    def do_POST(self):
        if self.path!='/packet' or self.headers.get('Origin')!=self.server.url:
            return self.send_error(403)
        length=int(self.headers.get('Content-Length','0'))
        start=int(self.headers['X-Start'])
        if start!=self.server.index or not 0<length<40000000:return self.send_error(400)
        data=self.rfile.read(length)
        if len(data)!=length or not data.startswith((b'\x00\x00\x00\x01',b'\x00\x00\x01')):return self.send_error(422)
        end=int(self.headers['X-End'])
        tmp=self.server.folder/f'{start}.part'
        tmp.write_bytes(data)
        tmp.replace(self.server.folder/f'{start}-{end}.nal')
        self.server.index=end
        self.send_response(204);self.end_headers()
script="""async options=>{
  const {codec,w,h,rate,fps,startAt}=options
  const canvas=document.querySelector('canvas')
  const def={
    codec,width:w,height:h,framerate:fps,bitrate:rate,latencyMode:'realtime',
    hardwareAcceleration:'prefer-hardware',
    ...(codec.startsWith('hvc')?{hevc:{format:'annexb'}}:{avc:{format:'annexb'}})
  }
  if(!(await VideoEncoder.isConfigSupported(def)).supported)throw Error('Codec unavailable')
  let encoder,frames,fail
  function create(){
    encoder=new VideoEncoder({error:e=>{fail=String(e)},output:chunk=>{
      const buf=new Uint8Array(chunk.byteLength)
      chunk.copyTo(buf)
      frames.push({buf,k:chunk.type==='key',pts:chunk.timestamp})
    }})
    encoder.configure(def)
  }
  create()
  const gl=canvas.getContext('webgl2'),fence=new Uint8Array(4)
  const pts=i=>Math.round(i*1e6/fps)
  window.encodeBlock=async ([start,end])=>{
    for(let backlog of [2,1]){
      frames=[]
      for(let i=start;i<end;i++){
        if(fail)throw Error(fail)
        window.frame(startAt+i/fps)
        if(gl.isContextLost())throw Error('Graphics context lost')
        if(i%2===1)gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,fence)
        const vf=new VideoFrame(canvas,{timestamp:pts(i),duration:pts(i+1)-pts(i),alpha:'discard'})
        encoder.encode(vf,{keyFrame:i===start});vf.close()
        if(backlog===1)await encoder.flush()
        else if(encoder.encodeQueueSize>=backlog)await new Promise(resolve=>{
            const drain=()=>{encoder.removeEventListener('dequeue',drain);resolve()}
            encoder.addEventListener('dequeue',drain,{once:true})
            setTimeout(drain,60)
        })
      }
      await encoder.flush()
      if(fail)throw Error(fail)
      if(frames.length===end-start && frames[0].k && frames.every((x,i)=>x.pts===pts(start+i))){
        const res=await fetch('/packet',{method:'POST',headers:{'X-Start':String(start),'X-End':String(end)},
            body:new Blob(frames.map(f=>f.buf),{type:'application/octet-stream'})})
        if(!res.ok)throw Error('Bad packet '+res.status)
        return frames.length
      }
      encoder.close();create()
    }
    throw Error('VideoEncoder dropped or reordered frames at '+start)
  }
  window.finishMovie=()=>encoder.close()
}"""
def export(name,cfg,seconds,mbps,code='hevc',start=0,gop=2):
    opts={'mode':'film','w':1920,'h':816,'fps':24,'samples':6,**cfg}
    w,h,fps=opts['w'],opts['h'],opts['fps']
    codec=('hvc1.1.6.L153.B0' if w*h>2100000 else 'hvc1.1.6.L120.90') if code=='hevc' else ('avc1.640034' if w*h>2100000 else 'avc1.64002a')
    video=OUT/(name+'.mp4')
    temp=OUT/(name+'.part.mp4')
    if shutil.disk_usage(ROOT).free < max(550,350+mbps*seconds/8)*1e6:raise RuntimeError('Insufficient temporary disk headroom')
    n=round(seconds*fps)
    folder=OUT/(name+'-gop')
    folder.mkdir(exist_ok=True)
    group=round(gop*fps)
    chunks=[(i,min(i+group,n),folder/f'{i}-{min(i+group,n)}.nal') for i in range(0,n,group)]
    if any(f.exists() for _,_,f in chunks):print('Reusing',sum(f.exists() for _,_,f in chunks),'completed GOPs',flush=True)
    with stage(opts,Movie) as (pg,web,errors):
        pg.evaluate(script,dict(w=w,h=h,rate=round(mbps*1000000),codec=codec,fps=fps,startAt=start))
        cmd=['ffmpeg','-nostdin','-v','error','-y','-r',str(fps),'-f',code,'-i','pipe:0','-an','-c:v','copy','-tag:v','hvc1' if code=='hevc' else 'avc1',str(temp)]
        t=time.monotonic()
        web.folder=folder
        for i,end,path in chunks:
            if path.exists():continue
            web.index=i
            pg.evaluate('x=>window.encodeBlock(x)',[i,end])
            if errors or web.index!=end:raise RuntimeError(str(errors))
            dt=time.monotonic()-t
            print(f'{name} {end}/{n} {end/dt:.1f}fps {dt:.1f}s',flush=True)
        pg.evaluate('finishMovie()')
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for _,_,path in chunks:
            proc.stdin.write(path.read_bytes())
    if proc.returncode:raise RuntimeError('Video export failed')
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',temp]))['streams'][0]
    assert int(info['nb_frames'])==n and abs(float(info['duration'])-seconds)<.1 and info['has_b_frames']==0,info
    temp.replace(video)
    for _,_,path in chunks:path.unlink()
    for path in folder.glob('*.part'):path.unlink()
    folder.rmdir()
    (OUT/(name+'.json')).write_text(json.dumps(dict(shot=opts,start=start,seconds=seconds,codec=codec,frames=n,width=w,height=h,rate=mbps,meta=info),indent=2))
    print(video,video.stat().st_size,'bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('name');p.add_argument('duration',type=float)
    p.add_argument('--opts',default='{}');p.add_argument('--rate',type=float,default=8)
    p.add_argument('--start',type=float,default=0);p.add_argument('--gop',type=float,default=2)
    p.add_argument('--avc',action='store_true')
    a=p.parse_args()
    export(a.name,json.loads(a.opts),a.duration,a.rate,'h264' if a.avc else 'hevc',a.start,a.gop)

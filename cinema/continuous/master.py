"""Random-access hour edit. Store each compressed GOP once and reference it from
the ISO BMFF sample tables in *presentation* order. Video source must have no
B-frames. The audio track is an independent continuous AAC master. Use FFmpeg
stream copy to flatten for services that require ascending byte offsets.
"""
from pathlib import Path
from struct import pack,unpack_from
import sys,json,os,subprocess,shutil,mmap,math,time
from array import array
D=Path(__file__).resolve().parent
OUT=D/'releases'
C=D/'cache'
def u32(n):return pack('>I',n)
def get(buf,i):return unpack_from('>I',buf,i)[0]
def tab(lst):
 a=array('I',lst)
 if sys.byteorder=='little':a.byteswap()
 return a.tobytes()
def atom(typ,data):return u32(8+len(data))+typ.encode('latin1')+data
def parse(data,start=0):
 pos=start
 while pos<len(data):
    size=get(data,pos)
    if size<8:raise ValueError((data[pos:pos+8],pos))
    yield data[pos+4:pos+8].decode('latin1'),data[pos+8:pos+size]
    pos+=size
 if pos!=len(data):raise ValueError(pos)
def tree(data):return dict(parse(data))
def rewrite(data,repl,drop=()):
 return b''.join(atom(k,repl.get(k,v)) for k,v in parse(data) if k not in drop)
def put(data,off,x):return data[:off]+u32(x)+data[off+4:]
def read(f):
 # Keep compressed frames on disk. Only small metadata boxes enter memory.
 chunks={}
 with f.open('rb') as s:
    while True:
        hdr=s.read(8)
        if not hdr:break
        size,key=unpack_from('>I4s',hdr)
        assert size>=8
        if key==b'mdat':
            chunks['mdat']=(s.tell(),size-8)
            s.seek(size-8,1)
        elif key in [b'moov',b'ftyp']:chunks[key.decode()]=s.read(size-8)
        else:s.seek(size-8,1)
 return chunks
def table_info(data):
 tr=tree(data['moov'])['trak']
 tk=tree(tr)
 media=tree(tk['mdia'])
 minf=tree(media['minf'])
 st=tree(minf['stbl'])
 assert 'co64' not in st and 'ctts' not in st
 assert not any(b[0] for b in [tk['tkhd'],media['mdhd']])
 return tr,tk,media,minf,st
def audio_track(a,start,duration):
 tr,tk,media,minf,st=table_info(a)
 table=st['stco']
 n=get(table,4)
 offsets=tab(get(table,8+i*4)+start-a['mdat'][0] for i in range(n))
 stbl=rewrite(minf['stbl'],{'stco':table[:8]+offsets})
 mdia=rewrite(tk['mdia'],{'minf':rewrite(media['minf'],{'stbl':stbl})})
 tkhd=put(put(tk['tkhd'],12,2),20,duration)
 scale=get(tree(a['moov'])['mvhd'],12)
 assert abs(get(tk['tkhd'],20)*1000/scale-duration)<=50
 patch={'tkhd':tkhd,'mdia':mdia}
 if 'edts' in tk:
    edits=tree(tk['edts'])['elst']
    assert edits[0]==0 and get(edits,4)==1
    patch['edts']=atom('elst',put(edits,8,duration))
 return rewrite(tr,patch)
def video_track(v,start,sequence,fps,duration):
 tr,tk,media,minf,st=table_info(v)
 n=get(st['stsz'],8)
 assert get(st['stsz'],4)==0 and get(st['stts'],4)==1
 sizes=list(unpack_from('>'+str(n)+'I',st['stsz'],12))
 assert sum(sizes)==v['mdat'][1]
 assert get(st['stco'],8)==v['mdat'][0]
 old=unpack_from('>'+str(get(st['stco'],4))+'I',st['stco'],8)
 assert all(a<b for a,b in zip(old,old[1:]))
 offsets=[start]
 for size in sizes:offsets.append(offsets[-1]+size)
 keyframes=set(unpack_from('>'+str(get(st['stss'],4))+'I',st['stss'],8)) if 'stss' in st else set(range(1,n+1))
 indices=[];sync=[];chunks=[];chunk_desc=[]
 for a,b in sequence:
    assert 0<=a<b<=n and a+1 in keyframes,('expected sync sample',a,b,n)
    chunks.append(offsets[a])
    if not chunk_desc or chunk_desc[-1][1]!=b-a:chunk_desc.append((len(chunks),b-a,1))
    for i in range(a,b):
        indices.append(i)
        if i+1 in keyframes:sync.append(len(indices))
 count=len(indices)
 assert abs(count/fps-duration/1000)<.001
 clk=get(media['mdhd'],12);delta=get(st['stts'],12)
 assert clk==delta*fps
 assert delta*count<2**32
 stbl=b''.join([atom('stsd',st['stsd']),atom('stts',tab([0,1,count,delta])),
  atom('stss',tab([0,len(sync),*sync])),atom('stsc',tab([0,len(chunk_desc)]+[x for row in chunk_desc for x in row])),
  atom('stsz',tab([0,0,count])+tab(sizes[i] for i in indices)),atom('stco',tab([0,len(chunks),*chunks]))])
 mdia=rewrite(tk['mdia'],{'mdhd':put(media['mdhd'],16,delta*count),'minf':rewrite(media['minf'],{'stbl':stbl})})
 return rewrite(tr,{'tkhd':put(tk['tkhd'],20,duration),'mdia':mdia},drop=['edts'])
def meta(title,note):
 def tag(name,s):return atom(name,atom('data',tab([1,0])+s.encode('utf-8')))
 handler=atom('hdlr',tab([0,0])+b'mdirappl'+tab([0,0])+b'\0')
 tags=atom('ilst',tag('©nam',title)+tag('©cmt',note)+tag('©ART','Night Relay'))
 return atom('udta',atom('meta',u32(0)+handler+tags))
def build(video,audio,path,seq,title,credit='Night Relay',fps=24):
 v=read(video);a=read(audio)
 dur=round(sum(b-a for a,b in seq)*1000/fps)
 mv=tree(v['moov'])['mvhd']
 assert not mv[0]
 mv=put(mv,12,1000)
 mv=put(put(mv,16,dur),len(mv)-4,3)
 ftyp=atom('ftyp',v['ftyp'])
 def moov(start):
    trakA=audio_track(a,start+v['mdat'][1],dur)
    trakV=video_track(v,start,seq,fps,dur)
    return atom('moov',atom('mvhd',mv)+atom('trak',trakV)+atom('trak',trakA)+meta(title,credit))
 head=ftyp+moov(len(ftyp)+len(moov(0))+8)
 size=8+v['mdat'][1]+a['mdat'][1]
 tmp=path.with_suffix('.mux.mp4')
 if shutil.disk_usage(D).free < size+350000000:raise RuntimeError('Need more output space')
 with tmp.open('wb') as out:
    out.write(head+u32(size)+b'mdat')
    for source,atomlist in [(video,v),(audio,a)]:
       pos,nbytes=atomlist['mdat']
       with source.open('rb') as s:
          s.seek(pos)
          while nbytes:
             buf=s.read(min(1024*1024,nbytes))
             assert buf
             out.write(buf);nbytes-=len(buf)
 info=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(tmp)]))['streams']
 assert len(info)==2 and all(abs(float(s['duration'])-dur/1000)<.06 for s in info)
 tmp.replace(path)
 print(path.name,[(s['codec_name'],s['duration'],s['nb_frames']) for s in info],path.stat().st_size)
def tests():
 f=C/'tone.m4a'
 subprocess.run(['ffmpeg','-y','-nostdin','-v','error','-stream_loop','-1','-i','audio/.state/brook.wav','-t','3600','-c:a','aac','-b:a','80k','-ar','48000',f],check=True)
 build(C/'testhero.mp4',f,C/'check3600.mp4',[(0,192)]*450,'Technical playback test')
if __name__=='__main__':tests()

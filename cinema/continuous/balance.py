"""Rebuild just the AAC track in a compact edition, preserving all camera samples."""
from master import *
def replace_audio(tag,title,credit,linkname):
    path=OUT/(tag+'.mp4')
    dst=D/'cache'/(tag+'-level.mp4')
    other=C/(tag+'.m4a')
    old=read(path)
    audio=read(other)
    mv=tree(old['moov'])['mvhd']
    tracks=[chunk for name,chunk in parse(old['moov']) if name=='trak']
    tr=tracks[0];tk=tree(tr);md=tree(tk['mdia']);mi=tree(md['minf']);st=tree(mi['stbl'])
    mdat=old['mdat'][0]
    videoBytes=get(tree(tree(tree(tree(tracks[1])['mdia'])['minf'])['stbl'])['stco'],8)-mdat
    assert 0<videoBytes<old['mdat'][1]
    co=st['stco'];n=get(co,4)
    ftyp=atom('ftyp',old['ftyp'])
    def headers(start):
        offset=co[:8]+tab([get(co,8+i*4)-mdat+start for i in range(n)])
        new=rewrite(tr,{'mdia':rewrite(tk['mdia'],{'minf':rewrite(md['minf'],{'stbl':rewrite(mi['stbl'],{'stco':offset})})})})
        return ftyp+atom('moov',atom('mvhd',mv)+atom('trak',new)+atom('trak',audio_track(audio,start+videoBytes,3600000))+meta(title,credit))
    head=headers(len(headers(0))+8)
    with dst.open('wb') as fp:
        fp.write(head+u32(videoBytes+audio['mdat'][1]+8)+b'mdat')
        for name,addr,length in [(path,mdat,videoBytes),(other,*audio['mdat'])]:
            with name.open('rb') as src:
                src.seek(addr)
                while length:
                    chunk=src.read(min(length,1<<20));assert chunk
                    fp.write(chunk);length-=len(chunk)
    log=D/'measurements'/(tag+'.log')
    with log.open('w') as f:
        subprocess.run(['/tmp/relay-verify',dst],stdout=f,check=True)
        subprocess.run([sys.executable,str(D/'check_player.py'),dst],stdout=f,check=True)
    home=Path.home()/'Movies'/'Night Relay'/'Hour Editions'
    link=home/(linkname+' — 1 hour.mp4')
    assert os.path.samefile(path,link)
    alt=home/('.'+linkname+'.updated.mp4')
    alt.hardlink_to(dst);dst.replace(path);alt.replace(link)
    other.unlink()
    js=D/'measurements'/(tag+'-timeline.json')
    data=json.loads(js.read_text());data['size']=path.stat().st_size;js.write_text(json.dumps(data,indent=2))
    print('Audio updated',link)
if __name__=='__main__':replace_audio('brook','Fernwater','Original stereo creek ambience, D2Q9 shallow flow, 6 recurring views with stone scans from Poly Haven.','Fernwater')

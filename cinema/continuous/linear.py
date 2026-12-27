"""Combine sequential, separately encoded shots without a second full disk copy."""
from master import *
def join_parts(parts,audio,name,about,dest):
    a=read(audio);v=read(parts[0])
    sizes=[];keys=[];chunkpos=[];sc=[];total=0
    length=0
    for j,file in enumerate(parts):
        source=read(file)
        _,_,md,_,st=table_info(source)
        count=get(st['stsz'],8)
        assert get(st['stsz'],4)==0 and get(st['stts'],4)==1 and get(md['mdhd'],12)==get(st['stts'],12)*24
        sz=unpack_from('>'+str(count)+'I',st['stsz'],12)
        assert sum(sz)==source['mdat'][1]
        sk=unpack_from('>'+str(get(st['stss'],4))+'I',st['stss'],8)
        keys.extend([total+i for i in sk]);sizes.extend(sz)
        chunkpos.append(length);length+=sum(sz)
        if not sc or sc[-1][1]!=count:sc.append((j+1,count,1))
        total+=count
    assert total==86400 and length+a['mdat'][1]<4200000000
    ftyp=atom('ftyp',v['ftyp'])
    mv=tree(v['moov'])['mvhd']
    mv=put(put(put(mv,12,1000),16,3600000),len(mv)-4,3)
    tr,tk,media,minf,st=table_info(v)
    def make(start):
        stbl=b''.join([atom('stsd',st['stsd']),atom('stts',tab([0,1,total,get(st['stts'],12)])),
            atom('stss',tab([0,len(keys)]+keys)),atom('stsc',tab([0,len(sc)]+[i for r in sc for i in r])),
            atom('stsz',tab([0,0,total]+sizes)),atom('stco',tab([0,len(parts)]+[start+x for x in chunkpos]))])
        mdia=rewrite(tk['mdia'],{'mdhd':put(media['mdhd'],16,get(media['mdhd'],12)*3600),'minf':rewrite(media['minf'],{'stbl':stbl})})
        video=rewrite(tr,{'tkhd':put(tk['tkhd'],20,3600000),'mdia':mdia},drop=['edts'])
        return ftyp+atom('moov',atom('mvhd',mv)+atom('trak',video)+atom('trak',audio_track(a,start+length,3600000))+meta(name,about))
    head=make(8+len(make(0)))
    with dest.open('wb') as out:
        out.write(head+u32(length+a['mdat'][1]+8)+b'mdat')
        for file in [*parts,audio]:
            start,nbytes=read(file)['mdat']
            saving=file!=audio and shutil.disk_usage(file).free < 3400000000
            with file.open('rb') as src:
                src.seek(start)
                while nbytes:
                    block=src.read(min(1<<20,nbytes))
                    assert block
                    out.write(block);nbytes-=len(block)
            out.flush()
            if saving:
                os.fsync(out.fileno())
                file.unlink()

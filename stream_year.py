"""Stream the 2021 bulk file in local order while range downloads finish.
This fast path only supports deflate with embedded lengths, no data descriptors.
No merge until the full central directory matches every filename, length and CRC.
"""
from stage import *
import time,struct,hashlib
STEP=48*1024**2
def blocks(path):
    offset=0
    while True:
        part=path.with_suffix('.part'+str(offset))
        for _ in range(300):
            if path.exists():
                with path.open('rb') as f:
                    f.seek(offset)
                    while True:
                        b=f.read(STEP)
                        if not b:return
                        yield b
            try:
                if part.stat().st_size==STEP:
                    yield part.read_bytes()
                    offset+=STEP
                    break
            except FileNotFoundError:pass
            time.sleep(2)
        else:raise TimeoutError(part)
def unpack(path):
    buf=b''
    for block in blocks(path):
        buf+=block
        start=0
        while len(buf)-start>=30:
            header=struct.unpack_from('<IHHHHHIIIHH',buf,start)
            magic,_,flags,method,_,_,crc,n,size,namelen,extra=header
            if magic==0x02014b50:return
            if magic!=0x04034b50 or method not in (0,8) or flags&9:raise ValueError((header,start))
            data=start+30+namelen+extra
            if data+n>len(buf):break
            name=buf[start+30:start+30+namelen].decode()
            raw=buf[data:data+n]
            if method:raw=zlib.decompress(raw,-15)
            if zlib.crc32(raw)!=crc or len(raw)!=size: raise ValueError(name)
            yield name,raw,crc
            start=data+n
        buf=buf[start:]
    raise ValueError('premature EOF')
def checksum(h,name,size,crc):
    h.update(name.encode()+b'\0'+struct.pack('<QI',size,crc))
if __name__=='__main__':
    path=DATA/'legacy/2021_TEOS_XML_01A.zip'
    dest=DATA/'stream2021.sqlite'
    main=connect()
    if main.execute('select 1 from imports where archive=?',(path.name,)).fetchone():sys.exit(0)
    db=connect(dest)
    digest=hashlib.sha256()
    with db:
        count=0
        for name,raw,crc in unpack(path):
            checksum(digest,name,len(raw),crc)
            if name.endswith('.xml'):
                filing(db,raw,path.name,name)
                count+=1
                if count%25000==0: print(count,'files',flush=True)
        while not path.exists():time.sleep(1)
        official=hashlib.sha256()
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():checksum(official,info.filename,info.file_size,info.CRC)
        if digest.digest()!=official.digest(): raise ValueError('central directory mismatch')
        tag_awards=tags.tag_awards
        tag_awards(db)
        db.execute('insert into imports(archive,files) values(?,?)',(path.name,count))
    db.close()
    merge(main,dest)

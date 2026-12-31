"""Parallel range requests for multi-GB IRS release bundles."""
from fetch import *
import shutil
def retrieve(url):
    dest=DATA/'legacy'/url.split('/')[-1]
    dest.parent.mkdir(exist_ok=True)
    if zipfile.is_zipfile(dest): return
    size=int(re.search(rb'(?i)content-length: (\d+)',curl(url,'-I'))[1])
    step=48*1024**2
    def piece(offset):
        path=dest.with_suffix('.part'+str(offset))
        end=min(size,offset+step)
        if path.exists() and path.stat().st_size==end-offset:return path
        for i in range(6):
            try:
                h=curl(url,'-r',f'{offset}-{end-1}','-o',str(path),'-D','-')
                if f'content-range: bytes {offset}-{end-1}/{size}' in h.decode().lower() and path.stat().st_size==end-offset:
                    print('received',offset,flush=True)
                    return path
                raise ValueError('invalid Content-Range')
            except subprocess.CalledProcessError:
                time.sleep(i+1)
        raise ValueError(offset)
    with cf.ThreadPoolExecutor(3) as pool:
        parts=list(pool.map(piece,range(0,size,step)))
    tmp=dest.with_suffix('.assembling')
    with tmp.open('wb') as out:
        for path in parts:
            with path.open('rb') as f:shutil.copyfileobj(f,out)
    if not zipfile.is_zipfile(tmp):raise ValueError('invalid ZIP')
    tmp.rename(dest)
    for p in parts:p.unlink()
if __name__=='__main__':
    for url in sources(sys.argv[1:]):retrieve(url)

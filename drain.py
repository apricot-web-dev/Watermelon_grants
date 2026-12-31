"""Process archives as the fetcher completes them. Optional target count and idle timeout."""
import time
from stage import *
if __name__=='__main__':
    db=connect()
    target=int(sys.argv[1])
    last=time.monotonic()
    legacy=len(sys.argv)>2
    year=sys.argv[2] if legacy else ''
    seen={r[0] for r in db.execute('select archive from imports') if (r[0].startswith((year,'download990xml_'+year)) if legacy else 'TEOS' in r[0] and r[0][:4]>='2022')}
    done=len(seen)
    jobs={}
    with cf.ProcessPoolExecutor(4) as pool:
        while done<target:
            for p in sorted((DATA/'legacy').glob('*'+year+'*.zip') if legacy else DATA.glob('*TEOS*.zip')):
                if p.name not in seen:
                    seen.add(p.name)
                    jobs[pool.submit(stage,p)]=p
            if jobs:
                finished,_=cf.wait(jobs,timeout=3,return_when=cf.FIRST_COMPLETED)
                for j in finished:
                    p=jobs.pop(j)
                    if j.exception(): print('FAILED',p,j.exception(),flush=True)
                    else:
                        merge(db,j.result())
                        done+=1
                    last=time.monotonic()
            elif len(seen)>=target or time.monotonic()-last>360: break
            else:time.sleep(3)
    print('Imported',done,'of',target)
    sys.exit(done<target)

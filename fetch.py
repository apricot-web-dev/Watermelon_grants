"""Download public bulk archives. Resume partial transfers using HTTP ranges."""
import concurrent.futures as cf
import re, sys, subprocess, zipfile, time
from pathlib import Path

DATA=Path('data')
DATA.mkdir(exist_ok=True)
IRS='https://www.irs.gov/charities-non-profits/form-990-series-downloads'
FED='https://www.grants.gov/xml-extract'
def curl(url,*args):
    return subprocess.check_output(['curl','--http1.1','-fsSL','--proto','=https','--proto-redir','=https','--connect-timeout','15','--max-time','180','--retry','2',*args,url])

def download(url):
    dest=DATA/url.split('/')[-1]
    if zipfile.is_zipfile(dest): return
    tmp=dest.with_suffix('.partial')
    if dest.exists() and not tmp.exists(): dest.rename(tmp)
    chunk=dest.with_suffix('.chunk')
    hdr=dest.with_suffix('.headers')
    for i in range(100):
        start=tmp.stat().st_size if tmp.exists() else 0
        try:
            curl(url,'-D',str(hdr),'-r',f'{start}-{start+48*1024**2-1}','-o',str(chunk))
            size=chunk.stat().st_size
            match=re.search(r'(?i)content-range: bytes (\d+)-(\d+)/(\d+)',hdr.read_text())
            if not match:
                if not zipfile.is_zipfile(chunk): raise ValueError('invalid response')
                chunk.replace(tmp)
                break
            a,b,total=map(int,match.groups())
            if a!=start or b-a+1!=size: raise ValueError('range mismatch')
            with tmp.open('ab') as out: out.write(chunk.read_bytes())
            chunk.unlink()
            if b+1==total: break
        except subprocess.CalledProcessError:
            if i>20: raise
            time.sleep(2)
    if not zipfile.is_zipfile(tmp): raise ValueError('invalid archive')
    tmp.replace(dest)
    print('ready',dest,flush=True)

def sources(years):
    urls=[]
    if 'federal' in years:
        html=curl(FED).decode()
        links=re.findall(r'https://prod-grants-gov-chatbot\.s3\.amazonaws\.com/extracts/GrantsDBExtract\d+v2.zip',html)
        urls.append(max(links))
    if set(years)-{'federal'}:
        html=curl(IRS).decode()
        urls+=sorted(set(u for u in re.findall(r'https://apps\.irs\.gov/pub/epostcard/990/xml/\d{4}/[\w-]+\.zip',html) if u.split('/')[-2] in years))
    if not urls: raise ValueError('no archives found')
    return urls

if __name__=='__main__':
    urls=sources(sys.argv[1:] or ['2025','federal'])
    urls=[u for u in urls if not (DATA/'legacy'/u.split('/')[-1]).exists()]
    print(len(urls),'archives',flush=True)
    failures=[]
    with cf.ThreadPoolExecutor(4) as pool:
        jobs={pool.submit(download,url):url for url in urls}
        for job in cf.as_completed(jobs):
            if job.exception():
                failures.append(jobs[job])
                print('failed',jobs[job],job.exception(),flush=True)
    sys.exit(bool(failures))

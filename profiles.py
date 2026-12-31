"""Check the newest available filing for every direct-match EIN."""
from pathlib import Path
import csv,json,collections,re,sqlite3,zipfile,subprocess,zlib,html
from concurrent.futures import ThreadPoolExecutor

def field(b,key):
    hit=re.search(rb'<'+key+rb'\b[^>]*>([^<]*)<',b)
    return ' '.join(html.unescape(hit[1].decode()).split()) if hit else ''

def extract(b,row):
    if field(b,b'EIN')!=row['ein']:raise ValueError('filer mismatch')
    pre=field(b,b'OnlyContriToPreselectedInd')
    app=b'<ApplicationSubmissionInfoGrp' in b
    daf=field(b,b'DonorAdvisedFundInd')
    return dict(row,preselected=pre,instructions=field(b,b'FormAndInfoAndMaterialsTxt'),deadline=field(b,b'SubmissionDeadlinesTxt'),restrictions=field(b,b'RestrictionsOnAwardsTxt'),application_section=app,daf=daf)

def batch(job):
    path,group=job
    with zipfile.ZipFile(path) as z:
        files=sorted((z.getinfo(x) for x in group),key=lambda f:f.header_offset)
        if all(f.compress_type==8 for f in files):return [extract(z.read(f),group[f.filename]) for f in files]
        out=[]
        with subprocess.Popen(['unzip','-p',str(path)]+[f.filename for f in files],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
            for f in files:
                b=proc.stdout.read(f.file_size)
                if len(b)!=f.file_size or zlib.crc32(b)!=f.CRC:raise ValueError(f.filename)
                out.append(extract(b,group[f.filename]))
            if proc.stdout.read(1):raise ValueError('unexpected data')
        return out

def run():
    db=sqlite3.connect('file:watermelon.sqlite?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    groups=collections.defaultdict(dict)
    files={p.name:p for p in Path('data').rglob('*.zip')}
    for r in csv.DictReader(open('palestine-filers.csv',encoding='utf-8-sig')):
        latest=dict(db.execute('select ein,period,form,website,archive,member from filings where ein=? order by period desc,stamp desc limit 1',(r['ein'],)).fetchone())
        groups[files[latest['archive']]][latest['member']]=latest
    with ThreadPoolExecutor(3) as pool:
        data=[r for rs in pool.map(batch,groups.items()) for r in rs]
    Path('data/policies.json').write_text(json.dumps(data,indent=2))
    print(len(data),collections.Counter((r['preselected'],r['application_section'],r['daf']) for r in data))
if __name__=='__main__':run()

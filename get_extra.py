from fetch import *
import json
def get(item):
    url,p=item
    if p.exists():return
    tmp=p.with_suffix('.download')
    curl(url,'-o',str(tmp))
    tmp.replace(p)
    print('downloaded',p,flush=True)
def files():
    for i in range(1,5):
        yield f'https://www.irs.gov/pub/irs-soi/eo{i}.csv',DATA/f'eo{i}.csv'
    for r in json.load(open('uk-sources.json')):
        if r['licence']!='https://creativecommons.org/licenses/by/4.0/':continue
        yield r['url'],DATA/(r['publisher']+Path(r['url'].split('?')[0]).suffix.lower())
if __name__=='__main__':
    with cf.ThreadPoolExecutor(3) as pool:
        jobs=[pool.submit(get,i) for i in files()]
        for j in jobs:
            if j.exception():print(j.exception())

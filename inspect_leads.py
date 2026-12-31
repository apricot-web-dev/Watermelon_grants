"""Inspect candidate domains separately, never use unverified sites as policy."""
from candidates import read
from research_sites import *
from urllib.parse import urlsplit
def run():
    directory=Path('data/identity');directory.mkdir(exist_ok=True)
    leads=read('data/website-leads.json',{})
    skip={'www.barrfoundation.org','www.cameronco.com','acf.stellartechsol.com','smile.amazon.com','www.auccnj.org','elizabethandjosephmassoudfamilyfoundation.com'}
    domains=set(host(x['candidate']) for x in leads.values())-skip-{''}
    def check(h):
        dest=directory/(h+'.json')
        if not dest.exists() or time.time()-dest.stat().st_mtime>30*86400:
            data=inspect_site(h)
            dest.write_text(json.dumps(data,ensure_ascii=False))
    with ThreadPoolExecutor(8) as pool:list(pool.map(check,sorted(domains)))
if __name__=='__main__':run()

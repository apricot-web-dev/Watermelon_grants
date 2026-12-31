"""Keep the live HTML in sync with the reviewed public fellowship directory."""
import datetime as dt
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit
from tags import bits

ROOT = Path(__file__).resolve().parent

def build(check=False):
    today = dt.date.today().isoformat()
    rows = json.loads((ROOT/'fellowships.json').read_text())
    urls, names = set(), set()
    for f in rows:
        for k in 'name route support fit next url checked review'.split():
            if not isinstance(f[k],str) or not f[k].strip():
                raise ValueError(k)
        u = urlsplit(f['url'])
        key = (u.hostname,u.path.rstrip('/'))
        name = f['name'].strip().casefold()
        if u.scheme!='https' or not u.hostname or key in urls or name in names:
            raise ValueError(f['url'])
        urls.add(key)
        names.add(name)
        if not f['stages'] or set(f['stages'])-{'idea','pilot','early','growth'} or set(f.get('topics',[]))-bits.keys():
            raise ValueError(f['name'])
        if not isinstance(f['priority'],int) or dt.date.fromisoformat(f['checked'])>=dt.date.fromisoformat(f['review']):
            raise ValueError(f['name'])
        if 'until' in f:
            dt.date.fromisoformat(f['until'])
    page = ROOT/'match.html'
    old = page.read_text()
    start = old.index('const fellowships=')+len('const fellowships=')
    end = old.index('function fellowshipRows',start)
    data = json.dumps(rows,ensure_ascii=False).replace('<',r'\u003c')
    new = old[:start]+data+';\n'+old[old.index('const related=',start):]
    related = json.loads((ROOT/'related.json').read_text())
    seen = set()
    for f in related:
        if not all(f[k] for k in 'name kind support fit next topics url checked review'.split()) or f['name'] in seen:
            raise ValueError(f)
        seen.add(f['name'])
        if not f['url'].startswith('https://') or set(f['topics'])-bits.keys()-{'employment'}:
            raise ValueError(f)
        if dt.date.fromisoformat(f['checked'])>=dt.date.fromisoformat(f['review']):
            raise ValueError(f)
        if 'deadline' in f: dt.date.fromisoformat(f['deadline'])
        if f['review']<=today or f.get('deadline','9999-12-31')<today:
            print('Related program due:',f['name'],f['url'])
    start = new.index('const related=')+len('const related=')
    end = new.index('function relatedRows',start)
    new = new[:start]+json.dumps(related,ensure_ascii=False).replace('<',r'\u003c')+';\n'+new[end:]
    from wider import published,regions
    if any(f.get('region') not in regions for f in related):raise ValueError('Missing region')
    start=new.index('const wider=')+len('const wider=')
    end=new.index('function renderRelated',start)
    new=new[:start]+json.dumps(published(),ensure_ascii=False).replace('<',r'\u003c')+';\n'+new[end:]
    if old!=new:
        if check:
            raise ValueError('Run python3 fellowships.py to refresh match.html')
        tmp = page.with_suffix('.html.tmp')
        tmp.write_text(new)
        tmp.replace(page)
    print(len(rows),'programs. Due for review:')
    for f in sorted(rows,key=lambda f:f['review']):
        if f['review']<=today or f.get('until','9999-12-31')<today:
            print(f['name'],f['url'])

if __name__=='__main__':
    build('--check' in sys.argv)

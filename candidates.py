"""Reconcile IRS history and public web search results. Never auto-promote domains."""
import re, json,csv,collections,sqlite3
from pathlib import Path
from urllib.parse import urlsplit
from report import write
from research_sites import host
STOP=set('the for and family foundation charitable nonprofit grant grants trust fund giving inc org america of international company corp community association group services development friends private public education ministries project society global children center support'.split())
DIR=re.compile(r'grant|nonprofit|charit|foundations?search|foundationdirectory|impala\.|propublica|guidestar|candid\.|causeiq|zeffy|kindora|gofundme|funders|pemberlo|givebutter|990|givefreely|philanthrop|taxexempt|opencorporates|civly|lucidodata|gudsy|roundpaper|chamberofcommerce|linkedin|amazonaws|\.gov$|\.edu$|facebook|bloomberg|instagram|youtube|yelp|wikipedia|bizapedia|zoominfo|idealist|tgci|501c|opengov|every\.org|projects\.pro|instrumentl|theorg\.|causearea|mapquest|givingcompass|benevity|change\.org|rocketreach|buzzfile|dnb\.com|givingtuesday|greatnonprofits|annualreports|yellowpages|foundationcenter|specstream|taxfilings|civicdata')
def read(path,default):
    return json.loads(Path(path).read_text()) if Path(path).exists() else default
def get_candidates(x,search):
    name=x['name'].lower()
    words=[k for k in re.findall(r'[a-z0-9]+',name) if len(k)>=4 and k not in STOP]
    out={}
    for u,y in x['past']:
        u=re.sub('^https?: *([^/])',r'https://\1',u.strip().lower())
        if '@' in u:continue
        h=host(u)
        if h and 'bizapedia' not in h:out[h.removeprefix('www.')]=(7,'https://'+h+'/',f'Filing {y}')
    for r in search.get('hits',[]):
        url=r['url'];h=urlsplit(url).netloc.lower().removeprefix('www.')
        if not url.startswith('https://') or not host(h) or DIR.search(h) or len(url)>=450:continue
        k=re.sub('[^a-z0-9]','',h.split('.')[0])
        match=any(w in k for w in words)
        acronym=''.join(w[0] for w in re.findall('[a-z0-9]+',name) if w not in ('the','inc','of','and','for'))
        if not (match or (r['name'] and len(acronym)>=3 and acronym in k)):continue
        score=3*match+2*r['name']+r['city']+4*r['ein']
        if score<3 or re.search('homes.com|homes.net|\.pdf|news|theorg|idcrawl|daanaa|funders?|proposalscoring|intellispect|theshareway|hintchilla|hinchilla|influencewatch|ein[td]|orgcouncil|foundationfinder|foundationlookup|sunbiz|buzzfile|bizprofile|lookup|\.gov/',url.lower().split('?')[0]):continue
        if h not in out or score>out[h][0]:
            out[h]=(score,url,'Search clue: '+', '.join(t for t,v in [('domain',match),('name',r['name']),('city',r['city']),('EIN',r['ein'])] if v))
    return sorted(out.values(),reverse=True)
def main():
    queries={x['ein']:x for p in Path('data/discovery').glob('batch-*.json') for x in read(p,[])}
    data={}
    for x in read('data/lookup.json',[]):
        q=queries.get(x['ein'],{})
        items=get_candidates(x,q)
        data[x['ein']]=dict(city=x['city'],state=x['state'],registered=x.get('registered',''),attempt='not searched' if not q else 'retry' if q.get('error') else 'searched',search=q.get('q',''),candidate=items[0][1] if items else '',basis=items[0][2] if items else '',alternative=items[1][1] if len(items)>1 else '')
    print(collections.Counter(x['attempt'] for x in data.values()),sum(bool(x['candidate']) for x in data.values()))
    Path('data/website-leads.json').write_text(json.dumps(data))
if __name__=='__main__':main()

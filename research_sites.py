"""Bounded, public, same-domain research. One worker per domain."""
import json,re,subprocess,time,csv,datetime,collections
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit,urljoin
from urllib.robotparser import RobotFileParser
from monitor import Links,AGENT
def host(s):
    url=re.sub('^https?://','',s.strip().lower()).split('/')[0].strip('.')
    if not re.fullmatch(r'(?:[a-z0-9-]+\.)+[a-z]{2,18}',url) or url.split('.')[-1] in ('internal','local','localhost','invalid','test','example'):return ''
    if url in ('gmail.com','yahoo.com','example.org','example.com','facebook.com','www.facebook.com','www.google.com'):return ''
    return url
def domain(row):
    h=host(row['website'])
    if not h:
        x=re.search(r'(?:https?://|www\.)[a-z0-9.-]+',row['instructions'],re.I)
        if x:h=host(x[0])
    return h
def same(a,b):return a.removeprefix('www.')==b.removeprefix('www.')
def get(url):
    raw=subprocess.check_output(['curl','-q','-s','--proto','=https','--max-time','10','--connect-timeout','5','--max-filesize','4500000','-A',AGENT,'-w','\n%{http_code}\n%{redirect_url}',url],stderr=subprocess.DEVNULL)
    return raw.decode(errors='replace').rsplit('\n',2)
signals={
 'limited':r'(?:do(?:es)? not|don.t|doesn.t|not currently|cannot|no longer|unable to|not accepting).{0,45}(?:unsolicited|accept.{0,18}(?:grant|proposal|request|application))|(?:grant|funding|proposal|application|invitation|request).{0,38}invitation.only|by invitation only|unsolicited.{0,35}not (?:accepted|considered)',
 'call':r'(?:applications?|proposals?) (?:are )?(?:now )?open|now accepting (?:applications|proposals)|open call for proposals|accepting letters of inquiry',
 'route':r'apply for (?:a |an )?(?:grant|funding)|grant application|grant guidelines|how to apply|submit (?:a |an )?(?:proposal|letter of inquiry|grant request)|request (?:a grant|funding)|letter of intent|grant seekers',
 'channel':r'donor.advised fund|employee matching|matching gifts|workplace giving',
 'topic':r'palestin|\bgaza\b|west bank|فلسطين|غزة|digital rights|internet freedom|media justice|open.source software'}
patterns={k:re.compile(v,re.I) for k,v in signals.items()}
def inspect_site(h):
    results={'host':h,'checked':str(datetime.date.today()),'pages':[],'errors':[]}
    robots={}
    def page(url):
        for _ in range(4):
            u=urlsplit(url)
            if u.scheme!='https' or not same(u.netloc,h) or not host(u.netloc):raise ValueError('redirect or host review')
            if u.netloc not in robots:
                rules,code,dest=get('https://'+u.netloc+'/robots.txt')
                if code.startswith('3') and same(urlsplit(dest).netloc,h) and urlsplit(dest).netloc!=u.netloc:
                    url=url.replace(u.netloc,urlsplit(dest).netloc,1)
                    continue
                if code not in ('200','404','410'):raise ValueError('robots '+code)
                bot=RobotFileParser()
                bot.parse(rules.splitlines() if code=='200' else [])
                robots[u.netloc]=bot
            bot=robots[u.netloc]
            if not bot.can_fetch(AGENT,url):raise ValueError('robots exclusion')
            delay=bot.crawl_delay(AGENT) or 1
            if delay>8:raise ValueError('long crawl delay')
            time.sleep(delay)
            raw,code,dest=get(url)
            if code.startswith('3') and dest:url=dest;continue
            if code!='200':raise ValueError('HTTP '+code)
            p=Links();p.feed(raw)
            body=' '.join(' '.join(p.text).split())
            if len(body)<120 or 'Just a moment...' in body:raise ValueError('no content')
            hits={}
            for k,rx in patterns.items():
                m=rx.search(body)
                if m:hits[k]=body[max(0,m.start()-55):m.end()+85]
            import hashlib
            heading=re.search(r'<title[^>]*>(.*?)</title>',raw,re.I|re.S)
            results['pages'].append(dict(url=url,hits=hits,
                digest=hashlib.sha256(body.encode()).hexdigest(),
                title=' '.join(heading[1].split())[:170] if heading else '',
                ein_mentions=re.findall(r'(?<!\d)\d{2}-\d{7}(?!\d)',body)[:10],
                lead=body[:420]))
            return p,url
        raise ValueError('redirect limit')
    def attempt(u):
        try:return page(u)
        except Exception as e:results['errors'].append(str(e)[:80]);return None
    first=attempt('https://'+h+'/')
    if first:
        p,root=first
        scored={}
        for ref,label in p.items.items():
            u=urljoin(root,ref).split('#')[0]
            if not same(urlsplit(u).netloc,h) or '?' in u or u==root or '.pdf' in u.lower():continue
            s=(ref+' '+label).lower()
            if re.search('donate|login|sign.in|wp-content|/20[012][0-9]/|news|scholarship|blog|grantee|grants-made',s):continue
            score=next((v for v,pattern in [(5,'apply|proposal|guideline|grant.seek|request.fund'),(4,'opportunit|eligibil|grant.process|funding|grantmaking'),(3,'grant|how.we.give'),(2,'palestin|gaza|middle.east')] if re.search(pattern,s)),0)
            if score:scored[u]=score
        for u in sorted(scored,key=lambda u:(-scored[u],len(u)))[:2]:attempt(u)
    return results
if __name__=='__main__':
    folder=Path('data/domains');folder.mkdir(exist_ok=True)
    rows=json.load(open('data/policies.json'))
    domains=list(dict.fromkeys(domain(r) for r in sorted(rows,key=lambda r:(bool(r['preselected']),not r['application_section'])) if domain(r)))
    print(len(domains),'domains')
    def task(h):
        f=folder/(h+'.json')
        if not f.exists() or time.time()-f.stat().st_mtime>604800:
            report=inspect_site(h)
            f.write_text(json.dumps(report,ensure_ascii=False))
    with ThreadPoolExecutor(16) as pool:
        for i,_ in enumerate(pool.map(task,domains)):
            if i%40==0:print(i)

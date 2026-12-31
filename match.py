"""Local website reader and evidence-based funder matching."""
import csv, datetime, http.client, ipaddress, json, re, socket, ssl, sys
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, urljoin, quote
import tags

ROOT = Path(__file__).resolve().parent
HOST = '127.0.0.1:8765'
LABELS = {k:label for k,label,_ in tags.rules if k != 'palestine'}

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []
        self.meta = ''
        self.about = ''
    ignored = {'script','style','footer','nav','noscript','svg','template'}
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.ignored:
            self.skip += 1
        if tag == 'meta' and a.get('name') == 'description':
            self.meta = a.get('content') or ''
        link = a.get('href') or ''
        if tag == 'a' and re.search(r'/(about(-us)?|mission|our-work)/?$',link,re.I):
            self.about = link
    def handle_endtag(self, tag):
        if tag in self.ignored:
            self.skip = max(0,self.skip-1)
    def handle_data(self, data):
        if not self.skip and data.strip():
            self.parts.append(data.strip())
    def content(self):
        return ' '.join(' '.join([self.meta]+self.parts).split())[:8500]

def target(url):
    u = urlsplit(url)
    if (u.scheme not in ('http','https') or not u.hostname or u.username is not None
        or u.port not in (None,443 if u.scheme=='https' else 80)
        or not re.fullmatch(r'[a-zA-Z0-9.-]+',u.hostname) or '.' not in u.hostname):
        raise ValueError()
    ips = [x[4][0] for x in socket.getaddrinfo(u.hostname, None, socket.AF_INET, socket.SOCK_STREAM)]
    if not ips or any(not ipaddress.ip_address(x).is_global or ipaddress.ip_address(x).is_multicast for x in ips):
        raise ValueError()
    return u,ips[0]

def read_page(url,site=None):
    for _ in range(5):
        u,ip = target(url)
        if site and site != u.hostname:
            raise ValueError()
        cls = http.client.HTTPSConnection if u.scheme=='https' else http.client.HTTPConnection
        conn = cls(u.hostname,timeout=6)
        # Pin the validated address while preserving hostname checks and TLS SNI.
        conn._create_connection = lambda addr,*a,**kw: socket.create_connection((ip,addr[1]),*a,**kw)
        try:
            path = quote((u.path or '/')+('?' + u.query if u.query else ''),safe="/?=&%:+,;@")
            conn.request('GET',path,headers={'User-Agent':'WatermelonGrants/1.0 project reader','Accept':'text/html,text/plain'})
            res = conn.getresponse()
            if res.status in (301,302,303,307,308):
                url = urljoin(url,res.getheader('Location',''))
                continue
            if res.status!=200 or res.headers.get_content_type() not in ('text/html','text/plain','application/xhtml+xml'):
                raise ValueError()
            page = Page()
            page.feed(res.read(1500000).decode('utf-8','replace'))
            return page,url
        finally:
            conn.close()
    raise ValueError()

def project(url):
    page,url = read_page(url if '://' in url else 'https://'+url)
    description = page.content()
    if page.about and len(description)<4500 and urlsplit(url).path in ('','/'):
        try:
            other,_ = read_page(urljoin(url,page.about), urlsplit(url).hostname)
            if other.content()!=description:
                description += '\n'+other.content()
        except (ValueError,OSError,http.client.HTTPException):
            pass
    if len(description)<65 or re.search('just a moment|verify you are human|enable javascript to run',description[:200],re.I):
        raise ValueError()
    return description

def topics(text):
    mask,_ = tags.scan.__wrapped__(text)
    found = {k for k in LABELS if tags.bits[k]&mask}
    for pattern,keys in [
        (r'7amleh|digital rights','digital-rights rights'),
        (r'visualizing palestine','data media advocacy'),
        (r'tech for palestine','technology advocacy'),
        (r'palestine legal','legal rights'),
        (r'\b(bds|divest|boycotting)\b','accountability advocacy'),
        (r'\b(apps?|developers?|coders?)\b','technology'),
        (r'\b(ai|llms?)\b','ai'),
        (r'\b(incubator|startups?|founders?)\b','enterprise'),
        (r'\b(infographics?|datasets?|data visualizations?)\b','data')]:
        if re.search(pattern,text,re.I):
            found.update(keys.split())
    return found

def rows(name):
    with (ROOT/name).open(encoding='utf-8-sig') as f:
        yield from csv.DictReader(f)

# Restrict known local programs to explicit service areas.
areas = {'521166432':'DC','222600747':'Philadelphia','943368338':'California',
         '363917968':'Chicago','366108293':'Chicago','872690479':'Chicago'}
programs = {'521166432':'heritage','651270242':'arts','363820887':'rights advocacy legal digital-rights',
            '331033952':'rights advocacy legal accountability','222600747':'media arts heritage',
            '256874818':'education health arts sports','363917968':'advocacy civic'}

def rank(selected,area='',today=None):
    today = today or datetime.date.today().isoformat()
    history = {}
    for row in rows('palestine-review.csv'):
        if row['relevance']!='direct':
            continue
        overlap = selected & (set(row['tags'].split('|')) | topics(row['recipient']))
        if not overlap:
            continue
        key = (len(overlap),row['period'])
        if row['ein'] not in history or key>history[row['ein']][0]:
            history[row['ein']] = key,row,overlap
    results = []
    for f in rows('research-directory.csv'):
        eid,action = f['ein'],f['action']
        if action in ('Channel','Skip','Unresolved') or eid in areas and area!=areas[eid]:
            continue
        if eid=='256874818' and ('children' not in selected or area not in ('Philadelphia','DC','New York')):
            continue
        if eid=='651270242' and 'children' not in selected:
            continue
        if action in ('Monitor','Open','Inquire') and (not f['verified_source'] or
            (f['next_review'] and f['next_review']<=today) or
            (f['deadline'] and f['deadline']<today)):
            continue
        lead = action in ('Unreviewed','Research')
        if lead and f['access_screen'] not in ('Filing instructions to verify','Website route to verify','Access unknown','Check program fit'):
            continue
        _,gift,shared = history.get(eid,(None,None,set()))
        if eid in programs:
            shared = selected & set(programs[eid].split())
        elif action in ('Open','Monitor','Inquire'):
            shared = shared | (selected & topics(f['finding']))
        if not shared:
            continue
        if gift and eid in programs and not shared.intersection(history[eid][2]):
            gift = None
        if lead and (not gift or re.search('GIVE LIVELY|DONORS NETWORK|CHARITABLE GIFT FUND|NEO PHILANTHROPY',f['organization'],re.I)):
            continue
        score = {'Open':12,'Inquire':8,'Monitor':5}.get(action,0)+min(3,len(shared))*2
        if eid in programs:
            score += 4
        if gift:
            score += int(gift['period'][:4] or 0)/10000
        results.append(dict(name=f['organization'],action='Historical lead' if lead else action,
            why=sorted(shared),note=f['finding'] if not lead else 'Check current application rules before contacting this organization. '+f['access_screen']+'.',
            url=f['verified_source'] or 'https://projects.propublica.org/nonprofits/organizations/'+eid,
            official=bool(f['verified_source']),deadline=f['deadline'],checked=f['checked'],
            gift=(gift['recipient']+' · '+gift['period'][:4]+' · '+gift['purpose'][:210]) if gift else '',
            score=score))
    ordered = sorted(results,key=lambda x:-x['score'])
    return [x for x in ordered if x['action']!='Historical lead'][:8]+[x for x in ordered if x['action']=='Historical lead'][:6]

class Handler(BaseHTTPRequestHandler):
    def send(self,data,status=200,mime='application/json'):
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.headers.get('Host')!=HOST or self.path!='/':
            return self.send(b'',404)
        self.send((ROOT/'match.html').read_bytes(),200,'text/html')
    def do_POST(self):
        if (self.headers.get('Host')!=HOST or self.headers.get('Origin')!='http://'+HOST or
            self.path!='/match' or self.headers.get_content_type()!='application/json'):
            return self.send(b'',403)
        try:
            size = int(self.headers['Content-Length'])
            if not 0<size<=100000:
                raise ValueError()
            d = json.loads(self.rfile.read(size))
            text = project(d['url'].strip()) if d.get('url') else d.get('text','').strip()
            selected = set(d['topics']) & LABELS.keys() if 'topics' in d else (topics(text[:1600]) or topics(text))
            out = dict(text=text,labels=LABELS,topics=sorted(selected),matches=rank(selected,d.get('area')) if selected else [])
        except (TypeError,AttributeError,ValueError,OSError,http.client.HTTPException):
            return self.send(b'{}',400)
        self.send(json.dumps(out).encode())

if __name__=='__main__':
    server = ThreadingHTTPServer(('127.0.0.1',8765),Handler)
    if '--open' in sys.argv:
        import webbrowser
        webbrowser.open('http://'+HOST+'/')
    server.serve_forever()

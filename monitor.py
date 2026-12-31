"""One-page monitoring of opted-in official sites. Links are unverified leads."""
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit
from urllib.robotparser import RobotFileParser
import json,re,hashlib,sqlite3,concurrent.futures,subprocess,time
from fetch import DATA

AGENT='WatermelonGrants/0.1'
MATCH=re.compile(r'grant|funding|apply|proposal|application|open.call|opportunit|annual.report|grantee|\.pdf|منح|تمويل|تقديم|subvention|convocatoria',re.I)
class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items={}
        self.href=None
        self.text=[]
        self.skip=False
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'): self.skip=True
        if tag=='a': self.href=dict(attrs).get('href')
    def handle_endtag(self,tag):
        if tag=='a': self.href=None
        if tag in ('script','style'): self.skip=False
    def handle_data(self,data):
        if self.skip: return
        if self.href: self.items[self.href]=self.items.get(self.href,'')+data.strip()+' '
        self.text.append(data.strip())

def read(url):
    return subprocess.check_output(['curl','-sS','--proto','=https','--max-time','25','--max-filesize','6000000','-A',AGENT,'-w','\n%{http_code}',url]).decode(errors='replace').rsplit('\n',1)

def inspect(url):
    robot=RobotFileParser()
    rules,status=read(urljoin(url,'/robots.txt'))
    if status=='200':
        robot.parse(rules.splitlines())
        if not robot.can_fetch(AGENT,url): raise ValueError('robots exclusion')
    elif status not in ('404','410'): raise ValueError('robots HTTP '+status)
    time.sleep(max(1,robot.crawl_delay(AGENT) or 0))
    raw,status=read(url)
    if status!='200': raise ValueError('HTTP '+status)
    page=Links()
    page.feed(raw)
    text=' '.join(page.text)
    if len(text.strip())<120 or 'Just a moment...' in text: raise ValueError('no usable content')
    links={}
    for ref,label in page.items.items():
        u=urljoin(url,ref).split('#')[0]
        if u.startswith('https://') and MATCH.search(label+' '+ref) and u!=url:
            links[u]=label.strip()[:200]
    return hashlib.sha256(text.encode()).hexdigest(),links

if __name__=='__main__':
    db=sqlite3.connect(DATA/'sources.sqlite')
    db.executescript('create table if not exists checks(url,checked default current_timestamp,digest,error); create table if not exists leads(origin,url,label,seen default current_timestamp,primary key(origin,url));')
    urls=json.load(open('watch.json'))
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        jobs={pool.submit(inspect,u):u for u in urls}
        for task in concurrent.futures.as_completed(jobs):
            u=jobs[task]
            with db:
                if task.exception():
                    db.execute('insert into checks(url,error) values(?,?)',(u,str(task.exception())))
                    print(u,task.exception())
                    continue
                digest,links=task.result()
                old=db.execute('select digest from checks where url=? and digest is not null order by rowid desc limit 1',(u,)).fetchone()
                db.execute('insert into checks(url,digest) values(?,?)',(u,digest))
                db.executemany('insert or replace into leads(origin,url,label) values(?,?,?)',((u,k,v) for k,v in links.items()))
                print(u,'new' if not old else 'changed' if old[0]!=digest else 'stable',len(links))

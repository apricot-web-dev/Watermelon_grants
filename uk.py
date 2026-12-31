"""360Giving ingestion. Read tabular publisher data and retain currency and provenance."""
from collect import *
import csv,json
def cells(path):
    if path.suffix=='.csv':
        with path.open(encoding='utf-8-sig',errors='replace') as f:yield from csv.reader(f)
        return
    with zipfile.ZipFile(path) as z:
        shared=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            for _,el in ET.iterparse(z.open('xl/sharedStrings.xml')):
                if el.tag.endswith('}si'):
                    shared.append(''.join(el.itertext()))
                    el.clear()
        for sheet in sorted(n for n in z.namelist() if re.fullmatch('xl/worksheets/sheet[0-9]+.xml',n)):
            found=False
            for _,el in ET.iterparse(z.open(sheet)):
                if not el.tag.endswith('}row'):continue
                line=[]
                for c in el.findall('{*}c'):
                    col=0
                    for char in re.match('[A-Z]+',c.get('r'))[0]:col=col*26+ord(char)-64
                    while len(line)<col:line.append('')
                    value=c.findtext('{*}v') or ''
                    if c.get('t')=='s' and value:value=shared[int(value)]
                    if c.get('t')=='inlineStr':value=''.join(c.itertext())
                    line[col-1]=value
                el.clear()
                if not found and 'identifier' in [s.lower().strip() for s in line]:found=True
                if found:yield line
            if found:return
def key(s):return re.sub('[^a-z0-9]','',s.lower())
def grants(path,source):
    lines=cells(path)
    header=[key(k) for k in next(lines)]
    for line in lines:
        r=dict(zip(header,line))
        ident=r.get('identifier','').strip()
        who=r.get('recipientorgname','').strip()
        if not ident or not who:continue
        desc=r.get('description','')
        title=r.get('title','')
        when=r.get('awarddate','')
        if re.fullmatch(r'\d{5}(\.0+)?',when):
            when=str(datetime.date(1899,12,30)+datetime.timedelta(days=int(float(when))))
        org=r.get('fundingorgname','')
        m,status,e=tags.classify(who,title+' '+desc+' '+r.get('grantprogrammetitle',''),funder=org)
        yield (ident,org,who,title,desc,when,r.get('amountawarded'),r.get('currency'),m,status,e,source['publisher'],source['licence'],source['url'])
if __name__=='__main__':
    d=connect()
    d.execute('''create table if not exists uk_awards(id text primary key,funder,recipient,title,description,award_date,amount,currency,mask integer,relevance,evidence,publisher,licence,url)''')
    for source in json.load(open('uk-sources.json')):
        path=DATA/(source['publisher']+Path(source['url'].split('?')[0]).suffix.lower())
        if not path.exists():print('missing',path);continue
        rows=list(grants(path,source))
        if not rows:print('no matches',path);continue
        with d:
            d.execute('delete from uk_awards where publisher=?',(source['publisher'],))
            d.executemany('insert or replace into uk_awards values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',rows)
        print(path,len(rows),sum(1 for r in rows if r[8]&1),rows[0][5:8],flush=True)

"""Stable bitmap per record. Decode using causes table or labels()."""
from pathlib import Path
import csv,re,functools,collections
from us_places import clean, LOCAL_RECIPIENTS
rules=list(csv.reader(Path(__file__).with_name('causes.tsv').open(),delimiter='\t'))
bits={name:1<<i for i,(name,_,_) in enumerate(rules)}
index=collections.defaultdict(list)
for name,label,phrases in rules:
    for phrase in phrases.split('|'):
        words=phrase.split()
        index[words[0]].append((words,bits[name]))
def mask(*names): return sum(bits[k] for k in names)
special=mask('digital-rights','accountability','open-source','ai')
technical=mask('technology','data')
applied=mask('media','civic','advocacy','rights','legal','heritage','humanitarian','food','accessibility')
intersection=mask('education','scholarships','enterprise','health','mental-health','infrastructure','humanitarian')
def adjacent(m):
    return bool(m&special or m&technical and m&applied or m&bits['displacement'] and m&intersection or m&bits['rights'] and m&mask('media','legal','advocacy'))
def labels(m):return '|'.join(k for k,v in bits.items() if m&v) or 'unclassified'
terms=re.compile(r'[^\W_]+')
arabic=re.compile('[\u064b-\u065f\u0640]')
p_extra=re.compile(r'فلسطين|غز[ةي]|巴勒斯坦|加沙|פלסטינ|פלשתינ|עזה|palästin|palestin[a-z]*|gazastrip|gazawi|palenstine|palestyn|occupied palestinian|قطاع غزه')
place=re.compile(r'\b(?:east|new|west|south|north) palestine\b|palestine,? (?:tx|oh|texas|ohio|illinois|il|arkansas)\b|meals on wheels of palestine|palestine (?:isd|independent school|public library|high school|baptist|ymca|police|principal health)|west bank (?:of|ymca|community fund)|west bank.*(?:new orleans|louisiana|minneapolis)',re.I)
ambig=re.compile(r'^(?:pcrf|west bank|jenin|rafah|al haq|al qattan)$')
known={'993441367','421636592','813982895','453166151','821913150'}
@functools.lru_cache(maxsize=130000)
def scan(s):
    if not s:return 0,''
    s=s.lower()
    if not s.isascii():s=arabic.sub('',s)
    w=terms.findall(s)
    result=0
    hit=''
    for i,t in enumerate(w):
        for phrase,b in index.get(t,()):
            if len(phrase)==1 or w[i:i+len(phrase)]==phrase:
                result|=b
                if b==1 and (not hit or ambig.match(hit)):hit=' '.join(phrase)
    if not hit and ('palest' in s or 'palenst' in s or 'gaza' in s or not s.isascii()):
        x=p_extra.search(s)
        if x: result|=1;hit=x[0]
    return result,hit

def classify(recipient,purpose,ein='',funder=''):
    original=(recipient,purpose,funder)
    recipient=clean(recipient,ein in LOCAL_RECIPIENTS)
    purpose=clean(purpose)
    funder=clean(funder)
    a,x=scan(recipient)
    b,y=scan(purpose)
    m=a|b
    if ein in known:return m|1,'direct','recipient EIN '+ein
    if m&1:
        fallback=None
        for field,s,h in [('purpose',purpose,y),('recipient',recipient,x)]:
            if not h:continue
            if place.search(s) and not scan(place.sub('',s))[1]:
                fallback=fallback or (m,'place-review',field+': '+h)
            elif ambig.match(h):fallback=(m,'context',field+': '+h)
            else:return m,'direct',field+': '+h
        return fallback
    z=scan(funder)[1]
    if z:return m|1,'context','funder: '+z
    if original!=(recipient,purpose,funder):
        return m,'place-review','US place name'
    return m,'adjacent' if adjacent(m) else 'other',None
def notice(title,description,eligible,agency):
    m,status,e=classify(title or '',description or '',funder=agency or '')
    if e:e=e.replace('recipient:', 'title:').replace('purpose:', 'description:').replace('funder:', 'agency:')
    x=scan(clean(eligible))[1]
    if x and not m&1:return m|1,'context','eligibility: '+x
    if status=='adjacent':
        # Long notices often list incidental technologies. Require a central
        # title match or a distinctive funding theme in the synopsis.
        primary=scan(title)[0]
        specific=re.search(r'open.source software|open.source ecosystem|civic tech|digital rights|human rights defenders|internet freedom|ethical ai|responsible ai|media freedom|refugee education|refugee entrepreneurs|corporate accountability|freedom of expression',description or '',re.I)
        if not (adjacent(primary) or specific):status='other'
    return m,status,e

def schema(db):
    db.executescript("""
    create table if not exists causes(tag text primary key,bit integer unique,label text);
    create table if not exists award_tags(filing integer,line integer,mask integer not null,relevance text,evidence text,primary key(filing,line)) without rowid;
    create table if not exists notice_tags(id text primary key,mask integer not null,relevance text,evidence text);
    create trigger if not exists clean_tags after delete on awards begin
      delete from award_tags where filing=old.filing and line=old.line;
    end;
    create view if not exists tagged_history as select h.*,t.mask,t.relevance,t.evidence
        from history h join award_tags t on t.filing=h.id and t.line=h.line;
    create view if not exists tagged_notices as select * from opportunities join notice_tags using(id);
    create view if not exists award_causes as select filing,line,tag from award_tags join causes on mask & bit;
    create view if not exists notice_causes as select id,tag from notice_tags join causes on mask & bit;
    """)
    for key,bit in db.execute('select tag,bit from causes'):
        if bits.get(key)!=bit: raise ValueError('Preserve cause order and append new keys')
    with db: db.executemany('insert or replace into causes values(?,?,?)',((k,bits[k],label) for k,label,_ in rules))

def tag_awards(db,low=0,high=2**63-1):
    rows=db.execute('select a.filing,a.line,a.recipient,a.purpose,a.recipient_ein,f.name from awards a join filings f on a.filing=f.id where a.filing between ? and ?',(low,high))
    db.executemany('insert or replace into award_tags values(?,?,?,?,?)',((i,j,*classify(r,p,e,f)) for i,j,r,p,e,f in rows))
def tag_notices(db):
    db.execute('delete from notice_tags')
    rows=db.execute('select id,title,description,eligible,agency from opportunities')
    db.executemany('insert into notice_tags values(?,?,?,?)',((i,*notice(*args)) for i,*args in rows))
if __name__=='__main__':
    from collect import connect
    d=connect()
    with d:tag_notices(d)
    print('tagged federal notices',flush=True)
    for i in range(0,d.execute('select max(id) from filings').fetchone()[0]+1,25000):
        with d:
            d.execute("begin immediate")
            tag_awards(d,i,i+24999)
        print('tagged through filing',i+24999,flush=True)

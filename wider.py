"""Collect wider historical prospects by explicit geographic evidence across causes."""
import csv,json,re,sqlite3
from pathlib import Path
from collections import Counter,defaultdict
from tags import labels
from us_places import clean,EXCLUDED_FUNDERS

regions=['Palestine','MENA','Global / international']
mena=re.compile(r'\b(?:middle east(?:ern)?|north africa(?:n)?|mena region|arab (?:world|region|countries)|jordanian|lebanese|lebanon|syria[n]?|egypt(?:ian)?|iraq[i]?|yemen[i]?|tunisia[n]?|algeria[n]?|libya[n]?|morocc(?:o|an)|saudi arabia|bahrain|kuwait|oman|qatar|united arab emirates|iranian|iran|sudanese|sudan|in jordan|amman|beirut|الشرق الأوسط)\b',re.I)
international=re.compile(r'\b(?:worldwide|internationally|international|global(?:ly)?|across countries|around the world|developing countries|global south|cross.border|low.income countries|overseas)\b',re.I)
jobs=re.compile(r'\b(?:jobs?|hiring|workforce|livelihoods?|employment|vocational|career training|placement services|employability)\b',re.I)
def geo(text):
    if mena.search(text):return 1
    if international.search(text):return 2

def run():
    db=sqlite3.connect('file:watermelon.sqlite?mode=ro',uri=True)
    candidates={}
    screen={r['ein']:r['access_screen'] for r in csv.DictReader(open('research-directory.csv',encoding='utf-8-sig'))}
    def add(ein,name,recipient,purpose,period,m,url):
        if ein in EXCLUDED_FUNDERS or screen.get(ein) in ('Preselected only','Check funding channel','Restricted in filing','Preselection conflict'):return
        if clean(purpose)!=purpose or clean(recipient)!=recipient:return
        region=geo(purpose)
        if not region:return
        topics=set(labels(m).split('|'))-{'unclassified','palestine'}
        if jobs.search(purpose):topics.add('employment')
        if not topics:return
        key=(region,ein,tuple(sorted(topics)))
        if key in candidates and candidates[key]['year']>=period[:4]:return
        candidates[key]=dict(region=regions[region],ein=ein,name=name,recipient=recipient,purpose=purpose[:320],year=period[:4],topics=sorted(topics),url=url)
    # Scan all filings. Use the purpose, never the funder's name, as geographic evidence.
    quick=re.compile(r'middle east|north africa|mena region|arab |jordan|leban|syria|egypt|iraq|yemen|tunisia|algeria|libya|morocc|saudi|bahrain|kuwait|oman|qatar|emirates|iran|sudan|amman|beirut|world|international|global|across countries|developing countries|cross.border|low.income countries|overseas|الشرق الأوسط')
    for ein,name,recipient,purpose,period,m in db.execute("""select f.ein,f.name,a.recipient,a.purpose,f.period,t.mask
        from awards a cross join award_tags t using(filing,line) cross join filings f on f.id=a.filing
        where length(a.purpose)>5 and t.relevance not in ('place-review','direct','context')"""):
        if quick.search(purpose.lower()):
            add(ein,name,recipient,purpose,period,m,'https://projects.propublica.org/nonprofits/organizations/'+ein)
    for name,r,title,description,date,m,id in db.execute("select funder,recipient,title,description,award_date,mask,id from uk_awards where mask&1=0"):
        add('UK '+name,name,r,title+' '+description,date,m,'https://grantnav.threesixtygiving.org/grant/'+id)
    rows=list(candidates.values())
    rows.sort(key=lambda r:(regions.index(r['region']),-int(r['year'] or 0),r['name']))
    Path('data/wider.json').write_text(json.dumps(rows))
    print('Wider awards',len(rows),'funders',len({r['ein'] for r in rows}),Counter(r['region'] for r in rows))
if __name__=='__main__':run()

def published():
    from report import write
    from tags import scan,bits
    source=Path('data/wider.json')
    if not source.exists():raise FileNotFoundError('Run python3 wider.py first')
    rows=json.loads(source.read_text())
    false_place=re.compile(r'\b(?:lebanon(?:,?\s+(?:county|pa|tn|nh|pennsylvania|tennessee|ohio|oregon|new hampshire|valley|high school|community|city|public|school|mo|in\b))|mt\.? lebanon|south(?:ern)? sudan(?:ese)?|internationally (?:educated|trained|recognized|renowned)|globally responsible|jordan (?:school|district|utah|river parkway)|egypt,? (?:il|tx)|middle east tennessee|rotary international|local chapter|lions clubs international|international baccalaureate|global link \(lancaster\))\b',re.I)
    out=[]
    for r in rows:
        text=r['purpose']
        if false_place.search(text) or not geo(text) or regions[geo(text)]!=r['region']:continue
        if r['ein'] in EXCLUDED_FUNDERS or clean(r['name'])!=r['name']:continue
        if r['region']==regions[2] and not re.search(r'worldwide|around the world|global(?:ly| south| health| development| education| efforts| human| reach| scale| impact| food| climate| justice| refugee| network| advocacy| poverty| access)|international(?:ly| development| aid| relief| human| programs?| projects?| grant| support| work| efforts| refugee| education| health)|low.income countries|cross.border|developing countries|overseas',text,re.I):continue
        if 'employment' in r['topics'] and not jobs.search(text):r['topics'].remove('employment')
        if not r['topics']:continue
        r['explicit']=[t for t in r['topics'] if t=='employment' or scan(text)[0]&bits[t]]
        out.append(r)
    write('wider-funding-history',[dict((k,'|'.join(v) if isinstance(v,list) else v) for k,v in r.items()) for r in out])
    print('Published',len(out),'unique funders',len({r['ein'] for r in out}),Counter(r['region'] for r in out),'topics',len({t for r in out for t in r['topics']}))
    return out

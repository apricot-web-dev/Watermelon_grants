"""Generate a standalone, local exploration page and provenance-rich CSVs."""
from collect import *
import json,csv
from coverage import coverage
from tags import labels
from us_places import EXCLUDED_FUNDERS
pattern=re.compile(r'\b(?:7amleh|palestinians?|palestine|gaza|west bank|ramallah|birzeit|pcrf|unrwa)\b|فلسطين|غزة',re.I)
exclude=re.compile(r'\b(?:east|new|west|south|north) palestine\b|palestine,? (?:tx|oh|texas|ohio|illinois|il|in|arkansas)\b|meals on wheels of palestine|palestine (?:isd|independent school|public library|high school|baptist|ymca|police)|west bank (?:of|ymca|community fund)|west bank.*(?:new orleans|louisiana|minneapolis)',re.I)
def signal(s):
    return bool(pattern.search(exclude.sub('',s)))
def write(name,rows):
    if not rows:
        Path(name+'.csv').write_text('')
        return
    with open(name+'.csv','w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(rows[0].keys())
        for row in rows:
            w.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v for v in row.values()])
def report():
    db=connect()
    import enhance
    with db:
        db.execute('begin immediate')
        enhance.enrich(db)
        import sectors
        sectors.apply(db)
    db.row_factory=sqlite3.Row
    db.execute('begin')
    def count(q):return db.execute('select '+q).fetchone()[0]
    n=count('count(*) from awards')
    filers=count('count(distinct ein) from filings where exists(select 1 from awards where filing=filings.id)')
    private=count("count(distinct ein) from filings where form='990PF' and exists(select 1 from awards where filing=filings.id)")
    total=count('count(*) from opportunities')
    archives=count("count(*) from imports where archive not like 'GrantsDB%'")
    if n!=count('count(*) from award_tags') or total!=count('count(*) from notice_tags'):raise ValueError('run python3 tags.py before reporting')
    causes,hs,fs=coverage(db)
    def tagged(r):
        d=dict(r)
        d['tags']=labels(d.pop('mask'))
        return d
    awardrows=[]
    for r in db.execute("""select f.name,f.ein,f.form,f.period,a.recipient,a.recipient_ein,a.purpose,a.cash,a.noncash,f.archive,f.member,t.line,f.website,t.mask,t.relevance,t.evidence
          from award_tags t cross join awards a using(filing,line) cross join filings f on f.id=t.filing where t.mask&1"""):
        if r['ein'] in EXCLUDED_FUNDERS:continue
        year=r['archive'].split('_')[1] if r['archive'].startswith('download') else r['archive'][:4]
        awardrows.append(dict(tagged(r),url='https://apps.irs.gov/pub/epostcard/990/xml/'+year+'/'+r['archive']))
    awardrows.sort(key=lambda x:(x['relevance']!='direct',-x['cash']))
    # Direct counts in the explorer reflect the same exclusions as the displayed records.
    for row in causes:
        row['direct_palestine_awards']=sum(x['relevance']=='direct' and row['tag'] in x['tags'].split('|') for x in awardrows)
    hs['direct']=sum(x['relevance']=='direct' for x in awardrows)
    def notices(table,where):
        return [dict(tagged(r),url='https://www.grants.gov/search-results-detail/'+r['id']) for r in db.execute("select id,title,agency,deadline,ceiling,eligible,instruments,source,mask,relevance,evidence from "+table+" join notice_tags using(id) where "+where+" order by deadline")]
    calls=notices('dated_calls',"instruments like '%G%'")
    mentions=notices('opportunities','mask&1')
    write('palestine-notices',mentions)
    write('adjacent-current',[x for x in calls if x['relevance']=='adjacent'])
    links=[]
    if (DATA/'sources.sqlite').exists():
        s=sqlite3.connect(DATA/'sources.sqlite')
        s.row_factory=sqlite3.Row
        links=[dict(r) for r in s.execute('select * from leads order by origin')]
    focus=[r for r in awardrows if re.search(r'7amleh|tech for palestine|visualizing palestine|palestine legal|campaign for palestinian rights|institute for palestine studies|museum of the palestinian people',r['recipient']+' '+r['purpose'],re.I)]
    write('founder-examples',focus)
    write('palestine-review',awardrows)
    write('federal-review',calls)
    write('discovery',links)
    stats=dict(date=str(datetime.date.today()),awards=n,filers=filers,private=private,archives=archives,opportunities=total,dated=len(calls),mentions=len(awardrows),prospects=len({r['ein'] for r in awardrows}),links=len(links))
    stats.update(award_status=hs,notice_status=fs,current_adjacent=sum(x['relevance']=='adjacent' for x in calls),current_palestine=sum('palestine' in x['tags'] for x in calls),direct_filers=len({r['ein'] for r in awardrows if r['relevance']=='direct'}),files=count("sum(files) from imports where archive not like 'GrantsDB%'"))
    uk=[]
    if db.execute("select 1 from sqlite_master where name='uk_awards'").fetchone():
        from coverage import summarize
        uc,us=summarize(db,'uk_awards')
        for row in causes:row['uk_award_rows']=uc[row['tag']]
        write('cause-coverage',causes)
        uk=[tagged(r) for r in db.execute('select * from uk_awards where mask & 1 order by award_date desc')]
        for r in uk:
            r['source']=r['url']
            r['url']='https://grantnav.threesixtygiving.org/grant/'+r['id']
        write('uk-palestine',uk)
        stats.update(uk=count('count(*) from uk_awards'),uk_mentions=len(uk),uk_status=us)
    stats['combined']=n+stats.get('uk',0)
    stats['sector_fallback']=count("count(*) from award_tags where evidence like '%Recipient NTEE%'")
    print(stats)
    payload=json.dumps([dict(stats,causes=causes),awardrows,calls,links,focus,mentions,uk],ensure_ascii=False).replace('<',r'\u003c')
    Path('explore.html').write_text(Path('template.html').read_text().replace('/*DATA*/',payload))
    Path('counts.json').write_text(json.dumps(stats,indent=2))
if __name__=='__main__':report()

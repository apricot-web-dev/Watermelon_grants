"""Combine public policy signals with actual grant history. No automated eligibility decisions."""
from research_sites import *
from report import write
import html
def report():
    profile={r['ein']:r for r in json.load(open('data/policies.json'))}
    reviews=json.load(open('reviewed.json'))
    rows=[]
    topics={'media','advocacy','digital-rights','open-source','rights','legal','technology','data','civic','accountability','heritage','scholarships'}
    matches=collections.defaultdict(list)
    for x in csv.DictReader(open('palestine-review.csv',encoding='utf-8-sig')):
        if x['relevance']=='direct':
            matches[x['ein']].append(x)
    checked=set()
    for f in csv.DictReader(open('palestine-filers.csv',encoding='utf-8-sig')):
        ein=f['ein']
        r=profile[ein]
        h=domain(r)
        path=Path('data/domains')/(h+'.json')
        site=json.load(open(path)) if path.exists() else {}
        pages=site.get('pages',[])
        hits={}
        for page in reversed(pages):
            for k,v in page['hits'].items():hits[k]=(page['url'],v)
        def fit(x):
            if re.search('preservation pr|missionary bapt|matching gift|board or staff donation|employee match|opera house',x['recipient']+' '+x['purpose'],re.I):return (0,x['period'])
            return (len(set(x['tags'].split('|'))&topics),x['period'])
        best=max(matches[ein],key=fit)
        targeted=sum(fit(x)[0]>0 for x in matches[ein])
        pf=r['form']=='990PF'
        pre=bool(r['preselected'])
        info=r['application_section']
        daf=not pf and r['daf'] in ('true','1')
        limited=bool(re.search(r'invitation only|by invitation|no unsolicited|not accept unsolicited|pre.selected',r['instructions']+' '+r['restrictions'],re.I))
        route='call' in hits or 'route' in hits
        url,excerpt=next((hits[k] for k in ['limited','call','route','channel','topic'] if k in hits),('',''))
        note=''
        priority=6
        if ein in reviews:
            bucket,note,url,*extra=reviews[ein]
            priority=0 if bucket=='Open regional' else 1 if bucket in ['Open regional','Watch next round','Upcoming regional','Portal available','Check program fit'] else 4
        elif limited:bucket='Restricted in filing'
        elif pre and (route or info):bucket='Preselection conflict'
        elif pre:bucket='Preselected only'
        elif 'limited' in hits:bucket='Website limitation to check'
        elif daf or 'channel' in hits:bucket='Check funding channel';priority=5
        elif route:bucket='Website route to verify';priority=2
        elif info and r['instructions'] and not re.fullmatch('N/A|NONE|NA|SEE (STATEMENT|ATTACHMENT).*',r['instructions'],re.I):
            bucket='Filing instructions to verify';priority=3
        else:bucket='Access unknown';priority=5
        if ein=='137560427':
            note='Prior Visualizing Palestine and Palestinian Museum support. Filing describes an electronic inquiry of up to three pages. Verify the current instructions before contacting.'
        year=r['archive'].split('_')[1] if r['archive'].startswith('download') else r['archive'][:4]
        rows.append(dict(priority=priority,decision=bucket,organization=f['filer'],ein=ein,analysis=note,official_review_url=url if ein in reviews else '',second_review_url=extra[0] if ein in reviews and extra else '',manual_check_date='2026-12-31' if ein in reviews else '',founder_topic_rows=targeted,history_rows=f['direct_rows'],example=best['recipient'],purpose=best['purpose'],example_year=best['period'],topics=f['other_causes'],form=r['form'],tax_period=r['period'],preselected_box=pre,submission_section=info,donor_advised_indicator=daf if not pf else '',instructions=r['instructions'],filing_deadlines=r['deadline'],restrictions=r['restrictions'],domain=h,scan='pages read' if pages else 'unavailable' if site else 'not scanned' if h else 'no domain',checked=site.get('checked',''),page_count=len(pages),signals='|'.join(hits),signal_url=next((hits[k][0] for k in ['limited','call','route','channel','topic'] if k in hits),''),signal_excerpt=excerpt,policy_archive='https://apps.irs.gov/pub/epostcard/990/xml/'+year+'/'+r['archive'],policy_member=r['member']))
    rows.sort(key=lambda r:(r['priority'], -r['founder_topic_rows'],-int(r['history_rows'])))
    assert len(rows)==len({r['ein'] for r in rows}) and all(r['ein'] in profile for r in rows)
    write('funder-research',rows)
    write('reviewed-funders',[r for r in rows if r['manual_check_date']])
    write('founder-queue',[r for r in rows if r['priority']<=1 or (r['priority'] in (2,3) and r['founder_topic_rows'])])
    print(collections.Counter(r['decision'] for r in rows))
    print(collections.Counter(r['scan'] for r in rows))
    print('domains',len(set(r['domain'] for r in rows if r['domain'])),'pages',sum(r['page_count'] for r in {r['domain']:r for r in rows}.values()))
    out=Path('research-template.html')
    if out.exists():Path('research.html').write_text(out.read_text().replace('/*ROWS*/',json.dumps(rows,ensure_ascii=False).replace('<',r'\u003c')))
if __name__=='__main__':report()

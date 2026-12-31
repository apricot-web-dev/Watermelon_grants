"""Build the evidence directory, dated change log and next scheduled research batch."""
from pathlib import Path
from datetime import date,timedelta
import csv,json,collections,os,sys,hashlib,subprocess
from urllib.parse import urlsplit
from candidates import read,main as gather
from report import write
HERE=Path(__file__).resolve().parent
os.chdir(HERE)
BASE='2026-12-31'
ACTIONS=['Open','Inquire','Monitor','Research','Channel','Skip','Unresolved']
DELAY=dict(zip(ACTIONS,[7,21,28,90,180,180,120]))
def valid(x):
    if x['action'] not in ACTIONS or x['identity'] not in ['Official','Parent','Mismatch','Unknown']:raise ValueError(x)
    if x['identity'] in ('Official','Parent'):
        if not x['url'].startswith('https://') or not urlsplit(x['url']).hostname:raise ValueError(x)
    elif x['action']!='Unresolved':raise ValueError(x)
    if not x['note'].strip():raise ValueError(x)
    if x['action']=='Open' and not x.get('deadline'):raise ValueError('Open requires a dated deadline')
    if x.get('deadline'):date.fromisoformat(x['deadline'])
    if x.get('recheck'):date.fromisoformat(x['recheck'])
    date.fromisoformat(x['date'])
    return x
def evidence():
    reviews={}
    for ein,(label,note,url,*rest) in read('reviewed.json',{}).items():
        action={'Open regional':'Open','Portal available':'Inquire','Check program fit':'Inquire','Specific calls only':'Monitor','Upcoming regional':'Monitor','Watch next round':'Monitor','Pause reported':'Monitor','Student support only':'Skip','Referral only':'Channel','Skip for this cycle':'Skip'}.get(label,'Research')
        reviews[ein]=dict(date=BASE,action=action,identity='Official',url=url,note=note,second=rest[0] if rest else '',deadline='2027-02-17' if action=='Open' else '')
    for ein,(action,identity,url,note) in read('findings.json',{}).items():
        reviews[ein]=dict(date=BASE,action=action,identity=identity,url=url,note=note)
    log=Path('decisions.jsonl')
    if log.exists():
        for line in log.read_text().splitlines():
            if not line.strip():continue
            r=valid(json.loads(line))
            if r['date']>=reviews.get(r['ein'],{}).get('date',''):reviews[r['ein']]=r
    return {k:valid(v) for k,v in reviews.items()}
def plan(f,e,today):
    if not e:return 'Unreviewed',None
    due=date.fromisoformat(e.get('recheck') or (date.fromisoformat(e['date'])+timedelta(days=DELAY[e['action']])).isoformat())
    if e.get('deadline'):
        until=date.fromisoformat(e['deadline'])
        if until<today:return 'Recheck',min(due,until+timedelta(days=1))
        due=min(due,until)
    if due<=today and e['action'] in ('Open','Inquire','Monitor'):return 'Recheck',due
    return e['action'],due
def csvout(name,rows,columns):
    if rows:write(name,rows)
    else:
        with open(name+'.csv','w',newline='') as f:csv.writer(f).writerow(columns)
def run():
    today=date.today()
    gather()
    portfolio=read('data/portfolios.json',{})
    sites=read('data/website-leads.json',{})
    rev=evidence()
    rows=[]
    for f in csv.DictReader(open('funder-research.csv',encoding='utf-8-sig')):
        k=f['ein'];lead=sites.get(k,{})
        ev=rev.get(k,{})
        action,due=plan(f,ev,today)
        match=ev.get('identity') in ('Parent','Official')
        candidate=lead.get('candidate','') if not match and ev.get('identity')!='Mismatch' else ''
        priority=int(f['priority'])
        rank=(int(bool(f['domain'] or candidate))*12+min(10,int(f['founder_topic_rows']))*3+min(8,int(f['history_rows']))+int(not f['preselected_box']=='True')*10+int(priority in [2,3])*16)
        reason=ev.get('note') or f['analysis'] or f['decision']
        if action=='Recheck':reason='Check again before acting. Previous finding: '+reason
        row=dict(ein=k,organization=f['organization'],action=action,verified_source=ev.get('url',''),identity=ev.get('identity','Unconfirmed'),checked=ev.get('date',''),deadline=ev.get('deadline',''),next_review=due.isoformat() if due else '',finding=reason,second_source=ev.get('second',''),region=' '.join([lead.get('city',''),lead.get('state','')]).strip(),filing_domain=f['domain'],candidate=candidate,basis=lead.get('basis','') if candidate else '',discovery=lead.get('attempt','filing domain'),access_screen=f['decision'],palestine_rows=f['history_rows'],example=f['example'],purpose=f['purpose'],example_year=f['example_year'],prior_scan=f['signal_url'],filing=f['policy_member'],archive=f['policy_archive'],priority=rank,**portfolio.get(k,{}))
        rows.append(row)
    if len(rows)!=len({r['ein'] for r in rows}) or len(portfolio)!=len(rows) or any('all_rows' not in r for r in rows):raise ValueError('Refresh portfolios.py first')
    order=['Open','Inquire','Monitor','Recheck','Research','Channel','Skip','Unresolved','Unreviewed']
    rows.sort(key=lambda r:(order.index(r['action']),-r['priority'],r['ein']))
    write('research-directory',rows)
    missing=[r for r in rows if not r['filing_domain']]
    csvout('website-recovery',missing,rows[0].keys())
    work=[r for r in rows if not r['next_review'] or r['next_review']<=today.isoformat()]
    fresh=sorted([r for r in work if not r['checked']],key=lambda r:-r['priority'])
    due=sorted([r for r in work if r['checked']],key=lambda r:(r['next_review'],-r['priority']))
    batch=(due[:5]+fresh+due[5:])[:25]
    csvout('research-next',batch,rows[0].keys())
    old=read('data/research-state.json',{})
    state={r['ein']:[r[k] for k in ('action','verified_source','deadline','finding')] for r in rows}
    changes=[dict(date=str(today),ein=r['ein'],organization=r['organization'],previous=old[r['ein']][0],current=r['action'],finding=r['finding'],url=r['verified_source']) for r in rows if r['ein'] in old and old[r['ein']]!=state[r['ein']]]
    if changes:
        with open('research-changes.jsonl','a') as f:
            for c in changes:f.write(json.dumps(c)+'\n')
    summary=dict(date=str(today),total=len(rows),source_checks=sum(bool(r['verified_source']) for r in rows),missing=len(missing),recovered=sum(bool(r['verified_source']) for r in missing),searched=sum(r['discovery']=='searched' for r in missing),candidates=sum(bool(r['candidate']) for r in missing),remaining=len(fresh),due=len(due),batch=len(batch),actions=dict(collections.Counter(r['action'] for r in rows)))
    print(summary)
    result=json.dumps([summary,rows],ensure_ascii=False).replace('<',r'\u003c')
    if Path('desk-template.html').exists():
        Path('funders.html').write_text(Path('desk-template.html').read_text().replace('/*PAYLOAD*/',result))
    Path('research-status.json').write_text(json.dumps(summary,indent=2))
    Path('data/research-state.json').write_text(json.dumps(state))
if __name__=='__main__':run()

"""Query full database by one or many cause keys, emitting quoted CSV."""
from tags import labels,mask,bits
import sqlite3,csv,argparse,sys
def query(db,keys,mode='awards',status=None,limit=100):
    m=mask(*set(keys))
    args=[m,m]
    where='(t.mask & ?) = ?'
    if status:
        where+=' and t.relevance=?'
        args.append(status)
    if mode=='awards':
        sql='''select t.mask,t.relevance,t.evidence,f.ein,f.name,f.period,a.recipient,a.recipient_ein,a.purpose,a.cash,a.noncash,f.archive,f.member,t.line
        from award_tags t cross join awards a using(filing,line) cross join filings f on f.id=t.filing'''
    elif mode=='uk':
        sql='select t.mask,t.relevance,t.evidence,t.id,t.funder,t.recipient,t.title,t.award_date,t.amount,t.currency,t.publisher,t.licence,t.url from uk_awards t'
    else:
        sql='select t.mask,t.relevance,t.evidence,o.id,o.title,o.agency,o.deadline,o.eligible from notice_tags t join '+('dated_calls' if mode=='current' else 'opportunities')+' o using(id)'
        if mode=='current':where+=" and o.instruments like '%G%'"
    return db.execute(sql+' where '+where+' limit ?',args+[limit])
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tags',nargs='*',help='All keys must match. See causes.tsv')
    parser.add_argument('--mode',choices=['awards','uk','notices','current'],default='awards')
    parser.add_argument('--status',choices=['direct','context','adjacent','place-review','restriction-review','other'])
    parser.add_argument('--limit',type=int,default=100)
    a=parser.parse_args()
    if set(a.tags)-bits.keys():parser.error('Unknown tag. See causes.tsv')
    rows=query(sqlite3.connect('file:watermelon.sqlite?mode=ro',uri=True),a.tags,a.mode,a.status,a.limit)
    w=csv.writer(sys.stdout)
    w.writerow(['tags']+[x[0] for x in rows.description[1:]])
    for r in rows:w.writerow([labels(r[0])]+["'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v for v in r[1:]])

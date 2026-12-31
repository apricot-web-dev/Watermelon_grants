"""Count each record once per cause. Build reusable filterable cause summary."""
import collections, csv
import tags
def summarize(db,source):
    summary=collections.Counter()
    statuses=collections.Counter()
    for m,r,n in db.execute('select mask,relevance,count(*) from '+source+' group by mask,relevance'):
        statuses[r]+=n
        if not m:summary['unclassified']+=n
        if m and m&(m-1):statuses['multi']+=n
        for tag,b in tags.bits.items():
            if m&b:
                summary[tag]+=n
                if m&1 and r=='direct':summary['direct_'+tag]+=n
    return summary,statuses
def coverage(db):
    hist,hs=summarize(db,'award_tags')
    fed,fs=summarize(db,'notice_tags')
    current,_=summarize(db,"(select * from dated_calls join notice_tags using(id) where instruments like '%G%')")
    rows=[]
    for name,label,_ in tags.rules+[('unclassified','Needs more information','')]:
        rows.append(dict(tag=name,cause=label,award_rows=hist[name],direct_palestine_awards=hist['direct_'+name],notices=fed[name],current_grant_candidates=current[name]))
    with open('cause-coverage.csv','w',newline='') as f:
        w=csv.DictWriter(f,rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    return rows,hs,fs

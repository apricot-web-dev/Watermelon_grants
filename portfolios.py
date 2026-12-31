"""Compute funder-wide metrics from the local history, independent of Palestine labels."""
import sqlite3,csv,collections,json
from pathlib import Path
from tags import labels
def run():
    db=sqlite3.connect('file:watermelon.sqlite?mode=ro',uri=True)
    out={}
    for row in csv.DictReader(open('funder-research.csv',encoding='utf-8-sig')):
        ein=row['ein']
        counts=collections.Counter()
        years=set()
        cash=0
        freq=collections.Counter()
        for period,m,n,amount in db.execute("""select f.period,t.mask,count(*),sum(a.cash) from filings f cross join awards a on f.id=a.filing cross join award_tags t on a.filing=t.filing and a.line=t.line where f.ein=? group by f.period,t.mask""",(ein,)):
            cash+=amount
            years.add(period[:4])
            freq[m]+=n
        for m,n in freq.items():
            for k in labels(m).split('|'):
                if k not in ('unclassified','palestine'):counts[k]+=n
        out[ein]=dict(all_rows=sum(freq.values()),all_cash=cash,periods=len(years),latest=max(years),top_causes=' · '.join(f'{k} ({n:,})' for k,n in counts.most_common(5)))
    p=Path('data/portfolios.json')
    p.with_suffix('.tmp').write_text(json.dumps(out));p.with_suffix('.tmp').replace(p)
    print(len(out),sum(r['all_rows'] for r in out.values()))
if __name__=='__main__': run()

"""Aggregate only direct references, preserving award currencies."""
from collections import defaultdict,Counter
from report import write
import csv
def summarize():
    with open('palestine-review.csv',encoding='utf-8-sig') as f:
        groups=defaultdict(list)
        for r in csv.DictReader(f):
            if r['relevance']=='direct':groups[r['ein']].append(r)
    result=[]
    for ein,rows in groups.items():
        last=max(rows,key=lambda x:x['period'])
        tags=Counter(t for r in rows for t in r['tags'].split('|') if t!='palestine')
        result.append(dict(filer=last['name'],ein=ein,form=last['form'],direct_rows=len(rows),latest_period=last['period'],cash_usd=sum(int(x['cash']) for x in rows),noncash_usd=sum(int(x['noncash']) for x in rows),other_causes='|'.join(t for t,n in tags.most_common()),example_recipient=last['recipient'],source_member=last['member'],source=last['url']))
    write('palestine-filers',sorted(result,key=lambda x:-x['direct_rows']))
if __name__=='__main__':summarize()

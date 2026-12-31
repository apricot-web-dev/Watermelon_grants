from pathlib import Path
import json, csv,sqlite3,collections,re
def targets():
    a=[r for r in csv.DictReader(open('funder-research.csv',encoding='utf-8-sig')) if not r['domain']]
    d=sqlite3.connect('file:watermelon.sqlite?mode=ro',uri=True)
    entries={x['ein']:dict(ein=x['ein'],name=x['organization'],city='',state='',past=[list(m) for m in d.execute("select website,max(period) from filings where ein=? and website like '%.%' group by website order by 2 desc",(x['ein'],))]) for x in a}
    for p in Path('data').glob('eo?.csv'):
        with p.open(errors='replace') as f:
            rows=csv.reader(f);next(rows)
            for row in rows:
                if row and row[0] in entries:
                    entries[row[0]].update(city=row[4],state=row[5],registered=row[1])
    return list(entries.values())
if __name__=='__main__':
    a=targets()
    Path('data/lookup.json').write_text(json.dumps(a))
    print(len(a),sum(bool(x['state']) for x in a))

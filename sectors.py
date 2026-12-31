"""Recipient context from the IRS business master file. Exact EIN only."""
import csv,sqlite3
from tags import bits
from fetch import DATA
from collect import connect
# Broad translations only. Do not infer geography, politics or open eligibility from sector.
codes=dict(A='arts',B='education',C='climate',D='animals',E='health',F='mental-health',G='health',
 H='research',J='enterprise',K='food',L='infrastructure',N='sports',O='children',P='community',
 R='rights',S='community',U='research',V='research',X='faith')
def setup(db):
    db.execute('create table if not exists sectors(ein text primary key,code text,bit integer) without rowid')
    def rows():
        for k in range(1,5):
            with (DATA/f'eo{k}.csv').open(encoding='utf-8-sig',errors='replace') as f:
                for r in csv.DictReader(f):
                    code=r['NTEE_CD'].strip().upper()
                    if code[:1] in codes and len(r['EIN'])==9:
                        yield r['EIN'],code,bits[codes[code[0]]]
    with db:
        db.execute('delete from sectors')
        db.executemany('insert or replace into sectors values(?,?,?)',rows())
    print(db.execute('select count(*) from sectors').fetchone())
def apply(db):
    if not db.execute("select 1 from sqlite_master where name='sectors'").fetchone():return
    # Use a sector only for rows without a specific cause. Preserve all Palestine matches.
    db.execute("""update award_tags set mask=t.mask | s.bit, evidence=coalesce(t.evidence||' · ','')||'Recipient NTEE '||s.code
    from award_tags t cross join awards a using(filing,line) cross join sectors s on s.ein=a.recipient_ein
    where t.mask in (0,1) and a.recipient_ein!='' and award_tags.filing=t.filing and award_tags.line=t.line""")
if __name__=='__main__':setup(connect())

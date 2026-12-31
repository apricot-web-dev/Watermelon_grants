"""Second pass for known aliases, overlapping causes and conservative review flags."""
import tags
import csv,re
from pathlib import Path
from tags import bits,mask
with Path(__file__).with_name('recipients.tsv').open(encoding='utf-8') as recipients:
    roster={ein:(name,mask(*causes.split(','))) for ein,name,causes in csv.reader(recipients,delimiter='\t')}
def enrich(db):
    # Tag restricted notices separately, even if Palestine also appears in the text.
    restriction=re.compile(r'(?:restrict|prohibit|ineligible|exclud|none of the funds|no funds|may not|shall not|not eligible).{0,320}(?:unrwa|palestin|gaza)|(?:unrwa|palestin|gaza).{0,120}(?:none of the funds|prohibited|not eligible|ineligible)',re.I|re.S)
    for key,desc,elig in db.execute('select id,description,eligible from tagged_notices where mask&1'):
        if restriction.search((desc or '')+' '+(elig or '')):
            db.execute("update notice_tags set relevance='restriction-review' where id=?",(key,))
    db.execute('create temp table if not exists roster(ein text primary key, name text, extra integer)')
    db.executemany('insert or replace into roster values(?,?,?)',((k,*v) for k,v in roster.items()))
    for i,j,ein,name,extra in db.execute("select a.filing,a.line,r.ein,r.name,r.extra from awards a cross join roster r on a.recipient_ein=r.ein where a.recipient_ein!=''"):
        db.execute("update award_tags set mask=mask|1|?,relevance='direct',evidence=? where filing=? and line=?",(extra,'EIN '+ein+' · '+name,i,j))
    # Match names even on private foundation filings with no recipient EIN.
    for i,j,r,p in db.execute('select a.filing,a.line,a.recipient,a.purpose from award_tags t cross join awards a using(filing,line) where t.mask&1'):
        text=(r+' '+p).lower()
        add=0
        for term,names in [('7amleh',['digital-rights','rights']),('visualizing palestine',['data','media']),('palestine legal',['rights','legal']),('tech for palestine',['advocacy','technology']),('palestine children',['children','humanitarian']),('gaza soup kitchen',['food','humanitarian']),('unrwa',['displacement','humanitarian'])]:
            if term in text:add|=mask(*names)
        if add: db.execute('update award_tags set mask=mask|? where filing=? and line=?',(add,i,j))
if __name__=='__main__':
    from collect import connect
    db=connect()
    with db:
        db.execute('begin immediate')
        enrich(db)

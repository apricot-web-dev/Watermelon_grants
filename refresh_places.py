"""Recheck existing Palestine tags without changing source awards or other causes."""
import tags
from collect import connect

def run(db):
    changed=[]
    for i,j,r,p,e,f in db.execute("""select a.filing,a.line,a.recipient,a.purpose,a.recipient_ein,f.name
        from award_tags t cross join awards a using(filing,line) cross join filings f on f.id=a.filing
        where t.mask&1"""):
        if tags.classify(r,p,e,f)[2]=='US place name':
            changed.append((i,j))
    with db:
        db.executemany("""update award_tags set mask=mask & ~1, relevance='place-review',
            evidence='US place name' where filing=? and line=?""",changed)
    print('US place-only awards removed from Palestine results',len(changed),flush=True)

if __name__=='__main__':
    run(connect())

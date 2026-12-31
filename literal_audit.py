"""Reconcile truncated spellings after the initial dictionary release."""
from collect import connect
import tags
def audit(db):
    n=0
    for lo in range(0,db.execute('select max(id) from filings').fetchone()[0]+1,50000):
        with db:
            db.execute('begin immediate')
            rows=db.execute("""select a.filing,a.line,a.recipient,a.purpose,t.mask from awards a cross join award_tags t using(filing,line)
              where a.filing between ? and ? and (a.recipient like '%palestin%' or a.purpose like '%palestin%' or a.recipient like '%palenst%' or a.purpose like '%palenst%') and (t.mask&1)=0""",(lo,lo+49999))
            for i,j,r,p,m in rows:
                x,status,e=tags.classify(r,p)
                if x&1:
                    db.execute('update award_tags set mask=?,relevance=?,evidence=? where filing=? and line=?',(x|m,status,e,i,j))
                    n+=1
    print(n,'recovered')
if __name__=='__main__':
    d=connect()
    with d:
        d.execute('begin immediate')
        tags.tag_notices(d)
    audit(d)

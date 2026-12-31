"""Search all IRS payments, rank funders or find shared recipients by EIN."""
import argparse,sqlite3,csv,sys
def search(db,term,mode,limit):
    if mode=='peers':
        return db.execute("""with recipients as
          (select distinct recipient_ein from history where ein=? and length(recipient_ein)=9 and recipient_ein!='000000000')
          select ein,max(name) name,count(distinct recipient_ein) shared_recipients,count(*) reported_rows,sum(cash) cash
          from history join recipients using(recipient_ein) where ein!=?
          group by ein order by shared_recipients desc limit ?""",(term,term,limit))
    where="(ein=? or recipient_ein=?)" if term.isdigit() else "(recipient like ? escape '!' or purpose like ? escape '!')"
    q=term if term.isdigit() else '%'+term.replace('!','!!').replace('%','!%').replace('_','!_')+'%'
    if mode=='funders':
        sql='select ein,max(name) name,count(*) reported_rows,sum(cash) cash,max(period) latest_period from history where '+where+' group by ein order by reported_rows desc,cash desc'
    else:
        sql='select ein,name,period,recipient,cash,noncash,purpose,archive,member,line from history where '+where+' order by cash desc'
    return db.execute(sql+' limit ?',(q,q,limit))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('term')
    p.add_argument('--mode',choices=['awards','funders','peers'],default='funders')
    p.add_argument('--limit',type=int,default=30)
    args=p.parse_args()
    rows=search(sqlite3.connect('file:watermelon.sqlite?mode=ro',uri=True),args.term,args.mode,args.limit)
    writer=csv.writer(sys.stdout)
    writer.writerow([col[0] for col in rows.description])
    writer.writerows(rows)

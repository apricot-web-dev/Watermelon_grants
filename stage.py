"""Parse independently into temporary shards before one transactional merge per ZIP."""
from collect import *
import concurrent.futures as cf

def stage(p):
    dest=DATA/(p.stem+'.sqlite')
    d=connect(dest)
    try:
        ingest(d,p)
        if d.execute("select count(*) from awards").fetchone()!=d.execute("select count(*) from award_tags").fetchone():
            with d: tags.tag_awards(d)
    finally: d.close()
    return dest

def merge(db,path):
    db.execute('attach database ? as part',(str(path),))
    try:
        with db:
            db.execute("begin immediate")
            # Preserve the most recent return for each filer, period and form.
            db.execute('''create temp table chosen as select s.id sid, f.id oldid
                from part.filings s left join main.filings f using(ein,period,form)
                where f.id is null or (s.stamp,s.member)>(f.stamp,f.member)''')
            db.execute('delete from main.awards where filing in (select oldid from chosen where oldid is not null)')
            db.execute('delete from main.filings where id in (select oldid from chosen where oldid is not null)')
            offset=db.execute('select coalesce(max(id),0) from main.filings').fetchone()[0]
            db.execute('insert into main.filings select id+?,ein,name,period,form,stamp,archive,member,website from part.filings join chosen on sid=id',(offset,))
            db.execute('insert into main.awards select filing+?,line,recipient,recipient_ein,purpose,cash,noncash from chosen join part.awards on sid=filing',(offset,))
            db.execute('insert into main.award_tags select filing+?,line,mask,relevance,evidence from chosen join part.award_tags on sid=filing',(offset,))
            db.execute('insert or ignore into main.imports select * from part.imports')
            db.execute('drop table chosen')
    finally: db.execute('detach database part')
    path.unlink()
    print('merged',path,flush=True)

if __name__=='__main__':
    db=connect()
    files=[p for p in sorted(DATA.rglob('*.zip')) if ('TEOS' in p.name or p.name.startswith('download990xml_')) and not db.execute('select 1 from imports where archive=?',(p.name,)).fetchone() and any(p.name.startswith(x) for x in sys.argv[1:] or [''])]
    with cf.ProcessPoolExecutor(4) as pool:
        jobs=[pool.submit(stage,p) for p in files]
        for j in cf.as_completed(jobs):
            if j.exception(): print('FAILED',j.exception(),flush=True)
            else: merge(db,j.result())
    sys.exit(any(j.exception() for j in jobs))

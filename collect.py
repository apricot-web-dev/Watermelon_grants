import tags
"""Local, resumable IRS and Grants.gov importer. Python 3.9+, no dependencies."""
import subprocess,zlib
import sqlite3, zipfile, re, sys, datetime, html
from pathlib import Path
from xml.etree import ElementTree as ET
from fetch import DATA

def connect(path='watermelon.sqlite'):
    db=sqlite3.connect(path,timeout=180)
    db.executescript("""
    pragma journal_mode=wal;
    pragma synchronous=normal;
    pragma cache_size=-100000;
    create table if not exists imports(archive text primary key, files integer, imported text default current_timestamp);
    create table if not exists filings(id integer primary key,ein text,name text,period text,form text,stamp text,archive text,member text,website text,unique(ein,period,form));
    create table if not exists awards(filing integer, line integer, recipient text, recipient_ein text, purpose text,cash integer,noncash integer,primary key(filing,line)) without rowid;
    create table if not exists opportunities(id text primary key,title text,agency text,posted text,deadline text,archive_date text,floor integer,ceiling integer,eligible text,instruments text,description text,source text);
    create view if not exists history as select f.*,a.line,a.recipient,a.recipient_ein,a.purpose,a.cash,a.noncash from filings f join awards a on f.id=a.filing;
    create view if not exists dated_calls as select * from opportunities where posted<=date('now') and deadline>=date('now') and (archive_date is null or archive_date>=date('now'));
    """)
    tags.schema(db)
    return db

def content(node,path):
    return (node.findtext(path) or '').strip()

def filing(db,raw,archive,member):
    pf=b'<IRS990PF' in raw
    if not pf and b'<IRS990ScheduleI' not in raw: return
    # Parse only the header and relevant schedule, skipping unrelated attachments.
    head=ET.fromstring(raw[raw.index(b'<ReturnHeader'):raw.index(b'</ReturnHeader>')+15])
    ein=content(head,'Filer/EIN')
    form=content(head,'ReturnTypeCd')
    period=content(head,'TaxPeriodEndDt')
    stamp=content(head,'ReturnTs')
    if not ein or not period: raise ValueError(member)
    row=db.execute('select id,stamp,member from filings where ein=? and period=? and form=?',(ein,period,form)).fetchone()
    if row and (row[1],row[2])>=(stamp,member): return
    if row:
        db.execute('delete from awards where filing=?',(row[0],))
    name=content(head,'Filer/BusinessName/BusinessNameLine1Txt')
    site=re.search(rb'<WebsiteAddressTxt>([^<]+)',raw)
    key=db.execute('insert or replace into filings values(null,?,?,?,?,?,?,?,?)',(ein,name,period,form,stamp,archive,member,html.unescape(site[1].decode()) if site else '')).lastrowid
    tag=b'GrantOrContributionPdDurYrGrp' if pf else b'RecipientTable'
    start=raw.find(b'<IRS990PF' if pf else b'<IRS990ScheduleI')
    end=raw.find(b'</IRS990PF>' if pf else b'</IRS990ScheduleI>',start)
    def rows():
        for line,m in enumerate(re.finditer(b'<'+tag+rb'\b[^>]*(?<!/)>.*?</'+tag+b'>',raw[start:end],re.S),1):
            g=ET.fromstring(m[0])
            recipient=content(g,'RecipientBusinessName/BusinessNameLine1Txt')
            if not recipient: continue
            cash=int(content(g,'Amt' if pf else 'CashGrantAmt') or 0)
            other=int(content(g,'NonCashAssistanceAmt') or 0)
            if cash<=0 and other<=0: continue
            purpose=content(g,'GrantOrContributionPurposeTxt' if pf else 'PurposeOfGrantTxt')
            yield key,line,recipient,content(g,'RecipientEIN'),purpose,cash,other
    db.executemany('insert into awards values(?,?,?,?,?,?,?)',rows())

def federal(db,z,file):
    db.execute('delete from opportunities')
    def iso(s):
        if not s: return None
        return datetime.datetime.strptime(s,'%m%d%Y').date().isoformat()
    with z.open(file) as stream:
        for _,el in ET.iterparse(stream):
            if 'OpportunitySynopsisDetail_' not in el.tag: continue
            def get(tag):
                return ' | '.join((x.text or '').strip() for x in el.findall('{*}'+tag)) or None
            db.execute('insert into opportunities values(?,?,?,?,?,?,?,?,?,?,?,?)',
               (get('OpportunityID'),get('OpportunityTitle'),get('AgencyName'),iso(get('PostDate')),iso(get('CloseDate')),iso(get('ArchiveDate')),get('AwardFloor'),get('AwardCeiling'),get('AdditionalInformationOnEligibility') or get('EligibleApplicants'),get('FundingInstrumentType'),get('Description'),z.filename))
            el.clear()
    if not db.execute('select 1 from opportunities').fetchone(): raise ValueError('empty feed')

def members(z,files):
    if not any(i.compress_type==9 for i in z.infolist()):
        for f in files: yield f,z.read(f)
        return
    # Info-ZIP supports Deflate64. Verify the stream against each ZIP directory entry.
    with subprocess.Popen(['unzip','-p',z.filename],stdout=subprocess.PIPE) as proc:
        for info in z.infolist():
            data=proc.stdout.read(info.file_size)
            if len(data)!=info.file_size or zlib.crc32(data)!=info.CRC:
                raise ValueError('ZIP length or CRC mismatch: '+info.filename)
            if info.filename.lower().endswith('.xml'): yield info.filename,data
        if proc.stdout.read(1): raise ValueError('unexpected trailing data')
        # Some IRS ZIP64 archives trigger Info-ZIP's trailing directory error
        # after every entry has passed both byte length and CRC verification.
        if proc.wait() not in (0,1,2,3): raise ValueError('unzip failed')

def ingest(db,p):
    if db.execute('select 1 from imports where archive=?',(p.name,)).fetchone(): return
    print('reading',p,flush=True)
    with db,zipfile.ZipFile(p) as z:
        files=[f for f in z.namelist() if f.lower().endswith('.xml')]
        if not files: raise ValueError('no XML')
        if p.name.startswith('GrantsDB'):
            federal(db,z,files[0])
            tags.tag_notices(db)
        else:
            start=db.execute('select coalesce(max(id),0) from filings').fetchone()[0]
            for f,raw in members(z,files): filing(db,raw,p.name,f)
            tags.tag_awards(db,start+1)
        db.execute('insert into imports(archive,files) values(?,?)',(p.name,len(files)))
    print('imported',len(files),'files',db.execute('select count(*) from awards').fetchone(),flush=True)

if __name__=='__main__':
    db=connect()
    errors=[]
    for p in sorted(DATA.glob('GrantsDB*.zip'))[-1:]+sorted(DATA.glob('*TEOS*.zip')):
        try: ingest(db,p)
        except Exception as e:
            print('failed',p,repr(e),flush=True)
            errors.append(p)
    sys.exit(bool(errors))

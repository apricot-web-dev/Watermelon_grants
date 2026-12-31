import unittest,tempfile,zipfile
from stage import connect,ingest,merge,Path
from report import signal
from search import search
def sample(stamp,amount):
    return f"""<Return><ReturnHeader><Filer><EIN>123456789</EIN><BusinessName><BusinessNameLine1Txt>Test</BusinessNameLine1Txt></BusinessName></Filer><ReturnTs>{stamp}</ReturnTs><TaxPeriodEndDt>2024-12-31</TaxPeriodEndDt><ReturnTypeCd>990PF</ReturnTypeCd></ReturnHeader><IRS990PF><GrantOrContributionPdDurYrGrp/><GrantOrContributionPdDurYrGrp><RecipientBusinessName><BusinessNameLine1Txt>A &amp; B</BusinessNameLine1Txt></RecipientBusinessName><Amt>{amount}</Amt></GrantOrContributionPdDurYrGrp><GrantOrContriApprvForFutGrp><Amt>500</Amt></GrantOrContriApprvForFutGrp></IRS990PF></Return>"""
class Test(unittest.TestCase):
    def test_signal(self):
        for s in ['East Palestine Lodge','Gazaille','Palestine TX','New Palestine']:self.assertFalse(signal(s))
        for s in ['Gaza','Palestinian children','فلسطين']: self.assertTrue(signal(s))
    def test_amendments(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=connect(':memory:')
            for n in [1,3,2]:
                z=Path(tmp)/f'{n}.zip'
                with zipfile.ZipFile(z,'w') as file:file.writestr('x.xml',sample(n,n*10))
                p=Path(tmp)/'db.sqlite'
                shard=connect(p)
                ingest(shard,z)
                ingest(shard,z)
                shard.close()
                merge(d,p)
            self.assertEqual(d.execute('select recipient,cash from history').fetchall(),[('A & B',30)])
            self.assertEqual(search(d,'A & B','funders',1).fetchone()[3],30)

class TagTests(unittest.TestCase):
    def test_case(self):
        import tags
        from filter import query
        for s in ['Palestine','West Bank','Gazan','Palestinians','فلسطينية','غزة','7amleh','Ramallah','Palestini','PALENSTINE','UNRWA']:
            self.assertTrue(tags.classify(s,'')[0]&1,s)
        self.assertEqual(tags.classify('East Palestine Lodge','')[1],'place-review')
        self.assertEqual(tags.classify('Gazaille','')[0],0)
        self.assertEqual(tags.classify('Tech for Palestine','digital rights and advocacy')[1],'direct')
        self.assertEqual(tags.classify('open source software','')[1],'adjacent')
        self.assertEqual(tags.classify('unknown','general support')[0],0)
        self.assertEqual(tags.classify('unknown','','993441367')[1],'direct')
        self.assertEqual(tags.notice('Learning','education','Gaza','')[1],'context')
        self.assertEqual(tags.notice('Research','incidental machine learning','', '')[1],'other')
        self.assertEqual(tags.classify('unknown','','','Gaza Foundation')[1],'context')
        db=connect(':memory:')
        with tempfile.TemporaryDirectory() as tmp:
            z=Path(tmp)/'example.zip'
            with zipfile.ZipFile(z,'w') as file:file.writestr('example.xml',sample(1,123).replace('A &amp; B','Palestinian refugee education and digital rights'))
            ingest(db,z)
            self.assertEqual(len(query(db,['palestine','education','digital-rights','displacement']).fetchall()),1)
            self.assertEqual(len(query(db,['palestine','climate']).fetchall()),0)
            self.assertEqual(db.execute('select count(*) from award_causes').fetchone()[0],5)
            db.execute('delete from awards')
            self.assertEqual(db.execute('select count(*) from award_tags').fetchone()[0],0)
    def test_restriction(self):
        import tags,enhance
        d=connect(':memory:')
        d.execute("insert into opportunities(id,title,description) values('x','Example','Funding restrictions for UNRWA. None of the funds may be transferred.')")
        tags.tag_notices(d)
        enhance.enrich(d)
        self.assertEqual(d.execute('select relevance from tagged_notices').fetchone()[0],'restriction-review')

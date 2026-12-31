import unittest,datetime
from pipeline import plan,valid,evidence
from candidates import get_candidates
class TestPipeline(unittest.TestCase):
    def test_window(self):
        now=datetime.date(2026,12,31)
        r=dict(date='2026-12-30',action='Open',deadline='2026-12-30')
        self.assertEqual(plan({},r,now)[0],'Recheck')
        r.update(deadline='2027-01-10')
        self.assertEqual(plan({},r,now)[0],'Open')
        self.assertEqual(plan({},r,now+datetime.timedelta(days=8))[0],'Recheck')
    def test_identity(self):
        with self.assertRaises(ValueError):valid(dict(action='Open',identity='Unknown',url=''))
        self.assertTrue(evidence())
    def test_directory(self):
        self.assertEqual(get_candidates(dict(name='Family foundation',past=[]),dict(hits=[dict(url='https://www.causeiq.com/abc',name=True,city=True,ein=True)])),[])

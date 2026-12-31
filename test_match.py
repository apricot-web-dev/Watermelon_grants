import unittest
from unittest.mock import patch
import match

class MatcherTests(unittest.TestCase):
    def test_reader(self):
        p=match.Page()
        p.feed('<nav>Donate</nav><script>arts</script><h1>Palestinian youth</h1><p>music</p>')
        self.assertEqual(p.content(),'Palestinian youth music')
        self.assertTrue({'arts','children'}<=match.topics(p.content()))
    def test_private(self):
        for url in ['http://127.0.0.1','http://169.254.169.254','file:///etc/passwd','https://example.org:9000']:
            with self.assertRaises(ValueError):
                match.target(url)
    def test_service_area_and_expiry(self):
        def results(area,date):
            return [r['name'] for r in match.rank({'heritage'},area,date)]
        name='HUMANITIES COUNCIL OF WASHINGTON DC'
        self.assertIn(name,results('DC','2026-12-31'))
        self.assertNotIn(name,results('','2026-12-31'))
        self.assertNotIn(name,results('DC','2027-02-18'))
    def test_arts(self):
        r=match.rank({'children','arts'},today='2026-12-31')
        self.assertIn('Hishmeh',r[0]['name'])
        self.assertEqual(r[0]['action'],'Inquire')

class GeographyTests(unittest.TestCase):
    def test_places(self):
        from tags import classify
        for r in ['City of Palestine','Palestine, TX','East Palestine, Ohio','New Palestine, Indiana','Palestine Wheatley School District']:
            self.assertFalse(classify(r,'')[0]&1,r)
        self.assertTrue(classify('Houston Palestine Film Festival','')[0]&1)
        self.assertTrue(classify('City of Palestine','Emergency relief for Gaza')[0]&1)
    def test_directory_exclusions(self):
        from us_places import EXCLUDED_FUNDERS
        for row in match.rows('research-directory.csv'):
            self.assertNotIn(row['ein'],EXCLUDED_FUNDERS)
            self.assertNotEqual(row['example'].lower(),'city of palestine')

import json
import unittest
from build_report import build, ROOT


class Companion(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/'examples/interactive.json').read_text())
        self.data['companion']=self.data.pop('companions')[-1]
        self.rows=self.data['companion']['meetings']

    def test_boundary_and_privacy(self):
        self.rows[0]['markedTurns']=14
        self.rows.append(self.rows[0].copy())
        html=build(self.data,system_fonts=True)
        self.assertIn('一起开了 3 场会',html)
        self.assertNotIn('markedTurns',html)
        self.rows[0]['markedTurns']=13
        self.rows.pop()
        self.assert_hidden()

    def assert_hidden(self):
        html=build(self.data,system_fonts=True)
        self.assertNotIn('和你一起的人',html)
        self.assertNotIn('小满',html)

    def test_unmarked(self):
        for field in ('selfMarked','partnerMarked'):
            self.rows[0][field]=False
            self.assert_hidden()
            self.rows[0][field]=True

    def test_dates(self):
        for source in self.data['sources']:
            source['date']='2026.07.08'
        self.assert_hidden()

    def test_anonymous(self):
        self.data['companion']['alias']='Speaker 1'
        self.assert_hidden()

    def test_multiple_qualified_people_only(self):
        person=self.data.pop('companion')
        self.data['companions']=[person,person,dict(person,alias='小乔'),
                                 dict(person,alias='小雨',meetings=self.rows[:2])]
        html=build(self.data,system_fonts=True)
        payload=json.loads(html.split('<script id="report-data" type="application/json">')[1].split('</script>')[0])
        self.assertEqual([p['alias'] for p in payload['partners']],['小满','小乔'])
        self.assertNotIn('小雨',html)

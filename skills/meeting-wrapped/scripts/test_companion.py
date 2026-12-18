import json
import unittest
from build_report import build, ROOT


class Companion(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/'examples/interactive.json').read_text())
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

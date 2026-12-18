import json
import unittest
from build_report import ROOT, build, with_todos


class Delivery(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/'examples/interactive.json').read_text())
        self.data['metrics'][2]['value']='0'
        self.item=dict(id='private-id',adoption_status='accepted',completed=True)
        self.page=dict(action_items=[self.item],has_more=False,total_count=1,recommended_count=9)

    def test_unknown(self):
        with self.assertRaisesRegex(ValueError,'Unverified zero'):build(self.data)
        for page in [{},dict(self.page,has_more=True),dict(self.page,total_count=2)]:
            with self.assertRaises(ValueError):with_todos(self.data,page)

    def test_verified_zero(self):
        data=with_todos(self.data,dict(self.page,action_items=[],total_count=0))
        self.assertEqual([m['value'] for m in data['metrics'][-2:]],['0','0'])

    def test_overlap(self):
        pages=[dict(self.page,has_more=True,total_count=2),
               dict(self.page,total_count=2,action_items=[self.item,dict(self.item,id='second',completed=False)])]
        self.assertEqual([m['value'] for m in with_todos(self.data,pages)['metrics'][-2:]],['2','1'])
        self.assertNotIn('private-id',build(self.data,system_fonts=True,todo_pages=pages))

    def test_scenes(self):
        fs=self.data['persona']['facets']
        fs.append(fs[0])
        with self.assertRaisesRegex(ValueError,'Repeated scene'):build(self.data,todo_pages=self.page)

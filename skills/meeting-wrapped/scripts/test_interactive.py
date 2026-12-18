import json
import unittest
from build_report import ROOT, build, group_progress


class InteractiveTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/'examples/interactive.json').read_text(encoding='utf-8'))
        self.p=self.data['persona']

    def render(self):
        return build(self.data,system_fonts=True)

    def test_recover(self):
        code=self.p.pop('code')
        self.p['axes'].reverse()
        self.assertIn('"code":"'+code+'"',self.render())

    def test_reason_in_static_view(self):
        self.p['axes'].pop()
        summary=self.render().split('id="report-content"')[0]
        self.assertIn('J/P 缺少',summary)
        self.assertIn('N '+self.p['axes'][1]['title'],summary)

    def test_conflicting_choices(self):
        ev=self.p['axes'][0]['evidence']
        ev.append(dict(ev[0],choice=dict(ev[0]['choice'],side='I')))
        self.assertIn('E/I 两种做法',self.render())

    def test_role_bound(self):
        self.p['axes'][0]['evidence'][0]['choice']['roleBound']=True
        self.assertIn('职责要求',self.render())

    def test_absent_persona(self):
        self.data.pop('persona')
        self.assertIn('没有提供可核对的个人发言分析',self.render())

    def test_quote(self):
        self.data['myQuotes'][0]['text']='改写后不再是原话'
        with self.assertRaisesRegex(ValueError,'Personal quote'):
            self.render()

    def test_recall(self):
        self.data['recall'][1]['answer']=2
        with self.assertRaisesRegex(ValueError,'Recall options'):
            self.render()

    def test_progress(self):
        report=group_progress(self.data)
        self.assertEqual(len(report['progress'][0]['steps']),2)
        self.assertEqual(report['echoes'],[])
        self.data['echoes'][0]['after']['sourceIds']=['demo-3']
        self.assertEqual(len(group_progress(self.data)['echoes']),1)

    def test_legacy_milestones(self):
        for m in self.data['milestones']:
            del m['theme']
        report=group_progress(self.data)
        self.assertEqual(report['progress'][-1]['title'],'其他关键进展')
        self.assertEqual(report['progress'][-1]['steps'][0]['task'],self.data['milestones'][1]['task'])
        self.data['themes']=[]
        self.assertEqual(len(group_progress(self.data)['progress'][0]['steps']),2)

    def test_calendar_counts(self):
        self.data['rhythm']['dailyStarts'][0]['count']+=1
        with self.assertRaisesRegex(ValueError,'dailyStarts'):
            self.render()

    def test_calendar_duplicate(self):
        days=self.data['rhythm']['dailyStarts']
        days.append(days[0])
        with self.assertRaisesRegex(ValueError,'Duplicate dailyStarts'):
            self.render()

    def test_recall_needs_source_match(self):
        self.data['recall'][0]['eventExcerpt']='这次讨论并没有说过这段话。'
        with self.assertRaisesRegex(ValueError,'dated source'):
            self.render()

    def test_no_recall_without_evidence(self):
        for q in self.data['recall']:
            q.pop('eventExcerpt')
        self.assertIn('"recall":[]',self.render())

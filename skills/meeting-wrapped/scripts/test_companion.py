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
        self.rows[0]['markedTurns']=2
        self.rows.pop()
        self.data['companion'].pop('memory')
        self.rows[0].update(selfMarked=False,selfIdentified=True)
        self.assertIn('一起开了 3 场会',build(self.data,system_fonts=True))
        self.rows.pop()
        self.assertIn('一起开了 2 场会',build(self.data,system_fonts=True))

    def assert_hidden(self):
        html=build(self.data,system_fonts=True)
        self.assertNotIn('和你一起的人',html)
        self.assertNotIn('小满',html)

    def test_unmarked(self):
        self.rows.pop()
        for field in ('selfMarked','partnerMarked'):
            self.rows[0][field]=False
            self.assert_hidden()
            self.rows[0][field]=True

    def test_dialogue_gate(self):
        from build_report import companion_card
        data=json.loads((ROOT/'examples/interactive.json').read_text())
        pair=data['companions'][0]
        pair.pop('dialogues',None)
        sources={s['id']:s for s in data['sources']}
        self.assertEqual(companion_card(pair,sources)['dialogue'][1]['name'],pair['alias'])
        for patch in [dict(verified=False),dict(shareable=False),dict(first='partner'),
                      dict(sourceId='missing'),dict(partner='改写内容')]:
            changed=dict(pair,dialogue=dict(pair['dialogue'],**patch))
            self.assertIsNone(companion_card(changed,sources)['dialogue'])

    def test_rank_by_exchange_and_separate_meeting_time(self):
        data=json.loads((ROOT/'examples/interactive.json').read_text())
        data['companions'].reverse()
        del data['companions'][0]['meetings'][0]['exchange']
        html=build(data,system_fonts=True)
        people=json.loads(html.split('<script id="report-data" type="application/json">')[1].split('</script>')[0])['partners']
        self.assertEqual([(x['unit'],x['rank'],x['frequency']) for x in people],[('场',1,3)]*4)
        people.sort(key=lambda x:-x['stats'].get('replies',0))
        self.assertEqual(people[-1]['stats'],{'shared':10500})
        self.assertEqual(people[0]['stats']['seconds'],1620)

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
                                 dict(person,alias='小雨',meetings=self.rows[:1])]
        html=build(self.data,system_fonts=True)
        payload=json.loads(html.split('<script id="report-data" type="application/json">')[1].split('</script>')[0])
        self.assertEqual([p['alias'] for p in payload['partners']],['小满','小乔'])
        self.assertNotIn('小雨',html)

    def test_original_label_and_single_day(self):
        first=self.data.pop('companion')
        first['alias']='擅改称呼'
        first['personKey']=1
        for row in first['meetings']:
            row.update(markedName='River',moment='两人比较了两种找反馈的方法。')
        second=dict(personKey=2,meetings=[dict(first['meetings'][0],markedName='小江')])
        other=dict(first,personKey=3)
        self.data['companions']=[first,second,other]
        html=build(self.data,system_fonts=True)
        data=json.loads(html.split('<script id="report-data" type="application/json">')[1].split('</script>')[0])
        self.assertEqual([p['alias'] for p in data['partners']],['River','River'])
        self.assertEqual(data['encounters'][0]['alias'],'小江')
        self.assertIn('找反馈',data['partners'][0]['moments'][0])
        self.assertNotIn('擅改称呼',html)
        self.assertNotIn('personKey',html)
        second['meetings'][0].pop('moment')
        second['topic']='两套方案'
        html=build(self.data,system_fonts=True)
        data=json.loads(html.split('<script id="report-data" type="application/json">')[1].split('</script>')[0])
        self.assertEqual(data['encounters'][0]['count'],1)
        self.assertEqual(data['encounters'][0]['moments'],['两套方案'])
        self.data['companions']=[second]
        self.assertNotIn('小江',build(self.data,system_fonts=True))

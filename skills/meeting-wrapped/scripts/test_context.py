import json
import unittest
from build_report import build, ROOT
from context_index import index


class ContextReview(unittest.TestCase):
    def setUp(self):
        self.d=dict(id='a',transcript_segments=[dict(id=str(i),text='没有关键词') for i in range(9)])
        self.m=dict(id='m',status='active',category='interesting',source_segment_ids=['2'],sensitivity='low',content='私有概括')

    def test_no_memory(self):
        self.assertEqual([x['index'] for x in index(self.d)['review']],[0,3,6,1,4,7,2,5,8])

    def test_index(self):
        self.d['memories']=[self.m,self.m,dict(self.m,id='x',source_segment_ids=['6'],sensitivity='medium'),
                            dict(self.m,id='y',deleted_at='date'),dict(self.m,id='z',source_conversation_id='b')]
        result=index(self.d)
        self.assertEqual(result['memoryCounts'],dict(linked=1,restricted=1,inactive=1,otherJournal=1))
        self.assertEqual(result['review'][0]['index'],2)
        self.assertNotIn(6,[row['index'] for row in result['review']])
        self.assertNotIn('私有概括',str(result))
        self.assertNotIn('没有关键词',str(result))

    def test_voice_only(self):
        d=json.loads((ROOT/'examples/interactive.json').read_text())
        q=d['voiceExtras'][0]
        q['text']='这句话的前半段只有和后半段放在一起才能读懂，所以我想把这个小故事从开头一直讲到最后。'
        d['sources'][-1]['excerpt']+=q['text']
        d.pop('myQuotes')
        html=build(d,system_fonts=True)
        payload=json.loads(html.split('<script id="report-data" type="application/json">')[1].split('</script>')[0])
        self.assertEqual(payload['voiceExtras'][0]['text'],q['text'])
        self.assertNotIn('myQuotes',payload)
        self.assertNotIn('invites',payload['reflections'])
        q['text']='换了一个意思'
        with self.assertRaisesRegex(ValueError,'Personal quote'):
            build(d,system_fonts=True)

    def test_duplicates(self):
        d=json.loads((ROOT/'examples/interactive.json').read_text())
        d['voiceExtras']=[d['myQuotes'][0]]
        with self.assertRaisesRegex(ValueError,'Repeated'):
            build(d,system_fonts=True)

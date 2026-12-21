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


class SummaryScan(unittest.TestCase):
    def test_full_scan_joins_local_speaker_then_stable_person(self):
        people={}
        def record(jid,label,pid,name='小林',segment_pid=None):
            return index(dict(id=jid,speaker_summary={'speakers':[
                dict(speaker=label,name=name,person_id=pid),
                dict(speaker='SPEAKER_03',name='我',is_user=True,person_id=None)]},
                transcript_segments=[dict(speaker=label,speaker_id=1,speaker_source='volcengine_file',
                    person_id=segment_pid,text='小林，今天怎么样？'),
                    dict(speaker='SPEAKER_03',text='好。')]),people)['speakerReview']['bindings']
        self.assertEqual(record('a','SPEAKER_01',None)[0]['kind'],'selfHint')
        b=record('b','SPEAKER_01','private-1')
        c=record('c','SPEAKER_09','private-1','别名')
        self.assertEqual(b[0]['indices'],[0])
        self.assertEqual(b[0]['personKey'],c[0]['personKey'])
        self.assertNotEqual(b[0]['personKey'],record('d','SPEAKER_01','private-2')[0]['personKey'])
        self.assertTrue(record('e','SPEAKER_01','private-1',segment_pid='different')[0]['conflict'])
        self.assertEqual(len(record('f','SPEAKER_01','private-1','发言者 1')),1)
        self.assertNotIn('小林',str(b))
        self.assertNotIn('private-1',str(b))

    def test_app_and_api_self_labels(self):
        for label, flag, expected in [('我',True,'selfHint'),('你',True,'selfHint'),
                ('Tester（你）',True,'selfHint'),('Tester (你)',False,'checkSelf'),
                ('Tester',True,'checkSelf'),('Other（你）',True,'checkSelf')]:
            journal=dict(id='j',speaker_summary=dict(speakers=[
                dict(speaker='S',name=label,is_user=flag,person_id='p')]),
                transcript_segments=[dict(speaker='S',text='你说呢'),dict(speaker='S',speaker_display_name='Tester（你）',text='好')])
            review=index(journal,account_name='Tester')['speakerReview']
            self.assertEqual(review['bindings'][0]['kind'],expected)
            self.assertEqual(review['selfDisplayIndices'],[1])


class VoiceReview(unittest.TestCase):
    def test_edit_and_account(self):
        from build_report import apply_account
        d=json.loads((ROOT/'examples/interactive.json').read_text())
        d=apply_account(d,dict(name='Case User',email='private@example.org'))
        q=d['voiceExtras'][0]
        q['original']='嗯，就是'+q['text']
        next(s for s in d['sources'] if s['id']==q['sourceIds'][0])['excerpt']+=q['original']
        html=build(d,system_fonts=True)
        self.assertIn('亲爱的 Case User，',html)
        self.assertNotIn('private@example.org',html)
        self.assertIn('口语略作整理',html)
        q['original']='嗯，缺少原文。'
        q['text']='缺少原文。'
        with self.assertRaisesRegex(ValueError,'Personal quote'):
            build(d,system_fonts=True)

    def test_minimal_edits(self):
        from build_report import verify_spoken_edit
        verify_spoken_edit('嗯，我想，我想先把地图收起来。','我想先把地图收起来。')
        verify_spoken_edit('我我觉得，嗯，不一定。','我觉得，不一定。')
        for text in ['我觉得可以。','我觉得不可能。','我觉得不一定要做。']:
            with self.assertRaises(ValueError):
                verify_spoken_edit('我觉得不一定。',text)

    def test_all_self_paths(self):
        d=dict(id='j',transcript_segments=[
            dict(speaker='a',text='嗯'),dict(speaker='b',text='好',is_user=True),
            dict(speaker='c',text='明天',speaker_display_name='Tester（你）')],
            speaker_summary=dict(speakers=[dict(speaker='a',name='我',is_user=True)]))
        self.assertEqual(index(d)['speakerReview']['reviewSelfIndices'],[0,1,2])

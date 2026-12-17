import unittest
from build_report import topic_summary

class Topics(unittest.TestCase):
    def summary(self, seconds):
        return topic_summary(dict(overview={},sources=[dict(id=k) for k in 'abc'],topicRecords=[
            dict(sourceId='a',seconds=seconds,topics=['体验设计','体验设计','原型验证']),
            dict(sourceId='b',seconds=seconds,topics=['原型验证']),
            dict(sourceId='c',topics=['职责与协作'])]))

    def test_distinct_vs_repeated(self):
        result=self.summary(1800)
        self.assertEqual((result['count'],result['occurrences'],result['rate']),(3,3,'3.0'))
        self.assertEqual(self.summary(3600)['rate'],'1.5')
        self.assertIsNone(self.summary(0)['rate'])

    def test_duplicate_audio(self):
        row=dict(sourceId='a',topics=['体验设计'])
        with self.assertRaises(ValueError):
            topic_summary(dict(sources=[dict(id='a')],topicRecords=[row,row]))

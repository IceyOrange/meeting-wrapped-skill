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

class ReportConsistency(unittest.TestCase):
    def setUp(self):
        import json
        from build_report import ROOT
        self.data=json.loads((ROOT/'examples/demo.json').read_text())

    def test_template_and_imported_longest(self):
        from build_report import build
        overview=self.data['overview']
        overview['recordingSeconds']=4320
        overview['importedAudio']['seconds']=16200
        self.data['rhythm']['longestRecording']['seconds']=6000
        html=build(self.data,system_fonts=True)
        self.assertNotIn('{{REPORT_CSS}}',html)
        self.assertIn('class="reading-summary"',html)

    def test_hour_distribution_not_only_total(self):
        from build_report import check_content_contract
        hourly=self.data['rhythm']['hourlyStarts']
        hourly[9]-=1
        hourly[13]+=1
        with self.assertRaisesRegex(ValueError,'dayparts'):
            check_content_contract(self.data)

    def test_impossible_completion(self):
        from build_report import check_content_contract
        self.data['metrics'][3]['value']='9'
        with self.assertRaisesRegex(ValueError,'Completed tasks'):
            check_content_contract(self.data)

import copy,json,unittest,hashlib
from unittest.mock import patch
from pathlib import Path
from build_report import ROOT,build,validate,check_references,check_content_contract
class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo=json.loads((ROOT/'examples/demo.json').read_text(encoding='utf-8'));cls.schema=json.loads((ROOT/'references/report-data.schema.json').read_text(encoding='utf-8'))
    def test_asset_fingerprints(self):
        manifest=json.loads((ROOT/'assets/manifest.json').read_text(encoding='utf-8'))
        for name,digest in manifest['sha256'].items():self.assertEqual(hashlib.sha256((ROOT/'assets'/name).read_bytes()).hexdigest(),digest,name)
    def test_fixture_and_axis_consistency(self):
        validate(self.demo,self.schema,self.schema);check_references(self.demo)
        bad=copy.deepcopy(self.demo);bad['persona']['code']='INTP'
        with self.assertRaisesRegex(ValueError,'differs'):check_references(bad)
    def test_visible_copy_cannot_be_a_methodology_block(self):
        bad=copy.deepcopy(self.demo);bad['overview']['caption']='统计解释很长。'*20
        with self.assertRaisesRegex(ValueError,'max|exceeds'):validate(bad,self.schema,self.schema)
        bad=copy.deepcopy(self.demo);bad['overview']['caption']='2 小时 + 1 小时 = 3 小时'
        with self.assertRaisesRegex(ValueError,'arithmetic'):check_content_contract(bad)
    def test_total_must_include_imported_audio(self):
        bad=copy.deepcopy(self.demo);bad['overview']['hours']='4.5'
        with self.assertRaisesRegex(ValueError,'differs from recordingSeconds'):check_content_contract(bad)
    def test_chart_basis_and_denominators_are_required(self):
        bad=copy.deepcopy(self.demo);bad['rhythm'].pop('daypartBasis')
        with self.assertRaisesRegex(ValueError,'daypartBasis'):check_content_contract(bad)
        bad=copy.deepcopy(self.demo);bad['rhythm']['week'][0]['value']+=1
        with self.assertRaisesRegex(ValueError,'sum'):check_content_contract(bad)
        bad=copy.deepcopy(self.demo);bad['rhythm']['daypartRanges'][0]['endMinute']=400
        with self.assertRaisesRegex(ValueError,'overlaps'):check_content_contract(bad)
    def test_sample_scope_and_ratio_method_cannot_be_omitted(self):
        bad=copy.deepcopy(self.demo);bad['extremes']=[]
        with self.assertRaisesRegex(ValueError,'unknown field'):validate(bad,self.schema,self.schema)
        bad=copy.deepcopy(self.demo);bad['metrics'][0]['value']='25%';bad['metrics'][0].pop('note',None)
        with self.assertRaisesRegex(ValueError,'numerator, denominator'):check_content_contract(bad)
    def test_mbti_cannot_silently_disappear(self):
        bad=copy.deepcopy(self.demo);bad['persona'].pop('axes');bad['persona'].pop('code')
        with self.assertRaisesRegex(ValueError,'MeetingBTI is missing'):check_references(bad)
    def test_team_context_cannot_replace_personal_evidence(self):
        bad=copy.deepcopy(self.demo);bad['persona']['axes'][0]['evidence'][0]['kind']='teamContext'
        with self.assertRaisesRegex(ValueError,'personal expression'):check_references(bad)
    def test_style_similarity_needs_identity_anchor(self):
        bad=copy.deepcopy(self.demo);bad['persona']['axes'][0]['evidence'][0]['kind']='crossConversation'
        with self.assertRaisesRegex(ValueError,'identity anchor'):check_references(bad)
    def test_removed_sections_are_rejected(self):
        for key in ['speaking','questions','quiz','extremes','extremesScope']:
            bad=copy.deepcopy(self.demo);bad[key]={}
            with self.assertRaisesRegex(ValueError,'unknown field'):validate(bad,self.schema,self.schema)
    def test_lightweight_mode_does_not_load_fonts(self):
        with patch('build_report.font_face',side_effect=AssertionError('must not load full fonts')):
            html=build(self.demo,system_fonts=True)
        self.assertNotIn('data:font/woff;base64,',html)
        self.assertIn('data:image/svg+xml;base64,',html)
    def test_large_html_is_rejected_without_truncation(self):
        with patch('build_report.font_face',return_value='x'*(4*1024*1024)):
            with self.assertRaisesRegex(ValueError,'exceeds 4 MiB'):build(self.demo)
    def test_longest_needs_its_own_source(self):
        bad=copy.deepcopy(self.demo)
        bad['rhythm']['longestRecording']['detailExcerpt']='没有出现过的细节'
        with self.assertRaisesRegex(ValueError,'Longest recording'):
            build(bad,system_fonts=True)

    def test_hourly_totals_and_longest_duration(self):
        bad=copy.deepcopy(self.demo);bad['rhythm']['hourlyStarts'][0]+=1
        with self.assertRaisesRegex(ValueError,'hourlyStarts'):check_content_contract(bad)
        bad=copy.deepcopy(self.demo);bad['rhythm']['longestRecording']['seconds']=bad['overview']['recordingSeconds']+bad['overview']['importedAudio']['seconds']+1
        with self.assertRaisesRegex(ValueError,'Longest recording'):check_content_contract(bad)
    def test_broken_source_cannot_ship(self):
        bad=copy.deepcopy(self.demo);bad['themes'][0]['sourceIds']=['not-in-records']
        with self.assertRaisesRegex(ValueError,'Unknown citation'):check_references(bad)
    def test_missing_duration_and_topics_are_allowed(self):
        small=copy.deepcopy(self.demo);small['overview'].pop('hours');small['overview'].pop('days');small['themes']=[];validate(small,self.schema,self.schema);check_references(small)
    def test_script_escape_and_single_template_pass(self):
        data=copy.deepcopy(self.demo);data['overview']['description']='</script><script>alert(1)</script> {{REPORT_CSS}}'
        html=build(data);self.assertNotIn('</script><script>alert(1)',html);self.assertIn('\\u003c/script',html);self.assertIn('{{REPORT_CSS}}',html);self.assertIn('data:font/woff;base64,',html);self.assertNotIn('<link ',html);self.assertEqual(html,build(data))
if __name__=='__main__':unittest.main()

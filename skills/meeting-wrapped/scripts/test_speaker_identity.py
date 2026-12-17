import unittest
from speaker_identity import resolve_speaker
class SpeakerTests(unittest.TestCase):
 def test_failed_voiceprint_manual_mapping_still_identifies_user(self):
  self.assertEqual(resolve_speaker({'is_user':False,'speaker_id':'s1'},'j1',bindings=[{'journalId':'j1','speakerId':'s1','isUser':True,'origin':'manual'}])['state'],'user')
 def test_name_without_voiceprint(self):
  self.assertEqual(resolve_speaker({'speaker':'小禾'},'j1',user_aliases=['小禾'])['state'],'user')
 def test_anonymous_label_not_identity(self):
  self.assertEqual(resolve_speaker({'speaker':'Speaker 1'},'j1',user_aliases=['Speaker 1'])['state'],'unknown')
 def test_mapping_cannot_leak_across_meetings(self):
  self.assertEqual(resolve_speaker({'speaker_id':'s1'},'j2',bindings=[{'journalId':'j1','speakerId':'s1','isUser':True,'origin':'manual'}])['state'],'unknown')
 def test_conflict_is_not_silently_resolved(self):
  self.assertEqual(resolve_speaker({'speaker_id':'s1','speaker_display_name':'小禾'},'j1',user_aliases=['小禾'],bindings=[{'journalId':'j1','speakerId':'s1','isUser':False,'origin':'manual'}])['state'],'conflict')
 def test_false_and_untrusted_true_are_unknown(self):
  for value in [False,True,None]:self.assertEqual(resolve_speaker({'is_user':value},'j1')['state'],'unknown')
 def test_explicit_other(self):
  self.assertEqual(resolve_speaker({'speaker_id':'s1'},'j1',bindings=[{'journalId':'j1','speakerId':'s1','isUser':False,'origin':'manual'}])['state'],'other')
 def test_person_id(self):
  self.assertEqual(resolve_speaker({'person_id':'p1'},'j1',user_person_ids=['p1'])['state'],'user')
 def test_string_false_is_not_truthy_identity(self):
  with self.assertRaises(ValueError):resolve_speaker({'speaker_id':'s1'},'j1',bindings=[{'journalId':'j1','speakerId':'s1','isUser':'false','origin':'manual'}])
if __name__=='__main__':unittest.main()

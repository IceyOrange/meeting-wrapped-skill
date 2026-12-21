from unittest import TestCase
from context_index import index
from coverage_review import audit, ZoneInfo


class Coverage(TestCase):
    def test_stale_cache_same_size(self):
        with self.assertRaisesRegex(ValueError,'1 missing, 1 stale'):
            audit([index(dict(id='old'))],[dict(id='new')])

    def test_note_without_transcript(self):
        note=index(dict(id='note',scene='text',source='manual',structured=dict(
            overview='private',summary_selection_source='manual',summaries=[dict(content='private')])))
        self.assertIn('manualNoteCandidate',note['coverage']['flags'])
        self.assertNotIn('private',str(note))
        self.assertEqual(audit([note])['timedAudio'],0)

    def test_audio_without_text_and_example(self):
        example=index(dict(id='x',scene='focus_recording',display_duration=900,
                           transcript_segments=[dict(speaker_source='onboarding',text='demo')]))
        silent=index(dict(id='s',scene='focus_recording',display_duration=23))
        imported=index(dict(id='i',scene='audio_file',conversation_audio_duration_seconds=60))
        report=audit([silent,example,imported])
        self.assertEqual((report['timedAudio'],report['seconds'],report['fetchTranscript']),(2,83,2))

    def test_cross_day_and_unmatched_user(self):
        people={}
        def sample(n):
            return index(dict(id=str(n),scene='focus_recording',started_at=f'2026-02-01T{n}:00:00Z',
                speaker_summary=dict(speakers=[dict(speaker='a',name='我',is_user=True),
                                               dict(speaker='b',name='小禾',person_id='p')]),
                transcript_segments=[dict(speaker=s,text='example',is_user=s!='b') for s in 'abc']),
                people,zone=ZoneInfo('Asia/Shanghai'))
        a,b,c=map(sample,[12,13,17])
        self.assertIn('selfWithoutLinkedMemory',a['coverage']['flags'])
        self.assertEqual(a['speakerReview']['extraSelfIndices'],[2])
        self.assertEqual(audit([a,b])['crossDateSelfHints'],0)
        self.assertEqual(audit([a,c])['crossDateSelfHints'],1)

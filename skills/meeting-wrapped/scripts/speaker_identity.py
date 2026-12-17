"""Resolve normalized speaker evidence. Does not edit Moonix or infer MBTI."""
import re,unicodedata

def norm(value):return unicodedata.normalize('NFC',str(value or '')).strip().casefold()
def resolve_speaker(segment,journal_id,*,user_person_ids=(),user_aliases=(),bindings=(),trust_voiceprint=False):
    """bindings: explicit manual journalId/speakerId/isUser mappings; never globalize Speaker 1."""
    speaker=segment.get('speaker_id') or segment.get('speaker');evidence=[]
    if isinstance(speaker,dict):speaker=speaker.get('id')
    for binding in bindings:
        if binding.get('origin')=='manual' and binding.get('journalId')==journal_id and norm(binding.get('speakerId'))==norm(speaker) and speaker is not None:
            if type(binding.get('isUser')) is not bool:raise ValueError('Manual isUser must be a boolean')
            evidence.append((binding['isUser'],'manual-speaker-mapping'))
    person=segment.get('person_id')
    if person is not None and norm(person) in {norm(x) for x in user_person_ids}:evidence.append((True,'confirmed-person-id'))
    label=segment.get('speaker_display_name') or segment.get('speaker_name') or (segment.get('speaker') if isinstance(segment.get('speaker'),str) else '')
    anonymous=bool(re.fullmatch(r'(speaker|说话人|发言人)[ _-]*\d+',norm(label)))
    if label and not anonymous and norm(label) in {norm(x) for x in user_aliases}:evidence.append((True,'explicit-user-name'))
    if trust_voiceprint and segment.get('is_user') is True:evidence.append((True,'trusted-voiceprint'))
    # false/unset voiceprint is not evidence of silence or of another person's identity.
    values={x[0] for x in evidence}
    state='conflict' if len(values)>1 else 'user' if values=={True} else 'other' if values=={False} else 'unknown'
    return {'state':state,'evidence':[x[1] for x in evidence]}

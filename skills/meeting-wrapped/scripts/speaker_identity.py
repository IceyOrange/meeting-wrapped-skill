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


def self_label(value, account_name=''):
    """UI labels are hints, never proof from a mention in transcript text."""
    label = unicodedata.normalize('NFKC', norm(value))
    account = unicodedata.normalize('NFKC', norm(account_name))
    marker = re.fullmatch(r'(.*?)\s*\(\s*(?:你|我|本人)\s*\)', label)
    if marker:
        base = marker.group(1).strip()
        return 'review' if base and account and base != account else 'marked'
    if label in ('我','本人','你'):
        return 'marked'
    return 'review' if account and label == account else None


def summary_review(journal, people, account_name=''):
    """Private review hints only. Keep names, person IDs and text out of the index."""
    summary = journal.get('speaker_summary') or {}
    speakers = summary.get('speakers') or []
    segments = journal.get('transcript_segments') or []
    labels = {}
    conflicts = set()
    for slot, entry in enumerate(speakers):
        key = norm(entry.get('speaker'))
        name = norm(entry.get('name'))
        pid = str(entry.get('person_id') or '').strip()
        if not key:
            continue
        marker = self_label(name, account_name)
        if marker:
            kind = 'selfHint' if marker=='marked' and entry.get('is_user') is True else 'checkSelf'
        elif (pid and name and name not in ('我','本人','未知','匿名','unknown','未命名')
              and not re.fullmatch(r'(speaker|发言者|发言人|说话人|说话者)[ _-]*\d*', name)):
            kind = 'checkSelf' if entry.get('is_user') is True else 'named'
        else:
            continue
        if key in labels and labels[key][1:] != (pid,kind):
            conflicts.add(key)
        labels[key] = (slot,pid,kind)

    matched = {key:[] for key in labels}
    display_hints = []
    for i, segment in enumerate(segments):
        key = norm(segment.get('speaker'))
        pid = str(segment.get('person_id') or '').strip()
        if self_label(segment.get('speaker_display_name'), account_name):
            display_hints.append(i)
            if key in labels and labels[key][2]=='named':
                conflicts.add(key)
        if key not in labels or not (segment.get('text') or '').strip():
            continue
        if pid and labels[key][1] and pid != labels[key][1]:
            conflicts.add(key)
        matched[key].append(i)

    rows = []
    for key,(slot,pid,kind) in labels.items():
        row = dict(slot=slot, kind=kind, indices=matched[key], conflict=key in conflicts)
        if pid:
            row['personKey'] = people.setdefault(pid, len(people)+1)
        rows.append(row)
    covered = {i for row in rows if row['kind']=='selfHint' and not row['conflict']
               for i in row['indices']}
    extra = [i for i,segment in enumerate(segments)
             if segment.get('is_user') is True and i not in covered and (segment.get('text') or '').strip()]
    return dict(summaryPresent=bool(speakers), bindings=rows, selfDisplayIndices=display_hints,
                extraSelfIndices=extra)

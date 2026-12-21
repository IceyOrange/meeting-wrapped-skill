"""Private pointers to sources that a transcript-only pass would miss."""
from collections import Counter, defaultdict
from datetime import datetime
from math import isfinite, fsum
from zoneinfo import ZoneInfo


def describe(journal, zone=None):
    segments = journal.get('transcript_segments') or []
    structured = journal.get('structured') or {}
    flags = []
    scene = journal.get('scene')
    if segments and all(s.get('speaker_source') == 'onboarding' for s in segments):
        kind = 'example'
    elif scene == 'text':
        kind = 'text'
    elif scene == 'audio_file' or journal.get('source') == 'file_import':
        kind = 'import'
    elif scene == 'focus_recording':
        kind = 'recording'
    else:
        kind = 'review'
    paths = [k for k in ('overview','title','summary_content','outline','events','action_items')
             if structured.get(k)]
    paths.extend(f'summaries[{i}].content' for i,s in enumerate(structured.get('summaries') or [])
                 if isinstance(s,dict) and s.get('content'))
    if journal.get('tasks'):
        flags.append('checkTaskSource')
    if journal.get('starred'):
        flags.append('starred')
    if journal.get('status') not in ('completed',None):
        flags.append('checkStatus')
    if kind == 'text':
        flags.append('readNote')
        if (journal.get('source')=='manual' and structured.get('summary_selection_source')=='manual'
                and structured.get('overview') and any(isinstance(x,dict) and x.get('content')==structured['overview']
                for x in structured.get('summaries') or [])):
            flags.append('manualNoteCandidate')
    if kind == 'review':
        flags.append('checkScene')
    seconds = day = None
    if kind in ('recording','import'):
        if (not any((s.get('text') or '').strip() for s in segments)
                or journal.get('transcript_segments_compressed') or journal.get('conversation_audio_incomplete')):
            flags.append('fetchTranscript')
        values = [x for x in (journal.get('display_duration'),journal.get('conversation_audio_duration_seconds'))
                  if type(x) in (int,float) and isfinite(x) and x>0]
        if not values or max(values)-min(values)>1:
            flags.append('checkDuration')
        else:
            seconds = values[0]
        if zone:
            try:
                start = datetime.fromisoformat(journal['started_at'].replace('Z','+00:00'))
                if start.tzinfo is None:
                    raise ValueError
                day = start.astimezone(zone).date().isoformat()
            except (KeyError,AttributeError,ValueError):
                flags.append('checkStart')
    return dict(kind=kind,structuredPaths=paths,flags=flags,seconds=seconds,localDay=day)


def audit(rows, listing=None):
    ids = {r['journalId'] for r in rows}
    if len(ids)!=len(rows):
        raise ValueError('Duplicate journal ID')
    if listing is not None:
        expected = {d['id'] for d in listing}
        if ids != expected:
            raise ValueError(f"Listing mismatch: {len(expected-ids)} missing, {len(ids-expected)} stale")
    totals = Counter()
    days = defaultdict(set)
    times = []
    for row in rows:
        meta = row['coverage']
        kind = meta['kind']
        totals[kind]+=1
        totals.update(meta['flags'])
        if meta['seconds'] is not None:
            times.append(meta['seconds'])
        if kind == 'example':
            continue
        totals['segments']+=row['segments']
        totals.update(row['memoryCounts'])
        if kind!='recording':
            continue
        summary = row['speakerReview']
        totals['summaries']+=int(summary['summaryPresent'])
        valid = [b for b in summary['bindings'] if b['indices'] and not b['conflict']]
        named = [b for b in valid if b['kind']=='named']
        totals['namedJournals']+=int(bool(named))
        self_indices = {i for b in valid if b['kind']=='selfHint' for i in b['indices']}
        totals['summarySelfSegments']+=len(self_indices)
        totals['extraSelfSegments']+=len(summary['extraSelfIndices'])
        if self_indices and meta['localDay']:
            for b in named:
                days[b['personKey']].add(meta['localDay'])
    return dict(totals,timedAudio=len(times),seconds=round(fsum(times),3),
                singleDaySelfHints=sum(len(v)==1 for v in days.values()),
                crossDateSelfHints=sum(len(v)>=2 for v in days.values()))

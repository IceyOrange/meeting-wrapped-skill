"""Build a private reading order for Moonix journal detail files, never a speaker verdict."""
import argparse
if __package__:
    from .speaker_identity import summary_review
else:
    from speaker_identity import summary_review
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

CUES = {
    '转变':r'原来|后来|反过来|倒过来|以前|改主意|才发现|重新|改成',
    '取舍':r'宁可|宁愿|与其|更愿意|我选|不如|值得|我在意|我决定',
    '追问':r'为什么|有没有|要是|如果|能不能|凭什么|[?？]',
    '比喻':r'就像|好比|相当于|像是|好像|比如说',
    '日常':r'喜欢|想念|开心|好玩|好笑|惦记|记得|希望|谢谢|想起',
}


def index(journal, people=None, account_name=''):
    segments=journal.get('transcript_segments') or []
    positions={s['id']:i for i,s in enumerate(segments) if s.get('id')}
    counts=Counter()
    hints=defaultdict(set)
    seen=set()
    blocked=set()
    for m in journal.get('memories') or []:
        if not isinstance(m,dict):
            continue
        ids=m.get('source_segment_ids') or []
        if m.get('source_conversation_id') not in (None,'',journal['id']):
            counts['otherJournal']+=1
            continue
        hits={positions[k] for k in ids if k in positions}
        if m.get('deleted_at') or m.get('status','active')!='active' or m.get('valid_to'):
            counts['inactive']+=1
            continue
        if m.get('sensitivity')!='low':
            blocked.update(hits)
            counts['restricted']+=1
            continue
        key=m.get('id') or tuple(sorted(hits))
        if key in seen:
            continue
        seen.add(key)
        if not hits:
            counts['unresolved']+=1
            continue
        counts['linked']+=1
        for i in hits:
            hints[i].add('interesting' if m.get('category')=='interesting' else 'memory')
    rows=[]
    for i,s in enumerate(segments):
        text=(s.get('text') or '').strip()
        if not text or i in blocked:
            continue
        cues=[k for k,v in CUES.items() if re.search(v,text)]
        # Indices only. Never copy the content of a memory or transcript into the index.
        tags=sorted(hints.get(i,()))+cues
        rows.append(dict(index=i,segmentId=s.get('id'),tags=tags))
    # Retain uncued and very short turns. Ties interleave the beginning, middle and end.
    buckets=[[],[],[]]
    for row in rows:
        buckets[row['index']*3//len(segments)].append(row)
    for group in buckets:
        group.sort(key=lambda r:('interesting' in r['tags'],len(r['tags'])),reverse=True)
    order=[g[n] for n in range(max(map(len,buckets))) for g in buckets if n<len(g)]
    return dict(journalId=journal['id'],speakerReview=summary_review(journal,people if people is not None else {},account_name),segments=len(segments),memoryCounts=dict(counts),
                restrictedIndices=sorted(blocked),review=order)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--expected',type=int,help='Distinct journal count from all list pages')
    parser.add_argument('--account-info',type=Path,help='Private moonix_get_info JSON for self label checks')
    args=parser.parse_args()
    account_name=json.loads(args.account_info.read_text(encoding='utf-8')).get('name','') if args.account_info else ''
    files=sorted(args.directory.glob('*.json'))
    if not files:
        parser.error('Expected one Moonix journal detail JSON per file')
    totals=Counter()
    people={}
    seen=set()
    meetings=defaultdict(set)
    with args.output.open('x',encoding='utf-8') as out:
        args.output.chmod(0o600)
        for f in files:
            result=index(json.loads(f.read_text(encoding='utf-8')),people,account_name)
            jid=result['journalId']
            if jid in seen:
                parser.error('Duplicate journal ID, deduplicate and rebuild the private index')
            seen.add(jid)
            review=result['speakerReview']
            totals['summaries']+=int(review['summaryPresent'])
            named=[b for b in review['bindings'] if b['kind']=='named']
            totals['namedJournals']+=int(bool(named))
            for binding in named:
                if binding['indices'] and not binding['conflict']:
                    meetings[binding['personKey']].add(jid)
            totals.update(result['memoryCounts'])
            totals['segments']+=result['segments']
            out.write(json.dumps(result,ensure_ascii=False)+'\n')
    totals['repeatCandidates']=sum(len(ids)>=2 for ids in meetings.values())
    print(len(files),'journals',dict(totals))
    if args.expected is not None and args.expected!=len(seen):
        parser.error('Incomplete scan: compare IDs to all list pages, fetch missing details and rebuild')

"""Build a private reading order for Moonix journal detail files, never a speaker verdict."""
import argparse
if __package__:
    from .speaker_identity import summary_review
    from .coverage_review import describe, audit, ZoneInfo
else:
    from speaker_identity import summary_review
    from coverage_review import describe, audit, ZoneInfo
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


def index(journal, people=None, account_name='', zone=None):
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
    speakers=summary_review(journal,people if people is not None else {},account_name)
    coverage=describe(journal,zone)
    if coverage['kind']=='recording' and not counts['linked'] and any(
            b['kind']=='selfHint' and b['indices'] and not b['conflict'] for b in speakers['bindings']):
        coverage['flags'].append('selfWithoutLinkedMemory')
    # Keep recall independent of the six published excerpts. Never lose short turns.
    candidates=set(speakers['extraSelfIndices']) | set(speakers['selfDisplayIndices'])
    for binding in speakers['bindings']:
        if binding['kind'] in ('selfHint','checkSelf'):
            candidates.update(binding['indices'])
    speakers['reviewSelfIndices']=sorted(candidates-blocked)
    return dict(coverage=coverage,journalId=journal['id'],speakerReview=speakers,
                segments=len(segments),memoryCounts=dict(counts),
                restrictedIndices=sorted(blocked),review=order)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--expected',type=int,help='Distinct journal count from all list pages')
    parser.add_argument('--account-info',type=Path,help='Private moonix_get_info JSON for self label checks')
    parser.add_argument('--listing',type=Path,help='JSON array of all listed journals')
    parser.add_argument('--todos',type=Path,help='Unfiltered task pages')
    args=parser.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding='utf-8'))
    info=read(args.account_info) if args.account_info else {}
    zone=ZoneInfo(info['timeZone']) if info.get('timeZone') else None
    people={}
    rows=[]
    accepted=set()
    for f in sorted(args.directory.glob('*.json')):
        journal=read(f)
        rows.append(index(journal,people,info.get('name',''),zone))
        accepted.update(t['id'] for t in journal.get('tasks') or [] if isinstance(t,dict)
                        and t.get('id') and t.get('adoption_status')=='accepted' and not t.get('deleted_at'))
    if not rows or (args.expected is not None and len(rows)!=args.expected):
        parser.error('Incomplete scan: compare IDs to all list pages and rebuild')
    listing=read(args.listing) if args.listing else None
    if isinstance(listing,dict):
        listing=listing['journals']
    totals=audit(rows,listing)
    if args.todos:
        if __package__:
            from .build_report import with_todos
        else:
            from build_report import with_todos
        pages=read(args.todos)
        metrics=with_todos({'metrics':[]},pages)['metrics']
        if isinstance(pages,list) and all('action_items' in p for p in pages):
            personal={t['id'] for p in pages for t in p['action_items']}
            totals.update(personalOnly=len(personal-accepted),detailOnly=len(accepted-personal))
        totals.update({m['label']:int(m['value']) for m in metrics})
    with args.output.open('x',encoding='utf-8') as out:
        args.output.chmod(0o600)
        for row in rows:
            out.write(json.dumps(row,ensure_ascii=False)+'\n')
    print(len(rows),'journals',totals)

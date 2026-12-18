"""Review human/agent-coded choices. Support levels are not probabilities."""
from collections import Counter, defaultdict
from datetime import date
from fractions import Fraction


def direction(rows):
    # One meeting per scene gets one vote; each scene has the same total weight.
    scenes = defaultdict(list)
    for _, scene, vote in rows:
        scenes[scene].append(vote)
    score = sum(Fraction(sum(v), len(v)) for v in scenes.values())
    return (score > 0) - (score < 0)


def review(axis, *, details=False):
    key = axis['key']
    meetings = {}
    excerpts = {}
    for e in axis['evidence']:
        if e['kind'] in ('teamContext', 'organizationBehavior'):
            continue
        r = e.get('choice')
        if not r or not r['side'] or len(e['sourceIds']) != 1 or r['side'] not in list(key):
            raise ValueError(f'{key}: code one choice per personal excerpt and source')
        if r['roleBound']:
            continue
        source = e['sourceIds'][0]
        excerpt=''.join(e.get('excerpt','').split())
        if excerpt and excerpt in excerpts and excerpts[excerpt]!=source:
            continue
        if excerpt:excerpts[excerpt]=source
        context = (date.fromisoformat(r['date']), r['scene'])
        prior, direct, inferred = meetings.setdefault(source, (context, set(), set()))
        if prior != context:
            raise ValueError('Inconsistent date or scene for one recording')
        votes = inferred if e['kind']=='crossConversation' else direct
        votes.add(1 if r['side']==key[0] else -1)

    def collect(confirmed):
        rows = []
        for (day, scene), direct, inferred in meetings.values():
            votes = direct if confirmed or direct else inferred
            if votes:
                rows.append((day, scene, sum(votes)))
        return sorted(rows)

    rows, direct = collect(False), collect(True)
    sign = direction(direct) or direction(rows)
    if not sign:
        raise Unresolved('两种做法都有，暂时分不出偏好' if rows else '只看到了职责要求的行为')
    counts = Counter(x[1] for x in rows)
    dates = sorted({x[0] for x in rows})
    mid = len(dates)//2
    checks = [direction(rows), direction(direct)]
    checks.extend(direction([x for x in rows if x[1]!=s])
                  for s in counts if counts[s]==max(counts.values()))
    checks.extend(direction([x for x in rows if x[0] in group])
                  for group in (dates[:mid], dates[mid:]))
    if details:
        # Retain the same direction rule. Balance scenes before computing shares.
        confirmed = bool(direction(direct))
        basis = direct if confirmed else rows
        scenes = defaultdict(list)
        for _, scene, vote in basis:
            scenes[scene].append(vote)
        k = len(scenes)
        margin = sum(Fraction(sum(v), len(v)) for v in scenes.values()) / k
        # Kish effective size with weight 1 / (k * records in scene).
        effective = k*k / sum(Fraction(1,len(v)) for v in scenes.values())
        aligned = checks.count(sign)
        stability = Fraction(len(checks)+aligned,2*len(checks))
        reliability = Fraction(1,1 if confirmed else 2)
        score = abs(margin) * effective/(effective+2) * stability * reliability
        first = round(50*(1+margin),1)
        return dict(version='scene-v1',letter=key[0 if sign>0 else 1],basis='direct' if confirmed else 'combined',
                    records=len(basis),days=len(set(r[0] for r in basis)),
                    scenes={name:{'records':len(v),'balance':sum(v)}
                            for name,v in sorted(scenes.items())},
                    shares={key[0]:float(first),key[1]:float(100-first)},
                    effectiveRecords=round(float(effective),4),
                    checks=dict(total=len(checks),aligned=aligned,reversed=checks.count(-sign)),
                    fillPercent=min(99.9,float(round(100*score,1))))
    # Legacy review() API only. The renderer uses details=True.
    supporting = [x for x in direct if x[2]==sign]
    level = 1
    if len(supporting)>=2 and direction(direct)==sign and -sign not in checks:
        level = 2
        if (len(supporting)>=3 and len({x[1] for x in supporting})>=2
                and len({x[0] for x in supporting})>=2 and all(x==sign for x in checks)):
            level = 3
    return key[0 if sign>0 else 1], level


def calibrated(persona):
    axes = persona.get('axes', [])
    if not axes:
        return persona
    result = []
    for axis in axes:
        # Older reports supplied a self-assessed level, without coded choices.
        if not any('choice' in e for e in axis['evidence']):
            result.append(dict(axis,support=1,score=None))
            continue
        score = review(axis,details=True)
        letter = score["letter"]
        if axis['letter'] != letter:
            raise ValueError(f"{axis['key']}: evidence favors {letter}; revisit copy and counterexamples")
        result.append(dict(axis, support=1, score=score, evidence=[
            {k:v for k,v in e.items() if k!='choice'} for e in axis['evidence']]))
    return dict(persona, axes=result)


class Unresolved(ValueError):
    pass


def prepare(persona):
    """Retain individual findings if one axis is missing or genuinely tied."""
    axes = persona.get('axes', [])
    if not axes and persona.get('fallbackReason','').strip() and not persona.get('code'):
        return persona
    dimensions = ('EI','SN','TF','JP')
    ordered = {a['key']:a for a in axes}
    if len(ordered)!=len(axes) or set(ordered)-set(dimensions):
        raise ValueError('Duplicate or invalid persona dimension')
    kept, reasons = [], []
    for key in dimensions:
        a = ordered.get(key)
        if not a:
            reasons.append('/'.join(key)+' 缺少可核对的本人表达')
            continue
        if not any(e['kind'] in ('speakerMapped','selfExpression','selfAuthored','crossConversation') for e in a['evidence']):
            reasons.append('/'.join(key)+' 只有团队讨论或整理记录')
            continue
        if any('choice' in e for e in a['evidence']):
            try:
                letter = review(a,details=True)["letter"]
            except Unresolved as exc:
                reasons.append('/'.join(key)+' '+str(exc))
                continue
            if letter!=a['letter']:
                raise ValueError(f'{key}: evidence favors {letter}; revisit copy and counterexamples')
        kept.append(a)
    if not reasons:
        out=dict(persona,axes=kept)
        if not out.get('code'):
            out['code']=''.join(a['letter'] for a in kept)
        return out
    reason='；'.join(reasons)+'。' if axes else '这份报告里没有足够的本人表达来判断四个维度。'
    return dict(name='会议中的你',tagline='先看看有记录支持的习惯。' if kept else '从聊过的话题，回看你的会议。',
                summary=' · '.join(a['letter']+' '+a['title'] for a in kept),
                sourceIds=list(dict.fromkeys(i for a in kept for e in a['evidence'] for i in e['sourceIds'])),
                known={a['key']:a['letter'] for a in kept},fallbackReason=reason,facets=persona.get('facets',[]))

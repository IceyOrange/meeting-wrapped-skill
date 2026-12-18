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


class Unresolved(ValueError):
    pass


def prepare(persona):
    dimensions = ('EI','SN','TF','JP')
    axes = persona['axes']
    ordered = {a['key']:a for a in axes}
    if len(axes)!=4 or set(ordered)!=set(dimensions):
        raise ValueError('Require EI, SN, TF and JP exactly once')
    return dict(persona,axes=[ordered[k] for k in dimensions])


def calibrated(persona):
    result = []
    errors = []
    for axis in prepare(persona)['axes']:
        try:
            score = review(axis,details=True)
        except ValueError as exc:
            errors.append(f"{axis['key']} {exc}")
            continue
        if axis.get('letter',score['letter']) != score['letter']:
            errors.append(f"{axis['key']} evidence favors {score['letter']}, review wording")
        result.append(dict(axis,letter=score['letter'],score=score,evidence=[
            {k:v for k,v in e.items() if k!='choice'} for e in axis['evidence']]))
    if errors:
        raise ValueError('请复核并补查本人表达后重新统计：'+'；'.join(errors))
    code=''.join(a['letter'] for a in result)
    if persona.get('code',code)!=code:
        raise ValueError('Type code differs from calculated letters')
    return dict(persona,code=code,axes=result)

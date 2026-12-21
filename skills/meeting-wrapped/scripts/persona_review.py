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
        if (r and 'side' not in r and r.get('process') and r.get('processRole')
                and len(e['sourceIds'])==1):
            continue  # A function observation does not imply a direct axis vote.
        if not r or not r.get('side') or len(e['sourceIds']) != 1 or r['side'] not in list(key):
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


def processes(code):
    """Return dominant and auxiliary in MBTI type dynamics order."""
    attitude, perception, judgment, outside = code
    outer, inner = (judgment, perception) if outside == 'J' else (perception, judgment)
    pair = (outer+'e', inner+'i')
    return pair if attitude == 'E' else pair[::-1]


def joint_review(axes):
    """Resolve only indeterminate axes from independent process observations."""
    from itertools import product
    keys = ('EI','SN','TF','JP')
    candidates = [''.join(t) for t in product(*keys)]
    observations = {}
    missing = []
    for i, axis in enumerate(axes):
        try:
            letter = review(axis, details=True)['letter']
            candidates = [c for c in candidates if c[i] == letter]
        except Unresolved:
            missing.append(i)
        for e in axis['evidence']:
            r = e.get('choice', {})
            if (not r.get('process') or not r.get('processRole') or r.get('roleBound',True)
                    or e['kind'] not in ('speakerMapped','selfExpression','selfAuthored')):
                continue
            source = e['sourceIds'][0]
            obs = (r['processRole'],r['process'],r['scene'],r['date'])
            if source in observations and observations[source] != obs:
                return {}
            observations[source] = obs
    rows = list(observations.values())
    if not missing or len({r[2] for r in rows})<2:
        return {}
    pair = []
    for role in ('dominant','auxiliary'):
        values = {r[1] for r in rows if r[0]==role}
        if len(values)!=1:
            return {}
        pair.append(values.pop())
    matches = [c for c in candidates if processes(c)==tuple(pair)]
    if len(matches)!=1:
        return {}
    scores = {}
    for i in missing:
        letter = matches[0][i]
        # Indirect evidence depends on both roles. Repetition of only one
        # process cannot compensate for sparse support for the other.
        counts = Counter(row[0] for row in rows)
        effective = 2 * min(counts.values())
        scenes = Counter(row[2] for row in rows)
        scores[keys[i]] = dict(
            version='joint-v1', basis='joint', letter=letter,
            shares=None, records=len(rows), days=len({r[3] for r in rows}),
            scenes={k:dict(records=v) for k,v in scenes.items()},
            checks=dict(dominant=pair[0], auxiliary=pair[1], roles=dict(counts)),
            effectiveRecords=effective, fillPercent=round(50*effective/(effective+2),1))
    return scores


def calibrated(persona):
    result = []
    errors = []
    axes = prepare(persona)['axes']
    joint = joint_review(axes) if any(e.get('choice',{}).get('process') for a in axes for e in a['evidence']) else {}
    for axis in axes:
        try:
            score = joint.get(axis["key"]) or review(axis,details=True)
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

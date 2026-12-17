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


def review(axis):
    key = axis['key']
    meetings = {}
    for e in axis['evidence']:
        if e['kind'] in ('teamContext', 'organizationBehavior'):
            continue
        r = e.get('choice')
        if not r or not r['side'] or len(e['sourceIds']) != 1 or r['side'] not in list(key):
            raise ValueError(f'{key}: code one choice per personal excerpt and source')
        if r['roleBound']:
            continue
        source = e['sourceIds'][0]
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
        raise ValueError(f'{key}: no clear direction; review more sources or use fallback')
    counts = Counter(x[1] for x in rows)
    dates = sorted({x[0] for x in rows})
    mid = len(dates)//2
    checks = [direction(rows), direction(direct)]
    checks.extend(direction([x for x in rows if x[1]!=s])
                  for s in counts if counts[s]==max(counts.values()))
    checks.extend(direction([x for x in rows if x[0] in group])
                  for group in (dates[:mid], dates[mid:]))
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
    if not any('choice' in e for a in axes for e in a['evidence']):
        return persona
    result = []
    for axis in axes:
        letter, level = review(axis)
        if axis['letter'] != letter:
            raise ValueError(f"{axis['key']}: evidence favors {letter}; revisit copy and counterexamples")
        result.append(dict(axis, support=level, evidence=[
            {k:v for k,v in e.items() if k!='choice'} for e in axis['evidence']]))
    return dict(persona, axes=result)

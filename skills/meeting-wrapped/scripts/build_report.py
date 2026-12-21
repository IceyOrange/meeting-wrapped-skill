#!/usr/bin/env python3
"""Build a deterministic offline report using Python 3.9+; never fetch fonts or data."""
from datetime import date
from html import escape
import argparse,base64,io,json,math,re,sys
from pathlib import Path
if __package__:
    from .persona_review import calibrated
else:
    from persona_review import calibrated
ROOT=Path(__file__).resolve().parent.parent

def validate(value,schema,document,path='$'):
    if '$ref' in schema:
        target=document
        for part in schema['$ref'].split('/')[1:]:target=target[part]
        return validate(value,target,document,path)
    if 'enum' in schema and value not in schema['enum']:raise ValueError(path+': value is not allowed')
    types=schema.get('type');types=[types] if isinstance(types,str) else types
    checks={'object':lambda x:isinstance(x,dict),'array':lambda x:isinstance(x,list),'string':lambda x:isinstance(x,str),'number':lambda x:type(x) in (float,int) and math.isfinite(x),'integer':lambda x:type(x) is int,'boolean':lambda x:type(x) is bool}
    if types and not any(checks[t](value) for t in types):raise ValueError(path+': wrong type')
    if isinstance(value,dict):
        for key in schema.get('required',[]):
            if key not in value:raise ValueError(path+'.'+key+': required')
        for key,item in value.items():
            if key not in schema.get('properties',{}):
                if schema.get('additionalProperties') is False:raise ValueError(path+'.'+key+': unknown field')
            else:validate(item,schema['properties'][key],document,path+'.'+key)
    elif isinstance(value,list):
        if len(value)<schema.get('minItems',0):raise ValueError(path+': too few items')
        if len(value)>schema.get('maxItems',math.inf):raise ValueError(path+': too many items')
        for i,item in enumerate(value):validate(item,schema.get('items',{}),document,path+'['+str(i)+']')
    elif isinstance(value,str):
        if len(value)>schema.get('maxLength',math.inf):raise ValueError(path+': visible text exceeds '+str(schema['maxLength'])+' characters; move calculations and methodology into note, retain only key scope in caption')
        if len(value)<schema.get('minLength',0):raise ValueError(path+': text is required')
        if 'pattern' in schema and not re.fullmatch(schema['pattern'],value):raise ValueError(path+': invalid format; captions must be a single short sentence')
    elif type(value) in (int,float):
        if value<schema.get('minimum',-math.inf) or value>schema.get('maximum',math.inf):raise ValueError(path+': out of range')

def check_references(data):
    ids=[x['id'] for x in data['sources']]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate source ID')
    def walk(item):
        if isinstance(item,dict):
            for key,value in item.items():
                if key=='sourceIds' and any(x not in ids for x in value):raise ValueError('Unknown citation source ID')
                walk(value)
        elif isinstance(item,list):
            for value in item:walk(value)
    walk(data)
    scenes=data['persona'].get('facets',[])
    for field in ('label','text'):
        if len({re.sub(r'[^\w]','',f[field]).casefold() for f in scenes})!=len(scenes):
            raise ValueError('Repeated scene '+field+'; use distinct moments or merge duplicates')
    axes=data['persona'].get('axes',[])
    if not axes:raise ValueError('MeetingBTI is missing: require EI/SN/TF/JP')
    if axes:
        if [x['key'] for x in axes]!=['EI','SN','TF','JP']:raise ValueError('Use four axes in EI/SN/TF/JP order')
        for axis in axes:
            evidence=axis.get('evidence',[])
            if not any(e.get('kind') in ['speakerMapped','selfAuthored','selfExpression','crossConversation'] for e in evidence):raise ValueError('Each MBTI axis requires personal expression evidence, not team context alone')
            for e in evidence:
                if e.get('kind')=='crossConversation' and (not e.get('anchorSourceIds') or any(i not in ids for i in e['anchorSourceIds'])):raise ValueError('Cross-conversation evidence requires known identity anchor sources')
            if axis['letter'] not in axis['key']:raise ValueError('Axis letter does not match its dimension')
        if data['persona'].get('code')!=''.join(x['letter'] for x in axes):raise ValueError('Type code differs from the four displayed letters')

def check_content_contract(data):
    # Never truncate a denominator or merely hide excess visible prose with CSS.
    def walk(item,path='$'):
        if isinstance(item,dict):
            for key,value in item.items():
                if key=='caption' and isinstance(value,str):
                    if re.search(r'[÷=＝]|\d[\d,.]*\s*(?:小时|秒|天)?\s*\+|86,?400',value):raise ValueError(path+'.caption: move arithmetic into note')
                    if any(x in value for x in ['故统一表述','遵循用户要求','根据核心约束','服务起始不完整']):raise ValueError(path+'.caption: remove agent process/policy language from visible copy')
                walk(value,path+'.'+key)
        elif isinstance(item,list):
            for i,value in enumerate(item):walk(value,path+'['+str(i)+']')
    walk(data)
    overview=data['overview']
    if overview.get('importedAudio') and 'seconds' not in overview['importedAudio']:raise ValueError('importedAudio.seconds is required for the combined total')
    if 'hours' in overview:
        if 'recordingSeconds' not in overview:raise ValueError('overview.recordingSeconds is required when displaying hours; provide recording seconds separately from imported seconds')
        for key,actual in [('hours',(overview['recordingSeconds']+overview.get('importedAudio',{}).get('seconds',0))/3600),('days',(overview['recordingSeconds']+overview.get('importedAudio',{}).get('seconds',0))/86400)]:
            if key not in overview:continue
            shown=overview[key];match=re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)(\+?)',shown)
            if not match:raise ValueError('overview.'+key+': use a numeric display string')
            number=float(match[1]);decimals=len(match[1].split('.')[1]) if '.' in match[1] else 0;step=10**(-decimals)
            lower=key=='hours' and (bool(match[2]) or '至少' in overview['durationLabel'])
            if (lower and not -1e-6<=actual-number<step+1e-6) or (not lower and abs(number-actual)>step/2+1e-6):raise ValueError('overview.'+key+': display differs from recordingSeconds; use combined recording and imported seconds, not rounded hours')
    for metric in data['metrics']+data.get('speaking',{}).get('metrics',[]):
        if ('%' in str(metric['value']) or metric.get('unit')=='%') and not metric.get('note'):raise ValueError('Percentage metrics require note with numerator, denominator and aggregation method')
    counts={m['label']:m['value'] for m in data['metrics']}
    for key in ('录音条数','我的待办','标记完成'):
        if key in counts and not re.fullmatch('[0-9]+',str(counts[key])):
            raise ValueError(key+' requires an unsigned count')
    if '我的待办' in counts and int(counts.get('标记完成',0))>int(counts['我的待办']):
        raise ValueError('Completed tasks exceed personal tasks')
    if 'rhythm' not in data:return
    r=data['rhythm']
    if not 0<=r['durationSampleCount']<=r['timeSampleCount']<=r['recordCount']:raise ValueError('rhythm sample counts are inconsistent')
    if r.get('dayparts'):
        expected=[('凌晨',0,360),('早间',360,720),('午后',720,1080),('晚间',1080,1440)]
        if [(x['label'],x['startMinute'],x['endMinute']) for x in r.get('daypartRanges',[])]!=expected:raise ValueError('Time bucket overlaps or nonstandard ranges: use the four canonical dayparts')
    for x in r.get('months',[]):
        if not re.fullmatch(r'(?:[1-9]|1[0-2]) 月',x['label']) or x['value']<=0:raise ValueError('Months must use 1–12 月 labels and include only months with data')
    if r.get('dailyStarts'):
        from datetime import date
        from collections import Counter
        days, by_month, by_week = set(), Counter(), Counter()
        for item in r['dailyStarts']:
            day=date.fromisoformat(item['date'])
            if day in days:raise ValueError('Duplicate dailyStarts date')
            days.add(day)
            by_month[day.month]+=item['count']
            by_week[day.weekday()]+=item['count']
        if r.get('monthBasis')!='startCount' or by_month!={int(x['label'].split()[0]):x['value'] for x in r.get('months',[])}:
            raise ValueError('dailyStarts must match monthly starts')
        if r.get('weekBasis')=='startCount' and r.get('week') and any(by_week[i]!=x['value'] for i,x in enumerate(r['week'])):
            raise ValueError('dailyStarts must match weekday starts')
    if r.get('startExtremes'):
        x=r['startExtremes']
        if x['earliest']>x['latest']:raise ValueError('Daily earliest/latest must be chronological local clock values; use hourlyStarts to describe midnight patterns')
    if 'hourlyStarts' in r and sum(r['hourlyStarts'])!=r['timeSampleCount']:raise ValueError('hourlyStarts must sum to timeSampleCount')
    months=[int(m['label'].split()[0]) for m in r.get('months',[])]
    if months!=sorted(set(months)):
        raise ValueError('Months must be distinct and in calendar order')
    hourly=r.get('hourlyStarts')
    if hourly:
        bins=[sum(hourly[i:i+6]) for i in range(0,24,6)]
        if r.get('dayparts') and bins!=[m['value'] for m in r['dayparts']]:
            raise ValueError('hourlyStarts conflicts with dayparts')
        active=[h for h,n in enumerate(hourly) if n]
        if r.get('startExtremes'):
            limits=[int(r['startExtremes'][k][:2]) for k in ('earliest','latest')]
            if not active or limits!=[active[0],active[-1]]:
                raise ValueError('hourlyStarts conflicts with startExtremes')
    if r.get('longestRecording') and 'recordingSeconds' in overview:
        total=overview['recordingSeconds']+overview.get('importedAudio',{}).get('seconds',0)
        longest=r['longestRecording']['seconds']
        if longest>max(overview['recordingSeconds'],overview.get('importedAudio',{}).get('seconds',0)):
            raise ValueError('Longest recording exceeds both recorded and imported audio totals')
        if r['population']=='recordings' and r['durationSampleCount']==r['recordCount'] and r['recordCount'] and total>longest*r['recordCount']:
            raise ValueError('Longest recording cannot be shorter than the known average')
    duration_totals=[]
    for key,basis_key in [('months','monthBasis'),('dayparts','daypartBasis'),('week','weekBasis')]:
        items=r.get(key,[])
        if not items:continue
        if basis_key not in r:raise ValueError('rhythm.'+basis_key+' is required; state count vs duration')
        duration=r[basis_key]=='durationHours'
        unit='h' if duration else ('场' if r['population']=='meetings' else '条')
        if any(x.get('unit')!=unit for x in items):raise ValueError('rhythm.'+key+': unit does not match declared basis')
        total=sum(x['value'] for x in items)
        if duration:duration_totals.append(total)
        elif total!=r['timeSampleCount'] or any(x['value']!=int(x['value']) for x in items):raise ValueError('rhythm.'+key+': counts must be integers and sum to timeSampleCount')
        if key=='week' and [x['label'] for x in items]!=['周一','周二','周三','周四','周五','周六','周日']:raise ValueError('rhythm.week uses seven days Monday through Sunday, in order')
        if key=='dayparts':
            ranges=r.get('daypartRanges',[])
            if not ranges or [x['label'] for x in ranges]!=[x['label'] for x in items]:raise ValueError('rhythm.daypartRanges must define every displayed time bucket')
            previous=0
            for bucket in ranges:
                if bucket['startMinute']!=previous or bucket['endMinute']<=previous:raise ValueError('Time buckets must cover a day without overlaps or gaps')
                previous=bucket['endMinute']
            if previous!=1440:raise ValueError('Time buckets must end at minute 1440')
    if duration_totals and max(duration_totals)-min(duration_totals)>0.05:raise ValueError('Duration distributions use inconsistent totals')

def font_face(text,full=False):
    faces=[]
    for name in ['serif','sans']:
        content=(ROOT/'assets/fonts'/('wrapped-'+name+'.woff')).read_bytes()
        if not full:
            try:
                from fontTools import subset
                from fontTools.ttLib import TTFont
                font=TTFont(io.BytesIO(content),recalcTimestamp=False);sub=subset.Subsetter();sub.populate(text=text);sub.subset(font);font.flavor='woff';out=io.BytesIO();font.save(out);content=out.getvalue()
            except ImportError:
                raise ValueError('Font subsetting requires fonttools; install it or choose --system-fonts. Full font embedding can make mobile HTML too large.')
        encoded=base64.b64encode(content).decode('ascii')
        faces.append("@font-face{font-family:'Wrapped "+name.title()+"';src:url(data:font/woff;base64,"+encoded+") format('woff');font-weight:400;font-style:normal;font-display:swap}")
    return '\n'.join(faces)

def topic_summary(data):
    rows=data.get('topicRecords',[])
    if not rows:
        return None
    ids=[r['sourceId'] for r in rows]
    if len(set(ids))!=len(ids) or not set(ids).issubset({s['id'] for s in data['sources']}):
        raise ValueError('Each topic record requires a distinct known audio source')
    timed=[r for r in rows if r.get('seconds',0)>0]
    seconds=sum(r['seconds'] for r in timed)
    overview=data['overview']
    if 'recordingSeconds' in overview and seconds>overview['recordingSeconds']+overview.get('importedAudio',{}).get('seconds',0)+.01:
        raise ValueError('Topic durations exceed total audio')
    counts={}
    for row in rows:
        for name in dict.fromkeys(row['topics']):
            counts[name]=counts.get(name,0)+1
    occurrences=sum(len(set(r['topics'])) for r in timed)
    rate=occurrences*3600/seconds if seconds else None
    return dict(count=len(counts),records=len(rows),timed=len(timed),occurrences=occurrences,
                rate=('<0.1' if rate<.05 else f'{rate:.1f}') if rate else None,
                breakdown='、'.join(f'{k}（{v} 条）' for k,v in sorted(counts.items(),key=lambda kv:-kv[1])))

def group_progress(data):
    """Bind by explicit topic, or by unique full citation match in older reports."""
    topics=[dict(t,steps=[dict(v) for v in t.get('turns',[])]) for t in data['themes']]
    other=[]
    for m in data.get('milestones',[]):
        ids=set(m.get('sourceIds',[]))
        if 'theme' in m:
            matches=[t for t in topics if t['title']==m['theme']]
            if len(matches)!=1:
                raise ValueError('Milestone theme must match exactly one theme title')
        else:
            matches=[t for t in topics if ids and ids<=set(t.get('sourceIds',[]))]
        step=dict(label=m['date']+' · '+m['status'],text=m['title'],detail=m['description'],
                  task=m.get('task',''),sourceIds=list(m.get('sourceIds',[])),note=m.get('note',''))
        if len(matches)!=1:
            other.append(step)
            continue
        steps=matches[0]['steps']
        same=[v for v in steps if ids and set(v['sourceIds'])==ids and 'detail' not in v]
        if len(same)==1:
            turn=same[0]
            step['text']=turn['text']
            step['detail']=' '.join(dict.fromkeys(x for x in [m['title'],m['description']] if x!=turn['text']))
            turn.update(step)
        else:
            steps.append(step)
    if other:
        topics.append(dict(title='其他关键进展' if topics else '关键进展',steps=other))
    dates={s['id']:s.get('date','') for s in data['sources']}
    def stamp(step):
        return max((dates.get(i,'').replace('-','.') for i in step.get('sourceIds',[])),default='')
    for t in topics:
        if all(re.fullmatch(r'\d{4}\.\d{2}\.\d{2}',stamp(v)) for v in t['steps']):
            t['steps'].sort(key=stamp)
    return dict(data,progress=topics)

def companion_card(pair,sources):
    """Count only distinct, reliably attributed meetings with the same person."""
    if not pair:
        return None
    memory = pair.get('memory','').strip()
    dates = {}
    qualified = {}
    for m in pair['meetings']:
        sid = m['sourceId']
        day = sources.get(sid,{}).get('date','').strip().replace('.','-').replace('/','-')
        try:
            day = date.fromisoformat(day[:10])
        except ValueError:
            continue
        if not m['partnerMarked'] or not (m.get('selfMarked') or m.get('selfIdentified')):
            continue
        if m.get('turns',2)<2 or m.get('markedTurns',1)<1:
            continue
        if 'turns' in m and m.get('markedTurns',0)>m['turns']:
            continue
        dates[sid] = day
        qualified[sid] = m
    ordered = sorted(dates,key=dates.get,reverse=True)
    marked = [qualified[s]['markedName'].strip() for s in ordered if qualified[s].get('markedName')]
    alias = marked[0] if marked else pair.get('alias','').strip()
    if not alias or re.fullmatch(r'(?:speaker|发言者|发言人|说话人|未知|匿名|我|你|本人)[ _-]*[0-9]*',alias,re.I):
        return None
    moments = [dates[s].strftime('%m.%d')+'  '+qualified[s]['moment'].strip()
               for s in ordered if qualified[s].get('moment','').strip()][:3]
    if len(set(dates.values()))<2:
        if marked and ordered:
            if not moments:
                moments=[memory or pair.get('topic') or '同场交流 '+dates[ordered[0]].strftime('%m.%d')]
            return dict(alias=alias,moments=moments,topic=pair.get('topic',''),singleDay=True,count=len(ordered))
        return None
    quotes = []
    for quote in [pair.get('dialogue'), *pair.get('dialogues', [])]:
        if not (quote and quote['sourceId'] in dates and qualified[quote['sourceId']].get('selfMarked') and quote['verified'] and quote['shareable']
                and all(quote[k].strip() for k in ('self','partner'))):
            continue
        rows = [dict(name='我',text=quote['self']),dict(name=alias,text=quote['partner'])]
        if quote['first']=='partner':
            rows.reverse()
        if quote['excerpt'].splitlines()==[r['name']+'：'+r['text'] for r in rows] and rows not in quotes:
            quotes.append(rows)
    meetings = list(qualified.values())
    stats = {}
    if all(m.get('meetingSeconds',0)>0 for m in meetings):
        stats['shared'] = sum(m['meetingSeconds'] for m in meetings)
    for m in meetings:
        x=m.get('exchange')
        if (not x or x['replies']>=m.get('turns',math.inf) or x['seconds']>m.get('meetingSeconds',math.inf)
                or x['words']>x['characters'] or bool(x['replies'])!=bool(x['seconds'])
                or bool(x['replies'])!=bool(x['characters'])):
            break
    else:
        stats.update({key:sum(m['exchange'][key] for m in meetings) for key in ('replies','characters','words','seconds')})
    dialogue = quotes[0] if quotes else None
    if not moments and not memory and not quotes:
        moments = [dates[s].strftime('%m.%d')+'  '+sources[s]['title']
                   for s in ordered if sources[s].get('title')][:3]
    return dict(title='和你一起的人',alias=alias,memory=memory,moments=moments,dialogue=dialogue,quotes=quotes,stats=stats,topic=pair.get('topic','').strip(),duo=pair.get('duo',''),
                count=f'一起开了 {len(dates)} 场会',sourceIds=list(dates))


def letter_paragraphs(text):
    """Blank lines delimit paragraphs. A single line break is a soft wrap."""
    text=re.sub(r'\\r\\n|\\[rn]|<br\s*/?>|\r\n?|\u2028','\n',text,flags=re.I)
    text=text.replace('\u2029','\n\n').replace('\u200b','').replace('\ufeff','')
    result=[]
    for block in re.split(r'\n\s*\n',text):
        block=block.strip()
        if not block:
            continue
        # Keep word boundaries in English without adding spaces in Chinese.
        block=re.sub(r'(?<=[A-Za-z0-9,.!?])[^\S\n]*\n[^\S\n]*(?=[A-Za-z0-9])',' ',block)
        result.append(re.sub(r'[^\S\n]*\n[^\S\n]*','',block))
    return result


def letter_blocks(closing):
    blocks=[]
    for field in ('quote','response','everyday','messageIntro','message'):
        value=closing.get(field)
        text=value.get('text') if isinstance(value,dict) else value
        parts=letter_paragraphs(text or '')
        for i,part in enumerate(parts):
            blocks.append(dict(field=field,text=part,last=i==len(parts)-1))
    return blocks or [dict(field='message',text='新年快乐。愿你有时间做喜欢的事，也有人愿意听你慢慢讲。',last=True)]


def reading_summary(data):
    """Remain readable if a viewer strips or blocks script execution."""
    overview,persona=data['overview'],data['persona']
    lines=['虚构演示数据'] if data['meta'].get('demo') else []
    notes=data.get('reflections',{})
    lines.extend(notes.get('hello','嗨，见字如面。').splitlines())
    lines.extend([overview['headline'],overview['description'],'01 我的会议人格'])
    lines.extend([(persona.get('code','')+' '+persona['name']).strip(),persona['tagline']])
    for a in persona.get('axes',[]):
        label='判断把握'
        lines.append(a['letter']+'  '+label+'  '+a['title'])
    for f in persona.get('facets',[]):
        lines.append(f['label']+' · '+f['text'])
    lines.extend(['02 我的节奏',overview['caption']])
    lines.extend(m['label']+'  '+str(m['value'])+m.get('unit','') for m in data['metrics'])
    if data.get('topicSummary'):
        lines.append('聊过的话题  '+str(data['topicSummary']['count'])+' 种')
    if notes.get('rhythm'):lines.append(notes['rhythm'])
    lines.append('03 我的主旋律')
    for topic in data.get('progress',[]):
        lines.append(topic['title'])
        for v in topic['steps']:
            lines.append(' · '.join(filter(None,[v['label'],v['text'],v.get('task')])))
    if notes.get('themes'):lines.append(notes['themes'])
    if data.get('partners'):
        lines.append(data['partners'][0]['title'])
        for card in data['partners']:
            lines.append(' · '.join(filter(None,[card['alias'],card['topic'],str(card['frequency'])+card['unit']])))
    lines.append('04 我的碎碎念')
    lines.extend([data['inspiration']['title'],data['inspiration']['description']])
    for entry in data['inspiration']['items']:
        lines.extend([entry['title'],entry['description']])
    if notes.get('life'):lines.append(notes['life'])
    lines.append('05 分享给我的好朋友')
    lines.extend(q['text'] for q in data.get('myQuotes',[])[:1])
    if notes.get('invites'):lines.append(notes['invites'][0])
    elif notes.get('invite'):lines.append(notes['invite'])
    lines.extend(['用浏览器打开，可查看完整回顾和分享卡片。','06 To be continued',
                  '亲爱的你，'])
    lines.extend(b['text'] for b in data['letterBlocks'])
    lines.append('一直听你说的 Moonix')
    # Preserve confidence information in viewers that disable JavaScript.
    summary=[]
    for line in lines:
        summary.append('<p>'+escape(line)+'</p>')
        for axis in persona['axes']:
            if line.startswith(axis['letter']+'  判断把握 '):
                value=axis['score']['fillPercent']
                letter=escape(axis['letter'])
                summary.append(f'<meter style="width:100%" min="0" max="100" value="{value}" aria-label="{letter} 判断把握"></meter>')
    return '<article class="reading-summary">'+''.join(summary)+'</article>'

TASK_NAMES = {
    '我的待办': ('我的待办','待办','待办数','行动项','待办数量','待办事项','待办总数','个人待办','代办','代办数','行动项数'),
    '标记完成': ('标记完成','已完成','完成数','已完成数','已完成待办','标记完成数'),
}

def task_name(metric):
    name = metric['label'].strip()
    return next((k for k,names in TASK_NAMES.items() if name in names), None)


def normalize_counts(data):
    metrics,seen=[],{}
    for m in data['metrics']:
        key=task_name(m)
        if not key:
            metrics.append(m)
            continue
        value=str(m['value']).strip()
        if not re.fullmatch('[0-9]+',value):
            raise ValueError('Invalid task count')
        if key in seen:
            if seen[key]!=int(value):
                raise ValueError('Conflicting task counts. Refetch full pages with --todos')
            continue
        seen[key]=int(value)
        metrics.append(dict(m,label=key,value=str(int(value))))
    if seen.get('我的待办')==0:
        raise ValueError('Unverified zero todos. Provide --todos or omit both task metrics.')
    if '标记完成' in seen and '我的待办' not in seen:
        raise ValueError('Completion count needs task total')
    return dict(data,metrics=metrics)


def with_todos(data,pages):
    """Consume private unfiltered Moonix results. Never embed rows in HTML."""
    def unpack(page):
        while isinstance(page,dict) and 'action_items' not in page:
            if page.get('isError'):
                raise ValueError('Moonix task query failed')
            if 'structuredContent' in page:page=page['structuredContent']
            elif 'data' in page:page=page['data']
            elif 'pages' in page:page=page['pages']
            else:break
        return page
    pages=unpack(pages)
    if isinstance(pages,dict):pages=[pages]
    if isinstance(pages,list):
        pages=[unpack(p) for p in pages]
    if not isinstance(pages,list) or not pages:raise ValueError('Missing todo pages')
    seen={}
    for index,page in enumerate(pages):
        if not isinstance(page,dict) or not isinstance(page.get('action_items'),list):
            raise ValueError('Expected Moonix action_items')
        if page.get('isError') or page.get('completed') is not None:
            raise ValueError('Expected successful unfiltered task pages')
        if page.get('has_more') is not (index<len(pages)-1):
            raise ValueError('Incomplete todo pagination')
        for row in page['action_items']:
            if not isinstance(row,dict) or not row.get('id') or type(row.get('completed')) is not bool:
                raise ValueError('Missing todo ID or completion state')
            if row.get('adoption_status')!='accepted' or row.get('deleted_at'):
                raise ValueError('Expected active accepted todos only. Check list endpoint and filters')
            key=str(row['id'])
            if key in seen and seen[key]!=row['completed']:raise ValueError('Conflicting todo states')
            seen[key]=row['completed']
    if any(type(p.get('total_count')) is not int or p['total_count']!=len(seen) for p in pages):
        raise ValueError('Todo total_count mismatch. Refetch all pages without completed filter')
    if not seen and any(task_name(m) and re.search('[1-9]',str(m['value'])) for m in data['metrics']):
        raise ValueError('Empty todo pages contradict positive counts. Refetch unfiltered pages')
    metrics=[m for m in data['metrics'] if not task_name(m)]
    metrics.extend([dict(label='我的待办',value=str(len(seen)),caption='已采纳的个人待办，含已完成项。'),
                    dict(label='标记完成',value=str(sum(seen.values())),caption='按待办勾选状态统计。')])
    return dict(data,metrics=metrics)


def verify_spoken_edit(original, text):
    """Only delete disfluencies/restarts and edit punctuation. Never add content."""
    def words(t):
        return re.sub(r'[，。！？、,!?；;：:“”「」…\s]', '', t)
    raw,clean=words(original),words(text)
    if not clean or len(text)>60:
        raise ValueError('Select a shorter complete thought')
    # Keep numeric values, negation, conditions and uncertainty in the same order.
    protected=r'不|没|无|别|未|非|只要|除非|如果|可能|也许|大概|应该|必须|有时|似乎|\d+'
    if re.findall(protected,raw)!=re.findall(protected,clean):
        raise ValueError('Edit changes a qualifier or number')
    from difflib import SequenceMatcher
    for op,a,b,_,_ in SequenceMatcher(None,raw,clean,autojunk=False).get_opcodes():
        if op=='equal':
            continue
        part=raw[a:b]
        noise=r'(?:嗯|呃|唔|啊|哎|呦|哟|那个|就是|这个嘛)+'
        filler=re.fullmatch(noise,part)
        rest=re.sub('^'+noise+'|'+noise+'$', '',part)
        repeat=bool(rest) and (raw[b:].startswith(rest) or raw[:a].endswith(rest))
        if op!='delete' or not (filler or repeat):
            raise ValueError('Select a verbatim excerpt or only remove filler and repetitions')


def apply_account(data,info):
    name=(info.get('name') or '').strip()
    if not name:
        raise ValueError('Moonix account has no display name')
    return dict(data,meta=dict(data['meta'],displayName=name,demo=False))


def build(data,full_fonts=False,logo=None,system_fonts=False,todo_pages=None):
    if todo_pages is not None:
        data=with_todos(data,todo_pages)
    else:
        data=normalize_counts(data)
    logo_data=''
    if logo is None and (ROOT/'assets/brand/moonix.svg').exists():logo=ROOT/'assets/brand/moonix.svg'
    if logo:
        logo=Path(logo);mime={'.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.webp':'image/webp','.svg':'image/svg+xml'}.get(logo.suffix.lower())
        if not mime:raise ValueError('Logo must be SVG, JPG, PNG or WebP')
        logo_data='data:'+mime+';base64,'+base64.b64encode(logo.read_bytes()).decode('ascii')
    schema=json.loads((ROOT/'references/report-data.schema.json').read_text(encoding='utf-8'))
    data={k:v for k,v in data.items() if k not in ('echoes','bridges')}  # Accept older reports.
    if isinstance(data.get('share'),dict):
        data['share']={k:v for k,v in data['share'].items() if k not in ('workTitle','workCaption')}
    validate(data,schema,schema)
    sources={s['id']:s for s in data['sources']}
    longest=data.get('rhythm',{}).get('longestRecording',{})
    if longest.get('reflection'):
        proof=longest.get('detailExcerpt','').strip()
        if not proof or not any(proof in sources.get(sid,{}).get('excerpt','') for sid in longest.get('sourceIds',[])):
            raise ValueError('Longest recording needs a verbatim detail from its own source')
    pairs=data.pop('companions',[])
    if 'companion' in data:
        pairs=[*pairs,data.pop('companion')]
    people={}
    singles={}
    for pair in pairs:
        person=companion_card(pair,sources)
        if person:
            key=pair.get('personKey',person['alias'].casefold())
            if person.pop('singleDay',False):
                singles[key]=person
                continue
            if key not in people or len(person['sourceIds'])>len(people[key]['sourceIds']):
                people[key]=person
    if people:
        # Compare like with like. Missing reply counts must never become zeros.
        group=list(people.values())
        replies=all('replies' in p['stats'] for p in group) and any(p['stats']['replies'] for p in group)
        for person in group:
            person['frequency']=person['stats']['replies'] if replies else len(person['sourceIds'])
            person['unit']='次' if replies else '场'
        group.sort(key=lambda p:(-p['frequency'],-len(p['sourceIds'])))
        for i,person in enumerate(group):
            freq=person['frequency']
            ratio=freq/group[0]['frequency']
            if not i or freq!=group[i-1]['frequency']:
                rank=i+1
            person.update(rank=rank,ratio=ratio)
        data['partners']=group
        data['encounters']=[v for k,v in singles.items() if k not in people]
    memories=[]
    for q in data.get('recall',[]):
        if len(set(x.strip() for x in q['options']))!=len(q['options']) or q['answer']>=len(q['options']):
            raise ValueError('Recall options must be distinct and include the answer')
        # Only play memories with a dated, verbatim piece of supporting context.
        source=sources.get(q['sourceIds'][0],{})
        proof=q.get('eventExcerpt','').strip()
        if not proof:
            continue
        if not source.get('date') or proof not in source.get('excerpt','') or q['options'][q['answer']] not in proof:
            raise ValueError('Recall answer must occur in the dated source excerpt')
        memories.append({k:v for k,v in q.items() if k!='eventExcerpt'})
    data=dict(data,recall=memories)
    seen_quotes=set()
    for q in data.get('myQuotes',[])+data.get('voiceExtras',[]):
        key=re.sub(r'[^\w]','',q['text']).casefold()
        if not key or key in seen_quotes:
            raise ValueError('Repeated or empty personal quote')
        seen_quotes.add(key)
        if 'original' in q:
            verify_spoken_edit(q['original'],q['text'])
        if not q['text'].strip() or q.get('original',q['text']) not in sources.get(q['sourceIds'][0],{}).get('excerpt',''):
            raise ValueError('Personal quote must match the cited source excerpt')
    for axis in data['persona'].get('axes',[]):
        for e in axis['evidence']:
            if not set(e['sourceIds'])<=sources.keys():
                raise ValueError('Unknown citation source ID')
            if e['kind']=='crossConversation' and (not e.get('anchorSourceIds') or not set(e['anchorSourceIds'])<=sources.keys()):
                raise ValueError('Cross-conversation evidence requires known identity anchor sources')
    data=dict(data,persona=calibrated(data['persona']))
    check_references(data);check_content_contract(data)
    persona=data['persona']
    for axis in persona.get('axes',[]):
        axis.pop('support',None)
    if persona.get('code'):
        code=persona['code']
        seen=set()
        for field in ('name','tagline','summary'):
            text=re.sub(r'(?i)(?:你的\s*)?(?:MeetingBTI\s*[·：:｜-]?\s*)?\b'+code+r'\b','',persona[field]).strip(' ·：:｜—-')
            key=re.sub(r'[\s。！？!?,，.]','',text)
            persona[field]='' if key in seen else text
            seen.add(key)
        persona['name']=persona['name'] or '会议中的你'
    for field in ('myQuotes','voiceExtras'):
        if data.get(field):
            data[field]=[dict(text=q['text'],sourceIds=q['sourceIds'],**({'note':'口语略作整理，原文见下方。'} if q.get('original') else {})) for q in data[field]]
    notes=dict(data.get('reflections',{}))
    if not notes.get('hello'):
        name='' if data['meta'].get('demo') else data['meta'].get('displayName','')
        notes['hello']=('嗨，'+name+'。' if name else '嗨，见字如面。')+'\n岁末了，想陪你回听几段声音。'
    if not data['meta'].get('demo') and data['meta'].get('displayName'):
        lines=notes['hello'].splitlines()
        if len(lines)>1:
            lines[0]='亲爱的 '+data['meta']['displayName'].strip()+'，'
        notes['hello']='\n'.join(lines)
    if not data.get('myQuotes'):
        notes.pop('invites',None)
    data=dict(data,reflections=notes)
    summary=topic_summary(data)
    data={k:v for k,v in data.items() if k!='topicRecords'}
    if summary:
        data['topicSummary']=summary
    data['metrics']=[dict(m,value=data['overview']['hours'],unit='小时') if m['label']=='累计音频时长' and 'hours' in data['overview'] else m for m in data['metrics']]
    data=group_progress(data)
    data['letterBlocks']=letter_blocks(data.get('closing',{}))
    fallback=reading_summary(data)
    css=(ROOT/'assets/report.css').read_text(encoding='utf-8');js=(ROOT/'assets/report.js').read_text(encoding='utf-8');template=(ROOT/'assets/report.template.html').read_text(encoding='utf-8')
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('&','\\u0026').replace('<','\\u003c').replace('>','\\u003e').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    fonts='' if system_fonts else font_face(json.dumps(data,ensure_ascii=False)+js+template+fallback+'0123456789',full_fonts)
    # A single substitution pass prevents user text that resembles a placeholder from being reinterpreted.
    values={'CANON':base64.b64encode((ROOT/'assets/canon.mp3').read_bytes()).decode('ascii'),'SUMMARY':fallback,'FONT_FACE':fonts,'REPORT_CSS':css,'REPORT_JS':js,'REPORT_DATA':payload}
    html=re.sub(r'\{\{('+'|'.join(values)+r')\}\}',lambda m:values[m[1]],template)
    if logo_data:html=html.replace('<a class="brand" href="#top">moonix</a>','<a class="brand" href="#top"><img class="brand-logo" alt="Moonix" src="'+logo_data+'"></a>')
    license_text=(ROOT/'assets/fonts/OFL.txt').read_text(encoding='utf-8').replace('</','<\\/')
    html=html.replace('<script id="report-data"', '<script type="text/plain" id="font-license">'+license_text+'</script><script id="report-data"',1)
    if len(html.encode('utf-8'))>4*1024*1024:raise ValueError('HTML exceeds 4 MiB; use subset/system fonts and concise source excerpts. Do not silently truncate user facts.')
    return html

def main():
    ap=argparse.ArgumentParser();ap.add_argument('data',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--system-fonts',action='store_true',help='Lightweight offline mode with platform fonts');ap.add_argument('--logo',type=Path,help='Exact logo file; embedded without redrawing');ap.add_argument('--full-fonts',action='store_true',help='Skip optional fontTools subsetting');ap.add_argument('--todos',type=Path,help='Unfiltered moonix_list_my_todos response page or array of pages');ap.add_argument('--scores',type=Path,help='Write aggregate MeetingBTI scores without excerpts');ap.add_argument('--account-info',type=Path);args=ap.parse_args()
    try:
        if args.scores and args.scores.resolve() in {x.resolve() for x in (args.data,args.output,args.todos,args.account_info) if x}:
            raise ValueError('Choose a distinct path for --scores')
        from report_bundle import publish, paths, IMAGES
        images, archive = paths(args.output)
        if args.output.suffix.lower() not in ('.html','.htm'):
            raise ValueError('Choose an HTML output file')
        outputs = [args.output,archive,*(images/n for n in IMAGES)]
        inputs = [args.data,args.todos,args.logo,args.scores,args.account_info]
        if {p.resolve() for p in outputs} & {p.resolve() for p in inputs if p}:
            raise ValueError('Bundle paths must be distinct from inputs and scores')
        data=json.loads(args.data.read_text(encoding='utf-8'))
        if args.account_info:
            data=apply_account(data,json.loads(args.account_info.read_text(encoding='utf-8')))
        result=build(data,args.full_fonts,args.logo,args.system_fonts,json.loads(args.todos.read_text(encoding="utf-8")) if args.todos else None)
        publish(args.output,result)
        if args.scores:
            payload=result.split('<script id="report-data" type="application/json">',1)[1].split('</script>',1)[0]
            axes=json.loads(payload)['persona'].get('axes',[])
            scores={a['key']:a['score'] for a in axes}
            args.scores.parent.mkdir(parents=True,exist_ok=True)
            args.scores.write_text(json.dumps(scores,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    except (ValueError,OSError) as e:print('Build failed: '+str(e),file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())

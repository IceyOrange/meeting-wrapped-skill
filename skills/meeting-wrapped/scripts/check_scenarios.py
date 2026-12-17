"""Behavioral regression cases: all 16 types, optional sections, explicit fallback."""
import copy,itertools,json,re,shutil
from build_report import ROOT,build,group_progress,validate,check_references,check_content_contract
from playwright.sync_api import sync_playwright

def main():
 data=json.loads((ROOT/'examples/demo.json').read_text(encoding='utf-8'));schema=json.loads((ROOT/'references/report-data.schema.json').read_text(encoding='utf-8'));base=build(data);cases=[]
 library={}
 for line in (ROOT/'references/persona-copy.md').read_text().splitlines()[2:]:
  cols=[v.strip() for v in line.strip('|').split('|')]
  if re.fullmatch('[EI][SN][TF][JP]',cols[0]):library[cols[0]]=cols[1:]
 assert len(library)==16
 for letters in itertools.product('IE','SN','TF','JP'):
  x=copy.deepcopy(data);x['persona']['code']=''.join(letters)
  for axis,letter in zip(x['persona']['axes'],letters):axis['letter']=letter
  for i in (0,2):
   name,tagline=library[x['persona']['code']][i:i+2]
   x['persona'].update(name=name,tagline=tagline,facets=[dict(label='讨论时',text='先把问题说清楚。',sourceIds=['demo-1']),dict(label='验证时',text='用一个任务试试原型。',sourceIds=['demo-2'])])
   cases.append(('type-'+''.join(letters)+str(i),copy.deepcopy(x)))
 for key in ['milestones','rhythm','echoes','closing','share']:
  x=copy.deepcopy(data);x.pop(key)
  cases.append(('without-'+key,x))
 x=copy.deepcopy(data);x['persona'].pop('axes');x['persona'].pop('code');x['persona']['fallbackReason']='仅有外部材料，缺少可确认的本人发言或个人文字，尚不能完成四维分析。';cases.append(('explicit-fallback',x))
 x=copy.deepcopy(x)
 for key in ['milestones','rhythm','extremes','extremesScope','speaking','echoes','questions','quiz','closing','share']:x.pop(key,None)
 x.pop('myQuotes',None);x.pop('topicRecords',None);x['themes']=[];x['sources']=[];x['inspiration']['items']=[];x['overview'].pop('hours');x['overview'].pop('days');x['persona'].pop('sourceIds',None)
 cases.append(('minimal',x))
 for label,early,late in [('夜猫子型','01:30','12:00'),('朝九晚六型','09:00','18:30'),('早鸟开场型','06:30','17:00'),('晚间开场型','12:00','21:00'),('自己的节奏型','11:00','15:00')]:
  x=copy.deepcopy(data)
  x['rhythm']['startExtremes'].update(earliest=early,latest=late);x['rhythm'].pop('hourlyStarts',None)
  cases.append(('timing-'+label,x))
 for seconds in [30,7200,14400,16200,18001]:
  x=copy.deepcopy(data);x.pop('myQuotes',None);x.pop('topicRecords',None);x['rhythm']['longestRecording']['seconds']=seconds;x['overview']['importedAudio']['seconds']=0;x['overview']['recordingSeconds']=seconds*x['rhythm']['recordCount'];total=x['overview']['recordingSeconds']+x['overview']['importedAudio']['seconds'];x['overview']['hours']=format(total/3600,'.1f');x['overview']['days']=format(total/86400,'.2f');cases.append(('duration-'+str(seconds),x))
 with sync_playwright() as p:
  options={'headless':True,'args':['--no-sandbox']};exe=shutil.which('chromium')
  if exe:options['executable_path']=exe
  b=p.chromium.launch(**options)
  for name,case in cases:
   validate(case,schema,schema);check_references(case);check_content_contract(case)
   payload=json.dumps(group_progress(case),ensure_ascii=False).replace('<','\\u003c').replace('&','\\u0026')
   html=re.sub(r'(<script id="report-data" type="application/json">).*?(</script>)',lambda m:m[1]+payload+m[2],base,flags=re.S)
   for width in [375,1440]:
    q=b.new_page(viewport={'width':width,'height':900});errors=[];q.on('pageerror',lambda e:errors.append(str(e)));q.set_content(html);assert not errors,(name,errors)
    assert q.locator('#personality').is_visible(),name
    if name.startswith('type-'):
     q.locator('.persona-facets summary').click()
     assert q.locator('.persona-facets .info').count()==2
     assert q.locator('.share-caption').first.inner_text()==case['persona']['name']
     assert q.locator('.share-quote').first.inner_text()==case['myQuotes'][0]['text']
    if name.startswith('timing-'):assert q.locator('#rhythm-type h3').inner_text()==name[len('timing-'):]
    if name.startswith('duration-'):
     seconds=int(name.split('-')[1]);q.locator('.longest-recording summary').click();text=q.locator('.longest-reaction').inner_text();assert ('忘记' in text or '忘了' in text)==(seconds>14400),(seconds,text)
    assert not q.locator('#memory-quiz,#next-meeting,#speaking').count(),name
    if case['persona'].get('axes'):
     assert q.locator('.axis-tab').count()==4,name
     assert q.locator('.share-code').first.inner_text()==case['persona']['code'],name
     assert ''.join(q.locator('.axis-letter').all_text_contents())==case['persona']['code'],name
    else:
     assert q.locator('.axis-tab').count()==0
     assert case['persona']['fallbackReason'] in q.locator('.persona').inner_text()
    assert q.evaluate('document.documentElement.scrollWidth<=innerWidth'),name
    q.close()
  b.close()
 print(str(len(cases))+' scenarios × 2 widths passed: all types, each optional section absent, explicit fallback and minimal input. Chromium only.')
if __name__=='__main__':main()

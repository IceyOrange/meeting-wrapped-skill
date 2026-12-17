"""Behavioral regression cases: all 16 types, optional sections, explicit fallback."""
import copy,itertools,json,re,shutil
from build_report import ROOT,build,validate,check_references,check_content_contract
from playwright.sync_api import sync_playwright

def main():
 data=json.loads((ROOT/'examples/demo.json').read_text(encoding='utf-8'));schema=json.loads((ROOT/'references/report-data.schema.json').read_text(encoding='utf-8'));base=build(data);cases=[]
 for letters in itertools.product('IE','SN','TF','JP'):
  x=copy.deepcopy(data);x['persona']['code']=''.join(letters)
  for axis,letter in zip(x['persona']['axes'],letters):axis['letter']=letter
  cases.append(('type-'+''.join(letters),x))
 for key in ['milestones','rhythm','extremes','speaking','echoes','questions','quiz','closing','share']:
  x=copy.deepcopy(data);x.pop(key)
  if key=='extremes':x.pop('extremesScope')
  cases.append(('without-'+key,x))
 x=copy.deepcopy(data);x['persona'].pop('axes');x['persona'].pop('code');x['persona']['fallbackReason']='仅有外部材料，缺少可确认的本人发言或个人文字，尚不能完成四维分析。';cases.append(('explicit-fallback',x))
 x=copy.deepcopy(x)
 for key in ['milestones','rhythm','extremes','extremesScope','speaking','echoes','questions','quiz','closing','share']:x.pop(key,None)
 x['themes']=[];x['sources']=[];x['inspiration']['items']=[];x['overview'].pop('hours');x['overview'].pop('days');x['persona'].pop('sourceIds',None)
 cases.append(('minimal',x))
 with sync_playwright() as p:
  options={'headless':True,'args':['--no-sandbox']};exe=shutil.which('chromium')
  if exe:options['executable_path']=exe
  b=p.chromium.launch(**options)
  for name,case in cases:
   validate(case,schema,schema);check_references(case);check_content_contract(case)
   payload=json.dumps(case,ensure_ascii=False).replace('<','\\u003c').replace('&','\\u0026')
   html=re.sub(r'(<script id="report-data" type="application/json">).*?(</script>)',lambda m:m[1]+payload+m[2],base,flags=re.S)
   for width in [375,1440]:
    q=b.new_page(viewport={'width':width,'height':900});errors=[];q.on('pageerror',lambda e:errors.append(str(e)));q.set_content(html);assert not errors,(name,errors)
    assert q.locator('#personality').is_visible(),name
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

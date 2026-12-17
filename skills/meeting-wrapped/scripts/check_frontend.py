"""Optional Chromium checks. Requires playwright and its browser or system chromium."""
import argparse,json,shutil,tempfile
from pathlib import Path
from build_report import ROOT,build

def main():
    try:from playwright.sync_api import sync_playwright
    except ImportError:raise SystemExit('Optional check requires playwright and Chromium. No dependencies were installed.')
    ap=argparse.ArgumentParser();ap.add_argument('--update-reference',action='store_true',help='Replace screenshots using ONLY bundled fictional demo data');args=ap.parse_args()
    data=json.loads((ROOT/'examples/demo.json').read_text(encoding='utf-8'));assert data['meta']['demo'] is True
    html=build(data)
    with tempfile.TemporaryDirectory() as td,sync_playwright() as p:
        exe=shutil.which('chromium');options={'headless':True,'args':['--no-sandbox']}
        if exe:options['executable_path']=exe
        b=p.chromium.launch(**options)
        for w,h in [(320,740),(375,812),(430,932),(600,960),(844,390),(1024,800),(1440,1000)]:
            mobile=w<1024;q=b.new_page(viewport={'width':w,'height':h},is_mobile=mobile,has_touch=mobile);errors=[];requests=[];q.on('pageerror',lambda e:errors.append(str(e)));q.on('request',lambda r:requests.append(r.url));q.set_content(html);q.evaluate('document.fonts.ready');q.add_style_tag(content='html{scroll-behavior:auto!important}')
            assert not errors,errors
            assert not any(url.startswith(('http:','https:')) for url in requests),requests
            assert q.locator('#report-content>section').count()==12+(1 if data.get('quiz') else 0)
            assert q.evaluate('document.documentElement.scrollWidth<=innerWidth'),w
            assert q.locator('.stat .value,.extreme .value').evaluate_all('(es)=>es.every(e=>e.scrollWidth<=e.clientWidth+1)'),w
            assert q.locator('.share-code').first.inner_text()==data['persona']['code']
            assert data['overview']['note'] not in q.locator('.hero-number').inner_text()
            assert q.locator('.hero-caption').inner_text().startswith(data['overview']['caption'])
            assert q.locator('#rhythm .chart-meta').count()==3
            assert '按开始次数' in q.locator('#rhythm .chart-meta').nth(1).inner_text()
            assert '按开始日期' in q.locator('#rhythm .chart-meta').nth(2).inner_text()
            colors=[]
            for key in ['EI','SN','TF','JP']:
                action=q.locator('#axis-tab-'+key);action.tap() if mobile else action.click();colors.append(q.locator('.persona').evaluate('(e)=>getComputedStyle(e).backgroundColor'))
            assert len(set(colors))==4
            action=q.locator('#axis-tab-SN');action.tap() if mobile else action.click()
            source=q.locator('#axis-SN .info')
            if mobile:
                source.tap();q.wait_for_timeout(250);note=q.locator('.touch-sheet');assert note.is_visible();r=note.bounding_box();assert r['x']>=0 and r['y']>=0 and r['y']+r['height']<=h+1
                note.locator('button').tap();assert note.is_hidden()
            else:source.hover();assert q.locator('.note-panel').is_visible();q.keyboard.press('Escape')
            action=q.locator('#share-tab-1');action.tap() if mobile else action.click();assert q.locator('#share-panel-1').is_visible()
            action=q.locator('#share-tab-0');action.tap() if mobile else action.click()
            with q.expect_download() as dl:
                action=q.locator('.share-toolbar>.action');action.tap() if mobile else action.click()
            dl.value.save_as(str(Path(td)/'share.svg'));svg=(Path(td)/'share.svg').read_text(encoding='utf-8');assert data['share']['caption'] in svg;assert data['share']['note'] not in svg;assert data['persona']['code'] in svg
            if data.get('quiz'):
                q.locator('.quiz-option').nth(0).click();assert '这次差一点' in q.locator('.quiz-feedback').inner_text()
                assert q.locator('.quiz-option[data-result=correct]').count()==1
                q.locator('.quiz-box .question-actions button').last.click()
                q.locator('.quiz-option').nth(data['quiz'][0]['correctIndex']).click();assert '记得真准' in q.locator('.quiz-feedback').inner_text()
                q.locator('.quiz-feedback .info').click();assert q.locator('.note-panel').is_visible();q.keyboard.press('Escape')
            q.locator('#next-meeting .primary').click();assert '先验证' in q.locator('#next-meeting blockquote').inner_text()
            # Active chapter follows page scroll; no script-driven page jump is allowed.
            q.locator('#themes').evaluate('(e)=>scrollTo(0,e.getBoundingClientRect().top+scrollY-90)');q.wait_for_function('document.querySelector(".chapter-nav [aria-current]")?.hash==="#themes"')
            if w==375:
                client=q.context.new_cdp_session(q);before=q.evaluate('scrollY');r=q.locator('.chapter-nav').bounding_box();x=150;y=r['y']+r['height']-6
                client.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
                for dy in [10,20,30,40]:client.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y-dy}]})
                client.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});q.wait_for_timeout(150);assert q.evaluate('scrollY')>before
            if args.update_reference and w in [375,1440]:
                q.evaluate('scrollTo(0,0)');q.locator('#axis-tab-SN').evaluate('(e)=>e.click()');q.locator('#share-tab-0').evaluate('(e)=>e.click()');q.evaluate('document.activeElement?.blur()');q.locator('.feedback').evaluate_all('(es)=>es.forEach(e=>e.textContent="")');q.screenshot(path=str(ROOT/'examples'/('reference-mobile.png' if w==375 else 'reference-desktop.png')),full_page=True)
            q.close()
        b.close()
    print('Passed: seven sizes, portrait/landscape, no remote requests, touch notes, tabs, active navigation and SVG with source scope. Chromium simulation; not physical-device/Safari coverage.')
if __name__=='__main__':main()

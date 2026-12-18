"""Optional Chromium checks. Requires playwright and its browser or system chromium."""
import argparse,json,shutil,tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from build_report import ROOT,build

def main():
    try:from playwright.sync_api import sync_playwright
    except ImportError:raise SystemExit('Optional check requires playwright and Chromium. No dependencies were installed.')
    ap=argparse.ArgumentParser();ap.add_argument('--update-reference',action='store_true',help='Replace screenshots using ONLY bundled fictional demo data');args=ap.parse_args()
    data=json.loads((ROOT/'examples/demo.json').read_text(encoding='utf-8'));assert data['meta']['demo'] is True
    html=build(data)
    axes=json.loads(html.split('<script id="report-data" type="application/json">')[1].split("</script>")[0])["persona"]["axes"]
    with tempfile.TemporaryDirectory() as td,sync_playwright() as p:
        exe=shutil.which('chromium');options={'headless':True,'args':['--no-sandbox']}
        if exe:options['executable_path']=exe
        b=p.chromium.launch(**options)
        for w,h in [(320,740),(375,812),(430,932),(600,960),(844,390),(1024,800),(1440,1000)]:
            mobile=w<1024;q=b.new_page(viewport={'width':w,'height':h},is_mobile=mobile,has_touch=mobile);errors=[];requests=[];q.on('pageerror',lambda e:errors.append(str(e)));q.on('request',lambda r:requests.append(r.url));q.set_content(html);q.evaluate('document.fonts.ready');q.add_style_tag(content='html{scroll-behavior:auto!important}')
            assert not errors,errors
            assert not any(url.startswith(('http:','https:')) for url in requests),requests
            assert q.locator('#report-content>section').count()==6
            glyphs=q.locator("svg.axis-letter")
            assert glyphs.count()==4
            for index,axis in enumerate(axes):
                g=glyphs.nth(index)
                assert g.is_visible() and g.locator("stop").first.get_attribute("offset")==(str(axis["score"]["fillPercent"]).removesuffix(".0")+"%" if axis.get("score") else "0%")
                assert g.locator("linearGradient").get_attribute("gradientUnits")=="userSpaceOnUse"
                assert "url(" in g.locator("text").evaluate("el=>getComputedStyle(el).fill")
            assert q.evaluate('document.documentElement.scrollWidth<=innerWidth'),w
            assert q.locator('.stat .value,.extreme .value').evaluate_all('(es)=>es.every(e=>e.scrollWidth<=e.clientWidth+1)'),w
            assert q.locator('.share-code').first.inner_text()==data['persona']['code']
            assert data['overview']['note'] not in q.locator('.hero-number').inner_text()
            assert q.locator('.hero-caption').inner_text().startswith(data['overview']['caption'])
            assert q.locator('#rhythm .rhythm-plot:visible').count()==1
            assert '按录音开始次数' in q.locator('#rhythm .chart-meta').nth(1).inner_text()
            assert q.locator('#rhythm-week .bar-row').count()==7
            for key in ['week','dayparts','months']:
                q.locator('#rhythm-tab-'+key).click();assert q.locator('#rhythm .rhythm-plot:visible').count()==1
            assert not q.locator('#memory-quiz,#next-meeting,#speaking,#extremes').count()
            assert not q.locator('.chapter-nav a[href="#extremes"]').count()
            assert q.locator('.longest-recording summary').inner_text().startswith('你还记得你录制最长的一次是哪一次吗？')
            assert q.locator('.rhythm-tabs button').count()==3
            q.locator('#rhythm-tab-dayparts').click()
            assert q.locator('#rhythm-dayparts #rhythm-type').is_visible()
            mark=q.locator('.time-mark').first
            mark.tap() if mobile else mark.hover()
            assert data['rhythm']['startExtremes']['earliest'] in q.locator('.note-panel').inner_text()
            q.keyboard.press('Escape')
            q.locator('#rhythm-tab-months').click()
            assert q.locator('#rhythm-dayparts .time-mark').count()==2
            assert q.locator('#rhythm-dayparts .info').count()==5
            q.locator('.longest-recording summary').click();assert q.locator('.longest-answer').is_visible()
            assert q.locator('.share-customize').evaluate('(e)=>!!e.previousElementSibling?.classList.contains("feedback")')
            assert q.locator('.share-logo').first.evaluate('(e)=>getComputedStyle(e).backgroundColor')=='rgba(0, 0, 0, 0)'
            colors=[]
            for key in ['EI','SN','TF','JP']:
                action=q.locator('#axis-tab-'+key);action.tap() if mobile else action.click();colors.append(q.locator('#personality').evaluate('(e)=>getComputedStyle(e).backgroundColor'))
            assert len(set(colors))==4
            action=q.locator('#axis-tab-SN');action.tap() if mobile else action.click()
            source=q.locator('#axis-SN .info')
            if mobile:
                source.tap();q.wait_for_timeout(250);note=q.locator('.touch-sheet');assert note.is_visible();r=note.bounding_box();assert r['x']>=0 and r['y']>=0 and r['y']+r['height']<=h+1
                note.locator('button').tap();assert note.is_hidden()
            else:source.hover();assert q.locator('.note-panel').is_visible();q.keyboard.press('Escape')
            action=q.locator('#share-tab-1');action.tap() if mobile else action.click();assert q.locator('#share-panel-1').is_visible()
            action=q.locator('#share-tab-0');action.tap() if mobile else action.click()
            if w<=640:
                for tab in [1,0]:
                    q.locator(f'#share-tab-{tab}').click()
                    assert q.locator('.share:visible').evaluate("""el=>{
                      const r=el.getBoundingClientRect(),m=el.querySelector('.motif svg').getBoundingClientRect();
                      const quote=el.querySelector('.share-quote').getBoundingClientRect();
                      return m.width>80 && m.top>r.top && m.bottom<=quote.top+1 && m.right<r.right && m.left>r.left
                    }"""),w
            with q.expect_download() as dl:
                action=q.locator('.share-toolbar>.action');action.tap() if mobile else action.click()
            def verify_png(download):
                import struct,base64
                raw=download.path().read_bytes()
                assert download.suggested_filename.endswith('.png') and raw.startswith(bytes.fromhex('89504e470d0a1a0a'))
                size=q.locator('.share:visible').evaluate('e=>{const r=e.getBoundingClientRect();return [Math.round(r.width*3),Math.round(r.height*3)]}')
                assert list(struct.unpack('>II',raw[16:24]))==size
                assert raw==base64.b64decode(q.locator('.save-preview img').get_attribute('src').split(',')[1])
            verify_png(dl.value)
            preview=q.locator('.save-preview img')
            preview.wait_for(timeout=5000)
            with q.expect_download() as png:
                q.locator('.save-preview a').click()
            assert png.value.path().read_bytes()[:8]==bytes.fromhex('89504e470d0a1a0a')
            q.locator('.save-preview > button').click()
            assert not preview.count()
            for style in ['paper','purple','forest']:
                moon=q.locator('#share-panel-0 [data-phase]')
                prior=moon.get_attribute('data-phase')
                q.locator('.share-swatch[data-style="'+style+'"]').click()
                q.wait_for_function("!document.querySelector('#share-panel-0 [data-phase]').getAttribute('data-phase').includes('undefined')")
                assert q.locator('.share-swatch[aria-pressed=true]').count()==1
                assert q.locator('#share-panel-0').get_attribute('data-style')==style
                with q.expect_download() as themed:q.locator('.share-toolbar>.action').click()
                verify_png(themed.value)
                assert moon.get_attribute('data-phase')!=prior
            assert q.locator('.share-swatch').count()==3
            assert q.locator('#share-panel-0 .share-vector,.share-art').count()==0
            old=q.locator('#share-panel-0 .share-quote').inner_text()
            q.get_by_role('button',name='换一句描述').click()
            fresh=q.locator('#share-panel-0 .share-quote').inner_text()
            assert q.locator('#share-panel-0 .share-invite').inner_text()==data['reflections']['invites'][1]
            assert fresh!=old and not q.locator('.share-customize select').count()
            assert q.locator('#share-panel-0 .share-code').inner_text()==data['persona']['code']
            with q.expect_download() as cycled:q.locator('.share-toolbar>.action').click()
            verify_png(cycled.value)
            q.locator('.share-next').click()
            selected=data['myQuotes'][2]['text']
            assert q.locator('#share-panel-0 .share-quote').inner_text()==selected
            with q.expect_download() as custom_dl:q.locator('.share-toolbar>.action').click()
            verify_png(custom_dl.value)
            q.locator('#share-tab-1').click()
            with q.expect_download() as highlight:q.locator('.share-toolbar>.action').click()
            verify_png(highlight.value)
            q.locator('#share-tab-0').click()
            # Active chapter follows page scroll; no script-driven page jump is allowed.
            q.locator('#themes').evaluate('(e)=>scrollTo(0,e.getBoundingClientRect().top+scrollY-90)');q.wait_for_function('document.querySelector(".chapter-nav [aria-current]")?.hash==="#themes"')
            if w==375:
                client=q.context.new_cdp_session(q);before=q.evaluate('scrollY');r=q.locator('.chapter-nav').bounding_box();x=150;y=r['y']+r['height']-6
                client.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
                for dy in [10,20,30,40]:client.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y-dy}]})
                client.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});q.wait_for_timeout(150);assert q.evaluate('scrollY')>before
            if args.update_reference and w in [375,1440]:
                q.locator('.share-next').click();q.wait_for_timeout(450);q.evaluate('scrollTo(0,0)');q.locator('#axis-tab-SN').evaluate('(e)=>e.click()');q.locator('#share-tab-0').evaluate('(e)=>e.click()');q.evaluate('document.activeElement?.blur()');q.locator('.feedback').evaluate_all('(es)=>es.forEach(e=>e.textContent="")');q.screenshot(path=str(ROOT/'examples'/('reference-mobile.png' if w==375 else 'reference-desktop.png')),full_page=True)
            q.close()
        b.close()
    print('Passed: seven sizes, portrait/landscape, no remote requests, touch notes, tabs, active navigation and PNG dimensions and preview bytes. Chromium simulation; not physical-device/Safari coverage.')
if __name__=='__main__':main()

"""Exercise offline reading and atypical inputs with the fictional fixture."""
import json
import shutil
from playwright.sync_api import sync_playwright
from build_report import ROOT, build

data = json.loads((ROOT / 'examples/demo.json').read_text())
assert data['meta']['demo']
data['metrics'].reverse()
data['meta']['displayName'] = 'MoonixLongNameWithoutSpaces'
data['metrics'][-2]['value'] = '123456'
data['persona']['tagline'] = '想法从问题开始，答案从一次次试验中慢慢浮现。'
html = build(data, system_fonts=True)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    offline = browser.new_page(java_script_enabled=False, offline=True)
    offline.set_content(html)
    assert data['persona']['name'] in offline.locator('.reading-summary').inner_text()
    for width in [320, 390, 768, 1280]:
        page = browser.new_page(viewport=dict(width=width, height=820), offline=True, reduced_motion='reduce')
        page.set_content(html)
        assert not page.locator('.reading-summary').count()
        assert page.locator('#stats .stat').count()==3
        assert '123456' in page.locator('#share-panel-0 .share-metrics').inner_text()
        assert '标记完成' not in page.locator('#share-panel-0 .share-metrics').inner_text()
        for tab in [0,1]:
            page.locator('#share-tab-'+str(tab)).click()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
            assert page.locator('.share:visible').evaluate('e=>e.scrollWidth<=e.clientWidth+1'), width
        page.locator('#share-tab-0').click()
        page.locator('.share-toolbar .action').focus()
        page.locator('.share-next').click()
        chosen=page.locator('#share-panel-0 .share-quote').inner_text()
        page.locator('#share-tab-1').click()
        assert page.locator('#share-panel-1 .share-quote').inner_text()==data['myQuotes'][0]['text']
        page.locator('#share-tab-0').click()
        assert page.locator('#share-panel-0 .share-quote').inner_text()==chosen
        with page.expect_download() as result:
            page.locator('.share-toolbar .action').evaluate('e=>e.click()')
        import base64
        png=result.value.path().read_bytes()
        assert png.startswith(bytes.fromhex("89504e470d0a1a0a"))
        assert png==base64.b64decode(page.locator(".save-preview img").get_attribute("src").split(",")[1])
        page.close()
    browser.close()
print('Offline summary and long data passed')

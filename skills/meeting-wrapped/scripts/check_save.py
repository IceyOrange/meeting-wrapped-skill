"""Exercise restricted browser paths with fictional data in Chromium."""

import json,shutil,base64
from playwright.sync_api import sync_playwright
from build_report import ROOT,build

def main():
    html=build(json.loads((ROOT/'examples/interactive.json').read_text()))
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'))
        for width in (375,1200):
            page=browser.new_page(viewport=dict(width=width,height=900))
            page.set_default_timeout(6000)
            page.set_content(html)
            page.evaluate("window.print=()=>{}")
            page.locator('.print').click()
            page.get_by_text('打印报告',exact=True).click()
            assert page.locator('.report-save p').is_visible()
            with page.expect_download() as dl:page.locator('.report-save a').click()
            saved=dl.value.path().read_text()
            assert 'font-license' in saved
            page.set_content(saved)
            assert page.locator('section h2').count()==6
            page.evaluate("""()=>{
              HTMLAnchorElement.prototype.click=()=>{};
              window.XMLSerializer=class{serializeToString(){throw Error('blocked')}};
              navigator.canShare=()=>true;
              navigator.share=async ({files})=>{window.shared=files[0]};
            }""")
            page.locator('.share-next').click()
            page.locator('.share-toolbar>.action').click()
            img=page.locator('.save-preview img')
            img.wait_for()
            assert img.evaluate('i=>i.naturalWidth')==round(page.locator('#share-panel-0').bounding_box()['width']*3)
            page.get_by_text('系统分享',exact=True).click()
            assert page.evaluate('window.shared.type')=='image/png'
            assert page.evaluate('window.shared.size')==len(base64.b64decode(img.get_attribute('src').split(',')[1]))
            page.locator('.share-swatch[data-style=purple]').click()
            assert not img.count()
            page.evaluate("()=>{HTMLCanvasElement.prototype.toDataURL=()=>{throw Error('blocked')}}")
            page.locator('.share-toolbar>.action').click()
            assert '截图' in page.locator('.save-preview [role=status]').inner_text()
            page.close()
        browser.close()
    print('HTML round-trip, blocked print/download, canvas fallback, mock file sharing and screenshot fallback passed.')
if __name__=='__main__':main()

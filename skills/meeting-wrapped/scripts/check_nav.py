"""Navigation travel, sticky offsets, keyboard and desktop behavior."""
import shutil
import json
from playwright.sync_api import sync_playwright
from build_report import ROOT,build

def main():
    html=build(json.loads((ROOT/'examples/interactive.json').read_text()))
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'))
        for width,height in [(320,740),(390,844),(844,390),(1440,900)]:
            mobile=width<1024
            q=browser.new_page(viewport=dict(width=width,height=height),has_touch=mobile,is_mobile=mobile)
            q.set_default_timeout(3500)
            q.set_content(html)
            q.evaluate('document.fonts.ready')
            q.add_style_tag(content='html{scroll-behavior:auto!important}')
            def scroll(y):
                q.evaluate('y=>scrollTo(0,y)',y)
                q.wait_for_timeout(300)
            def visible():
                return q.locator('.chapter-nav').evaluate('n=>n.getBoundingClientRect().bottom>0')
            scroll(0)
            assert visible()
            scroll(450)
            assert visible()!=mobile,width
            scroll(446)
            assert visible()!=mobile
            scroll(400)
            assert visible()
            q.locator('.chapter-nav a[href="#themes"]').click()
            q.wait_for_timeout(320)
            assert q.locator('#themes-title').bounding_box()['y']>=q.locator('.chapter-nav').evaluate('n=>n.getBoundingClientRect().bottom')
            if mobile:
                assert not visible()
                q.locator('.chapter-nav a').first.focus()
                q.wait_for_timeout(300)
                assert visible()
            scroll(0)
            assert visible()
            q.close()
        browser.close()
    print('Mobile, landscape, keyboard return, anchor clearance and sticky desktop passed.')

if __name__=='__main__':main()

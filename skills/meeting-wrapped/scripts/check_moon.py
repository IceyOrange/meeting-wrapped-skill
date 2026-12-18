"""Check actual phase movement, including reduced motion and repeated taps."""
import json
import shutil

from playwright.sync_api import sync_playwright
from build_report import ROOT, build


def main():
    html = build(json.loads((ROOT / 'examples/interactive.json').read_text()))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=shutil.which('chromium'))
        for width, motion in [(375, 'no-preference'), (1440, 'no-preference'), (375, 'reduce')]:
            page = browser.new_page(viewport=dict(width=width, height=800), reduced_motion=motion)
            page.set_content(html)
            page.evaluate("""() => {
              const moon=document.querySelector('#share-panel-0 .motif');
              window.framesSeen=new Set();
              new MutationObserver(()=>framesSeen.add(moon.querySelector('path').getAttribute('d')))
                .observe(moon,{childList:true});
              moon.parentElement.scrollIntoView({block:'center',behavior:'instant'});
            }""")
            page.locator('.share-swatches').scroll_into_view_if_needed()
            page.wait_for_selector('.hint-colors', timeout=3000)
            animations = page.locator('.share-swatches').evaluate(
                'el => el.getAnimations({subtree:true}).filter(a=>a.animationName==="palette-hint").length')
            assert animations == (0 if motion == 'reduce' else 3)
            for style in [None, 'paper', 'paper', 'forest']:
                if style:
                    page.evaluate('framesSeen.clear()')
                    page.locator(f'.share-swatch[data-style="{style}"]').click()
                    assert not page.locator('.hint-colors').count()
                page.wait_for_timeout(1650 if style else 2600)
                count = page.evaluate('framesSeen.size')
                assert count <= 1 if motion == 'reduce' else count >= 4, (width, motion, style, count)
            page.close()
        browser.close()
    print('Moon entry, repeated color taps and reduced motion passed.')


if __name__ == '__main__':
    main()

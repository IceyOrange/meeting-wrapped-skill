"""Check painted pixels, including the all-high case. Needs Pillow and Playwright."""
import re
import io
import json
import shutil

from PIL import Image
from playwright.sync_api import sync_playwright

from build_report import ROOT, build


def main():
    html=build(json.loads((ROOT/'examples/interactive.json').read_text()))
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'))
        for width in (375,1440):
            page=browser.new_page(viewport={'width':width,'height':900},device_scale_factor=2)
            page.set_content(html)
            page.evaluate('document.fonts.ready')
            # Keep identical glyphs, stroke, and background while varying the level.
            for letters in ['ESTJ','INFP']:
                counts=[]
                for level in [30,57,82,100]:
                    prefix,body=html.split('<script id="report-data" type="application/json">')
                    raw,rest=body.split('</script>',1)
                    data=json.loads(raw)
                    for axis,letter in zip(data['persona']['axes'],letters):
                        axis['letter']=letter
                        axis['score']['fillPercent']=level
                    page.set_content(prefix+'<script id="report-data" type="application/json">'+json.dumps(data)+'</script>'+rest)
                    page.evaluate("document.fonts.ready")
                    pixels=[]
                    for glyph in page.locator('svg.axis-letter').all():
                        image=Image.open(io.BytesIO(glyph.screenshot())).convert('L')
                        pixels.append(sum(image.histogram()[:170]))
                    counts.append(pixels)
                for letter,series in zip(letters,zip(*counts)):
                    assert all(a<b for a,b in zip(series,series[1:])),(width,letter,series)
            for random_value in [0,0.99999]:
                page.evaluate('''r=>{Math.random=()=>r}''', random_value)
                sample=re.sub(r'"fillPercent":[0-9.]+','"fillPercent":80',html)
                page.set_content(sample)
                glyph=page.locator('.axis-letter').first
                expected='80%'
                assert glyph.get_attribute('data-fill')==expected
                page.locator('#axis-tab-TF').click()
                assert glyph.get_attribute('data-fill')==expected
                assert page.locator('.axis-percent').count()==0 and '%' not in page.locator('.axis-tabs').inner_text()
                assert page.locator('.confidence .fill-key').count()==3
            page.close()
        browser.close()
    print('All eight glyphs show increasing fill at the specified levels on mobile and desktop.')


if __name__=='__main__':main()

"""Export the default cards from a locally built, trusted report, without browser downloads."""
import argparse
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--width',type=int,default=390,choices=range(320,1921),metavar='320..1920')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'))
        page=browser.new_page(viewport=dict(width=args.width,height=1100),device_scale_factor=3,
                              reduced_motion='reduce',offline=True)
        page.set_content(args.report.read_text(encoding='utf-8'))
        page.evaluate('document.fonts.ready')
        page.add_style_tag(content='.chapter-nav,.share .info,.skip{visibility:hidden!important}')
        page.locator('#share-panel-0').wait_for(timeout=5000)
        for i,label in enumerate(['会议人格','会议高光']):
            tab=page.locator('#share-tab-'+str(i))
            if not tab.count():continue
            tab.click()
            card=page.locator('#share-panel-'+str(i))
            path=args.output/('Moonix-'+label+'.png')
            card.screenshot(path=str(path),omit_background=True,animations='disabled')
            print(path)
        browser.close()


if __name__=='__main__':main()

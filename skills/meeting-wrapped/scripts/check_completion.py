"""Complete all type combinations without changing already evidenced choices."""
import itertools,json,shutil
from playwright.sync_api import sync_playwright
from build_report import ROOT,build

data=json.loads((ROOT/'examples/interactive.json').read_text())
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    q=b.new_page(viewport={'width':320,'height':880})
    q.set_default_timeout(3000)
    for known in (0,1,2,3,4):
        persona=dict(data['persona'],axes=data['persona']['axes'][:known])
        persona.pop('code')
        html=build(dict(data,persona=persona),system_fonts=True)
        for choices in itertools.product((0,1),repeat=4-known):
            q.set_content(html)
            expected=data['persona']['code'][:known]
            for pair,choice in zip(('EI','SN','TF','JP')[known:],choices):
                q.locator('.preference-panel button').nth(choice).evaluate('b=>b.click()')
                expected+=pair[choice]
            assert q.locator('#share-panel-0 .share-code').inner_text()==expected
            assert not q.locator('.preference-panel button').count()
            assert q.evaluate('document.documentElement.scrollWidth<=innerWidth')
    b.close()
print('31 completion paths passed')

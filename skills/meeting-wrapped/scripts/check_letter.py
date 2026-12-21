"""Soft wrapping must not change the letter's paragraphs or line layout."""
import json,shutil
from playwright.sync_api import sync_playwright
from build_report import build, ROOT, letter_blocks

data=json.loads((ROOT/'examples/interactive.json').read_text(encoding='utf-8'))
original=build(data)
for key,sep in zip(('response','messageIntro','message'),('\r\n','<br>',r'\n')):
    if key not in data['closing']:continue
    value=data['closing'][key]
    data['closing'][key]=value.replace('，','，'+sep).replace('\n\n',r'\n\n')
wrapped=build(data)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'))
    page=b.new_page(offline=True,reduced_motion='reduce')
    for width in [320,375,390,430,768,1024,1440]:
        page.set_viewport_size(dict(width=width,height=900))
        layouts=[]
        for html in (original,wrapped):
            page.set_content(html)
            page.evaluate('document.fonts.ready')
            paragraphs=page.locator('.personal-letter p')
            assert paragraphs.count()==len(letter_blocks(data['closing']))+2
            assert paragraphs.evaluate_all("ps=>ps.every(p=>p.clientWidth>=p.scrollWidth-1 && getComputedStyle(p).whiteSpace==='normal')")
            layouts.append(paragraphs.evaluate_all('ps=>ps.map(p=>[p.textContent,p.offsetHeight])'))
        assert layouts[0]==layouts[1],width
    b.close()
print('Letter layout passed at seven widths')

"""Export a built report to script-free HTML, PDF and three PNG share styles.
Requires Playwright/Chromium; leaves original interactive HTML untouched.
"""
import argparse,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
 ap=argparse.ArgumentParser();ap.add_argument('html',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--quote-index',type=int,default=0);args=ap.parse_args();args.output.mkdir(parents=True,exist_ok=True)
 with sync_playwright() as p:
  opts={'headless':True,'args':['--no-sandbox']};exe=shutil.which('chromium')
  if exe:opts['executable_path']=exe
  b=p.chromium.launch(**opts);page=b.new_page(viewport={'width':1080,'height':1000},device_scale_factor=2);page.set_content(args.html.read_text(encoding='utf-8'));page.evaluate('document.fonts.ready');page.emulate_media(reduced_motion='reduce');page.add_style_tag(content='.share .info{display:none!important}')
  for kind in [0,1]:
   if page.locator('#share-tab-'+str(kind)).count():
    page.locator('#share-tab-'+str(kind)).click()
    if page.locator('.share-next').is_visible():
     for _ in range(args.quote_index):page.locator('.share-next').click()
    for style in ['forest','paper','purple']:
     page.locator(f'.share-swatch[data-style="{style}"]').click()
     page.locator('#share-panel-'+str(kind)).screenshot(path=str(args.output/('share-'+str(kind)+'-'+style+'.png')))
  page.locator('.share-swatch[data-style="forest"]').click();page.locator('#share-tab-0').click()
  page.evaluate('''()=>{const license=document.getElementById('font-license')?.textContent||'';document.querySelectorAll('.axis-panel,.echo-panel').forEach(e=>{e.hidden=false;if(e.classList.contains('rhythm-plot')){const h=document.createElement('h3');h.textContent=({"rhythm-months":"按月","rhythm-week":"按星期","rhythm-dayparts":"按时段"})[e.id];e.prepend(h)}});document.querySelectorAll('.source-list').forEach(e=>e.open=true);document.querySelectorAll('script,.chapter-nav,.axis-tabs,.tabs,.print,.share-toolbar,.share-customize,.action,.info,.note-panel,.feedback,.skip').forEach(e=>e.remove());document.querySelector('#share-panel-1')?.remove();const s=document.createElement('style');s.textContent='.axis-panel,.echo-panel,.rhythm-plot{margin:22px 0}.source-list{font-size:12px}';document.head.append(s);const l=document.createElement('pre');l.hidden=true;l.id='font-license';l.textContent=license;document.body.append(l)}''')
  static='<!doctype html>'+page.locator('html').evaluate('(e)=>e.outerHTML');assert '<script' not in static.lower();(args.output/'reading.html').write_text(static,encoding='utf-8')
  page.add_style_tag(content='@media print{body{font-size:12px;line-height:1.7}main{max-width:none;padding:0 12px}section{padding:18px 0!important}.section-head{margin-bottom:14px}.section-head h2{font-size:24px}.deck{font-size:12px;margin-top:6px}.hero{padding:18px 0}.hero h1{font-size:34px}.hero-description{font-size:13px}.hero-number{padding:20px}.hero-number .value{font-size:64px}.persona{padding:22px;gap:20px}.persona h3{font-size:25px}.axis-panel{margin:12px 0!important}.persona-summary,.axis-description,.theme p,.milestone p{font-size:12px;line-height:1.75}.theme,.extreme{padding:14px 0}.letter{padding:22px 24px 0}.letter blockquote{font-size:26px}#share{display:none}}')
  page.pdf(path=str(args.output/'reading.pdf'),format='A4',print_background=True,margin={'top':'14mm','bottom':'14mm','left':'8mm','right':'8mm'})
  page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(args.output/'reading-mobile.png'),full_page=True);b.close()
 print(args.output)
if __name__=='__main__':main()

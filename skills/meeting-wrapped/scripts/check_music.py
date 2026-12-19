"""Test offline audio and the first gesture path under both autoplay policies."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import shutil,sys

with sync_playwright() as pw:
    for allowed in (True,False):
        policy='no-user-gesture-required' if allowed else 'document-user-activation-required'
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--autoplay-policy='+policy])
        page=browser.new_page(viewport=dict(width=320,height=760),offline=True)
        page.set_default_timeout(5000)
        page.set_content(Path(sys.argv[1]).read_text(encoding='utf-8'))
        page.wait_for_selector('.music')
        assert page.eval_on_selector('#canon','a=>a.autoplay && a.loop && !a.muted && a.volume>0')
        if not allowed:
            page.wait_for_timeout(400)
            if page.eval_on_selector('#canon','a=>a.paused'):
                page.locator('.hero h1').click()
        page.wait_for_function('document.querySelector("#canon").currentTime>0.1')
        assert page.locator('.music').get_attribute('aria-pressed')=='true'
        page.locator('.music').click()
        page.wait_for_function('document.querySelector("#canon").paused')
        page.locator('.hero h1').click()
        page.evaluate("window.dispatchEvent(new Event('pageshow'))")
        assert page.eval_on_selector('#canon','a=>a.paused')
        page.locator('.music').click()
        page.wait_for_function('!document.querySelector("#canon").paused')
        print(policy,'passed')
        browser.close()

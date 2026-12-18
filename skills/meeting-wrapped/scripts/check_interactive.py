"""Exercise the optional context, quotes and recall controls with fictional records."""
import json
import shutil
from playwright.sync_api import sync_playwright
from build_report import build, ROOT


def main():
    data=json.loads((ROOT/'examples/interactive.json').read_text(encoding='utf-8'))
    html=build(data)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        for w in [320,390,1440]:
            q=b.new_page(viewport={'width':w,'height':900})
            q.set_default_timeout(4000)
            q.set_content(html)
            assert q.locator('svg.axis-letter').evaluate_all(
                "els=>els.map(e=>e.getAttribute('data-fill'))")==['26.7%','57.1%','50%','26.7%']
            q.locator('.persona-facets summary').click()
            angles=q.locator('.angle-list strong')
            old=angles.all_text_contents()
            q.locator('.persona-facets .angle-next').click()
            assert set(old)!=set(angles.all_text_contents())
            assert q.locator('section h2').all_text_contents()==['我的会议人格','我的节奏','我的主旋律','我的碎碎念','分享给我的好朋友','To be continued']
            assert q.locator('.greeting p').all_text_contents()==data['reflections']['hello'].splitlines()
            assert not q.locator('.section-head .deck').count()
            seen=old+angles.all_text_contents()
            q.locator('.persona-facets .angle-next').click()
            seen.extend(angles.all_text_contents())
            assert len(set(seen))==len(data['persona']['facets'])
            assert q.locator('.voice-line').inner_text().startswith(data['voiceExtras'][0]['text'])
            assert data['voiceExtras'][0]['text'] not in q.locator('#share').inner_text()
            q.locator('[aria-label=下一句原话]').click()
            assert q.locator('.voice-line').inner_text().startswith(data['myQuotes'][0]['text'])
            q.locator('[aria-label=上一句原话]').click()
            assert q.locator(".heat-labels span").all_text_contents()==["5月","6月","7月","8月"]
            assert q.locator(".heat-strip button").count()==103
            q.locator(".heat-strip [data-date='2026-06-09']").click()
            assert "4 次开场" in q.locator(".heat-key").inner_text()
            assert q.locator(".personal-letter p").count()>=5
            assert q.locator(".egg-item").count()==2
            assert q.locator('.topic-turns li').count()==4
            assert q.locator("#rhythm + #themes").count()==1
            assert not q.locator("#milestones,#echoes").count()
            assert q.locator(".progress-topic").first.locator(".progress-task").count()==2
            assert q.locator('#share-panel-0 .share-quote').inner_text()==data['myQuotes'][0]['text']
            options=q.locator('.recall-options button')
            options.first.click()
            assert '再想想' in q.locator('.recall').inner_text()
            options.nth(1).click()
            assert '答对了' in q.locator('.recall').inner_text()
            q.locator('.recall .angle-next').click()
            options.first.click()
            assert q.locator('.recall .info').count()==1
            assert q.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert q.locator('#themes > .companion:last-child').is_visible()
            assert q.locator('.companion .info').count()==1
            assert not q.locator('.partner-row').count()
            picker=q.locator('.companion select')
            assert picker.input_value()=='0'
            img=q.locator('.duo-art')
            assert img.is_visible()
            for snippet in ['35 次','5,870 字','3,395 个词','27 分钟','0.019 天']:
                assert snippet in img.get_attribute('alt')
            for snippet in ['只能留一句','主角了',data['companions'][0]['memory'],'先讲功能']:
                q.locator('.duo-next').click()
                assert snippet in img.get_attribute('alt')
            first=img.get_attribute('src')
            dots=q.locator('.duo-colors button')
            assert dots.count()==3
            assert dots.evaluate_all('els=>els.map(e=>e.title)')==['流墨','涟漪','潮汐']
            for n in (1,2):
                dots.nth(n).click()
                assert dots.nth(n).get_attribute('aria-pressed')=='true'
                assert img.get_attribute('src')!=first
                first=img.get_attribute('src')
            for i,person in enumerate(data['companions']):
                picker.select_option(str(i))
                button=q.locator('.duo-next')
                assert button.is_visible() and '1/4' in button.inner_text()
                assert '我的'+person['roleLabel']+'搭子：'+person['alias'] in img.get_attribute('alt')
                button.click()
                assert '2/4' in button.inner_text()
                assert person['dialogues'][-2]['self'] in img.get_attribute('alt')
            picker.select_option('0')
            picker.select_option('3')
            assert dots.nth(2).get_attribute('aria-pressed')=='true'
            assert img.get_attribute('src')!=first
            assert data['companions'][3]['alias'] in img.get_attribute('alt')
            assert q.evaluate('document.documentElement.scrollWidth<=innerWidth')
            live=q.locator('.duo-live')
            live.scroll_into_view_if_needed()
            if w==390:
                q.emulate_media(reduced_motion='no-preference')
                q.wait_for_function("document.querySelector('.duo-live').toDataURL()!==document.querySelector('.duo-art').src")
                q.emulate_media(reduced_motion='reduce')
                still=live.evaluate('e=>e.toDataURL()')
                q.wait_for_timeout(200)
                assert still==live.evaluate('e=>e.toDataURL()')
            q.locator('.partner-share').click()
            assert live.evaluate('e=>e.toDataURL()')==img.get_attribute('src')
            assert q.locator('.duo-dialog img').get_attribute('src')==img.get_attribute('src')
            assert q.locator('.duo-dialog').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
            with q.expect_download() as dl:q.locator('.duo-dialog a').click()
            import base64
            assert dl.value.path().read_bytes()==base64.b64decode(img.get_attribute('src').split(',')[1])
            q.keyboard.press('Escape')
            assert not q.locator('.duo-dialog').is_visible()
            q.locator('.longest-recording summary').click()
            assert data['rhythm']['longestRecording']['reflection'] in q.locator('.longest-reaction').inner_text()
            q.set_content(build({k:v for k,v in data.items() if k not in ('companion','companions')},system_fonts=True))
            assert q.locator('#closing').is_visible()
            assert not q.locator('.companion,.duo-dialog,.partner-share').count()
            assert '和你一起的人' not in q.locator('body').inner_text()
            q.close()
        b.close()
    print('Context, quotes, topic turns and recall passed at three widths.')


if __name__=='__main__':
    main()

"""Exercise the optional context, quotes and recall controls with fictional records."""
import json
import shutil
from playwright.sync_api import sync_playwright
from build_report import build, ROOT


def check_limits(browser, original):
    from copy import deepcopy
    data=deepcopy(original)
    data['myQuotes']=[]
    data['reflections']['invites']=[]
    data['recall']=[]
    for i in range(12):
        sid=f'life-{i}'
        text=f'今天试做第{i+1}道菜。'
        data['sources'].append(dict(id=sid,date='2026.07.08',title='虚构练习',excerpt=text))
        data['myQuotes'].append(dict(original['myQuotes'][0],text=text,sourceIds=[sid]))
        data['reflections']['invites'].append(f'来尝尝第{i+1}道！')
        if i<5:
            data['recall'].append(dict(original['recall'][0],sourceIds=[sid],eventExcerpt=text,
                question=f'第{i+1}次试做说了什么？',options=[text,'明天再试。'],answer=0))
    data['topicRecords']=[dict(sourceId='life-0',topics=['饮食与烹饪','朋友与社交','运动与健身','旅行与出行'])]
    page=browser.new_page(viewport=dict(width=375,height=780),reduced_motion='reduce')
    page.set_default_timeout(4000)
    page.set_content(build(data,system_fonts=True))
    for i in range(5):
        assert f'{i+1} / 5' in page.locator('.recall-step').text_content()
        page.locator('.recall-options button').first.click()
        if i<4:
            page.locator('.recall .angle-next').click()
    assert not page.locator('.recall .angle-next').count()
    assert page.locator('.voice-buttons .meta').inner_text().endswith('/ 6')
    for quote in data['myQuotes']:
        assert page.locator('.share-quote').first.text_content()==quote['text']
        page.locator('.share-next').click()
    assert page.locator('.share-quote').first.text_content()==data['myQuotes'][0]['text']
    page.close()


def main():
    data=json.loads((ROOT/'examples/interactive.json').read_text(encoding='utf-8'))
    html=build(data)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        check_limits(b,data)
        for w in [320,390,1440]:
            q=b.new_page(viewport={'width':w,'height':900})
            q.set_default_timeout(4000)
            q.set_content(html)
            assert q.locator('.confidence .fill-key:visible').count()==3
            assert not q.locator('.persona .kind-word').count()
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
            assert q.locator(".personal-letter p").count()>=3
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
            assert q.locator('.companion').evaluate("e=>getComputedStyle(e).backgroundColor")=='rgba(0, 0, 0, 0)'
            assert q.locator('.companion .info').count()==1
            q.mouse.move(1,1)
            q.add_style_tag(content='html{scroll-behavior:auto!important}')
            rows=q.locator('.partner-row')
            assert rows.count()==4 and not q.locator('.duo-live,.partner-share').count()
            assert rows.locator('.rank-value strong').all_text_contents()==['35','26','16','12']
            widths=rows.locator('.rank-bar').evaluate_all('els=>els.map(e=>e.getBoundingClientRect().width)')
            assert all(a>b for a,b in zip(widths,widths[1:]))
            for i,person in enumerate(data['companions']):
                row=rows.nth(i)
                assert person['topic'] in row.inner_text() and person['memory'] not in row.inner_text()
                if w==1440:row.hover()
                elif w==390:row.focus()
                else:row.click()
                note=q.locator('#wrapped-note')
                assert note.is_visible() and person['memory'] in note.inner_text()
                q.keyboard.press('Escape')
                assert not note.is_visible()
            assert q.evaluate('document.documentElement.scrollWidth<=innerWidth')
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

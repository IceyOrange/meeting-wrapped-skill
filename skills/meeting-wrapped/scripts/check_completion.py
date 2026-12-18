"""Regression checks for direct read-only results and calendar boundaries."""
import json,shutil
from playwright.sync_api import sync_playwright
from build_report import ROOT,build

data=json.loads((ROOT/'examples/interactive.json').read_text())
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    q=b.new_page(viewport={'width':320,'height':880})
    q.set_default_timeout(3000)
    for known in range(5):
        persona=dict(data['persona'],axes=data['persona']['axes'][:known])
        persona.pop('code')
        if known==4:persona['tagline']='你的 MeetingBTI · ENTP'
        if known<4:
            try:build(dict(data,persona=persona),system_fonts=True)
            except ValueError:continue
            raise AssertionError('Incomplete axes accepted')
        q.set_content(build(dict(data,persona=persona),system_fonts=True))
        assert not q.locator('.preference-panel').count()
        assert '你的 MeetingBTI' not in q.locator('#personality').inner_text()
        if known==4:
            assert ''.join(q.locator('.axis-letter').all_text_contents())=='ENTP'
            assert q.locator('#share-panel-0 .share-code').inner_text()=='ENTP'
        assert q.evaluate('document.documentElement.scrollWidth<=innerWidth')
    for dates,heat in [(['2026-01-01','2026-02-28'],False),
                       (['2026-01-01','2026-03-01'],True),
                       (['2025-12-01','2026-01-09','2026-02-10'],True)]:
        rhythm=dict(data['rhythm'])
        for key in ('week','dayparts','hourlyStarts','longestRecording','startExtremes'):
            rhythm.pop(key,None)
        rhythm.update(months=[dict(label=f'{n} 月',value=1,unit='条') for n in sorted(int(t[5:7]) for t in dates)],
                      timeSampleCount=len(dates),durationSampleCount=len(dates),
                      dailyStarts=[dict(date=t,count=1) for t in dates])
        q.set_content(build(dict(data,rhythm=rhythm),system_fonts=True))
        assert q.locator('#rhythm-months .heat-strip').is_visible()==heat
        if not heat:assert q.locator('#rhythm-months .bar-row').count()==2
    b.close()
print('Direct results, no preference quiz, two/three months, gap and year boundary passed')

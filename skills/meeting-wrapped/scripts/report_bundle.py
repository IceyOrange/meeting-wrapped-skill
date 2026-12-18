"""Capture the default view of a freshly built, trusted report offline."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import shutil
import struct

CARD = 'Moonix-会议人格.png'
SECTIONS = {
    '.hero': '00-问候.png',
    '#personality': '01-我的会议人格.png',
    '#rhythm': '02-我的节奏.png',
    '#themes': '03-我的主旋律.png',
    '#inspiration': '04-我的碎碎念.png',
    '#share': '05-分享给我的好朋友.png',
    '#closing': '06-to-be-continue.png',
}
IMAGES = (CARD, *SECTIONS.values())


def paths(report):
    return report.with_name(report.stem+'-images'), report.with_name(report.stem+'-bundle.zip')


def size(data):
    if data[:8] != b'\x89PNG\r\n\x1a\n' or data[-8:] != b'IEND\xaeB`\x82':
        raise ValueError('Incomplete PNG')
    return struct.unpack('>II', data[16:24])


def capture(html, directory):
    try:
        from playwright.sync_api import sync_playwright, Error
    except ImportError as exc:
        raise ValueError('Install playwright and Chromium before building') from exc
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
            page = browser.new_page(viewport={'width':960,'height':1100},
                                    device_scale_factor=3, reduced_motion='reduce', offline=True)
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.set_content(html)
            page.add_style_tag(content='.chapter-nav,.skip,.share .info{visibility:hidden!important} .hero{margin-inline:-36px;padding-inline:36px} html{scroll-behavior:auto!important}')
            page.evaluate('''async () => {
                await document.fonts.ready;
                await Promise.all([...document.images].map(i=>i.decode()));
                await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
            }''')
            if errors or page.locator('#report-content>section').count()!=6:
                raise ValueError('Report failed to render: '+str(errors))
            for selector, name in {'#share-panel-0':CARD, **SECTIONS}.items():
                node = page.locator(selector)
                node.wait_for(timeout=5000)
                rect = node.bounding_box()
                data = node.screenshot(animations='disabled', omit_background=name==CARD)
                w,h = size(data)
                if abs(w-rect['width']*3)>6 or abs(h-rect['height']*3)>6:
                    raise ValueError('Incomplete capture: '+name)
                (directory/name).write_bytes(data)
            browser.close()
    except Error as exc:
        raise ValueError('PNG capture failed. Check Playwright and Chromium. '+str(exc)) from exc


def verify(report):
    images, archive = paths(report)
    with ZipFile(archive) as z:
        if z.namelist()!=[report.name,*IMAGES] or z.read(report.name)!=report.read_bytes():
            raise ValueError('Incorrect report bundle')
        for name in IMAGES:
            data = (images/name).read_bytes()
            if min(size(data))<100 or data!=z.read(name):
                raise ValueError('Missing or inconsistent capture: '+name)


def publish(report, html):
    images, archive = paths(report)
    report.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=report.parent) as tmp:
        stage = Path(tmp)
        capture(html,stage)
        (stage/report.name).write_text(html,encoding='utf-8')
        with ZipFile(stage/archive.name,'w',ZIP_DEFLATED) as z:
            for name in (report.name,*IMAGES):
                z.write(stage/name,name)
        images.mkdir(exist_ok=True)
        for name in IMAGES:
            (stage/name).replace(images/name)
        (stage/report.name).replace(report)
        (stage/archive.name).replace(archive)
    verify(report)
    for path in [report,*(images/name for name in IMAGES),archive]:
        print(path)

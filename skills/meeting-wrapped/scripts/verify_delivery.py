"""Check the actual file being handed off, without executing untrusted HTML."""
import argparse
import json
import re
from pathlib import Path
from build_report import build, letter_paragraphs


def check_writing(data):
    closing=data.get('closing',{})
    fields=[closing.get(key,'').strip() for key in ('response','messageIntro','message')]
    if not all(letter_paragraphs(field) for field in fields):
        raise ValueError('06 缺少回忆、个人回应或新年祝愿，请按 writing-prompt.md 补写')
    paragraphs=[p for field in fields for p in letter_paragraphs(field)]
    keys=[re.sub(r'[^\w]','',p) for p in paragraphs]
    if len(set(keys))!=len(keys):
        raise ValueError('06 有重复段落，请让后段接住前段的新信息')
    if len(closing.get('sourceIds',[]))>=2 and len(paragraphs)<5:
        raise ValueError('06 有多条素材，请写出 5 段以上的连贯来信，用空行分段')
    if data['meta'].get('demo'):
        return
    for axis in data.get('persona',{}).get('axes',[]):
        for evidence in axis['evidence']:
            if evidence['kind'] not in ('teamContext','organizationBehavior') and not evidence.get('choice'):
                raise ValueError(axis['key']+' 缺少逐条 choice，请依据本人表达复核')
    for example in ('demo','interactive'):
        sample=json.loads((Path(__file__).resolve().parents[1]/'examples'/(example+'.json')).read_text(encoding='utf-8'))
        if any(len(key)>=18 and key in re.sub(r'[^\w]','',str(sample['closing'])) for key in keys):
            raise ValueError('06 沿用了示例段落，请根据本人材料重写')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('data',type=Path)
    parser.add_argument('html',type=Path)
    parser.add_argument('--todos',type=Path)
    args=parser.parse_args()
    data=json.loads(args.data.read_text(encoding='utf-8'))
    try:check_writing(data)
    except ValueError as exc:raise SystemExit(str(exc))
    pages=json.loads(args.todos.read_text(encoding='utf-8')) if args.todos else None
    if pages is None and not data['meta'].get('demo') and any(
            '待办' in m['label'] or m['label'] in ('行动项','完成数','标记完成','已完成') for m in data['metrics']):
        raise SystemExit('Provide --todos for personal task counts or omit unverified metrics.')
    notes=data.get('reflections',{})
    invites=notes.get('invites',[])
    quotes=data.get('myQuotes',[])
    if len([line for line in notes.get('hello','').splitlines() if line.strip()])<3:
        raise SystemExit('Separate salutation, greeting and reason for writing in reflections.hello')
    if quotes and len(invites)!=len(quotes):
        raise SystemExit('Give every quote a matching personal invitation in reflections.invites')
    if any(not t.strip() for t in invites) or len(set(t.strip() for t in invites))!=len(invites):
        raise SystemExit('Write distinct, nonempty invitations')
    if not data['meta'].get('demo'):
        for example in ('demo','interactive'):
            sample=json.loads((Path(__file__).resolve().parents[1]/'examples'/(example+'.json')).read_text(encoding='utf-8'))
            if notes['hello']==sample['reflections']['hello'] or set(invites).intersection(sample['reflections']['invites']):
                raise SystemExit('Replace demo greetings and invitations with original copy for this reader')
    expected=build(data,system_fonts=True,todo_pages=pages)
    actual=args.html.read_text(encoding='utf-8')
    track=expected.split('src="data:audio/mpeg;base64,',1)[1].split('"',1)[0]
    if 'src="data:audio/mpeg;base64,'+track+'"' not in actual:
        raise SystemExit('Missing or modified piano track')
    for key in ['report.css','report.js']:
        if (Path(__file__).resolve().parents[1]/'assets'/key).read_text(encoding='utf-8') not in actual:
            raise SystemExit('Missing or modified '+key)
    def payload(html):
        return html.split('<script id="report-data" type="application/json">',1)[1].split('</script>',1)[0]
    if payload(actual)!=payload(expected):
        raise SystemExit('Data or calibration differs from the current build')
    from report_bundle import verify
    verify(args.html)
    print('Verified HTML, share card, opening, six chapters and ZIP.')


if __name__=='__main__':
    main()

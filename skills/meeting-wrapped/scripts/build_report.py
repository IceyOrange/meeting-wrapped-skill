#!/usr/bin/env python3
"""Build a deterministic offline report using Python 3.9+; never fetch fonts or data."""
import argparse,base64,io,json,math,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent

def validate(value,schema,document,path='$'):
    if '$ref' in schema:
        target=document
        for part in schema['$ref'].split('/')[1:]:target=target[part]
        return validate(value,target,document,path)
    if 'enum' in schema and value not in schema['enum']:raise ValueError(path+': value is not allowed')
    types=schema.get('type');types=[types] if isinstance(types,str) else types
    checks={'object':lambda x:isinstance(x,dict),'array':lambda x:isinstance(x,list),'string':lambda x:isinstance(x,str),'number':lambda x:type(x) in (float,int) and math.isfinite(x),'integer':lambda x:type(x) is int,'boolean':lambda x:type(x) is bool}
    if types and not any(checks[t](value) for t in types):raise ValueError(path+': wrong type')
    if isinstance(value,dict):
        for key in schema.get('required',[]):
            if key not in value:raise ValueError(path+'.'+key+': required')
        for key,item in value.items():
            if key not in schema.get('properties',{}):
                if schema.get('additionalProperties') is False:raise ValueError(path+'.'+key+': unknown field')
            else:validate(item,schema['properties'][key],document,path+'.'+key)
    elif isinstance(value,list):
        if len(value)<schema.get('minItems',0):raise ValueError(path+': too few items')
        for i,item in enumerate(value):validate(item,schema.get('items',{}),document,path+'['+str(i)+']')
    elif isinstance(value,str) and 'pattern' in schema and not re.fullmatch(schema['pattern'],value):raise ValueError(path+': invalid format')
    elif type(value) in (int,float):
        if value<schema.get('minimum',-math.inf) or value>schema.get('maximum',math.inf):raise ValueError(path+': out of range')

def check_references(data):
    ids=[x['id'] for x in data['sources']]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate source ID')
    def walk(item):
        if isinstance(item,dict):
            for key,value in item.items():
                if key=='sourceIds' and any(x not in ids for x in value):raise ValueError('Unknown citation source ID')
                walk(value)
        elif isinstance(item,list):
            for value in item:walk(value)
    walk(data)
    axes=data['persona'].get('axes',[])
    if axes:
        if [x['key'] for x in axes]!=['EI','SN','TF','JP']:raise ValueError('Use four axes in EI/SN/TF/JP order, or omit axes for a single label')
        for axis in axes:
            if axis['letter'] not in axis['key']:raise ValueError('Axis letter does not match its dimension')
        if data['persona'].get('code')!=''.join(x['letter'] for x in axes):raise ValueError('Type code differs from the four displayed letters')

def font_face(text,full=False):
    faces=[]
    for name in ['serif','sans']:
        content=(ROOT/'assets/fonts'/('wrapped-'+name+'.woff')).read_bytes()
        if not full:
            try:
                from fontTools import subset
                from fontTools.ttLib import TTFont
                font=TTFont(io.BytesIO(content),recalcTimestamp=False);sub=subset.Subsetter();sub.populate(text=text);sub.subset(font);font.flavor='woff';out=io.BytesIO();font.save(out);content=out.getvalue()
            except ImportError:
                pass # Complete bundled fonts remain offline and correct, but make larger HTML.
        encoded=base64.b64encode(content).decode('ascii')
        faces.append("@font-face{font-family:'Wrapped "+name.title()+"';src:url(data:font/woff;base64,"+encoded+") format('woff');font-weight:400;font-style:normal;font-display:swap}")
    return '\n'.join(faces)

def build(data,full_fonts=False):
    schema=json.loads((ROOT/'references/report-data.schema.json').read_text(encoding='utf-8'))
    validate(data,schema,schema);check_references(data)
    css=(ROOT/'assets/report.css').read_text(encoding='utf-8');js=(ROOT/'assets/report.js').read_text(encoding='utf-8');template=(ROOT/'assets/report.template.html').read_text(encoding='utf-8')
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('&','\\u0026').replace('<','\\u003c').replace('>','\\u003e').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    fonts=font_face(json.dumps(data,ensure_ascii=False)+js+template+'0123456789',full_fonts)
    # A single substitution pass prevents user text that resembles a placeholder from being reinterpreted.
    values={'FONT_FACE':fonts,'REPORT_CSS':css,'REPORT_JS':js,'REPORT_DATA':payload}
    html=re.sub(r'\{\{(FONT_FACE|REPORT_CSS|REPORT_JS|REPORT_DATA)\}\}',lambda m:values[m[1]],template)
    license_text=(ROOT/'assets/fonts/OFL.txt').read_text(encoding='utf-8').replace('</','<\\/')
    return html.replace('</body>','<script type="text/plain" id="font-license">'+license_text+'</script></body>')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('data',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--full-fonts',action='store_true',help='Skip optional fontTools subsetting');args=ap.parse_args()
    try:
        result=build(json.loads(args.data.read_text(encoding='utf-8')),args.full_fonts);args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(result,encoding='utf-8');print(str(args.output))
    except (ValueError,OSError) as e:print('Build failed: '+str(e),file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())

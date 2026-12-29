"""Make a local gallery from the reviewed 30-image Gulou photographic album.

The print archive refers to its adjacent native JPEGs. The optional screen
edition embeds a smaller version and does not access the file system.
"""
from pathlib import Path
from PIL import Image
import argparse,base64,csv,io,json,hashlib,zipfile
HERE=Path(__file__).resolve().parent


def tiny(data,span):
    with Image.open(io.BytesIO(data)) as photo:
        photo.draft('RGB',(span,max(1,span*27//64)))
        photo.thumbnail((span,span),Image.Resampling.LANCZOS)
        pic=io.BytesIO()
        photo.save(pic,format='JPEG',quality=88 if span>320 else 81,subsampling=0,optimize=True)
        return ('data:image/jpeg;base64,'+base64.b64encode(pic.getvalue()).decode('ascii'),
                list(photo.size))


def topography(cat,plan):
    """Retain ground polygons and building footprints, dropping all labels."""
    if not plan:return None
    d=json.loads(plan.read_text(encoding='utf8'))
    if d['epsg']!=32650 or len(d['buildings'])!=131:raise ValueError('Ground plan')
    for item in cat['files']:
        key=item['negative']['source']
        if d['edition']!=key['cameras'] or d['scene']!=key['scene']:
            raise ValueError(('Map does not match the exposure',item['jpeg']['file']))
    return {k:d[k] for k in ['areas','sports','outline','edition','scene','attribution']}|{
        'blocks':[b['ring'] for b in d['buildings']]}


def assemble(cat,reader,width=None,plan=None):
    with (HERE/'platewords6.csv').open(encoding='utf8') as f:
        captions={r['name']:r for r in csv.DictReader(f)}
    records=[]
    for i,pair in enumerate(cat['files'],1):
        f,src=pair['jpeg'],pair['negative']
        name=src['name']
        file=f['file']
        if file!=f'{i:02}-{name}.jpg' or src['index']!=i or name not in captions:
            raise ValueError(('Plate',i,name))
        raw=reader(file)
        if hashlib.sha256(raw).hexdigest()!=f['sha256']:raise ValueError(('Negative',name))
        small,_=tiny(raw,194)
        with Image.open(io.BytesIO(raw)) as image:
            size=list(image.size)
        if size!=[src['width'],src['height']]:raise ValueError(('Plate size',file))
        link,dims=tiny(raw,width) if width else (file,size)
        spec=[float(z) for z in src['pose'].split()]
        records.append(dict(file=link,thumb=small,index=i,title=src['title'],
            size=dims,native=size,code=name,frame=src['frame'],samples=src['samples'],xyz=spec[:6],
            lens=round(spec[5],2),aperture=round(spec[7],2),focus=round(spec[6],2),
            **{k:captions[name][k] for k in ['body','region','refs']}))
    if len(records)!=30:raise ValueError('30 plates required')
    fields={'embedded':bool(width),'proof':cat['proof'],'images':records,
            'plan':topography(cat,plan) if plan else cat.get('plan')}
    text=json.dumps(fields,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    html=(HERE/'loupe6.html').read_text()
    if html.count('/*DATA*/')!=1 or html.count('/*PLAYER*/')!=1:raise ValueError('Template')
    return html.replace('/*PLAYER*/',(HERE/'loupe6.js').read_text()).replace(
            '/*DATA*/',text.replace('<',r'\u003c')).encode('utf8')


def main(o):
    if o.out.suffix!='.html' or o.out.exists():raise ValueError('Choose a fresh .html file')
    if o.width and not 720<=o.width<=2048:raise ValueError('Screen width')
    with zipfile.ZipFile(o.album,'r') as z:
        cat=json.loads(z.read('index.json'))
        if cat['proof'] and not o.proof:raise ValueError('Use the full-resolution album')
        page=assemble(cat,z.read,o.width,o.plan)
    with o.out.open('xb') as fp:fp.write(page)
    print(o.out,len(page),hashlib.sha256(page).hexdigest())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('album','out'):parser.add_argument(k,type=Path)
    parser.add_argument('--width',type=int)
    parser.add_argument('--plan',type=Path)
    parser.add_argument('--proof',action='store_true')
    main(parser.parse_args())

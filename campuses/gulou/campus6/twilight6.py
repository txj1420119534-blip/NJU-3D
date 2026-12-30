"""Seven matched exposures from the 3D scene. No alignment, image warps,
colour filters or regenerated details are applied to either side."""
import argparse,base64,hashlib,io,json,sys
from pathlib import Path
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stills6 import digest,read

# short name, title, detail to look for, daylight file, night file, focus position
PAIRS=[
    ('草坪','北大楼南草坪','在同一排树下找两盏三头路灯。看湿路上的光怎样在鞋边断开。',
     'ceramic','north',.509,.433),
    ('校门','汉口路校门','沿着石额上的四个金字移动竖线，再看斑马线前的门柱倒影。',
     '05-gate','gate',.518,.343),
    ('图书馆','图书馆','看入口上方的金属檐边，再找树干旁亮起的路灯和地面上的倒影。',
     '13-library','library',.524,.412),
    ('博物馆','校史博物馆','越过树冠望向原图书馆。沿着中段挑起的屋顶，找出檐下的长排窗格。',
     '10-museum','museum',.478,.508),
    ('郑钢楼','郑钢楼台阶','日景里树影落在台阶上。入夜后，门柱上的壁灯把影子拉向了另一侧。',
     '19-steps','steps',.497,.583),
    ('礼堂','大礼堂','看红门上方的窗子，再看大屋顶从午后树影里露出的轮廓。',
     '24-hall','hall',.521,.476),
    ('红星','北大楼塔身','沿着爬山虎往上看。放大红星，比较两侧檐角与瓦当在不同光线下的细节。',
     '01-north','north',.498,.255)
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def webp(im,width,quality):
    if width>im.width or im.height*width%im.width:raise ValueError('Resolution')
    if width!=im.width:
        im=im.resize((width,im.height*width//im.width),Image.Resampling.LANCZOS)
    buf=io.BytesIO()
    im.save(buf,'WEBP',quality=quality,method=5)
    with Image.open(buf) as verify:
        verify.load()
        if verify.size!=im.size or verify.mode!='RGB':raise ValueError('WebP')
    data=buf.getvalue()
    return ('data:image/webp;base64,'+base64.b64encode(data).decode('ascii'),
            dict(width=im.width,height=im.height,sha256=sha(data),bytes=len(data)))


def export(root,r,width):
    if Path(r['file']).name!=r['file']:raise ValueError('Expected a local plate')
    original=root/r['file']
    if r['sha256']!=digest(original):raise ValueError(original)
    with Image.open(original) as pic:
        if pic.mode!='RGB' or list(pic.size)!=[r['width'],r['height']]:
            raise ValueError('Colour or resolution')
        pixels=sha(pic.tobytes())
        if pixels!=r.get('pixel_sha256',r.get('pixels')):raise ValueError('Pixel digest '+str(original))
        data,receipt=webp(pic,width,93 if width==3840 else 87)
        thumb,_=webp(pic,256,79)
    receipt.update(pixels=pixels,original=r['sha256'],samples=r.get('samples',r.get('passes')))
    return data,receipt,thumb


def verify(index,d,n,record,width):
    night_width=768 if width==768 and index else 3840
    if (d['width']!=3840 or n['width']!=night_width or d['height']*n['width']!=n['height']*d['width']
        or d['height'] not in (1620,2160,2880) or d['proof']):
        raise ValueError('Expected matched original plates')
    a=d['view' if index==0 else 'pose'].split()
    b=n['pose'].split()
    if len(a)!=16 or len(b)!=16 or a[:8]+a[11:]!=b[:8]+b[11:]:
        raise ValueError('Change of lens, viewpoint or clock')
    r=n['source']
    if index==0:
        x=d['scene']
        if (d['photo']!='W47' or d['finish']!='varnish' or n['photo']!='W47'
            or x['source']!=r['scene'] or r['daylight']!=digest(record)
            or any(x[k]!=r[k] for k in ['layer','detail','index','planting'])):
            raise ValueError('Summer setup')
    elif (d['name']!=n['name'] or n['daylight']!=d['sha256'] or d['source'].get('paint')!=r.get('paint')
          or any(d['source'][k]!=r[k] for k in ['scene','detail','maps','field','irradiance','plates','cameras'])):
        raise ValueError('Different sets')
    return [float(v) for v in a]


def build(o):
    out=o.out
    meta=out.with_suffix('.json')
    if out.suffix!='.html' or meta.exists() or out.exists():raise ValueError('New output required')
    listing=[];history=[]
    for i,(short,name,detail,day,night,x,y) in enumerate(PAIRS):
        sun=o.sun if not i else o.day
        eve=o.even if not i else o.wide if night in ('museum','hall') else o.flat
        record=sun/(day+'.json')
        d,n=read(record),read(eve/(night+'.json'))
        a=verify(i,d,n,record,o.width)
        left,dm,_=export(sun,d,o.width)
        right,nm,thumb=export(eve,n,o.width)
        if dm['pixels']==nm['pixels'] or dm['sha256']==nm['sha256']:
            raise ValueError('Unchanged exposure')
        listing.append(dict(short=short,title=name,note=detail,key=day,
                            w=dm['width'],h=dm['height'],focal=round(a[5],1),
                            focus=[x,y],day=left,night=right,thumb=thumb))
        history.append(dict(title=name,source=d['file'],shape=[3840,d['height']],
                            lens=a[:8],clock=a[11],day=dm,night=nm))
        print(day,dm['bytes'],nm['bytes'],flush=True)
    spec=dict(width=o.width,plates=listing)
    html=(HERE/'twilight6.html').read_text(encoding='utf8')
    if html.count('/*PAIRS*/')!=1:raise ValueError('Missing data marker')
    script=json.dumps(spec,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    with out.open('x',encoding='utf8') as f:f.write(html.replace('/*PAIRS*/',script))
    report=dict(file=out.name,bytes=out.stat().st_size,sha256=digest(out),width=o.width,plates=history)
    with meta.open('x',encoding='utf8') as f:
        json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')
    print(out.name,report['bytes'],report['sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('day','sun','flat','wide','even','out'):p.add_argument(key,type=Path)
    p.add_argument('--width',type=int,choices=[768,1536,3840],default=3840,
                   help='768 is for the six low-resolution night test exposures')
    build(p.parse_args())

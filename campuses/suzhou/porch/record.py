"""Reduced proof from matched SJ01 renders, without any reference images."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0,str(Path(__file__).resolve().parent))
from assemble import digest


def read(path):
    return json.loads(path.read_text())


def gallery(baseline,trial,batches=(('b0','f0'),('b1','f1'))):
    before=baseline/'before'
    after=trial/'site'
    if digest(before/'mesh.bin')!=digest(trial/'before'/'mesh.bin'):
        raise ValueError('different base model')
    meta=[read(p/'campus.json') for p in (before,after)]
    photos={}
    record={}
    for old,new in batches:
        dirs=[before/old,after/new]
        cam=[digest(p/'camera.txt') for p in dirs]
        runs=[read(p/'run.json') for p in dirs]
        for folder,run in zip((before,after),runs,strict=True):
            if digest(folder/'campus.json')!=run['source_sha256']:
                raise ValueError('different render catalogue')
        if cam[0]!=cam[1] or any(runs[0][key]!=runs[1][key] for key in (
                'frames','width','height','spp','motion','sun','ambient','exposure')):
            raise ValueError('not comparable')
        for name in runs[0]['frames']:
            if name in photos:
                raise ValueError('duplicate '+name)
            if meta[0]['cameras'][name]!=meta[1]['cameras'][name]:
                raise ValueError('camera changed')
            pics=[]
            for p,r in zip(dirs,runs,strict=True):
                image=Image.open(p/(name+'.png')).convert('RGB')
                if sha256(image.tobytes()).hexdigest()!=r['rgb24_sha256'][name]:
                    raise ValueError('render changed '+name)
                pics.append(image)
            photos[name]=pics
            record[name]=dict(size=pics[0].size,spp=runs[0]['spp'],
                              rgb_sha256=[r['rgb24_sha256'][name] for r in runs],
                              gate=cam[0])
    return photos,record


def print_sheet(images,ttc):
    bg='#f5f4ee'
    ink='#1c3432'
    accent='#8b3a36'
    sheet=Image.new('RGB',(1232,1016),bg)
    draw=ImageDraw.Draw(sheet)
    def say(x,y,s,f=18,tone=ink):
        draw.text((x,y),s,fill=tone,font=ImageFont.truetype(ttc,f,index=2),anchor='lt')
    def put(view,i,x,y,w):
        photo=images[view][i]
        h=round(w*photo.height/photo.width)
        sheet.paste(photo.resize((w,h),Image.Resampling.LANCZOS),(x,y))
    say(24,23,'天枢楼东廊与文正楼',31)
    say(394,34,'09   /   10   /   44       苏州校区     ·     同机位局部试渲',17,accent)
    say(24,84,'A18   沿东廊向北    ·    原整校局部')
    say(400,84,'校正后',18,accent)
    say(787,84,'F   81.0 秒    ·    上为原版，下为校正后')
    for i in (0,1):
        put('EastA18',i,24+i*376,115,370)
        put('PorchF81',i,787,115+i*243,421)
    for j,(name,title) in enumerate([
            ('PorchF818','F   81.8 秒    ·    入口三组砖墙'),
            ('PorchCorner','天枢楼转向文正楼'),
            ('PorchDoor','文正楼南向入口'),
            ('PorchAbove','屋顶与两道檐廊')]):
        x=24+599*(j%2)
        y=621+198*(j//2)
        say(x,y,title,17)
        say(x+400,y,'左原版   /   右校正后',16,accent)
        for i in (0,1):
            put(name,i,x+295*i,y+25,290)
    return sheet


def record(trial,base,out,ttc):
    run=read(trial/'surveya.json')
    check=read(trial/'walka.json')['checks']
    if len(check)<70 or not all(x['ok'] for x in check):
        raise ValueError('walk suite incomplete')
    walk=dict(cases=len(check),stopped=sum('at' in x for x in check),
              step_free_cases=sum(x.get('stepFree',False) for x in check))
    for path,field in [('mesh.bin','mesh'),('campus.json','catalogue')]:
        if digest(trial/'site'/path)!=run['install'][field]:
            raise ValueError('mesh changed')
    original={}
    for folder in ('before','site'):
        r=read(trial/('ref-'+folder)/'sightlines.json')
        original[folder]={k:{x:v[x] for x in ('rms_px','largest_px','blocked')} for k,v in r.items()}
    summary={k:r['summary'] for k,r in run['views'].items()}
    missed={k:[(j['label'],j['sight']['part'],j['sight']['foreground_m'])
               for j in r['rows'] if j['sight']['blocked']] for k,r in run['views'].items()}
    images,pairs=gallery(base,trial)
    board=print_sheet(images,ttc)
    out.mkdir(exist_ok=False)
    board.save(out/'porch-study.jpg',quality=92,subsampling=0,optimize=True)
    data=dict(workset=run['install'],params=run['params'],model=summary,occluded=missed,
              ideal=run['ideal'],water=run['reflection'],original_views=original,
              walk=walk,pairs=pairs,preview=digest(out/'porch-study.jpg'))
    (out/'porch-study.json').write_text(json.dumps(data,indent=1,ensure_ascii=False)+'\n')
    print(walk,data['preview'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('trial',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--baseline',type=Path)
    ap.add_argument('--font',default='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    args=ap.parse_args()
    record(args.trial,args.baseline or args.trial,args.out,args.font)

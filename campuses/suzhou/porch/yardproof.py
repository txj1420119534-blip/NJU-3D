"""Make a matched comparison and tie local checks to the full installation."""
import argparse
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0,str(Path(__file__).resolve().parent))
from record import gallery,read,digest


LARGE=[
    ('HallA17','天枢楼西面   ·   A17 校准机位，含西侧道路和双树池'),
    ('GardenDoor','从南阅览室走入连廊   ·   净高和门洞为模型通行设定')]
SMALL=[
    ('WestShift','A17 原机位，留作误差比较'),
    ('GardenHigh','西路上空俯看树池和雨篷'),
    ('GardenTurn','沿庄里山东麓向北'),
    ('GardenEdge','车道望向花坛及步道'),
    ('GardenLine','从树池前看向镜池'),
    ('GardenHole','仰看北树池与雨篷开口'),
    ('GardenWay','向西看路缘，未装远处山体'),
    ('GardenLink','连桥下向西望'),
    ('GardenRail','从桥上回望羲和广场'),
    ('GardenBridge','由连桥进入北阅览室'),
    ('Passage786','F 78.6 秒，飞临柱廊'),
    ('PorchCorner','沿东廊看转角'),
    ('PondG14','G14 镜池低机位'),
    ('PondV129','V129 回看连桥，沿用日间光照'),
    ('GardenName','东侧题名与砖墙'),
    ('LinkG08','G08，越过文正楼屋面')]


def board(images,font):
    ink='#173a36'
    accent='#88392a'
    sheet=Image.new('RGB',(1442,3190),'#f7f6f1')
    draw=ImageDraw.Draw(sheet)

    def label(x,y,text,size=20,tone=ink):
        draw.text((x,y),text,anchor='lt',fill=tone,
                  font=ImageFont.truetype(font,size,index=2))

    def pair(k,title,x,y,i,w):
        label(x,y,f'{i:02d}',20,accent)
        label(x+44,y,title)
        for j,im in enumerate(images[k]):
            height=round(w*im.height/im.width)
            sheet.paste(im.resize((w,height),Image.Resampling.LANCZOS),(x+j*(w+8),y+33))

    label(29,26,'天枢楼西雨篷与阅览连桥',37)
    label(871,39,'各组左为原整校局部，右为第十八次试装',22,accent)
    for i,(k,title) in enumerate(LARGE):
        pair(k,title,29,102+446*i,i+1,688)
    for i,(k,title) in enumerate(SMALL):
        pair(k,title,29+(i%2)*700,999+(i//2)*249,i+3,338)
    draw.line((29,3013,1413,3013),fill='#b4bebc',width=2)
    label(29,3044,'南京大学苏州校区    /    东区 09、10、44 一带    ·    同机位模型实渲   ·   Embree   ·   6 样本',21,accent)
    label(29,3091,'01 与 03 比较两个相机解。每对渲染图均使用相同的视点、焦距、曝光和太阳方向。',19)
    label(29,3131,'试装保留部分路灯和配植，省略整校其余建筑和配景。模型中的楼层、结构、玻璃、通道与门扇为估算。',19)
    return sheet


def checks(folder,local):
    src=folder/'site'
    work=folder if local else folder/'qa'
    info=read(src/'splice.json')
    if (info['preview']!=local or info['mesh']!=digest(src/'mesh.bin')
            or info['catalogue']!=digest(src/'campus.json')):
        raise ValueError('model identity')
    def report(name):
        suffix='a' if local else ''
        return read(work/(name+suffix+'.json'))

    survey=report('survey')
    garden=report('garden')
    steps=report('step')
    through=report('thru' if local else 'through')
    if (survey['install']!=info or through['catalogue']!=info['catalogue']
            or any(p['mesh']!=info['mesh'] for p in (garden,steps,through))):
        raise ValueError('obsolete report')
    if not local:
        validation=read(work/'site.json')
        if validation['summary']!=info['summary'] or len(validation['courts'])!=7:
            raise ValueError('campus checks')
    else:
        validation=None
    walk=report('walk')['checks']
    keyed={i['key']:i for i in walk}
    if len(keyed)!=len(walk) or len(walk)<(114 if local else 2500) or not all(i['ok'] for i in walk):
        raise ValueError('traversal')
    count=dict(total=len(walk),stopped=sum('at' in i for i in walk),
               step_free_mode=sum(i.get('stepFree',False) for i in walk),
               step_free_finished=sum(i.get('stepFree',False) and 'at' not in i for i in walk))
    example={k:i for k,i in keyed.items() if k.startswith(('garden_upper','garden_circuit'))}
    if len(example)!=6 or any('at' in i for i in example.values()):
        raise ValueError('crossing')
    return dict(model={k:v for k,v in info.items() if k!='subset'},
                validation=validation,walk=count,crossing=example,steps=steps,garden=garden,
                bridge=through['bridge'],opposed=through['opposed'],pool=through['pool'],
                profile=through['west']['summary'],
                views={k:v['summary'] for k,v in survey['views'].items()})


def write(trial,out,campus,baseline,font):
    local=checks(trial,True)
    complete=checks(campus,False)
    if local['model']['input']!=complete['model']['input']:
        raise ValueError('different source campus')
    for key in ('added','changed'):
        if local['model'][key]!=complete['model'][key]:
            raise ValueError('installation changed '+key)
    imgs,pairs=gallery(baseline or trial,trial,[(f'b{i}',f'f{i}') for i in range(5)])
    others,extra=gallery(trial,trial,[('bd0','f5'),('bd1','f6')])
    imgs.update(others)
    pairs.update(extra)
    if set(pairs)!={k for k,_ in LARGE+SMALL} or any(v['spp']!=6 for v in pairs.values()):
        raise ValueError('expected all 18 paired views')
    pic=board(imgs,font)
    out.mkdir()
    jpg=out/'west-garden.jpg'
    pic.save(jpg,quality=91,subsampling=0,optimize=True)
    proof=dict(campus=complete,local=local,pairs=pairs,preview=digest(jpg))
    with (out/'west-garden.json').open('x') as dst:
        json.dump(proof,dst,ensure_ascii=False,indent=1,allow_nan=False)
        dst.write('\n')
    print(complete['model']['mesh'],complete['walk'],proof['preview'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('trial',type=Path)
    ap.add_argument('campus',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--baseline',type=Path,help='Earlier matching set of b0 to b4')
    ap.add_argument('--font',default='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    write(**vars(ap.parse_args()))

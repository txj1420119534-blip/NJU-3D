"""Paired Cycles proof of the presentation lighting. Original frames stay local."""
import argparse
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image,ImageDraw,ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
from fixtures import check,digest,DETAILS

VIEWS=[
    ('TianshuRead','天枢楼南翼  ·  桌面、玻璃与红墙'),
    ('GardenBridge','天枢楼二层  ·  从连桥看北侧阅览室'),
    ('TianshuHall','天枢楼三层  ·  两面折窗之间的高厅'),
    ('TianshuStair','天枢楼南端  ·  回旋梯下方'),
    ('WenzhengHall','文正楼首层  ·  双侧用房之间的内廊'),
    ('PorchOffice','文正楼二层  ·  梯井边与西侧房间')]


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def verify(report,folder,site):
    q=read(report)
    check(q['model']==digest(site/'mesh.bin') and q['catalogue']==digest(site/'campus.json')
          and q['blender'].startswith('4.5.16'),'scene or software')
    groups={}
    for part in q['scenes']:
        check(digest(folder/part['file'])==part['sha256'],part['file'])
        for k,row in part['rigs'].items():
            check(k not in groups,k)
            groups[k]=row
    check(set(groups)==set(DETAILS),'rigs')
    lamps=[r for g in groups.values() for r in g['checks']]
    corners=[x for r in lamps for x in r['corner_errors_m']]
    check(len(lamps)==len({r['fixture'] for r in lamps})==119 and len(corners)==416 and
          max(corners)<.0001 and max(t['error_m'] for t in lamps)<.00005,'attachment')
    cams=sum(g['poses']['count'] for g in groups.values())
    check(cams==16,'camera count')
    return dict(report=digest(report),fixtures=len(lamps),corners=len(corners),cameras=cams,
                error_m=max(x['error_m'] for x in lamps),mount_m=max(corners),
                camera_m=max(g['poses']['max_eye_m'] for g in groups.values()))


def groupcheck(old,new):
    files={}
    check(digest(old/'blend/catalog.json')==digest(new/'blend/catalog.json'),'different local camera list')
    for key in DETAILS:
        before,after=(30,86) if key=='tianshu' else (20,33)
        entry='suzhou_bld_'+key+'_01'
        checks=[]
        for folder,run,n in [(old,'blendtest',before),(new,'blendtest2',after)]:
            a=read(folder/run/(entry+'.json'))
            check(a.pop('sha256')==digest(folder/'blend'/a['filename']) and
                  a.pop('interior_lights')==n and a['detail_cameras']['count']==len(DETAILS[key].split()),
                  entry)
            checks.append(a)
        check(checks[0]==checks[1],('geometry, materials, pose, lens, placements',key))
        files[key]=dict(name=entry,instances=a['instances'],triangles=a['triangles'],
                        old=before,new=after,cameras=a['detail_cameras']['count'])
    return files


def frames(folder):
    records={}
    images={}
    for group in ('reading','office'):
        source=folder/group
        for line in (source/'renders.jsonl').read_text().splitlines():
            data=json.loads(line)
            key=data['view'].removeprefix('Detail_')
            check(data['view']=='Detail_'+key and key not in records,key)
            file=source/(data['view']+'.png')
            check(data['bytes']==file.stat().st_size and data['denoise'] and data['samples']==6 and
                  data['solar'] is data['solar_diameter'] is None and abs(data['exposure']-.075)<1.e-6,key)
            with Image.open(file) as img:
                check(img.format=='PNG' and img.size==(data['width'],data['height'])==(704,396),file)
                frame=img.convert('RGB')
            v=np.asarray(frame)
            check(v.std()>5,key)
            images[key]=frame
            records[key]=dict(sha256=digest(file),rgb=float(v.mean()),
                              white=int(np.count_nonzero(v.min(2)>=250)),
                              black=int(np.count_nonzero(v.max(2)<=5)))
    check(set(images)=={k for k,_ in VIEWS},'views')
    return records,images


def layout(pairs,ttc):
    bg='#f6f4ed'
    ink='#193b3a'
    red='#8e3d2e'
    sheet=Image.new('RGB',(1380,2742),bg)
    draw=ImageDraw.Draw(sheet)
    def say(x,y,text,size=19,color=ink):
        draw.text((x,y),text,anchor='lt',fill=color,font=ImageFont.truetype(ttc,size,index=2))
    say(26,25,'09   天枢楼    /    10   文正楼',36)
    say(870,39,'分栋实渲    ·    同机位、同曝光、同一组网格',21,red)
    say(26,94,'原灯组    /    30 + 20',21)
    say(694,94,'按灯带位置布光    /    86 + 33',21,red)
    for i,(key,caption) in enumerate(VIEWS):
        y=142+i*422
        say(26,y,f'{i+1:02}    '+caption,20,ink)
        say(694,y,key,19,red)
        for j,images in enumerate(pairs):
            img=images[key]
            sheet.paste(img.resize((660,371),Image.Resampling.LANCZOS),(26+668*j,y+31))
    draw.line((26,2672,1354,2672),fill='#aabebb',width=2)
    say(26,2695,'Blender 4.5.16 LTS    /    Cycles 6 样本    /    104 处灯带、15 处补光    /    灯位参考模型构件，功率、色温及室内布置均为推定。',18)
    return sheet


def report(site,control,trial,out,ttc):
    data=read(trial/'lamps.json')
    check(data['details']==DETAILS and data['estimated'] and
          data['model']==digest(site/'mesh.bin') and data['scene']==digest(site/'campus.json'),trial)
    before,after=frames(control),frames(trial)
    result=dict(mesh=data['model'],scene=data['scene'],schedule=digest(trial/'lamps.json'),
                assemblies=groupcheck(control,trial),
                direct=verify(trial/'blend-lights2.json',trial/'blend',site),
                relit=verify(trial/'relit2-lights.json',trial/'relit2',site),views={})
    for k,_ in VIEWS:
        delta=np.asarray(after[1][k],float)-np.asarray(before[1][k],float)
        change=int(np.any(abs(delta)>5,axis=2).sum())
        check(change>1000,k)
        result['views'][k]=dict(before=before[0][k],after=after[0][k],changed=change)
    out.mkdir(parents=True)
    board=out/'reading-lights.jpg'
    with board.open('xb') as f:layout([before[1],after[1]],ttc).save(f,quality=91,optimize=True)
    result['board']=digest(board)
    with (out/'proof.json').open('x') as f:json.dump(result,f,indent=1,allow_nan=False)
    print(board.stat().st_size,result['board'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('site','control','trial','out'):ap.add_argument(arg,type=Path)
    ap.add_argument('--ttc',type=Path,default=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'))
    report(**vars(ap.parse_args()))

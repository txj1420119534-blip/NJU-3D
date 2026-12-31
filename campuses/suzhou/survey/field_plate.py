"""Link the editable south-stair study to identical, whole-campus render gates."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'guide')]
from stair_replay import MODEL,SCENE,digest,cameras,write,require,identity
from stair_native import TRIAL,NAME,read as stage
from cheek import DAY
from paired import plate,text,PAGE,WINE,TEAL,LINE,MUTED,DARK

GATES={'oblique':['Angle15'],'flight':['F6900','F7100','F7200','Eye']}
LIGHT=(.32,1.62,1.18)


def read(p):
    return json.loads(p.read_bytes())


def line(c):
    args=[*c['eye'],*c['target'],c['lens'],c.get('ortho',0)]
    args.extend(c.get('offset',(0.,0.) if c.get('roll') else ()))
    if c.get('roll'):
        args.append(c['roll'])
    return ' '.join(map(str,args))+'\n'


def check_inputs(a):
    identity(a.site)
    mats,d,assemblies=stage(a.site,a.project)
    native=read(a.project/'readback.json')
    require(native['project']==digest(a.project/NAME) and native['trial']==TRIAL
            and native['delta']==digest(a.project/'mesh.bin')
            and native['manifest']==digest(a.project/'campus.json'),'editable project')
    require(native['counts']==dict(cameras=11,materials=75,meshes=59,scenes=4,placements=187),
            'project counts')
    clearance=read(a.check)
    require(clearance['mesh']==MODEL and clearance['scene']==SCENE and clearance['tests']==18
            and clearance['circuits']==DAY and clearance['inflated_pairs']['0.003']==0
            and clearance['inflated_pairs']['0.005']==4,'clearance')
    require(all(digest(HERE/k)==h for k,h in clearance['code'].items()),'stale wall')
    guide=read(a.wall/'design.json')
    require((guide['scene'],guide['mesh'],guide['study'])==(SCENE,MODEL,TRIAL)
            and guide['spp']==9 and tuple(guide['light'])==LIGHT and set(guide['off'])==set(DAY),
            'assembly')
    table=read(a.wall/'rendered.json')
    require(table=={str(p.relative_to(a.wall)):digest(p) for k in GATES for p in (a.wall/k).iterdir()},
            'wall renders')
    report=dict(base=MODEL,scene=SCENE,study=TRIAL,program=digest(Path(__file__)),
                project={k:native[k] for k in ('project','bytes','counts','totals','scenes')},
                check=clearance,study_report=digest(a.wall/'design.json'),inputs={},views=[])
    for bank,keys in GATES.items():
        oblique=bank=='oblique'
        master=a.angle if oblique else a.field
        all_cameras=cameras(oblique)
        shape=(1080,769) if oblique else (960,540)
        ref=read(master/'design.json')
        evidence=read(master/'paired.json')
        require(digest(master/'design.json')==evidence['design'] and ref['study']==guide['field']
                and ref['scene']==SCENE and ref['mesh']==MODEL,'study origins')
        require(all(digest(master/k)==h for k,h in evidence['files'].items()),'base render')
        require(set(ref['cameras'])==set(all_cameras) and
                all(guide['cameras'][k]==d['cameras'][k] for k in keys),'control references')
        sources=[master/'before',master/'after',a.wall/bank]
        report['inputs'][bank]=dict(paired=digest(master/'paired.json'),all=len(all_cameras),
                                    selected=keys,size=shape,light=LIGHT,spp=9)
        for i,path in enumerate(sources):
            run=read(path/'run.json')
            require((run['width'],run['height'])==shape and run['spp']==9 and run['threads']==1
                    and (run['sun'],run['ambient'],run['exposure'])==LIGHT and not run['motion']
                    and set(run['frames'])==set(keys if i==2 else all_cameras),'camera bank')
            require((path/'camera.txt').read_text()==''.join(line(all_cameras[k]) for k in run['frames']),
                    'same rays')
        for k in keys:
            files=[path/(k+'.jpg') for path in sources]
            pixels=[]
            for f in files:
                with Image.open(f) as im:
                    require(im.size==shape and im.mode=='RGB','still')
                    pixels.append(np.asarray(im,dtype=np.int16))
            errors=[np.max(abs(u-v),axis=2) for u,v in zip(pixels,pixels[1:])]
            changes=[int((e>12).sum()) for e in errors]
            require(min(changes)>0,'unchanged camera '+k)
            report['views'].append(dict(camera=k,gate=all_cameras[k],
                                         changed_12=changes,source=[digest(f) for f in files]))
    return report


def card(a):
    im=Image.new('RGB',(2200,1956),PAGE)
    g=ImageDraw.Draw(im)
    text(g,64,54,'南京大学苏州校区     /     南雍楼     /     运动场宽梯',24,WINE,True)
    text(g,2136,54,'N8     /     可编辑试装     02',22,MUTED,False,513,'rm')
    g.line((64,96,2136,96),fill=LINE,width=2)
    text(g,64,158,'从檐下走上南侧宽梯',46,DARK,True)
    text(g,64,219,'同一整校、相机和日光。上行镜头取自 F 的两个时刻，按实景估算。两种布置均保留为独立场景。',25,MUTED,False,2020)
    for x,title,colour in [(64,'原版   /   未调整端墙和排字',MUTED),(1112,'试装   /   重排、墙板和日间灯带',TEAL)]:
        text(g,x,287,title,27,colour,True)
    for i,(k,b,folder,x,y,w,h,desc) in enumerate([
            ('Angle15',a.angle,'oblique',0,0,1080,769,'A15   /   移轴斜视，全画幅。原相机 1,080 × 769 像素。'),
            ('F6900',a.field,'flight',0,178,960,360,'F 69.00 秒   /   接近第一组支座。沿用相机中央及下部的 960 × 360 像素。'),
            ('F7100',a.field,'flight',0,180,960,360,'F 71.00 秒   /   行至上部梯段。保留完整横幅，下部 960 × 360 像素。')]):
        top=(325,1110,1552)[i]
        width=(1024,960,960)[i]
        height=round(h*width/w)
        for j,p in enumerate((b/'before',a.wall/folder)):
            with Image.open(p/(k+'.jpg')) as src:
                crop=src.crop((x,y,x+w,y+h))
                im.paste(crop.resize((width,height),Image.Resampling.LANCZOS),
                         (64+1048*j+(1024-width)//2,top))
        text(g,64,top+height+26,desc,19,MUTED,False,1855)
    return im


def main(a):
    report=check_inputs(a)
    a.out.mkdir()
    report['comparison']=plate(card(a),a.out/'South-Field.jpg')
    identity(a.site)
    write(a.out/'south.json',report)
    print(report['comparison'],[r['changed_12'] for r in report['views']])


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for key in ('site','project','check','wall','field','angle','out'):
        p.add_argument(key,type=Path)
    main(p.parse_args())

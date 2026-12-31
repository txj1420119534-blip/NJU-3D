"""Printed comparisons use the same complete scene, optical gates and samples."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'guide')]
from band_render import TRIAL,MODEL,STOPS,LIT,views
from stair_replay import write
from paired import read,digest,require,text,plate,PAGE,WINE,TEAL,MUTED

ROWS=[
 ('topwalk441','五层北端','第 441 步。院楼和水面从室内可见。'),
 ('topwalk976','五层廊道','第 976 步。保留灯槽，日景关闭灯带。'),
 ('twin1925','四层南端','第 1,925 步。折檐退到窗外，视线越过看台。'),
 ('topwalk1374','五层南端','第 1,374 步。比较立柱、红色窗套和跑道的遮挡。')]


def photos(walk,run,browser):
    stamp=read(walk/'proof.json')
    expected=views(browser,run)
    require(stamp['source']==MODEL and stamp['trial']==TRIAL and stamp['poses']==expected
            and stamp['light']==list(LIT) and stamp['spp']==4,'camera binding')
    marks=[k+str(n) for k,steps in STOPS.items() for n in steps]
    require(set(marks)==set(expected) and len(marks)==9,'frame coverage')
    result={}
    sheets={}
    common=None
    for side,tag in enumerate(['base','band']):
        folder=walk/tag/'twin991'
        proofs=stamp['views'][tag]['twin991']
        check=read(folder/'run.json')
        for k,h in proofs.items():require(digest(folder/k)==h,'render '+k)
        require(check['frames']==marks and not check['motion'] and check['spp']==4 and
                [check[k] for k in ('sun','ambient','exposure')]==list(LIT),'render options')
        if side:
            require(common==proofs['camera.txt'],'unpaired camera')
        common=proofs['camera.txt']
        for mark in marks:
            with Image.open(folder/(mark+'.jpg')) as im:
                require(im.size==(960,600) and im.format=='JPEG','walk image')
                sheets[side,mark]=im.convert('RGB')
            result.setdefault(mark,{})[tag]=proofs[mark+'.jpg']
    for mark,doc in result.items():
        first,second=[np.asarray(sheets[i,mark],dtype=np.int16) for i in range(2)]
        diff=np.abs(second-first).max(2)
        doc.update(over_12=int((diff>12).sum()),over_48=int((diff>48).sum()),
                   mean=float(diff.mean()),eye_m=expected[mark]['eye'])
    return sheets,dict(source=MODEL,trial=TRIAL,renderer=stamp['tool'],cameras=common,
                       record=digest(walk/'proof.json'),steps=result)


def draw(sheets,target):
    art=Image.new('RGB',(1216,1974),PAGE)
    g=ImageDraw.Draw(art)
    text(g,40,48,'苏州校区     /     南雍楼     /     桥廊与运动场',23,WINE,True)
    text(g,40,106,'从北桥走到南端，窗外能看见什么',40,bold=True)
    text(g,40,169,'整校原版     /     N8',23,WINE,True)
    text(g,619,169,'折檐、视窗与日间灯带',23,TEAL,True)
    for r,(k,place,caption) in enumerate(ROWS):
        y=201+424*r
        for side in range(2):
            shot=sheets[side,k].resize((560,350),Image.Resampling.LANCZOS)
            art.paste(shot,(40+579*side,y))
        text(g,40,y+384,place,24,TEAL,True)
        text(g,182,y+384,caption,22,max_width=980)
    g.line((40,1894,1179,1894),fill='#c2c9c5',width=2)
    text(g,40,1931,'同一步点与相机方向     /     CPU 光线追踪，原图 960 × 600     /     玻璃分格、反射率和灯具均可调整',20,MUTED,max_width=1128)
    return plate(art,target/'South-Gallery.jpg')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('walk','run','browser','out'):cli.add_argument(key,type=Path)
    a=cli.parse_args()
    sheets,doc=photos(a.walk,a.run,a.browser)
    a.out.mkdir()
    doc['plate']=draw(sheets,a.out)
    doc['script']=digest(Path(__file__))
    write(a.out/'gallery.json',doc)
    print(doc['plate'])

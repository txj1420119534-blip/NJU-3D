"""Show both tree changes and a western view, tied to the same two replays."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'survey')]
from paired import PAGE,WINE,TEAL,MUTED,read,text,plate,renders,digest,require
from walking_scan import write,apply,read_model
from walking_pairs import TARGET
from leaf_replay import MODEL,CONTROL,GRAPH,shots


def area(x,frame):
    eye=np.array(frame['eye'])
    axis=np.array(frame['target'])-eye
    axis/=np.linalg.norm(axis)
    side=np.cross(axis,[0,0,1])
    side/=np.linalg.norm(side)
    up=np.cross(side,axis)
    poly=list((x-eye)@np.stack([side,-up,axis]).T)
    cut=[]
    for p,q in zip(poly,[*poly[1:],poly[0]]):
        if p[2]>=.005:cut.append(p)
        if (p[2]<.005)!=(q[2]<.005):
            cut.append(p+(q-p)*((.005-p[2])/(q[2]-p[2])))
    cut=np.array(cut)
    proj=[432,243]+(864/36*frame['lens'])*cut[:,:2]/cut[:,2,None]
    clip=sh.box(0,0,864,486).intersection(sh.Polygon(proj))
    return clip.area/(864*486)


def collect(site,tool,prior,detour,after,trees,west):
    data,get=read_model(site)
    original=read(prior/'pairs.json')
    names=original['cameras']
    first,one=renders(site,tool,prior/'real','record.json','scene',(864,486),names)
    cameras,geometry=shots(prior,detour)
    record=read(after/'capture.json')
    walks=read(trees)
    branch=read(west)
    require(branch['first']==TARGET==original['graph']==walks['routes']['accepted']['graph'] and
            digest(detour/'pathways.json')==branch['graph']==GRAPH and
            walks['control']==record['test']['model']==CONTROL and
            record['test']['parent']==MODEL and walks['work']==record['test']['leaf'] and
            read(after/'stations.json')==dict(cameras=cameras,geometry=geometry) and
            record['stations']==digest(after/'stations.json') and
            record['shots']==digest(after/'views'/'run.json'),'versions')
    run=read(after/'views'/'run.json')
    old=read(prior/'real'/'views'/'run.json')
    require(run['frames']==list(cameras) and set(run['frames'])==set(record['frames']) and
            all(run[k]==old[k] for k in ('spp','width','height','sun','ambient','exposure',
                                         'threads','motion','stills')),'second pass')
    expected=np.array([[*s['eye'],*s['target'],s['lens'],0] for s in cameras.values()])
    require(np.array_equal(expected,np.loadtxt(after/'views'/'camera.txt')),'second camera file')
    last={}
    for key,sha in record['frames'].items():
        path=after/'views'/(key+'.jpg')
        require(digest(path)==sha and sha not in one['images'].values(),'repeated captures')
        with Image.open(path) as im:
            require(im.size==(864,486) and im.mode=='RGB','sensor')
            last[key]=im.copy()
    stone=next(p for p in data['parts'] if p['key']=='west_school')
    v,f,m,t=get(stone)
    require(data['materials'][int(m[14303])][0]=='stone' and len(t)==1,'east end wall')
    quad=apply(v[f[14303]].astype(float),t[0])
    across={key:area(quad,view) for key,view in {**names,**cameras}.items() if key.startswith('Stone')}
    require(.47<across['StoneOld']<.49 and .46<across['StoneNew']<.48 and
            .20<across['StoneWide']<.215,'deskew')
    return first,last,dict(wall=across,old=one,new=record,poses=geometry,
                            routes=walks,western_walks=branch,script=digest(Path(__file__)))


def make(site,tool,prior,detour,after,trees,west,out):
    first,last,doc=collect(site,tool,prior,detour,after,trees,west)
    out.mkdir()
    im=Image.new('RGB',(1376,1328),PAGE)
    g=ImageDraw.Draw(im)
    text(g,38,45,'人眼复走    /    低枝与连廊',32,WINE,True)
    text(g,1338,45,'苏州校区     东区 08   /   西区 03',21,MUTED,anchor='rm')
    text(g,38,103,'原树形',23,WINE,True)
    text(g,698,103,'保留原位置，补低枝和折面叶片',23,TEAL,True)
    for i,(key,label) in enumerate([('BranchOld','08 → 44     原路线经过树下'),
                                    ('BranchNew','08 → 44     改线后从树旁走过')]):
        y=132+i*421
        for x,group in ((38,first),(698,last)):
            im.paste(group[key].resize((640,360),Image.Resampling.LANCZOS),(x,y))
        text(g,38,y+388,label,20,TEAL,True)
        text(g,1338,y+388,'同一行共用相机与照明',18,MUTED,anchor='rm')
    text(g,38,998,'03 → 25     教学楼东端石墙',24,WINE,True)
    for i,(key,label) in enumerate([('StoneOld','原路'),('StoneNew','第一次微调'),
                                    ('StoneWide','从柱间绕行')]):
        x=38+440*i
        frame=(last if i==2 else first)[key]
        im.paste(frame.resize((420,236),Image.Resampling.LANCZOS),(x,1026))
        pct=100*doc['wall'][key]
        text(g,x,1293,label,20,TEAL,True)
        text(g,x+420,1293,f'墙面投影占画幅 {pct:.1f}%',18,MUTED,anchor='rm')
    item=plate(im,out/'Portico.jpg')
    item['size']=list(item['size'])
    doc.update(plate=item)
    write(out/'record.json',doc)
    require(read(out/'record.json')==doc,'sheet')
    print('plate',item,digest(out/'record.json'))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','tool','prior','detour','after','trees','west','out'):cli.add_argument(k,type=Path)
    make(**vars(cli.parse_args()))

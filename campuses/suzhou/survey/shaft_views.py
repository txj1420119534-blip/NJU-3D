"""Observe the roof from both sides of the bridge and both sides of the glass."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hill_site import crest,read,expand,source
from hill_views import require,render_set,LIT,point,write,digest,return_coat
from hill_plan import SKY,arcs,ceiling
from finite import SegmentTree

# First two lens centres correspond to standing viewers on the bridge.
# Court, high inspection views and the two eyes below use the same floor datum.
LOOK=[
    ('WestRailing',(-3.14,-110.789,15.439),(-4.254,-104.81,7.102),26.1),
    ('EastRailing',(1.227,-113.405,15.439),(1.414,-118.13,6.099),22.38),
    ('WestTop',(-7.016,-101.18,12.751),(-4.236,-106.897,6.70),21.08),
    ('EastTop',(-1.918,-122.134,12.237),(1.171,-115.801,5.966),21.80),
    ('BothLights',(-10.497,-112.843,13.094),(-1.654,-111.820,6.215),14.10),
    ('WestSky',(-4.299,-106.831,1.633),(-4.251,-106.913,6.84),18.04),
    ('EastSky',(1.682,-115.512,1.633),(1.343,-115.791,6.012),17.20),
    ('WindowFold',(-2.803,-102.032,8.717),(5.047,-100.632,10.627),14.35),
    ('Channel',(-2.177,-127.245,7.124),(6.144,-116.223,6.484),20.60),
]
OTHER=('ArcCanopy','ArcGlass','ArcEntry','LinkGable')
PHOTO=(('ArcShift',(1080,783)),('LinkShift',(1014,796)))


def pickup(table):
    return {n:dict(eye=point(*p),target=point(*q),lens=f) for n,p,q,f in table}


def angles(data):
    normal=pickup(LOOK)
    normal.update({k:data['cameras'][k] for k in OTHER})
    photos=[({k:data['cameras'][k]},size) for k,size in PHOTO]
    return [(normal,(960,540))]+photos


def centre(p):
    shape=sh.Polygon(arcs(p,.597))
    x,y,u,v=shape.bounds
    xy=np.array([(a,b) for a in np.arange(x+.025,u,.322) for b in np.arange(y+.039,v,.334)
                 if sh.contains_xy(shape,a,b)])
    co=np.c_[xy,ceiling(p,*xy.T)+.0841]
    return np.array([point(*q) for q in co])


def visible(data,get):
    eyes=pickup(LOOK[:7])
    eyes['LinkDrop']=data['cameras']['LinkDrop']
    targets=[centre(p) for p in SKY]
    names=[*eyes]
    ends=np.vstack([np.array([eyes[k]['eye'] for k in names]),*targets])
    tree=SegmentTree(data,get,ends)
    result={}
    for k in names:
        group=[]
        for g in targets:
            hits=[tree.cast(eyes[k]['eye'],p,0.) for p in g]
            row=dict(rays=len(g),clear=hits.count(None),
                     first=dict(Counter(q['key'] for q in hits if q is not None)))
            group.append(row)
        result[k]=group
        print(k,group,flush=True)
    return result


def capture(model,tool,receipt,out,spp):
    out.mkdir()
    data=read(model/'campus.json')
    groups=angles(data)
    inputs=dict(mesh=digest(model/'mesh.bin'),scene=digest(model/'campus.json'))
    pictures=[]
    with TemporaryDirectory(dir=out,prefix='shaft-') as tmp:
        root=Path(tmp)
        (root/'mesh.bin').symlink_to((model/'mesh.bin').resolve())
        for i,(poses,dims) in enumerate(groups):
            if i:root=Path(tmp)/str(i)
            if i:
                root.mkdir()
                (root/'mesh.bin').symlink_to((model/'mesh.bin').resolve())
            write(root/'campus.json',dict(parts=data['parts'],materials=data['materials'],cameras=poses))
            cycle=out/str(i)
            photo=render_set(root,tool,cycle,poses,dims,spp)
            pictures.append(dict(poses=poses,dimensions=list(dims),files=photo))
    require(inputs==dict(mesh=digest(model/'mesh.bin'),scene=digest(model/'campus.json'))
            and digest(tool)==receipt['renderer'],'touched during render')
    write(out/'report.json',dict(inputs=inputs,sun=LIT,spp=spp,tool=receipt,series=pictures,
                                 script=digest(Path(__file__))))
    print('undercroft and roof',digest(out/'report.json'),flush=True)


if __name__=='__main__':
    cmd=ArgumentParser(description=__doc__)
    cmd.add_argument('mode',choices=('previous','wells','sight'))
    for name in ('site','folder','out'):cmd.add_argument(name,type=Path)
    cmd.add_argument('--tool',type=Path)
    cmd.add_argument('--spp',type=int,choices=[4,9,16],default=9)
    a=cmd.parse_args()
    if a.mode=='sight':
        rows=visible(*source(a.site,a.folder))
        write(a.out,dict(visible=rows,model=read(a.folder/'assembly.json')))
    else:
        receipt=return_coat.tool(a.tool)
        with TemporaryDirectory(dir=a.out.parent,prefix='frames-') as tmp:
            model=Path(tmp)/'model'
            (expand if a.mode=='wells' else crest.expand)(a.site,a.folder,model)
            capture(model,a.tool,receipt,a.out,a.spp)

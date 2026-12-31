"""Optical control limited to the twenty-one low panes by the south stair.

The exterior trial uses a single coated sheet, transparent in the local
ray tracer from the reverse and to shadow rays. Reflection and admission
are *appearance* parameters. No manufacturer's glazing schedule is known.
"""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from reflectance import FILM,BASE,PLAIN,SILVER,digest
from stair_replay import write,require

KEY='ridge_glass'
TINT='return_coat'
MATERIAL=[TINT,'507269',.109,'clear']
CLASSIFY='if(key=="veilglass")kind=COATED;'
SET='bool dense=false,rounded=false;'
SHADE='a=R*f;tr=V{.91f,.952f,.975f}*(1-f);p=at+d*.005f;'
COATING="""if(m.lowerPane&&hit0.outside){
                f=.46f+.40f*fr;
                a=R*f;
                tr=V{.055f,.072f,.074f}*(1.f-.84f*fr);
            }else{
                a=R*f;
                tr=V{.91f,.952f,.975f}*(1-f);
            }
            p=at+d*.005f;"""


def build(folder,include):
    original=(FILM/'preview.cpp').read_text()
    require(digest(FILM/'preview.cpp')==BASE,'motion engine changed')
    text=original
    ops=[(PLAIN,SILVER),(SET,SET+'bool lowerPane=false;'),
         (CLASSIFY,'if(key=="veilglass"||key=="return_coat")kind=COATED;'),
         ('kind==LEAF||key.rfind("fig_",0)==0});',
          'kind==LEAF||key.rfind("fig_",0)==0,key=="return_coat"});'),
         (SHADE,COATING)]
    for start,end in ops:
        require(text.count(start)==1,'unrecognised formula')
        text=text.replace(start,end)
    undo=text
    for start,end in reversed(ops):undo=undo.replace(end,start)
    require(undo==original,'untracked changes')
    folder.mkdir()
    src=folder/'study.cpp'
    with src.open('x') as f:f.write(text)
    dst=folder/'panes'
    flags=['-std=c++17','-O3','-Wall','-Wextra','-fno-math-errno','-march=native','-fopenmp']
    subprocess.run(['g++',*flags,'-I'+str(include),src,'-l:libembree4.so.4','-o',dst],check=True)
    report=dict(before=BASE,after=digest(src),renderer=digest(dst),
             compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
             flags=flags,script=digest(Path(__file__)))
    require(digest(FILM/'preview.cpp')==BASE and src.read_text()==text,'tool changed')
    write(folder/'build.json',report)
    print(report)


def tool(path):
    data=json.loads((path.parent/'build.json').read_bytes())
    require(data['before']==BASE and data['renderer']==digest(path)
            and data['script']==digest(Path(__file__)) and
            data['after']==digest(path.parent/'study.cpp'),'still tool')
    return data


def panes(row,palette):
    v,f,m,t=row
    keys=[entry[0] for entry in palette]
    require(TINT not in keys and len(keys)==280 and len(t)==1,'unmodified palette')
    ids=np.flatnonzero((m==keys.index('veilglass'))&(v[f,2].max(1)<13.344)
                       &(v[f,1].max(1)<=-129.99)&(v[f,1].min(1)<-130.1))
    require(np.array_equal(ids,np.arange(580,601)),'south pane group')
    points=v[f[ids]].astype(float)
    normal=np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0])
    require((normal[:,0]<0).all() and (normal[:,2]<0).all() and
            np.min(np.linalg.norm(normal,axis=1))>1.,'coated front')
    copy=m.copy()
    copy[ids]=len(keys)
    return (v,f,copy,t),ids.tolist()


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('include',type=Path,default=Path('/usr/include'),nargs='?')
    build(**vars(parser.parse_args()))

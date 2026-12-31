"""West teaching wing behind the sloped garden, X east, Z up.

Dark bronze outer frames, overhead reveal, top-hung windows and a
clear interior. A lower pane can be seen from either side. A personal
guess about current sash state is not needed to open or close them.
"""
from math import cos,sin,radians
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from slot_form import WALL,C,require,blank,extract,join,trim
from skywalk import glazed

WINDOW='nanyong_windows'
HALL='core_finishes'
HEAD=8.143
BAY=1.502
CLOSED=0.
# Southern edge of each moving bay is at 104.234, 99.728 metres.
SWING={0:21.,3:14.}
COLS=-14.283
NORTH=51.31
SOUTH=130.2
PALETTE=[['slot_smoke','495457',.115,'clear'],['slot_light','9aa9ad',.094,'clear']]


def recede(old):
    """Translate only the pillar stack and its two neighbouring strips.

    Preserve every face index, all deck levels and all jambs. The most
    southerly nine columns sit behind this stretch of curtain wall.
    """
    v,f,m,t=old
    w=v.copy()
    centres=[]
    def move(first,key,x,new):
        block=np.arange(first,first+6)
        ids=np.unique(f[block])
        require(len(ids)==8 and np.all(m[block]==C[key]) and
                abs(float(v[ids,0].mean())-x)<.0001,'pillar fixtures')
        require(not np.any(np.isin(f[np.r_[:first,first+6:len(f)]],ids)),'shared corner')
        w[ids,0]+=new-x
        return w[ids]
    for i in range(114,168,6):
        xyz=move(i,'cloud',-13.92,COLS)
        p=xyz.mean(0)
        require(p[1]<-54. and abs(np.ptp(xyz[:,2])-22.21)<.0001,'column height')
        centres.append(p.tolist())
    for j in range(5):
        lights=move(180+j*1864,'light',-14.41,-14.819)
        marks=move(1504+j*1864,'sand',-14.62,-15.030)
        require(COLS-.255-max(lights[:,0].max(),marks[:,0].max())>.24,
                'lateral gap at column')
    require(abs(WALL-COLS)>.315 and np.array_equal(w[:,1:],v[:,1:]),'reveal gap')
    return (w,f,m,t),centres


def bays():
    marks=[(i,104.234-BAY*i) for i in range(-25,43) if NORTH+.66<104.234-BAY*i<SOUTH-.66]
    return [(marks[0][0]-1,SOUTH),*marks,(marks[-1][0]+1,NORTH)]


def panel(part,a,b,z,Z):
    # South to north with the outside normal facing the garden.
    part.poly('clear',[(WALL,-a,z),(WALL,-b,z),(WALL,-b,Z),(WALL,-a,Z)])


def flap(part,a,b,angle):
    high=HEAD-.026
    A=(WALL+.042,-a+.033,high)
    B=(WALL+.042,-b-.033,high)
    v=np.array([sin(radians(angle)),0.,-cos(radians(angle))])
    c,d=np.array(B)+v*.675,np.array(A)+v*.675
    part.poly('vision',[d,c,B,A])
    for p,q in ((A,B),(A,d),(B,c),(c,d)):
        part.beam('iron',p,q,.041,.039)
    for s in (-a+.046,-b-.046):
        part.tube('steel',(WALL+.011,s,high-.393),(d[0],s,d[2]+.003),.008,n=5)
    return [*A,*d.tolist()]


def windows(index):
    part=blank(WINDOW)
    row=bays()
    lights=[]
    for (i,a),(_,b) in zip(row[:-1],row[1:],strict=True):
        centre=-(a+b)*.5
        span=a-b
        require(.66<span<2.3,'short bay')
        for z,Z in ((5.262,7.426),(HEAD,8.926)):panel(part,a,b,z,Z)
        if i in SWING:lights.append(flap(part,a,b,SWING[i]))
        else:panel(part,a,b,7.426,HEAD)
        for z in (5.288,7.426,HEAD,8.886):
            part.box('iron',WALL+.021,centre,z,.086,span,.042)
        if i%2==0:part.box('steel',WALL+.064,centre,5.284,.022,span,.023)
    for _,y in row:
        part.box('iron',WALL+.002,-y,7.09,.102,.049,3.68)
        part.box('steel',WALL+.064,-y,7.09,.023,.036,3.64)
    # Join the original wall at both ends of the recess.
    for y in (-NORTH,-SOUTH):
        part.box('anodized',(WALL-13.25)*.5,y,7.109,-13.25-WALL,.079,3.697)
    part.slab('anodized',WALL-.002,-SOUTH,-13.023,-NORTH,8.926,9.218)
    part.slab('coalbrick',-13.252,-SOUTH,-13.026,-NORTH,9.214,9.523)
    part.slab('iron',-13.05,-SOUTH,-13.002,-NORTH,9.13,9.173)
    for _,y in row[1:-1]:
        part.box('iron',(WALL-13.024)*.5,-y,8.925,-13.024-WALL,.009,.008)
    v,f,m,t=extract(part)
    m=m.copy()
    m[m==C['clear']]=index
    m[m==C['vision']]=index+1
    require((m==index+1).sum()==2 and (m==index).sum()==(len(row)-1)*3-2,
            'upper sashes')
    return (v,f,m,t),dict(panes=int((m>=index).sum()),posts=len(row),hinges=lights,
                         wall_x=WALL,angles=[[i,a] for i,a in SWING.items()])


def assemble(old,index):
    source=blank(WINDOW)
    a=(-13.25,-SOUTH)
    b=(-13.25,-NORTH)
    glazed(source,a,b,5.25,9.52-.35,1.68,('vision','jade','sky'),'iron',cross=1)
    source.wall('iron',a,b,9.52-.35,9.52,.385)
    v,f,m,t=old
    x,y,z,_=extract(source)
    s=np.s_[24321:24915]
    require(len(z)==594 and np.array_equal(x[y],v[f[s]]) and np.array_equal(z,m[s]),
            'original windows')
    mask=np.ones(len(m),bool)
    mask[s]=False
    pane,stats=windows(index)
    return join(trim(old,mask),pane),stats

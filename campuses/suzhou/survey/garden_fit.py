"""Visible rims, grass strips and temporary signs on the Nanyong stair.

F: 960 x 540, local x = east in the stand frame, d = -y. The six pools are
indexed uphill to downhill. A missing edge is not a point on the frame.
See NOTICE.txt. No photographic data are required at build time.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stair_measure import proj
from stair_replay import write,digest
from stair_frame import CAMERAS,FACES,NOSES,RISE,AFTER,base,require
from stand import TREE_BEDS
from tread_survey import HOLD
import tread_survey

# F69 to F71. The final F72 gate is shared with the series below.
# [left x, right x, top y] -1 means obscured.
EARLY={
 0:[(-1,479,310),(-1,479,310),(-1,479,311),(-1,478,312),(-1,478,312),(414,477,313),(386,470,312)],
 1:[(-1,-1,310),(-1,-1,311),(-1,-1,311),(-1,-1,311),(-1,-1,312),(530,607,315),(537,655,314)],
 2:[(414,474,313),(405,474,315),(391,474,317),(383,474,318),(365,472,320),(339,466,323),(274,449,329)],
 3:[(-1,609,318),(-1,618,321),(-1,632,324),(-1,646,327),(-1,664,331),(-1,710,337),(-1,870,357)],
 4:[(-1,467,325),(-1,-1,329),(-1,460,335),(-1,455,340),(-1,447,346),(-1,421,362),(-1,296,429)],
 5:[(-1,-1,344),(-1,-1,351),(-1,734,362),(616,783,379),(644,882,404),(760,-1,460),(-1,-1,-1)]}

# umin,umax,vminx,vmaxx corrected to edge at 3% in
T={
0:[(-1,470,0,312),(-1,470,0,313),(-1,467,0,312),(354,466,314,313),(348,464,315,313),(340,461,316,314),(332,459,319,315),(319,456,320,317),(307,451,322,319),(294,447,322,320),(230,428,332,329),(-1,381,0,356)],
1:[(537,655,319,317),(540,665,319,316),(542,676,318,316),(544,690,318,316),(547,704,320,318),(550,724,323,322),(554,746,325,322),(558,773,328,325),(564,807,332,331),(572,855,336,335),(617,-1,369,0),None],
2:[(274,449,330,328),(255,443,332,330),(233,437,334,332),(205,431,337,335),(173,423,342,340),(132,412,348,346),(-1,398,0,352),(-1,381,0,363),(-1,354,0,374),(-1,318,0,394),None,None],
3:[(-1,870,0,357),(590,-1,362,0),(600,-1,370,0),(607,-1,382,0),(630,-1,405,0),(675,-1,431,0),None,None,None,None,None,None],
4:[(-1,296,0,429),None,None,None,None,None,None,None,None,None,None,None],
5:[None]*12}

# triples front to back
OBSERVATION={
 20:{1:(384,383,380),3:(335,337,340),5:(None,None,272)},
 24:{3:(579,585,None),5:(597,599,601),7:(634,633,634),8:(668,660,656),9:(None,704,692),10:(None,None,746)},
 28:{7:(431,428,None),8:(428,421,413),9:(417,404,399),10:(405,395,390),11:(319,322,324)},
 32:{9:(562,574,None),10:(549,559,562),11:(575,580,587),12:(630,639,647)}}

# Round to a construction grid after fitting. The front of each planter
# must leave the temporary installation clear. The circular one has no
# reliable rear endpoint, so retain an explicit clearance constraint.
# x, d, top, half span before rounding (actual radius for the circle).
BEDS=[
 (-4.78,134.58,5.62,2.06),
 (3.79,139.,5.19,1.57),
 (-4.62,142.23,4.41,2.10),
 (3.86,145.84,3.81,1.61),
 (-4.52,149.78,3.20,2.17),
 (3.74,152.84,2.53,1.37)]
# The portion of each lower flight to keep free from sod.
GRASS={20:(1.85,2.07,2.30),24:(1.84,2.01,2.21),
       28:(1.76,2.05,2.34),32:(1.50,1.76,1.96)}


def footprint(j,values,initial=False):
    x,d,_,w=values
    if j==5:return sh.Point(x,-d).buffer(w,quad_segs=8)
    # The outer point on the eastern bed must stay behind the fourth sign.
    distance=.42 if j==3 and not initial else 1.112
    s=.123 if j%2 else -.123
    p=sh.Polygon([(x-w,-d+.715),(x+s,-d-distance),(x+w,-d+.715)])
    return p.buffer(.703,quad_segs=6)


def original(j):
    x,d=TREE_BEDS[j]
    return [x,d,float(base(d-1.32)+.357),2.244 if j<4 else 2.051 if j==4 else 1.727]


def measures(j):
    # For the four most distant left/right tips v is mostly only readable
    # as a single height. Count it once, never count a hidden u.
    early=[[a,b,c if a>0 or b<0 else -1,c if b>0 and a<0 else -1]
           for a,b,c in EARLY[j][:6]]
    if j==5:early=[[-1,-1,-1,344],[-1,-1,-1,351],[-1,734,-1,362],
                   [616,783,370,379],[644,882,386,404],[760,-1,460,-1]]
    return np.array(early+[row if row else (-1,)*4 for row in T[j]],float)


def estimate(views,j,v,initial=False):
    p=footprint(j,v,initial)
    vertices=np.array(p.exterior.coords)[:-1]
    x=proj(views,np.c_[vertices,np.full(len(vertices),v[2])])
    u=x[:,:,0]
    idx=np.arange(len(x))
    return np.c_[u.min(1),u.max(1),x[idx,u.argmin(1),1],x[idx,u.argmax(1),1]]


def solve(views,held,j):
    # The wall extends beyond the top and bottom tread by design. Upper
    # soil, rim and stair are separate solids.
    obs=measures(j)
    use=(obs>0)&~held[:,None]
    r=0 if j==5 else .703
    def pose(w):
        gap,shift,rise,width=w
        x=(1 if j%2 else -1)*(gap+r+width)
        return np.array([x,FACES[8-j]+shift,4*(9-j)*RISE+rise,width])
    def loss(w):
        v=pose(w)
        data=(estimate(views,j,v)-obs)[use]
        return np.r_[data/3.5,w[1]/.8,(w[3]-(1.4 if j==5 else 2.))/.55,
                     (w[2]-.33)/.147,(w[0]-1.89)/.45,
                     (max(0,v[1]+v[3]-154.3)/.012 if j==5 else 0)]
    opt=least_squares(loss,[1.88,0,.33,1.6],
        bounds=([1.5,-.64,.112 if j==5 else .18,1.04],[3.5,.38,.56,3.5]),loss='soft_l1')
    require(opt.success,'fit')
    return pose(opt.x)


def rms(values):
    x=np.asarray(values)
    return dict(count=x.size,rms_px=float(np.sqrt(np.mean(x*x))),peak_px=float(abs(x).max()))


def by_frame(values,mask):
    return dict(train=rms(values[~mask]),held=rms(values[mask]))


def grass(views):
    measured=[]
    for j,samples in OBSERVATION.items():
        side=1 if j%8==0 else -1
        for i,target in samples.items():
            for k,t in enumerate(target):
                if t is None:continue
                d=(NOSES[j+k]+NOSES[j+k+1])*.5-.035
                z=RISE*(j+k+1)+.046
                choices=(.0,1.,2.224,GRASS[j][k])
                u=proj(views[i-1:i],np.array([(s*side,-d,z) for s in choices]))[0,:,0]
                measured.append([j+k,i,t,u[2]-t,u[3]-t,(t-u[0])/(u[1]-u[0])])
    samples=np.asarray(measured)
    held=np.isin(samples[:,1],sorted(HOLD))
    return dict(records=samples.tolist(),initial=by_frame(samples[:,3],held),
                new=by_frame(samples[:,4],held))


def fit():
    late=tread_survey.fit()['views']
    views=np.vstack([CAMERAS[:6],np.array([f['pose'] for f in late])])
    held=np.array([False,True,False,False,True,False]+[f['held'] for f in late])
    combined=[]
    beds=[]
    shapes=[]
    for j,v in enumerate(BEDS):
        obs=measures(j)
        use=obs>0
        fit=solve(views,held,j)
        data=[(estimate(views,j,trial,i==0)-obs)[use]
              for i,trial in enumerate([original(j),fit,v])]
        skip=np.broadcast_to(held[:,None],use.shape)[use]
        combined.append(np.column_stack([skip,*data]))
        p=footprint(j,v)
        shapes.append(p)
        x,d,top,w=v
        rear=-p.bounds[3]
        h=top-base(rear)
        central=abs(x)-w-(0 if j==5 else .703)
        require(h>=.11 and central>=1.5 and p.is_valid and
                p.buffer(-.109).contains(sh.Point(x,-d)),'masonry and aisle '+str(j))
        beds.append(dict(i=j,x_d_z_w=list(v),fit=fit.tolist(),rear_clear_m=float(h),
                         half_aisle_m=float(central),
                         initial=by_frame(data[0],skip),new=by_frame(data[2],skip)))
    signs=[sh.box(x-w*.5-.06,-d-.18,x+w*.5+.06,-d+.18) for x,d,w,z in AFTER]
    gap=min(float(i.distance(j)) for i in signs for j in shapes)
    spacing=min(float(i.distance(j)) for k,i in enumerate(shapes) for j in shapes[:k])
    require(gap>.025 and spacing>.2,'board or bed overlap '+str((gap,spacing)))
    data=np.vstack(combined)
    early=data[:,0].astype(bool)
    metrics={key:by_frame(data[:,j],early) for j,key in enumerate(['initial','fit','new'],1)}
    sod=grass(views[6:])
    for layer in (metrics,sod):
        for branch in ('train','held'):
            require(layer['new'][branch]['rms_px']<layer['initial'][branch]['rms_px'],
                    'projection regression')
    result=dict(beds=beds,reprojection=metrics,grass=sod,
                measured_from_F=[69,69.36,69.72,70,70.36,71]+[r['seconds'] for r in late],
                held=[k for k,x in enumerate(held) if x],sign_gap_m=gap,spacing_m=spacing,
                code={p.name:digest(p) for p in (Path(__file__),Path(tread_survey.__file__))})
    print('rims',metrics,'grass',sod['initial'],sod['new'],'gaps',gap,spacing)
    return result


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('file',type=Path)
    target=cli.parse_args().file
    doc=fit()
    write(target,doc)
    print(digest(target))

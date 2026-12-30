"""A16 left. Check the surveyed court against the generated wing meshes.

Use the original 527 by 563 left crop and two-axis principal point shift.
The second photo A12 sees the back of the same end. Pixel measurements
cannot give a surveyed water level or the construction of the screens.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from photogates import assess,command,summarise
from road_frame import POOL,GARDEN,GATES,A12
from geometry import read_model,wing,AXIS
from check import apply
from visibility import hits
from tongue import WEST,EAST,TIP


START=np.array([-70.6,-108.3,1.68,21.,0.,297.,263.,385.])
SCALE=np.array([6,3,.19,9,.14,68,14,10])
CONTROL=[
    ('coping','mountain_balconies',(-52.96,-94.37,23.94),[184.8,47],[2.,2.]),
    ('gallery','nanyong_glass',(-34.68,-94.2,23.847),[284,202.5],[2.,2.]),
    ('soffit','nanyong_glass',(-34.68,-94.2,5.25),[284,350],[5.,5.]),
    ('red_corner','mountain_cheeks',WEST[2][1],[45,138],[6.,6.])]
# Features used to adjust the skin after the camera solve.
ADJUST=[
    ('west_lip','mountain_cheeks',WEST[3][1],[77,164]),
    ('east_lip','mountain_cheeks',EAST[1][1],[212,257]),
    ('east_turn','mountain_cheeks',EAST[2][1],[222,261]),
    ('foot','mountain_cheeks',(*EAST[2][0],.026),[248,407]),
    ('screen','oval_veil',TIP,[398,266])]
OTHER=[
    ('centre_flashing','mountain_cheeks',(-60.124,-101.792,4.06),[194,299]),
    ('corner_flashing','mountain_cheeks',(*WEST[3][0],.026),[72,440]),
    ('junction','nanyong_glass',(-34.633,-94.2,9.596),[284,315])]
FLANK=[
    ('west_lip','mountain_cheeks',WEST[3][1],[728,445]),
    ('east_lip','mountain_cheeks',EAST[1][1],[767,461]),
    ('east_turn','mountain_cheeks',EAST[2][1],[774,464]),
    ('foot','mountain_cheeks',(*EAST[2][0],.026),[796,573])]
RIM=[(293,425),(217,449),(157,489),(208,518),(300,537),(449,513),
     (440,471),(354,438),(345,424)]
# Inner portions of seven strips where water is visible between the banks.
# Keep these separate from the obscured boundary and test all three rays.
STRIPS=[(431,294,346),(451,254,365),(466,203,414),(485,181,440),
        (498,164,450),(507,169,454),(520,258,411)]


def error(p,prior):
    # Only the upper left corner is a tie. At the right the metal screen
    # hides the gallery, so use distance to a line at a fixed image column.
    a,b=project(p,[(-34.68,-94.2,23.847),(-34.68,-112.2,23.847)],trial=True)
    y=a[1]+(b[1]-a[1])*(398-a[0])/(b[0]-a[0])
    return np.r_[(p-prior)/SCALE,
                 np.ravel([(project(p,[q],trial=True)[0]-mark)/w for k,m,q,mark,w in CONTROL]),
                 (y-163.5)/2.5]


def solve(prior=START):
    fit=least_squares(error,prior,args=(prior,))
    assert fit.success
    return fit.x


def ground(p,marks,z):
    x,y,h,yaw,alt,f,cx,cy=p
    u,v=(np.array(marks)-[cx,cy]).T
    t,a=np.deg2rad([yaw,alt])
    depth=f*np.cos(a)+v*np.sin(a)
    w=(h-z)/(v*np.cos(a)-f*np.sin(a))
    q=np.array([x+w*(depth*np.cos(t)+u*np.sin(t)),y+w*(depth*np.sin(t)-u*np.cos(t))]).T
    assert np.allclose(project(p,np.c_[q,np.full(len(q),z)]),marks,atol=.00001)
    return q


def shore(model):
    data,read=read_model(model)
    m=next(x for x in data['parts'] if x['key']=='oval_pool')
    v,f,ma,tr=read(m)
    assert len(tr)==1
    mat=next(i for i,a in enumerate(data['materials']) if a[0]=='pond')
    u=apply(apply(v,tr[0]),(0.,0.,0.,-AXIS,1.))
    triangles=u[f[ma==mat,:3]]
    height=triangles[:,:,2]
    assert np.ptp(height)<.0001
    level=float(height.mean())
    # Retain the exact shared edge coordinates to avoid internal seams.
    shape=sh.union_all(sh.polygons(triangles[:,:,:2]))
    assert shape.geom_type=='Polygon' and not shape.interiors
    boundary=np.array(shape.exterior.coords)
    xyz=np.c_[boundary,np.full(len(boundary),level)]
    px=project(POOL,xyz)
    d=px[1:]-px[:-1]
    rows=[]
    targets=[]
    for mark in RIM:
        t=np.clip(((mark-px[:-1])*d).sum(1)/(d*d).sum(1),0.,1.)
        closest=px[:-1]+t[:,None]*d
        dist=np.linalg.norm(closest-mark,axis=1)
        i=int(dist.argmin())
        q=ground(POOL,[closest[i]],level)[0]
        assert sh.Point(q).distance(shape.exterior)<1.e-5
        targets.append((*wing(*q),level))
        rows.append(dict(mark=mark,nearest=closest[i].round(2).tolist(),error_px=round(float(dist[i]),3)))
    for row,ray in zip(rows,hits(data,read,data['cameras']['PoolA16']['eye'],targets,pad=.092),strict=True):
        row['sight']=ray
    marks=[(round(a+(b-a)*t),y) for y,a,b in STRIPS for t in (.22,.5,.78)]
    wet=ground(POOL,marks,level)
    samples=[(*wing(x,y),level) for x,y in wet]
    report=[]
    rays=hits(data,read,data['cameras']['PoolA16']['eye'],samples,pad=.011)
    for m,q,ray in zip(marks,wet,rays,strict=True):
        inside=shape.contains(sh.Point(q))
        report.append(dict(mark=m,inside=inside,visible=inside and not ray['blocked'],sight=ray))
    # Perturb the camera-height prior and the unknown water plane separately.
    pts=ground(POOL,RIM,level)
    delta=[]
    for dz in (-.125,.125):
        other=START.copy()
        other[2]+=dz
        for moving in ('camera','water'):
            q=ground(solve(other),RIM,level) if moving=='camera' else ground(POOL,RIM,level+dz)
            delta.append(dict(shift=moving,metres=dz,max_xy_m=round(float(np.linalg.norm(q-pts,axis=1).max()),3)))
    return dict(area_m2=round(shape.area,4),level_m=round(level,4),corners=pts.round(3).tolist(),
                profile=summarise(rows),rim=rows,sensitivity=delta,
                water_visible=sum(r['visible'] for r in report),interior=report)


def run(model,out=None,tool=None,spp=5):
    p=solve()
    assert np.allclose(p,POOL,rtol=0,atol=.00001)
    views=assess(model,GARDEN+GATES,np.r_[p,A12],
                 [CONTROL+ADJUST,[('west_corner','mountain_cheeks',WEST[2][1],[722,443])]],
                 [OTHER,FLANK],None,pad=.152,out=out,tool=tool,spp=spp)
    for name,r in views.items():
        for row in r['rows']:
            assert row['snap_m']<.128,(name,row)
    a=views['A16L']['rows']
    return dict(views=views,fit=summarise(a[:4]),adjust=summarise(a[4:9]),pond=shore(model))


if __name__=='__main__':command(run)

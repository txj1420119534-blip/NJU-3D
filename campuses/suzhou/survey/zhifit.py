"""Relative poses of the three stepped Zhi residences. See notes/zhi-01.md.

F30 and F31 look back from the river at the elevated garden. F32 has
already been fitted from #21, the basketball boards and the court marks.
It constrains only the common map translation, not the tower shapes.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from tech_frame import CENTER,VIEWS as PREVIOUS,ROLLS as OLD_ROLLS
from photogates import assess,command
from zhi_frame import VIEWS,ROLLS,PLAN

# Each pair is u,v on the 1920 by 1080 gate. Upper corners of the
# L-shaped outline are numbered counterclockwise from its SW extremity.
TOP30=[
 ('a',2,207,181),('a',3,519,319),('a',4,533,309),('a',5,691,381),
 ('b',1,770,429),('b',2,930,454),('b',3,1066,529),('b',4,1191,562),
 ('b',5,1247,596),('c',2,1593,709),('c',4,1799,794)]
TOP31=[
 ('a',2,49,166),('a',3,503,339),('a',4,586,349),('a',5,752,416),
 ('b',1,801,447),('b',2,1074,503),('b',3,1145,544),('b',4,1292,581),
 ('b',5,1303,600),('c',2,1570,669),('c',4,1674,709)]
BOTTOM30=[('a',2,77,586),('a',5,546,699),('b',2,804,844),('b',4,1091,923)]
BOTTOM31=[('a',5,630,808),('b',2,975,892),('b',4,1204,922),('c',2,1505,982)]
GLASS30=[(374,255),(347,323),(326,373),(305,424),(283,474),(263,525),(243,573),(224,613)]
GLASS31=[(315,267),(288,363),(266,433),(246,502),(224,574),(205,644),(185,715),(163,771)]

LAND=[-49.51,129.798,30.78,26.16,22.29,21.57,8.81,31.46,4.47,3.361,2.58,7.351,2.239]
SD=[.82,1.08,.675,.723,.747,.692,.455,.749,.47,.219,.412,.52,.157]
CAM=[-37.,203.,22.5,-132.6,.4,624.,960.,540.,.362,-28.1,191.769,22.52,-146.8,1.46,624.,960.,540.,.274]
PRIORS=[5.,6.,5.,8.,9.,68.,16.,17.,.083]*2


def features(P,j):
    x,y,dx,dy,w,d,a,D,z,h,l,b,g=P
    # Glazing head g above each landing. Six bright horizontal bands.
    top=z+6*h+l
    corners=[(0,0),(w,0),(w,d),(a,d),(a,D),(0,D)]
    def pt(code,X,Y,H):
        i='abc'.index(code)
        return (x+X-i*dx,y+Y+i*dy,H)
    for edge,Z,marks in [('roof',top,(TOP30,TOP31)[j]),('base',z,(BOTTOM30,BOTTOM31)[j])]:
        for code,k,u,v in marks:
            used=k!=3 and edge=='roof' and (code,k)!=('b',5)
            yield used,code,edge+str(k),pt(code,*corners[k],Z),(u,v)
    bands=(GLASS30,GLASS31)[j]
    for i,(u,v) in enumerate(bands):
        Z=top if i==0 else z if i==7 else z+g+(6-i)*h
        yield i not in (2,5),'a','band'+str(i),pt('a',w-b,d,Z),(u,v)


def solve():
    init=np.r_[CAM,LAND]
    def err(p):
        q=[(p-init)/np.r_[PRIORS,SD],[(p[5]-p[14])/13.]]
        for i in (0,1):
            a,b=zip(*[(a,b)for used,c,k,a,b in features(p[18:],i) if used])
            s=p[9*i:9*i+9]
            q.append(((project(s[:8],a,roll=s[8])-b)/4.22).ravel())
        return np.concatenate(q)
    return least_squares(err,init,loss='soft_l1',max_nfev=320).x


def stations32(P):
    x,y,dx,dy,w,d,a,D,z,h,l,b,g=P
    top=z+6*h+l
    for i,rows in ((2,[(349.,620.),(484.,642.),(294.,745.),(449.,752.)]),
                   (1,[(530.,665.),(639.,686.),(480.,796.),(599.,799.)])):
        for j,m in enumerate(rows):
            yield j==0,'abc'[i],j,(x-i*dx+(j%2)*w,y+i*dy,top if j<2 else z),m


def register(shape):
    sample=[(i,q,m) for used,_,i,q,m in stations32(shape) if used]
    X=np.asarray([q for i,q,m in sample])
    Y=np.asarray([m for i,q,m in sample])
    def err(v):
        a,b=v
        f=project(PREVIOUS[1][-1],X+[a,b,0.],roll=OLD_ROLLS[1])-Y
        return np.r_[v/[2.3,2.6],f.ravel()/7.2]
    return least_squares(err,[0.,0.]).x


def calibrated():
    r=solve()
    shift=register(r[18:])
    for i in (0,9,18):
        r[i:i+2]+=shift
    return r,shift


# Long line segments read in the original two frames, independent of the
# least-squares points. Their lower endpoints need not reach the ground.
EDGES=[
    [('a','roof5',690,381,646,496),('b','roof2',931,457,904,528),
     ('c','roof4',1801,795,1777,878),('a','band0',355,298,324,370)],
    [('b','roof2',1073,507,972,864),('b','roof4',1289,582,1214,850),
     ('a','roof2',50,167,12,288),('a','band0',315,267,278,382)]]


def line_test(report):
    tests=[]
    for j,(view,_,_,c) in enumerate(VIEWS):
        rows=report[view]['rows']
        for code,label,u,v,U,V in EDGES[j]:
            name=code+'.'+label
            a=next(r['mesh_local'] for r in rows if r['feature']==name)
            p,q=project(c,[a,(*a[:2],PLAN[8])],roll=ROLLS[j])
            k=q-p
            n=np.array([-k[1],k[0]])/np.linalg.norm(k)
            d=(np.array([(u,v),(U,V)])-p)@n
            tests.append(dict(frame=view,edge=name,normal_px=np.round(d,3).tolist()))
    return tests


def run(model,*,tool=None,out=None,spp=4):
    from zhired import run as reveal_centres
    sol,shift=calibrated()
    assert np.allclose(sol[18:],PLAN,atol=1.e-6,rtol=0.)
    trials=[*VIEWS,PREVIOUS[1]]
    rolls=[*ROLLS,OLD_ROLLS[1]]
    pairs=[list(features(PLAN,i)) for i in (0,1)]+[list(stations32(PLAN))]
    train,hold=[],[]
    cameras=[]
    for i,(view,key,size,cam) in enumerate(trials):
        if i<2:assert np.allclose(np.r_[cam,rolls[i]],sol[i*9:i*9+9],atol=1.e-6,rtol=0.)
        cameras.extend(cam)
        controls,extra=[],[]
        for used,code,label,q,mark in pairs[i]:
            row=(f'{code}.{label}','dorm_22_'+code,q,mark)
            (controls if used else extra).append(row)
        train.append(controls)
        hold.append(extra)
    if tool:out.mkdir(parents=True,exist_ok=False)
    report=assess(model,trials,np.array(cameras),train,hold,CENTER,pad=.34,
                  rolls=rolls,out=out,tool=tool,spp=spp)
    for r in (*report['F30']['rows'],*report['F31']['rows']):
        if 'base' in r['feature']:r['reference']='apparent foot at planting or overhang'
    for r in report['F32']['rows']:
        if r['feature'] in ('b.1','b.3'):
            r['reference']='occlusion limit at science tower, not visible corner'
    return dict(parameters=sol.tolist(),translation_m=shift.tolist(),photo=report,
                independent_edges=line_test(report),red=reveal_centres(model))


if __name__=='__main__':
    command(run)

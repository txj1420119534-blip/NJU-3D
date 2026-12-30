"""West approach to Nanyong in three stabilised frames.

Fit the nearby screen using a common west plane. The east end, return and
horizontal rail are retained from the independent field-side fit. Camera
priors use F30–32 only for plausible focal scale. No bundled footage.
"""
from math import radians
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from geometry import rotate
from road_frame import line,HALF,SIDE
from ren import YONG
from ren_frame import east
from photogates import assess,command
import screenfit

# At the far end left and right of each of the three dormitories. Closer:
# the south ends of three west gables, top and sill. Do not use pixels in
# the duplicated strip at the far right edge of the stabilised frame.
OBS=[
    ([(710,238),(773,241),(790,242),(847,244),(863,244),(922,245),
      (998,275),(995,362),(1091,276),(1081,389),None,None],
     ([(927,619),(946,707),(969,790)],
      [(878,399),(917,492),(965,610),(1045,780)],
      [(881,370),(923,450),(981,572),(1092,781)]),
     [(1781,281),(1598,681),(1267,275),(1224,514)],
     [(1194,606),(1430,780),(1209,530),(1473,699)],
     [-98.8,-144.,23.6,71.,-23.,614.,960,540,.024]),
    ([(736,261),(797,265),(815,267),(871,271),(887,271),(945,275),
      (1021,289),(1015,380),(1117,286),(1104,407),None,None],
     ([(898,503),(913,628),(935,754),(952,847)],
      [(889,386),(942,551),(982,666),(1041,825)],
      [(914,415),(973,558),(1020,668),(1102,832)]),
     [None,(1757,733),(1322,249),(1265,525)],
     [(1226,642),(1558,850),(1245,543),(1580,745)],
     [-96.5,-141.,22.6,74.,-22.,614.,960,540,.065]),
    ([(845,342),(900,350),(918,354),(970,360),(985,362),None,
      (1118,342),(1102,442),(1243.5,318),(1213.5,468),(1618,244),(1528,535)],
     ([(941,478),(860,808),(826,929)],
      [(960,466),(974,604),(982,763),(1000,941)],
      [(979,489),(1011,623),(1040,747),(1081,937)]),
     [None,None,None,(1635,608)],
     [(1492,847),None,(1547,650),None],
     [-85.,-126.,17.,82.,-17.,614.,960,540,.134])]
LABELS=['F33.4','F33.6','F34.4']
# x west, d south, coping, bottom of panel zone, d north, head of low window.
PRIOR=np.array([-69.55,134.11,23.94,9.012,112.1,5.717])
SIGMA=np.array([2.49,1.59,.268,.342,1.41,.414])
CAM_SIGMA=np.array([6.5,10.,5.9,8.,8.,21.,17.,17.,.088])
START=np.array([v[4] for v in OBS])
OFFSETS=(-HALF,HALF-SIDE,HALF)
OLD=np.array([-73.71871,133.94836,24.01447,8.68513,110.68,5.21])
BASE=screenfit.solve()


def references():
    rows=[]
    for j,(_,x,y,W,H,theta,_,_,top) in enumerate(YONG):
        for side in (-1,1):
            dx,dy=rotate((W-.133)*.5*side,-H*.5-.065,radians(theta))
            point=(*east(x+dx,y+dy),top+.02)
            rows.append((f'block.{j}.{side}','dorm_24_'+chr(97+j)+'_roof',point,4.,j!=1))
    for j in range(3):
        for k,z in enumerate((23.94,9.45)):
            pt=(-52.96,-22.37-36*j,z)
            rows.append((f'gable.{j}.{k}','mountain_balconies',pt,5.4,j!=0 or k!=1))
    return rows


COMMON=references()


def rows(k,p):
    x,d,h,z,D,H=p
    outer,_,corners,low,_=OBS[k]
    items=[]
    for row,uv in zip(COMMON,outer,strict=True):
        key,part,point,err,fit=row
        if uv:items.append((key,part,point,uv,err,fit))
    for i,uv in enumerate(corners):
        if not uv:continue
        q=(x,-d if i<2 else -D,h if i%2==0 else z)
        items.append(('fold.'+str(i),'mountain_screen',q,uv,8.,not (k==1 and i==1)))
    for i,uv in enumerate(low):
        if not uv:continue
        q=(-67.067,-110.855 if i%2==0 else -130.867,0. if i<2 else H)
        items.append(('base.'+str(i),'mountain_loggia',q,uv,13.,i!=3 and k!=2))
    return items


def edge_errors(c,k):
    # Fitted and withheld perpendicular distances on the same lines,
    # three separate strips. No implied point along the driving direction.
    out=[]
    for offset,marks in zip(OFFSETS,OBS[k][1],strict=True):
        world=[(*line(d,offset),-.043 if offset!=OFFSETS[1] else -.037) for d in (120.,40.)]
        a,b=project(c[:8],world,roll=c[8],trial=True)
        u,v=(a-b)/np.linalg.norm(a-b)
        out.append((np.array(marks)-a)@[-v,u])
    return out


def geometry(p):
    x,d,h,z,_,_=p
    return np.array([x,d,BASE[2],BASE[3],h,BASE[5],BASE[6],z])


def reference_views(p):
    for i,(_,_,_,camera) in enumerate(screenfit.VIEWS):
        for row in screenfit.marks(geometry(p),i):
            if row[0] not in ('outer','lower','upper'):continue
            yield i,row[0],project(camera,[row[2]])[0]-row[3]


def solve(frozen=False,field_sigma=4.33):
    def residual(x):
        cameras=x[:27].reshape(3,9)
        plan=OLD if frozen else x[27:]
        out=[((cameras-START)/CAM_SIGMA).ravel(),(plan-PRIOR)/SIGMA]
        out.append(np.diff(cameras[:,5])/np.array([9.,17.]))
        out.append(np.array([(plan[1]-plan[4]-21.13)/1.12]))
        for i,feature,delta in reference_views(plan):
            out.append(delta/(field_sigma*(1.85 if i and feature!='outer' else 1.)))
        for k,c in enumerate(cameras):
            marks=[q for q in rows(k,plan) if q[-1]]
            xy=project(c[:8],[q[2] for q in marks],trial=True,roll=c[8])
            error=xy-[q[3] for q in marks]
            out.append((error/np.array([q[4] for q in marks])[:,None]).ravel())
            out.extend([dist[::2]/3.62 for dist in edge_errors(c,k)])
        return np.concatenate(out)
    param=START.ravel() if frozen else np.r_[START.ravel(),PRIOR]
    solution=least_squares(residual,param)
    assert solution.success
    return solution.x[:27].reshape(3,9),OLD if frozen else solution.x[27:]


def rms(errors):
    a=np.array(errors)
    return round(float(np.sqrt((a*a).sum()/len(a))),3)


def trial(frozen=False,field_sigma=4.33):
    cams,p=solve(frozen,field_sigma)
    stats={}
    for i,c in enumerate(cams):
        points=rows(i,p)
        diff=project(c[:8],[q[2] for q in points],roll=c[8])-[q[3] for q in points]
        flags=np.array([q[-1] for q in points])
        lines=edge_errors(c,i)
        stats[LABELS[i]]=dict(fit=rms(diff[flags]),hold=rms(diff[~flags]),
            fold=rms([d for d,q in zip(diff,points) if q[0].startswith('fold.')]),
            lines_fit=rms(np.concatenate([v[::2] for v in lines])),
            lines_other=rms(np.concatenate([v[1::2] for v in lines])))
    return dict(field_sigma=field_sigma,shape=p.round(6).tolist(),views=stats,
                field_px=[[i,k,d.round(3).tolist()] for i,k,d in reference_views(p)])


def run(model,out=None,tool=None,spp=4):
    import roadfit
    from slope_frame import FILM,VIEWS
    from southwest import SCREEN,FASCIA
    from road_frame import WING,RETURN,A12
    c,p=solve()
    assert np.max(np.abs(c-np.array(FILM)))<.00005
    assert np.max(np.abs(geometry(p)-SCREEN))<.00001
    assert abs(p[-1]-FASCIA)<.00001 and np.max(np.abs(WING-np.array([p[0],-p[4]])))<.00001
    # Keep the corner of the short return on A12 as the screen is resized.
    fold=least_squares(lambda v:project(A12,[(*v,p[3]-.203)])[0]-[1040,289],[-68.68,-111.49])
    assert fold.success and np.max(np.abs(fold.x-RETURN))<.00001

    def choose(fit):
        return [[q for q in rows(k,p) if q[-1]==fit] for k in range(3)]
    views=assess(model,VIEWS,c[:,:8].ravel(),choose(True),choose(False),None,
                 pad=.218,rolls=c[:,8],out=out,tool=tool,spp=spp)
    for name in LABELS:
        group=views[name]
        assert max(row['snap_m'] for row in group['rows'])<.08,name
        assert group['fit']['rms_px']<10. and group['other']['rms_px']<30.,name
    road={}
    straight={}
    for k,(name,key,_,pose) in enumerate(VIEWS):
        set1,set2=([v[j::2] for v in OBS[k][1]] for j in (0,1))
        straight[name]=roadfit.strip_error(model,pose=pose,key=key,
                       samples=(set1,set2),roll=c[k,8],limit=(15.9,130.))
        road[name]=roadfit.strip_error(model,pose=pose,key=key,
                       samples=(set1,set2),roll=c[k,8],limit=(-87.,130.),bend=True)
        print(name,'road',road[name]['fit'],road[name]['extra'])
    return dict(frozen=trial(True),joint=trial(),trial=[trial(False,r) for r in (2.,8.)],
                views=views,straight=straight,road=road)


if __name__=='__main__':command(run)

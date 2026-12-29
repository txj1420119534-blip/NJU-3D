"""Place the plaza in the avenue frame from two independently fitted cubes."""
import argparse
import json
import sys
from pathlib import Path
from math import sin,cos,radians
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import project,backproject,camera_matrix,VIEWS
from stations import GATE,TOP,ENTRY
from star_fit import CORNICE
from aster import X,Y,Z,TIP,AVENUE
import siyuan

GATEPIERS=[(x,GATE,ENTRY+j)for x in (12.,-12.) for j in (TOP,0.)]
STAR=[(X,Y,Z+j) for j in (0.,TIP)]
SIDE=(528.,272.,528.)


def shift(c,site):
    x,y,z,angle=site
    u,s,w,h,p,r=c
    a=radians(angle)
    return (x-sin(a)*u+cos(a)*s,-y-cos(a)*u-sin(a)*s,z+w,h-90-angle,p,r)


def errors(site,t,c,local=False):
    a=shift(t[12:18],site)
    b=shift(t[6:12],site)
    rows=[]
    def record(label,d,s,hold=False):
        for i,x in enumerate(np.asarray(d,float).ravel()):
            if np.isfinite(x):rows.append((label+"."+str(i),float(x),s,hold))
    def read(name,cam,side,view,xyz,uv,s,hold=False):
        record(name,project(camera_matrix(cam,side,view),xyz)-np.asarray(uv,float),s,hold)
    n=None
    read("avenue.towers",a,"left",VIEWS[2],GATEPIERS,
         [(600.5,449),(601,515),(723.5,450.5),(723,515)],7.1 if local else 2.85)
    read("avenue.star",a,"right",VIEWS[2],STAR,[(650.,481.5),(649.5,429.5)],5.9 if local else 2.75)
    read("avenue.hall",a,"right",VIEWS[2],CORNICE,
         [(609.5,420.5),(630.5,420.5),(670.,410.5),(714.,410.)],6.4,True)
    read("plaza.towers",b,"left",SIDE,GATEPIERS,
         [(317,328),(n,n),(403,329),(n,n)],8.2 if local else 5.35)
    read("plaza.star",b,"right",SIDE,STAR,[(n,n),(736.,306.)],5.,True)
    read("north.return",AVENUE,"back",(400.,144.,528.),GATEPIERS,
         [(439,153),(440,179),(487,153),(487,179)],3.,True)
    # Earlier camera directly above the north grass. Keep as an independent
    # cross-check. Small tilt uncertainties are visible on a 250 m baseline.
    x,y,z,az=site
    record("prior.road",z-15*t[36]+3.46,.08)
    record("prior.west",x-c[7]-12.3+167.9,5.3)
    record("prior.court",y+273.4,10.8)
    record("prior.azimuth",az,1.77)
    record("prior.centre",a[0]-.2,3.8)
    # Three observations of one cross road. Count the transverse displacement
    # once. Approximate that road's height using the neighbouring grade.
    street=backproject(b,"left",SIDE,[(464,568),(700,579),(280,553)],2,-3.42)
    record("metres.road",street[:,1].mean()+322.6,3.9,not local)
    record("metres.guide",np.array([x,y])-[-81.1,-274.4],5.47,not local)
    record("metres.street_wall",y-35.5+308.9,4.45,not local)
    # Independently fitted 1-09_b cube, 4224 px, crop at (512,1024).
    # The edge behind the return stair is visible, front edge partly hidden.
    roof=[]
    for u,w in [(29.,0.),(29.,15.5)]:
        e,s,z0,*_=shift((u,-w,36.36,0.,0.,0.),site)
        roof.append((e,-s,z0))
    read("library.tower",siyuan.campus(siyuan.AIR),"back",(1600/3,1088/3,704),
         roof,[(482,327),(528,322)],16.8,True)
    return rows


def scaled(t,c,k):
    t=np.array(t).copy()
    c=np.array(c).copy()
    for i in (0,6,12):t[i:i+3]*=k
    t[18:]*=k
    c[:3]*=k
    c[6:]*=k
    return t,c


def site_solution(t,c,local):
    def obj(x):
        v,w=scaled(t,c,x[4])
        return [d/s for _,d,s,h in errors(x[:4],v,w,local) if not h]+[(x[4]-1.)/(.031 if local else .00001)]
    res=least_squares(obj,(-88.,-263.,-1.3,-.91,1.),x_scale="jac",loss="soft_l1")
    if not res.success:raise RuntimeError(res.message)
    site=res.x[:4]
    k=float(res.x[4])
    t,c=scaled(t,c,k)
    rows=errors(site,t,c,local)
    report={}
    for name,x,s,held in rows:report.setdefault(name.rsplit(".",1)[0],[]).append(x)
    return {"site":np.round(site,6).tolist(),"scale":round(k,7),
            "avenue":np.round(shift(t[12:18],site),6).tolist(),
            "plaza":np.round(shift(t[6:12],site),6).tolist(),
            "rms":{k:round(float(np.mean(np.square(d))**.5),3)for k,d in report.items()},
            "rows":rows}


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for name in ("output","platform","court"):ap.add_argument(name,type=Path)
    args=ap.parse_args()
    vals=[list(json.loads(v.read_text())["solution"].values()) for v in
          (args.platform,args.court)]
    info={name:site_solution(*vals,i) for i,name in enumerate(("sight","local"))}
    args.output.open("x").write(json.dumps(info,indent=1)+"\n")
    for name,result in info.items():
        print(name,{key:v for key,v in result.items() if key!="rows"})

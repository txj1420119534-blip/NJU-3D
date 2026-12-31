"""Transfer P26 houses 22, 23 and 24 using three oblique views of the tiles.

Use the sloping tile fields, not the flat roof of the projecting stair.
The edge of the tile field is explicitly present in both model versions.
Reserve the nearly edge-on camera 3-11 for a separate check.
"""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import bamboo_register as b
import dining as d
import residence as r
from platform_fit import project

VIEWS={
    "westpark":(0,"left",2560,4608,1536,1024,.76),
    "westcourt":(1,"left",4608,4608,2560,1024,.59),
    "westacross":(2,"right",4096,5632,2560,1536,.58),
    "westslope":(6,"left",870,4292,1690,475,.94)}
READINGS={
    "westpark":(1.37,[
        (22,"SE",198,434),(22,"NE",329,444),(22,"NW",510,352),
        (23,"SE",505,450),(23,"NE",642,459),(23,"NW",786,377),
        (24,"SE",823,469),(24,"NE",967,478),(24,"NW",1079,390)]),
    "westcourt":(1.04,[
        (22,"SE",259,278),(22,"NE",431,286),(22,"NW",453,218),(22,"SW",307,211),
        (23,"SE",660,296),(23,"NE",849,307),(23,"NW",801,232),(23,"SW",644,225),
        (24,"SE",1099,317),(24,"NE",1303,328),(24,"NW",1174,243),(24,"SW",1013,241)]),
    "westacross":(1.,[
        (22,"SE",187,780),(22,"NE",413,714),(22,"NW",117,416),
        (23,"SE",679,635),(23,"NE",864,584),(23,"NW",503,330),(23,"SW",336,367),
        (24,"SE",1084,514),(24,"SW",696,288)]),
    "westslope":(1.4,[(23,"NE",539,272),(24,"NE",1185,273)])}


def marker(i,tag,wing=r.survey_wing):
    x,y,h,sign,crown,length,w=wing(i)
    if sign!=-1:raise ValueError(i)
    return (x-(.271 if tag[1]=="E" else length-2.492),
            y+(.5*w+.119)*(1 if tag[0]=="N" else -1),h+.042)


class West(b.Transfer):
    def __init__(self):
        self.pieces=[]
        mats=b.matrices(VIEWS)
        for key,(weight,pts) in READINGS.items():
            i=VIEWS[key][0]
            f=.5*b.yun.VIEWS[i][2]*VIEWS[key][-1]
            xyz=np.array([marker(n,t) for n,t,*_ in pts])
            uv=np.array([values for _,_,*values in pts])
            base=np.column_stack(d.world(*xyz.T))
            m=mats[key]
            dist=base@m[2,:3]+m[2,3]
            if np.any(dist<=0):raise ValueError(("behind camera",key))
            back=np.array([tag[1]=="W" for _,tag,*_ in pts])
            self.pieces.append((key,i,xyz,uv,m,(dist/(weight*f))[:,None],back))

    def errors(self,q,*,only=None,omit=()):
        for key,i,xyz,obs,m,factor,back in self.pieces:
            if i in omit or (only is not None and i!=only):continue
            v=xyz+q[:3]
            if len(q)==4:v[back,0]-=q[3]
            yield key,project(m,np.column_stack(d.world(*v.T)))-obs,factor

    def fit(self,n,omit=(6,)):
        result=least_squares(lambda p:self.offset(p,omit=omit),np.zeros(n),loss="soft_l1",f_scale=.4)
        if not result.success:raise ValueError(result.message)
        return result.x


def solve():
    trial=West()
    q=trial.fit(4)
    from east_grid import COURT
    np.testing.assert_allclose(q,COURT,atol=1.e-6)
    zero=np.zeros(3)
    result=dict(parameters=q.round(8).tolist(),unmoved=trial.stats(zero,omit=(6,)),
                translation=trial.stats(trial.fit(3),omit=(6,)),aligned=trial.stats(q,omit=(6,)),
                validation={})
    for i in [0,1,2,6]:
        omit=(6,i)
        ref=b.yun.VIEWS[i][0]
        part=trial.fit(4,omit)
        result["validation"][ref]=dict(parameters=part.round(8).tolist(),
            original=trial.stats(zero,only=i),shift=trial.stats(trial.fit(3,omit),only=i),
            transfer=trial.stats(part,only=i))
    return result


if __name__=="__main__":
    report=solve()
    with Path(sys.argv[1]).open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,allow_nan=False)
    print("transfer",report["parameters"])
    print("corners",report["unmoved"]["points"],report["unmoved"]["weighted_rms"],
          report["aligned"]["weighted_rms"])
    for name,row in report["validation"].items():
        print(name,*[(k,row[k]["weighted_rms"]) for k in ("original","shift","transfer")])

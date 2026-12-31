"""Register the central deck of Jinling Avenue using opposite pairs of grates.

Keep P26 stair geometry. Solve simultaneously for the 3-04 and 3-02
camera stations and a small, antisymmetric correction to the portals.
Use the pre-adjustment house grid as a prior, not as a new observation.
All x,y are in the original P25 dining axes, metres.
"""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import dining as d
import residence as r
import residence_fit as fit

DRAINS=[(378,503),(374,531),(1014,575),(1010,603)]
# 3-04_d reduced to 1056. Include long joints and short contrasts in
# both directions. Use the five differences, not the road-width prior.
PARALLEL=[(542,0),(516,200),(407,195),(1033,275),(340,708),(998,797),
          (1002,0),(959,317),(575,220),(503,730)]
BAYS=[(541,3),(517,200),(418,967),(407,195),(339,706),(1003,3),
      (959,319),(871,912),(860,1015),(203,318),(153,701)]
# 2-06_d. Sample several marks along the street at Dining Hall 15.
CENTRE=[(493,188),(658,192),(652,546),(637,958),(465,1027),(475,725),(486,342),
        (466,450),(656,456),(452,460),(656,467),(442,472),(658,479),
        (451,725),(473,726),(446,853),(472,854),(935,259),(928,428),
        (820,254),(822,0),(780,988),(901,1035),(920,945)]


def lobby(q):
    def at(i,sign):
        return np.asarray(r.house_portal(i)[:2])+sign*q[12:]
    values=[*q[6:12],*at(23,-1),*at(20,1),r.CANOPY,r.POSTS,r.GLASS,r.SPREAD,r.WIDE,
            r.HEAD,r.GO,r.RISE_W,r.RISE_E,r.CAP_W,r.CAP_E,r.LIP,r.DOOR,r.ARC,r.GRADE_W,r.GRADE_E]
    return fit.arcs(q[:6],values,grid=False)


def floor(q,points):
    return fit.backproject(q[:6],"floor",fit.DOWN,points,2,0.)[:,:2]


def windows():
    import east_grid as g
    m1,m2=d.campus(g.LIFTED),d.campus(g.LOW)
    return {"Point03":("2-03","f",d.meal_camera(d.EYE),847,0,88,847,636),
            "Point06":("2-06","d",d.meal_camera(d.AIR),754,0,0,754,754),
            "PointSun":("2-06","f",d.meal_camera(d.AIR),965,0,405,965,453),
            "Point02":("3-02","f",m2,804,0,202,804,459),
            "PointBack":("3-02","b",m2,804,0,202,804,459),
            "Point04":("3-04","d",m1,795,0,0,795,795),
            "PointWest":("3-04","l",m1,818,0,167,818,481),
            "PointEast":("3-04","r",m1,818,0,167,818,481),
            "PointAvenue":("3-04","b",m1,885,0,286,885,411)}


def parallel(q):
    xyz=floor(q,PARALLEL)
    return np.array([xyz[i,k]-xyz[i+1,k] for i,k in [(0,0),(2,1),(4,1),(6,0),(8,0)]])


def solve():
    start=np.array([*r.DRONE,*r.GRADE])+np.array([5.35,-.44,0.,1.362,0.,0.]*2)
    def cost(q):
        return np.r_[lobby(q).obj(),parallel(q)/.068,q[12:]/.41]
    fit0=least_squares(cost,[*start,0.,0.],x_scale="jac",loss="soft_l1")
    if not fit0.success:raise ValueError(fit0.message)
    q=fit0.x
    grate=floor(q,DRAINS)
    air=[d.AIR[0]+d.DX,d.AIR[1]-d.DY,*d.AIR[2:]]
    centre=fit.backproject(air,"floor",[2112*.53/2]*3,CENTRE,2,0.)[:,:2]
    data=lobby(q).stats()
    return dict(drone=q[:6].round(8).tolist(),eye=q[6:12].round(8).tolist(),
                offset=q[12:].round(8).tolist(),grates=grate.round(6).tolist(),
                axis=round(float(grate[:,0].mean()),7),parallel=parallel(q).round(5).tolist(),
                bays=floor(q,BAYS).round(5).tolist(),middle=centre.round(5).tolist(),
                withheld={k:v["rms"] for k,v in data.items() if v["held"]},observations=data)


if __name__=="__main__":
    import east_grid as g
    report=solve()
    for key,measured in zip(("drone","eye","offset","grates","axis"),
                            (g.LIFTED,g.LOW,g.PAIR,g.GRATES,g.AXIS)):
        np.testing.assert_allclose(report[key],measured,atol=2.e-6,rtol=0.)
    with Path(sys.argv[1]).open("x",encoding="utf-8") as out:
        json.dump(report,out,indent=2,allow_nan=False)
    for key in ["axis","grates","offset","drone","eye","withheld"]:
        print(key,report[key])

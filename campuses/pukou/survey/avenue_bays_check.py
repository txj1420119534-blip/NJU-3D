"""Near and far photographs, road coverage and markings south of the star."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parent/"models")]
import avenue_bays as b
import avenue_observe as av
import yu
from monument_check import profile
from avenue_surface import outline,gradient,repair
from platform_fit import backproject

# 1_b, crop from (813,994) on the 2624 face, read at original size.
# The last near picks are already faint. Show the far terminations as
# holdouts, not as additional pitch constraints.
SOUTH_E=((266,422),(276,391),(286,363),(296,337),(305,314),(313,293),
         (321,273),(328,255),(334,238),(339,222),(345,208),(350,194))
SOUTH_W=((780,397),(767,369),(757,343),(747,320),(737,299),(728,279),
         (720,260),(713,243),(706,227),(700,213),(693,199),(688,186))
# At the tee. (0,283) on 1-14_b, magnified by 1.5.
CROSS=((477,185),(490,150),(103,192),(199,186),(257,156),(309,155),(248,188))
# Northbound 1_f, crop 644 x 762 from (711,1122), displayed at 75 %.
# Outer and inner edges appear together at the closest divider.
NORTH=((336,157),(357,93),(320,94),(304,262),(282,329),(252,427),
       (214,555),(167,557),(46,548),(137,552))


def near(ground):
    from avenue_cross import windows
    answer={}
    for row,uv,far in ((b.SOUTH_W,SOUTH_W,(640,81)),(b.SOUTH_E,SOUTH_E,(391,82))):
        pts=(np.array([*uv,far])+[813,994])*.5
        q=av.on_grade(av.D,pts,ground)
        pred=av.world(q)
        dz=pred[-1,:2]-row.end
        answer[row.name]=dict(pitch=av.statistics(q[:-1]),last_observed=pred[-1].round(3).tolist(),
                              gap_m=round(float(np.linalg.norm(dz)),3))
    side=(np.array(NORTH)/.75+[711,1122])*.5
    answer["parallel"]=av.world(av.on_grade(av.C,side,ground)).round(3).tolist()
    t=windows()["AisleTB"][2]
    z=np.full((len(CROSS),1),-3.97)
    for _ in range(12):
        pts=backproject(t,"back",(320.,320.,320.),np.array(CROSS)/1.5+(0,283),2,z)
        z=np.array([ground(x,y) for x,y,_ in pts])[:,None]
    answer["tee"]=pts.round(3).tolist()
    return answer


def check(root):
    scene=json.loads((root/"scene.json").read_bytes())
    parts={p["name"]:p for p in scene["parts"]}
    out={}
    with np.load(root/"meshes.npz",allow_pickle=False) as packed:
        def read(name):
            key=parts[name]["key"]
            g=packed[key+"v"][packed[key+"f"]]
            a,b=g.min(1),g.max(1)
            ix=(a[:,0]<35.)&(b[:,0]>-39.)&(a[:,1]<-188.)&(b[:,1]>-393.)
            return g[ix].astype(float),packed[key+"m"][ix]
        ground,_=read("land_terrain")
        road,materials=read("land_tracks")
        deck=np.vstack([road,read("land_walkways")[0],read("land_marks")[0]])
        public=np.asarray(scene["metadata"]["avenue_road"]).reshape(-1,3,3)
        paint,_=read("land_bayLines")
        drains,_=read("land_bayDrains")

    def above(mesh,xy):
        z=profile(mesh,np.asarray(xy),False)
        if not np.isfinite(z).all():
            first=np.flatnonzero(~np.isfinite(z))[0]
            raise ValueError(("Outside mesh",xy[first],len(xy)))
        return z

    out["photo"]=near(lambda x,y:float(above(ground,[(x,y)])[0]+.085))
    surface=outline()
    visits=public.mean(axis=1)
    higher=above(road,visits[:,:2])-visits[:,2]
    if abs(higher).max()>.021:
        raise ValueError(("Road overlap",visits[np.argmax(abs(higher))],abs(higher).max()))
    out["guide"]=dict(triangles=len(public),max_m=round(float(abs(higher).max()),7))
    targets=[]
    row_stats={}
    for row in (*b.ROWS,*b.SOUTH):
        poly=sh.Polygon([row.point(0),row.point(0,row.depth),
                         row.point(row.count,row.depth),row.point(row.count)])
        if not surface.covers(poly):raise ValueError(("Over verge",row.name))
        for i in range(row.count+1):
            targets.extend(row.point(i,v) for v in np.linspace(.123,row.depth-.07,21))
        targets.extend(row.point(i) for i in np.arange(.25,row.count,.25))
        size=float(np.linalg.norm(np.subtract(row.point(1),row.point(0))))
        row_stats[row.name]=dict(count=row.count,pitch_m=round(size,6),depth_m=row.depth)
    targets=np.array(targets)
    lift=above(paint,targets)-above(deck,targets)
    if abs(lift-.0036).max()>.00011:
        raise ValueError(("Missing stripe",targets[np.argmax(abs(lift-.0036))],lift.min(),lift.max()))
    out["paint"]=dict(positions=len(targets),faces=len(paint),rows=row_stats,
                      min_mm=round(float(lift.min()*1000),4),max_mm=round(float(lift.max()*1000),4))
    first=above(drains,[(x,y) for x,y,r in b.LIDS])-above(road,[(x,y) for x,y,r in b.LIDS])
    lids=[yu.world(u,v) for u,v,d in b.EAST_LIDS]+[yu.world(*b.GRATE)]
    later=above(drains,lids)-np.array([gradient(*p) for p in lids])
    if max(abs(np.r_[first,later]-[.015,.015,.015,.015,.019]))>.0001:
        raise ValueError(("Drain heights",first,later))
    out["hardware_mm"]=(1000*np.r_[first,later]).round(4).tolist()

    surface_names=np.array([m["name"] for m in scene["materials"]])
    patch=road[surface_names[materials]=="bays_repair"]
    normals=np.cross(patch[:,1]-patch[:,0],patch[:,2]-patch[:,0])
    area=.5*normals[:,2].sum()
    if abs(area-repair().area)>.008:raise ValueError(("Patch area",area))
    out["repair_m2"]=round(float(area),5)
    # Traverse the exact join with Kongzi Road and both narrowing
    # points on Central Avenue. Look for any exposed lip across the tee.
    tests={
        "avenue":(np.linspace(-379.,-192.51,1801),np.linspace(-2.72,8.25,14),False),
        "tee":(np.linspace(-34.,5.,531),np.linspace(-312.,-308.4,9),True),
        "steps":(np.linspace(-12.64,8.91,271),np.linspace(-276.41,-261.61,11),True)}
    out["clear"]={}
    for key,(along,across,east) in tests.items():
        a,z=np.meshgrid(along,across)
        xy=np.c_[a.ravel(),z.ravel()]
        if not east:xy=xy[:,::-1]
        h=above(deck,xy)
        eye=above(public,xy)
        base=above(ground,xy)
        gap=float(max(abs(h-eye)))
        rise=float(abs(np.diff(h.reshape(a.shape),axis=1)).max())
        if rise>.022 or gap>.021 or min(h-base)<.051 or max(h-base)>.123:
            raise ValueError(("Crossing",key,gap,rise,min(h-base),max(h-base)))
        out["clear"][key]=dict(positions=len(h),max_step_m=round(rise,6),max_guide_m=round(gap,6))
    return out


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=check(args.root)
    with args.out.open("x") as f:json.dump(result,f,indent=2,allow_nan=False)
    for k,v in result.items():print(k,v)

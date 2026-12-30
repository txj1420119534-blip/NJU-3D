"""Photo positions, actual roof mesh, footings and walk clearances.

The small oblique west window and corrugated roof were interpreted
jointly in 3-12 and 2-17. The latter is not an independent control.
"""
from pathlib import Path
import json
import argparse
import sys
from hashlib import sha256

import numpy as np
import shapely as sh
from shapely.affinity import rotate
sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project
from backcourt_fit import crop
from gables_fit import rig
from monument_check import profile
from frame import dump
import gables as g
import student_entries as e
import student_paths as a
import court_roofs as f

D1=(4352,2900,2054,.76)
D2=(4352,1648,1984,.55)
D3=(4352,2100,945,.95)
D6=(4352,0,0,.32)
# Clockwise from the north-west corner. The white panel west of C1 is
# the facade. Its base and the mostly obscured east deck are excluded.
MEASUREMENTS={
    "s1":(D1,[(536,243),(629,268),(597,366),(504,341)]),
    "c1":(D1,[(590,151),(651,169),(632,263),(557,247)]),
    "c1east":(D1,[(650,171),(729,191),(708,265),(628,247)]),
    "s1west":(D1,[(451,168),(551,195),(545,232),(443,207)]),
    "s2":(D2,[(435,411),(531,440),(513,502),(416,472)]),
    "c2":(D2,[(529,442),(652,479),(632,534),(522,504)]),
    "s2rear":(D2,[(523,504),(566,516),(557,550),(513,539)]),
    "c3":(D3,[(436,245),(606,300),(578,374),(414,332)]),
    "s3west":(D3,[(307,229),(426,258),(389,364),(295,343)]),
    "s3side":(D3,[(246,284),(299,297),(282,364),(227,350)]),
    "s3":(D3,[(457,389),(541,411),(504,504),(442,490)]),
    "c3side":(D3,[(596,348),(641,365),(624,419),(560,402)]),
    "c6":(D6,[(338,341),(386,353),(381,384),(333,370)])}
RETURN={"c1":((0,3),[(1261,294),(1301,313)]),
        "s1west":((0,1,2,3),[(1261,319),(1282,312),(1294,317),(1275,325)])}


def statistics(err):
    d=np.linalg.norm(err,axis=1)
    return dict(n=len(d),rms=float(np.sqrt(np.mean(d*d))),max=float(d.max()))


def photo(meshes):
    total=[]
    backs=[]
    by_roof={}
    for tag,i,x0,x1,y0,y1,z,*props in f.ROOMS+f.SHEDS:
        grid,observations=MEASUREMENTS[tag]
        pts=np.array([(*g.world(i,x,y),f.rim(z,y,y0,y1) if props else z)
                     for x,y in ((x0,y1),(x1,y1),(x1,y0),(x0,y0))])
        # Find the nearest actual vertices. Sheet seams start 3 mm
        # inside the plan. Flashings are 14 mm proud of the sheet.
        v=meshes[tag].reshape(-1,3)
        dist=np.linalg.norm(pts[:,None]-v[None],axis=2)
        actual=v[dist.argmin(1)]
        if dist.min(1).max()>.019:raise ValueError((tag,dist.min(1)))
        raw=crop(g.WINTER,"floor",*grid)
        d=(project(camera_matrix(*raw),actual)-observations)/grid[3]
        total.extend(d)
        by_roof[tag]=statistics(d)
        if tag in RETURN:
            indices,points=RETURN[tag]
            pred=project(camera_matrix(*rig("H",g.POSES)),actual[list(indices)])
            backs.extend(pred-points)
    primary,secondary=statistics(total),statistics(backs)
    if primary["max"]>20. or secondary["max"]>6.:raise ValueError((primary,secondary))
    return dict(nadir_4352_px=primary,return_crop_px=secondary,local_4352_px=by_roof)


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    t={}
    deck=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        for p in scene["parts"]:
            if p["group"] not in (f.KEY,a.KEY) and p["name"]!="land_terrain":continue
            k=p["key"]
            tri=data[k+"v"][data[k+"f"]].astype(float)
            if p["group"]==f.KEY:t[p["name"].removeprefix(f.KEY+"_")]=tri
            elif p["name"]=="land_terrain":
                k=tri.mean(1)
                land=tri[(k[:,0]>-376.)&(k[:,0]<-184.)&(k[:,1]>-102.)&(k[:,1]<14.)]
            elif p["name"].split("_",1)[1] in ("walk","aggregate","asphalt","deck_brick"):
                deck.append(tri)
            elif "_approach" in p["name"]:deck.append(tri)
    source=photo(t)
    public=sh.union_all([a.patches()[0],e.entries()])
    dmin=1.e4
    count=0
    for key,x,y,w,d,_,_,angle in scene["barriers"]:
        if key!=f.KEY:continue
        obstacle=rotate(sh.box(x-w/2,y-d/2,x+w/2,y+d/2),angle,use_radians=True)
        dmin=min(dmin,public.distance(obstacle))
        count+=1
    if dmin<.018:raise ValueError(("Bollard touches path",dmin))
    mesh=np.concatenate(list(t.values()))
    # Check all four footings and the entire length of each paved
    # passage below the roof. Include truss knees outside the sheets.
    buried=[]
    samples=[]
    for tag,i,x0,x1,y0,y1,z,skin,(west,east,low,high) in f.SHEDS:
        feet=t[tag].reshape(-1,3)
        for u in (west,east):
            for v in (low,high):
                pos=np.array(g.world(i,u,v))
                corner=feet[np.linalg.norm(feet[:,:2]-pos,axis=1)<.17]
                bottom=np.unique(corner[corner[:,2]<corner[:,2].min()+.004],axis=0)
                if len(bottom)!=4:raise ValueError(("Shoe",tag,u,v))
                buried.extend(profile(land,bottom[:,:2],False)-bottom[:,2])
        u,v=np.meshgrid(np.arange(min(west,x0)-.14,max(east,x1)+.14,.044),
                        np.arange(min(low,y0)-.14,max(high,y1)+.14,.044))
        xy=np.array(g.world(i,u.ravel(),v.ravel())).T
        samples.extend(xy[sh.contains_xy(public.buffer(-.009),*xy.T)])
    if len(buried)!=16*len(f.SHEDS):raise ValueError("Missing footings")
    soles=np.array(samples)
    street=profile(np.concatenate(deck),soles,False)
    head=profile(mesh,soles,True)
    clearance=head-street
    if min(buried)<.086 or not np.isfinite(street).all() or clearance.min()<2.22:
        raise ValueError(("Overhead",min(buried),clearance.min(),soles[clearance.argmin()]))
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),photos=source,
                barriers=count,min_plan_m=dmin,posts=len(buried)//4,
                shoe_corners=len(buried),min_embed_m=float(min(buried)),
                passage=len(soles),covered=int(np.isfinite(head).sum()),
                min_clearance_m=float(clearance.min()))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for arg in ("model","report"):ap.add_argument(arg,type=Path)
    args=ap.parse_args()
    out=check(args.model)
    print(out["photos"]["nadir_4352_px"],out["photos"]["return_crop_px"])
    print({k:v for k,v in out.items() if k!="photos"})
    dump(args.report,out)

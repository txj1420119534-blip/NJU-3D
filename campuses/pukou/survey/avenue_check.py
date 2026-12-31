"""Reread the Jinling corridor including both curved ties and the lake slope.

Probes refer to the final triangle surfaces. The planar coverage checks
are supplementary to the elevation traces. Grate reprojection is an export
consistency test, not an independent accuracy measurement.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from dining_check import frame
from yun_check import meshes
from yun_edge_check import extent
from yun_lane import JINLING
import xinghu as x
import dining as d
import jinling_lane as j
import east_grid as g
import avenue_register as a
import service_green as lawn


def subset(src,scene):
    deck=[]
    for row in scene["parts"]:
        if row["name"] not in {
                "land_terrain","land_tracks","land_walkways","jinling_avenue",
                "xiping_court_paths","services_aprons","dining15_forecourt",
                "south2_concourse","xinghu_entry"}:continue
        key=row["key"]
        t=src[key+"v"].astype(float)[src[key+"f"]]
        lo,hi=t.min(1),t.max(1)
        t=t[(hi[:,0]>-708)&(lo[:,0]<-610)&(hi[:,1]>-464)&(lo[:,1]<130)]
        if row["name"]=="land_terrain":ground=t
        else:deck.append(t)
    return np.concatenate(deck),ground


def details(src,scene):
    drains=[]
    for name,t in meshes(src,scene,"jinling"):
        if name=="road_drain":
            v=frame(t.reshape(-1,3))
            drains.append([*((v.min(0)+v.max(0))[:2]*.5),v[:,2].max()])
            np.testing.assert_allclose(np.ptp(v[:,:2],axis=0),[.456,.644],atol=.0001)
        if name=="inlets":inlets=frame(np.unique(t.reshape(-1,3),axis=0))
    actual=np.array(drains)
    err,which=cKDTree(actual[:,:2]).query(g.GRATES)
    if len(set(which))!=4 or err.max()>.0001:raise ValueError(("Gullies",err))
    # Lift the ray to the actual flush bar level, not the fitted plane.
    mat=a.fit.camera_matrix(g.LIFTED,"floor",a.fit.DOWN)
    pixels=a.fit.project(mat,actual[which])
    diff=np.linalg.norm(pixels-a.DRAINS,axis=1)
    if diff.max()>.32:raise ValueError(("Grate reprojection",diff))
    corners=[]
    for u,ends in [(j.WEST,(117.937,137.379)),(j.EAST,(120.849,135.848))]:
        for y in ends:
            q=inlets[(abs(inlets[:,0]-u)<.06)&(abs(inlets[:,1]-y)<.07)]
            if len(q)<4:raise ValueError(("Bay end",u,y))
            delta=abs(float(q[:,1].mean()-y))
            if delta>.001:raise ValueError(("Bay stroke",delta))
            corners.append(round(delta*1000.,5))
    # The 24 x 2 hexagonal caps are a further 2 mm above the rubber.
    strip=inlets[(inlets[:,1]>26.95)&(inlets[:,1]<27.39),2]
    peak=strip.max()
    pads=strip[strip<.04].max()
    if (abs(pads-.039)>.0001 or abs(peak-.041)>.0001 or
            (strip>.04).sum()!=24*2*6):raise ValueError(("Speed table",pads,peak))
    return dict(drains=len(drains),grille_mm=(err*1000).round(6).tolist(),
                pixels=pixels.round(3).tolist(),error_px=diff.round(5).tolist(),
                bay_mm=corners,speed_table_m=round(float(pads),4),caps_m=round(float(peak),4))


def probe(deck,ground,label,grid,max_step=.043):
    samples=grid.reshape(-1,2)
    top=profile(deck,samples,False)
    bottom=profile(ground,samples,False)
    bad=~np.isfinite(top-bottom)
    if bad.any():raise ValueError((label,"Open",bad.sum(),samples[bad][:4]))
    z=top.reshape(grid.shape[:2])
    step=max(abs(np.diff(z,axis=k)).max() for k in (0,1))
    earth=top-bottom
    if earth.min()<.024 or step>max_step:
        raise ValueError((label,"Level",step,earth.min(),grid.shape))
    return dict(samples=len(top),highest_change_m=round(float(step),6),
                least_cover_m=round(float(earth.min()),6))


def lanes(deck,ground):
    table={}
    area=extent(deck)
    for key,line,w in [
        ("gate",j.approach(),7.76),
        ("avenue",[d.world(j.AXIS,j.LOW+.013),d.world(j.AXIS,j.HIGH-.013)],8.275),
        ("north",[*j.rise(),*JINLING[:2]],5.47)]:
        route=sh.LineString(line)
        band=route.buffer(w,cap_style="flat")
        # Allow for float32 roundoff along independent slab boundaries.
        loss=band.difference(area)
        if loss.area>.0001:raise ValueError((key,"Coverage",loss.area,loss.bounds))
        pts=sh.get_coordinates(sh.segmentize(route,.143))
        across=np.gradient(pts,axis=0)[:,::-1]*[-1.,1.]
        across/=np.linalg.norm(across,axis=1)[:,None]
        grid=pts[:,None]+across[:,None]*np.linspace(-w,w,47)[None,:,None]
        table[key]=dict(probe(deck,ground,key,grid),length_m=round(route.length,5),
                        area_m2=round(band.area,6),uncovered_m2=round(loss.area,9))
    return table


def joins(deck,ground):
    table={}
    for key,y,w in (("low",j.LOW,7.67),("high",j.HIGH,5.426)):
        row=np.r_[np.linspace(-.4,.4,101),-.001,-.0001,.0001,.001]
        yy,xx=np.meshgrid(y+np.sort(row),j.AXIS+np.linspace(-w,w,117))
        hits=np.stack(d.world(xx,yy),axis=2)
        table[key]=probe(deck,ground,key,hits,.004)
    for k,(y,left,half) in enumerate([(lawn.LANE,lawn.TURN+4.66,1.74),(-81.98,-55.,1.8),
                                       (-67.701,-55.,.912)]):
        u,v=np.meshgrid(np.linspace(left,j.WEST+.23,351),np.linspace(y-half,y+half,15))
        table["west"+str(k)]=probe(deck,ground,k,np.stack(d.world(u,v),axis=2))
    u,b=np.meshgrid(np.linspace(-32.,-13.,432),np.linspace(-.961,.961,35))
    v=x.footpath(u)[0]+b
    table["lake"]=probe(deck,ground,"Lake",np.stack(d.world(u,v),axis=2),.011)
    return table


def boughs(src,scene):
    """Full two-metre walking strip, independent of tour centreline."""
    u,dy=np.meshgrid(np.linspace(-25.12,33.27,1441),np.linspace(-1.,1.,21))
    v=x.footpath(u)[0]+dy
    points=np.column_stack(d.world(u.ravel(),v.ravel()))
    high=d.Z+x.crown(u,v).ravel()+.006
    h=np.full(len(points),np.inf)
    number=0
    for key,t in meshes(src,scene,"xinghu"):
        if not key.startswith("shade"):continue
        q=t[:,:,:2].reshape(-1,2)
        use=((points>=q.min(0))&(points<=q.max(0))).all(1)
        if not np.any(use):continue
        height=profile(t,points[use],True)-high[use]
        h[use]=np.minimum(h[use],height)
        number+=1
    if number<6 or not np.isfinite(h.min()) or h.min()<2.19:
        raise ValueError(("Shade trees",number,h.min(),points[h.argmin()]))
    return dict(nearby=number,samples=len(h),minimum_m=round(float(h.min()),5),
                where_m=points[h.argmin()].round(5).tolist())


def check(model):
    data=(model/"scene.json").read_bytes()
    scene=json.loads(data)
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        parts=details(src,scene)
        trees=boughs(src,scene)
        deck,ground=subset(src,scene)
    checks={**lanes(deck,ground),**joins(deck,ground)}
    return dict(scene_sha256=sha256(data).hexdigest(),details=parts,boughs=trees,sections=checks,
                samples=sum(v["samples"] for v in checks.values()))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    report=check(args.model)
    dump(args.output,report)
    print(report["samples"],"pavement levels",report["details"]["drains"],"grates")

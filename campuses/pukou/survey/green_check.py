"""Inspect stud centres, substrate, pier heights and two verges on the export."""
from pathlib import Path
import argparse
import sys
from hashlib import sha256
import json

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from orchard_check import meshes
from platform_fit import project,camera_matrix
from laneway_fit import L,F,crop
import green_fit as f
import green as g
import laneway as l
import century
import verge


def stats(err):
    if not np.isfinite(err).all():raise ValueError("Missing surface or invalid projection")
    return dict(n=int(err.size),rms=round(float(np.mean(err**2)**.5),5),
                maximum=round(float(abs(err).max()),5))


def roadside(terrain):
    a=crop(century.COMMERCIAL,"floor",8448,0,1024,.42)
    x=np.linspace(-386.29,-336.331,717)
    results={}
    for name,cam,axis,side,pixels in [
        ("left_south",L,1,1,[(1700,291),(1707,364),(1709,445),(1711,523),(1718,635),(1723,735)]),
        ("left_north",L,1,0,[(1828,291),(1836,364),(1851,445),(1862,523),(1879,635),(1899,735)]),
        ("floor_south",a,0,1,[(0,979),(184,982),(330,986),(505,991),(584,997)]),
        ("floor_north",a,0,0,[(0,759),(102,761),(292,765)]),
        ("front_north",F,0,0,[(502,578),(628,593),(861,636),(1024,653),(1152,664)])]:
        xy=np.c_[x,l.sides(x)[side]]
        xyz=np.c_[xy,profile(terrain,xy,False)+g.ROAD]
        uv=project(camera_matrix(*cam),xyz)
        pix=np.array(pixels)
        if np.any(np.diff(uv[:,axis])<=0):raise ValueError(("Folded edge",name))
        results[name]=stats(np.interp(pix[:,axis],uv[:,axis],uv[:,1-axis])-pix[:,1-axis])
    return results


def check(model):
    path=model/"scene.json"
    meta=json.loads(path.read_text())
    names=[p["name"] for p in meta["materials"]]
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        parts,mats=meshes(meta["parts"],src,"yuying")
        surfaces={}
        edge=[]
        for p in meta["parts"]:
            if p["name"] in ("westmarket_platform","westmarket_alley","westmarket_front_paving"):
                k=p["key"]
                edge.append(src[k+"v"].astype(float)[src[k+"f"]])
            if p["name"] not in ("land_tracks","land_terrain"):continue
            k=p["key"]
            tri=src[k+"v"].astype(float)[src[k+"f"]]
            lo,hi=tri[:,:,:2].min(1),tri[:,:,:2].max(1)
            m=(lo[:,0]<-256.)&(hi[:,0]>-390.)&(lo[:,1]<-104.)&(hi[:,1]>-150.)
            surfaces[p["name"]]=tri[m]
    road,terrain=surfaces["land_tracks"],surfaces["land_terrain"]
    ans=dict(scene_sha256=sha256(path.read_bytes()).hexdigest(),west_px=roadside(terrain))
    # Span both sides of the shop pavement joint. Checking the road centre
    # alone missed a crescent-shaped gap beside the side street.
    x=np.linspace(-375.775,-329.167,977)
    u=np.linspace(-.333,.201,33)
    xy=np.stack(np.broadcast_arrays(x,l.sides(x)[1]+u[:,None]),-1)
    tri=np.concatenate([road,*edge,parts["yuying_west_apron"]])
    z=profile(tri,xy.reshape(-1,2),False)
    if not np.isfinite(z).all():raise ValueError(("Shop edge gap",int((~np.isfinite(z)).sum())))
    ans["stone_joint"]=dict(samples=int(z.size))
    key="yuying_reflectors"
    # Independent mesh extents. Only the blue casting, not screw heads.
    body=parts[key][mats[key]==names.index("cyan_pottery")].reshape(-1,44*3,3)
    low,high=body.min(1),body.max(1)
    if len(body)!=35:raise ValueError(("Stud count",len(body)))
    xy=(low[:,:2]+high[:,:2])*.5
    # The picked point is on the bright sloped shoulder, 7 mm below the cap.
    pt=np.c_[xy,high[:,2]-.007]
    theta=np.arange(32)*np.pi/16
    subs=xy[:,None,:]+.077*np.c_[np.cos(theta),np.sin(theta)]
    feet=profile(road,subs.reshape(-1,2),False).reshape(len(body),-1)
    embed=feet-low[:,2,None]
    clear=high[:,2,None]-feet
    if not np.isfinite(feet).all() or np.min(embed)<=0 or np.min(clear)<.013:
        i=np.unravel_index(embed.argmin(),embed.shape)
        raise ValueError(("Raised stud",i,float(embed.min()),float(clear.min()),pt[i[0]]))
    ans["studs"]=dict(n=len(pt),contact=int(feet.size),minimum_overlap_m=round(float(embed.min()),5),
                      minimum_projection_m=round(float(clear.min()),5))
    for name,cam,k,pix in [("right",f.XR,slice(0,15),f.rb),("back",f.XB,slice(19,35),f.bb),
                           ("held94",f.CHECK,slice(15,19),f.HOLD)]:
        e=project(camera_matrix(*cam),pt[k])-pix
        ans[name+"_px"]=stats(e)
    # Inspect caps independently of the post bases. Include the two hidden
    # posts and three extensions on the west that are only interpolated.
    key="yuying_brick_piers"
    cap=parts[key][mats[key]==names.index("bluebrick4")].reshape(-1,12*3,3)
    whole=parts[key][mats[key]==names.index("bluebrick0")].reshape(-1,12*3,3)
    pt=(cap.min(1)+cap.max(1))*.5
    pt[:,2]=cap.max(1)[:,2]
    err=pt-np.array([g.pier(i) for i in g.POSTS])-[0,0,g.TOP]
    soil=profile(terrain,pt[:,:2],False)
    gap=soil-whole[:,:,2].min(1)
    if max(abs(err).ravel())>.0002 or np.min(gap)<.034 or not np.isfinite(gap).all():
        raise ValueError(("Fence contact",gap,err))
    ans["piers"]=dict(n=len(pt),min_overlap_m=round(float(np.min(gap)),4),
                      centres_mm=stats(err*1000))
    branch=verge.spline(g.LIMB,.231)
    q=np.linspace(.313,branch.length-.891,357)
    def sample(d):return np.array([branch.interpolate(u).coords[0] for u in d])
    d=sample(q+.05)-sample(q-.05)
    norm=d[:,[1,0]]*[-1.,1.]/np.linalg.norm(d,axis=1)[:,None]
    xy=sample(q)[:,None,:]+norm[:,None,:]*np.linspace(-1.761,1.761,19)[None,:,None]
    z=profile(road,xy.reshape(-1,2),False)
    dz=z-profile(terrain,xy.reshape(-1,2),False)
    if not np.isfinite(z).all() or np.min(dz)<.086:
        raise ValueError(("Unpaved branch",int(np.sum(~np.isfinite(z))),xy.reshape(-1,2)[dz.argmin()]))
    ans["fork"]=dict(samples=int(z.size),min_height_m=round(float(min(dz)),5))
    return ans


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for key in ("model","out"):p.add_argument(key,type=Path)
    a=p.parse_args()
    result=check(a.model)
    dump(a.out,result)
    print(result)

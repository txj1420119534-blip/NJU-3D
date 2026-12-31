"""Recheck the P62 furniture in the evaluated model, in local metres."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
import shapely as sh
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dining_check import frame,grid
from monument_check import profile,solid
from yun_check import turn
import dining as d
import jinling_green as g
import kiosk_fit


def decode(src,scene,tag):
    part=next(p for p in scene["parts"] if p["name"]==tag)
    k=part["key"]
    v=src[k+"v"].astype(float)
    f=src[k+"f"]
    for x,y,z,a,s in part["instances"] or [(0.,0.,0.,0.,1.)]:
        pts=v*s
        pts[:,:2]=pts[:,:2]@turn(a)
        yield frame(pts+[x,y,z]),f,src[k+"m"]


def visibility(src,scene):
    """Project the foreground avenue trees onto the west case.

    Clip the candidate rays to the segment from the observation point to
    the light box. Sample the sign band and poster separately. This ignores
    the case's own hood, buildings and vegetation outside the avenue group.
    """
    x,y,_,_,pitch,bottom,head,strip,top=g.BOARDS[0]
    # Front of the lights and the leaflet differ in depth by 19 mm.
    rows=grid(y+np.linspace(-pitch*.5+.18,pitch*.5-.18,97),np.linspace(strip+.07,top-.09,21))
    lower=grid(y+np.linspace(-pitch*.5+.264,pitch*.5-.264,85),np.linspace(bottom+.17,head-.17,41))
    rays=np.vstack((np.c_[np.full(len(rows),x+.125),rows],np.c_[np.full(len(lower),x+.144),lower]))
    result={}
    for camera,origin in (("photo",[d.EYE[0]+d.DX,d.DY-d.EYE[1],d.EYE[2]]),
                          ("approach",frame(np.array([scene["cameras"]["JinNotice"]["eye"]]))[0])):
        start=np.array(origin)
        hit=np.zeros(len(rays),bool)
        uv=(rays[:,1:]-start[1:])/(start[0]-rays[:,:1])
        dot=sh.points(uv)
        tree=sh.STRtree(dot)
        for part in scene["parts"]:
            name=part["name"]
            if not name.startswith(("jinling_canopy","jinling_fir")):continue
            for v,f,_ in decode(src,scene,name):
                if (v[:,0].max()<x+.12 or v[:,1].min()>y+4. or v[:,1].max()<y-4.):continue
                # Some branches straddle the case plane. Solve for
                # distance to each candidate instead of counting it all.
                tri=v[f]
                tri=tri[tri[:,:,0].max(1)>=x+.123]
                if not len(tri):continue
                if np.any(tri[:,:,0]>=start[0]):raise ValueError("Check eye plane")
                image=(tri[:,:,1:]-start[1:])/(start[0]-tri[:,:,:1])
                i,j=tree.query(sh.polygons(image),predicate="intersects")
                a,b,c=tri[i].transpose(1,0,2)
                n=np.cross(b-a,c-a)
                den=(n*(rays[j]-start)).sum(axis=1)
                t=(n*(a-start)).sum(axis=1)/den
                hit[j[(t>0.)&(t<1.)]]=True
        result[camera]=dict(strip=round(float(hit[:len(rows)].mean()),5),
                            poster=round(float(hit[len(rows):].mean()),5))
    return dict(upper_samples=len(rows),lower_samples=len(lower),views=result)


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    report={"scene_sha256":sha256(path.read_bytes()).hexdigest()}
    materials={q["name"]:j for j,q in enumerate(scene["materials"])}
    if scene["materials"][materials["led_red"]]["style"]!="beam":
        raise ValueError("Lost red sign material")
    src=np.load(model/"meshes.npz",allow_pickle=False)
    def read(name,validate=False):
        v,f,m=next(decode(src,scene,"jinling_"+name))
        if validate:report[name]=solid(name,v,f)
        return v[f],m
    case,cm=read("cases",True)
    trunks=[]
    for part in scene["parts"]:
        if not part["name"].startswith(("jinling_canopy","jinling_fir")):continue
        # Only the indexed trunk up to its crown is closed. Branches
        # are separate solids and leaf sprays include open surfaces.
        k=part["key"]
        if part["name"].startswith("jinling_canopy_winter"):
            # court_tree.stem emits 23 rings of 19 points as separate
            # bark panels with duplicated but coincident edges. Weld
            # exact positions only, leaving gaps detectable by solid().
            faces=src[k+"f"][:870]
            stem,back=np.unique(src[k+"v"][faces.ravel()].astype(float),
                                axis=0,return_inverse=True)
            faces=back.reshape(-1,3)
            if len(stem)!=437 or len(faces)!=870:raise ValueError("Winter stem")
        else:
            stem=src[k+"v"][:84].astype(float)
            faces=src[k+"f"][:164]
            if faces.max()!=83:raise ValueError("Check trunk profile")
        trunks.append(solid(part["name"],stem,faces)["signed_volume_m3"])
    if len(trunks)<9:raise ValueError("Check tree library")
    report["trunk_volumes_m3"]=trunks
    display,dm=read("placards",True)
    led=display[dm==materials["led_red"]]
    if len(led)<20000:raise ValueError("Missing type")
    bed=read("beds",True)[0]
    street=read("avenue",True)[0]
    kerb=read("margins",True)[0]
    panel=case[cm==materials["display_umber"]].reshape(-1,3)
    roots=np.array([[x,y] for x,y,_,_ in g.ROW])
    counts=[]
    for x,y,yaw,n,pitch,bottom,head,strip,top in g.BOARDS:
        def local(p):return (p[:,:2]-[x,y])@turn(-yaw)
        u,v=local(panel).T
        gap=(n-1)*pitch*.5
        letters=led.reshape(-1,3)
        written=local(letters)
        height=letters[:,2]
        for j in range(n):
            dx=j*pitch-gap
            keep=(abs(u-dx)<.084)&(abs(v)<.095)
            points=panel[keep]
            lo,hi=points[:,2].min(),points[:,2].max()
            if abs(hi-top)>.0001 or lo>-.1:raise ValueError(("Post",x,y,dx,lo,hi))
            xy=np.array([dx,0])@turn(yaw)+[x,y]
            floor=profile(bed,xy[None],False)[0]
            if not lo<floor<top or abs(floor-.05)>.0001:raise ValueError("Unsupported post")
            if j==0:continue
            visible=(abs(written[:,0]-dx+.5*pitch)<.5*pitch)&(abs(written[:,1]+.125)<.006)
            h=height[visible]
            if len(h)<3600 or min(h)<strip or max(h)>top:raise ValueError("Dim display")
            counts.append(len(h)//36)
        # Check the actual width of each board against the trunk stations.
        pts=local(roots)
        if sh.distance(sh.MultiPoint(pts),sh.box(-gap-.079,-.39,gap+.079,.17))<.48:
            raise ValueError("Trunk interrupts board")
    report["dot_counts"]=counts

    lamp=[]
    fit=kiosk_fit.lamps()["solution"]
    np.testing.assert_allclose(fit,[*g.LAMPS[0],*g.LAMPS[1],g.STEM,g.HEAD,g.ARM],rtol=0,atol=.0001)
    for v,f,m in decode(src,scene,"dining15_fork_lamp"):
        shade=v[np.unique(f[m==materials["chalk"]])]
        base=v[np.unique(f[m==materials["concrete"]])]
        xy=base[:,:2].mean(0)
        expected=g.LAMPS[len(lamp)]
        np.testing.assert_allclose(xy,expected,rtol=0,atol=.0001)
        if abs(shade[:,1].mean()-xy[1])>.0001 or base[:,2].min()>=0:
            raise ValueError("Lamp position")
        for sign in (-1,1):
            half=shade[(shade[:,0]-xy[0])*sign>0]
            np.testing.assert_allclose(half.mean(0),[xy[0]+sign*g.ARM,xy[1],g.HEAD-.061],rtol=0,atol=.0001)
        lamp.append(xy.round(5).tolist())
    if len(lamp)!=2:raise ValueError("Lamp count")
    report["lamp_bases"]=lamp
    # Continuous paths to the west of the avenue, plus a 1.74 metre
    # strip across the northern and southern mouths of the cycle bays.
    crossing=0
    for x0,x1,y in ((-48.48,-29.,-15.705),(-48.48,-29.,7.362),
                    (-35.,-5.544,45.658),(-35.,-5.544,-49.881)):
        xy=grid(np.linspace(x0,x1,540),np.linspace(y-.87,y+.87,27))
        tiles=np.vstack([street,bed,kerb])
        z=profile(tiles,xy,False)
        if not np.isfinite(z).all() or abs(z).max()>.02:
            raise ValueError(("Crossing grade",xy[np.argmax(abs(z))]))
        crossing+=len(z)
    report["crossing_points"]=crossing
    report['occlusion']=visibility(src,scene)
    for name,rates in report["occlusion"]["views"].items():
        if rates["strip"]>.03 or rates["poster"]>.01:
            raise ValueError(("Recheck tree occlusion",name,rates))
    src.close()
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=check(args.model)
    with args.out.open("x") as stream:json.dump(result,stream,indent=2)
    print(json.dumps(result))

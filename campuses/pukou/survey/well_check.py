"""Check the modelled lower aisles against both the floor and the flights above."""
import argparse
from pathlib import Path
import json
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from orchard_check import meshes
import twin as t
import well as w
import well_fit as f


def ring(tri):
    # Three samples per radial tile, away from the dark joint gaps.
    a=(np.arange(88)[:,None]+[.07,.5,.93])*np.pi/44
    report={}
    for name,r,h in [("rim",w.CORE-.052,.248),("flags",w.RADIUS-.034,w.TOP)]:
        flat=a.ravel()
        xy=np.array(t.place(w.X+r*np.cos(flat),w.Y+r*np.sin(flat))).T
        top=profile(tri,xy,False)
        err=np.max(np.abs(top-t.DECK-h))
        if not err<.0009:raise ValueError((name,err))
        report[name]=dict(samples=len(top),maximum_error_m=float(err))
    # Recover both radii from the tops of the tessellated flags.
    v=tri.reshape(-1,3)
    pts=v[abs(v[:,2]-w.TOP-t.DECK)<.0001]
    u,y=t.local(*pts[:,:2].T)
    radii=np.hypot(u-w.X,y-w.Y)
    for key,px,edge in [("inner",f.INNER,radii.min()),("outer",f.OUTER,radii.max())]:
        xyz=f.backproject(*f.D,px+f.OD,2,pts[:,2].mean())
        u,y=t.local(*xyz[:,:2].T)
        holdout=(np.arange(len(px))%4==2)
        err=(np.hypot(u-w.X,y-w.Y)-edge)[holdout]
        rms=np.sqrt(np.mean(err**2))
        if not rms<.058:raise ValueError((key,err))
        report[key]=dict(recovered_m=float(edge),held_count=len(err),held_rms_m=float(rms))
    return report


def underpass(parts):
    floor=np.concatenate([parts["twin_"+q] for q in (
        "outside","paving","ceiling","apron","bridge","court","turns","inner_flight")])
    base=floor[floor[:,:,2].max(1)<t.DECK+.16]
    above=floor[floor[:,:,2].min(1)>t.DECK+.174]
    turns=parts["twin_turns"]
    slab=turns[turns[:,:,2].min(1)<t.UPPER+.048]
    side={}
    for s in [-1,1]:
        u,v=np.meshgrid(s*w.LANE+np.linspace(-.264,.264,19),np.linspace(10.086,22.083,431))
        u,v=u.ravel(),v.ravel()
        xy=np.array(t.place(u,v)).T
        z=profile(base,xy,False)
        head=profile(above,xy,True)-z
        deck=np.max(np.abs(z-t.DECK))
        if not deck<.013 or not head.min()>2.39:raise ValueError(("underpass",deck,head.min()))
        cut=(v>t.TURN_FIRST+.074)&(v<t.TURN_FIRST+t.TURN_WIDTH-.12)
        top=profile(slab,xy[cut],False)
        dz=top-z[cut]
        if not dz.min()>2.59 or not dz.max()<3.33:raise ValueError(("upper",dz.min(),dz.max()))
        side[str(s)]=dict(samples=len(z),deck_error_m=float(deck),clearance_m=float(head.min()),
                          stacked=int(cut.sum()),floor_difference_m=[float(dz.min()),float(dz.max())])
    return side


def lining(parts):
    """Shoot horizontal rays from inside. There was daylight behind the west sashes."""
    tri=np.concatenate([parts["twin_"+key] for key in ("court","wings","kitchen")])
    x,y=t.local(*tri[:,:,:2].transpose(2,0,1))
    z=tri[:,:,2]
    out={}
    for name,u,v,dist,cols,top in [
        ("west",y,z,x,[21.,32.65],5.26),
        ("east",-y,z,-x,[-32.65,-21.],5.501),
        ("back",-x,z,y,[-5.149,5.328],w.PLANE)]:
        cuts=np.stack([u,v,dist],axis=2)
        cuts=cuts[cuts[:,:,2].max(1)>top-.163]
        px=np.stack(np.meshgrid(np.linspace(*cols,193),
                     np.linspace(t.DECK+.05,13.65,121)),axis=2).reshape(-1,2)
        depth=profile(cuts,px,True)
        if not (depth.max()<top+.039 and depth.min()>top-1.21):
            raise ValueError((name,depth.min(),depth.max(),px[np.argmax(depth)]))
        out[name]=dict(samples=len(depth),maximum_depth_m=float(depth.max()))
    return out


def beams(parts):
    """The runners start over the posts and stop inside the edge of the well."""
    cap=parts["twin_facade"].reshape(-1,3)
    _,v=t.local(*cap[:,:2].T)
    z=cap[:,2]-t.CROWN
    membrane=v[abs(z+.708)<.00012]
    end=float(membrane.max())
    pts=parts["twin_ceiling"].reshape(-1,3)
    u,v=t.local(*pts[:,:2].T)
    dz=pts[:,2]-t.CROWN
    out=[]
    for side in (-1,1):
        x=side*t.PITCH
        near=abs(u-x)<.21
        post=v[near&(abs(dz+.769)<.00012)]
        beam=v[near&(abs(dz+1.157)<.00012)]
        low,high=map(float,(beam.min(),beam.max()))
        land=float(post.max())-low
        limit=end-high
        if not .15<land<.4 or not .01<limit<.11:
            raise ValueError(("roof support",side,land,limit))
        # Compare both sides of the soffit to the actual flat slab.
        roof=parts["twin_facade"]
        roof=roof[roof[:,:,2].min(1)>t.CROWN-1.]
        a,b=np.meshgrid(x+np.linspace(-.184,.184,13),np.linspace(low+.002,high-.002,109))
        xy=np.array(t.place(a.ravel(),b.ravel())).T
        recess=profile(roof,xy,True)
        if np.max(abs(recess-(t.CROWN-.94)))>.001:
            raise ValueError(("uncovered beam",side))
        out.append(dict(centre_u_m=x,span_m=high-low,bearing_m=land,
                        roof_margin_m=limit,covered=len(xy)))
    return out


def check(model):
    obj=json.loads((model/"scene.json").read_text())
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        parts,_=meshes(obj["parts"],data,"twin")
    border=parts["twin_well_ring"]
    report=dict(ring=ring(border),aisles=underpass(parts),lining=lining(parts),
                beams=beams(parts),beds=[])
    for i,(x,y,r,h,d) in enumerate(w.STEMS):
        tree=parts[f"twin_slender{i}"].reshape(-1,3)
        tip=tree[tree[:,2]<t.DECK+.1]
        soil=profile(border,tip[:,:2],False)
        embed=float(np.min(soil-tip[:,2]))
        u,v=t.local(*tree[:,:2].T)
        if not embed>.135 or not np.all((u>-5.5)&(u<5.257)):
            raise ValueError(("tree",i,embed,u.min(),u.max()))
        report["beds"].append(dict(stem=i,embed_m=embed,
            width_m=float(np.ptp(u)),height_m=float(tree[:,2].max()-np.mean(soil))))
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for name in ("model","out"):parser.add_argument(name,type=Path)
    args=parser.parse_args()
    result=check(args.model)
    dump(args.out,result)
    print(result)

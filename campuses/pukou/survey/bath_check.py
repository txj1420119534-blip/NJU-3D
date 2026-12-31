"""Independent 3-09 roof, door, foot and junction checks on final triangles."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from platform_fit import project,camera_matrix
import bath as b
import bath_fit as fit
import student_paths
import upper


def read(root,scene):
    store={}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for m in scene["parts"]:
            name=m["name"]
            if (m["group"] not in (b.KEY,b.GARDEN,student_paths.KEY) and
                    name not in ("land_terrain","land_walkways","land_tracks","land_marks",upper.KEY+"_apron")):
                continue
            k=m["key"]
            v=src[k+"v"].astype(float)
            tri=v[src[k+"f"]]
            if m["instances"]:
                if m["group"]!=b.GARDEN:raise ValueError(("Indirect structure",name))
                # Garden light instances stay off the three doorways.
                continue
            lo,hi=tri[:,:,:2].min(axis=1),tri[:,:,:2].max(axis=1)
            active=np.all(lo<(-381.,-10.),axis=1)&np.all(hi>(-416.,-111.),axis=1)
            if np.any(active):store[name]=tri[active]
    return store


def structure(mesh):
    lookup=cKDTree(np.vstack([v.reshape(-1,3) for k,v in mesh.items() if k.startswith(b.KEY+"_")]))
    q=b.dimensions()
    pts=fit.points(q)
    gap,node=lookup.query(list(pts.values()))
    found=dict(zip(pts,lookup.data[node]))
    if gap.max()>.00012:raise ValueError(("Roof, sill or jamb",dict(zip(pts,gap))))
    def differences(data):
        err=[]
        for i,items in enumerate(data):
            screen=camera_matrix(*fit.rig(q,i))
            delta=project(screen,[found[k] for k in items])-np.asarray(list(items.values()))
            err.append(delta)
        d=np.vstack(err)
        return dict(n=len(d),rms_px=round(float(np.mean(d*d)**.5),4),
                    peak_px=round(float(np.linalg.norm(d,axis=1).max()),3))
    return dict(keys=len(node),max_deviation_mm=round(float(gap.max()*1000.),5),
                reprojection=differences(fit.DATA),held=differences(fit.HELD))


def steps(mesh,metadata):
    # Read triangle heights over the open central part of each flight.
    # Test away from the doors, projecting to the next surface overhead.
    floor=mesh[b.KEY+"_stairs"]
    outside=np.vstack([floor,mesh["land_walkways"]])
    rigid=np.vstack([v for k,v in mesh.items() if k.startswith(b.KEY+"_")])
    ceiling=rigid[rigid[:,:,2].max(axis=1)>6.49]
    stats={}
    for name,flight in metadata["stairs"].items():
        left,right,start,end,_=flight[0]
        yy=np.linspace(start+.383,end-.383,67)
        def section(a,z,n):
            return np.stack(np.meshgrid(np.linspace(a,z,n),yy),axis=-1)
        x=section(right+.039,right+.093,3)
        z=profile(outside,x.reshape(-1,2),False).reshape(x.shape[:2])
        if not np.isfinite(z).all():raise ValueError(("Apron",name))
        last=z[:,0]
        rise=[]
        maxerr=0.
        room=10.
        n=len(last)*x.shape[1]
        for j,(a,d,u,v,top) in enumerate(flight):
            x=section(a+.105,d-.07,23).reshape(-1,2)
            n+=len(x)
            bed=profile(floor,x,False).reshape(len(yy),-1)
            err=abs(bed-top)
            if not np.isfinite(bed).all() or err.max()>.00015:
                raise ValueError(("Tread",name,j,err.max()))
            gap=profile(ceiling,x,True)-bed.ravel()
            if gap.min()<1.98:raise ValueError(("Headroom",name,j,gap.min(),x[gap.argmin()]))
            room=min(room,float(gap.min()))
            rise.extend(bed[:,-1]-last)
            last=bed[:,0]
            maxerr=max(maxerr,float(err.max()))
        if min(rise)<.065 or max(rise)>.193:raise ValueError(("Rise",name,min(rise),max(rise)))
        stats[name]=dict(risers=len(flight),samples=n,max_surface_error_mm=round(maxerr*1000.,5),
                         rise_m=np.round([min(rise),max(rise)],6).tolist(),clearance_m=round(room,4))
    return stats


def fork(mesh):
    # Union of the actual north courtyard and alley surfaces, including
    # the old north edging that used to extend straight across the mouth.
    keys=["land_walkways","land_tracks","land_marks",student_paths.KEY+"_walk",
          student_paths.KEY+"_edging",upper.KEY+"_apron"]
    t=np.arange(-28.,-12.,.062)
    samples=np.array([[b.centre(y)+u,y] for u in np.linspace(-1.539,1.539,13) for y in t])
    bed=profile(mesh["land_terrain"],samples,False)
    z=profile(np.vstack([mesh[k] for k in keys]),samples,False)
    height=z-bed
    if not np.isfinite(height).all() or height.min()<.08696 or height.max()>.095:
        raise ValueError(("Lip at n6",height.min(),height.max()))
    if abs(np.diff(z.reshape(13,-1),axis=1)).max()>.012:
        raise ValueError("Level change at the junction")
    return dict(samples=len(z),stand_off_m=np.round([height.min(),height.max()],6).tolist(),
                peak_step_m=round(float(abs(np.diff(z.reshape(13,-1),axis=1)).max()),5))


def visibility(root,scene):
    """Count direct rays from the registered street eye through foreground planting.

    Exclude the destination garden itself. Test the bases, midpoints
    and crowns of the three reference palms against trees and furniture
    in front of the lawn. Keep the north crossing open to through walks.
    """
    import palm
    start=np.array([b.EYE[0],-b.EYE[1],b.EYE[2]])
    aims=np.array([(x,y,z+.524+t*(h-z-.524))
                   for x,y,z,h in palm.PALMS[:3] for t in (0.,.49,1.)])
    delta=aims-start
    hit={}
    count=0
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for part in scene["parts"]:
            if part["group"] not in ("bathShade","lighting","grove","copse","garden","bamboo"):
                continue
            for x,y,z,yaw,scale in part["instances"]:
                if not (-416.<x<-380. and -70.<y<-4.):continue
                if part["group"]=="lighting" and -392.181<x<-389.148 and -22.3<y<=-7.357:
                    raise ValueError(("Lamp in apron",part["name"],x,y))
                k=part["key"]
                c,s=np.cos(yaw),np.sin(yaw)
                v=src[k+"v"].astype(float)@np.array([[c,s,0],[-s,c,0],[0,0,1]])*scale+(x,y,z)
                lo,hi=v.min(axis=0),v.max(axis=0)
                if np.any(hi<np.minimum(start,aims.min(axis=0))) or np.any(lo>np.maximum(start,aims.max(axis=0))):
                    continue
                cloud=v[src[k+"f"]]
                a,u,w=cloud[:,0],cloud[:,1]-cloud[:,0],cloud[:,2]-cloud[:,0]
                base=start-a
                normals=np.cross(base,u)
                below=np.einsum("ij,ij->i",w,normals)
                count+=1
                for idx,r in enumerate(delta):
                    h=np.cross(r,w)
                    denom=np.einsum("ij,ij->i",u,h)
                    inv=np.divide(1.,denom,out=np.zeros_like(denom),where=abs(denom)>1e-11)
                    l=np.einsum("ij,ij->i",base,h)*inv
                    m=np.einsum("ij,j->i",normals,r)*inv
                    t=below*inv
                    meets=(l>=0.)&(m>=0.)&(l+m<=1.)&(t>0.)&(t<1.)
                    if meets.any():hit.setdefault(idx,[]).append((part["name"],x,y))
    if not count or hit:raise ValueError(("Foreground at palms",count,hit))
    return dict(palms=len(aims)//3,clear_rays=len(aims),foreground_instances=count)


def check(root):
    source=root/"scene.json"
    scene=json.loads(source.read_bytes())
    mesh=read(root,scene)
    digest=sha256()
    for k,tri in sorted(mesh.items()):
        digest.update(k.encode())
        digest.update(tri.astype("<f4").tobytes())
    return dict(source_sha256=sha256(source.read_bytes()).hexdigest(),triangles_sha256=digest.hexdigest(),
                visibility=visibility(root,scene),structure=structure(mesh),stairs=steps(mesh,scene["metadata"]["bath"]),fork=fork(mesh))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=check(args.root)
    dump(args.out,result)
    print(result)

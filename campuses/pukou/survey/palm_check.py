"""Check the carriageway, fill and downslope seams on the saved mesh."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
import palm as a
import lixing as l


def planting(d,read,earth,top):
    # Check the saved instance origins (not the nominal design array).
    # Trunk bottoms are buried a little for the flared roots.
    trees=[]
    for q in d["parts"]:
        name=q["name"]
        if not name.startswith(tuple(a.GARDEN+"_"+k for k in ("fan_","clump_","avenue_","highwest"))):
            continue
        for x,y,z,angle,r in q["instances"]:
            if "_fan_" in name:
                j=int(name.rsplit("_",1)[-1])-1
                ox,oy,foot,crown=a.PALMS[j]
                if np.hypot(x-ox,y-oy)>.001 or abs(z-foot)>.449:
                    raise ValueError(("Check palm tie",name,x,y,z,foot,crown))
            trees.append([x,y,z])
    expected=sum(map(len,(a.PALMS,a.SCREEN,a.BUSHES,a.STREET,a.COPSE)))
    if len(trees)!=expected:raise ValueError(("Missing street trees",len(trees),expected))
    xyz=np.array(trees)
    pts=xyz[:,:2]
    gap=np.abs(profile(earth,pts,False)-xyz[:,2])
    paved=profile(top,pts,False)
    if gap.max()>.001 or np.isfinite(paved).any():
        i=int(paved.argmax() if np.isfinite(paved).any() else gap.argmax())
        raise ValueError(("Check stem contact",xyz[i],paved[i],gap[i]))
    x,y=np.meshgrid(np.linspace(-424.09,-421.3,26),np.linspace(18.,48.87,200))
    pts=np.c_[x.ravel(),y.ravel()]
    layer=profile(read(a.GARDEN+"_slope"),pts,False)-profile(earth,pts,False)
    if layer.min()<.098 or layer.max()>2.397:
        raise ValueError(("Check garden fill",layer.min(),layer.max()))
    result=dict(roots=len(trees),error_m=float(gap.max()),bank=len(pts),
                fill_m=[float(layer.min()),float(layer.max())])
    for label,lo,hi in (("pavement",.001,.007),("rubber",-.005,.041),("discs",.0005,.013)):
        # Upward faces, including the recessed ends of the black and
        # yellow speed table. Its bolts stand higher than the rubber.
        tri=read(a.KEY+"_"+label)
        up=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]>1.e-8
        samples=np.r_[tri[up].reshape(-1,3),tri[up].mean(1)]
        dz=samples[:,2]-profile(top,samples[:,:2],False)
        if dz.min()<lo or dz.max()>hi:
            i=int(dz.argmax() if dz.max()>hi else dz.argmin())
            raise ValueError((label,samples[i],dz.min(),dz.max()))
        result[label]=dict(count=len(dz),min_m=float(dz.min()),max_m=float(dz.max()))
    return result


def separation(tri,gap,lower,upper):
    """Lower bound on distance to a box, in metres.

    For a long, oblique branch its coordinate intervals can overlap
    those of a canopy while the branch itself misses. Refine nearby
    triangles along the face normal and cross axes of edge pairs.
    """
    use=gap<.25
    if not use.any():return
    t=tri[use]-(lower+upper)*.5
    half=(upper-lower)*.5
    edges=t-np.roll(t,1,axis=1)
    normal=np.cross(edges[:,0],edges[:,1])
    axes=np.cross(edges[:,:,None,:],np.eye(3)).reshape(len(t),9,3)
    axes=np.concatenate([axes,normal[:,None,:]],axis=1)
    axes/=np.maximum(np.linalg.norm(axes,axis=2,keepdims=True),1.e-10)
    projected=axes@t.transpose(0,2,1)
    d=np.maximum(projected.min(2),-projected.max(2))-np.abs(axes)@half
    gap[use]=np.maximum(gap[use],d.max(1))


def station(d,data,read,earth,top):
    w,b,h=a.UNIT[2:5]
    u,v=np.meshgrid(np.linspace(-1.28,w+.58,79),np.linspace(-.65,b+.63,149))
    pts=np.column_stack(a.station(u.ravel(),v.ravel()))
    pave=read(a.STATION+"_paving")
    shell=read(a.STATION+"_shell")
    ground=profile(earth,pts,False)
    high=profile(pave,pts,False)-ground
    low=ground-profile(pave,pts,True)
    if high.min()<.075 or low.min()<.226 or abs(shell[:,:,2].max()-h)>.001:
        raise ValueError(("Check station slab",high.min(),low.min(),shell[:,:,2].max()))
    # Each triangle must clear the wall, plinth and both awnings by
    # at least one separating coordinate in the station frame. Include
    # projecting caps and windowsills in the enclosing box.
    cases=[("wall",(-.086,-.03,.72),(w+.038,b+.03,h+.008)),
           ("paving",(-1.292,-.661,.608),(w+.594,b+.649,a.CAP+.027))]
    for j,(y,span) in enumerate(a.DOORS):
        cases.append(("awning"+str(j),(-1.242,y-span*.5-.3,5.01),
                      (.023,y+span*.5+.3,5.603)))
    roots=[]
    distances={}
    count=0
    cs,sn=np.cos(a.ANGLE),np.sin(a.ANGLE)
    for part in d["parts"]:
        name=part["name"]
        shrubs=name==a.STATION+"_shrubs"
        if not (shrubs or name.startswith(tuple(a.GARDEN+"_"+k for k in
                                               ("avenue_","clump_","highwest")))):continue
        key=part["key"]
        xyz=data[key+"v"].astype(float)
        faces=data[key+"f"]
        for x,y,z,t,r in part["instances"]:
            if not (-390.<x<-359. and -14.<y<35.):continue
            roots.append((x,y,z))
            xx,yy,g=xyz.T*r
            dx=x-a.UNIT[0]+xx*np.cos(t)-yy*np.sin(t)
            dy=y-a.UNIT[1]+xx*np.sin(t)+yy*np.cos(t)
            tri=np.column_stack((cs*dx+sn*dy,cs*dy-sn*dx,g+z))[faces]
            lower,upper=tri.min(1),tri.max(1)
            for label,corner,opposite in cases:
                # Low foliage can overhang the kerb.
                if shrubs and label=="paving":continue
                gap=np.maximum(lower-opposite,corner-upper).max(axis=1)
                separation(tri,gap,np.asarray(corner),np.asarray(opposite))
                limit=.007 if label=="paving" else .045
                if gap.min()<limit:
                    raise ValueError(("Check vegetation",name,x,y,label,gap.min(),tri[gap.argmin()]))
                distances[label]=min(float(gap.min()),distances.get(label,1.e4))
            count+=len(tri)
    xyz=np.array(roots)
    xy=xyz[:,:2]
    under=np.concatenate((top,pave,read(a.STATION+"_outcrop")))
    if (len(xyz)!=11+len(a.COPSE) or np.isfinite(profile(under,xy,False)).any() or
            np.max(np.abs(profile(earth,xy,False)-xyz[:,2]))>.001):
        raise ValueError(("Check planted strip",xyz))
    return dict(samples=len(high),above_m=[float(high.min()),float(high.max())],
                embed_m=float(low.min()),roots=len(roots),triangles=count,clear_m=distances)


def inspect(model):
    scene=model/"scene.json"
    d=json.loads(scene.read_text())
    parts={p["name"]:p["key"] for p in d["parts"]}
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        def read(*names):
            selected=[]
            for n in names:
                key=parts[n]
                tri=data[key+"v"].astype(float)[data[key+"f"]]
                x,y,_=tri.transpose(2,0,1)
                use=(x.max(1)>-438.)&(x.min(1)<-359.)&(y.max(1)>-24.)&(y.min(1)<139.)
                selected.append(tri[use])
            return np.concatenate(selected)
        earth=read("land_terrain")
        ridge=read(a.KEY+"_ridge")
        cross=read(a.KEY+"_across")
        curb=read("land_marks")
        sky=read("land_tracks","land_walkways","lixing_landings","bagua_apron")
        all_=np.concatenate([sky,ridge,cross])
        import terraces
        planted=earth
        if terraces.GREEN in d["assets"]:
            planted=np.vstack((earth,read(terraces.GREEN+"_ground9",terraces.GREEN+"_ground10")))
        street=planting(d,read,planted,all_)
        house=station(d,data,read,earth,all_)
    def surface(tri):
        # Use every upward-facing triangle, including slivers beside
        # changes of curvature. The vertical retaining faces are ignored.
        n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        t=n[:,2]>1.e-8
        slope=np.linalg.norm(n[t,:2],axis=1)/n[t,2]
        peak=float(slope.max())
        if peak>.158:
            raise ValueError(("grade",peak,tri[t][slope.argmax()]))
        xyz=tri[t].reshape(-1,3)
        dz=xyz[:,2]-profile(earth,xyz[:,:2],False)
        if not (np.isfinite(dz).all() and dz.min()>.008):
            raise ValueError(("buried",xyz[dz.argmin()],dz.min()))
        return dict(triangles=len(slope),grade=peak,above_m=[float(dz.min()),float(dz.max())])
    result={"ridge":surface(ridge),"across":surface(cross)}
    tests={}
    def strip(name,xy,deck,limit):
        pts=xy.reshape(-1,2)
        walk=profile(deck,pts,False)
        grade=profile(earth,pts,False)
        rise=np.abs(np.diff(walk.reshape(xy.shape[:2]),axis=0))
        if not np.isfinite(walk).all():
            raise ValueError(("gap",name,pts[~np.isfinite(walk)][0]))
        edge=profile(curb,pts,False)
        if np.any(edge>walk+.012):
            raise ValueError(("curb",name,pts[(edge-walk).argmax()],(edge-walk).max()))
        if rise.max()>limit or np.any(walk-grade<-.001):
            i,j=np.unravel_index(rise.argmax(),rise.shape)
            raise ValueError(("contact",name,rise.max(),xy[i,j],(walk-grade).min()))
        tests[name]=dict(samples=len(pts),rise_m=float(rise.max()),above_m=float((walk-grade).min()))
    lane=next(k for k in d["lanes"] if k["name"]==a.NAME)
    curve=sh.LineString(lane["points"])
    # An inside corner is shorter and the outside follows an arc.
    # Equal intervals on the centreline would jump across each bend
    # on the offset tracks. Measure arc length on every line instead.
    lines=[curve.offset_curve(d) if d else curve for d in np.linspace(-1.78,1.78,9)]
    if not all(k.geom_type=="LineString" and k.is_simple for k in lines):
        raise ValueError("Disconnected carriageway check")
    count=int(np.ceil(max(k.length for k in lines)/.067))+1
    grid=np.stack([sh.get_coordinates(sh.line_interpolate_point(
            line,np.linspace(.054,line.length-.05,count))) for line in lines],axis=1)
    if np.max(np.linalg.norm(np.diff(grid,axis=0),axis=-1))>.0671:
        raise ValueError("Check station interval")
    strip("trunk",grid,ridge,.018)
    strip("finished",grid,all_,.024)
    def slab(u,v):
        return np.stack(l.world(*np.meshgrid(u,v)),axis=-1)
    strip("east",slab(np.linspace(l.LOW_EAST-.381,35.49,187),
                        np.linspace(-19.275,-16.946,45)).transpose(1,0,2),all_,.023)
    strip("west",slab(np.linspace(l.WEST_END-1.211,l.WEST_END+.763,117),
                        np.linspace(l.WEST_Y+.209,l.Y1-.389,84)).transpose(1,0,2),all_,.016)
    strip("south",slab(np.linspace(l.LOW_X+.064,l.LOW_EAST-.062,211),
                         np.linspace(l.LOW_Y-.48,l.LOW_Y+.391,21)),np.r_[all_,earth],.025)
    return dict(sha256=sha256(scene.read_bytes()).hexdigest(),surfaces=result,checks=tests,street=street,station=house,
                samples=sum(x["samples"] for x in tests.values()))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    report=inspect(args.model)
    dump(args.out,report)
    print("Station",report["station"])
    print("Palm garden",report["street"])
    print("Palm lane",report["samples"],report["surfaces"],report["checks"])

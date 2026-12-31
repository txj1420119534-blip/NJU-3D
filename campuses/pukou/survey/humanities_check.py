"""Independent controls on the assembled Humanities ring in avenue metres."""
from pathlib import Path
import argparse
import json
import sys
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"models")]
import humanities as h


def opening_schedule():
    # (u, v, sill) of all upper windows. Centres of the north/south
    # faces must agree without reflecting the yaw of the whole wing.
    for z in h.TOPS:
        b=z-.5*h.HEIGHT
        for u in h.transverse():
            for x in (h.LENGTH,0.):yield x,u,b
        for u in h.longitudinal():
            for y in (0.,h.SPAN):yield u,y,b
        for i in range(-2,3):
            for x in (h.WEST,h.EAST):yield x,(h.SOUTH+h.NORTH)*.5+i*h.PITCH,b
        for i in range(-5,6):
            for y in (h.SOUTH,h.NORTH):yield (h.WEST+h.EAST)*.5+i*h.PITCH,y,b


def isolated(target):
    from forms import Campus
    from quad_skin import upper
    c=Campus()
    c.group(h.KEY,"文科综合楼 · 上部检视",xy=h.world(39.,22.)[:2])
    upper(c)
    c.group("yard","试底","terrain",xy=(-55,-97))
    c.part("yard","terrace").box(-70,-90,h.GROUND-.086,480,390,.172,"grass")
    c.write(target,{})


def ring(model,scene):
    panels={p["name"].removeprefix(h.KEY+"_"):p for p in scene["parts"] if p["group"]==h.KEY}
    actual=np.asarray([(*h.inverse(x,y),z) for name,p in panels.items()
        if name.startswith("office") for x,y,z,a,s in p["instances"]])
    planned=np.asarray(list(opening_schedule()))
    if actual.shape!=planned.shape or planned.shape!=(252,3):
        raise ValueError(("Window count",actual.shape,planned.shape))
    distance=cdist(actual,planned)
    worst=distance[linear_sum_assignment(distance)].max()
    if worst>.0001:raise ValueError(("Window locations",worst))
    with np.load(model/"meshes.npz",allow_pickle=False) as meshes:
        def vertices(key):
            x,y,z=meshes[panels[key]["key"]+"v"].astype(float).T
            return np.column_stack((*h.inverse(x,y),z))
        title=vertices("lettering")
        south=min(h.transverse())-1.941*.5
        gap=south-title[:,1].max()
        if gap<3.9 or not 0<title[:,1].min()<2.1:
            raise ValueError(("Lettering projected on window",gap))
        if np.ptp(title[:,2])<6.9 or np.ptp(title[:,0])<.061:
            raise ValueError("Thin or missing strokes")
        labels=["endE","endW","wallN","wallS"]
        sides=np.vstack([vertices(key) for key in labels])
        rim=float(sides[:,2].max())
        roof=vertices("deck")
        top=float(roof[:,2].max())
        if abs(rim-h.RIM)>.03 or abs(top-h.APEX)>.03:raise ValueError("Roof height")
        # Does any of the four slabs close the void? Check every triangle
        # in plan, not only the corners. Keep clear of inner wall thickness.
        import shapely as sh
        vp=vertices("floorPlates")
        faces=meshes[panels["floorPlates"]["key"]+"f"]
        core=sh.box(h.WEST+.03,h.SOUTH+.03,h.EAST-.03,h.NORTH-.03)
        if sh.intersects(core,sh.polygons(vp[faces,:2])).any():
            raise ValueError("Slab crossing atrium")
    return dict(parts=len(panels),office_openings=len(actual),centre_error_m=float(worst),
        sign_clear_m=round(float(gap),4),rim_z=round(rim,4),strip_z=round(top,4),
        clear_area_m2=round(float(core.area),3),prototypes=sum(k.startswith("office") for k in panels))


def gate_support(model,scene):
    """Probe three 1.08 m strips without using the camera height function.

    Vertical intersections on the delivered static geometry. The overhead
    and the two finishes are selected relative to a point at waist height.
    Only the entrances are tested, not hidden or unmodelled rooms.
    """
    import shapely as sh
    faces=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        for part in scene["parts"]:
            if part["group"] not in {h.KEY,"land"} or part["instances"]:continue
            k=part["key"]
            x,y,z=data[k+"v"].astype(float).T
            t=np.column_stack((*h.inverse(x,y),z))[data[k+"f"]]
            a=t.min(axis=1)
            b=t.max(axis=1)
            keep=(a[:,2]<2.)&(b[:,2]>h.BASE)&(b[:,0]>37.)&(a[:,0]<86.)&(b[:,1]>-12.)&(a[:,1]<33.)
            if keep.any():faces.append(t[keep])
    triangles=np.concatenate(faces)
    o,u,v=triangles.swapaxes(0,1)
    norms=np.cross(u-o,v-o)
    ids=np.abs(norms[:,2])>1.e-9
    o=o[ids]
    normals=norms[ids]
    index=sh.STRtree(sh.polygons(triangles[ids,:,:2]))

    def trace(x,y,z):
        pts=np.column_stack((x,y))
        i,j=index.query(sh.points(pts),predicate="intersects")
        height=o[j,2]-np.sum(normals[j,:2]*(pts[i]-o[j,:2]),axis=1)/normals[j,2]
        floor=np.full(len(x),-np.inf)
        soffit=np.full(len(x),np.inf)
        low=height<z[i]+1.
        np.maximum.at(floor,i[low],height[low])
        np.minimum.at(soffit,i[~low],height[~low])
        miss=np.abs(floor-z)
        peak=np.argmax(miss)
        clear=soffit-floor
        if miss[peak]>.029 or clear.min()<2.18:
            raise ValueError(("Door",pts[peak],floor[peak],z[peak],pts[clear.argmin()],clear.min()))
        checked=clear[np.isfinite(clear)]
        return dict(n=len(pts),max_floor_error_m=round(float(miss[peak]),5),
                    overhead_m=round(float(checked.min()),5) if len(checked) else None)

    report={}
    for tag,end in (("south",h.DOOR_Y-h.FIRST),("east",h.EAST_FIRST-h.DOOR_X)):
        t=np.arange(-1.681,end,.023)
        # Measure from the projecting lip, 19 mm before the riser face.
        # Avoid the exact tie of a tread and the one above it.
        t=t[np.min(abs(t[:,None]+h.NOSING-np.arange(3)*h.STEP_D),axis=1)>.0001]
        w,along=np.meshgrid(np.linspace(-.54,.54,7),t)
        across=w.ravel()
        s=along.ravel()
        floor=h.YARD+h.STEP_H*np.clip(1+np.floor((s+h.NOSING)/h.STEP_D),0,3)
        if tag=="south":
            report[tag]=trace(h.DOOR_X+across,h.FIRST+s,floor)
        else:
            report[tag]=trace(h.EAST_FIRST-s,h.DOOR_Y+across,floor)
    w,u=np.meshgrid(np.linspace(-.54,.54,7),np.arange(h.DOOR_X,h.RAMP_TOE+1.32,.021))
    x=u.ravel()
    z=h.YARD+(h.SILL-h.YARD)*np.clip((h.RAMP_TOE-x)/h.RAMP_LENGTH,0,1)
    report["ramp"]=trace(x,h.RAMP_Y+w.ravel(),z)
    return report


def check(model):
    scene=json.loads((model/"scene.json").read_text())
    report=dict(ring=ring(model,scene))
    if "land" in scene["assets"]:report["entries"]=gate_support(model,scene)
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--upper",action="store_true",help="Create an isolated test specimen in a new directory")
    args=ap.parse_args()
    if args.upper:isolated(args.model)
    report=check(args.model)
    with args.out.open("x") as f:json.dump(report,f,indent=2,allow_nan=False)
    print(report)

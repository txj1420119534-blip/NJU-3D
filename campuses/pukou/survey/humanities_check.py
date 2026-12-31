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


def check(model):
    scene=json.loads((model/"scene.json").read_text())
    return dict(ring=ring(model,scene))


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

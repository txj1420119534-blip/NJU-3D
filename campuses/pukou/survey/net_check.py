"""Game markings, fence openings, centre sag, course joints and ramp."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from poly_green_check import place
import net_site as q


def inspect(model):
    scene=json.loads((model/"scene.json").read_text())
    parts={p["name"]:p for p in scene["parts"]}
    data=np.load(model/"meshes.npz")
    def solid(name,ink=None):
        record=parts[name]
        k=record["key"]
        pts=data[k+"v"].astype(float)
        idx=data[k+"f"]
        if ink:
            labels=np.array([r["name"] for r in scene["materials"]])
            idx=idx[labels[data[k+"m"]]==ink]
        copies=record["instances"]
        return np.vstack([place(pts,*o)[idx] for o in copies]) if copies else pts[idx]
    def plan(u,v):
        a,b=np.broadcast_arrays(u,v)
        return np.column_stack(q.world(a.flatten(),b.flatten()))
    bed=solid("nets_bed")
    run=solid("nets_ramp")
    top=np.vstack([bed,run,solid("polyRoad_paving"),solid("polyRoad_edges")])
    report=dict(sha256=sha256((model/"meshes.npz").read_bytes()).hexdigest())
    def line_test(label,centres,d,x,y,offset,ink):
        # Sample every 4 cm, including the four intersections of the
        # painted court perimeter. Do not infer a line from its mesh bounds.
        xx=np.linspace(-x,x,1+int(50*x))
        yy=np.linspace(-y,y,1+int(50*y))
        uv=np.vstack([np.vstack([plan(u+xx,d+k*y),plan(u+k*x,d+yy)])
                      for k in (-1,1) for u in centres])
        markings=solid("nets_"+label,ink)
        film=profile(markings,uv,False)
        support=profile(bed,uv,False)
        if not np.isfinite(support).all() or not np.isfinite(film).all():
            raise ValueError(("Break in "+label,uv[~np.isfinite(film)][:5]))
        rise=film-support
        if abs(rise-offset).max()>.0002:raise ValueError("Stripe height "+label)
        report[label]=dict(courts=len(centres),samples=len(uv),max_m=float(rise.max()))
    line_test("doubles",q.TENNIS,q.NET,5.46,11.845,.0066,"nets_stripe")
    line_test("volley",q.PADS,q.VOLLEY,4.475,8.975,.0066,"nets_pink")
    tape=solid("nets_tennis","nets_tape")
    m=[]
    for x in q.TENNIS:
        u=np.linspace(-6.337,6.337,241)
        z=profile(tape,plan(u+x,q.NET),False)-q.LEVEL
        m.append([float(z.min()),float(z.max()),float(abs(z-.914-.156*(u/6.399)**2).max())])
    if not np.isfinite(m).all() or np.max(m,0)[2]>.007:raise ValueError(("Tape",m))
    report["sag_m"]=m
    # Explicitly sample the opening up to 19 cm short of the centres
    # of its two posts. Include all thin diamond strands and gate caps.
    gate=np.mgrid[-.904:.905:.019,-.174:.18:.021].reshape(2,-1)
    xy=np.vstack([plan(x+gate[0],gate[1]) for x in q.GATES])
    frame=np.vstack([solid(k) for k in parts if k.startswith(("nets_mesh","nets_frames","nets_straps"))])
    z=profile(frame,xy,True)-q.LEVEL
    if z.min()<3.94 or not np.isfinite(z).any():raise ValueError("Recheck gate")
    report["gates"]=dict(tests=len(z),lintel_m=float(z.min()),count=len(q.GATES))
    # The east end of this ramp follows the skew west road edge, so the
    # surface is piecewise planar. Check the diagonal in addition to
    # regular horizontal slices. Read both lips just inside the mesh.
    uv=[]
    joints=[]
    for v in np.linspace(q.APR+.087,-.087,127):
        right=q.junction(v)[0]
        uv.extend([(u,v) for u in np.linspace(q.VEAST+.006,right-.006,87)])
        joints.extend([(q.VEAST,v),(right,v)])
    u,v=np.array(joints).T
    a,b=[profile(top,plan(u+d,v),False) for d in (-.0003,.0003)]
    u,v=np.array(uv).T
    surface=profile(run,plan(u,v),False)
    guide=np.array([q.top(*pt) for pt in uv],float)
    gaps=[float(np.max(abs(a-b))),float(np.max(abs(surface-guide)))]
    report["connector"]=dict(crossings=len(a),probes=len(uv),seam_m=gaps[0],guide_m=gaps[1])
    if not np.isfinite(gaps).all() or max(gaps)>.0001:raise ValueError(("Ramp",gaps))
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    opt=ap.parse_args()
    report=inspect(opt.model)
    print(report)
    dump(opt.out,report)

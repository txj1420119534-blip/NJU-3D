"""P35 west grandstand. Read the actual faces and the packaged stair data.

Exercise twelve flights across their width. The browser additionally
checks the six gaps between seats, the four returns and both porches.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
import json

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from banks_check import normal,extrema
from monument_check import profile
from oval_check import footprint
import inlet as q
import press as r


def paving(top,verge,land,track,joints):
    st=footprint(top)
    ve=footprint(verge)
    a,b=r.SOUTH,r.NORTH
    # Survey line of the western pitch, ignoring the projecting podium.
    strip=sh.Polygon([r.xy(0.,a),r.xy(0.,b)]+[(q.east(y),y) for y in q.cuts(a,b)[::-1]])
    # Variable width is measured normal to the centreline. Use a
    # trapezoid per segment plus the round outer corners.
    cells=[]
    ys=q.cuts(q.SOUTH,q.NORTH)
    spine=np.array([(q.centre(y),y) for y in ys])
    widths=np.array([.5*(q.WAY-q.narrow(y))-.002 for y in ys])
    for j,vec in enumerate(np.diff(spine,axis=0)):
        axis=np.array([vec[1],-vec[0]])/np.linalg.norm(vec)
        p,u=spine[j],spine[j+1]
        m,n=widths[j]*axis,widths[j+1]*axis
        cells.append(sh.Polygon([p-m,p+m,u+n,u-n]))
        if j:cells.append(sh.Point(p).buffer(widths[j],quad_segs=48))
    lane=sh.union_all(cells)
    crop=sh.box(-370.,q.SOUTH+.032,-335.,q.NORTH-.032)
    uncovered=lane.intersection(crop).difference(ve).area
    double=normal(top)[:,2].sum()*.5-st.area
    overlap=ve.intersection(st).area
    opening=strip.difference(st).area
    apron=footprint(track)
    pad=st.intersection(apron)
    podium=(r.LAND*2)*(-r.OUT)
    if (not st.is_valid or len(sh.get_parts(st))!=1 or double>.001 or opening>.003 or
            overlap>.002 or uncovered>1.e-6 or abs(pad.area-podium)>.004 or
            strip.difference(st.buffer(.0001)).area>1.e-7):
        raise ValueError(("West stand",double,opening,overlap,uncovered,pad.area))
    patch=st.buffer(-.001).difference(footprint(land))
    grade=extrema(top,land)
    join=extrema(top,track)
    if patch.area>1.e-6 or grade["min_m"]<.06 or abs(join["min_m"]-.012)>.0001:
        raise ValueError(("Toe or ground",patch.area,grade,join))
    seams=joints
    # At a joint, the last fraction of a millimetre of a surface can
    # round into a vertical step. Check interiors only for the nosings.
    pts=seams.mean(1)
    dz=pts[:,2]-profile(top,pts[:,:2],False)
    if not np.isfinite(dz).all() or dz.min()<.0015 or dz.max()>.082:
        raise ValueError(("Nosing",dz.min(),dz.max(),pts[dz.argmax()]))
    return dict(area_m2=st.area,overlap_m2=overlap,dup_m2=float(double),
                missing_m2=opening,uncovered_m2=uncovered,podium_m2=pad.area,
                joints=len(dz),ground=grade,join=join)


def sections(t,guide):
    rows=[]
    def cut(name,pts,reference):
        pts=np.array(pts)
        height=profile(t,pts.reshape(-1,2),False).reshape(pts.shape[:2])
        diff=np.abs(height-reference)
        change=np.diff(height,axis=1)
        if not np.isfinite(height).all() or diff.max()>.0002 or change.min()<=0.:
            raise ValueError((name,"Profile",diff.max(),height[0]))
        if name[0]!="S" and change.max()>.215:
            raise ValueError((name,"Riser",change.max()))
        rows.append(dict(key=name,n=height.size,steps=height.shape[1]-1,
                         rise_m=[float(change.min()),float(change.max())],error_m=float(diff.max())))
    def transverse(label,y,w,start,run,steps):
        # Samples on either side of the centre of each tread.
        yy=np.linspace(y-w/2+.013,y+w/2-.013,23)
        dx=np.arange(-1,steps)
        for i,delta in enumerate((.018,run/2,run-.018)):
            dd=start+dx*run+delta
            cut(label+"."+str(i),[[r.xy(d,z) for d in dd] for z in yy],
                np.array([np.linspace(r.DECK,q.top(z),steps+1) for z in yy]))
    for j,y in enumerate(r.CROSS):
        transverse("A"+str(j),y,r.WID,r.VERGE,r.RUN/3,12)
    for lo,hi,side,aisles in r.limits():
        for y in [m+2.04 for m in aisles]+[aisles[0]-3.07]:
            transverse("S"+str(y),y,1.86,r.VERGE,r.RUN,4)
        y0=lo if side==1 else hi
        transverse("P"+str(side),r.Y-side*r.POST,r.WING,r.WALL,r.PITCH,12)
        for key,end,lip in (("T",y0+side*r.OUTSIDE,r.END_LIP),
                            ("R",r.Y-side*(r.LAND+r.RUNG*r.TREAD),r.SET)):
            for j,tread in enumerate((.014,r.TREAD*.5,r.TREAD-.014)):
                yy=end+side*(np.arange(-1,11)*r.TREAD+tread)
                cut(key+str(side)+"."+str(j),
                    [[r.xy(d,y) for y in yy] for d in np.linspace(.012,lip-.012,23)],
                    np.linspace(r.LOWEST,r.DECK,12))
        landing=np.array([r.xy(d,y0+side*(r.OUTSIDE+r.RUNG*r.TREAD+t))
                          for d in np.linspace(.01,r.END_LIP-.01,33)
                          for t in np.linspace(.01,r.LANDING-.01,33)])
        h=profile(t,landing,False)
        if not np.isfinite(h).all() or abs(h-r.DECK).max()>.0002:
            raise ValueError(("No full landing",y0,landing[abs(h-r.DECK).argmax()]))
    # Check the run-time interpolants against the model on a grid
    # inside every strip. This includes the transitions behind the roof.
    grid=[]
    for a,b,d,u,v,z,h in guide["cells"]:
        for k in np.linspace(.01,.99,max(4,round((b-a)/.09))):
            y=a+(b-a)*k
            w=u+(v-u)*k-d
            for s in np.linspace(.008,.992,11):
                grid.append(r.xy(d+w*s,y,z+(h-z)*k))
    p=np.array(grid)
    delta=np.abs(profile(t,p[:,:2],False)-p[:,2])
    if not np.isfinite(delta).all() or delta.max()>.0002:
        raise ValueError(("Web surface",delta.max(),p[delta.argmax()]))
    return dict(rows=rows,count=sum(z["n"] for z in rows),landings=2*len(landing),web_points=len(p),
                max_m=float(delta.max()),highest_m=max(a["rise_m"][1] for a in rows if a["key"][0]!="S"))


def check(root):
    scene=json.loads((root/"scene.json").read_text())
    parts={a["name"]:a["key"] for a in scene["parts"]}
    colors=[m["name"] for m in scene["materials"]]
    guide=scene["metadata"]["banks"]["press"]
    with np.load(root/"meshes.npz",allow_pickle=False) as data:
        def above(name,*materials):
            k=parts[name]
            t=data[k+"v"].astype(float)[data[k+"f"]]
            if materials:t=t[np.isin(data[k+"m"],[colors.index(mat) for mat in materials])]
            x,y,_=t.transpose(2,0,1)
            t=t[(x.min(1)<-343.)&(x.max(1)>-366.)&(y.min(1)<289.)&(y.max(1)>126.)]
            return t[normal(t)[:,2]>1.e-8]
        t=above("press_levels")
        plan=paving(t,above("westwalk_lane","concrete"),above("land_terrain"),
                    above("track_arena","runoff"),above("press_joints","iron","paint","aggregate","pale"))
        tested=sections(t,guide)
        return dict(arrays=sha256((root/"meshes.npz").read_bytes()).hexdigest(),
                    plan=plan,sections=tested)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("model",type=Path)
    cli.add_argument("report",type=Path)
    args=cli.parse_args()
    result=check(args.model)
    dump(args.report,result)
    print(result["plan"],{k:v for k,v in result["sections"].items() if k!="rows"})

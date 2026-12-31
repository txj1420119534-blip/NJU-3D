"""Measure the six rear flights on the exported triangle soup.

All tests refer to modelled surfaces. They do not establish emergency
egress, accessibility or the number of steps in the present buildings.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from dining_check import frame,grid
from monument_check import solid,profile
from poly_green_check import place
import dining as d
import rear as g
import rear_lane as a


def match(actual,want,label,limit=.00045):
    delta=np.abs(actual-want)
    if not np.isfinite(delta).all() or delta.max()>limit:
        j=np.argmax(np.where(np.isfinite(delta),delta,np.inf))
        raise ValueError((label,j,np.ravel(actual)[j],np.broadcast_to(want,actual.shape).ravel()[j]))
    return round(float(delta.max()),7)


def steps(i,parts,road,plate,ground):
    x,y,h=g.face(i)
    n,rise,landing=g.flight(i)
    foot=g.GRADE[i]
    stone=parts["rear_steps"]
    base=grid(np.linspace(x+.19,x+g.DEPTH-.055,21),np.linspace(y-1.395,y+1.395,25))
    footing=match(profile(stone,base,True),-.218,f"{i} footing")
    surface=np.vstack((stone,plate))
    # Every nosing, including the edge against the foot plate.
    delta=np.linspace(-.5*g.CLEAR+.033,.5*g.CLEAR-.033,51)
    xy=grid(np.ravel([(x+landing+j*g.GO-.018,x+landing+j*g.GO+.018)
                      for j in range(n)]),y+delta)
    want=np.tile([g.FL-rise*(j+k) for j in range(n) for k in (0,1)],len(delta))
    expected=want.copy()
    expected[want<foot+.01]=foot+.004
    error=match(profile(surface,xy,False),expected,f"{i} steps")
    # Cap at the two bends and a set of points in between. Check the
    # underside of the entrance slab from the actual upper landing.
    rail=grid(np.linspace(x+.035,x+g.DEPTH-.012,97),[y+u*.5*(g.CLEAR+g.CAP) for u in (-1,1)])
    top=np.interp(rail[:,0]-x,(landing,g.DEPTH),(g.FL+g.HIGH,foot+g.LOW))
    cap=match(profile(stone,rail,False),top,f"{i} caps")
    approach=grid(np.linspace(x+.227,x+g.BROW-.061,61),y+np.linspace(-.678,.678,41))
    floor=profile(stone,approach,False)
    wall=parts["rear_enclosure"]
    under=profile(wall[wall[:,:,2].min(1)>g.FL+.129],approach,True)
    clear=under-floor
    if not np.isfinite(clear).all() or clear.min()<2.59:
        raise ValueError((i,clear.min(),clear.max()))
    # Roof points used in the image comparison must actually be present.
    corners=np.array([[x,y+sign*g.size(i)[1],h+2.47] for sign in (-1,1)])
    roof=parts["rear_roof"].reshape(-1,3)
    gap=match(np.linalg.norm(corners[:,None]-roof,axis=-1).min(1),0.,f"{i} roof")
    # Check support at the toe plate and the connection to the street.
    path=grid(np.linspace(x+g.DEPTH+.013,a.east(y)-.087,92),y+delta)
    street=profile(road,path,False)
    bases=profile(ground,path,False)
    pave=profile(plate,path,False)
    exposed=np.maximum(pave,street)
    if not np.isfinite(exposed).all() or np.min(exposed-bases)<.025:
        raise ValueError((i,"buried or missing approach",np.min(exposed-bases)))
    transition=match(exposed,foot,f"{i} to lane",.022)
    return dict(count=n,rise_m=round(rise,6),landing_m=round(landing,6),
                edges_sampled=len(xy),edges_deviation_m=error,cap_samples=len(rail),
                cap_deviation_m=cap,clear_m=round(float(clear.min()),5),
                head_samples=len(under),crown_corner_error_m=gap,
                foot_samples=len(path),max_foot_difference_m=transition,
                base_samples=len(base),footing_error_m=footing)


def pit(part,ground,road):
    x,y,n=a.WELL_X,a.WELL_START,a.WELL_COUNT
    ground19=g.GRADE[19]
    # Between cheeks, cut into the hill. Absence of points on the
    # old terrain or the roadway is essential even below the soffit.
    clear=grid(np.linspace(x+.073,x+a.WELL_W-.077,39),
               np.linspace(y+.016,a.WELL_END-.117,133))
    for skin in (ground,road):
        found=np.isfinite(profile(skin,clear,False))
        if found.any():raise ValueError(("Covered descent",clear[found][0]))
    going=a.WELL_L/n
    section=grid(np.linspace(x+.081,x+a.WELL_W-.071,37),
                 [y+going*(j+1)+side for j in range(n) for side in (-.024,.025)])
    # The overhead soffit is not a tread.
    height=profile(part[part[:,:,2].max(1)<ground19+.58],section,False)
    expected=np.repeat([ground19-k*a.WELL_D/n+(.011 if k<n else 0.)
                        for j in range(n) for k in (j,j+1)],37)
    error=match(height,expected,"Lower treads")
    throat=grid(np.linspace(x+.093,x+a.WELL_W-.094,35),
                np.linspace(a.WELL_Y+.046,a.WELL_END-.133,62))
    light=profile(part[part[:,:,2].min(1)>ground19+.128],throat,True)
    space=light-(ground19-a.WELL_D)
    if np.min(space)<2. or not np.isfinite(space).all():raise ValueError("Blocked recess")
    return dict(terrain_probes=len(clear),edges_sampled=len(section),deviation_m=error,
                clearance_m=round(float(space.min()),5),closed=True)



def lane(road,ground):
    line=sh.LineString(a.AXIS+list(reversed(a.CAP[1:-1])))
    xy=np.vstack([sh.get_coordinates(sh.segmentize(line.offset_curve(t),.112))
                  for t in np.linspace(-1.886,1.886,17)])
    bases=profile(ground,xy,False)
    street=profile(road,xy,False)
    offset=street-bases
    if not np.isfinite(offset).all() or offset.min()<.071 or offset.max()>.117:
        fail=(~np.isfinite(offset))|(offset<.071)|(offset>.117)
        raise ValueError(("Route support",xy[fail][0],offset[fail][0],sum(fail)))
    return dict(samples=len(offset),min_m=round(float(offset.min()),6),
                max_m=round(float(offset.max()),6))


def junction(road,ground):
    # Probe the southern merge from across Kongzi Road, not just from
    # the recorded beginning of the forward walk on the road axis.
    x=np.linspace(a.SPINE[0][0]-2.,a.SPINE[0][0]+2.,21)
    y=np.linspace(-177.49,-161.51,341)
    xy=grid(x,y)
    z=profile(road,xy,False)
    height=profile(ground,xy,False)
    if not np.isfinite(z-height).all() or np.min(z-height)<.074:
        raise ValueError("Missing bank road")
    section=z.reshape(len(y),-1)
    # Window of about half a metre excludes the grain of the concrete.
    slope=np.abs((section[11:]-section[:-11])/(y[11]-y[0]))
    if slope.max()>.049:raise ValueError(("South approach",slope.max()))
    return dict(samples=len(z),lowest_m=round(float(z.min()),5),
                highest_m=round(float(z.max()),5),span_m=round(float(y[11]-y[0]),6),
                max_slope=round(float(slope.max()),6))


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    if scene.get("metadata",{}).get("rear_lane")!=json.loads(json.dumps(a.META)):
        raise ValueError("Rear stairs missing from navigation data")
    status=dict(scene_sha256=sha256(path.read_bytes()).hexdigest())
    home={i:{} for i in g.STAIRS}
    deck={}
    closed={}
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        for p in scene["parts"]:
            label=p["name"]
            owner,_,part=label.partition("_")
            skin=owner=="land" and part in ("terrain","tracks","walkways")
            if not skin and not (owner in ("home"+str(i) for i in home)
                                 and part.startswith(("rear_","lower_stair","blue_pair","landing_sash","stair_"))):
                continue
            k=p["key"]
            v,f=data[k+"v"].astype(float),data[k+"f"]
            if skin:
                t=frame(v)[f]
                left=t[:,:,:2].min(1)
                right=t[:,:,:2].max(1)
                deck[part]=t[(left[:,0]<81.)&(right[:,0]>-28.)&
                             (left[:,1]<179.)&(right[:,1]>-178.)]
                continue
            closed[label]=solid(label,v-v.mean(0),f)
            i=int(owner[4:])
            home[i][part]=(np.vstack([frame(place(v,*o))[f] for o in p["instances"]])
                           if p["instances"] else frame(v)[f])
    road,soil=deck["tracks"],deck["terrain"]
    status["closed_parts"]=len(closed)
    status["flights"]={i:steps(i,p,road,deck["walkways"],soil) for i,p in home.items()}
    status["recess"]=pit(home[19]["lower_stair"],soil,road)
    status["lane"]=lane(road,soil)
    status["junction"]=junction(road,soil)
    return status


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("output",type=Path)
    opt=parser.parse_args()
    report=check(opt.model)
    with opt.output.open("x") as doc:json.dump(report,doc,indent=2)
    print("Checked rear stairs",sum(e["count"] for e in report["flights"].values()),
          report["lane"],report["recess"])

"""Check the western hill paths on the actual assembled mesh.

Use the Hall 15 street frame throughout. Heights below are model clearances.
No inferences about legal grades or universal access follow from this test.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from dining_check import frame
from monument_check import solid,profile
import dining as d
import trail as g


def span(values,name,minimum,maximum):
    if not np.isfinite(values).all():raise ValueError(name+" incomplete coverage")
    a,b=values.min(),values.max()
    if a<minimum or b>maximum:raise ValueError((name,a,b))
    return [round(float(v),6) for v in (a,b)]


def flights(key,parts):
    rows=g.stairs(key)
    n=len(rows)-2
    actual=parts[key+"_steps"]
    # Each step has one independent bedding solid. Only the southern
    # flight adds two sloped margins, adjacent in the same mesh.
    stride=3 if key=="South" else 1
    groups=actual.reshape(n,stride,12,3,3)
    z=groups[:,0,:2,:,2].max(axis=(1,2))+.008
    level=rows[1:-1,2]
    if np.max(np.abs(z-level))>.00004:raise ValueError(key+" nose levels")
    centre=groups[:,0,:2,:,:2].mean(axis=(1,2))
    rise=np.diff(np.r_[rows[0,2],z])
    bed=np.concatenate((actual,parts[key+"_risers"]))
    # 115 points on every tread. Leave its arris to the continuous
    # contact test, which travels through it from both sides.
    points=[]
    for a,b in zip(rows[1:-1],rows[2:]):
        p=a+(b-a)*np.linspace(.07,.91,5)[:,None]
        w=p[:,None,:2]+p[:,None,3:]*np.linspace(-.91,.91,23)[None,:,None]
        points.extend(w.reshape(-1,2))
    xy=np.asarray(points)
    surface=profile(bed,xy,False)
    coarse=profile(parts["terrain"],xy,False)
    fine=profile(parts["soil"],xy,False)
    step=surface-np.repeat(level,115)
    return dict(count=n,checks=len(xy),width_m=round(float(2*np.linalg.norm(rows[0,3:])),6),
                pitch_m=span(np.linalg.norm(np.diff(centre,axis=0),axis=1),key+" pitch",.44,.612),
                rise_m=span(rise,key+" rise",.13,.2),
                total_rise_m=round(float(rise.sum()),6),
                finish_m=span(step,key+" tread",-.0081,.002),
                dem_below_m=span(surface-coarse,key+" base",.001,2.25),
                earth_below_m=span(surface-np.maximum(fine,coarse),key+" fill",.001,.348))


def paving(key,rows,parts):
    # Avoid the joint itself. Probe actual bedding, finish, edge and
    # underlying DEM, at three stations in each interval.
    xy=[]
    height=[]
    for a,b in zip(rows,rows[1:]):
        p=a+(b-a)*np.asarray([.19,.51,.83])[:,None]
        w=p[:,None,:2]+p[:,None,3:]*np.linspace(-.958,.958,13)[None,:,None]
        xy.extend(w.reshape(-1,2))
        height.extend(np.repeat(p[:,2],13))
    xy=np.asarray(xy)
    mesh=np.vstack((parts[key+"_bed"],parts[key+"_paving"]))
    surface=profile(mesh,xy,False)
    coarse=profile(parts["terrain"],xy,False)
    fine=profile(parts["soil"],xy,False)
    depth=surface-coarse
    error=surface-height
    return dict(checks=len(xy),length_m=round(float(np.linalg.norm(
        np.diff(rows[:,:2],axis=0),axis=1).sum()),5),
        dem_below_m=span(depth,key+" grade",.001,.93),
        earth_below_m=span(surface-np.maximum(coarse,fine),key+" soil",.001,.678),
        finish_m=span(error,key+" surface",-.023,.022))


def connection(name,x0,x1,y,parts):
    # The model joins, from roadway to paving, must have no kerb across
    # the walked width. A total of 1.10 m is tested along each join.
    deck=np.vstack((parts["tracks"],parts["walkways"],parts["flagstones"],
                    parts[name+"_paving"],parts[name+"_bed"]))
    x=np.linspace(x0,x1,144)
    xy=np.stack(np.meshgrid(x,y+np.linspace(-.55,.55,15)),axis=-1)
    z=profile(deck,xy.reshape(-1,2),False).reshape(xy.shape[:2])
    ground=np.vstack((parts["terrain"],parts["soil"]))
    grade=profile(ground,xy.reshape(-1,2),False).reshape(z.shape)
    return dict(checks=z.size,earth_below_m=span(z-grade,name+" link",.001,.424),
                change_m=span(np.abs(np.diff(z,axis=1)),name+" kerb",0.,.099))


def mouth(row,parts):
    # Follow the full splayed leading edge of the north stair apron.
    # Even the two outer corners must meet the curved drive.
    shift=np.linspace(-.064,.018,9)
    xy=row[:2]+np.linspace(-1.,1.,83)[:,None]*row[3:]
    drives=np.vstack([xy+(x,0.) for x in shift])
    road=profile(parts["tracks"],drives,False)
    return dict(samples=len(road),height_m=span(road-row[2],"north edge",-.048,.048))


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    report=dict(scene_sha256=sha256(path.read_bytes()).hexdigest())
    survey=scene["metadata"]["hill_paths"]
    rows=g.profiles()
    for end,run in (("Crest","North"),("Exit","South"),("Bend","Bend")):
        points=np.array(survey["banks"][run])
        rows[end][:,2]=points[-len(rows[end]):,2]
    if survey!=json.loads(json.dumps(g.guide(rows))):
        raise ValueError("Unexpected profile data")
    closed={}
    deck={}
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        for p in scene["parts"]:
            name=p["name"]
            owner,_,part=name.partition("_")
            site=owner=="land" and part in ("terrain","tracks","walkways","flagstones")
            if not site and owner!=g.KEY:continue
            key=p["key"]
            v=frame(data[key+"v"])
            f=data[key+"f"]
            if site:
                x,y=v[:,:2].T
                mask=(x>47.)&(x<148.)&(y>-89.)&(y<187.)
                f=f[mask[f].any(1)]
            elif part not in ("Bend_paving","Fork_paving","soil"):
                closed[part]=solid(name,v-v.mean(0),f)
            deck[part]=v[f]
    report["solids"]=closed
    report["apron"]=mouth(rows["Flare"][0],deck)
    report["flights"]={k:flights(k,deck) for k in g.FLIGHTS}
    report["paving"]={k:paving(k,v,deck) for k,v in rows.items()}
    report["links"]={k:connection(k,*p,deck) for k,p in (
        ("Flag",(63.849,67.211,-63.763)),("Fork",(64.746,66.782,-56.154)),
        ("Exit",(122.48,126.182,-61.385)),("Bend",(121.694,126.983,57.065)),
        ("Flare",(66.421,69.42,165.22)),("Crest",(87.968,90.732,163.714)))}
    stop=deck["stops"].reshape(2,-1,3)
    radius=np.linalg.norm(stop[:,:,:2]-np.asarray(g.STOPS)[:,None],axis=2).max(axis=1)
    centre=np.linalg.norm(np.subtract(*g.STOPS))
    clear=centre-radius.sum()
    if not 1.2<clear<1.24:raise ValueError("Stone stops")
    report["stop_gap_m"]=round(float(clear),5)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("output",type=Path)
    opt=parser.parse_args()
    status=check(opt.model)
    with opt.output.open("x") as doc:json.dump(status,doc,indent=2)
    print("Hill paths",len(status["solids"]),"closed parts",
          sum(p["count"] for p in status["flights"].values()),"steps",
          sum(p["checks"] for k in ("flights","paving","links") for p in status[k].values()),"points")

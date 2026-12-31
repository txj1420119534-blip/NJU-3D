"""Check the editable geometry, independently from the walking profiles.

Use transformed triangles at their original precision. Sampling 43 mm
either side clears the small projecting nosings and measures each step.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import crown as g
from plaza_check import sample
from yu_check import sameplane


def grid(a,b):
    return np.stack(np.meshgrid(a,b),axis=-1).reshape(-1,2)


def check(model):
    scene=json.loads((model/"scene.json").read_text())
    if scene["metadata"].get("hall_walk")!=json.loads(json.dumps(g.metadata())):
        raise ValueError("Outdated science hall profiles")
    tri={}
    mats={}
    with np.load(model/"meshes.npz",allow_pickle=False) as meshes:
        for record in scene["parts"]:
            if record["group"]!="hall":continue
            key=record["name"].removeprefix("hall_")
            if record["instances"]:raise ValueError("Unexpected transform on "+key)
            k=record["key"]
            tri[key]=meshes[k+"v"].astype(float)[meshes[k+"f"]]
            mats[key]=meshes[k+"m"]
    n,alarms=sameplane(tri,mats)
    if alarms:raise ValueError(("Finish overlaps",len(alarms),alarms[:4]))
    report=dict(parts=len(tri),faces=sum(len(t) for t in tri.values()),plane_faces=n)
    report["steps"]={}
    report["approaches"]={}

    def flight(name,mesh,axis,wall,toe,d,w,count,run,base,level):
        cross=wall+np.linspace(-.5*w+.149,.5*w-.149,49)
        xy=[]
        z=[]
        for k in range(count):
            for direction in (-1,1):
                line=toe+d*(run*k+direction*.043)
                xy.extend((u,line) if axis else (line,u) for u in cross)
                z.extend([base+(level-base)*(k+(direction==1))/count]*len(cross))
        height=sample(mesh,np.array(xy),np.array(z),name,.001)
        report["steps"][name]=dict(count=count,rise=(level-base)/count,going=run,
                       probes=len(z),max_abs_m=round(float(np.max(abs(height-z))),7))

    for d,x,door in g.BAYS:
        side="east" if d>0 else "west"
        a=tri[side+"_gallery"]
        b=tri[side+"_stairs"]
        road=tri[side+"_path"]
        steps=np.concatenate([a,b,road])
        flight(side+"Up",steps,1,x+d*g.ABSCISSA,g.FIRST_UP,1,
               g.OPEN,g.N,g.RUN,0.,g.PEDESTAL)
        flight(side+"Return",steps,1,x+d*g.ABSCISSA,g.SECOND_UP,-1,
               g.OPEN,g.N,g.RUN,0.,g.PEDESTAL)
        for k,y in enumerate(g.DOORS):
            flight(f"{side}Short{k}",steps,0,y,x+g.INNER*d,-d,
                   g.WIDTH,g.NARROW,g.SIDE_RUN,g.LOWER,0.)
        flight(side+"North",tri["service_steps"],1,door,g.BACK+g.FIRST_EXIT*g.EXIT_RUN,
               -1,g.SPAN,g.FIRST_EXIT,g.EXIT_RUN,g.EXIT_LEVEL,0.)
        # Test the full path width except the two separate curbs.
        sections=g.track(d)
        xy,z=[],[]
        for u,v in zip(sections,sections[1:]):
            t=np.linspace(0,1,int((v[1]-u[1])*20)+2)[1:-1]
            for f in t:
                center=x+d*(u[0]+(v[0]-u[0])*f)
                xy.extend((center+s,u[1]+(v[1]-u[1])*f) for s in np.linspace(-1.51,1.51,25))
                z.extend([u[2]+(v[2]-u[2])*f]*25)
        actual=sample(road,np.array(xy),np.array(z),side+".outer",.001)
        report["approaches"][side]=dict(probes=len(z),
                        max_abs_m=round(float(np.max(abs(actual-z))),7))

    for i,(l,r,b,t,z) in enumerate((g.LOW,g.HIGH)):
        xy=grid((l+.111,r-.111),np.linspace(b+.024,t-.024,233))
        actual=sample(tri["upper_roofs"],xy,z,"two roof levels",.001)
        report["low" if i==0 else "high"]=dict(probes=len(xy),
                         max_abs_m=round(float(np.max(abs(actual-z))),7))
    # Check two tilted plates per tooth, between vertical trim faces.
    dx=np.linspace(.212,g.PITCH-.27,29)
    x=[g.FIRST+i*g.PITCH+u for i in range(12) for u in dx]
    y=np.linspace(g.SOUTH_END+.035,g.NORTH_END-.035,58)
    xy=grid(x,y)
    z=g.PEAK+(g.EAVE-g.PEAK)*(dx-.054)/(g.PITCH-.108)
    h=np.tile(z,12*len(y))
    actual=sample(tri["rooflights"],xy,h,"twenty-four plates",.001)
    report["rooflights"]=dict(probes=len(h),max_abs_m=round(float(np.max(abs(actual-h))),7))
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("model",type=Path)
    p.add_argument("out",type=Path)
    o=p.parse_args()
    info=check(o.model)
    with o.out.open("x") as stream:json.dump(info,stream,indent=2)
    print(info["faces"],"hall triangles,",sum(x["count"] for x in info["steps"].values()),"steps")

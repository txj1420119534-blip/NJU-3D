"""West-side planting and fittings, approximate locations from panorama rays.

No source photographs are required. The camera, imprecise reading of the
base of each object and the grade model all affect position and scale.
An image-space ray can be nearly horizontal. Its first terrain hit may be
on another bank. These are candidate positions to review, not a tree survey.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from dining_check import frame
from platform_fit import camera_matrix,basis
import rear as g

LOOK={"f":"front","l":"left","b":"back","r":"right"}


def scale(station,face):
    if station=="2-11":return 486.5 if face=="b" else 448.
    return 461.


# Horizontal / vertical centre of the base, reference grade for comparison,
# optional vertical pixel at the head (on some trees, the lime wash line).
DATA={
    ("2-11","f"):{
        "lamp":(351,499,.584,399),"yellow":(274,544,.382,511),
        "culmRight":(275,495,.361),"culmFront":(194,524,.344),
        "tree":(490,458,1.47),"shrub":(866,647,.297),
        "shrub2":(777,579,.317),"shrub3":(760,549,.304),
        "shrub4":(610,503,.359),"shrub5":(694,523,.356)},
    ("2-11","r"):{
        "treeLime":(609,535,.286,461),"lamp":(641,519,.299,355),
        "shrub1":(618,582,.29),"shrub2":(486,581,.29),
        "shrub3":(326,578,.29),"shrub4":(185,576,.29)},
    ("2-11","l"):{
        "post":(200,525,.278,301),"lamp":(257,500,.296,343),
        "tree1":(346,478,.284),"tree2":(371,470,.271),
        "hatch":(183,585,.322),"cabinet":(582,475,.311,428),
        "culm":(815,548,.319)},
    ("2-11","b"):{
        "bin":(753,682,.306,544),"yellow":(897,698,.306,585),
        "red":(645,670,.306,552),"hydrant":(587,536,.32,511),
        "treeWest":(338,546,.293),"treeEast":(622,543,.293),
        "bush":(84,692,.301)},
    ("2-12","f"):{
        "post":(315,580,.318,263),"cabinet":(515,546,.357,491),
        "thicket":(665,531,.384),"curtain":(83,516,.361),
        "small":(329,495,.667,465)},
    ("2-12","l"):{
        "nearTree":(722,522,.307),"lamp":(692,530,.311,344),"farTree":(615,495,.313)},
    ("2-12","r"):{
        "tree":(541,526,.315),"lamp":(85,565,.338,348),
        "seam":(340,568,.33),"seam2":(459,552,.33)},
    ("3-10","f"):{
        "post":(301,593,.829,208),"box":(153,543,.892,478),
        "tree":(665,570,.852),"sign":(336,451,1.457,402),
        "lamp":(407,401,3.033,322),"young":(908,563,.857),
        **{f"curb{i}":(x,y,.86) for i,(x,y) in enumerate(((17,538),(115,539),
            (238,540),(315,541),(407,536),(533,536),(588,538),(710,536),(890,540)))}},
    ("3-10","l"):{
        "mirror":(531,573,.818,346),"tree":(621,549,.828),
        "tree2":(780,535,.861),"plum1":(88,492,.839),
        "plum2":(143,498,.836),"plum3":(500,483,.84)},
    ("3-10","b"):{
        "tree":(289,647,.832),"tree2":(417,485,.829),
        "post":(548,486,.881,385)}}


def hitdeck(q,obs,side,data):
    k=scale(obs,side)
    pose=g.EYE[obs]
    e,r,f,u=basis(pose,LOOK[side])
    cam=camera_matrix(pose,LOOK[side],(k,k,k))
    reach=q[np.all((q.min(1)-e<np.array([60,60,13])) & (q.max(1)-e>np.array([-60,-60,-8])),axis=1)]
    A,B,C=reach.transpose(1,0,2)
    h=B-A;j=C-A
    o=e-A
    m=np.cross(o,h)
    for key,(x,y,z,*tail) in data.items():
        ray=f+r*((x-k)/k)+u*((k-y)/k)
        tmp=np.cross(ray,j)
        det=(h*tmp).sum(axis=1)
        good=abs(det)>1.e-9
        det=np.where(good,det,1.)
        a=(o*tmp).sum(axis=1)/det
        b=(m*ray).sum(axis=1)/det
        t=(j*m).sum(axis=1)/det
        use=np.flatnonzero(good & (a>=0)&(b>=0)&(a+b<=1)&(t>1.)&(t<58.))
        if not len(use):
            yield key,None
            continue
        dist=t[use].min()
        xyz=e+dist*ray
        if tail:
            y0=tail[0]
            proj=cam[1]-cam[2]*y0
            height=-(proj@[*xyz,1.])/proj[2]
            xyz=np.r_[xyz,height]
        yield key,np.round(xyz,3).tolist()


def read(model):
    scene=json.loads((model/"scene.json").read_text())
    cells=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as v:
        for name in ("land_terrain","hillPaths_soil"):
            key=next(p["key"] for p in scene["parts"] if p["name"]==name)
            points=frame(v[key+"v"])
            faces=v[key+"f"]
            u,w=points[:,:2].T
            use=(u>23.)&(u<144.)&(w>-121.)&(w<237.)
            cells.append(points[faces[use[faces].any(axis=1)]])
    return np.vstack(cells)


def compare(q,obs,face,data):
    origin=g.EYE[obs]
    eye,across,at,up=basis(origin,LOOK[face])
    k=scale(obs,face)
    rows=dict(hitdeck(q,obs,face,data))
    report={}
    for name,(u,v,z,*_) in data.items():
        delta=at+across*((u-k)/k)+up*((k-v)/k)
        t=(z-eye[2])/delta[2]
        reference=eye+delta*t
        keep=t>0 and t<58
        report[name]=dict(plane=reference.round(3).tolist() if keep else None,
                          terrain=rows[name])
    return report


def lettering():
    """Subtract a common image translation from the four high corners.
    These fits don't change the 3-10 camera used for the scene comparison.
    """
    import dining as d,clinic as c
    from platform_fit import project,backproject
    pose=d.campus(g.EYE["3-10"])
    sensor=(.74*(2560-647),.74*(2560-1785),.74*2560)
    points=np.array([[c.RETURN,c.SOUTH,c.TOP],[c.RETURN,c.STEP,c.TOP],
                     [c.EAST,c.STEP,c.TOP],[c.EAST,c.BACK,c.TOP]])
    pred=project(camera_matrix(pose,"left",sensor),points)
    high=np.array([[368.,78.],[459,121],[525,121],[636,181]])
    marks=np.array([[399.,174.],[401.,231.],[402.,284.]])
    result={}
    for n in (2,3,4):
        correction=np.mean(high[:n]-pred[:n],axis=0)
        dims=backproject(pose,"left",sensor,marks-correction,0,c.RETURN)
        rms=np.square(pred+correction-high).mean(0)**.5
        result[n]=dict(translation=correction.tolist(),error=rms.tolist(),
                       candidates=dims.tolist())
    return result


def inspect(model):
    q=read(model)
    return {a+"_"+b:compare(q,a,b,source) for (a,b),source in DATA.items()}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    opt=parser.parse_args()
    from bamboo_edge import BORDERS
    deck=read(opt.model)
    edges={a+"_"+b:compare(deck,a,b,q) for (a,b),q in BORDERS.items()}
    print(json.dumps(dict(bases=inspect(opt.model),sign=lettering(),edges=edges),indent=2))

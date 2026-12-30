"""Check lower residential paving in the array scene before packaging.

All image residuals are perpendicular distances in a 4352 px equivalent
cube, as opposed to distances to an arbitrary longitudinal station. Points
used for layout are not independent georeferencing controls.
"""
from pathlib import Path
from hashlib import sha256
import sys
import argparse
import json

import numpy as np
import shapely as sh
from shapely.affinity import rotate
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
import green
from platform_fit import camera_matrix,project
from backcourt_fit import crop
from shapely import LineString
import student_paths as a
import gables as g
# Station VR 3-12. Crop origin in original pixels, resize, left and right edge.
N6=(4352,572,408,.46)
W5=(4352,281,2401,.58)
CENTRE=(8704,2048,2560,.34)
D=(4352,0,0,.32)
MARKS=[
  ("n6",N6,1,[(0,143),(86,174),(173,196),(303,212),(627,249),(726,245),(806,226),(917,200),(1067,166)]),
  ("n6",N6,-1,[(7,216),(83,247),(184,275),(286,304),(636,318),(728,289),(844,276),(966,257),(1071,218)]),
  ("w5",W5,1,[(86,707),(104,652),(121,607),(225,287),(273,141),(297,83)]),
  ("w5",W5,-1,[(137,737),(158,674),(170,622),(184,580),(201,526),(224,455),(241,393),(263,333),(280,284),(307,206),(341,88)]),
  ("n4",W5,-1,[(181,441),(232,458),(331,483)]),
  ("n4",W5,1,[(247,413),(348,437)]),
  ("s3",CENTRE,1,[(642,409),(751,441),(910,507),(1103,555)]),
  ("s3",CENTRE,-1,[(635,473),(879,547),(1010,570)]),
  ("n2",CENTRE,0,[(450,752),(596,789),(765,836),(950,901),(1111,956)]),
  ("n2",D,0,[(937,908)]),
  ("e2",D,0,[(958,983),(954,1041),(902,1191)]),
  ("siyuan",D,0,[(1031,281),(1079,370),(1145,462),(1221,525),(1292,635),(1358,696)])]


def photo(earth):
    hits={}
    for name,img,side,observed in MARKS:
        p=sh.get_coordinates(a.edge(name,side).segmentize(.241))
        pose=crop(g.WINTER,"floor",*img)
        xyz=np.c_[p,profile(earth,p,False)+a.LEVEL]
        proj=LineString(project(camera_matrix(*pose),xyz))
        error=sh.distance(proj,sh.points(observed))/img[-1]*4352/img[0]
        hits.setdefault(name,[]).extend(error)
    def report(data):
        return dict(n=len(data),rms_px=float(np.sqrt(np.mean(np.square(data)))),
                    max_px=float(np.max(data)))
    out={k:report(v) for k,v in hits.items()}
    if any(q["rms_px"]>(40. if k=="siyuan" else 13.) for k,q in out.items()):
        raise ValueError(("Check photo fit",out))
    return out


def upward(f):
    n=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0])
    return f[n[:,2]>1.e-7]


def roads(scene,created,adjacent,earth):
    # Five independent trails run along each ribbon, including a pair
    # 0.23 m inside each nominal kerb. Skip the end caps, not the junctions.
    lanes={r["name"]:r for r in scene["lanes"]}
    evidence={}
    for key in a.PATHS:
        w,_,road,_=a.PATHS[key]
        lane=lanes[road]
        line=LineString(lane["points"])
        if lane["width"]!=w or line.hausdorff_distance(a.network()[key])>.001:
            raise ValueError(("Stale network",road))
        t=np.linspace(.28,line.length-.28,int(np.ceil(line.length/.137)))
        at=lambda t:sh.get_coordinates(sh.line_interpolate_point(line,t))
        xy=at(t)
        axis=at(t+.161)-at(t-.161)
        axis/=np.linalg.norm(axis,axis=1)[:,None]
        side=np.c_[-axis[:,1],axis[:,0]]
        pts=(xy[:,None,:]+side[:,None,:]*np.linspace(.23-w*.5,w*.5-.23,5)[None,:,None]).reshape(-1,2)
        terrain=profile(earth,pts,False)
        prior=profile(adjacent,pts,False)
        surface=profile(created,pts,False)
        # The new road ends on the polygon boundary at Yuying Rd. Test
        # every sample against the faces responsible for that surface.
        if key=="e2":
            legacy=sh.contains_xy(green.widening(),*pts.T)
            surface[legacy]=prior[legacy]
        err=abs(surface-terrain-a.LEVEL)
        if not np.all(np.isfinite(err)) or err.max()>.0007:
            idx=err.argmax()
            raise ValueError(("Check road coverage",road,pts[idx],terrain[idx],surface[idx]))
        # The inner stadium road begins 3 mm higher by design. Measure
        # the actual top surface, including interpolation of the old fan.
        seam=np.maximum(prior-surface,0.)
        if np.max(seam)>.009 or (seam>.0007).any() and key!="siyuan":
            raise ValueError(("Road overlaps",key,np.max(seam),pts[seam.argmax()]))
        z=(surface+seam).reshape(-1,5)
        along=np.abs(np.diff(z[:,2])/np.diff(t))
        across=abs(z[:,0]-z[:,-1])/(w-.46)
        along_all=np.abs(np.diff(z,axis=0)/np.diff(t)[:,None])
        metrics=dict(m=float(line.length),foot_samples=len(err),seam_mm=float(seam.max()*1000.),
                 max_error_mm=float(err.max()*1.e3),max_rise_per_m=float(along.max()),
                 max_including_shoulders=float(along_all.max()),max_crossfall=float(across.max()))
        evidence[key]=metrics
    return evidence


def inspect(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        def select(test):
            return np.concatenate([data[f+"v"][data[f+"f"]].astype(float)
                for p in scene["parts"] for f in [p["key"]] if test(p)])
        whole=upward(select(lambda p:p["name"]=="land_terrain"))
        x,y,_=whole.transpose(2,0,1)
        earth=whole[(x.min(1)<-146.)&(x.max(1)>-417.)&(y.min(1)<119.)&(y.max(1)>-130.)]
        roads_tri=upward(select(lambda p:p["group"]==a.KEY and
                 p["name"] in (a.KEY+"_"+k for k in ("asphalt","walk","aggregate","deck_brick"))))
        old=upward(select(lambda p:p["name"]=="land_tracks"))
    v=roads_tri
    n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    area=float(n[:,2].sum()*.5)
    planned=a.patches()[0].difference(green.widening())
    if planned.geom_type!="Polygon" or abs(area-planned.area)>.061:
        raise ValueError(("Path extent, seams or connectivity",area,planned.area,planned.geom_type))
    curb=planned.buffer(.161)
    sh.prepare(curb)
    for key,x,y,w,d,_,_,angle in scene["barriers"]:
        if not -412.<x<-147. or not -126.<y<113.:continue
        obstacle=rotate(sh.box(x-w/2,y-d/2,x+w/2,y+d/2),angle,use_radians=True)
        if curb.intersects(obstacle):
            raise ValueError(("Pavement under obstacle",key,x,y))
    data=roads(scene,v,old,earth)
    max_slope=max(a["max_including_shoulders"] for a in data.values())
    max_cross=max(a["max_crossfall"] for a in data.values())
    if max(max_slope,max_cross)>.169:
        raise ValueError(("Review path grades",max_slope,max_cross))
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),triangles=len(v),
                area_m2=area,total_m=sum(r["m"] for r in data.values()),
                samples=sum(r["foot_samples"] for r in data.values()),
                max_grade=max_slope,max_crossfall=max_cross,
                levels=data,photo4352=photo(earth))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    result=inspect(args.model)
    dump(args.report,result)
    print({k:round(v,5) if isinstance(v,float) else v for k,v in result.items()
           if k not in ("levels","photo4352")})

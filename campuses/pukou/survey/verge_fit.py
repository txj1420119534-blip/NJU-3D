"""Distances along a surveyed curve, not a claim of dated construction."""
import argparse
from pathlib import Path
import sys
import numpy as np
from shapely.geometry import LineString

sys.path.insert(0,str(Path(__file__).resolve().parent))
import verge as v
import crossing_fit as cross
import panorama_fit as pano
from frame import dump

PAINT=[(360,40),(388,89),(445,196),(471,248),(528,355),(556,411),
       (613,520),(638,573),(688,683),(710,739)]
EDGES=[(435,0),(469,62),(527,139),(604,286),(671,405),(335,194),
       (403,321),(608,743),(646,819),(742,1029)]
CORNERS=[(742,514),(802,595),(891,647),(958,663),(1137,675),(1321,675),
         (1412,734),(1342,746),(1217,762),(1062,767),(971,786),(943,817),
         (903,890),(895,955),(906,1038)]
# Each column is sampled from the curved wall foot to the crest. Last
# three rows refer to the hedge beyond the end buttress.
RIBS=[(127,356,273),(259,363,265),(325,365,274),(457,368,279),
      (582,373,289),(652,375,298),(706,376,293),(760,379,302),
      (792,379,308),(844,383,334),(963,386,340),(1177,396,353)]
# Same panorama, origin (680,3460) at 49.6%. Two low wall heights,
# high-wall start, eight separate visible buttresses, and the lamp.
PIERS=[(0,178),(140,181),(215,50),(374,62),(510,72),(636,82),(791,92),
       (959,106),(1116,121),(1259,132),(1340,141),(1194,122)]
TRUNKS=[(259,363),(652,375),(792,379),(919,383),(1032,389),(1108,391),(1179,397)]


def measure(cam,pixel,across):
    e,d=pano.ray(cam,pano.scale(0.,145.,.23,[pixel])[0])
    line=LineString([e[:2],e[:2]+d[:2]*200])
    cross=line.intersection(v.axis().offset_curve(across))
    if cross.is_empty or cross.geom_type!="Point":raise ValueError(pixel)
    xy=np.array(cross.coords[0])
    z=e[2]+d[2]*np.linalg.norm(xy-e[:2])
    return [*xy,z,v.street(*xy)[0]]


def solve():
    station=cross.street()[0]
    def locate(pixels):
        return cross.terr(*cross.DR,pixels,*station[6:])
    def sn(pixels):
        return np.array([v.street(*p[:2]) for p in locate(pixels)])
    pos=sn(PAINT)
    edge=sn(EDGES)
    cam=pano.solve()[0]
    def wall(dist):
        return np.array([[*measure(cam,(x,f),dist),measure(cam,(x,t),dist)[2]]
                         for x,f,t in RIBS])
    q=wall(3.72)
    shift=np.max(np.abs(np.stack([wall(d)-q for d in (3.22,4.22)])),axis=(0,1))
    stations=np.array([measure(cam,((680+x/.496)*.23,(3460+y/.496-145*pano.S)*.23),
                               3.491) for x,y in PIERS])
    return dict(piers_and_wall_xy_top_s_m=stations.round(4).tolist(),dashes_m=pos.round(4).tolist(),
                edge_offset_m=edge[:,1].round(4).tolist(),
                center_rms_m=round(float(np.mean(pos[:,1]**2)**.5),5),
                dashes_length_m=np.diff(pos[:,0])[::2].round(5).tolist(),
                dashes_pitch_m=np.diff(pos[::2,0]).round(5).tolist(),
                junction_xy_m=locate(CORNERS)[:,:2].round(3).tolist(),
                wall_xy_base_s_top_m=q.round(4).tolist(),
                change_at_half_m=shift.round(4).tolist(),
                trunk_xy_base_s_m=np.array([measure(cam,p,-3.981) for p in TRUNKS]).round(3).tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=solve()
    dump(args.out,result)
    print(result)

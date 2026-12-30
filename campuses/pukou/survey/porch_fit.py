"""Ground information from the June 2018 cylindrical photograph.

Native pixels, origin at upper left. No image file is needed. The return
cutout and doorway use different vertical planes. The two nosing sequences
are independent of the roof points used to register the camera.
"""
import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import panorama_fit as p
import orchard as o
from frame import dump

# The south sequence is on the right edge. Its bottom contact includes
# the small overlap under the last nosing. The first tread is narrower.
SOUTH=[16898,4209]+np.array([(863,83),(905,112),(890,141),(868,167),
                              (850,193),(831,220),(809,248)])/2.89
NORTH=np.array([19007+462,3768])+np.c_[np.zeros(6),[405,416.5,427.8,438,448.6,459.4]]
CORNER=[12287,2446]+np.array([(193,565),(138,565),(247,565),(193,493),(195,356),
                                (157,332),(222,335),(194,398)])
HEAD=[19007,3768]+np.array([(310,238),(615,236),(360,271),(560,270),
                              (310,405),(615,400),(293,416),(639,413)])


def plane(v,uv,x):
    a,d=p.ray(v,uv/p.S)
    return a+d*(x-a[0])/d[0]


def east_return(v,pixels=CORNER):
    marks=[]
    for uv in pixels:
        a,d=p.ray(v,uv/p.S)
        t=(o.RETURNS[12][0]-o.local(12,*a[:2])[1])/(o.C*d[1]-o.S*d[0])
        x,y,z=a+t*d
        marks.append((o.local(12,x,y)[0]-(o.LENGTH-o.ENDS[0])*.5,z-o.BLOCKS[12][2]))
    return np.asarray(marks)


def steps(v,uv,tread):
    k=np.arange(len(uv))
    xyz=np.array([plane(v,m,o.FRONT+(1+j)*tread) for j,m in enumerate(uv)])
    slope,height=np.polyfit(k,xyz[:,2],1)
    err=xyz[:,2]-height-k*slope
    return dict(assumed_run_m=tread,intersections_m=xyz.round(4).tolist(),
                threshold_m=round(height,5),rise_m=round(-slope,5),
                vertical_rms_m=round(float(np.mean(err**2)**.5),5))


def solve():
    v=p.solve()[0]
    sash=east_return(v,[12214,3126]+np.array([(141,48),(217,48),(143,142),(143,197),
                                               (160,194),(143,227),(143,374),(165,861)])/.665)
    # East gable strips and tentative road centre. The vegetation hides the
    # actual wall/soil seam. Uncertainties are much larger than at the sills.
    lower=[]
    for x,y,scale,samples in [
        (15818,3884,.8,[(319,307,-427.1),(583,303,-427.1),(471,302,-427.1),(690,303,-430.7)]),
        (17643,3848,.623,[(81,259,-427.1),(309,256,-427.1),(472,254,-427.1),
                          (528,249,-430.7),(387,278,-421.9)]),
        (19997,3790,.7,[(353,238,-427),(689,237,-427),(565,266,-421)])]:
        lower.append([plane(v,[x,y]+np.array([a,b])/scale,xp).round(3).tolist()
                      for a,b,xp in samples])
    head=np.array([plane(v,m,o.FRONT+(.654 if j>=6 else 0.)) for j,m in enumerate(HEAD)])
    return dict(native_px=[26519,5565],north_door_m=head.round(4).tolist(),
                south=steps(v,SOUTH,.277),north=steps(v,NORTH,.327),
                sides_m=lower,east_sash12_m=sash.round(4).tolist(),
                east_end_12_relative_m=east_return(v).round(4).tolist(),
                plaque15_m=plane(v,np.array([20682+120/.753,3620+194/.753]),
                                 o.world(15,o.LENGTH*.5,0.)[0]).round(3).tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=solve()
    dump(args.out,result)
    print(result)

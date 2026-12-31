"""Report elapsed time, travel distance and rotation for actual camera samples.

A diagnostic for review. One row spans one frame exposure. Displacement uses
elapsed intervals between the first and last samples. Cuts never contribute
a velocity or angular change. A rapid pan is reported rather than rejected.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import numpy as np


def distribution(data,first):
    peak=int(np.argmax(data))
    return dict(peak=float(data[peak]),fromFrame=first+peak,
                median=float(np.median(data)),p95=float(np.percentile(data,95)))


def closest(direction):
    """Squared norm and position of the shortest interpolated direction."""
    v=direction[:-1]
    d=np.diff(direction,axis=0)
    dd=(d*d).sum(axis=1)
    t=np.zeros(len(dd))
    np.divide(-(v*d).sum(axis=1),dd,out=t,where=dd>0.)
    t=t.clip(0.,1.)
    delta=v+t[:,None]*d
    return (delta*delta).sum(axis=1),t


def between(direction,first,fps):
    """Exact interval peaks for linear interpolation in viewer.pose().

    For d(t) = a + t(b-a), the angular speed of d/|d| is
    |a × b| / |d(t)|² radians per interpolation interval. The numerator
    is constant, so the maximum occurs at the closest point to zero.
    """
    minimum,t=closest(direction)
    if np.any(minimum<1.e-8):
        raise ValueError("Look target coincides with eye between samples")
    span,_=closest(direction[:,:2])
    cross=np.cross(direction[:-1],direction[1:])
    rate=fps*np.rad2deg(np.linalg.norm(cross,axis=1)/minimum)
    i=np.argmax(rate)
    return dict(peak_dps=float(rate[i]),frame=float(first+i+t[i]),
                minRange_m=float(np.sqrt(min(minimum))),
                minHorizontalRange_m=float(np.sqrt(min(span))))


def measure(document):
    fps=int(document["fps"])
    frames=np.asarray(document["frames"],dtype=np.float64)
    if frames.ndim!=2 or frames.shape[1]!=7 or not np.isfinite(frames).all() or fps<=0:
        raise ValueError("Expected finite XYZ eye, aim, focal length and a positive FPS")
    cursor=0
    output=[]
    for shot in document["shots"]:
        first,n=shot["first"],shot["count"]
        if first!=cursor or n<2 or first+n>len(frames):raise ValueError(shot["key"])
        values=frames[first:first+n]
        eye=values[:,:3]
        direction=values[:,3:6]-eye
        length=np.linalg.norm(direction,axis=1)
        if (length<1.e-4).any() or (values[:,6]<=0).any():raise ValueError(shot["key"])
        unit=direction/length[:,None]
        velocity=np.diff(eye,axis=0)*fps
        speed=np.linalg.norm(velocity,axis=1)
        cosine=np.einsum("ij,ij->i",unit[:-1],unit[1:]).clip(-1.,1.)
        rate=np.degrees(np.arccos(cosine))*fps
        output.append(dict(key=shot["key"],frames=n,first=first,duration_s=n/fps,
                           distance3d_m=float(np.sum(speed)/fps),
                           planLength_m=float(np.sum(np.linalg.norm(velocity[:,:2],axis=1))/fps),
                           speed_mps=distribution(speed,first),rotation_dps=distribution(rate,first),
                           interpolated=between(direction,first,fps),
                           elevationSpeed_mps=distribution(abs(velocity[:,2]),first)))
        cursor+=n
    if cursor!=len(frames):raise ValueError("Unassigned samples")
    return dict(fps=fps,frames=cursor,shots=output)


def main():
    p=ArgumentParser()
    p.add_argument("route",type=Path)
    p.add_argument("out",type=Path)
    args=p.parse_args()
    raw=args.route.read_bytes()
    data=measure(json.loads(raw))
    data["routeSha256"]=sha256(raw).hexdigest()
    with args.out.open("x",encoding="utf8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
    for r in data["shots"]:
        print(r["key"],"plan metres",round(r["planLength_m"],2),
              "peak m/s",round(r["speed_mps"]["peak"],3),
              "peak °/s",round(r["rotation_dps"]["peak"],3),
              "frame",r["rotation_dps"]["fromFrame"],
              "between °/s",round(r["interpolated"]["peak_dps"],3))


if __name__=="__main__":
    main()

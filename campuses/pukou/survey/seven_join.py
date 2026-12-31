"""Register the VR 2-18 corner between two independently fitted precincts.

The residential group south of the site has another pose for 2-17.
Use 2-04_f and 2_f, not previously used to fit the refectory, to check
the raw mismatch, then estimate a local similarity and column offsets.
Keep the vertical reading at 15 out of the fit.
"""
import argparse
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import orchard
import orchard_fit
import seven as s
import seven_fit as fit
from frame import dump
from platform_fit import camera_matrix,project


# 8448 px front faces. Horizontal crop origin is zero in both.
OUTSIDE=(
 (orchard.ORCHARD,4080,.58,dict(se=(758,389),se2=(355,374),es=(1186,322),arc=(1126,281),
                                eastSE=(1365,237),eastSW=(1338,237),eastNE=(1456,229),
                                topSW=(650,148),topNE=(788,146),far=(355,511))),
 (orchard.GARDEN,5820,.49,dict(es=(605,563),arc=(536,492),eastSE=(863,376),eastSW=(833,374),
                               eastNE=(1012,274),topSE=(33,165),topNE=(233,92),
                               boxSE=(487,387),boxNE=(561,346),boxSW=(307,359),boxNW=(385,322),
                               a20=(463,309),a24=(660,205),a14=(706,211),a04=(751,218))))


def outside(pts,angles=None):
    for i,(cam,start,reduction,row) in enumerate(OUTSIDE):
        dims=(4224*reduction,(4224-start)*reduction,4224*reduction)
        if angles is not None:
            cam=cam[:3]+tuple(np.asarray(cam[3:])+angles[3*i:3*i+3])
        yield project(camera_matrix(cam,"front",dims),[pts[k] for k in row])-list(row.values())


def differences(v,q):
    model=s.place(q,v)
    pts=s.points(model)
    errors=list(outside(pts,v[5:11]))
    row=fit.DATA[0]
    m=camera_matrix(orchard_fit.HILL,"floor",fit.rig(q,0)[2])
    errors.append(project(m,[pts[k] for k in row])-list(row.values()))
    for i in (6,7):
        row=fit.DATA[i]
        m=camera_matrix(*fit.rig(model,i))
        errors.append(project(m,[pts[k] for k in row])-list(row.values()))
    # At 2-18_b the corner is only a weak azimuth tie. The model grade
    # by building 15 is about 39 cm below its nominal floor. Report
    # the y discrepancy independently, including the assumed level.
    x,y=orchard.world(15,orchard.LENGTH*.5,orchard.HALF)
    view=camera_matrix(model[41:47],"back",(629.76,)*3)
    errors.append(project(view,[[x,y,orchard.AT[15]-.387]])-[[588.,634.]])
    return errors


def resolve(q):
    def total(v):
        data=differences(v,q)
        costs=[e.ravel()/d for e,d in zip(data,[6.7,8.1,4.76,2.35,2.79])]
        costs.extend([np.array([data[-1][0,0]/10.,v[13]/.18]),
                      np.array([(v[2]-.58)/.61,(v[3]-.975)/.0145,(v[4]-3.633)/.35]),
                      v[5:11]/.27,v[11:]/[1.13,.57,.609,2.9,1.6,.66,.078,.071,.086]])
        return np.concatenate(costs)
    result=least_squares(total,[-427.38,-173.87,.58,.973,3.48]+[0.]*15)
    if not result.success:raise ValueError(result.message)
    return result.x


def rms(arr):
    return [round(float(np.mean(a*a)**.5),4) for a in arr]


def check():
    raw=fit.check()
    q=s.solution()
    v=resolve(q)
    gap=float(abs(v-s.ANCHORS).max())
    if gap>.0001:raise ValueError(("Placement",gap))
    after=s.place(q,v)
    pair=rms(outside(s.points(after)))
    before=rms(outside(s.points(q)))
    for a,b in zip(before,pair):
        if b>=a:raise ValueError(("Uncorrected mismatch",a,b))
    others=differences(v,q)
    interior=s.before_move(q,v)
    pts=s.points(after)
    held=fit.review(interior)
    # Projection on *placed* geometry must be identical to using the
    # northern observations and adjusted pitch prior to moving.
    for data in (fit.DATA,fit.HELD):
        for i,d in fit.residuals(interior,data):
            pose,direction,size=fit.rig(interior,i)
            corrected=s.move(pose,interior,v)
            m=camera_matrix(corrected,direction,size)
            err=project(m,[pts[k] for k in data[i]])-list(data[i].values())-d
            if abs(err).max()>.0001:raise ValueError(("Pose consistency",i,err))
    return dict(original=raw,solver_deviation=gap,placement=v.round(8).tolist(),
                placed=after.round(7).tolist(),northern_local=held,
                original_south_rms_px=before,placed_south_rms_px=pair,
                ties_rms_px=rms(others[:-1]),reverse_15_delta_px=others[-1][0].round(4).tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    report=check()
    dump(args.out,report)
    for k,value in report.items():
        if k not in ("original","placement","placed"):print(k,value)

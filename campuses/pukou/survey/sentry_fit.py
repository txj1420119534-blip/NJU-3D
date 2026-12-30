"""Camera windows and sensitivity at the west basketball courts.

Read numeric field notes only. S and D are adjacent windows of the
SAME 3-11 panorama. The distant checks are G (3) and Z (3-05).
The fit has scale priors. It is not stereo or a ground survey.
"""
import sys
from math import sin,cos,radians
from pathlib import Path
import argparse
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from poly_fit import errors
from platform_fit import project,camera_matrix
from backcourt_fit import crop
import gables as gg
import upper as ux
import sentry_site as site


WINDOWS={
 'Z':crop(ux.WEST,'left',8448,5120+375/.75,6144+298/.75,.75*.9),
 'S':crop(gg.COURTS,'left',4352,1024+290/.56,2560+366/.56,.56*.70),
 'G':crop(gg.GYM,'left',8448,4608+325/.58,5632+102/.58,.58*.70),
 'D':crop(gg.COURTS,'floor',4352,0,163/.45,.45*.77)}
CAMS={k:camera_matrix(*v) for k,v in WINDOWS.items()}

EYES={
 'S':dict(WP=(430,72),WL=(440,143),WI=(591,151),WJ=(635,89),WR=(627,57),WB=(437,214),WC=(589,226),EA=(139,411)),
 'D':dict(NE=(239,60),NR=(177,115),EJ=(111,132),NEI=(215,238),EI=(54,224),EP=(27,743),ET=(154,750)),
 'G':dict(WP=(264,46),WL=(284,96),WI=(405,98),WR=(426,31),WJ=(451,55),WB=(279,146),
          EA=(179,232),ET=(210,305),EP=(190,249),NR=(692,268),NE=(755,308),EI=(519,239),EJ=(643,249),NEI=(607,308)),
 'Z':dict(WP=(312,60),WL=(322,116),WI=(426,125),WB=(320,158),EA=(199,231),ET=(214,304),NR=(592,303),NE=(650,338),EI=(489,263),EJ=(571,288),NEI=(547,315))}
START=[-476.,163.8,-.341,30.166,26.68,11.552,7.083,6.78,6.493,8.205,10.018,9.62,4.341]
SIGMA=[1.41,1.46,1.8,2.11,2.46,1.433,.88,.88,.88,.988,.998,.954,.64]

# The east and west returns need not have equal widths.
# Letter pairs refer to measured eave, ridge and wall junctions.
def points(q):
    x,y,A,w,h,t,d,dw,de,e,r,side,f=q
    c=cos(radians(A));s=sin(radians(A))
    def pos(u,v,z):
        return np.array([x+c*u-s*v,y+c*v+s*u,z])
    a=-w+dw
    b=h-d
    # The head of the east wing meets the inner slope of the main roof.
    join=b+.5*d*(side-e)/(r-e)
    return dict(NE=pos(0,h,e+.14),NR=pos(0,h-d/2,r+.156),
                NW=pos(-w,h,e+.14),WR=pos(-w,h-d/2,r+.156),
                NEI=pos(0,b,e+.14),WI=pos(a,b,e),EI=pos(-de,b,e),
                WL=pos(a,t,e+.133),WO=pos(-w,t,e+.133),WP=pos(-w+.5*dw,t,r+.13),
                ET=pos(0,0,e+.118),EA=pos(-de,0,e+.118),EP=pos(-.5*de,0,side+.148),
                EJ=pos(-.5*de,join,side+.098),WJ=pos(-w+.5*dw,h-.5*d,r),
                WB=pos(a-.436,t+.22,f),WC=pos(a-.436,b+.439,f),
                EB=pos(-.437,.217,f),EW=pos(-de+.437,.217,f))


def measure(par,keys):
    coords=points(par)
    return {k:project(CAMS[k],[coords[p] for p in EYES[k]])-list(EYES[k].values()) for k in keys}


def solve(weight=1.,keys="SD"):
    def fun(q):
        delta=measure(q,keys)
        return np.r_[np.vstack(list(delta.values())).ravel()/5.5,(q-START)/(weight*np.array(SIGMA))]
    opt=least_squares(fun,START,bounds=(
        [-483.,155.,-5.,23.,19.,8.,4.51,4.5,4.5,6.,8.,7.55,2.8],
        [-472.,169.,4.,37.,32.,16.,9.,9.,9.,10.,12.,12.,5.9]),loss="soft_l1",f_scale=1.5)
    if not opt.success:raise ValueError(opt.message)
    return opt.x


def compare():
    fit=solve()
    if max(abs(fit-site.SURVEY))>.0002:raise ValueError("Update sentry_site placement")
    residual={k:errors(delta) for k,delta in measure(fit,"SDGZ").items()}
    print([(k,v["n"],round(v["rms"],3)) for k,v in residual.items()])
    return dict(survey=fit.tolist(),errors=residual,half_sigma=solve(.5).tolist(),
                twice_sigma=solve(2.).tolist(),with_gym=solve(1.,"SDG").tolist())


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    dump(p.parse_args().out,compare())

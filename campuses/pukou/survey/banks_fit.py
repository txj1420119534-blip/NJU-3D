"""Intersect the paint, kerbs and high rails seen from 3 and 3-11.

Coordinates are observations on original NJU panorama faces. Crops are
given in source pixels, before downsampling. Do not reuse a 1024 tile
mosaic as the full width of the 1152 face. No photographs required.
"""
import argparse
from hashlib import sha256
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from backcourt_fit import crop
from frame import dump
from platform_fit import camera_matrix,project,backproject
from upper_fit import triangulate
import gables as g
import vault

# Full native width, offset in pixels, linear display scale.
RIG={
    "Y":crop(g.COURTS,"back",8704,3072,6144,.42),
    "S":crop(g.GYM,"left",8448,1536,6144,.72),
    "A":crop(g.GYM,"floor",8448,0,3584,.76*934/1556),
    "D":crop(g.COURTS,"floor",2176,0,0,.68),
    "U":crop(g.COURTS,"front",1152,0,0,1.),
    "H":crop(g.COURTS,"back",4352,512,3584,.49),
    "J":crop(g.COURTS,"right",4352,2560,3072,.72),
    "K":crop(g.GYM,"floor",4224,1024,512,.78),
    "F":crop(g.GYM,"floor",2112,0,0,.44)}
M={k:camera_matrix(*rig) for k,rig in RIG.items()}

# North white strip, from the east end moving west. The near side is
# almost fully visible in Y and only partly seen through trees in S, A.
NEAR={
    "Y":((25,539),(89,551),(183,571),(300,600),(526,642),(700,680),(750,690),
         (865,712),(1039,756),(1132,773),(1220,791),(1355,825),(1450,843)),
    "S":((1364,1460),(1404,1365),(1458,1239),(1501,1134),(1553,1006),
         (1640,796),(1684,696),(1750,538),(1772,478)),
    "A":((392,779),(456,795),(531,809),(590,826),(642,834))}
FAR=((90,412),(300,455),(526,493),(700,527),(807,547))
# Last two do not run along the straight edge. The turnout flares out.
OUTSIDE=((1174,620),(1340,637))
HELD={"Y":(1,4,7,11),"S":(1,5,7),"A":(1,3),"FAR":(2,)}

# Court control observations. Do not confuse the four southern courts
# and the five less visible ones to the north of their shared passage.
D_CORNERS=((581,118),(918,165),(830,794),(493,747))
D_CENTRES=((605,1171),(972,1224),(707,456),(1074,509))
U_CENTRES=((588,954),(820,981),(615,805),(755,815),(489,798))
# Same two southern corners of the red area and the top of the backstay.
POLE_H=((493,289),(632,308),(571,164))
POLE_A=np.array([(663,644),(197,606),(146,717)])/1.46+[0,175]
POLE_A*=934./1556.
COURT_A=((83,354),(276,369),(290,140),(97,127))
STEPS=((1111,253),(1166,259),(1119,308),(1178,315))
# NE corner then nine sets of parallel bars, from east to west. The
# first two sets are partly hidden by branches. The tilt of the nearest
# sets at the edge of J makes it hard to mark both tube centres.
BAR_K=((1294,584),(1169,811),(1065,806),(963,797),(858,789),
       (756,790),(652,780),(549,774),(444,772),(340,764))
BAR_J=np.array([(55,63),(407,94),(448,172),(478,242),(528,320),
                (587,417),(636,521),(696,640),(777,779),(857,932)])/1.75+[134,90]
MAT=((158,527),(1294,584),(1247,1518),(105,1468))


def plane(k,pts,z):
    return backproject(*RIG[k],pts,2,z)


def stats(q):
    a=np.ravel(q)
    return dict(n=len(a),rms=float(np.mean(a*a)**.5),maximum=float(np.max(abs(a))))


def line(v,x,north=True):
    """Approximate the two painted lines as parallel with zero crossfall."""
    y,z,dy,dz,w=v
    shift=0. if north else w*(1.+dy*dy)**.5
    return np.column_stack((x,y+dy*(x+451.)-shift,z+dz*(x+451.)))


def compare(v):
    for tag,points in [*NEAR.items(),("FAR",FAR)]:
        k="Y" if tag=="FAR" else tag
        a,b=project(M[k],line(v,np.array([-470.,-430.]),tag!="FAR"))
        dx,dy=b-a
        normal=np.array([-dy,dx])/np.linalg.norm(b-a)
        for j,d in enumerate((np.array(points)-a)@normal):
            yield tag,j,d,j in HELD[tag]


def result():
    fit=least_squares(lambda v:[d for t,j,d,h in compare(v) if not h],
                      [128.8,4.,-.16,-.02,5.1],loss="soft_l1",f_scale=2.1)
    if not fit.success:raise ValueError(fit.message)
    errors=list(compare(fit.x))
    curb=dict(y_z_dy_dz_width=fit.x.tolist(),at_x=-451.,
              fit_px=stats([d for k,j,d,h in errors if not h]),
              held_px=stats([d for k,j,d,h in errors if h]),
              residuals=[[t,j,float(d),h] for t,j,d,h in errors],
              edge=line(fit.x,np.array([-468.,-457.,-448.,-438.,-434.])).tolist())
    def tie(a,b,uv,vw):
        sets=[{a:p,b:q} for p,q in zip(uv,vw,strict=True)]
        p=np.array([triangulate(M,d) for d in sets])
        delta={k:project(M[k],p)-v for k,v in ((a,uv),(b,vw))}
        return p,dict(xyz=p.tolist(),errors={k:stats(d) for k,d in delta.items()},
                      offsets={k:d.tolist() for k,d in delta.items()})
    base,post=tie("H","A",POLE_H,POLE_A)
    corner,bar=tie("K","J",BAR_K,BAR_J)
    def size(z):
        p=plane("D",D_CORNERS,float(z[0]))
        return np.linalg.norm(p-np.roll(p,1,axis=0),axis=1)-[28.,15.,28.,15.]
    court_z=float(np.mean(base[:2,2]))
    inferred=float(least_squares(size,[3.8]).x[0])
    mat_z=corner[0,2]
    court=dict(ties=post,z_red_m=court_z,by_15x28_m=inferred,
               difference_m=size([court_z]).tolist(),red=plane("A",COURT_A,court_z).tolist(),
               south=plane("D",D_CENTRES,court_z).tolist(),north=plane("U",U_CENTRES,court_z).tolist(),
               steps=plane("H",STEPS[:2],court_z+.64).tolist()+plane("H",STEPS[2:],court_z).tolist())
    training=dict(ties=bar,relative_m=(corner[1:,2]-mat_z).tolist(),
                  mat=plane("K",MAT,mat_z).tolist(),below=plane("K",MAT,vault.Z+.053*vault.LEGACY).tolist())
    return dict(sha256=sha256(Path(__file__).read_bytes()).hexdigest(),curb=curb,
                court=court,training=training,station=np.subtract(g.GYM,vault.campus(vault.AIR,legacy=True)).tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("report",type=Path)
    opt=ap.parse_args()
    r=result()
    for k in ("curb","court","training"):
        print(k,{name:value for name,value in r[k].items() if name not in ("residuals","ties")})
    dump(opt.report,r)

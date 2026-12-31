"""Additional local observations around the upper yard of the old refectory.

2-17 floor + 3-13 left/floor. W and N here mean west and north of
the dining room. Positions are manual readings in reduced crops.
"""
import argparse
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import seven_back as r
import seven_back_fit as f
from scipy.optimize import least_squares
import seven as b
from frame import dump
from platform_fit import camera_matrix

B,_,__,AIR=b.air()
CROPS={
    30:(B,"floor",8704,1623,7714,1.23),
    31:(AIR,"floor",8704,1091,6159,.89),
    32:(B,"floor",8704,3393,8192,1.36),
    33:(AIR,"left",8704,3780,7891,1.31),
    34:(B,"floor",8704,3176,6907,1.11),
    35:(AIR,"left",8704,2048,7952,.78),
    36:(B,"floor",8704,2560,4180,.44),
    37:(AIR,"left",8704,2,5722,.45),
    38:(B,"floor",8704,3612,7693,1.11),
    39:(AIR,"left",8704,3780,7544,1.36),
    40:(B,"floor",8704,3264,5265,.98),
    41:(AIR,"left",8704,1887,6815,.96),
    42:(B,"floor",8704,3646,6144,.47),
    43:(B,"floor",8704,1747,2922,.54),
    44:(B,"floor",8704,3681,7333,.92)}

# Changes in weather and the poses of vehicles matter. Only the
# corners of objects that appear to be in the same position are used.
MATCHES={
    "gate":(36,37,[
        ((485,1022),(1124,682)),((500,1076),(1205,696))]),
    "west_car":(36,37,[
        ((501,1224),(1290,782)),((539,1196),(1341,728)),((514,1211),(1308,756))]),
    "bin":(36,37,[((518,1138),(1258,712))]),
    "north_car":(32,33,[
        ((621,98),(702,569)),((722,136),(846,466)),
        ((720,178),(895,526)),((607,159),(751,637))]),
    # Corners of the right hand strip, then four lines, two ends.
    # A different pairing one pitch away changes the absolute level.
    "paving":(30,31,[
        ((584,226),(672,777)),((665,227),(587,704)),
        ((579,397),(839,595)),((662,383),(733,541)),
        ((579,417),(849,575)),((662,403),(756,519)),
        ((579,437),(858,552)),((662,423),(779,504)),
        ((579,457),(879,524)),((662,443),(815,488))])}
# Intersections with planes inferred from the previously fitted roof.
# Axes: 0 local x across the end, 1 local y across the north/south walls,
# 2 global datum. Third column is plane ordinate. No elevation data were
# used to infer door bottoms.
RAYS={
    "south_base":(34,1,0.,[(453,538),(578,514),(632,488),(788,414)]),
    "south_bands":(34,1,0.,[(381,698),(771,512),(451,633),(479,620),
                              (571,599),(608,579),(702,513),(721,501),(572,561),(620,544)]),
    "east_end":(35,0,0.,[(391,197),(941,347),(406,419),(681,519),
                          (520,493),(568,508),(622,297),(635,443)]),
    "north":(28,1,r.D,[(864,485),(900,426),(958,321),(983,279),
                        (858,515),(882,479),(904,435),(929,397),(948,357)]),
    "low_end":(29,0,11.039,[(42,1100),(52,958),(77,908)]),
    "west_low":(36,2,4.462,[(122,501),(132,556),(146,595),(165,642),(193,684),(227,764)]),
    "divide":(36,2,7.98,[(178,890),(292,827),(302,846),(369,818),(192,928),(239,922),(393,848)]),
    # Axial stripe, near and far curb. The level for each reading is
    # an estimate. Registration across cameras does not imply a survey.
    "west_hump":(40,2,7.02,[(261,555),(358,505),(461,459)]),
    "west_bases":(40,2,7.65,[(42,208),(112,373),(185,531),(263,683),(335,844),
                             (559,536),(631,690),(767,970)]),
    "verify_bases":(41,2,7.41,[(35,219),(185,247),(361,254),(540,292),
                               (1048,396),(468,22),(618,26),(887,84)]),
    "alley_bases":(42,2,7.787,[(122,290),(164,379),(203,450),(234,526),(291,659),
                               (337,741),(414,1042),(477,1051),(385,796),(449,912)]),
    "south_hump":(43,2,3.18,[(456,462),(498,439),(568,404)]),
    "north_grass":(44,2,7.787,[(320,741),(389,912),(366,998),(311,837),(693,397),
                               (730,475),(647,531),(613,446),(771,947),(895,951)]),
    "north_bay":(32,2,7.79,[(145,189),(350,254),(600,319),(629,211),(393,155)])}


# Enlarged 2-17 / 3-13 for the parapet corner and the circular
# opening behind it. Use a common wall height and a perpendicular end.
FINE=[{38:(83,502),39:(119,717)},
      {38:(335,506),39:(504,405)},f.LEDGE[2]]
VENT={38:(350,465),39:(466,389)}


def cameras():
    cams=dict(f.CAM)
    cams.update({i:camera_matrix(p,face,((n*.5-x)*s,(n*.5-y)*s,n*.5*s))
                 for i,(p,face,n,x,y,s) in CROPS.items()})
    return cams


def corner_errors(points):
    """Express all large crops in the same display scale as 24 and 29."""
    cams=cameras()
    factor={38:.54/1.11,39:.70/1.36}
    return np.array([factor.get(i,1.)*(f.project(cams[i],[p])[0]-px)
                     for p,obs in zip(points,FINE) for i,px in obs.items()])


def low():
    def points(q):
        x,d,u,y,z=q
        return np.array([[*r.xy(*p),z] for p in ((x,d),(u,y),(r.L,y))])
    result=least_squares(lambda q:corner_errors(points(q)).ravel(),[11.,16.73,16.92,19.6,12.69])
    if not result.success:raise ValueError(result.message)
    return dict(params=result.x.round(7).tolist(),rms_px=round(float(np.mean(result.fun**2)**.5),5),
                errors=corner_errors(points(result.x)).round(4).tolist())


def main():
    cams=cameras()
    def shoot(i,points):
        return f.project(cams[i],b.transform(b.MODEL,points))
    def match(i,j,a,d):
        def residual(q):
            return np.hstack([shoot(i,[q])[0]-a,shoot(j,[q])[0]-d])
        fit=least_squares(residual,[21.,65.,8.])
        if not fit.success:raise ValueError(fit.message)
        return [*fit.x.round(4),round(float(np.mean(fit.fun**2)**.5),4)]
    def ray(i,axis,value,pixels):
        def point(p):
            q=np.insert(p,axis,value)
            if axis<2:q[:2]=r.uv(*q[:2])
            return q
        def lift(px):
            fit=least_squares(lambda q:shoot(i,[point(q)])[0]-px,
                                [11.,9.] if axis<2 else [23.,51.])
            if not fit.success or max(abs(fit.fun))>.001:raise ValueError(("Ray intersection",px))
            return np.insert(fit.x,axis,value).round(5).tolist()
        return [lift(px) for px in pixels]
    stations={k:[match(i,j,x,y) for x,y in pairs] for k,(i,j,pairs) in MATCHES.items()}
    alternate=[match(30,31,x,y) for x,y in MATCHES["paving"][2][2:4]]
    for n,(_,px) in enumerate(MATCHES["paving"][2][4:6]):
        alternate.append(match(30,31,MATCHES["paving"][2][n+2][0],px))
    return dict(crossing_uv_z_rms=stations,one_pitch=alternate,
                low=low(),opening=match(38,39,VENT[38],VENT[39]),
                terrace_xyz_or_plan_uvz={k:ray(*args) for k,args in RAYS.items()})


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=main()
    dump(args.out,result)
    print(result)

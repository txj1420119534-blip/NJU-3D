"""Estimate geometry seen between the clinic and Bamboo Hill.

Two perspective crops, 2-17 b (8704, top left 732,6664) and
3-10 l (5120, top left 1248,2135). No input bitmaps required.
The camera for 3-10 is solved mainly from the residence opposite this
garden. Report disagreement over here before inferring common heights.
"""
from pathlib import Path
import sys
import json
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import clinic as c
import dining as d
import rear as g
from platform_fit import backproject,project,camera_matrix


AIR=list(c.sensor_cameras())[-1]
ABOVE=(4352-732,4352-6664,4352)
POSTS=np.array([[358,711],[442,692],[524,675],[573,612],[650,595],
                [712,454],[745,427],[758,400],[741,329],[619,266],[491,277]])
# Last five posts are less legible. Some feet are covered by leaves.
# The higher points around the low sheds are on the *roof*.
ROOF=np.array([[542,87],[546,60],[800,15],[789,41],
               [812,21],[899,5],[867,90],[793,108]])
YARD=np.array([[553,423],[607,392],[561,440],[498,454],
               [437,467],[481,818],[592,727],[623,753],[644,722],
               [684,693],[745,620],[798,621],[459,399],[290,310]])
CROWN=np.array([[967,34],[904,78],[857,174],[812,227],[843,315],[895,435],
                [930,502],[912,630],[886,749],[834,836],[758,884]])
GROUND=d.campus(g.EYE["3-10"])
FRONT=np.array([[255,423],[475,416],[696,413],[825,410],[1006,407]])
BEAM=np.array([[255,279],[474,278],[696,263],[825,253],[1006,253]])
SOUTH=(2560-1248,2560-2135,2560)
CORNERS=np.array([[c.RETURN,c.SOUTH,c.TOP],[c.RETURN,c.STEP,c.TOP],
                  [c.EAST,c.STEP,c.TOP],[c.EAST,c.BACK,c.TOP]])
HIGH=np.array([[368.,78.],[459,121],[525,121],[636,181]])/.74-[1248-647,2135-1785]


def plan(pixels,z=c.ROAD):
    return backproject(AIR,"back",ABOVE,pixels,2,z)


def rear_yard():
    # 3-13 f, 8704 pixels, origin (779,5500). The front face of
    # a cabinet is further out than the wall plane used for the jambs.
    a=list(c.sensor_cameras())[-2]
    plane=(4352-779,4352-5500,4352)
    high=[[334,240],[366,242],[453,253],[477,255]]
    low=[[306,299],[349,316]]
    cool=backproject(a,"front",plane,high+low,1,c.NS-.477)
    return dict(front_units=cool.round(3).tolist(),
                east_unit=backproject(AIR,"back",ABOVE,[[299,233]],1,c.NS-.406).round(3).tolist(),
                red=plan([[297,309]]).round(3).tolist())


def examine():
    P=camera_matrix(GROUND,"left",SOUTH)
    feet=plan(POSTS)
    delta=FRONT-project(P,feet[:len(FRONT)])
    roof=HIGH-project(P,CORNERS)
    def sensitivity(shift):
        samples=[]
        for xy,front,head in zip(POSTS,FRONT,BEAM):
            def trial(z):
                return project(P,plan(xy,z[0]))+shift-front
            h=least_squares(trial,[c.ROAD]).x[0]
            q=plan(xy,h)
            normal=P[1]-P[2]*(head[1]-shift[1])
            tall=-(normal@np.r_[q,1])/normal[2]
            samples.append([*q,*trial([h]),tall])
        return np.round(samples,3).tolist()
    # Keep the differences between camera solutions visible. The last
    # solution uses the same five objects to estimate the nuisance shift,
    # so its residuals cannot be used for out-of-sample accuracy.
    return dict(service=rear_yard(),court_at_fixed_level=feet.round(3).tolist(),
                side_lengths=np.linalg.norm(np.diff(feet,axis=0),axis=1).round(3).tolist(),
                roof_xy=plan(ROOF,c.ROAD+2.3).round(3).tolist(),
                objects=plan(YARD).round(3).tolist(),
                crowns={z:plan(CROWN,z).round(3).tolist() for z in (3.,11.,15.5)},
                roof_offset_px=roof.round(3).tolist(),post_offset_px=delta.round(3).tolist(),
                columns=["east","north","level","du","dv","beam_height"],
                raw=sensitivity(np.zeros(2)),from_clinic=sensitivity(roof.mean(0)),
                from_posts=sensitivity(delta.mean(0)))


if __name__=="__main__":
    print(json.dumps(examine(),indent=2))

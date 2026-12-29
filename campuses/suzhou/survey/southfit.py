"""One oblique gate, plus separate checks on the two generated road junctions."""
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from library_frame import CENTER,VIEWS
from libraryfit import GATES
from south_frame import BASE,HALF,W,D,TOP,PLAN
from forumfit import project
from photogates import assess,command

ROOFS=[[149,127],[253,133],[264,108],[158,101],
       [667,156],[777,161],[785,135],[674,128]]
FEET=[[151,153],[703,182],[772,186]]
GARDEN=[[339,135],[609,150],[353,107],[620,121],
        [320,184],[591,201],[326,155],[600,168]]
POSE=VIEWS[0][-1]


def geometry(p):
    x,y,e,w,d,h=p
    out=[(x+j*e+u*w*.5,y+v*d*.5,h) for j in (-1,1)
         for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    out.extend([(x-e-w*.5+.567,y-d*.5+.668,.058),
                (x+e-w*.5+4.16,y-d*.5+.668,.058),
                (x+e+w*.5-.536,y-d*.5+.668,.058)])
    return out


def marks(uv):
    return (np.array(uv)+[1170,1710])*.5


def solve():
    start=np.array([2.67,-231.4,32.74,13.124,6.64,4.314])
    def residual(p):
        return np.r_[(p-start)/[1.33,1.417,1.58,.892,1.18,.502],
                     np.ravel(project(POSE,geometry(p))-marks(ROOFS+FEET))/1.34]
    r=least_squares(residual,start,loss='soft_l1',f_scale=1.6)
    assert r.success
    return r.x


def junctions():
    from civicroads import Scene,Park,Terrain,Network,junction
    from geometry import mapxy
    s=Scene()
    roads=Network(s,Terrain(),Park(s))
    roads.roads()
    parts={p.key:p for p in s.parts}
    out=[junction(parts,mapxy(*PLAN[n]),['west_loop',name])
         for n,name in ((44,'south_gate_e'),(45,'south_gate_w'))]
    assert max(v['gap_m'] for v in out)<.0002
    assert max(v['surface_difference_m'] for v in out)<.005
    return out


def run(model,**kwargs):
    result=solve()
    expected=np.array([*BASE,HALF,W,D,TOP])
    assert np.allclose(result,expected,rtol=0.,atol=.001),result
    control=[('guard_'+str(i),'gate_46',v,q.tolist())
             for i,(v,q) in enumerate(zip(geometry(result),marks(ROOFS+FEET)))]
    from south_frame import MID
    corners=[(BASE[0]+k*MID,BASE[1]+a,.218)
             for a in (5.254,14.306,-10.111,-.696) for k in (-1,1)]
    # These eight tangent intersections are layout checks. They were used
    # to size the islands, and are not a second image or a blind validation.
    test=[('island_'+str(i),'gate_46',v,q.tolist())
          for i,(v,q) in enumerate(zip(corners,marks(GARDEN)))]
    views=assess(model,GATES[:1],POSE,[control],[test],CENTER,.296,**kwargs)
    return dict(booths=result.round(5).tolist(),views=views,junctions=junctions())


if __name__=='__main__':
    command(run)

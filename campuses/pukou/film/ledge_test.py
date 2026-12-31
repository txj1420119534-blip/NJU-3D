"""Reject invented stairs, mismatched surfaces and misplaced crossings."""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from ledge import inspect


def check():
    spec=(2.5,-73.9,-3.54,((7.54,.053),(6.077,.367),(3.811,.681),(2.356,.995)),.257)
    pts=np.array([[2.5,-73.9-r,-1.716] for r in (6.13,6.10,6.05,6.,3.85,3.80,3.77)])
    aim=pts+(0.,1.,0.)
    levels=-3.54+np.tile([.053,.053,.367,.367,.367,.681,.681],(3,1)).T
    surface=np.full((len(pts),3),"star_tile2")
    def run(p=pts,f=levels,m=surface,geometry=spec):
        return inspect(geometry,p,aim,np.arange(len(p)),f,m,.215)
    assert len(run()["crossings"])==6
    bad=surface.copy()
    bad[2,2]="concrete"
    extra=levels.copy()
    extra[3,0]+=.311
    inverted=levels.copy()
    inverted[5:,2]-=.628
    small=levels.copy()
    small[5:,1]-=.113
    shifted=levels.copy()
    shifted[2:5,1]+=.024
    x=pts.copy()
    x[:,0]+=.114
    tests=[dict(m=bad),dict(f=extra),dict(f=inverted),dict(f=small),dict(f=shifted),
           dict(p=pts+(0.,.07,0.)),dict(p=x),dict(geometry=(*spec[:2],-3.57,*spec[3:]))]
    for case in tests:
        try:run(**case)
        except ValueError:continue
        raise AssertionError("Accepted incorrect crossing "+str(case))
    print("Six stone contacts verified,",len(tests),"alterations rejected")


if __name__=="__main__":
    check()

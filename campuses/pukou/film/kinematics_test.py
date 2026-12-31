"""Check angular speeds in the viewer's linear eye/target interpolation."""
import unittest
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from kinematics import between,measure,reversals


class Intervals(unittest.TestCase):
    def test_quarter(self):
        # A straight interpolated chord turns fastest at its midpoint.
        r=between(np.array([[1.,0.,0.],[0.,1.,0.]]),11,8)
        self.assertAlmostEqual(r["frame"],11.5)
        self.assertAlmostEqual(r["peak_dps"],np.degrees(16.))
        self.assertAlmostEqual(r["minRange_m"],np.sqrt(.5))

    def test_random(self):
        # Compare with secant rates from dense interpolation, including
        # oblique views, azimuth wrap and unequal focus distances.
        v=np.random.default_rng(579).normal(size=(97,3))
        t=np.linspace(0.,1.,4097)[:,None]
        for a,b in zip(v,v[1:]):
            result=between(np.stack((a,b)),0,1)
            ray=a+(b-a)*t
            unit=ray/np.linalg.norm(ray,axis=1,keepdims=True)
            chord=np.linalg.norm(np.diff(unit,axis=0),axis=1)
            p=np.degrees(2.*np.arcsin(.5*max(chord)))*(len(t)-1)
            exact=result["peak_dps"]
            self.assertLessEqual(p,exact+1.e-8)
            self.assertGreater(p,exact*.995)

    def test_backtrack(self):
        # A steadily facing camera can still move backwards. Keep the
        # frame offset of a shot that begins partway through the file.
        x=np.arange(21,dtype=float)
        eye=np.zeros((len(x),3))
        eye[:,0]=10-np.abs(10-x)
        eye[:,2]=1.66+.04*x
        marks=reversals(eye,512,8)
        self.assertEqual([r["interval_frames"] for r in marks],[1,4,8])
        self.assertEqual(marks[0],dict(frame=522,interval_frames=1,
                                       degrees=180.,xy_m=[10.,0.]))
        # A right angle, a short pause and a vertical rise are allowed.
        eye[:,0]=np.minimum(x,7.)
        eye[:,1]=np.maximum(x-12.,0.)
        self.assertFalse(reversals(eye,512,8))

    def test_cut(self):
        def path(f):
            return dict(fps=8,frames=f,shots=[dict(first=0,count=2,key="a"),
                                             dict(first=2,count=2,key="b")])
        frames=[[0,0,0,x,0,0,23] for x in (1,1,-1,-1)]
        data=measure(path(frames))
        for shot in data["shots"]:
            self.assertEqual(shot["interpolated"]["peak_dps"],0.)
        frames[0][3]=-1.
        with self.assertRaisesRegex(ValueError,"coincides"):
            measure(path(frames))


if __name__=="__main__":
    unittest.main()

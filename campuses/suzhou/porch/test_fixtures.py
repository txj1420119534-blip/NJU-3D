"""Test mounts with identity placements and deliberately malformed casings."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
from fixtures import AXIS,COLOR,strips
from geometry import FACES


class Casing(unittest.TestCase):
    def setUp(self):
        self.v=np.array([[x,y,z] for z in [3.,3.065] for x,y in
                         [(0.,1.),(2.,1.),(2.,1.125),(0.,1.125)]])
        self.f=np.array(FACES)
        self.m=np.full(6,COLOR['light'])
        self.t=np.array([[0.,0.,0.,AXIS,1.]])

    def read(self):
        lamp,=strips('tianshu_read',1,(self.v,self.f,self.m,self.t))
        return lamp

    def test_placement(self):
        lamp=self.read()
        self.assertTrue(np.allclose(lamp['point'],[1.,1.0625,2.982]))
        self.assertTrue(np.allclose(lamp['span'],[1.94,.12125]))
        self.assertEqual(372.,lamp['watts'])

    def test_face_order(self):
        expected=self.read()
        self.f=np.roll(self.f[::-1],1,axis=1)
        self.assertEqual(expected,self.read())

    def test_missing_end(self):
        self.f[-1]=self.f[3]
        with self.assertRaises(ValueError):self.read()

    def test_bow_tie(self):
        self.f[0]=[0,2,3,1]
        with self.assertRaises(ValueError):self.read()

    def test_coincident_corners(self):
        self.v[0]=self.v[-1]
        with self.assertRaises(ValueError):self.read()

    def test_non_rectangular(self):
        self.v[2,0]-=.002
        with self.assertRaises(ValueError):self.read()

    def test_missing_surface(self):
        self.m[3]=COLOR['light']+1
        with self.assertRaises(ValueError):self.read()


if __name__=='__main__':
    unittest.main()

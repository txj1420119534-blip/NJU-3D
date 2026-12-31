"""Geometric checks for real level and section station conventions."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from cuts import triangles,slice_triangles,on_edge
from schedule import EDITIONS,planes,schedule,valid,to_local,to_world,project,unproject,aligned,building


class TestStation(unittest.TestCase):
    def setUp(self):
        self.vertices=np.array([[0.,0.,-1.],[4.,0.,-1.],[4.,3.,1.],[0.,3.,1.],
                                [1.,2.,0.],[2.,2.,0.],[1.5,1.,0.],[2.,3.,-.5]])
        self.quad=np.array([[0,1,2,3],[4,5,6,6],[7,4,5,5]])
        self.tri,self.face,self.side=triangles(self.quad)

    def test_split(self):
        self.assertEqual(self.tri.tolist(),[[0,1,2],[4,5,6],[7,4,5],[0,2,3]])
        self.assertEqual(self.face.tolist(),[0,1,2,0])
        self.assertEqual(self.side.tolist(),[0,0,0,1])

    def test_with_edge(self):
        uv,i=slice_triangles(self.vertices,self.tri,'z',0.)
        self.assertEqual(i.tolist(),[0,2,3])
        self.assertEqual(uv.tolist(),[[[4.,1.5],[2.,1.5]],[[1.,2.],[2.,2.]],[[2.,1.5],[0.,1.5]]])
        pts=unproject(uv,'z',0.)
        self.assertEqual(on_edge(pts,self.vertices,self.tri[i]),0.)
        pts[1,1,2]+=.3
        self.assertGreater(on_edge(pts,self.vertices,self.tri[i]),.29)

    def test_no_contact(self):
        for z in (-3.,-1.,1.01):
            self.assertEqual(slice_triangles(self.vertices,self.tri,'z',z),(None,None))
        self.assertEqual(slice_triangles(self.vertices,np.array([[4,0,1]]),'z',0.),(None,None))

    def test_north(self):
        p=np.array([[2.,9.,10.],[2.,-12.,5.]])
        uv=project(p,'x')
        self.assertEqual(uv.tolist(),[[-9.,10.],[12.,5.]])
        self.assertTrue(np.array_equal(p,unproject(uv,'x',2.)))
        for axis in ('x','y','z'):
            points=unproject(uv,axis,-4.765)
            self.assertTrue(np.array_equal(project(points,axis),uv))
        a=[-131.522,114.849,.75,.763]
        self.assertLess(np.max(np.abs(to_local(to_world(p,a),a)-p)),1.e-12)

    def test_oblique(self):
        spec=dict(axis='x',value=5.86,yaw=np.arctan(.60))
        uv=np.array([[0.,1.],[12.,2.3],[-21.,4.56]])
        xyz=building(uv,spec)
        self.assertLess(np.max(abs((xyz[:,0]+.6*xyz[:,1])/np.hypot(1,.6)-5.86)),1.e-12)
        self.assertGreater(xyz[1,0],xyz[0,0])
        self.assertLess(xyz[1,1],xyz[0,1])
        self.assertLess(np.max(abs(project(aligned(xyz,spec),'x')-uv)),1.e-12)

    def test_editions(self):
        for n,(version,keys) in zip((35,48),EDITIONS.items(),strict=True):
            rows=[dict(code=c,asset=k,axis=a) for c,k,a in schedule(version)]
            j=dict(unit='m',assets=dict.fromkeys(keys),version=version,slices=rows)
            self.assertTrue(valid(j))
            self.assertEqual(n,len(rows))
            self.assertFalse(valid(dict(j,unit='mm')))
            self.assertFalse(valid(dict(j,slices=rows[1:])))
            self.assertFalse(valid(dict(j,slices=rows[:-1]+[rows[0]])))
            self.assertFalse(valid(dict(j,slices=[dict(rows[0],axis='x')]+rows[1:])))
            self.assertFalse(valid(dict(j,slices=rows[:-1]+[dict(rows[-1],asset='nanyong')])))
            self.assertFalse(valid(dict(j,version='SZ01-cuts/0')))

    def test_entrance(self):
        meta=dict(lifts=[],porch=dict(levels_m=[.038,4.62,9.425],
                 garden=dict(connection=dict(level_m=5.21))))
        for key,levels in [('tianshu',[.031,5.21,10.89]),('wenzheng',[.038,4.62])]:
            rows=list(planes(key,meta))
            self.assertEqual([r['base'] for r in rows if r['axis']=='z'],levels)
            self.assertEqual(len(rows)-len(levels),4)
            self.assertEqual([r['axis'] for r in rows[-4:]],['x','x','y','y'])
            for r in rows:
                uv=np.array([[7.,3.2],[-28.,6.7]])
                np.testing.assert_allclose(project(building(uv,r),r['axis']),uv)


if __name__=='__main__':unittest.main()

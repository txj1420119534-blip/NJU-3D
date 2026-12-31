"""Regression cases for the three-dimensional stair trace in the atlas."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from entry_trace import split_levels


class StairProfile(unittest.TestCase):
    def setUp(self):
        self.slices=[dict(z=z,label=str(i)+'F') for i,z in enumerate([0,.48,.96],1)]
        self.points=np.c_[np.arange(11)*.12,np.zeros(11),
                          [0,.16,.32,.48,.64,.80,.96,.80,.64,.48,.48]]
        self.walk=dict(key='x',stairs=True,metres=1.2,levels=[1,2,3,2])

    def test_revisit(self):
        result=split_levels(self.walk,self.slices,self.points)
        cuts=result['sections']
        self.assertEqual([(s['first'],s['last']) for s in cuts],[(0,2),(2,5),(5,8),(8,10)])
        self.assertEqual([s['label'] for s in cuts],['1F','2F','3F','2F'])
        self.assertAlmostEqual(result['trace'][-1][0],1.2,places=6)
        self.assertEqual(result['trace'][6], [0.72,0.72,0.,.96])
        self.assertEqual(result['stops'],[])

    def test_level(self):
        self.points[:,2]=.48
        result=split_levels(dict(self.walk,stairs=False,levels=[2]),self.slices,self.points)
        self.assertEqual(result['sections'],[dict(first=0,last=10,label='2F')])

    def test_wrong_floor_or_data(self):
        for update in [dict(stairs=False),dict(levels=[1,2,3]),dict(metres=123)]:
            with self.subTest(update=update),self.assertRaises(ValueError):
                split_levels(dict(self.walk,**update),self.slices,self.points)
        for fields in [{(3,2):.54},{(3,0):.24},{(4,1):1.0},{(0,1):np.nan}]:
            points=self.points.copy()
            for k,v in fields.items():points[k]=v
            with self.subTest(fields=fields),self.assertRaises(ValueError):
                split_levels(self.walk,self.slices,points)

    def test_layer_order(self):
        with self.assertRaises(ValueError):
            split_levels(self.walk,self.slices[::-1],self.points)
        with self.assertRaises(ValueError):
            split_levels(self.walk,[self.slices[0],self.slices[2]],self.points)


if __name__=='__main__':unittest.main()

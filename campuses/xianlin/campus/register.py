"""Adapt the two classroom groups and the museum to the finished site levels.

Conference measurement already includes its survey datum (-0.057 m).
Teaching cameras and walkthrough are in the corresponding collection frame.
"""
from pathlib import Path
import argparse
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ground import read,write


def shift(frame,z):
    return dict(frame,**{a:[*frame[a][:2],frame[a][2]+z] for a in ('eye','aim')})


def register(grid,lens,museum,views,tour):
    grade=read(grid/'pads.json')['levels']
    calibrate=read(lens)
    cameras={k:shift(v,grade['conference']+.057) for k,v in read(museum).items()}
    for k,v in calibrate['cameras'].items():
        root=v['collection'].removeprefix('xl_hero_')
        f=shift(v,grade[root])
        if k in ('lecture','lectern','middle','hall','booths'):
            f.update(mood='day',ev=1.11)
        if k=='portico':
            f.update(mood='day',ev=.74)
        cameras['Teach_'+k]=f
    write(views,cameras)
    walk=calibrate['walk']
    z=grade[walk['collection'].removeprefix('xl_hero_')]
    write(tour,{**walk,'frames':[shift(f,z) for f in walk['frames']]})
    print(len(cameras),'views and',len(walk['frames']),'poses')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('grid','lens','museum','views','tour'):
        p.add_argument(name,type=Path)
    args=p.parse_args()
    register(**vars(args))

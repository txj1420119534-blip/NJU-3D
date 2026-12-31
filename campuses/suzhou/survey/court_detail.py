"""West facing return and a narrower visible end to the planted well.

All dimensions in Nanyong axes. Keep the daylight gap between the
mullions, the open west threshold and the existing roof soffit. The
height read in the photograph is a transom, not an extra floor.
"""
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import court_lower as old
from court_lower import (N,S,OLD,WEST,CROSS,FRONT,LEDGE,WALK,HALL,SILL,
                         constant,edge,xyz,blank,extract,trim,join,C,require)
from court_section import NORTH,LEVELS,HEADER,LIP_D
from facade import glazed
from slot_form import PARAM

W,E=NORTH
CAP,TRANSOM,MIDDLE,SHADE=LEVELS
SLAB='nanyong_slabs'
BLEND=S-(E-PARAM[0]+.212)*PARAM[4]/PARAM[3]
BASE=6.407


def interior_edge(d):return min(E,edge(d))


def opening():
    return sh.Polygon([(W,-FRONT),(E,-FRONT),(E,-BLEND),
                       (edge(LEDGE),-LEDGE),(W,-LEDGE)])


def recess(source):
    v,f,m,t=source
    faces=np.arange(36,42)
    oldbox=v[f[faces]]
    expected=[[-22.37,-130.2,4.94],[-13.25,-4.2,5.25]]
    require(len(f)==1338 and np.all(m[faces]==C['walk']) and
            np.allclose([oldbox.min((0,1)),oldbox.max((0,1))],expected),'gallery rectangle')
    keep=np.ones(len(f),bool)
    keep[faces]=False
    plate=blank(SLAB)
    before=sh.box(-22.37,-130.2,WEST,-4.2)
    notch=sh.box(W,-LEDGE,WEST,-FRONT)
    shape=before.difference(notch)
    xyz(plate,'walk',shape,constant(4.94),constant(SILL))
    plate.wall('anodized',(W-.014,-FRONT),(W-.014,-LEDGE),4.909,5.249,.074)
    return join(trim(source,keep),extract(plate)),dict(notch=notch.area,plate=shape.area)


def strip(source):
    v,f,m,t=source
    original=blank(HALL)
    for a,b in ((96.,101.17),(105.23,122.)):
        glazed(original,(-13.05,-a),(-13.05,-b),0,5.09,1.67,'clear','steel',cross=1)
    p,h,k,_=extract(original)
    indices=np.arange(1236,1236+len(k))
    require(len(k)==138 and np.array_equal(p[h],v[f[indices]]) and
            np.array_equal(k,m[indices]),'original west glass')
    # Recover the exact current attachment and the previous free floor.
    last=blank(HALL)
    old.shelf(last)
    old.return_walls(last)
    old.planted(last)
    a,b,c,_=extract(last)
    start=len(f)-len(c)
    require(start==2882 and np.array_equal(c,m[start:]) and
            np.array_equal(a[b],v[f[start:]]),'attached court')
    keep=np.arange(len(f))<start
    keep[indices]=False
    return trim(source,keep)


def link(m):
    # The rear part remains a cover over the cross path from the west.
    north=sh.Polygon([(WEST,-CROSS),(WEST,-FRONT),(edge(FRONT),-FRONT),
                      (edge(N),-N),(OLD,-N),(OLD,-CROSS)])
    xyz(m,'ivory',north,constant(BASE),constant(CAP-.093))
    xyz(m,'joint',north,constant(CAP-.094),constant(CAP))
    m.slab('joint',W,-FRONT,WEST,-CROSS,CAP-.095,CAP)
    for x in np.linspace(W+.337,E-.337,7):
        m.box('alum',x,-93.909,CAP+.004,.013,4.245,.012)
    for d in (92.71,95.32):
        m.beam('light',(WEST+.2,-d,BASE-.016),(edge(d)-.2,-d,BASE-.016),.044,.04)
    m.wall('charcoal',(W,-FRONT),(edge(FRONT),-FRONT),TRANSOM,BASE+.161,.164)
    m.wall('steel',(W,-FRONT),(edge(FRONT),-FRONT),CAP-.141,CAP,.192)
    for z in (BASE+.125,CAP-.025):
        m.beam('alum',(W,-FRONT-.099,z),(edge(FRONT),-FRONT-.099,z),.027,.029)
    # Shading reveals below the horizontal header. The four thinner
    # horizontal elements stop at the jambs. They never cross a walkway.
    old.curtain(m,(W,-FRONT),(E,-FRONT),(.063,1.036,SHADE,MIDDLE,TRANSOM),6)
    for z,w,h in [(SHADE,.113,.158),(MIDDLE,.101,.088),(TRANSOM,.128,.103)]:
        m.beam('iron',(W,-FRONT-.061,z),(E,-FRONT-.061,z),w,h)
    for i in range(4):
        z=SHADE+.21+i*.259
        m.beam('steel',(W,-FRONT-.088,z),(E,-FRONT-.088,z),.021,.022)
    for x in np.linspace(W+.11,E-.11,7):
        m.box('anodized',x,-FRONT-.009,1.413,.043,.066,2.752)
    m.wall('anodized',(E,-FRONT),(edge(FRONT),-FRONT),5.066,TRANSOM,.157)
    m.box('iron',E,-FRONT,CAP*.5,.145,.168,CAP)
    m.beam('light',(W+.019,-FRONT+.21,BASE-.031),(E-.01,-FRONT+.21,BASE-.031),.071,.043)
    return float(north.area+(WEST-W)*(FRONT-CROSS))


def sill(m):
    # The glazing continues in a straight line until it meets the folded
    # face. Carry the offset on a separate tapering soffit at sill level.
    offset=sh.Polygon([(E,-FRONT),(E,-BLEND),(edge(FRONT),-FRONT)])
    xyz(m,'anodized',offset,constant(5.012),constant(5.248))
    m.wall('iron',(E,-FRONT),(E,-BLEND),4.886,5.276,.148)
    m.beam('light',(E+.22,-FRONT+.007,4.987),(E+.22,-BLEND+1.3,4.987),.056,.032)
    m.wall('steel',(W,-FRONT),(W,-LEDGE),4.904,5.249,.122)
    # Transverse head at the bed, with the previously modelled low guard.
    m.beam('alum',(W,-LIP_D,HEADER),(E,-LIP_D,HEADER),.126,.113)
    for x in np.linspace(W+.025,E-.025,5):
        m.box('steel',x,-LIP_D,(HEADER+1.104)/2,.068,.094,HEADER-1.104)
    # Back to the opaque south part and the protected edge on level 2.
    platform=old.outline(LEDGE,S)
    xyz(m,'ivory',platform,constant(4.885),constant(SILL))
    d=LEDGE+.045
    x=edge(d)-.068
    m.beam('iron',(x,-d,5.126),(W,-d,5.126),.134,.207)
    m.rail((x,-d-.076,SILL),(W+.034,-d-.076,SILL),1.082,1.6,glass=True)
    return dict(reveal=offset.area,platform=platform.area)


def glazing(m):
    levels=(.059,1.022,3.28,4.948)
    old.curtain(m,(W,-FRONT),(W,-WALK[0]),levels,4)
    old.curtain(m,(W,-WALK[1]),(W,-LEDGE),levels,3)
    old.curtain(m,(W,-LEDGE),(-13.05,-LEDGE),levels,1)
    glazed(m,(-13.05,-LEDGE),(-13.05,-122.),0,5.09,1.67,'clear','steel',cross=1)
    m.wall('iron',(W,-WALK[0]),(W,-WALK[1]),3.854,4.938,.156)
    a,b=WALK
    c=(a+b)*.5
    p,q=c-.759,c+.759
    require(p-a>1. and BLEND-q>.7,'door returns')
    old.curtain(m,(E,-FRONT),(E,-a),levels,4,True)
    old.curtain(m,(E,-a),(E,-p),levels,1,True)
    old.curtain(m,(E,-p),(E,-q),levels,1,True,0)
    old.curtain(m,(E,-q),(E,-BLEND),levels,1,True)
    old.curtain(m,(E,-BLEND),(edge(LEDGE),-LEDGE),levels,3,True)
    for d in [FRONT,BLEND,LEDGE]:
        m.box('iron',interior_edge(d),-d,2.488,.074,.131,4.968)
    # Keep the original guard continuous up to the new stanchion.
    m.rail((W+.036,-LIP_D,0.),(-12.983,-LIP_D,0.),1.118,1.,glass=True)
    for u,v,w in [(W,edge(LEDGE),LEDGE),(-13.047,edge(S),S)]:
        old.curtain(m,(u,-w),(v,-w),(.066,1.073,3.28,4.881),4 if w==LEDGE else 3,
                    False,None if w==LEDGE else 1)
    m.beam('iron',(W,-LEDGE,4.845),(edge(LEDGE),-LEDGE,4.845),.24,.155)
    # Weather seal where the two west glass systems meet.
    m.wall('steel',(W,-FRONT),(-13.05,-FRONT),4.962,5.24,.14)
    return [p,q]


def revise(source):
    m=blank(HALL)
    north=link(m)
    profile=sill(m)
    door=glazing(m)
    with patch.object(old,'edge',interior_edge):
        old.planted(m)
    # Adjacent panels on the same line share their end mullions.
    row=extract(m)
    v,f,mat,t=row
    marks=np.column_stack((v[f].reshape(len(f),-1),mat))
    _,ids=np.unique(marks,axis=0,return_index=True)
    keep=np.zeros(len(f),bool)
    keep[ids]=True
    stats=dict(north=north,door=door,cut=opening().area,shelf=profile,shared=len(f)-len(ids))
    return join(strip(source),trim(row,keep)),stats

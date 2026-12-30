"""New garden assembly on the north-west side of the office courtyard."""
from math import pi,sin,cos
import numpy as np
import shapely as sh
from contour import extrude
from geometry import rotate,GRID
from violet_frame import (HALL,TOWER,STEPS,DOOR,ORIGIN,Z,XW,hall,WALK_IN,WALK_OUT,
                          FRONT,COURT,NORTH,BEND,WEST)
from violet_walls import part,boundary
from violet_roof import chamber,wings,pavilion

DOMAIN=sh.Polygon([(-66.81,-1.12),(-40.686,-1.12),(-40.686,14.66),(-27.51,14.66),
                   (-27.51,23.171),(-9.17,23.171),(-9.17,42.015),(7.6,42.015),
                   (10.519,49.5),(12.16,58.071),(10.348,66.122),(6.724,72.582),
                   (-3.146,71.826),(-48.167,54.251),(-66.81,53.448)])
ALL=[WALK_IN,WALK_OUT,FRONT,COURT,NORTH,BEND,WEST]


def build(s):
    boundary(s)
    chamber(s)
    pavilion(s)
    wings(s)
    m=part(s,'violet_path','小院、砖道、堂前台阶与后场')
    paths=sh.union_all([sh.LineString(r).buffer(w,quad_segs=5) for r,w in
                      zip(ALL,[1.376,1.471,1.134,1.018,1.064,1.113,1.257])])
    pads=[sh.box(-66.335,DOOR-3.54,-54.036,DOOR+3.62),sh.box(-5.657,40.92,5.639,47.46),
          sh.Polygon([hall(i,j)[:2] for i,j in [(-6.24,-6.876),(6.24,-6.876),
                                                 (6.24,6.974),(-6.24,6.974)]]),
          sh.box(-23.648,43.584,-18.442,49.287),
          sh.box(-54.187,27.842,-45.632,36.084),
          sh.LineString([(-55.63,13.465),(-51.781,15.847),(-50.764,21.632),
                         (-47.839,27.585)]).buffer(2.884,quad_segs=7)]
    deck=sh.union_all([paths,*pads])
    # Set the foot of the west entrance flush with the existing approach.
    deck=deck.difference(sh.box(-71.,DOOR-2.862,-65.5,DOOR+2.862))
    slab=deck.buffer(.236,quad_segs=4).difference(deck)
    slab=slab.difference(sh.box(-71.,DOOR-2.871,-65.3,DOOR+2.871))
    extrude(m,'stone',deck,-.198,Z,edge='base')
    extrude(m,'grey_tile',slab,-.184,Z+.006)
    m.inclined('step',[(-69.844,DOOR-2.864),(-65.452,DOOR-2.864),
                       (-65.452,DOOR+2.864),(-69.844,DOOR+2.864)],
               [-.041,Z,Z,-.041],.192)
    for j in range(-8,9):
        m.box('dust',-60.044,DOOR+j*.411,Z+.0005,8.98,.018,.006)
    for j in range(10):
        m.box('dust',-64.157+j*.893,DOOR,Z+.001,.018,6.581,.005)
    for k in (-1,1):
        m.wall('slate',(-66.16,DOOR+k*2.384),(-55.314,DOOR+k*2.384),Z,Z+.004,.264)
        for j in range(22):
            m.box('stone',-54.023+j*.396,27.976 if k>0 else 35.981,Z+.006,
                  .373,.127,.019)
    for x,y in [(-48.566,31.491),(-58.169,13.467),(-29.694,33.28),(-20.122,46.87)]:
        m.cylinder('slate',x,y,Z-.02,Z+.004,1.16,32)
        m.cylinder('stone',x,y,Z+.003,Z+.006,1.047,32)
        for j in range(8):
            a=j*pi/4
            m.box('grey_tile',x+.665*cos(a),y+.665*sin(a),Z+.009,.427,.131,.01,a)
    s.meta['violet']=dict(centre=ORIGIN,x=XW,y=DOOR,level=Z,hall=HALL,pavilion=TOWER,
                          steps=STEPS,paved_m2=deck.area,path_m=[sh.LineString(p).length for p in ALL])
    return deck


def protect(s,park):
    """Keep identical sampling outside the revised plot."""
    shape=DOMAIN.buffer(1.172)
    stats={}
    for name,p in park.kind.items():
        kind=('tree' if name.startswith('leaf_') else 'shrub' if name.startswith('shrub_') else
              'human' if name.startswith('person_') else 'light' if name=='light' else '')
        if not kind or not p.transforms:continue
        xy=np.asarray(p.transforms)[:,:2]
        x,y=rotate(*(xy-ORIGIN).T,-GRID)
        ids=sh.contains_xy(shape,x,y)
        if np.any(ids):
            p.transforms[:]=[t for t,take in zip(p.transforms,ids) if not take]
            park.count[kind]-=int(ids.sum())
            stats[name]=int(ids.sum())
    s.meta['violet']['moved']=stats


def finish(s,t,park,plant):
    import violet_garden as scenery
    paved=build(s)
    scenery.stone_pile(s)
    garden=scenery.court(s,paved)
    if plant:
        protect(s,park)
        scenery.plant(s,park,garden,paved)

"""Jinling Avenue and the secondary lanes by the tree nursery.

Do not replace the existing joins at the clinic, sports courts or north
gate. All new ribbons are clipped to the actual terrain triangles. Widths
and slab seams are estimates from the university tour.
"""
from math import hypot

import shapely as sh

from ribbons import lane,cover
import yun as u
import yun_lane as a


def middle():
    return sh.LineString(a.JINLING).buffer(a.WIDTH/2,cap_style="flat").union(a.pocket())


def openings():
    return sh.union_all([a.court().buffer(a.WIDTH_IN/2+.61),
                         a.north().buffer(2.76),a.join().buffer(3.37)])


def tie(xy,h):
    """Ease the 10 mm difference only beyond the avenue junction."""
    import numpy as np
    u=np.clip((-622.-xy[:,0])/14.,0.,1.)
    return h+(a.OFFSET-.067)*u*u*(3.-2.*u)


def seams(s,route,lane_area):
    # Transverse slab joints meet two continuous construction seams.
    # The short white line on the west side stops as the road curves.
    lines=[]
    for d in (1.639,-1.639):
        lines.append(route.offset_curve(d).buffer(.017,cap_style="flat"))
    for k in range(40):
        t=(k+.439)*route.length/40.
        m=route.interpolate(t)
        v=route.interpolate(t-.317)
        h=hypot(m.x-v.x,m.y-v.y)/5.233
        x,y=(m.y-v.y)/h,(v.x-m.x)/h
        lines.append(sh.LineString([(m.x+x,m.y+y),(m.x-x,m.y-y)]).buffer(.018,cap_style="flat"))
    cover(s,s.grades,sh.union_all(lines).intersection(lane_area),"cool",
          a.OFFSET+.0037,skirt=False)
    white=sh.LineString(a.JINLING[:6]).offset_curve(3.236).buffer(.053,cap_style="flat")
    cover(s,s.grades,white,"paint",a.OFFSET+.0053,skirt=False)


def avenue(s,north,tail,entries):
    knots=[north,(-655.,94.),*a.JINLING,*tail]
    lane(s,"金陵大道",sh.LineString(knots),a.WIDTH)
    # Reuse both existing strips up to the start of the bend.
    for r in (knots[:3],[a.JINLING[-1],*tail]):
        s.road("金陵大道",r,a.WIDTH,record=False,offset=a.OFFSET,openings=entries)
    route=sh.LineString(a.JINLING)
    top=middle()
    # Trim only the sides, leaving the two tangential ties open.
    lip=top.difference(top.buffer(-.207)).difference(openings())
    ends=sh.MultiPoint([a.JINLING[0],a.JINLING[-1]]).buffer(5.52)
    lip=lip.difference(ends)
    s.reserve.append(a.pocket().buffer(.862))
    cover(s,s.p,top,"concrete",a.OFFSET)
    cover(s,s.grades,lip,"edge",a.OFFSET+.029)
    seams(s,route,top)


def pads():
    """Return one navigable surface and a list of individual lane axes."""
    core=a.court()
    north=a.north()
    garden=a.garden()
    rows=[("云湖公寓院路",core,a.WIDTH_IN),
          ("云湖公寓楼间路",a.corridor(),3.762),
          ("苗圃南路",north,4.71),("苗圃西路",a.spur(),3.231),
          ("苗圃支路",garden,3.284)]
    paved=[]
    for _,r,w in rows:
        paved.append(r.buffer(w/2))
    # Short concrete parking strips, parallel to the road. Keep all
    # entrances clear and provide the turning heads seen in 3-05.
    for x0,x1,side in a.BAYS:
        pts=[(x,a.yn(x)) for x in (x0,x1)]
        edge=[(x,y+side*a.BAY_EDGE) for x,y in pts]
        paved.append(sh.Polygon([*pts,*edge[::-1]]))
    paved.extend((sh.box(-773.36,167.873,-767.953,184.374),
                  sh.box(-669.776,171.123,-655.373,184.412),
                  sh.box(-659.65,149.827,-654.571,171.421),
                  sh.box(-788.452,241.966,-784.266,263.53)))
    # Soften the tight inside corners at path junctions.
    shape=sh.union_all(paved).buffer(.678,quad_segs=4).buffer(-.678,quad_segs=4)
    return shape,rows


def footways():
    """Access to the four entrance doors, separate from parking."""
    flanks=[]
    for num in u.NUMBERS:
        x,y,_,h=a.portal(num)
        r=sh.LineString([(x,y),(x,a.yn(x))])
        flanks.append(r.buffer(1.894,cap_style="flat"))
        flanks.append(sh.box(x-3.023,min(y,y-3.648*h),x+3.023,max(y,y-3.648*h)))
    # An apron on the west side, separate from the carriageway.
    flanks.append(sh.box(-772.266,177.142,-769.915,218.672))
    flanks.append(sh.box(-773.344,167.508,-769.924,177.212))
    # Narrow approach to the little annex indicated on the map.
    flanks.append(sh.LineString([(-703.122,282.339),(-690.111,283.557)]).buffer(
        1.168,cap_style="flat"))
    return sh.union_all(flanks)


def paving(s):
    import yun_steps
    shape,rows=pads()
    for name,r,w in rows:lane(s,name,r,w)
    approach=footways()
    avenue_surface=middle()
    s.c.yun=yun_steps.guide(avenue_surface,shape,approach)
    top=shape.difference(avenue_surface)
    walk=approach.difference(shape)
    lip=shape.difference(shape.buffer(-.173)).difference(
        sh.union_all([approach.buffer(.267),middle().buffer(.17),*[
            r.buffer(w) for _,r,w in rows[3:]]]))
    s.reserve.append(sh.union_all([top,walk]).buffer(.663))
    cover(s,s.p,top,"service",a.COURT)
    cover(s,s.paths,walk,"light_walk",a.WALK)
    cover(s,s.grades,lip,"edge",a.COURT+.023)
    # In 3-05 the cars stand partly on the road itself. Keep a single
    # narrow through lane. Light concrete joints are illustrative.
    stripes=[]
    for x0,x1,side in a.BAYS:
        n=round((x1-x0)/6.33)
        for j in range(n+1):
            x=x0+.291+(x1-x0-.582)*j/n
            y=a.yn(x)
            stripes.append(sh.LineString([(x,y+side*1.657),(x,y+side*3.587)]))
    cover(s,s.grades,sh.union_all(stripes).buffer(.017,quad_segs=2),
          "cool",a.COURT+.0037,skirt=False)


def cameras(c,s):
    for name,label,x,y,u,v,h,lens in [
        ("JinBend","校医院前向北",-654.048,105.376,-646.888,149.27,5.7,32),
        ("JinWalk","弯道西侧",-653.978,137.971,-647.236,165.625,7.7,23),
        ("JinCourt","从金陵大道望向院路",-635.251,173.832,-683.93,173.355,6.48,26),
        ("JinShed","西端附房与车位",-750.239,173.883,-774.216,176.645,4.65,28),
        ("JinNursery","苗圃与北侧回路",-703.28,222.074,-735.463,217.947,6.44,26),
        ("JinRise","向东看金陵大道高处",-651.301,216.073,-615.954,214.042,5.69,35)]:
        c.camera(name,"云湖北 · "+label,(x,y,s.z(x,y)+1.74),(u,v,h),lens)

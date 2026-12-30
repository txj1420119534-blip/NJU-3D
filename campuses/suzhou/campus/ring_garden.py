"""Planting, staggered walks and low walls between the labs and south loop."""
from math import cos,sin,atan2,pi
from ring_frame import point,AX,TURN,LANE,GREEN,RED
from three import cover

GREENS=[(-270.18,-18.81,-255.017,-12.782),(-242.331,-33.627,-231.982,-27.076),
        (-241.819,-19.142,-225.96,-13.117),(-202.419,-25.438,-197.875,-13.85),
        (-183.242,-35.434,-167.648,-28.513),(-167.271,-22.31,-155.543,-15.342),
        (-146.225,-35.123,-141.128,-20.117),(-34.135,-27.214,-27.518,-18.243),
        (-14.358,-31.341,1.738,-25.379),(9.223,-29.529,22.783,-23.112),
        (33.121,-31.711,46.511,-24.077),(53.663,-32.914,68.133,-27.061),
        (57.674,-18.611,70.137,-16.379),(97.03,-32.517,111.653,-27.642)]


def build(s):
    p=s.part('09_roads','ring_plaza','西区环路内侧 · 两座科研楼前庭',point(0.,0.,0.),AX)
    def path(x,y,u,v,h=.043,k='walk'):
        p.slab(k,x,y,u,v,-.137,h)
        cover(s,p,x,y,u,v)
    path(-277.82,-10.974,-125.745,-7.051,.044)
    path(-294.384,-11.217,-287.229,-7.174,.04)
    path(-322.304,-7.748,-286.854,4.242,.038)
    path(-272.017,-12.831,-264.328,4.521,.043)
    path(-272.614,-25.164,-270.127,-9.348,.04,'step')
    path(-272.616,-25.159,-247.171,-22.683,.039)
    path(-250.694,-23.785,-247.178,-9.046,.041)
    path(-250.123,-24.764,-218.615,-21.316,.042)
    path(-221.513,-35.279,-218.66,-9.316,.043)
    path(-231.451,-11.913,-211.627,-7.47,.047)
    path(-207.315,-36.158,-204.612,-10.232,.043)
    path(-206.981,-37.281,-190.774,-34.668,.039)
    path(-193.663,-35.118,-190.288,-9.668,.04)
    path(-192.017,-26.673,-148.818,-23.041,.044)
    path(-153.234,-25.713,-149.871,-7.875,.042)
    path(-151.331,-11.173,-135.319,-5.971,.043)
    path(-44.182,-15.411,76.071,-11.536,.04)
    path(-22.031,-15.241,-18.609,-7.412,.04)
    path(1.328,-33.279,4.514,-13.166,.042)
    path(-19.378,-21.625,3.524,-18.647,.038)
    path(-20.316,-20.831,-17.176,-12.936,.042)
    path(1.322,-35.667,29.721,-32.334,.039)
    path(13.657,-22.626,29.814,-19.572,.043)
    path(26.186,-34.137,29.877,-7.216,.046)
    path(27.051,-22.811,58.418,-19.427,.047)
    path(55.313,-22.535,58.414,-10.709,.041)
    path(71.812,-15.34,76.339,-7.331,.042)
    path(85.823,-15.413,136.489,-6.962,.038)
    path(123.172,-23.421,135.72,-14.936,.039)
    path(125.123,-15.323,136.769,-5.781,.043)
    # Small grooves, kept shallower than the lip of either crossing.
    for a,b,y in [(-275.,-132.13,-9.016),(-37.,71.884,-13.489)]:
        for j in range(int((b-a)/3.126)):
            x=a+j*3.126
            p.box('lab_ash',x,y,.044,.022,3.681,.008)
        for k in (-1,1):
            p.box('marl',(a+b)/2,y+k*1.801,.045,b-a,.126,.007)
    for j,(x,y,u,v) in enumerate(GREENS):
        cover(s,p,x,y,u,v)
        p.slab('stone',x,y,u,v,-.17,.172)
        p.slab('meadow',x+.219,y+.226,u-.182,v-.208,.134,.204)
        if u-x>9.:
            p.slab('fern',x+.254,y+.282,u-.25,y+.796,.197,.509)
            p.slab('fern',x+.288,y+.746,x+.745,v-.253,.19,.457)
            p.slab('teak',x+2.54,v-.848,x+5.612,v+.012,.19,.453)
            for i in range(6):
                p.box('cedar',x+4.047,v-.796+i*.142,.482,3.214,.121,.071)
    # The planted embankment between the loop and the Taihu avenue.
    for a,b,x in [(-318.9,-139.82,-211.5),(-18.12,124.513,68.621)]:
        for i in range(6):
            q=(b-a)*i/6+a
            y=-69.39-7.664*cos(.014*(q-x))
            p.box('fern',q+.491*(b-a)/6,y,.178,(b-a)/6-.977,1.617,.582)
    return p


def planting(s,park,net):
    """Hand-placed clusters and alternating lamps after the shared scatter."""
    import shapely as sh
    from ring_road import BASE,ROT
    m=next(p for p in s.parts if p.key=='ring_plaza')
    for j,(x,y,u,v) in enumerate(GREENS):
        n=2 if u-x>7. else 1
        for i in range(n):
            a=x+(i+.57)*(u-x)/n
            r=y+(v-y)*(.54+.084*sin(3.27*j+i))
            park.local(m,'tree',a,r,.218,.372*j+i,k=.74+.219*((j+2*i)%4)/3.,
                       conf=(j+2*i)%5,mode='sapling')
            if v-y<3.1:continue
            for k in range(3):
                park.local(m,'shrub',a+.813*k-1.171,r-1.602,.196,.294*j,
                           k=.714+.071*k,conf=k,mode='spec')
    for i,(x,y) in enumerate([(-311.431,-19.442),(-300.014,-15.32),(-294.019,-19.111),
                  (-267.143,-27.35),(-258.142,-17.116),(-246.314,-33.02),
                  (-222.691,-31.631),(-201.22,-31.596),(-195.229,-29.145),
                  (-187.781,-13.864),(-178.033,-15.138),(-174.492,-34.011),
                  (-157.324,-29.284),(-137.13,-16.539),(-131.876,-31.51),
                  (-36.528,-36.43),(-22.116,-30.442),(-12.194,-39.496),(-3.114,-38.086),
                  (13.978,-39.037),(25.914,-38.874),(48.117,-38.227),(53.722,-37.415),
                  (68.432,-38.081),(89.029,-34.515),(120.317,-29.817),(142.407,-13.857)]):
        park.local(m,'tree',x,y,-.087,.716*i,k=.763+.04*(i%7),conf=(2*i+1)%5,mode='sapling')
    road=next(g for name,g,*_ in net.routes if name=='west_loop')
    path=sh.transform(road,lambda q:(q-BASE)@ROT)
    reserve_row(s,park,path,m)
    for i,a in enumerate([-328.432,-299.21,-269.5,-238.75,-224.15,-193.486,-165.23,
                          -136.27,-31.54,-3.76,24.039,52.23,67.35,96.378,123.51,151.678,
                          178.8,199.783,212.436]):
        q=path.intersection(sh.LineString([(a,-83.),(a,48.)]))
        if q.geom_type!='Point' or q.is_empty:raise ValueError((a,q))
        t=path.project(q)
        u=path.interpolate(t+.649)
        b=atan2(u.y-q.y,u.x-q.x)
        side=1 if i%2 else -1
        d=4.882*side
        park.local(m,'light',a-d*sin(b),q.y+d*cos(b),.029,b-side*pi/2,k=1.318)
    for i,(x,y) in enumerate([(-268.61,-10.432),(-246.752,-9.881),(-186.352,-24.112),
                               (-176.831,-25.635),(-133.655,-9.279),(17.13,-14.126),
                               (35.38,-21.178),(56.282,-21.22),(60.4,-12.681),
                               (88.171,-12.971),(114.854,-9.387)]):
        park.local(m,'human',x,y,.039,2.37*i,conf=(i*3)%8)
    for x,y,a in [(-243.841,-17.18,pi),(-165.33,-28.811,0.),(33.12,-33.976,pi),
                  (15.022,-39.071,0.),(-298.213,-6.721,0.)]:
        park.local(m,'bench',x,y,-.087 if y<-11. else .038,a)

def reserve_row(s,park,path,m):
    """Resample both sides of the new arc without changing remote tree draws."""
    import numpy as np
    import shapely as sh
    from scipy.spatial import cKDTree
    from ring_road import BASE,ROT
    from terrain import GRADE
    blocked=sh.union_all([sh.Polygon(a) for key,a in s.coverage
                          if key.startswith(('ring_','research_','link_west_loop','gate_46'))])
    blocked=sh.transform(blocked,lambda pts:(pts-BASE)@ROT).buffer(.82,quad_segs=3)
    sh.prepare(blocked)
    trees=cKDTree([(x,y) for key,obj in park.kind.items()
                   if key.startswith(('leaf_','light')) for x,y,*_ in obj.transforms])
    placed=0
    for i,r in enumerate(np.arange(-331.42,181.3,8.634)):
        if -134.<r<-34. or abs(r-LANE)<7.113 or abs(r-TURN)<6.72:continue
        pt=path.intersection(sh.LineString([(r,-78.),(r,22.)]))
        if pt.is_empty or pt.geom_type!='Point':continue
        u=path.interpolate(path.project(pt)+.581)
        a=atan2(u.y-pt.y,u.x-pt.x)
        for k in (-1,1):
            if k<0 and i%4==2:continue
            d=k*(7.46+.31*cos(i*3.454))
            x,y=r-d*sin(a),pt.y+d*cos(a)
            if sh.contains_xy(blocked,x,y) or trees.query(point(x,y,0.)[:2])[0]<3.433:continue
            park.local(m,'tree',x,y,GRADE+.019,a+i*.781,k=.913+.279*sin(1.261*i)**2,
                       conf=int(i+k)%5,mode='sapling')
            if i%2:
                park.local(m,'shrub',x-.82,y-.792,GRADE+.036,.582*i,k=.692,conf=i%4,mode='spec')
            placed+=1
    s.meta['south_ring']['saplings']=placed

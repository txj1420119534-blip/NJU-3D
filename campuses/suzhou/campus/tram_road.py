"""Public approach roads and four individual alignment strings in EPSG:32651.

Rail centrelines, crossing and end locations © OpenStreetMap contributors.
Sections, deck supports, wiring, traction equipment and finishes are inferred.
"""
from math import ceil
import numpy as np
import shapely as sh
from tram_frame import (ORIGIN,ANGLE,WAYS,LINES,ROADS,HEAD,GAP,STREET,WALK,CROSS,
                        local,place,trace,lane,ordinate,ends,width,outside,south_link)

SOURCES={'south_main':(49,False),'east_main':(50,False),'tram_a':(49,True),'tram_b':(50,True)}
DECK=.017
CROWN=.038


def ticks(i,key,interval):
    """Retain every observed node. Merge near-duplicates at the clipping edge."""
    x0,x1=ends(i,key)
    a=lane(i,key)[:,0]
    pins=[x0,*a[(a>x0+.007)&(a<x1-.007)],x1]
    return np.r_[np.concatenate([np.linspace(p,q,ceil((q-p)/interval),endpoint=False)
                                 for p,q in zip(pins,pins[1:])]),x1]


def strip(m,mat,a,b,c,d,top,thick=.16):
    m.inclined(mat,[a,b,c,d],[top]*4,thick)


def pair(m,mat,a,b,w,z,h=.163):
    m.beam(mat,(*a,z-h/2),(*b,z-h/2),w,h)


def route(net,m,key,title):
    i,rail=SOURCES[key]
    m.transforms[0]=(*ORIGIN[i],0.,ANGLE[i],1.)
    sources=LINES[i] if rail else ROADS[i]
    for j,k in enumerate(sources):
        x=ticks(i,k,3.467 if rail else 3.614)
        xy=np.c_[x,ordinate(i,k,x)]
        world=np.stack(place(i,*xy.T),axis=1)
        line=sh.LineString(world)
        name=key+('_other' if j else '')
        kind='rail' if rail else 'main'
        full=3.293 if rail else 2*float(np.median(width(i,x,k)))
        net.routes.append((name,line,full,kind,0,False))
        net.info.append(dict(key=name,label=title,source=k,width=full,kind=kind,
                              length=round(line.length,3),
                              points=np.c_[world,np.full(len(x),CROWN if rail else STREET)].tolist()))
        if rail:rails(m,i,k,xy)
        else:road(m,i,k,xy,j)
    if rail:
        if i==50:
            for t in (1216030156,1216030157):rails(m,i,t,trace(i,t),True)
        wires(net.s,i)
    elif i==49:
        south(m)
    else:
        turning(m)
    return m


def road(m,i,key,xy,j):
    w=width(i,xy[:,0],key)
    sign=1 if not j else -1
    for u,(a,b) in enumerate(zip(xy,xy[1:])):
        h,k=sign*w[u],sign*w[u+1]
        def run(mat,p,q,z,d=.16):
            strip(m,mat,a+[0.,p*h],b+[0.,p*k],b+[0.,q*k],a+[0.,q*h],z,d)
        def edge(mat,da,db,z,h0=.173):
            strip(m,mat,a+[0.,h+sign*da],b+[0.,k+sign*da],b+[0.,k+sign*db],
                  a+[0.,h+sign*db],z,h0)
        run('asphalt',-1.,1.,STREET,.246)
        run('line',.926,.954,STREET+.003,.009)
        run('line',-.934,-.906,STREET+.003,.009)
        if u%3==1 and w[u]>3.2 and (i==50 or abs(a[0]-CROSS)>6.):
            pair(m,'line',a,b,.113,STREET+.004,.009)
        edge('base',0.,.162,WALK+.006)
        edge('walk',.162,4.326,WALK)
        edge('base',4.326,4.537,WALK+.007)
        edge('lab_ash',.411,.527,WALK+.003,.012)
        # Preserve a continuous tactile strip through shallower bends.
        edge('ochre',2.09,2.382,WALK+.002,.012)
    if i==49 and j==1:
        # Existing median cut west of the pedestrian crossing.
        a,b=local(i,WAYS[1035501509])[[0,-1]]
        pair(m,'asphalt',a,b,5.71,STREET+.002)


def rails(m,i,k,xy,points=False):
    """Cut each rail end on the bisector at the bend. Adjacent segments
    share the end face while preserving the perpendicular gauge."""
    delta=np.diff(xy,axis=0)
    length=np.linalg.norm(delta,axis=1)
    n=np.c_[-delta[:,1],delta[:,0]]/length[:,None]
    cosine=np.einsum('ij,ij->i',n[:-1],n[1:])
    normal=np.vstack([n[0],(n[:-1]+n[1:])/(1.+cosine[:,None]),n[-1]])
    for j,(a,b) in enumerate(zip(xy,xy[1:])):
        def section(mat,d,w,z,h):
            u,v=normal[j:j+2]
            lo,hi=d-.5*w,d+.5*w
            strip(m,mat,a+u*lo,b+v*lo,b+v*hi,a+u*hi,z,h)
        if not points:
            section('gravel',0.,3.486,.002,.181)
            section('base',0.,2.613,.007,.097)
            section('fern',0.,.907,.018,.042)
        for sign in (-1,1):
            d=sign*(GAP+HEAD/2)
            for mat,w,z,h in [('iron',.167,.014,.036),('charcoal',.042,.027,.032),
                              ('steel',HEAD,CROWN,.019)]:
                section(mat,d,w,z,h)
        if not points and abs(a[0])<130.:
            for s in np.linspace(.001,.999,max(1,round(np.linalg.norm(b-a)/.724)),endpoint=False):
                x,y=a+(b-a)*s
                for sign in (-1,1):
                    m.box('slate',x,y+sign*.748,.012,.124,.679,.022)
    if points:return
    if i==50:
        x,y=xy[0]
        for q in (-1,1):
            p=y+q*.751
            m.beam('charcoal',(x,p,.014),(x+.065,p,.896),.147,.147)
            m.beam('steel',(x+1.219,p,.029),(x+.107,p,.887),.138,.117)
        m.box('redwood',x+.054,y,.893,.267,2.136,.252)
        for q in (-1,1):
            m.box('line',x+.193,y+q*.642,.893,.018,.538,.147)
        m.box('coalbrick',x+.188,y,.894,.166,.588,.204)


def wires(s,i):
    """A paired support span above each running way. Sections are illustrative."""
    m=s.part('09_roads','tram_span_'+str(i),'有轨电车 | 跨线梁及悬挂索',
             base=(*ORIGIN[i],0.),theta=ANGLE[i])
    lo,hi=ends(i,LINES[i][0])
    # Keep the support masts out of the median cut and the pedestrian
    # passage. Pin the suspension to the two sharpest changes of direction.
    marks=[*np.arange(-58.1,lo,-36.)[::-1],-16.953,18.87,36.02,72.,108.,144.,179.,
           *np.linspace(215.76,hi-.33,31)]
    if i==49 and 'side_entries' in s.meta:
        # Leave both road axes at the western tram crossing unobstructed.
        marks=sorted([x for x in marks if abs(x+130.1)>.3]+[-149.15,-110.84])
    if i==50:marks=[-20.06,18.51,41.524,65.4,98.,132.44,*np.linspace(168.5,hi-.34,13)]
    last=None
    for x in marks:
        north,south=[ordinate(i,k,x) for k in LINES[i]]
        outside=[]
        for sign,rail in [(1,north),(-1,south)]:
            y=rail+sign*1.896
            outside.append(y)
            m.cylinder('slate',x,y,-.184,.52,.178,9)
            m.cylinder('iron',x,y,.5,7.117,.115,9)
            m.tube('steel',(x,y,5.943),(x,y-sign*1.074,6.883),.061,n=6)
        m.beam('steel',(x,outside[0]+.21,6.953),(x,outside[1]-.21,6.953),.136,.172)
        for y in (north,south):
            m.cylinder('iron',x,y,5.682,6.968,.028,6)
            m.cylinder('ivory',x,y,6.41,6.711,.096,7)
        curr=[(x,north,5.682),(x,south,5.682)]
        if last:
            for p,q in zip(last,curr):
                m.tube('darkwood',p,q,.016,n=5,cap=False)
                def at(t):
                    return (*((1-t)*np.array(p[:2])+t*np.array(q[:2])),6.761-2.01*t*(1.-t))
                for j in range(6):
                    m.tube('iron',at(j/6),at((j+1)/6),.013,n=4,cap=False)
                    if j:
                        u,v,_=at(j/6)
                        m.tube('iron',(u,v,5.682),at(j/6),.009,n=4,cap=False)
        last=curr

def south(m):
    # Both crossing nodes at Taihu Avenue form the western station access.
    x=CROSS
    positive,negative=[outside(49,k,x) for k in ROADS[49]]
    m.slab('asphalt',x-2.236,negative,x+2.236,positive,-.133,.033)
    for y in np.arange(negative+.24,positive,.934):
        if abs(y)<4.87:continue
        m.box('line',x,y,.034,4.14,.463,.003)
    m.slab('grey_tile',x-2.238,-1.186,x+.323,1.249,-.126,.039)
    for k in (-1,1):
        y=k*5.146
        for j in range(11):
            m.box('ochre',x+(j-5)*.367,y,.035,.299,.547,.006)
        x0=x-2.44
        m.cylinder('charcoal',x0,y,.0,2.768,.073,9)
        m.box('iron',x0,y,2.304,.289,.241,.794)
        m.box('scarlet',x0,y-.127*k,2.53,.167,.021,.165)
        m.box('canopy',x0,y-.127*k,2.08,.167,.021,.166)
    # Continue the walk to the calibrated forecourt. x is tangent to
    # Taihu Avenue, while the gate has its own orientation on M1.
    u,v=south_link()
    a=outside(49,ROADS[49][0],u)
    m.slab('step',u-2.367,a+.178,u+2.363,v+.607,-.175,.043)
    for k in range(-2,3):
        m.slab('brass',u+k*.103-.025,a+.274,u+k*.103+.025,v-1.154,.041,.046)


def gate_walks(m):
    """Two outside walks from the raised gate islands to the surveyed streets.

    Coordinates in the forecourt grid. The tram mesh has the same bearing,
    with its origin shifted to station 50. The flare and ramp are estimates.
    """
    def pt(x,y):
        return (x-155.,y-60.46)
    def band(mat,a,b,i,j,h,H,d):
        x,y=a[0],b[0]
        m.inclined(mat,[pt(x,a[i]),pt(y,b[i]),pt(y,b[j]),pt(x,a[j])],[h,H,H,h],d)
    # Tie into the two distinct street starts, retaining the OSM axes.
    ties=[]
    for key,sign in zip(ROADS[50],(1,-1)):
        x=ends(50,key)[0]
        curb=ordinate(50,key,x)+sign*width(50,np.array([x]),key)[0]
        ties.append((x+155.,curb+60.46,curb+60.46+sign*4.537))
    north,south=ties
    # (X, kerb, outer edge, walking level). The bridge is wider at the
    # gate end, tapering to the two mapped alignment strings.
    sw=[(46.04,42.211,39.18,.011),(51.94,42.211,39.18,.036),
        (54.93,42.423,39.245,.041),(57.46,43.301,39.686,.041),
        (60.18,44.524,40.552,.041),(63.081,45.967,41.723,.041),
        (66.18,47.487,43.086,.041),(*south,WALK)]
    nw=[(53.32,71.825,77.899,.044),(56.57,71.825,77.938,.044),
        (59.943,72.512,78.096,.044),(63.4,73.261,78.261,.042),
        (66.18,73.673,78.481,.041),(*north,WALK)]
    for sign,rows in [(-1,sw),(1,nw)]:
        for a,b in zip(rows,rows[1:]):
            h,H=a[3],b[3]
            band('walk',a,b,1,2,h,H,.206)
            if sign<0 and a[0]>=54.:
                # Narrow extension of the existing structural deck along
                # the curved south edge. The fence follows this edge.
                band('grey_tile',(*a,44.12),(*b,44.12),2,4,-.032,-.032,.508)
            if sign>0 and a[0]>=56.:
                band('grey_tile',(*a,77.92),(*b,77.92),2,4,-.032,-.032,.508)
            def line(row):
                x,y,z,_=row
                t=(y+z)/2-sign*.0325
                return x,t-.146,t+.146
            band('ochre',line(a),line(b),1,2,h+.002,H+.002,.011)
            def margin(row):
                return row[0],row[1],row[1]+sign*.159
            band('base',margin(a),margin(b),1,2,h+.006,H+.006,.036)
        # Start at the edge of the plaza, leaving both approaches open.
        edge=[(r[0],r[2]) for r in rows if r[0]>56.]
        x=-77.19
        y=outside(50,ROADS[50][0 if sign>0 else 1],x)+sign*2.317
        edge.append((155.+x,y+60.46))
        rim=[pt(x,y-sign*.14) for x,y in edge]
        for a,b in zip(rim,rim[1:]):
            m.wall('stone',a,b,-.571,.179,.319,.032)
            m.beam('steel',(*a,1.341),(*b,1.341),.068,.056)
            m.beam('steel',(*a,1.216),(*b,1.216),.045,.043)
            m.beam('steel',(*a,.278),(*b,.278),.042,.043)
            n=max(1,round(np.linalg.norm(np.subtract(b,a))/1.654))
            for j in range(n):
                x,y=(1-j/n)*np.asarray(a)+j/n*np.asarray(b)
                m.box('steel',x,y,.738,.076,.076,1.206)
                m.box('stone',x,y,.211,.121,.121,.081)
                for k in range(1,12):
                    t=(j+k/12)/n
                    u,v=(1-t)*np.asarray(a)+t*np.asarray(b)
                    m.box('steel',u,v,.735,.019,.019,.945)
        m.box('steel',*rim[-1],.738,.076,.076,1.206)
    # Continue the paving up to the two marked lanes. Keep the central
    # footway and the crossing higher than this flush asphalt transition.
    turn=[(59.943,47.701,72.512),(63.4,47.786,73.261),
          (66.18,47.856,73.673),(north[0],48.578,north[1])]
    for a,b in zip(turn,turn[1:]):
        band('asphalt',a,b,1,2,.035,.035,.082)
    # Apron between the northern platform ramp and the outer curb.
    m.slab('step',-105.31,15.29,-101.397,17.714,-.183,.026)
    m.slab('step',-101.43,17.413,-98.173,17.713,-.084,.022)
    for a,b in zip(sw,sw[1:]):
        band('stone',(*a,a[1]+.213),(*b,b[1]+.213),1,4,.032,.032,.091)


def turning(m):
    from terrain import chaikin
    # The public roadway turns along the canal at the end of Putuoshan Road.
    line=local(50,WAYS[1596831409])
    cur=chaikin(line,2)
    m.slab('grey_tile',-105.29,-16.53,-77.14,17.694,-.54,DECK)
    m.slab('base',-98.554,-16.26,-79.98,17.251,-.932,-.257)
    for x in (-97.911,-82.637):
        for k in range(-2,3):
            m.cylinder('stone',x,7.11*k,-1.927,-.608,.737,12)
    gate_walks(m)
    for a,b in zip(cur,cur[1:]):
        pair(m,'asphalt',a,b,6.986,.031)
        m.cylinder('asphalt',*a,-.137,.031,3.493,14)
    # Smooth on and off the bridge. M1 / OSM agree that the rails
    # stop outside the water. No speculative rails through the gate.
    m.slab('step',-102.55,-2.77,-23.06,3.43,-.16,.042)
    for k in (-1,1):
        m.slab('stone',-92.026,k*2.56+.34,-36.72,k*2.71+.34,-.141,.049)
        y=4.421*k+.316
        m.box('base',-58.641,y,.132,62.351,2.193,.249)
        m.box('moss',-58.641,y,.248,62.006,1.984,.028)
        for x in (-85.,-66.,-47.,-31.81):
            m.cylinder('iron',x,y,.232,4.178,.079,8)
            m.tube('charcoal',(x,y,4.147),(x,y-k*1.17,4.415),.056,n=7)
            m.box('opal',x,y-k*1.24,4.363,.336,.621,.085)
    # The approach merges with the yellow grid of the gate. The actual
    # marked crosswalk turns north from here toward the outer pavement.
    m.slab('step',-106.31,-4.54,-97.413,15.451,-.187,.043)
    m.slab('walk',-121.61,12.044,-102.79,14.039,-.209,.027)
    m.inclined('step',[(-123.721,12.044),(-121.563,12.044),(-121.563,14.039),(-123.721,14.039)],
               [-.008,.027,.027,-.008],.217)
    # Keep the crossing off the shoulder of 44, beyond the yellow hatch.
    for j in range(12):
        m.box('line',-98.621,2.641+j*.743,.049,4.132,.326,.004)
    m.slab('step',-26.67,-5.76,-23.04,6.226,-.141,.044)
    for j in range(3):
        a=-24.+.361*j
        m.box('ochre',a,.541,.045,.25,4.56,.004)

def distant(key,pts):
    """The context mesh keeps its original tree reserve, not a second road."""
    if key in (1216030156,1216030157,1596831407,1596831408,1596831409,1035501509):return []
    # Preserve only the beyond-campus tails. Each road is monotonic here.
    for i in (49,50):
        if key in (*ROADS[i],*LINES[i]):
            a,b=ends(i,key)
            q=trace(i,key)
            p=np.c_[q[:,0],q[:,1]]
            if i==49:
                x,y=place(i,a,ordinate(i,key,a))
                f=[place(i,u,v) for u,v in p if u<a]+[(x,y)]
                return [*f,None,place(i,b,ordinate(i,key,b)),*[place(i,u,v)for u,v in p if u>b]]
            return [place(i,b,ordinate(i,key,b)),*[place(i,u,v)for u,v in p if u>b]]
    return pts


def corridor(i,x,y,margin):
    """Both roads and the railway median. Include the east turning head."""
    first,last=ends(i,ROADS[i][0])
    lo=outside(i,ROADS[i][1],x)-margin
    hi=outside(i,ROADS[i][0],x)+margin
    return (x>(first if i==49 else -104.))&(x<last)&(y>=lo)&(y<=hi)


def verges(s,t,park):
    """Rows are inferred from M1. The original sequence elsewhere is unaffected.
    Bound the tree pits by the kerb and tactile line. Leave the crossings free.
    """
    import random
    from scipy.spatial import cKDTree
    rng=random.Random(149050)
    islands=None
    if any(p.key=='east_gate' for p in s.parts):
        from gate_island import raised_islands
        islands=raised_islands()
    for i in (49,50):
        removed={}
        centres=[]
        for key,p in park.kind.items():
            if not key.startswith(('leaf_','shrub_')) or not p.transforms:continue
            tree=key.startswith('leaf_')
            xy=np.asarray(p.transforms)[:,:2]
            cut=corridor(i,*local(i,xy).T,2.93)
            if i==50 and tree and islands is not None:
                # The turning head extends below the raised gate planters.
                # Keep the supported trees on their actual lawn surface.
                cut &= ~sh.contains_xy(islands,*xy.T)
            if tree:centres.extend(xy[~cut])
            if not cut.any():continue
            p.transforms[:]=[u for u,q in zip(p.transforms,cut) if not q]
            kind='tree' if tree else 'shrub'
            park.count[kind]-=int(cut.sum())
            removed[key]=int(cut.sum())
        old=cKDTree(np.array(centres))
        pit=s.part('09_roads','tram_kerb_'+str(i),'街道 | 树池、灯杆及侧石',
                   base=(*ORIGIN[i],0.),theta=ANGLE[i])
        blocked=sh.union_all([sh.Polygon(q).buffer(0.) for q in s.exclusion]+[t.all_water])
        blocked=blocked.buffer(.923,quad_segs=2)
        sh.prepare(blocked)
        planted=0
        lamps=0
        for sign,key in zip([1,-1],ROADS[i]):
            lo,hi=ends(i,key)
            for j,x in enumerate(np.arange(lo+5.517 if i==49 else -72.214,hi-1.,8.646)):
                if i==49 and (-62.<x<-33.2 or abs(x-CROSS)<5.41 or -157.<x<-101. or
                              sign==1 and (115.<x<216.49 or 1109.<x<1214.2)):continue
                y=outside(i,key,x)-sign*1.301
                a,b=place(i,x,y)
                if sh.contains_xy(blocked,a,b) or old.query((a,b))[0]<2.87:continue
                if t.ground(a,b)>.031:continue
                if j%5==1:
                    pit.cylinder('stone',x,y,WALK,.584,.172,8)
                    pit.cylinder('charcoal',x,y,.524,7.614,.105,8)
                    pit.tube('charcoal',(x,y,7.163),(x,y-sign*1.879,7.974),.082,n=7)
                    pit.box('alum',x,y-sign*1.933,7.947,.286,.911,.123)
                    pit.box('opal',x,y-sign*1.947,7.869,.246,.879,.052)
                    lamps+=1
                    continue
                near=-81.<x<67.
                pit.box('base',x,y,WALK+.022,1.761,1.261,.059)
                pit.box('earth',x,y,WALK+.046,1.576,1.081,.028)
                pit.box('fern',x,y,WALK+.062,1.478,.984,.019)
                park.put('tree',a,b,WALK+.026,rng.random()*6.283,rng.uniform(.765,.914),
                         conf=rng.randrange(4),mode='sapling' if near else 1)
                planted+=1
        s.meta['tram'][str(i)].update(removed=removed,planted=planted,lamps=lamps)

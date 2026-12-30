"""Side entrances on the two loop roads. Dimensions are provisional.

Gaps, island and the narrow southern link are read from M2. The island,
kerbs, bollards, displays and lettering are independent editable geometry.
OSM axes © OpenStreetMap contributors. See ../survey/NOTICE.txt.
"""
from math import pi,cos,sin
import numpy as np
import shapely as sh
from geometry import GRID,rect,ring,rotate,mapxy
from terrain import fill
from contour import extrude
from signs import relief
from side_frame import (CENTRE,MAJOR,MINOR,ANCHOR,ANGLE,TIES,COURSE,TOP,
                        STEP,pos,uv_local)


def component(s,i,key,title,group='10_places',**kw):
    name={45:'东南门',47:'西门'}[i]+' | '+title
    return s.part(group,'gate_'+str(i)+key,name,base=(*ANCHOR[i],0.),
                  theta=ANGLE[i],tags=(i,),**kw)


def build(s,park,i,u,v,angle,half):
    # Keep the old random sequence outside the replaced approach. The old
    # pad is just a mask for scatter, never a footprint or a road correction.
    reserve=rect(0.,0.,half*2.+19.,17.)
    s.exclusion.append([np.add(mapxy(u,v),rotate(x,y,GRID+angle*pi/180.)).tolist()
                        for x,y in reserve])
    base=component(s,i,'','石座与开闸设备')
    marks=[(-18.32,-13.14),(-14.53,12.64)] if i==47 else [(-15.614,-5.52),(-31.41,5.88)]
    for j,(x,y) in enumerate(marks):
        park.local(base,'human',x,y,STEP,(-1)**j*1.27)
    s.meta.setdefault('side_entries',{})[str(i)]=dict(anchor=ANCHOR[i].tolist(),
        theta=float(ANGLE[i]),osm=TIES[i][:2].tolist(),distance=float(COURSE[i]))
    if i==47:
        island(s,base)
        cabin(s)
    else:
        plinth(s,i,base,-19.674,8.497,.657)
        for a in [-34.658,-28.31,-25.64]:
            base.box('base',a,8.73,.291,1.977,1.629,.582)
            base.box('fern',a,8.73,.612,1.726,1.323,.162)
    equipment(base,i)


def plinth(s,i,m,x,y,f):
    w=5.712*f
    m.box('slate',x,y,.181,1.073*f,w+.5,.369)
    m.box('bluebrick',x,y,.764*f+.322,.86*f,w,1.536*f)
    for j in range(5):
        a=y+w*(j-2)/5
        m.box('limestone',x-.414*f,a,.789*f+.322,.127*f,w/5-.016,1.25*f)
    m.box('stone',x,y,1.793*f+.18,.982*f,w+.108,.145*f)
    sign=s.part('10_places','gate_'+str(i)+'_type','校名 | 侧门独立字板',
                base=(*pos(i,x-.544*f,y),0.),theta=ANGLE[i]+pi,tags=(i,))
    relief(sign,'scarlet','stone',0.,0.,.797*f+.322,.083*f,1.067*f,.966*f)
    for k in (-1,1):
        m.box('charcoal',x-.896*f,y+k*w*.337,.394,.423,.632,.091)
        m.box('opal',x-.893*f,y+k*w*.337,.439,.287,.488,.036)


def island(s,m):
    # Keep the oval clear of the traffic mesh, even at grazing eye height.
    def disk(j):
        return sh.Polygon(ring(CENTRE,0.,MAJOR-j,MINOR-j,96))
    extrude(m,'base',disk(0.),-.134,.193)
    extrude(m,'step',disk(.082),.172,.226)
    extrude(m,'green_sward',disk(.386),.214,.294)
    extrude(m,'fern',disk(.57)-disk(1.054),.279,.478)
    # Three curved bands, interrupted for the low type plinth.
    for j in range(36):
        a=2*pi*j/36
        x=CENTRE+(MAJOR-.748)*cos(a)
        y=(MINOR-.79)*sin(a)
        m.cylinder('reed' if j%5 else 'bloom',x,y,.419,.492,.191,8)
    plinth(s,47,m,-10.69,0.,1.098)
    for x,y in [(5.434,0.),(-14.514,.0),(-5.156,-3.658),(-5.156,3.658)]:
        m.cylinder('slate',x,y,.273,.678,.14,10)
        m.cylinder('opal',x,y,.645,.837,.131,10)
        m.cylinder('iron',x,y,.826,.896,.156,10)


def equipment(m,i):
    # Raised arms are outside the step-free lines. No claim on access rules.
    for k in (-1,1):
        x,y=(-15.027,k*4.598) if i==47 else (-22.487,k*3.856)
        m.box('base',x,y,.178,1.997,.616,.254)
        m.box('charcoal',x,y,.829,.559,.47,1.144)
        m.box('alum',x,y,1.415,.588,.493,.138)
        m.box('display',x-.286,y,1.113,.042,.364,.416)
        m.box('opal',x-.308,y,1.24,.018,.282,.041)
        m.tube('steel',(x-.02,y,1.072),(x+.372,y,1.072),.147,n=10)
        for j in range(7):
            def pt(t):return (x+.319,y-.076*k*t,1.088+.452*t)
            m.beam('pearl' if j%2==0 else 'scarlet',pt(j),pt(j+1),.094,.076)
        m.cylinder('slate',x-.726,y,.142,1.693,.091,9)
        m.box('iron',x-.81,y,1.666,.196,.197,.276)
        m.box('clear',x-.928,y,1.667,.059,.158,.161)
        for j in range(2):
            b=13.87 if i==47 else 6.911
            u,v=(x-1.12,k*(b+j*.841))
            m.cylinder('steel',u,v,-.047,.827,.103,12)
            m.cylinder('amber',u,v,.612,.712,.113,12)


def cabin(s):
    # One small light roof visible south of the mouth in V125. Function,
    # depth, fenestration and the area behind it are not resolved.
    m=component(s,47,'_eave','南侧浅色小顶')
    x,y=-14.63,-23.271
    m.box('walk',x,y,-.018,8.32,8.975,.158)
    m.box('slate',x,y,.298,4.057,5.296,.472)
    m.box('vision',x,y,1.799,3.809,5.073,2.657)
    m.box('bluebrick',x+1.998,y,1.843,.235,5.276,2.758)
    for k in (-1,1):
        for t in np.linspace(-1.928,1.928,5):
            m.box('alum',x+t,y+k*2.576,1.735,.09,.133,2.981)
        for b in (-2.56,2.56):
            m.box('cloud',x+k*1.964,y+b,1.73,.18,.19,3.28)
    for t in np.linspace(-2.544,2.544,5):
        m.box('alum',x-1.96,y+t,1.747,.128,.09,2.972)
    m.box('iron',x,y,3.138,4.368,5.562,.286)
    m.box('pearl',x-.27,y,3.393,5.389,6.244,.296)
    m.box('cloud',x-.27,y,3.521,5.179,6.022,.13)
    m.box('step',x-.38,y,3.575,4.763,5.653,.062)
    m.box('gravel',x,y+6.663,-.021,4.311,4.616,.129)
    for j in range(6):
        m.box('walk',x,y+4.85+j*.66,.008,2.485,.564,.103)

# Apertures cut out of the sampled roads. Retain every station outside the
# junction, including the observed kerbs at #30 and the southeast loop.
MOUTHS={'west_loop':47,'west_avenue':47,'east_loop':45}


def opening(net,key,center,left,right,side,edge):
    i=MOUTHS[key]
    local=uv_local(i,center[:,:2])
    axis=int(key!='west_avenue')
    extent=26.8 if not axis else 24.48 if i==47 else 23.96
    inner=(abs(local[:,axis])<extent)&(abs(local[:,1-axis])<10.)
    if not axis:inner[:np.argmax(inner)]=True
    idx=np.flatnonzero(inner)
    assert len(idx)>2 and np.all(np.diff(idx)==1)
    first,last=idx[[0,-1]]
    if not hasattr(net,'inlets'):net.inlets={}
    def pair(k,step):
        a=local[k]
        n=uv_local(i,left[k,:2])-a
        w=float(np.linalg.norm(n))
        n/=w
        if step<0:n=-n
        return a,n,w
    def taper(k,step):
        a,n,w=pair(k,step)
        # Drop to the original crown and raise the outside edge across
        # two stations or ~4.5 m if the incoming samples are unusually close.
        j=k
        while np.linalg.norm(local[j]-a)<4.5:
            j+=step
        r=(np.linalg.norm(local[k:j+step:step]-a,axis=1)/
           np.linalg.norm(local[j]-a))
        run=slice(k,j+step,step)
        for points in (left,right,center,side[1],side[-1]):
            points[run,2]=TOP*(1-r)+points[run,2]*r
        edge[run]=(STEP-TOP)*(1-r)+edge[run]*r
        return a,n,w
    stamps=[taper(last,1)]
    if axis:stamps.append(taper(first,-1))
    net.inlets[key]=(local[first:last+1],stamps)
    return set(range(first,last))


def link(net,m,key,label):
    a=TIES[45]
    line=sh.LineString(a)
    net.routes.append((key,line,8.412,'drive',0,False))
    net.info.append(dict(key=key,label=label,source=1596831413,width=8.412,
                    kind='drive',length=round(line.length,3),
                    points=np.c_[a,[TOP,TOP]].tolist()))
    # Reuse this part as the road. Kerb, surface and entry details are
    # independent of the building set.
    m.transforms[0]=(*ANCHOR[45],0.,ANGLE[45],1.)
    net.southeast=m
    return m


def trim(g,ends,extra=0.):
    for a,n,_ in ends:
        d=np.array((n[1],-n[0]))
        q=a+d*extra
        g=g.difference(sh.Polygon([q+30*n,q+30*n+24*d,q-30*n+24*d,q-30*n]))
    return g


def apron(net,i):
    s=net.s
    cross,ends=net.inlets['west_loop' if i==47 else 'east_loop']
    if i==47:
        east,tap=net.inlets['west_avenue']
        ends=ends+tap
        drive=component(s,i,'_car','分流与并道','09_roads')
        link=sh.LineString(east).buffer(4.05,cap_style='flat')
        circle=sh.Polygon(ring(CENTRE,0.,20.874,13.957,112))
        link=sh.union_all([link,circle,sh.box(-31.42,-11.309,-4.,11.309)])
        gap=-30.752
        island=sh.Polygon(ring(CENTRE,0.,MAJOR-.071,MINOR-.071,96))
        verge=2.816
    else:
        drive=net.southeast
        gap=-46.427
        verge=3.189
        link=sh.union_all([sh.box(-49.904,-4.206,.817,4.206),
              sh.Polygon([(-49.904,-7.967),(-39.68,-4.206),(-37.,-3.43),
                          (-37.,3.43),(-39.68,4.206),(-49.904,7.967)])])
        island=sh.Polygon()
    path=sh.LineString(cross).buffer(ends[0][2],cap_style='flat')
    # Smooth the four returns. Keep a straight, common section at each
    # transition. Never run an unbroken kerb across the throat.
    g=sh.union_all([link,path])
    g=g.buffer(4.97,quad_segs=10).buffer(-4.97,quad_segs=11).simplify(.012)
    ends=[*ends,(np.array((gap,0.)),np.array((0.,-1.)),4.2)]
    g=trim(g,ends)
    foot=g.buffer(verge,quad_segs=7)
    soft=trim(g.buffer(.166,quad_segs=7),ends)
    if i==45:
        # Eastward bend. A uniform offset left a pinch point between
        # the rounded kerb and the grass verge at the oblique T.
        bend=sh.LineString([(-12.13,-5.695),(-7.61,-6.413),(-5.812,-7.89),
                            (-3.875,-10.839),(-2.154,-14.913)]).buffer(1.173)
        foot=(foot|bend).buffer(1.93).buffer(-1.93).simplify(.016)
    apron=trim(foot,ends)
    stone=trim(foot.buffer(-.159,quad_segs=7),ends)
    cycle=trim(g.buffer(1.458)-g.buffer(1.218),ends)
    for a,n,w in ends[:-1]:
        d=np.array((n[1],-n[0]))
        taper=sh.Polygon([a+5.66*d+9*n,a+5.66*d-9*n,
                          a-3.461*d-(w+verge+.3)*n,a-3.461*d+(w+verge+.3)*n])
        def heel(r):return sh.Polygon([a+r*n,a-r*n,
                     a-3.461*d-(w+verge)*n,a-3.461*d+(w+verge)*n])
        apron=apron-taper.difference(heel(w+1.57))
        stone=stone-taper.difference(heel(w+1.411))
        cycle=cycle.intersection(stone)
    m=component(s,i,'_walk','人行绕行与触觉引导','09_roads')
    extrude(drive,'asphalt',g-island,-.163,TOP,edge='base')
    extrude(m,'walk',apron-g,-.146,STEP,edge='base')
    for mat,shape,level in [('step',soft-g,STEP+.004),('base',apron-stone,STEP+.002),
                             ('ochre',cycle,STEP+.003)]:
        fill(m,mat,shape,level)
    outer=trim(g-g.buffer(-.112),ends,extra=-.457)
    fill(drive,'line',outer,TOP+.003)
    for a,n,w in ends[:-1]:
        d=np.array((n[1],-n[0]))
        for u in np.arange(-w+.472,w-.14,.865):
            b=a+u*n
            drive.beam('line',(*tuple(b-.311*d),TOP+.001),
                       (*tuple(b-3.42*d),TOP+.001),.411,.006)
    if i==47:
        drive.circlewall('line',CENTRE,0.,MAJOR+.512,MINOR+.512,.114,
                         TOP-.003,TOP+.003,n=96)
        for sign in (-1,1):
            for u in range(-11,10,5):
                a=sign*9.581
                drive.box('line',u,a,TOP+.001,1.732,.103,.006)
        # The north-south path on the city edge has its own short zebra.
        for v in np.arange(-10.53,10.891,.96):
            drive.box('line',-24.238,v,TOP+.001,3.104,.433,.007)
    else:
        for x in np.arange(-37.,-11.,4.68):
            drive.box('line',x,0.,TOP+.001,2.313,.123,.007)
        for y in np.arange(-5.068,5.26,.917):
            drive.box('line',-42.896,y,TOP+.001,2.872,.424,.007)
    detail=s.meta['side_entries'][str(i)]
    detail.update(paving_m2=round((g-island).area,3),walk_m2=round((apron-g).area,3),
        kerbs=[dict(point=a.tolist(),normal=n.tolist(),half=w) for a,n,w in ends])
    detail['boundary']=list(apron.exterior.coords)

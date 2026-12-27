"""Jingwen Student Centre, photogrammetric variant of campus/jingwen.py.

Measured anchors in check.py. The plaza is regraded locally to the existing
street, not cut through the campus height field. Units are metres above pad.
© OpenStreetMap contributors, ODbL 1.0. See README.md for photo credits.
"""
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'campus')]
from mesh import Mesh, vector
from jingwen import curtain, junction, mix, node, pavilion, pleat, seam, up, wall_frame, walls
from jingwen_title import relief
from resection import fit_plan

CORNERS = {
    2: (-306.4,-1.39), 3: (-266.77,-38.53),
    5: (-259.26,-24.81), 6: (-247.15,-37.59),
    7: (-219.94,-36.53), 8: (-224.14,-24.25),
    11: (-166.95,-49.92), 13: (-158.46,-22.25), 14: (-165.84,-3.69),
}
FAN = np.array([-244.49,-48.94])
LAND = np.array([-241.39,-45.85])
PLAZA = 1.54
TRANSOM = 7.74
ROOF = 41.40
MAIN_POST = (.34,4.19,8.04,11.89,15.74)
# Centreline distances along each masking screen and the top / bottom profiles.
# Level landings, short flights, continuous inclined soffit.
FRONT = [(0,38.40),(1.92,38.40),(5.54,36.03),(7.02,36.03),
         (9.86,34.17),(11.23,34.17),(14.03,32.32),(15.42,32.32),
         (18.18,30.47),(19.62,30.47),(22.36,28.62),(23.77,28.62),
         (26.62,26.77),(30.56,26.77)]


def plan(site):
    r, _ = fit_plan(site)
    for i,xy in CORNERS.items():
        r[i] = xy
    return r


def panel(g, mat, x0, x1, y, z0, z1, t0, t1, depth):
    """Closed wall element, optionally with inclined sill and head."""
    a, b = y-depth/2, y+depth/2
    g.poly(mat, [(x0,a,z0),(x1,a,z1),(x1,a,t1),(x0,a,t0),
                 (x0,b,z0),(x1,b,z1),(x1,b,t1),(x0,b,t0)],
           [(0,1,2,3),(7,6,5,4),(1,5,6,2),(4,0,3,7),(3,2,6,7),(0,4,5,1)])


def rail(m, a, b, height=.99, spacing=.147):
    def along(t):
        return mix(np.asarray(a), np.asarray(b), t)

    for z in (.121, height):
        lift = [0,0,z]
        m.bar('steel', along(0)+lift, along(1)+lift, .043,.045)
    for j,u in enumerate(np.linspace(0,1,1+int(np.linalg.norm(along(1)-along(0))/spacing))):
        d = .043 if j%8==0 else .019
        m.bar('frame', along(u), along(u)+[0,0,height],d)


def glazing(m, a, b, cols, seed):
    """A six-metre lobby below nine regular upper levels and paired awnings."""
    g,w = wall_frame(a,b)
    dx, dz = w/cols,(ROOF-TRANSOM)/9
    rng = np.random.default_rng(seed)
    south = seed == 1
    for i in range(cols+1):
        x = dx*i
        back = 1.37 if south and x<16.12 else .07
        g.box('frame',x,back-.059,.04,.063,.137,TRANSOM-.12)
        g.box('steel',x,-.005,TRANSOM-.04,.067,.124,ROOF-TRANSOM)
        if i==cols:
            continue
        if not (south and 4<=i<12):
            g.box('crystal',x+dx/2,back,.08,dx-.019,.029,TRANSOM-.14)
            # A second, recessed skin retains the real jamb and avoids a
            # black reveal in the daylight lobby views.
            g.box(('glass_soft','screen','glass_green','glass_soft')[i%4],
                  x+dx/2,back+.91,.074,dx-.015,.079,TRANSOM-.19)
            if i%4==2:
                g.box('post',x,back+.64,PLAZA,.278,.301,TRANSOM-PLAZA)
            for line in (1.36,3.,5.79):
                g.box('steel',x+dx/2,back+.817,PLAZA+line,dx,.1,.052)
        if i%4==0 and not south:
            g.box('post',x,.71,.04,.48,.73,TRANSOM-.1)
        if seed == 2 and x>8.:
            g.box('stone',x+dx/2,.137,.02,dx-.012,.19,7.68)
    for i in range(4):
        y = 1.29 if south else -.01
        length = 15.87 if south else w
        g.box('frame', length*.5,y,PLAZA+1.34*(i+1),length,.081,.054)
        if south:
            g.box('frame',(15.87+w)/2,-.01,PLAZA+1.34*(i+1),w-15.87,.079,.054)
    if south:
        for x in MAIN_POST:
            g.box('post',x,.54,PLAZA-.15,.673,1.08,TRANSOM-PLAZA+.15)
            for z in (2.46,3.41,4.37,5.33,6.29):
                g.box('lip',x,-.002,z,.672,.024,.014)
        g.box('yellow',MAIN_POST[0],-.017,2.068,.674,.015,.384)
        for x in MAIN_POST[1:3]:
            for side in [-1.,1.]:
                u = x+1.925+.80*side
                g.box('glass_dark',u,1.309,PLAZA,1.562,.055,2.95)
                g.bar('satin',(u-.66*side,1.203,PLAZA+.72),
                      (u-.66*side,1.203,PLAZA+1.98),.041)
            g.box('crystal',x+1.925,1.355,PLAZA+2.99,3.787,.027,3.193)
        g.box('post',15.97,.711,PLAZA,.16,1.32,6.21)
    for j in range(9):
        z = TRANSOM+j*dz
        g.box('steel',w/2,.017,z,w,.124,.068)
        g.box('ice' if seed!=0 else 'glass_soft',w/2,.054,z+.071,w,.043,1.412)
        for h in (.33,.87,1.336,1.50,2.475):
            g.box('steel',w/2,-.012,z+h,w,.077,.039)
        g.box('post',w/2,.357,z+.64,w,.352,.62)
        for i in range(cols):
            x = (i+.5)*dx
            tone = 'glass_green' if j%3==1 else 'glass'
            if i%4 in (0,3):
                tone = 'glass_soft' if rng.random()<.76 else 'screen'
            g.box(tone,x,.073,z+1.49,dx-.024,.028,dz-1.505)
            g.box(rng.choice(['room','blind','blind','cool','room_light']),
                  x,.64,z+1.49,dx-.039,.07,dz-1.521)
            # A projecting sash must not cross the external stair.
            if i%4 not in (1,2) or rng.random()>.52 or j>=7 or (j>4 and seed<=2):
                continue
            g.box('glass_soft',x,-.392,z+1.523,dx-.062,.028,.925,lean=(0,.364))
            for u in (x-dx*.5+.021,x+dx*.5-.021):
                g.bar('steel',(u,-.393,z+1.519),(u,-.024,z+2.45),.037)
            g.box('alum',x,-.402,z+1.509,dx-.034,.045,.048)
    m.merge(g)


def screen(m,a,b,profile,lower,depth=1.75):
    """A folded line of stone panels seen in the later university panoramas."""
    g,w = wall_frame(a,b)
    profile = np.array(profile)
    profile[:,0] *= w/profile[-1,0]
    def bottom(x):
        return lower[0]+(lower[1]-lower[0])*x/w

    # The cladding joints run parallel to the continuous lower edge.
    for (x,h),(y,k) in zip(profile[:-1],profile[1:]):
        panel(g,'panel',x,y,.092,bottom(x),bottom(y),h,k,.184)
        g.bar('alum',(x,.081,h),(y,.081,k),.237,.073)
        sub = max(1,round((y-x)/1.36))
        for i in range(sub):
            u = i/sub
            r = x+(y-x)*u
            g.box('cement',r,-.007,bottom(r),.026,.015,h+(k-h)*u-bottom(r))
        for j in range(1,12):
            start,end = bottom(x)+.787*j,bottom(y)+.787*j
            if h<=start and k<=end:
                continue
            left, right = 0.,1.
            if h<=start or k<=end:
                t = (h-start)/(h-start-k+end)
                if h<=start:
                    left=t
                else:
                    right=t
            p=np.array([x,-.006,start])
            q=np.array([y,-.006,end])
            if right-left>.01:
                g.bar('cement',mix(p,q,left),mix(p,q,right),.016,.032)
        g.bar('slate',(x,depth/2,bottom(x)+.14),(y,depth/2,bottom(y)+.14),depth,.244)
        # The tread heights are inferred from flights and landings, not a
        # structural survey. Nothing is modelled beyond the visible screen.
        n=max(1,round(abs(h-k)/.154))
        for i in range(n):
            s=(i+.5)/n
            height = h+(k-h)*s-1.31
            if height>bottom(x+(y-x)*s)+.26:
                g.box('treads',x+(y-x)*s,depth*.53,height-.202,(y-x)/n+.004,depth-.28,.204)
        g.bar('steel',(x,.28,h-.25),(y,.28,k-.25),.049)
    m.merge(g)


def corners(r):
    a,b,c,d=r[5:9]
    u=vector(c-b)
    normal=np.array([u[1],-u[0]])
    return a+.52*vector(b-a), b-.45*u+2.17*normal, b+30.17*u+2.17*normal, d+[3.58,.64]


def stairs(m,r):
    a,b,c,d=corners(r)
    screen(m,a,b,[(0,41.38),(6.26,41.38),(9.22,39.91),(13.91,39.91),
                  (16.41,38.40),(17.37,38.40)],(40.84,32.23),1.21)
    screen(m,b,c,FRONT,(32.23,19.24))
    screen(m,c,d,[(0,26.77),(2.2,26.77),(5.14,24.93),(6.53,24.93),
                  (9.48,23.09),(10.8,23.09),(13.73,21.25),(15.,21.25)],(19.24,14.18),2.1)
    m.bar('lip',node(d,14.58),node(r[8],14.58),2.11,.78)


def plant(m,r):
    # Roof well, lift enclosure, louvred condensers and two arms for lights.
    a,b,c,d = r[5:9]
    hull = sh.Polygon([a,b,c,d])
    m.horizontal('slate',hull.buffer(-.12),ROOF-1.96,ROOF-2.27)
    m.horizontal('alum',hull.difference(hull.buffer(-.25)),ROOF+.027,ROOF-.12)
    p,w = wall_frame(d,a)
    p.box('panel',w*.49,4.21,ROOF-1.97,10.61,4.36,3.28)
    p.box('alum',w*.49,4.21,ROOF+1.31,10.76,4.48,.18)
    for i in range(8):
        x = w*.5+(i-3.5)*3.56
        for y in (3.21,5.39):
            if i in (3,4):
                continue
            p.box('slate',x,y,ROOF-1.96,2.049,1.56,.39)
            p.box('post',x,y,ROOF-1.57,1.937,1.44,1.767)
            for u in (x-.46,x+.46):
                p.tube('slate',(u,y,ROOF+.20),(u,y,ROOF+.245),.405,n=18)
                for angle in range(4):
                    dx,dy = .39*cos(angle*pi/4),.39*sin(angle*pi/4)
                    p.bar('alum',(u-dx,y-dy,ROOF+.25),(u+dx,y+dy,ROOF+.25),.023)
            for j in range(8):
                p.box('steel',x,y+.723,ROOF-1.32+j*.14,1.72,.02,.032)
    for x in (w*.5-4,w*.5,w*.5+4):
        p.bar('steel',(x,4.,ROOF+1.4),(x,4.,ROOF+4.0),.065)
        p.box('post',x,4.09,ROOF+1.57,.324,.205,1.35)
    # Uprights visible above the parapet on both sides of the lift overrun.
    # Apparent tip elevations assume a depth of about seven metres.
    for i,x in enumerate([6.35,7.74,9.32,11.27,13.03,14.73,16.58,18.69,20.28]):
        y=5.80+(i%2)*.66
        z=ROOF+3.51-(i%3)*.17
        p.box('post',x,y,ROOF-1.96,.6,.62,z-ROOF+1.96)
        p.box('alum',x,y,z,.69,.74,.093)
        p.box('steel',x,y+.319,z-1.17,.583,.014,.044)
        p.tube('steel',(x+.344,y,ROOF-.72),(x+.344,y,z-.17),.049)
        if i in (2,5,7):
            p.box('steel',x,y+.46,ROOF+2.11,.35,.23,.41)
            p.box('slate',x,y+.549,ROOF+1.12,.082,.042,1.03)
    p.box('post',15.16,5.62,ROOF+1.01,.44,.33,3.32)
    m.merge(p)
    for t in (b,c):
        v = vector(t-(b+c)*.5)
        anchor=node(t,ROOF)
        end=anchor+node(v*1.22,.384)
        m.bar('post',anchor,end,.064)
        m.sphere('steel',end-[0,0,.179],(.13,.13,.156))


def tower(m,r):
    a,b,c,d = r[5:9]
    hull = sh.Polygon([a,b,c,d])
    m.horizontal('paving',hull.buffer(-.012),PLAZA-.007,-.31)
    for z in np.linspace(TRANSOM,ROOF,10)[:-1]:
        m.horizontal('ivory',hull.buffer(-.095),z+.06,z-.24)
    for i,(left,right,cols) in enumerate([(a,b,18),(b,c,28),(c,d,12),(d,a,36)]):
        glazing(m,left,right,cols,i)
    stairs(m,r)
    plant(m,r)


def terrace(m,r):
    """Folded broad tread at the canal and the diminishing run across the plaza."""
    left,top = r[3],r[5]
    toe = r[11]+[-4.12,-.80]
    # A continuous top, then an 11-riser turning flight. Drop to the unchanged
    # road datum before the row of cars and the bicycle stand at the quay.
    level = lambda x,y: PLAZA-(PLAZA-.12)*np.clip((x+219.)/48.,0.,1.)
    approach = sh.Polygon([LAND, toe, r[11],r[8],r[7],r[6],top])
    m.horizontal('paving_light',approach,level,-.108)
    start = top
    count=12
    def edge(j):
        s = j/count
        z = .076+(PLAZA-.076)*s
        return mix(left,start,s),mix(FAN,LAND,s),z

    for j in range(count):
        p,q,h=edge(j)
        a,b,z=edge(j+1)
        m.horizontal('treads',sh.Polygon([p,q,b,a]),h,-.129)
        m.bar('stone',node(p,h+.009),node(q,h+.009),.074,.021)
        # The stone steps taper away to the east end of the hall.
        m.horizontal('treads',sh.Polygon([q,toe,b]),
                     lambda x,y: .075+(h-.075)*(toe[0]-x)/(toe[0]-q[0]),-.121)
        m.bar('lip',node(q,h+.01),node(toe,.09),.064,.022)
    m.bar('lip',node(start,PLAZA+.035),node(LAND,PLAZA+.035),.133,.084)
    rail(m,node(left,PLAZA),node(start,PLAZA))
    # The retaining cheek along the low pavement is capped by slender rails.
    g,w = wall_frame(left,FAN)
    panel(g,'concrete',0.,w,.069,-.139,-.139,PLAZA,.086,.22)
    g.bar('lip',(0,.06,PLAZA),(w,.06,.086),.28,.093)
    rail(g,(0,.06,PLAZA),(w,.06,.086))
    m.merge(g)


def west(m,r):
    # Keep the folded roof and courtyard. Regrade just the exposed west tip
    # and inlet to the three independently triangulated cap elevations.
    g=Mesh()
    pavilion(g,r)
    v,f,ids,smooth=g.arrays()
    for i,old,new in [(2,7.8,7.08),(3,1.9,1.61),(5,14.21,14.49)]:
        d=np.linalg.norm(v[:,:2]-r[i],axis=1)
        v[:,2] += (new-old)*np.clip(v[:,2]/old,0,1)*np.clip(1.-d/24.,0,1)
    m.batch(np.asarray([m.id(tag) for tag in g.mats])[ids],v,f,smooth)


def gallery(m,r):
    """Stepped access linking the auditorium and tower at first-floor level."""
    bottom=np.array([-206.65,-32.86])
    top=r[8]+[.16,-.74]
    g,w=wall_frame(bottom,top)
    span=3.39
    z0,z1=1.21,7.89
    # Local -Y faces into the hall, +Y across the open passage.
    g.bar('concrete',(0,-span/2,z0-.39),(w,-span/2,z1-.39),span,.84)
    for i in range(4):
        l,h=w*i/4,z0+(z1-z0)*i/4
        stop=l+w/4-1.06
        for j in range(11):
            step=(stop-l)/11
            g.box('treads',l+(j+.5)*step,-span/2,h+(z1-z0)*(j+1)/44-.247,step+.007,span,.246)
        end=h+(z1-z0)/4
        g.box('paving_light',stop+.53,-span/2,end-.25,1.06,span,.249)
        for y in (-span+.056,-.056):
            panel(g,'panel',l,stop,y,h-.33,end-.33,h+.88,end+.88,.201)
            panel(g,'panel',stop,stop+1.06,y,end-.33,end-.33,end+.88,end+.88,.198)
            g.bar('alum',(l,y,h+.93),(stop,y,end+.93),.234,.08)
            g.box('alum',stop+.53,y,end+.88,1.06,.239,.087)
        if i:
            g.box('post',l,-.61,.03,.461,.476,h-.47)
            g.box('post',l,-span+.61,.03,.46,.475,h-.52)
    m.merge(g)
    platform=sh.Polygon([top+[-1.3,-.4],top+[4.1,-.53],r[8]+[8.3,3.11],r[8]+[1.,4.54],top+[-2.11,3.81]])
    m.horizontal('paving_light',platform,z1,z1-.53)


def auditorium(m,r,folder):
    _,_,_,j,h,k,t=junction(r)
    b,c,d=[node(r[i],z) for i,z in [(11,27.33),(13,26.53),(14,25.5)]]
    e=node(r[15],22.12)
    # Above the glazed strip, a deep skewed plane of granite.
    g,w=wall_frame(t,b)
    head=20.03
    def sill(u):
        return 9.98-.146*u

    def soffit(u):
        return 11.48-.056*u+3.01*max(0.,1.-u/11.2)
    for i in range(46):
        u,v=w*i/46,w*(i+1)/46
        a,z=soffit(u),soffit(v)
        p,q=head+(b[2]-head)*i/46,head+(b[2]-head)*(i+1)/46
        panel(g,'stone',u,v, .156,a,z,p,q,.36)
        g.box('cement',u,-.027,a,.027,.018,p-a)
        for row in np.arange(8.46,27.1,.74):
            if min(p,q)-.08>row>max(a,z)+.08:
                g.box('cement',(u+v)*.5,-.032,row,v-u,.018,.028)
        wall=3.21 if i<16 else .062
        low,end=sill(u),sill(v)
        panel(g,'panel',u,v,wall,-.084,-.084,low,end,.221)
        panel(g,'ice',u,v,wall,low,end,a,z,.107)
        g.box('steel',u,wall-.071,low,.038,.09,a-low)
        if i<16:
            g.poly('lip',[(u,wall,a),(v,wall,z),(v,0.,z),(u,0.,a)])
        for row in range(1,8):
            height=soffit(w)+.03-.883*row
            if height>min(low,end):
                start=max(u,(9.98-height)/.146)
                if v-start>.03:
                    g.box('post',(start+v)/2,wall-.075,height,v-start,.14,.078)
    # The return at the lower stair closes the gap behind the front panel.
    x=w*16/46
    g.box('stone',x,1.61,.03,.172,3.25,sill(x))
    g.box('ice',x,1.61,sill(x)+.03,.158,3.25,soffit(x)-sill(x))
    # A row of short cantilevered lamps follows the diagonal sill.
    for i in range(12):
        x=w-4.7-i*3.15
        z=sill(x)+.42*(soffit(x)-sill(x))
        g.bar('frame',(x,0.,z),(x,-.42,z+.053),.085)
        g.box('frame',x,-.44,z,.47,.198,.161)
        g.box('bulb',x,-.46,z-.023,.355,.105,.024)
    relief(g,w,folder)
    m.merge(g)
    # The continuous roof fold runs past a strip skylight into the back crease.
    t=node(r[8],head)
    pleat(m,t,k,b,b,7,.47)
    for tri in ((k,b,e),(e,b,d),(d,b,c),(j,k,e),(h,j,e)):
        up(m,'cement',*tri)
    for p,q in [(b,c),(c,d),(d,e),(e,h),(b,e),(h,j),(j,k),(t,b)]:
        seam(m,p,q)
    for a,z,width,n in [(mix(e,d,.15),mix(k,b,.36),1.05,4),
                        (mix(h,e,.24),mix(k,e,.23),6.04,18)]:
        right=vector(np.cross(z-a,[0,0,1]))
        for i in range(n):
            offset=right*width*((i+.5)/n-.5)+[0,0,.286]
            m.bar('steel' if n==4 else 'glass_dark',a+offset,z+offset,width/n-.043,.15)
        for u in np.linspace(0,1,39):
            mid=mix(a,z,u)+[0,0,.4]
            m.bar('alum',mid-right*width/2,mid+right*width/2,.081,.086)
    for p,q in [(c,d),(d,e),(e,h)]:
        curtain(m,p,q,.02,4.19,1.29,'glass_soft')
        walls(m,p,q,4.19,'panel',score=True)
    face,w=wall_frame(b,c)
    # A deep portal. The sloping roof return is wider at the north end.
    inset0,inset1=1.52,3.78
    curtain(face,(0.,inset0),(w,inset1),.08,24.14,1.27,'glass_soft',4.01,True)
    panel(face,'steel',0.,w,.02,25.8,25.55,27.33,26.53,.171)
    face.poly('slate',[(0.,0.,25.8),(0.,inset0,24.14),(w,inset1,24.14),(w,0.,25.55)])
    for x,y in [(0,inset0),(w,inset1)]:
        face.box('post',x,y/2,.04,.527,y+.07,27.28 if x==0 else 26.47)
    for i in range(4):
        x=(i+.5)*3.4+2.6
        for side in [-1,1]:
            u=x+.68*side
            y=inset0+(inset1-inset0)*u/w
            face.box('glass_dark',u,y-.154,.13,1.311,.221,3.16)
            face.box('steel',x+.097*side,y-.334,.91,.04,.069,1.19)
    m.merge(face)
    m.horizontal('paving',sh.Polygon([p[:2] for p in (t,b,c,d,e,h,j,k)]),.074,-.44)
    g,w=wall_frame(e,h)
    g.box('panel',w*.39,-2.56,.02,13.49,5.32,13.03)
    g.box('stone',w*.39,-2.56,13.04,13.68,5.49,.27)
    for dx in (-5.6,0.,5.6):
        g.box('glass_dark',w*.39+dx,-5.3,1.03,1.09,.18,9.4)
    m.merge(g)
    gallery(m,r)


def build(site, dst, plaque=None):
    r=plan(site)
    note='OSM / aerial 05+10 / university VR 3 and 3-03 / ADINJU 87'
    for key,fn in [('Tower',tower),('West',west),('Hall',auditorium)]:
        m=Mesh(z=site.level['w99814435'])
        if key=='Tower':
            fn(m,r)
            terrace(m,r)
        elif key=='Hall':
            fn(m,r,plaque)
            note += ' / private photo relief' if plaque else ' / Noto Sans CJK SC placeholder'
        else:
            fn(m,r)
        info=m.save(dst,'Jingwen_'+key,'Jingwen',note=note)
        print(key,info['triangles'])

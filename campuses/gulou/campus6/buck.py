"""A10661, NJU Archives. Datum is exterior ground. Drawing east is model -Y here.

The published dimension chain governs the east wall and roof levels. The drawing
scales along the other axis are from the floor plan. This is not a survey of
contents, roof construction or the present use of private rooms.
"""
from math import pi, tau, sin, cos
from kit import Batch, Edge, rectangle, edges, letters

FLOOR, SECOND, EAVE, RIDGE, PEAK = 1.070, 4.200, 7.230, 11.800, 12.715


def sash(e,x,base,w,h,shutters=False,curtains=False):
    for u in (-w*.5,0,w*.5):
        e.box('shutter',x+u,.012,base+h/2,.072,.118,h)
        e.box('varnish',x+u,-.112,base+h/2,.083,.134,h+.082)
    e.face('clear_glass',x,0,base+h/2,w,h)
    for j in range(5):
        e.box('wood',x,.038,base+h*j/4,w,.083,.061 if j%2==0 else .033)
    e.box('granite',x,.047,base-.064,w+.205,.487,.133)
    e.box('dunbrick',x,0,base+h+.102,w+.18,.395,.222)
    for j in range(12):
        e.box('joint',x+(j-5.5)*w/11,.2,base+h+.113,.009,.012,.202)
    if shutters:
        for side in (-1,1):
            width=w*.42
            u=x+side*(.5*w+.5*width+.073)
            e.box('shutter',u,.209,base+h/2,width,.075,h+.054)
            for j in range(22):
                e.box('wood',u,.257,base+.062+j*(h-.124)/21,width-.086,.035,.046)
            for j in (.23,.8):
                e.box('steel',u-.31*side*width,.271,base+j*h,width*.28,.052,.044)
    if curtains:
        e.rod('mahogany',(x-w*.73,-.304,base+h+.12),(x+w*.73,-.304,base+h+.12),.026)
        for side in (-1,1):
            for j in range(7):
                u=x+side*w*(.264+.055*j)
                v=x+side*w*(.503+.022*j)
                for a,b,y,z in [(u,v,base+h+.127,base+.51),(v,u,base+.51,FLOOR+.2)]:
                    e.rod('linen' if j%2 else 'birch',(a,-.305-.021*(j%2),y),
                          (b,-.317-.021*(j%2),z),.047,.94,6)
            e.box('brass',x+side*w*.567,-.327,base+.51,w*.23,.125,.045)


def wall(g,t,p,q,windows,entry=None,upper=True,first=True):
    a=Edge(g,p,q)
    e=Edge(t,p,q)
    for level,(z,top) in enumerate(((FLOOR,SECOND),(SECOND,EAVE))):
        if not level and not first or level and not upper:continue
        cursor=0
        def span(x0,x1,bottom,head):
            if x1-x0<.001 or head-bottom<.001:return
            u=(x0+x1)/2
            a.box('graybrick',u,0,(bottom+head)/2,x1-x0,.359,head-bottom)
            a.box('cream',u,-.18,(bottom+head)/2,x1-x0,.023,head-bottom)
        gaps=sorted(windows[level])
        if entry and level==0:
            gaps=sorted(gaps+[(entry,2.)])
        for x,w in gaps:
            l,r=x-w/2,x+w/2
            span(cursor,l,z,top)
            if not level and x==entry:
                span(l,r,z+2.43,top)
                for side in (-1,1):
                    a.box('mahogany',x+.975*side,0,z+1.215,.117,.409,2.43)
                    for u in (-.12,.12):
                        a.box('varnish',x+side*.819+u,-.127,z+1.106,.057,.114,2.23)
                    for j in range(7):
                        a.box('shutter',x+side*.819,-.127,z+.59+j*.275,.26,.12,.031)
                    a.box('wood',x+side*.819,-.125,z+.295,.263,.117,.59)
                a.box('varnish',x,0,z+2.345,2.05,.375,.17)
                for j in range(6):
                    a.box('shutter',x+(j-2.5)*.26,0,z+2.124,.052,.121,.33)
                a.box('varnish',x,0,z+1.993,1.42,.127,.07)
                # Open the two leaves inward and retain a clear central path.
                for u in (-.683,.683):
                    a.box('wood',x+u,-.442,z+.99,.091,.68,1.98)
                    for j in range(3):
                        a.box('varnish',x+u,-.44,z+.371+j*.625,.12,.51,.542)
                    t.ball('brass',*a.pos(x+.91*u,-.72,z+.93),.044,.044,.044)
            else:
                base=z+(.545 if not level else .628)
                high=1.815 if not level else 1.795
                span(l,r,z,base)
                span(l,r,base+high,top)
                sash(e,x,base,w,high,level and w>1.21,w>.71 and not level)
                if not level and w>.72:
                    a.box('basalt',x,.166,.536,w*.81,.083,.768)
                    a.box('shutter',x,.212,.545,w*.74,.059,.684)
                    for j in range(9):
                        e.box('joint',x,.248,.216+j*.075,w*.71,.054,.033)
            cursor=r
        span(cursor,a.length,z,top)
        a.box('shutter',a.length/2,-.215,z+.086,a.length,.1,.171)
        a.box('mahogany',a.length/2,-.214,top-.272,a.length,.11,.081)
        if level:
            for zz,dep,h,k in [(SECOND-.129,.45,.115,'granite'),(SECOND-.034,.527,.114,'lightstone'),
                               (EAVE-.31,.431,.117,'dunbrick'),(EAVE-.188,.591,.112,'brick'),
                               (EAVE-.045,.764,.153,'granite')]:
                a.box(k,a.length/2,0,zz,a.length+.231,dep,h)
    if first:
        a.box('granite',a.length/2,0,.55,a.length+.09,.394,1.1)
        for z in (.178,.42,.66,.9):
            e.box('joint',a.length/2,.202,z,a.length,.015,.011)
        a.box('lightstone',a.length/2,0,1.02,a.length+.04,.434,.094)


def porch(g,t):
    g.box('granite',-.08,-6.165,.501,3.55,2.115,1.0)
    g.box('lightstone',-.08,-6.251,1.025,3.689,2.24,.09)
    for i in range(7):
        h=FLOOR*(7-i)/7
        g.box('limestone',-.08,-7.537-.301*i,h*.5-.204,1.979,.303,h+.312)
        t.box('lightstone',-.08,-7.568-.301*i,h-.026,2.021,.331,.052)
    g.box('granite',-.08,-6.235,4.018,3.584,2.281,.23)
    g.box('lightstone',-.08,-6.235,4.146,3.795,2.38,.108)
    for side in (-1,1):
        x=-.08+1.418*side
        for base,top,r,r1,k in [(1.07,1.32,.275,.275,'granite'),
                                (1.314,1.447,.261,.202,'lightstone'),(1.44,3.652,.205,.174,'limestone'),
                                (3.643,3.792,.179,.257,'lightstone'),(3.786,3.842,.29,.29,'granite')]:
            t.rod(k,(x,-7.002,base),(x,-7.002,top),r,r1/r,20)
        for z,r in [(1.405,.216),(1.491,.211),(3.621,.19),(3.687,.203)]:
            t.ring('granite',(x,-7.002,z),r,.023,26)
        g.box('lightstone',x,-7.002,3.873,.615,.612,.099)
        for i in range(2):
            u=-.08+side*1.079
            v=-7.573-1.72*i
            z=.967-.756*i
            g.box('granite',u,v,z/2,.277,.311,z+.822)
            g.box('lightstone',u,v,z+.449,.327,.351,.117)
        t.rod('lightstone',(-.08+side*1.079,-7.579,1.37),(-.08+side*1.079,-9.296,.608),.109,n=8)
        for i in range(4):
            g.box('granite',-.08+side*1.079,-7.79-.357*i,.409-.146*i,.217,.36,1.112-.235*i)
    for e in edges(t,rectangle(3.115,1.813,-.08,-6.17))[:2]+edges(t,rectangle(3.115,1.813,-.08,-6.17))[3:]:
        n=round(e.length/.129)
        for j in range(n+1):
            e.box('limestone',e.length*j/n,0,4.594,.066,.068,.797)
        e.box('white',e.length/2,0,5.012,e.length+.141,.168,.103)
    e=Edge(t,(-1.81,-5.22),(1.664,-5.22))
    e.box('wood',1.74,1.001,3.672,2.38,.095,.439)
    letters(e,'赛珍珠纪念馆',1.74,3.672,1.059,.251,.364)


def roof(g,t):
    # Overlapping hip roofs, lower on the two short wings.
    for cx,cy,w,d,top,ridge in [(-.09,0,14.205,11.93,RIDGE,3.91),
                                  (-5.79,1.017,8.429,8.132,10.094,3.598),
                                  (5.55,1.053,8.822,8.415,10.84,3.808)]:
        g.box('wood',cx,cy,EAVE+.061,w+.136,d+.131,.142)
        g.frustum('slate',cx,cy,EAVE+.132,w,d,top,ridge,.158)
        t.rod('ridge',(cx-ridge/2,cy,top),(cx+ridge/2,cy,top),.088,n=10)
        for i in (-1,1):
            for j in (-1,1):
                t.rod('ridge',(cx+i*w/2,cy+j*d/2,EAVE+.132),
                      (cx+i*ridge/2,cy+j*.073,top),.085,n=9)
            for j in range(1,31):
                a=j/31
                y=cy+i*((d/2)*(1-a)+.079*a)
                x=(w+a*(ridge-w))/2
                z=EAVE+.133+(top-EAVE-.132)*a
                t.rod('ridge',(cx-x,y,z),(cx+x,y,z),.021,n=5)
            t.rod('coal',(cx-w/2,cy+i*d/2,EAVE+.086),(cx+w/2,cy+i*d/2,EAVE+.086),.071,n=8)
    # Projecting dormer with cheeks and two sloped, independent roof planes.
    g.box('dunbrick',.05,-4.131,8.815,2.91,1.892,1.892)
    e=Edge(t,(-2.16,-5.072),(2.152,-5.072))
    for u in (-.815,0,.815):
        e.box('pane',u+2.21,.163,8.833,.764,.057,1.291)
        sash(e,u+2.21,8.189,.769,1.257)
        for j in range(5):
            e.box('lightstone',u+2.21,.206,8.189+j*.314,.811,.071,.045)
        for d in (-.389,0,.389):
            e.box('lightstone',u+2.21+d,.209,8.813,.05,.06,1.274)
    pts=[(-2.06,-5.417,9.55),(2.16,-5.417,9.55),(.05,-5.417,11.198)]
    g.add('weather',pts+[(x,-.15,z) for x,y,z in pts],[(0,1,2),(3,5,4),(1,0,3,4),(2,1,4,5),(0,2,5,3)])
    for s in (-1,1):
        x=.05+s*2.218
        t.face('slate',[(.05,-5.57,11.302),(x,-5.57,9.63),(x,-.107,9.63),(.05,-.107,11.302)][::s])
        t.rod('zinc',(x,-5.571,9.581),(.05,-5.571,11.302),.095,n=6)
        for j in range(1,18):
            t.box('granite',.05+s*.113*j,-5.427,10.36-j*.044,.047,.035,1.62-j*.092)
    t.box('lightstone',.05,-5.325,9.541,4.635,.542,.132)
    for x,y,z,w in [(-7.192,.12,10.914,.616),(-3.83,4.817,12.262,1.157),
                    (-1.299,.571,PEAK,.493),(6.681,2.475,12.213,.593),(9.071,.849,12.262,.598)]:
        g.box('graybrick',x,y,(EAVE+z)/2-.232,w,.657,z-EAVE+.027)
        g.box('brick',x,y,z-.479,w+.14,.754,.502)
        g.box('granite',x,y,z-.207,w+.243,.851,.093)
        g.box('lightstone',x,y,z-.15,w+.112,.73,.09)
        g.box('brick',x,y,z-.057,w+.175,.754,.114)
        for side in (-1,1):
            for j in range(round(w/.315)):
                t.box('coal',x-w*.5+(j+.5)*w/round(w/.315),y+side*.384,z-.459,.203,.032,.237)
    for x,y in ((-6.393,-5.424),(6.993,-5.424),(-6.382,5.427),(6.965,5.427)):
        t.rod('coal',(x,y,.211),(x,y,7.047),.061,n=10)
        t.rod('coal',(x,y,7.047),(x,y*1.1,7.302),.064,n=10)
        for j in range(5):
            t.ring('zinc',(x,y,1.155+j*1.3),.063,.017,12)


def parlour(g,t):
    # First floor. The fireplace on the west wall and two armchairs are visible
    # in the archives photo. Side table, objects and colours are interpretive.
    g.box('graybrick',-3.983,4.969,2.52,1.78,.594,2.931)
    t.box('wood',-3.983,4.625,1.663,1.637,.257,1.241)
    t.box('basalt',-3.983,4.475,1.536,1.32,.173,.951)
    t.box('coal',-3.983,4.344,1.487,.916,.116,.819)
    for j in range(4):
        t.rod('bark',(-4.34,4.213,1.129+j*.071),(-3.627,4.276,1.163+j*.071),.062,n=8)
    for z,w,d,h in [(2.103,1.75,.411,.184),(2.226,1.889,.564,.105),(2.303,2.03,.609,.064)]:
        t.box('varnish',-3.983,4.465,z,w,d,h)
    t.box('brass',-4.111,4.629,2.989,.895,.064,1.097)
    t.box('linen',-4.111,4.587,2.989,.801,.034,1.014)
    t.box('jade',-4.111,4.551,3.011,.675,.045,.79)
    for i in range(4):
        t.ball('olive' if i%2 else 'moss',-4.324+i*.137,4.515,2.792,.133,.024,.1+i%3*.054)
    t.ball('brass',-3.423,4.333,2.517,.21,.071,.21,16)
    t.ring('bronze',(-3.423,4.269,2.517),.17,.014,19,(0,1,0))
    for y in (1.615,4.169):
        t.box('mahogany',-1.874,y,2.076,.477,.072,2.015)
    t.box('mahogany',-1.874,2.891,1.165,.459,2.606,.225)
    for i in range(7):
        t.box('wood',-1.874,2.891,1.29+i*.29,.461,2.559,.047)
    for i in range(24):
        for j in range(5):
            t.box(('mahogany','jade','bronze','varnish','book','fabric')[(j*7+i)%6],
                  -1.907,1.823+i*.093,1.434+.29*j,.253,.076,.218+.019*(i%3))
    for side in (-1,1):
        a=Batch()
        for x,y in rectangle(.711,.637):
            a.rod('mahogany',(x*1.08,y*1.08,FLOOR),(x,y,FLOOR+.302),.033,1.74,n=9)
        k='fabric' if side==-1 else 'chestnut'
        a.ball(k,0,.333,1.792,.501,.203,.626,17,10)
        a.ball(k,0,0,1.393,.493,.489,.192,17,8)
        a.ball('birch' if side==-1 else 'fabric',0,-.061,1.528,.43,.415,.119,18,7)
        for s in (-1,1):
            a.ball(k,.432*s,-.025,1.684,.112,.422,.147,13)
            a.rod('varnish',(.431*s,-.29,1.312),(.445*s,-.317,1.691),.044,1.33,9)
            a.ring('brass',(.441*s,-.407,1.691),.083,.008,15,(0,-1,0))
        for row in range(3):
            for j in range(4):
                a.ball('brass',(j-1.5)*.147,.148,1.803+.123*row,.013,.031,.013,7,4)
        t.append(a,-3.964+side*.899,3.301,0,-side*.368)
    t.rod('varnish',(-3.97,3.145,1.138),(-3.97,3.145,1.648),.052,1.79,12)
    for z,r in ((1.174,.225),(1.638,.279),(1.679,.326)):
        t.rod('mahogany',(-3.97,3.145,z-.029),(-3.97,3.145,z+.025),r,n=24)
    t.box('jade',-4.009,3.111,1.733,.297,.228,.049,-.25)
    t.box('paper',-4.009,3.111,1.757,.277,.221,.019,-.25)
    t.box('book',-4.009,3.111,1.773,.289,.23,.012,-.25)
    # Two stools with shaped feet seen in the room photograph.
    for side in (-1,1):
        a=Batch()
        for x,y in rectangle(.551,.338):
            a.rod('mahogany',(1.077*x,1.106*y,FLOOR),(x*.83,y*.916,FLOOR+.161),.024,1.213,n=9)
            a.rod('mahogany',(x*.83,y*.916,FLOOR+.161),(x,y,FLOOR+.362),.029,1.455,n=9)
            a.ball('walnut',x,y,FLOOR+.267,.044,.044,.061)
        a.box('wood',0,0,1.416,.622,.42,.089)
        a.ball('mahogany',0,0,1.484,.372,.27,.082,19,9)
        t.append(a,-3.999+side*1.191,2.197,0,-side*.521)
    t.rod('porcelain',(-3.85,3.291,1.709),(-3.85,3.291,1.825),.041,1.345,15)
    t.ring('porcelain',(-3.795,3.29,1.767),.032,.009,14,(0,1,0))
    t.rod('coffee',(-3.85,3.291,1.822),(-3.85,3.291,1.827),.049,n=15)
    # Six-arm brass chandelier.
    t.rod('bronze',(-3.981,.109,3.081),(-3.981,.109,4.007),.026,n=11)
    for z,r in [(3.173,.117),(3.444,.085),(3.672,.057),(3.931,.123)]:
        t.ball('brass',-3.981,.109,z,r,r,r*1.23)
    for j in range(6):
        u,v=cos(tau*j/6),sin(tau*j/6)
        p=(-3.981,.109,3.258)
        for r,z in ((.197,3.194),(.344,3.127),(.424,3.178),(.424,3.29)):
            q=(-3.981+r*u,.109+r*v,z)
            t.rod('brass',p,q,.016,n=8)
            p=q
        t.rod('linen',p,(p[0],p[1],3.483),.034,n=9)
        t.ball('lampglass',p[0],p[1],3.537,.047,.047,.085)


def rooms(g,t):
    # Internal partitions are interrupted at actual portal locations, including
    # the wide route from the east entrance into the parlour.
    def run(p,q,base=FLOOR,top=SECOND):
        e=Edge(g,p,q)
        e.box('cream',e.length/2,0,(base+top)/2,e.length+.057,.206,top-base)
        if base==FLOOR:
            e.box('mahogany',e.length/2,0,FLOOR+.114,e.length+.08,.281,.228)
        e.box('wood',e.length/2,0,top-.267,e.length+.06,.252,.09)
    for x,segments in [(-1.503,[(-5.23,-3.619),(-1.67,-.51),(-.121,5.174)]),
                       (1.261,[(-5.23,-3.56),(-2.553,-.441),(.324,5.211)])]:
        for y,v in segments:run((x,y),(x,v))
        for y0,y1 in zip(segments[:-1],segments[1:]):
            y,v=y0[1],y1[0]
            run((x,y),(x,v),3.426)
            for line in (y,v):
                t.box('wood',x,line,2.26,.299,.121,2.379)
            t.box('mahogany',x,(y+v)/2,3.394,.303,v-y+.137,.142)
    for a,b in [((1.256,-.414),(5.216,-.414)),((6.258,-.414),(6.847,-.414)),
                ((6.847,-2.1),(6.847,.949)),((6.847,.949),(8.239,.949)),
                ((2.338,-.411),(2.338,1.64)),((2.33,1.64),(4.551,1.64)),
                ((5.324,5.118),(5.324,2.68)),((1.261,-.411),(.78,-.411))]:
        run(a,b)
    for x in (-1.5,1.41,5.21):
        run((x,-5.131),(x,5.131),SECOND,EAVE-.039)
    # Open stairwell, dog-leg turn to the upper floor.
    g.box('wood',-.107,4.47,2.606,2.552,1.46,.142)
    for side in (-1,1):
        u=-.684 if side<0 else .462
        y0,y1=(1.134,3.582) if side<0 else (3.582,1.134)
        z0=FLOOR+(0 if side<0 else (SECOND-FLOOR)/2)
        for offset in (-.529,.529):
            t.rod('wood',(u+offset,y0,z0+.026),(u+offset,y1,z0+1.404),.098,n=6)
        for j in range(10):
            z=FLOOR+(SECOND-FLOOR)*(j+1+(10 if side>0 else 0))/20
            v=1.134+(j if side<0 else 9-j)*.272
            t.box('mahogany',u,v,z-.102,1.153,.282,.204)
            t.box('chestnut',u,v,z-.024,1.169,.313,.048)
            t.rod('varnish',(u-side*.531,v,z),(u-side*.531,v,z+.882),.043,n=8)
            for level in (.13,.71):
                t.ball('walnut',u-side*.531,v,z+level,.064,.064,.104)
            if j:
                t.rod('wood',prev,(u-side*.531,v,z+.876),.055,n=10)
            prev=(u-side*.531,v,z+.876)
    parlour(g,t)


def house(main,detail,record):
    g,t=Batch(),Batch()
    # Plan from west wall to portico, published 18.685 m across east elevation.
    u,v=-9.3425,9.3425
    left,right=-6.2275,6.8275
    ring=[(left,-5.22),(right,-5.22),(right,-2.261),(v,-2.261),(v,5.22),
          (left,5.22),(left,3.26),(u,3.26),(u,-2.035),(-7.661,-2.035),
          (-6.493,-3.212),(-6.493,-4.137),(left,-4.451)]
    g.wall('granite',ring,-.652,.985)
    g.wall('mahogany',ring,.985,FLOOR-.005)
    for k in range(95):
        x=left+.0687+k*.1374
        for j in range(7):
            t.box(('walnut','oak','satin','oak')[(k*k+j+k//3)%4],x,-4.458+j*1.484,
                  FLOOR-.003,.135,1.481,.006)
    # Stairwell cut through ceiling. Extra wings are separate floor slabs.
    for a,b,y,w in [(left,-1.48,0,10.44),(1.27,right,0,10.44),(-1.48,1.27,-2.154,6.132),
                    (right,v,1.48,7.48),(u,left,.612,5.295)]:
        g.box('cream',(a+b)/2,y,SECOND-.116,b-a,w,.232)
    g.wall('cream',ring,EAVE-.203,EAVE)
    front=[[(1.455,.954),(2.845,.954),(9.693,.981),(11.082,.981)],
           [(2.209,1.39),(5.166,.79),(6.16,.924),(7.153,.79),(10.421,1.418)]]
    wall(g,t,ring[0],ring[1],front,6.146)
    for i,windows in [(1,[(1.421,.867)]),(2,[(1.207,1.087)]),
                      (3,[(1.302,.917),(3.588,1.277),(6.063,.986)]),
                      (4,[(1.309,.976),(3.248,.832),(5.312,1.331),(9.554,.976),(11.602,.923),(14.03,1.118)]),
                      (5,[]),(6,[(1.568,1.919)]),(7,[(1.091,1.044),(2.686,1.131),(4.187,1.)]),
                      (8,[]),(9,[(.871,.957)]),(10,[]),(11,[]),(12,[])]:
        wall(g,t,ring[i],ring[(i+1)%len(ring)],[windows,windows])
    # Secondary south return and the small run of steps drawn to its left.
    g.box('wood',-8.49,-2.246,2.19,1.138,.158,2.281)
    for side in (-1,1):
        t.box('shutter',-8.49+side*.621,-2.252,2.23,.103,.225,2.342)
        for j in range(5):
            t.box('varnish',-8.49+side*.261,-2.34,1.321+j*.429,.453,.054,.34)
    t.box('lightstone',-8.49,-2.261,3.456,1.421,.318,.165)
    t.box('pane',-8.49,-2.244,5.694,1.15,.157,1.901)
    for j in range(3):
        t.box('shutter',-9.075+j*.579,-2.342,5.69,.074,.1,1.845)
    for j in range(5):
        t.box('wood',-8.49,-2.342,4.756+.465*j,1.187,.084,.062)
    for j in range(7):
        z=FLOOR*(7-j)/7
        g.box('granite',-8.489,-2.493-j*.298,z/2-.075,1.574,.314,z+.15)
    for side in (-1,1):
        x=-8.49+.821*side
        for j in range(3):
            z=1.156-.342*j
            g.box('lightstone',x,-2.633-j*.678,z/2,.197,.676,z)
    porch(g,t)
    roof(g,t)
    rooms(g,t)
    main.append(g,a=pi/2)
    detail.append(t,a=pi/2)
    return {'reference':'NJU Archives A10661, drawings and restored interior',
            'east_width':18.685,'east_chain':[3.115,4.385,.57,2.385,.57,5.145,2.515],
            'levels_above_grade':[FLOOR,SECOND,EAVE,PEAK],'east_entry_local':[5.22,-.08,FLOOR],
            'access':'East steps, vestibule, furnished parlour, stair',
            'estimate':'Other dimensions scaled from plan. Furnishings and finishes approximate. Solid basement.'}

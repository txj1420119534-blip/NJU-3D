"""Studied western façades, the white hillside building and northern laboratory bays."""
from math import pi, sin, cos
from random import Random

from kit import edges, distance, rings, simplify, lines
from facade import glazing, bay, light_room, entrance, services, coping, plant_unit


def sides(g,row):
    for ring_index,ring in enumerate(rings(row)):
        for a,b in edges(simplify(ring,.11)):
            d=distance(a,b)
            yield g.side(a,b),d,ring_index


def floors(g,row,levels):
    for i,h in enumerate(levels):
        g.slab('ash' if i==len(levels)-1 else 'paver',row,h-.224 if i else -1.21,h)


def hospital(g,row):
    # The two inner courts, north and south driveways and east walks are surveyed.
    levels=(.164,4.436,8.44)
    floors(g,row,levels)
    frame=g.turn(*row['anchor'],row['yaw'])
    for q,d,inside in sides(g,row):
        mx,my=frame.local(*q.at(d/2,0))
        if not inside:
            if my<-14.:
                doors=(10.44,)
            elif my>14.:
                doors=(-27.18,5.11)
            elif mx>29.:
                doors=(-6.69,14.22)
            else:
                doors=()
        else:
            doors=()
        n=max(1,round(d/(3.48 if inside else 3.77)))
        w=d/n
        portals=set()
        for value in doors:
            portals.add(min(range(n),key=lambda j:abs(frame.local(*q.at(w*(j+.5),0))[int(mx>29.)]-value)))
        for i in range(n):
            p=w*(i+.5)
            # The west and south ground floors are recessed behind the cornice.
            for j,(z,top) in enumerate(zip(levels,levels[1:])):
                h=top-z
                recess=1.21 if not inside and not j and (mx<0 or my<0) else .088
                if i in portals and j==0:
                    entrance(q,p,z,w,h,'ashlar',shade=False)
                    if my<-14.:
                        q.box('ashlar',p,-1.19,z-.38,w*3.17,2.37,.394)
                        q.slope('ashlar',p,-2.93,z-.37,w*2.1,1.16,.18,.211)
                        q.box('glass_silver',p,-1.88,4.09,14.78,4.73,.084)
                        q.box('steel',p,-4.21,3.923,14.83,.121,.265)
                        q.box('limestone',p,-4.28,4.03,14.83,.107,.097)
                        q.box('lamp_white',p,-3.975,3.964,12.,.135,.106)
                        for off in (-6.77,-5.3,-2.4,0.,2.4,5.3,6.77):
                            q.box('aluminium',p+off,-1.82,4.03,.096,4.77,.127)
                        for sign in (-1,1):
                            q.box('steel',p+sign*6.77,-3.93,-.28,.124,.189,4.38)
                        q.letters('南京大学医院',p,-.102,4.99,.65,'steel')
                    else:
                        q.box('aluminium',p,-.95,3.921,w+.42,2.24,.133)
                    continue
                bay(q,p,z,w,h,8*i+j,'white',opening=.68 if not inside else .61,bottom=.087,head=.116,
                    depth=.376,recess=recess,frame='steel',count=3,glass='glass_shop' if i%4 else 'glass_shadow',
                    room=0<i<n-1)
                if i in (0,n-1):
                    q.box('glass_shadow',p,recess+.586,z+h*.084,w*.69,.064,h*.801)
                if not inside and i%4 in (1,2):
                    for s in range(6):
                        q.box('steel',p+(.104*s-.26)*w,recess+.109,z+h*.084,.068,.187,h*.806)
            if i%4==0 and not inside:
                q.box('limestone',p-w*.456,.216,-.36,.414,.68,4.63)
        for z,h in ((4.02,.71),(8.016,.62)):
            q.box('porcelain',d/2,.118,z,d,.315,h)
            q.box('mortar',d/2,-.071,z,d,.052,.033)
            lines(q,d/2,-.058,z,d,h,max(1,n*3),2)
    coping(g,row,8.44,.63,'white')
    frame.box('ashlar',11.52,-8.62,8.43,11.,5.92,1.32)
    for i in range(4):
        frame.repeat('clinic_fan',plant_unit,-12.47+1.74*i,-7.71,8.44)


def dispatch(g,row):
    # A compact dark masonry volume with a crenellated profile.
    levels=(.116,4.028,8.17)
    floors(g,row,levels)
    frame=g.turn(*row['anchor'],row['yaw'])
    for q,d,inside in sides(g,row):
        mx,my=frame.local(*q.at(d/2,0))
        main=not inside and my<-14.
        n=max(1,round(d/(4.86 if main else 4.21)))
        w=d/n
        for i in range(n):
            p=w*(i+.5)
            for j,z in enumerate(levels[:2]):
                h=levels[j+1]-z
                if main and i==n//2 and not j:
                    entrance(q,p,z,w,h,'slate',False)
                elif main and j and 0<i<n-1:
                    q.box('slate',p,.28,z,w,.57,h)
                else:
                    bay(q,p,z,w,h,i+j,'graphite' if inside else 'slate',opening=.31 if not j else .451,
                        head=.29 if not j else .14,bottom=.291 if not j else .112,frame='aluminium',
                        glass='glass_shadow',count=2,room=0<i<n-1)
                    if i in (0,n-1):
                        q.box('darkroom',p,.43,z+h*.084,w*.521,.091,h*.83)
            if not main and not inside:
                q.box('slate',p-.45*w,-.206,3.21,.39,.947,5.85)
        if main:
            q.box('slate',d/2,-.224,4.61,19.18,.49,.231)
            q.box('burgundy',d/2,-.473,4.696,18.95,.083,.087)
            q.slope('steel',8.93,-1.28,4.33,10.16,2.64,1.13,.158)
            for s in (-1,1):
                q.box('slate',8.93+s*4.81,-1.28,-.09,.32,2.81,4.53)
            for p in (3.12,30.24):
                q.box('limestone',p,-.401,4.38,1.81,.866,3.21)
                glazing(q,p,-.867,4.56,1.57,2.72,'glass_shadow',2)
            for j in range(13):
                q.box('ash',d*.5,-.017,.21+j*.621,d,.047,.019)
            q.letters('校园110报警中心',d*.51,-.51,5.58,.91,'enamel')
            for p in (d*.26,d*.61):
                for i in range(4):
                    for j in range(5):
                        q.box('brick',p+.178*i,-.019,6.69+j*.186,.133,.089,.133)
            for p in (d*.13,d*.82):
                q.box('slate',p,.154,8.,6.51,.48,1.51)
    coping(g,row,8.17,.964,'slate')
    # Vary the skyline with three structural fins and an oblique roof return.
    for x,y,w,rise in ((-12.,-9.,8.7,1.8),(0.,-12.02,7.21,3.21),(9.9,-9.67,7.6,2.84)):
        q=frame.turn(x,y,-.25)
        q.slope('slate',0,0,8.32,w,4.62,rise,.206)
        q.box('slate',0,2.31,8.17,w,.38,rise+.35)
        for u in (-1,1):
            a=u*(w-.088)*.5
            pts=[(a+t,y,z) for t in (-.044,.044)
                 for y,z in ((-2.31,8.32),(2.31,8.32),(2.31,8.32+rise))]
            q.add('slate',pts,[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)])
        for s in (-1,1):
            q.box('slate',s*(w-.21)/2,0,8.17,.22,4.66,.87)


def wedge(g,x,y,w,d,rise):
    """A shallow folded skylight, high edge to the north."""
    g.slope('porcelain',x,y,11.49,w,d,rise,.193)
    g.box('glass_sage',x,y+d/2,11.45,w,.099,rise+.208)
    for i in range(7):
        g.box('aluminium',x+(i/6-.5)*w,y+d/2,11.45,.069,.16,rise+.25)
    for side in (-1,1):
        a=x+side*(w-.088)*.5
        vertices=[(a+t,y+v,z) for t in (-.044,.044)
                  for v,z in ((-d/2,11.45),(d/2,11.45),(d/2,11.49+rise))]
        g.add('ashlar',vertices,[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)])


def relations(g,row):
    # From XL-7-04 left: projecting white upper prism, recessed glazed low storey,
    # long strip glazing with offset square punches and a folded roofline.
    levels=(.24,5.04,10.91)
    floors(g,row,levels)
    frame=g.turn(*row['anchor'],row['yaw'])
    for i,(q,d,_) in enumerate(sides(g,row)):
        n=max(1,round(d/4.17))
        w=d/n
        open_end=i in (5,6,7)
        for j in range(n):
            p=w*(j+.5)
            if i in (5,6,7) and j in (1,2):
                # The underside of the eastern projection is visible from the hill.
                q.box('steel',p,3.2,.142,.31,.34,4.98)
                glazing(q,p,5.2,.36,w,4.65,'glass_shadow',3)
            elif i in (1,5,9) and j==n//2:
                entrance(q,p,.239,w,4.8,'ashlar')
            elif j%4==2 and not open_end:
                q.box('porcelain',p,.37,.21,w,.62,4.94)
            else:
                bay(q,p,.24,w,4.83,5*i+j,'limestone',opening=.89,bottom=.077,head=.115,
                    recess=1.72 if open_end else .646,frame='steel',glass='glass_shadow',count=3,
                    room=1<j<n-2)
                if not 1<j<n-2:
                    q.box('darkroom',p,2.187 if open_end else 1.26,.46,w*.9,.058,4.31)
        q.box('porcelain',d/2,.146,4.69,d,.391,1.44)
        q.box('porcelain',d/2,.161,9.02,d,.403,2.55)
        # Broad recessed slot alternating with a few narrow punched windows.
        k=0
        while k<n:
            if k%6==0:
                q.box('porcelain',(k+.5)*w,.23,6.09,w,.43,3.01)
                k+=1
            elif k%6==1:
                bay(q,(k+.5)*w,6.09,w,3.01,i+k,'porcelain',opening=.27,bottom=.23,head=.41,
                    glass='glass_shadow',count=1)
                k+=1
            else:
                bays=min(4,n-k)
                mid=(k+bays*.5)*w
                width=w*bays
                glazing(q,mid,.22,6.098,width,2.96,'glass_shadow',max(2,bays*3),False,'darkmetal')
                if k+bays<n:
                    light_room(q,mid,.43,6.11,width,2.93,k+i,depth=2.81)
                else:
                    q.box('darkroom',mid,.62,6.111,width,.066,2.943)
                q.box('steel',mid,.13,6.063,width,.34,.086)
                k+=bays
        if d>13. and i%3!=1:
            for t in (.32,.76):
                q.box('darkmetal',t*d,-.037,10.134,.701,.091,.642)
        if d>18:
            lines(q,d/2,-.054,9.081,d,2.43,max(3,round(d/1.26)),2,'limestone')
    coping(g,row,10.91,.53,'porcelain')
    # Inboard attic band binds the folds to the cornice.
    frame.box('white',15.47,20.6,10.87,13.83,32.49,.693)
    for j in range(3):
        wedge(frame,16.6-j*1.16,9.2+j*9.66,12.67,8.93,1.71)
    for j in range(3):
        q=frame.turn(-19.+5.24*j,-24.+6.9*j,-.395)
        q.box('white',0.,0.,10.88,10.38,7.46,.642)
        wedge(q,0.,0.,10.1,7.24,1.15)


def studies(g,row,key):
    """Neutral laboratory volumes where only plan, use or broad aerial cues are known."""
    major=key in ('northwest','northeast')
    square=key=='quantum'
    low=key in ('annex25','service3')
    levels=(.12,4.98,9.14,13.3,17.46,21.62) if major else (
            (.14,6.28) if square else (.093,3.96) if low else (.13,3.93,7.73))
    floors(g,row,levels)
    frame=g.turn(*row['anchor'],row['yaw'])
    accent={'northwest':'clay','northeast':'graphite','quantum':'ashlar'}.get(key,'slate')
    for i,(q,d,inside) in enumerate(sides(g,row)):
        nx=max(1,round(d/(3.94 if major else 3.33)))
        w=d/nx
        front=frame.local(*q.at(d/2,0))[1]<(-12 if square or major else -.5)
        for j in range(nx):
            p=(j+.5)*w
            for m,z in enumerate(levels[:-1]):
                h=levels[m+1]-z
                if j==nx//2 and front and not m and not inside and d>5.9:
                    if square:
                        q.box('ashlar',p,.115,z,w,.24,h)
                        q.box('steel',p,-.048,z,w*.9,.14,4.07)
                        for k in range(17):
                            q.box('aluminium',p,-.118,z+.22*k,w*.87,.041,.052)
                        q.box('slate',p,-.741,z+4.21,w*1.16,1.93,.183)
                    else:
                        entrance(q,p,z,w,h,'slate')
                elif d<2.86 or (not inside and (j==0 or j==nx-1) and d>11.):
                    q.box(accent,p,.2,z,w,.38,h)
                elif square:
                    bay(q,p,z,w,h,i+j,'ashlar',opening=.62,bottom=.414,head=.212,
                        frame='steel',glass='glass_shadow',count=2)
                else:
                    tag='porcelain' if inside or major else 'ashlar'
                    bay(q,p,z,w,h,i*13+j+m*3,tag,opening=.71 if major else .61,
                        bottom=.16 if major else .235,head=.156,frame='steel',
                        glass='glass_blue' if (j+m)%3 else 'glass_sage',count=3 if major else 2)
                    if major and not inside and (i+j//2)%3==1:
                        q.box(accent,p,-.069,z+.094,w*.93,.161,.57)
            if major and not inside and j%2==1:
                q.box('limestone',p-w*.47,-.04,.05,.263,.39,levels[-1]+.11)
            if not major and not inside and j%3==0:
                q.rod('steel',(p,0.,.03),(p,0.,levels[-1]),.102)
        for z in levels[1:]:
            q.box('ashlar' if major else 'aluminium',d/2,.08,z-.193,d+.015,.38,.232)
    coping(g,row,levels[-1],1.12 if major else .63,accent)
    if major:
        services(g,row,levels[-1],3)
        for loop in list(rings(row))[1:]:
            a,b=max(edges(loop),key=lambda t:distance(*t))
            q=g.side(a,b)
            for n in range(3):
                q.repeat('research_fan',plant_unit,distance(a,b)/2+(n-1)*1.72,2.41,levels[-1])
            q.box('nickel',distance(a,b)/2,3.57,levels[-1],distance(a,b)*.8,.43,.49)
    elif square:
        for dx in (-6.1,6.1):
            frame.box('ashlar',dx,4.5,levels[-1],5.2,12.1,.65)
            for j in range(4):
                frame.repeat('research_fan',plant_unit,dx-1.16,1.+j*2.2,levels[-1]+.65)
            frame.box('nickel',dx+.57,4.7,levels[-1]+.65,.64,9.27,.64)
    else:
        z=levels[-1]
        h=.67 if low else 1.2
        width=min(12.3,max(x for x,y in [frame.local(*p) for p in row['vertices']])*1.61)
        depth=max(y for x,y in [frame.local(*p) for p in row['vertices']])*1.59
        shade='steel' if key=='imaging' else 'racing' if not low else 'ash'
        for s in (-1,1):
            f=frame.turn(0,0,pi/2*s)
            f.slope(shade,0,-width/4,z+.14,depth,width/2,h,.103)
            for k in range(round(depth*.71)):
                f.slope('aluminium',(k+.5)*depth/round(depth*.71)-depth/2,-width/4,z+.239,.043,width/2,h,.039)
        frame.box('paver',0,0,z-.006,width,depth,.24)


def glasshouse(g,row):
    f=g.turn(*row['anchor'],row['yaw'])
    floors(g,row,(.086,))
    length=54.97
    for q,d,_ in sides(g,row):
        n=round(d/1.83)
        for k in range(n):
            glazing(q,d*(k+.5)/n,.061,.46,d/n,2.54,'glass_shop',1,False,'aluminium')
            q.box('limestone',d*(k+.5)/n,.101,-.14,d/n,.24,.62)
            if k==n//2 and d<18:
                entrance(q,d*(k+.5)/n,.087,2.41,2.94,'steel',False)
        q.box('steel',d/2,.083,2.87,d,.22,.24)
    rng=Random(92)
    for y in (-3.03,3.03):
        def curve(j):
            a=j*pi/10
            return y-3.033*cos(a),3.04+1.95*sin(a)
        for j in range(10):
            u,a=curve(j)
            v,b=curve(j+1)
            f.slope('glass_shop',0,(u+v)/2,a,length,v-u,b-a,.059)
            f.rod('steel',(-length/2,u,a),(length/2,u,a),.086)
            for side in (-1,1):
                f.box('glass_silver',side*length/2,(u+v)/2,2.98,.115,v-u,(a+b)/2-2.98)
            for i in range(17):
                x=(i/16-.5)*length
                f.rod('aluminium',(x,u,a+.041),(x,v,b+.041),.089)
                if j==5:
                    f.box('steel',x,y-3.,.08,.094,.098,2.99)
                    f.box('steel',x,y,2.86,.091,6.11,.14)
        for sub in (-1.26,1.26):
            f.box('oak',0,y+sub,.17,52.,1.63,.66)
            for j in range(36):
                x=(j-17.5)*1.44
                for k in (-.423,.423):
                    h=rng.uniform(.54,1.28)
                    f.rod(rng.choice(('vine_olive','vine_leaf','vine_dark')),(x,y+sub+k,.72),
                          (x+rng.uniform(-.22,.22),y+sub+k,1.03+h),.85,6,.15)

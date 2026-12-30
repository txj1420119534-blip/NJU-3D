"""Canteen 18. Profile and centre passage estimated from the campus gallery.

G11 shows a tall overhanging box, an offset red wave, narrow upper fins, two
rounded transparent bays and crossed stairs visible from the other side.
Only the site envelope is tied to the campus map. Interior and rear inferred.
"""
from math import pi,cos,sin,hypot,exp

from geometry import rect,arc,lerp,SCALE
from facade import glazed
from borders import strip,curve


CENTRE=(466.,529.42)
DEG=-90


def spot(x,y,h):
    # Local +x runs south, +y east. All angles use the school grid.
    return CENTRE[0]+y/SCALE,CENTRE[1]+x/SCALE,h


def rounded(x,y,w,d,r,n=6):
    pts=[]
    for j in range(4):
        a=j*pi*.5
        u=x+(1 if j in (0,3) else -1)*(w/2-r)
        v=y+(1 if j<2 else -1)*(d/2-r)
        pts.extend(arc(u,v,r,r,a,a+pi/2,n))
    return pts


def wave(x):
    return 16.94+3.253*exp(-((x-3.26)/5.233)**2)


def cap(roof):
    boundary=rounded(0,0,63.15,49.26,1.658)
    roof.prism('roof',boundary,25.06,25.476)
    roof.prism('moss',rounded(0,0,60.92,46.75,1.51),25.332,25.61)
    for x in [-18.,7.,17.]:
        roof.box('base',x,0,26.29,7.47,24.91,1.563)
        roof.box('roof',x,0,27.12,7.62,25.21,.193)
        for j in range(8):
            roof.box('steel',x,-10.+2.81*j,27.52,5.31,1.551,.723)
    for i,(A,B) in enumerate(zip(boundary,boundary[1:]+boundary[:1])):
        n=max(1,round(hypot(A[0]-B[0],A[1]-B[1])/1.722))
        # Each lip is a true inclined ceiling and narrow trim. The glass
        # does not extend through the red wave into the unsupported opening.
        for j in range(n):
            x,y=lerp(A,B,j/n)
            X,Y=lerp(A,B,(j+1)/n)
            h,H=wave(x),wave(X)
            if min(y,Y)>21.4:h,H=16.94,16.94
            roof.poly('ink' if (i+j)%11==2 else 'sky',
                      [(x,y,h),(X,Y,H),(X,Y,25.351),(x,y,25.351)])
            a=(x*.903,y*.879);b=(X*.903,Y*.879)
            roof.inclined('vermilion',[(x,y),(X,Y),b,a],[h+.211,H+.211,H+.211,h+.216],.446)
            roof.beam('scarlet',(x,y,h-.09),(X,Y,H-.09),.197,.288)
            roof.beam('winery',(x,y,h-.254),(X,Y,H-.254),.129,.088)
            for g in (.33,.72):
                z=h*(1.-g)+25.23*g
                Z=H*(1.-g)+25.23*g
                roof.beam('steel',(x,y,z),(X,Y,Z),.076,.083)
            tx,ty=X-x,Y-y
            length=hypot(tx,ty)
            dx=.47*ty/length;dy=-.47*tx/length
            roof.wall('charcoal',(x,y),(x+dx,y+dy),h+.012,25.44,.134)
            roof.box('alum',x+dx,y+dy,(h+25.43)/2,.065,.068,25.44-h)
    # The recessed floor immediately beneath the elevated roof shield.
    shape=rounded(0,0,56.91,42.08,1.104)
    for a,b in zip(shape,shape[1:]+shape[:1]):
        n=max(1,round(hypot(a[0]-b[0],a[1]-b[1])/1.651))
        for j in range(n):
            x,y=lerp(a,b,j/n)
            X,Y=lerp(a,b,(j+1)/n)
            z,Z=wave(x)+.07,wave(X)+.07
            if min(y,Y)>20.:z,Z=17.01,17.01
            roof.poly('clear',[(x,y,14.01),(X,Y,14.01),(X,Y,Z),(x,y,z)])
            roof.box('steel',x,y,(z+14.01)/2,.087,.125,z-14.01)
    roof.prism('step',shape,13.91,14.08)
    for i in range(4):
        roof.box('opal',0,-16.9+9.73*i,16.445,53.15,.132,.128)


def booth(p,park,sign):
    x=sign*20.02
    # Rounded glass returns on all sides, giving a sightline into the room
    # at the end and along the flank. Keep a pedestrian door on the axis.
    boundary=rounded(x,0.,21.949,48.149,2.284,7)
    for z in (.033,5.43,9.83,14.07):
        p.prism('terrazzo' if z<14. else 'step',boundary,z-.297,z)
        p.path('iron',boundary,.321,.22,z-.042,True)
        if z>5:
            p.path('brass',boundary,.359,.084,z-.266,True)
    for a,b in zip(boundary,boundary[1:]+boundary[:1]):
        moving=abs(a[0])<9.37 and abs(b[0])<9.37 and abs(a[1]-b[1])>33.
        if moving:
            X=a[0]
            for y,Y in [(-21.77,-14.61),(-11.157,11.157),(14.61,21.77)]:
                glazed(p,(X,y),(X,Y),.031,5.306,1.744,'clear','iron',cross=0)
            for j in (-1,1):
                glazed(p,(X,j*14.61),(X,j*11.157),2.97,5.296,1.74,'clear','iron',cross=1)
        else:
            glazed(p,a,b,.026,5.27,1.724,'clear','anodized',mull=.081,cross=1)
        for z in (5.413,9.815):
            glazed(p,a,b,z,z+4.128,1.702,'clear','charcoal',mull=.082,cross=1)
    # Core, thin stone piers and rows of lamps. Repeated table bays maintain
    # scale through the glass. Only one room per level is represented.
    p.box('oak',x+4.11*sign,0,6.917,7.73,21.43,13.99)
    for dx in (-8.73,0.,8.73):
        for i in range(6):
            y=-21.61+i*8.64
            p.box('ivory',x+dx,y,7.08,.423,.461,14.258)
    for z in (0.,5.43,9.83):
        for i in range(6):
            y=-20.56+i*8.22
            p.box('light',x,y,z+3.973,18.12,.154,.128)
            for dx in (-5.91,-1.62,2.97,7.33):
                if abs(y)<12. and dx*sign>0:continue
                X=x+dx
                p.box('teak',X,y,z+.417,1.443,.58,.816)
                p.box('oak',X,y,z+.843,2.712,.986,.119)
                for j in (-1,1):
                    p.box('cedar',X,y+j*.904,z+.48,2.41,.502,.13)
                    for k in (-1,1):
                        p.box('steel',X+k*.94,y+j*.904,z+.283,.091,.453,.466)
    park.local(p,'seated',x-1.65,-19.73,.033,-pi*.5,k=1.024,conf=3 if sign<0 else 2)
    park.local(p,'human',x+sign*4.96,-16.89,.045,-.37,conf=4)


def centre(p):
    for z in (9.82,14.05):
        p.slab('stone',-9.23,-22.28,9.21,22.28,z-.32,z)
    # The crossed stairs must enter openings in the bridge deck. A continuous
    # plate at 5.44 m blocks both landings, even when the passage below clears.
    for y,Y in [(-22.28,-7.649),(-4.831,4.831),(7.649,22.28)]:
        p.slab('stone',-9.23,y,9.21,Y,5.12,5.44)
    for i in (-1,1):
        Y=i*6.24
        for x,X in [(-9.23,-5.319),(5.319,9.21)]:
            p.slab('stone',x,Y-1.409,X,Y+1.409,5.12,5.44)
        for dy in (-1.398,1.398):
            p.rail((-5.319,Y+dy,5.44),(5.319,Y+dy,5.44),1.1,1.27,glass=True)
        p.rail((-5.319*i,Y-1.398,5.44),(-5.319*i,Y+1.398,5.44),1.1,1.4,glass=True)
    for sign in (-1,1):
        y=sign*22.281
        glazed(p,(-9.52,y),(9.53,y),5.33,13.97,1.59,'clear','charcoal',cross=3)
        p.box('iron',0,y,5.34,21.81,1.211,.531)
        p.box('sky',0,y+.535*sign,5.828,19.83,.144,.698)
        # Keep glass between the structural bays. Mirror the reflected sky
        # behind the actual mullions so the central panel remains divided.
        p.box('vision',0,y-.234*sign,9.92,17.98,.058,8.24)
        for j in range(13):
            X=-9.31+j*18.62/12
            top=wave(X)-.38 if sign<0 else 16.62
            p.box('steel',X,y+.066*sign,(top+5.77)*.5,.087,.087,top-5.77)
            if j==12:continue
            x=X+18.62/12
            h=wave(x)-.38 if sign<0 else 16.62
            p.poly('vision',[(X,y,14.06),(x,y,14.06),(x,y,h),(X,y,top)])
        p.box('steel',0.,y+.054*sign,15.76,18.64,.104,.084)
        if sign<0:p.box('iron',3.3,y+.057*sign,17.64,8.22,.107,.094)
        p.box('vermilion',0,y-sign*1.396,4.523,18.8,.446,.538)
        for side in (-1,1):
            p.beam('winery',(side*6.19,y-sign*1.37,.0),
                   (side*5.26,y-sign*1.37,4.372),1.38,1.934)
        for g in (-1,1):
            x=sign*7.941
            p.box('rouge',x,g*18.092,2.432,2.338,5.81,5.157)
            p.box('winery',x,g*20.94,2.608,2.483,.274,5.373)
        # Two parallel stairs crossing in projection. Height over the width
        # of the centre walk is checked against the actual generated steps.
        h=5.44
        y0=sign*6.24
        t=0 if sign==1 else pi
        p.stair('step',-5.319*sign,y0,.036,10.638,2.37,h-.036,32,t,thick=.24)
        p.inclined('vermilion',[(-5.48,y0-1.36),(5.48,y0-1.36),
                    (5.48,y0+1.36),(-5.48,y0+1.36)],
                   [-.051,h-.111,h-.111,-.051] if sign==1 else [h-.111,-.051,-.051,h-.111],.233)
        for g in (-1,1):
            y=y0+g*1.202
            for z in (.06,1.117):
                p.beam('scarlet' if z<1 else 'steel',(-5.364*sign,y,z),(5.364*sign,y,h+z),
                       .162,.433 if z<1 else .088)
            p.rail((-5.271*sign,y,.12),(5.271*sign,y,h+.12),1.05,.831,glass=True)


def forecourt(s,p,park):
    # Reconstruct the wider west plaza and the service road behind the hall.
    p.slab('walk',-32.72,-43.932,32.71,34.03,-.22,.016)
    p.slab('step',-15.39,-54.68,15.39,-43.907,-.201,.079)
    # The previous rectangular approach crossed the two small blue courts.
    # Terminate south of the promenade before the fence and keep the first
    # landing below its surface. Both sides of the raised crossing taper.
    p.slab('walk',-18.31,-67.41,4.57,-56.241,-.201,-.034)
    p.slab('walk',-18.31,-56.241,10.23,-53.24,-.203,-.034)
    for a,b,l,h in [(-56.846,-54.671,-.031,.086),(-43.921,-41.892,.089,.019)]:
        p.inclined('step',[(-8.572,a),(8.572,a),(8.572,b),(-8.572,b)],[l,l,h,h],.165)
    for sign in (-1,1):
        a,b=15.38*sign,18.173*sign
        p.inclined('step',[(a,-54.672),(b,-54.672),(b,-43.928),(a,-43.928)],
                   [.081,-.029,-.029,.081],.153)
    for i in range(16):
        x=(i-7.5)*1.863
        p.box('walk',x,-48.76,.083,1.846,8.63,.016)
    for j in range(8):
        p.box('stone',0.,-52.84+1.098*j,.091,28.99,.024,.012)
    for sign in (-1,1):
        for j in range(5):
            i=j+1
            p.box('stone',sign*(10.03+.73*i),-49.11,.41,.317,.326,.706)
            p.box('brass',sign*(10.03+.73*i),-49.11,.698,.326,.334,.06)
    p.slab('step',-10.93,33.95,10.93,37.112,-.201,.015)
    # Meet the rebuilt link_food walk. Grade the full centre aisle before
    # the walk overlaps the sill, including the west edge of its kerb.
    p.inclined('step',[(-7.46,33.317),(7.46,33.317),(7.46,35.49),(-7.46,35.49)],
               [.017,.017,.053,.053],.171)
    p.slab('step',-7.46,35.49,7.46,36.109,-.119,.053)
    p.slab('grey_tile',-8.761,-21.21,8.769,21.21,-.137,.027)
    s.avoid(p,rect(0.,-5.,65.7,78.4))
    s.avoid(p,rect(-2.,-54.15,23.25,24.8))
    for j in range(17):
        y=-43.47+j*1.219
        p.box('stone',.0,y,.018,22.04,.016,.006)
    for j in range(14):
        p.box('base',-10.39+j*1.597,-33.62,.018,.011,20.15,.007)
    for sign in (-1,1):
        x=17.69*sign
        p.slab('stone',x-5.143,-38.8,x+5.143,-26.763,-.19,.089)
        p.slab('earth',x-4.958,-38.59,x+4.958,-26.91,.084,.145)
        for y in (-29.69,-36.84):
            park.local(p,'tree',x+sign*.684,y,.133,.81*sign,k=1.117,
                       conf=2 if y<-30 else 4,mode='sapling')
        for i in range(6):
            for j in range(4):
                park.local(p,'shrub',x+(j-1.5)*2.387,-37.97+i*2.031,.121,i*.712,
                           k=1.364,conf=1 if j%2 else 4,mode='spec' if j==1 else 1)
        # The inner border rounds away from the centre path. Taller trees
        # stand beyond the glass return. Keep the raised entrance clear.
        rails=[]
        for j in range(24):
            f=j/23
            a=10.05+1.97*cos(f*pi)+.37*sin(f*2*pi)
            y=-42.69+14.26*f
            b=a+1.64+.71*sin(f*pi)
            rails.append(((a*sign,y),(b*sign,y)))
        strip(p,rails,431+sign,.146,3,.343)
        curve(p,21.28*sign,-38.73,10.19,4.21,pi,pi*2,1.74,.691,
              541+sign,4,.143)
        for j in range(3):
            X=(11.31+5.21*j)*sign
            Y=-38.25-2.06*sin(2.19*j)
            park.local(p,'tree',X,Y,.126,.814*j+sign,k=1.164 if j==0 else .863,
                       conf=1 if j==0 else 2,mode='sapling')
            for k in range(3):
                u=k*2*pi/3+j
                p.tube('teak',(X+1.29*cos(u),Y+1.23*sin(u),.138),
                       (X+.172*cos(u),Y+.127*sin(u),2.71),.048,.029,6)
        X=sign*13.543
        p.box('iron',X,-42.68,2.971,.374,.42,6.086)
        p.box('sky',X,-42.84,3.756,.307,.398,4.114)
        p.box('opal',X,-43.03,3.817,.197,.037,3.84)
        for j in range(4):
            park.local(p,'bike',X+sign*(13.02+.73*j),-24.84,.033,1.49)
            x,y=(11.909,-27.76) if j==3 else (7.57+2.21*j,-27.53+1.176*sin(j))
            park.local(p,'human',sign*x,y,.034,j*1.41,conf=j+1)


def build(s,park):
    p=s.site('05_housing','canteen_18','十八食堂 | 圆角玻璃翼与交叉梯',*CENTRE,deg=DEG,tags=(38,))
    s.meta['food_body']=[spot(x,y,0.)[:2] for x,y in rect(0,0,62.01,48.16)]
    cap(s.site('05_housing','canteen_wave','十八食堂 | 玻璃冠与波形红檐',*CENTRE,deg=DEG,tags=(38,)))
    for sign in (-1,1):booth(p,park,sign)
    centre(p)
    forecourt(s,p,park)

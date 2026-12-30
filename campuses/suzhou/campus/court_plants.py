"""Five open courtyard gardens, all with one aligned, clear pedestrian threshold.

The water, bamboo, pale stones, planted islands, glazed enclosure and timber
seating are read from completion views. Plant species and layouts are guesses.
"""
from math import pi,cos,sin
from random import Random

from geometry import arc,ring,lerp
from plants import bulb,spray


def rock(p,rng,x,y,z,r,tones=('slate','stone','base')):
    bulb(p,rng.choice(tones),x,y,z,r*1.27,r*rng.uniform(.65,1.26),r*rng.uniform(.65,1.32),
         6,3,rng,.284)


def brook(p,park,y):
    rng=Random(812)
    n=32
    banks=[]
    # Dry rill retained as a design assumption. The pool visible together
    # with the red end in A16L belongs to the southern room, see pool.py.
    for i in range(n+1):
        t=i/n
        x=-48.53+16.05*t
        center=y+3.947+.67*sin(7.53*t-.37)
        span=(sin(t*pi)**.32)*(.992+.228*cos(15.8*t)+.518*sin(11.6*t)**2)+.183
        banks.append(((x,center-span),(x,center+span)))
    for i,((A,B),(C,D)) in enumerate(zip(banks,banks[1:])):
        p.prism('gravel',[A,C,D,B],-.037,.069)
        for sign,(L,R) in zip((-1,1),((A,C),(B,D))):
            p.prism('earth',[L,R,(R[0],R[1]+sign*.41),(L[0],L[1]+sign*.41)],.024,.093)
            X,Y=lerp(L,R,.53)
            q=.162+.223*rng.random()
            rock(p,rng,X,Y+sign*q*.53,.066,q)
            if i%3!=0:
                rock(p,rng,X+.18,Y+sign*q*1.35,.091,.088+rng.random()*.066)
            if (i+sign)%4==1:
                park.local(p,'reed',X,Y+.33*sign,.1,1.42+i,k=.58+rng.random()*.38)
            if i in (5,12,17,21,26):
                park.local(p,'shrub',X,Y+.88*sign,.094,.37*i,k=.61,mode='spec',conf=(i+sign)%4)
    for i in range(6):
        p.box('limestone',-38.39+.16*sin(1.66*i),y+1.96+i*.618,.151,.948,.526,.206,.124*sin(i))
    # A shaded reading edge with narrow leaves and softly layered boulders.
    p.slab('gravel',-48.25,y-7.54,-32.42,y-1.664,-.037,.039)
    for i,x in enumerate((-44.45,-40.03,-35.17)):
        park.local(p,'tree',x,y-4.86+sin(i*4),.041,.65*i,k=.73,conf=(i*2+3)%5,mode='sapling' if i!=1 else 'spec')
        for j in range(7):
            angle=j*2.4
            rock(p,rng,x+1.18*cos(angle),y-4.46+1.38*sin(angle),.082,.273+.352*rng.random())
            park.local(p,'shrub',x+1.71*cos(angle),y-4.94+1.68*sin(angle),.066,j*.6,
                       k=.84,conf=6 if j==0 else 1+(i+j)%4,mode='spec')
    for x in (-45.81,-34.61):
        park.local(p,'bench',x,y-1.62,.045,0)
        park.local(p,'light',x-1.73,y-2.53,.054,.52,k=.68)
    park.local(p,'tree',-44.49,y+6.74,.054,2.11,k=.83,conf=4,mode='sapling')


def bamboo(p,rng,x,y,n=13):
    for j in range(n):
        a=j*2.4
        X=x+cos(a)*rng.uniform(.018,.396)
        Y=y+sin(a)*rng.uniform(.029,.421)
        h=rng.uniform(2.34,5.93)
        tip=(X+.32*cos(a),Y+.37*sin(a),h)
        bot=(X,Y,.087)
        p.tube('gan',bot,tip,.023,.009,5)
        for k in range(4):
            t=.451+.15*k
            q=lerp(bot,tip,t)
            theta=a+k*1.85
            r=(q[0]+.327*cos(theta),q[1]+.33*sin(theta),q[2]+.286)
            p.tube('green',q,r,.011,.005,4)
            spray(p,r,theta,('fir','spring','grass_dark'),rng,12,.291)


def planted(p,park,id,x0,x1,y):
    rng=Random(4109+id)
    X=(x0+x1)*.5
    for sign in (-1,1):
        p.slab('gravel',x0+1.451,min(y+sign*1.44,y+sign*6.07),
               x1-1.482,max(y+sign*1.44,y+sign*6.07),-.041,.055)
        a=(X+sign*1.72,y+sign*3.66)
        p.prism('moss',ring(*a,5.12,1.91,24),.03,.114)
        j=(id+(sign+1)//2)%4
        park.local(p,'tree',a[0]+.51,a[1],.079,.81*j,k=.94 if sign==1 else .67,
                   conf=4 if j==3 else j,mode='sapling')
        # Three timber braces meet each newly planted trunk above head height.
        for k in range(3):
            t=k*2*pi/3+.19
            p.tube('teak',(a[0]+.53+1.06*cos(t),a[1]+1.04*sin(t),.021),
                   (a[0]+.55+.14*cos(t),a[1]+.12*sin(t),2.13),.042,.036,6)
        for k in range(19):
            x=X+rng.uniform(-.399,.399)*(x1-x0)
            b=y+sign*rng.uniform(2.13,5.17)
            if k%3==2:rock(p,rng,x,b,.095,.119+.292*rng.random())
            else:
                park.local(p,'shrub',x,b,.072,k*.44+sign,k=rng.uniform(.41,.72),
                           conf=6 if k%9==2 else (k+id)%5,mode='spec')
        # The two flanks frame the courtyard, leaving paved side connections.
        pp=y+sign*7.79
        p.slab('step',x0+.91,pp-.73,x1-1.14,pp+.73,.017,.323)
        p.slab('earth',x0+1.13,pp-.568,x1-1.36,pp+.568,.25,.365)
        for k in range(6):
            x=x0+2.14+k*(x1-x0-4.4)/5
            bamboo(p,rng,x,pp,8)
        p.box('cedar',X,pp-sign*.785,.402,6.37,.546,.116)
        p.box('brass',X,pp-sign*.692,.306,6.22,.362,.163)
        park.local(p,'light',x1-2.45,y+sign*1.829,.014,pi,k=.58)


def study(p,park,x0,x1,y):
    X=(x0+x1)/2
    rng=Random(147)
    # An open timber frame and shaded exterior worktables in the south court.
    for j in (-1,1):
        Y=y+j*4.84
        p.box('step',X,Y,.057,x1-x0-3.48,5.544,.167)
        if j<0:
            for u in (-1,1):
                for v in (-1,1):
                    p.box('charcoal',X+u*5.7,Y+v*2.48,1.87,.126,.133,3.594)
                p.box('iron',X,Y+u*2.48,3.567,11.87,.17,.203)
            for k in range(39):
                p.box('cedar',X-5.86+k*.309,Y,3.728,.112,5.68,.185)
            for x in (X-3.67,X+.13,X+3.97):
                p.box('oak',x,Y,.894,2.84,1.01,.092)
                for u in (-1,1):
                    p.box('steel',x+u*1.02,Y,.483,.128,.791,.746)
                    # The seated figures use a 152 mm datum. Retain the
                    # seat plane and close the 11.5 mm joint to the terrace.
                    for dx in (-.83,.83):
                        p.box('slate',x+dx,Y+u*1.19,.143,.236,.623,.018)
                    park.local(p,'bench',x,Y+u*1.19,.152,pi)
            park.local(p,'seated',X+.54,Y+1.19,.1405,-pi*.5,conf=3)
            park.local(p,'seated',X-.39,Y-1.19,.1405,pi*.5,conf=0)
        else:
            for k in range(3):
                x=X+6.28*(k-1)
                p.circlewall('stone',x,Y,2.16,2.14,.348,.12,.544,n=22)
                p.prism('fern',ring(x,Y,1.91,1.86,21),.127,.413)
                park.local(p,'tree',x,Y,.391,.74*k,k=.72,conf=k+1,mode='sapling' if k%2==0 else 'spec')
                for h in range(7):
                    park.local(p,'shrub',x+1.43*cos(h*.89),Y+1.41*sin(h*.89),.382,h*.84,
                               k=.49,mode='spec',conf=rng.choice([0,1,3,6]))


def leisure(p,park,x0,x1,y):
    X=(x0+x1)/2
    # Two low semicircular seating islands with different openings.
    for side in (-1,1):
        x=X+side*2.44
        a=y+side*4.48
        p.circlewall('step',x,a,3.92,2.78,.452,.021,.391,n=30)
        p.circlewall('cedar',x,a,3.97,2.826,.567,.391,.487,lo=-.22,hi=pi*1.21,n=20)
        p.prism('moss',ring(x,a,3.53,2.33,29),.024,.303)
        park.local(p,'tree',x,a,.261,side*.37,k=.82,conf=5 if side<0 else 1,mode='sapling')
        for h in range(10):
            park.local(p,'shrub',x+2.85*cos(h*.629),a+1.73*sin(h*.629),.287,h*.55,
                       k=.653,mode='spec',conf=4 if h%2 else 0)
        park.local(p,'light',x1-1.47,a,.009,pi,k=.632)

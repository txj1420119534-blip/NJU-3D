"""Reused forked trees with mottled stems for the student courts.

The deciduous trees have a relatively high branching habit. The shorter
broad crowns form a dense screen, especially in the west. Species unknown.
"""
from math import tau,sin,cos,sqrt
from random import Random
from arbor import add,direction,spray


def blend(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def stem(p,r,tall,root,fork):
    """Interlock the whitewash, buttresses and bark in one ring mesh."""
    tones=(["trunk_ash","trunk_grey","trunk_chalk","trunk_olive","trunk_grey"] if tall else
           ["bark","bark","trunk_brown","trunk_grey","trunk_brown"])
    palette=[]
    sides=19
    rim=[]
    knots=[r.random() for _ in range(sides)]
    rows=[-.392,.017,.168,.366,.539,.817,1.101]
    rows.extend(1.101+(fork[2]-1.101)*(n+1)/16 for n in range(16))
    for i,h in enumerate(rows):
        cur=[]
        tint=[]
        for j in range(sides):
            a=tau*(j+r.uniform(-.106,.106))/sides+.04*sin(h+2.821)
            z=h+(r.uniform(-.025,.023) if i not in (0,22) else 0.)
            f=z/fork[2]
            relief=max(0.,1.-max(0.,z)/.651)
            radius=root*(1.-.246*f+.044*knots[j]+relief*(.113+.802*(.5+.5*sin(5*a+.184))**4))
            x,y,_=blend((0.,0.,0.),fork,f)
            cur.append((x+radius*cos(a),y+radius*sin(a),z))
            tone=r.choice(tones)
            if i>7 and r.random()<.579:tone=palette[(j+r.choice([-1,0,0,0,1]))%sides]
            tint.append(tone)
        if i:
            for j in range(sides):
                col=("whitewash" if j%6 else "trunk_lime") if i<=6 else tint[j]
                p.panel((rim[j-1],rim[j],cur[j],cur[j-1]),col)
        else:p.add(cur,[tuple(reversed(range(sides)))],"trunk_lime")
        rim=cur
        palette=tint
    p.add(rim,[tuple(range(sides))],tones[0])


def spray_mass(p,r,outer,start,end,a,tall,shade,level):
    dark=level if level==0 else level-1
    p.tube(start,end,.044 if tall else .033,"trunk_grey" if tall else "bark",6,end=.015)
    p.oval(*end,.517,.492,.553,f"leaf{shade}_{dark}",7,4,r,.82)
    for j in range(4):
        b=a+2.39996*j+r.uniform(-.25,.314)
        q=direction(b,(j+.5)/2.-1.+r.uniform(-.128,.139))
        twig=add(end,q,r.uniform(.59,.934) if tall else r.uniform(.382,.762))
        pigment=min(4,max(0,level+r.choice((-1,0,0,0,1))))
        p.tube(end,twig,.017,"trunk_brown",4,end=.009)
        p.oval(*twig,.344,.357,.329,f"leaf{shade}_{pigment}",5,3,r,.939)
        # Folded leaves extend the silhouette past the compact cores.
        for k in range(5):
            t=b+2.4*k
            tip=add(twig,direction(t,(k+.5)/2.5-1),r.uniform(.235,.414))
            spray(p,r,tip,t,pigment,shade,r.uniform(.193,.279) if tall else r.uniform(.176,.262))
        for k in range(3):
            t=b-2.4*k+.858
            tip=add(twig,direction(t,(k+.356)/1.5-1),outer.uniform(.289,.466))
            spray(p,outer,tip,t+.19,pigment,shade,outer.uniform(.154,.251))


def crown(p,seed,tall,shade):
    r=Random(seed)
    outer=Random(seed+3817)
    root=r.uniform(.238,.317) if tall else r.uniform(.178,.232)
    fork=(r.uniform(-.234,.243),r.uniform(-.225,.292),
          r.uniform(3.62,4.176) if tall else r.uniform(2.697,3.119))
    stem(p,r,tall,root,fork)
    trunk="trunk_grey" if tall else "bark"
    knee=(fork[0]+r.uniform(-.266,.411),fork[1]-.232,fork[2]+(3.721 if tall else 1.839))
    top=(knee[0]-.391,knee[1]+.23,knee[2]+(3.947 if tall else 2.17))
    mid=add(fork,(0.,0.,-1.),.105)
    p.tube(mid,knee,root*.786,trunk,12,end=root*.472)
    p.tube(add(knee,(0.,0.,-1.),.051),top,root*.487,trunk,9,end=.054)
    count=14 if tall else 10
    for j in range(count):
        progress=(j+.324)/count
        # Sweep up on alternating sides of a bending trunk.
        az=j*2.39996+r.uniform(-.308,.278)
        if progress<.5:origin=blend(fork,knee,progress*2)
        else:origin=blend(knee,top,progress*2-1.)
        distance=sqrt(1.-.843*progress**2)*(
            r.uniform(3.049,4.551) if tall else r.uniform(2.669,3.303))
        bend=add(origin,direction(az+.307,r.uniform(.39,.71)),distance*.553)
        end=add(origin,direction(az,r.uniform(.36,.682)),distance)
        p.tube(origin,bend,(.491-.329*progress)*root,trunk,8,end=.083-.041*progress)
        p.tube(bend,end,.084-.041*progress,trunk,7,end=.037)
        inner=round(.734+1.671*progress)
        p.oval(*end,.746,.786,.823,f"leaf{shade}_{inner}",8,4,r,.973)
        for n in range(6):
            tilt=(n+.472)/3.682-.638
            a=az+2.39996*n+r.uniform(-.32,.18)
            direction_=direction(a,tilt)
            v=add(end,direction_,r.uniform(1.194,1.732) if tall else r.uniform(.876,1.174))
            start=blend(bend,end,r.uniform(.532,.946))
            level=min(4,max(0,round(.834+2.*progress+tilt+.177*sin(az))))
            spray_mass(p,r,outer,start,v,a,tall,shade,level)


def small(p,r,shade):
    """Irregular umbrella over the north edge of the walk at 2."""
    p.tube((0,0,-.239),(.038,-.083,1.331),.122,"whitewash",9,end=.091)
    p.tube((.038,-.083,1.292),(.027,-.186,2.829),.094,"bark",8,end=.067)
    for i in range(19):
        az=i*2.39996
        ratio=(i+.5)/19.
        a,b,h=direction(az,ratio*2.-1.)
        origin=(.027,-.174,2.652+.172*ratio)
        mid=(1.16*a,-.692+b*1.43,4.294+.946*h)
        p.tube(origin,mid,.051-.02*ratio,"bark",6,end=.021)
        p.oval(*mid,.434,.517,.416,f"leaf{shade}_{round(ratio*2.)}",7,4,r,.895)
        for n in range(7):
            t=az+n*2.39996
            base=add(mid,direction(t,(n+.5)/3.5-1.),r.uniform(.374,.537))
            k=round(ratio*2.+r.uniform(.28,1.21))
            p.oval(*base,.292,.314,.296,f"leaf{shade}_{k}",5,3,r,.862)
            for j in range(5):
                u=t+2.39996*j
                tip=add(base,direction(u,(j+.5)/2.5-1.),r.uniform(.211,.314))
                spray(p,r,tip,u,k,shade,r.uniform(.137,.217))

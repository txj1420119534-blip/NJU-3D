"""Small generic scale figures, with local forward +X. Dimensions are authored.

Lofts use the same indexed mesh as the buildings. A pose is one reusable,
removable object. No photographic texture, named person or rig is required.
"""
from math import sin,cos,pi,sqrt,copysign
from geometry import unit,cross,lerp


def shell(m,mat,rows):
    """Closed successive loops. Sections are CCW facing the end of the loft."""
    n=len(rows[0])
    i=m.verts(v for row in rows for v in row)
    top=(len(rows)-1)*n
    faces=[]
    for k in range(0,top,n):
        for j in range(n):
            a=k+j
            b=k+(j+1)%n
            faces.append((a,b,b+n,a+n))
    for j in range(1,n-1):
        faces.extend([(0,j+1,j),(top,top+j,top+j+1)])
    m.index(i,faces,mat)


def profile(m,mat,sections,n=12,power=1.):
    def powerlaw(x):
        return copysign(abs(x)**power,x) if abs(x)>1e-8 else 0.
    angles=[(powerlaw(cos(j*2*pi/n)),powerlaw(sin(j*2*pi/n))) for j in range(n)]
    shell(m,mat,[[(x+u*rx,y+v*ry,z) for u,v in angles] for z,x,y,rx,ry in sections])


def form(m,mat,p,dx,dy,dz,n=8):
    x,y,z=p
    profile(m,mat,[(z+dz*h,x,y,dx*k,dy*k) for h,k in
                   [(-.95,.313),(-.49,.87),(.18,.984),(.72,.694),(.975,.222)]],n)


def segment(m,mat,p,q,widths,n=9):
    """Radial profile along a limb. t can extend past the joint centre."""
    d=unit(tuple(b-a for a,b in zip(p,q)))
    u=unit(cross((0,1,0),d))
    v=cross(d,u)
    angles=[tuple(a*cos(2*pi*j/n)+b*sin(2*pi*j/n) for a,b in zip(u,v)) for j in range(n)]
    shell(m,mat,[[tuple(x+r*k for x,k in zip(lerp(p,q,t),w)) for w in angles]
                 for t,r in widths])


def skin(k):
    return ('fig_warm','fig_skin','fig_tan','fig_skin')[k%4]


def head(m,k,x,y,z,tilt,yaw):
    """A small, non-portrait head. Eye centre sits 6 mm above the origin."""
    first=len(m.xyz)
    c=skin(k)
    hair=('fig_brown','fig_black','fig_umber','fig_black')[k%4]
    profile(m,c,[(z,x,0,a,b) for z,x,a,b in [
        (-.112,.056,.019,.023),(-.104,.043,.043,.042),(-.081,.018,.073,.060),
        (-.053,.002,.091,.071),(-.028,.001,.095,.077),(.005,-.004,.097,.078),
        (.032,-.004,.101,.08),(.067,-.009,.099,.076),(.096,-.012,.076,.06),
        (.115,-.018,.033,.026)]],20,.907)
    for side in (-1,1):
        form(m,c,(-.012,.08*side,-.016),.014,.011,.026)
        # Brown irises with a short upper lid, and separate arched brows.
        form(m,'fig_ink',(.087,.032*side,.004),.0046,.0068,.0061)
        for h,color,r in [(.007,'fig_brown',.00165),(.022,hair,.00255)]:
            a=(.091,.02*side,h-.0016)
            b=(.0885,.035*side,h+.0012)
            e=(.079,.05*side,h-.001)
            m.tube(color,a,b,r,n=6)
            m.tube(color,b,e,r,.00097,n=6)
    profile(m,c,[(-.033,.092,0,.006,.01),(-.025,.099,0,.010,.01),
                 (-.019,.098,0,.011,.008),(.013,.091,0,.004,.008)],8)
    for side in (-1,1):
        m.tube('fig_lip',(.096,0,-.051),(.093,side*.019,-.048),.00192,.00091,n=6)
    # The hairline descends behind the ears. Each lock overlaps the temple
    # and crown. A row of varying radii avoids an exposed cap at the nape.
    rows=[[] for i in range(7)]
    for i in range(24):
        a=2*pi*i/24
        u,v=cos(a),sin(a)
        edge=.006+.06*u-.012*abs(v)+.006*sin(5*a+k)
        if u>.4:edge-=(.012 if k%2 else .026)*(1+sin(2*a+.78*k))*.5
        if abs(v)>.94:edge+=.015
        # Use level upper contours so no low ring behind an ear cuts
        # diagonally through the skull on the way up to the crown.
        for j,(h,r) in enumerate([(edge-.006,.76),(edge,1.008),(.045+.49*edge,1.06),
                                  (.085,.986),(.111,.806),(.131,.514),(.14,.248)]):
            t=max(0.,min(1.,h/.14))
            rows[j].append((-.008+.109*r*u-.012*t,.088*r*v+.008*t*sin(k),h))
    shell(m,hair,rows)
    if k%4 in (1,3):
        form(m,hair,(-.104,0,-.011),.056,.058,.065,11)
        if k%4==1:
            profile(m,hair,[(-.218,-.131,.014,.018,.025),(-.172,-.126,0,.035,.046),
                            (-.12,-.133,0,.037,.043),(-.05,-.138,0,.03,.032),
                            (-.024,-.111,0,.027,.032)])
    if k%4==2:
        # Wire frames with a clear opening rather than solid lens volumes.
        for side in (-1,1):
            points=[(.101-.007*cos(a),side*(.034+.023*cos(a)),.004+.018*sin(a))
                    for a in [2*pi*i/12 for i in range(12)]]
            for a,b in zip(points,points[1:]+points[:1]):m.tube('iron',a,b,.00132,n=4)
            m.tube('iron',points[0],(-.009,side*.084,.007),.00164,n=5)
        m.tube('iron',(.108,-.011,.006),(.108,.011,.006),.00148,n=5)
    ct,st,ca,sa=cos(tilt),sin(tilt),cos(yaw),sin(yaw)
    for i in range(first,len(m.xyz),3):
        a,b,h=m.xyz[i:i+3]
        u=ct*a+st*h
        m.xyz[i]=x+ca*u-sa*b
        m.xyz[i+1]=y+sa*u+ca*b
        m.xyz[i+2]=z+ct*h-st*a

def shoe(m,x,y,k):
    """Same local zero at the sole for every pose."""
    profile(m,'fig_linen',[(.000,x+.062,y,.126,.053),(.012,x+.062,y,.132,.059),
                          (.033,x+.062,y,.134,.059),(.041,x+.063,y,.124,.054)],12,.69)
    core='fig_white' if k%3!=1 else 'fig_graphite'
    profile(m,core,[(.031,x+.06,y,.13,.056),(.059,x+.057,y,.129,.054),
                    (.076,x+.039,y,.11,.051),(.102,x+.012,y,.071,.048),
                    (.126,x-.006,y,.053,.049),(.139,x-.009,y,.046,.042)],12,.76)
    for i in range(3):
        m.tube('fig_linen',(x+.047+.013*i,y-.033,.1-i*.006),
               (x+.047+.013*i,y+.033,.1-i*.006),.003,n=5)


def legs(m,k,seated,meal=False):
    c=('fig_jeans','fig_graphite','fig_navy')[k%3]
    h=(.554 if meal else .585) if seated else .875
    form(m,c,(0,0,h),.114,.159,.099)
    for side in (-1,1):
        if seated:
            knee=(.417,side*.11,.501 if meal else .544)
            toe=.387+side*.053 if meal else .453+side*.061
        else:
            reach=side*(.106+.066*(k%3))
            toe=reach
            knee=(reach*.46+.049,side*.088,.476 if reach<0 else .506)
        ankle=(toe,(.116 if seated else .098)*side,.118)
        hip=(0,side*.079,h)
        segment(m,c,hip,knee,[(-.09,.058),(0,.092),(.34,.091),(.88,.07),
                              (1.,.069),(1.1,.042)],10)
        segment(m,c,knee,ankle,[(-.097,.047),(0,.069),(.27,.072),(.58,.062),
                                (.9,.054),(.943,.05)],10)
        m.tube('fig_white',lerp(knee,ankle,.86),lerp(knee,ankle,1.058),.036,n=8)
        shoe(m,ankle[0],ankle[1],k)


def arm(m,k,top,a,b,c,pose):
    long=k%2 or pose=='meal' and k%3
    # Arm segments overlap only at a joint. Sleeves retain a small cuff.
    segment(m,top,a,b,[(-.225,.031),(-.126,.062),(.104,.072),(.46,.066),
                       (.739,.06),(.84,.059),(1.074,.048)],10)
    mat=top if long else skin(k)
    wrist=lerp(b,c,.891)
    segment(m,mat,b,wrist,[(-.125,.037),(-.032,.055),(.21,.055),
                           (.803,.044 if long else .035),(1.,.037 if long else .03)])
    if long:
        m.tube(top,lerp(b,c,.812),lerp(b,c,.908),.042,.038,n=9)
    segment(m,skin(k),wrist,c,[(-.11,.025),(.37,.031),(1.12,.034),(1.84,.023),
                               (2.04,.011)],8)
    thumb=(c[0]+.018,c[1]*.877,c[2]+.016)
    m.tube(skin(k),lerp(wrist,c,.72),thumb,.016,.01,n=7)


def torso(m,k,top,x,shoulder,hem):
    profile(m,top,[(hem,.0,0,.12,.146),(hem+.029,.0,0,.13,.155),
                   (hem+.083,.003,0,.125,.153),(hem+.189,.36*x,0,.114,.147),
                   (shoulder-.136,.844*x,0,.126,.164),(shoulder-.041,x,0,.12,.188),
                   (shoulder+.017,x,0,.104,.191),(shoulder+.054,x,0,.091,.15),
                   (shoulder+.072,x+.008,0,.07,.088)],14,.88)
    m.tube(skin(k),(x,0,shoulder+.036),(x+.021,0,shoulder+.206),.061,.051,n=12)
    m.tube(top,(x,0,shoulder+.043),(x+.009,0,shoulder+.084),.084,.074,n=13)
    if k%3==2:
        form(m,top,(x-.102,0,shoulder+.027),.071,.137,.061,10)
        for side in (-1,1):
            m.tube('fig_linen',(x+.072,side*.039,shoulder+.059),
                   (x+.126,side*.026,shoulder-.072),.0037,n=5)
    if k%3==0:
        m.tube('fig_linen',(x+.118,.055,shoulder-.072),
               (x+.12,.104,shoulder-.071),.006,n=6)

def bag(m,k,x,y,z,worn):
    a='fig_graphite' if k%3!=2 else 'fig_oat'
    b='fig_navy' if k%3!=2 else 'fig_rust'
    f=-1 if worn else 1
    profile(m,a,[(z+h,x,y,u,v) for h,u,v in [
        (.00,.052,.111),(.027,.083,.141),(.086,.087,.15),(.264,.083,.146),
        (.333,.081,.142),(.387,.068,.114),(.429,.041,.062)]],12,.65)
    profile(m,b,[(z+h,x+f*.081,y,u,v) for h,u,v in [
        (.037,.026,.101),(.074,.041,.13),(.159,.041,.129),(.196,.03,.104)]],12,.65)
    m.box('felt17',x+f*.123,y,z+.128,.006,.063,.03)
    for side in (-1,1):
        m.tube(b,(x,side*.054+y,z+.402),(x,y,z+.46),.013,n=6)
        if worn:
            a1=[(x,.109,z+.315),(-.081,.116,1.399),(.021,.119,1.433),
                (.100,.123,1.402),(.132,.128,1.335),(.130,.122,1.24),
                (.087,.137,1.097),(.003,.162,1.054),(x,.123,z+.068)]
            for p,q in zip(a1,a1[1:]):
                m.tube(b,(p[0],p[1]*side,p[2]),(q[0],q[1]*side,q[2]),.021,n=7)


def walking(m,k):
    top=('fig_red','fig_white','fig_yellow','fig_jeans','fig_lilac',
         'fig_rust','fig_linen','fig_navy')[k%8]
    legs(m,k,False)
    torso(m,k,top,.023,1.357,.84)
    for side in (-1,1):
        step=side*(.106+.066*(k%3))
        arm(m,k,top,(.023,side*.179,1.356),(-.039-step*.61,side*.215,1.073),
            (.109-step,side*.222,.843+.091*abs(step)),'walk')
    head(m,k,.063,0,1.598,.044+.045*(k%3),(-.18,.079,.02,.24,-.067)[k%5])
    if k%3:bag(m,k,-.172,0,.932,True)


def seated(m,k):
    top=('fig_linen','fig_jeans','fig_yellow','fig_lilac','fig_graphite','fig_rust')[k%6]
    read=k%3!=1
    lean=.136 if read else .043
    legs(m,k,True)
    torso(m,k,top,lean,1.05,.552)
    for side in (-1,1):
        hand=(.429,side*.158,.791) if read else (.346,side*.117,.654)
        arm(m,k,top,(lean,side*.168,1.051),(.211+side*.048,side*.207,.79),hand,'book')
        if read:
            pages=[(.344,0,.754),(.34,side*.174,.807),(.572,side*.17,.847),(.575,0,.803)]
            corners=pages[::-1] if side>0 else pages
            m.solid('paper',[(x,y,z+dz) for dz in (-.018,0.) for x,y,z in corners])
            m.beam('fig_rust',pages[1],pages[2],.009,.018)
            for j in range(9):
                a,b=lerp(pages[0],pages[-1],.15+.082*j),lerp(pages[1],pages[2],.15+.082*j)
                for i in range(2):
                    p,q=(lerp(a,b,u) for u in ((.129,.369)[i],(.3,.832)[i]))
                    m.beam('felt17',(p[0],p[1],p[2]+.002),(q[0],q[1],q[2]+.002),.0025)
    head(m,k,lean+.064,0,1.294,.582 if read else -.03,.038 if read else -.425)
    if not k%3:bag(m,k,.032,-.431,.505,False)


def eating(m,k):
    top=('fig_yellow','fig_linen','fig_rust','fig_jeans','fig_lilac','fig_graphite')[k]
    lean=.082 if k%2 else .03
    legs(m,k,True,True)
    torso(m,k,top,lean,1.04,.532)
    for side in (-1,1):
        arm(m,k,top,(lean,.174*side,1.039),(.209+.024*side,.210*side,.816),
            (.444,.161*side,.941+.067*side),'meal')
    head(m,k,lean+.066,0,1.281,.194 if k%2 else .372,-.16 if k%2 else .02)

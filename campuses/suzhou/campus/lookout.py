"""四柱一重檐、飞椅、挂落和山腰台基。近照约束到檐口为止。"""
from math import pi,sin,cos,ceil,hypot
from itertools import pairwise
from lookout_frame import (A,B,C,D,E,F,R,S,H,TOP,EAVE,LIFT,GAP,
                           UV,SIGN,MID,RAKE,TABLET)
from signs import relief

DARK='lacquer57'
WOOD='panel57'


def site(s,name,title,h):
    angle=0 if name in ('platform','bank') else 180
    return s.site('10_places','lookout_'+name,'望湖亭 | '+title,*UV,h,deg=angle,tags=(57,))


def terrace(s,h,floor,z):
    """The retaining walls follow the sampled slope, including the stair end."""
    p=site(s,'platform','山腰挡墙与两侧挑台',h)
    def block(x,X,b,top):
        bottom=min(floor(i,j)+z-h for i in (x,X) for j in (-b,0.,b))-.245
        p.slab('slate',x,-b,X,b,bottom,top-.215)
        p.slab('stone',x-.066,-b-.034,X+.054,b+.034,top-.246,top-.057)
        p.slab('step',x-.082,-b-.061,X+.068,b+.061,top-.076,top)
        for j in range(18):
            a=top-.339-j*.578
            if a<bottom:break
            p.slab('base',x-.004,-b-.023,X+.008,b+.023,a-.035,a)
            # Alternating ashlar joints. Do not span the opening.
            for k in (-1,1):
                for i in range(6):
                    u=x+.32+j%2*.633+1.26*i
                    if u<X-.01:
                        p.box('base',u,b*k,a-.3,.027,.027,.549)
    block(-C,C,F,-.006)
    block(-4.743,-C,1.756,0.)
    block(-6.298,-4.743,1.756,-.213)
    block(C,4.021,1.168,-.002)
    p.slab('step',-5.083,-1.78,-4.675,1.78,-.228,-.1065)
    p.slab('step',-4.735,-1.787,-4.281,1.787,-.141,.003)
    p.slab('step',-C-.063,-F,C+.064,F,-.069,0.)
    for j in range(-5,6):p.box('limestone',j*.416,0.,-.005,.011,2*F,.011)
    for k in (-1,1):
        # Two short sections on the upper approach with a wide gap at the pavilion.
        pts=[(-6.197,1.649*k,-.213),(-5.212,1.649*k,-.213),
             (-4.611,1.649*k,0.),(-2.433,1.649*k,0.)]
        for a,b in pairwise(pts):
            for rise in (.225,.435,.648):
                p.beam('iron',(*a[:2],a[2]+rise),(*b[:2],b[2]+rise),.028,.027)
            p.beam(DARK,(*a[:2],a[2]+1.038),(*b[:2],b[2]+1.038),.079,.067)
        for x,y,z1 in [*pts,(-3.567,1.649*k,0.)]:
            p.box('iron',x,y,z1+.51,.047,.046,1.037)
    # Solid low stone screens on the valley return. No continuous outer steel cage.
    for a,b in [((C,-1.094),(4.041,-1.094)),((4.041,-1.094),(4.041,1.094)),
                ((4.041,1.094),(C,1.094))]:
        for mat,z0,z1,w in [('base',-.115,.207,.224),('stone',.201,.861,.164),
                            ('limestone',.855,.927,.204),('step',.927,.973,.24)]:
            p.wall(mat,a,b,z0,z1,w,.04)
        p.box('limestone',*b,.531,.264,.266,1.079)
        p.box('step',*b,1.062,.306,.294,.099)
    # East wall buttresses and staggered terraces meet terrain at their toes.
    for i in (-1,1):
        u=i*1.49
        lo=floor(C,u)+z-h-.376
        p.box('stone',C-.022,u,(lo-.212)*.5,.27,.352,-.212-lo)
        p.box('stone',4.035,i*.976,(lo-.271)*.5-.426,.194,.206,.571-lo)


def side(i,u,v,z):
    """Right-handed cyclic frame, positive v points out of the building."""
    x,y=[(u,-v),(v,u),(-u,v),(-v,-u)][i]
    return x,y,z


def chair(p,i):
    """The bowed back is a fan of individual swept staves, surmounted by two rails."""
    def box(mat,u,v,h,w,d,t):p.box(mat,*side(i,u,v,h),w,d,t,i*pi*.5)
    def rail(material,a,b,v,h,w,t):
        box(material,(a+b)*.5,v,h,b-a,w,t)
    L,V,M,a,d=(B,E,F,A,D) if i%2==0 else (E,B,C,D,A)
    spans=[(-L,L)] if i%2==0 else [(-L,-GAP),(GAP,L)]
    for aa,bb in spans:
        ra=aa if i%2 or aa>-L else aa+.043
        rb=bb if i%2 or bb<L else bb-.043
        for h in (TOP-.182,TOP-.033):
            rail(DARK,ra,rb,V-.025,h,.081,.066)
        outer=M-.019
        inner=M-.51
        lo=max(aa,-a+.164)
        hi=min(bb,a-.164)
        rail('stone',lo,hi,M-.24,.168,.473,.462)
        rail('step',lo-.026,hi+.026,M-.23,.374,.506,.04)
        for j in range(4):
            rail(WOOD if j%2 else DARK,lo,hi,inner+.064+.12*j,.431,.112,.077)
        rail(DARK,lo,hi,outer,.478,.075,.084)
        for u in (lo+.051,hi-.051):
            box(DARK,u,inner+.23,.491,.067,.507,.151)
        def bend(u,t):
            return side(i,u,M-.084+(V-M+.061)*t**1.87,.49+(TOP-.505)*t)
        count=ceil((bb-aa)/.149)
        for j in range(count):
            u=aa+(j+.5)*(bb-aa)/count
            if abs(u) > (C-.14 if i%2==0 else F-.12):continue
            for k in range(5):p.beam(DARK,bend(u,k*.2),bend(u,k*.2+.2),.053,.055)
        for u in (ra,rb):
            p.beam(DARK,side(i,u,V-.03,.436),side(i,u,V-.03,TOP),.075,.082)
            if abs(u)<1.:
                box(DARK,u,M-.06,.619,.087,.117,1.208)
                box(WOOD,u,M-.06,1.212,.129,.151,.12)
        rail(DARK,ra,rb,M-.003,.454,.069,.091)
    # The stone under the tip and back rails returns around each outside corner.
    for k in (-1,1):
        if i%2:continue
        box('stone',k*(A+.014),F-.172,.163,.655,.354,.394)
        box('step',k*(A+.014),F-.172,.372,.719,.416,.044)


def hang(p,i):
    """Stepped fretwork, the short corner drops, one downlight strip per bay."""
    def beam(mat,a,b,w=.026,d=.025):
        p.beam(mat,side(i,*a),side(i,*b),w,d)
    a,b=(A,D) if i%2==0 else (D,A)
    m=a-.143
    def chain(seq,h=0.,v=.033,w=.019):
        for (x,y),(X,Y) in pairwise(seq):
            beam(WOOD,(x,b+v,H-.278+y-h),(X,b+v,H-.278+Y-h),w,w)
    beam(DARK,(-a,b,H-.087),(a,b,H-.087),.274,.357)
    beam(WOOD,(-a,b+.078,H-.258),(a,b+.078,H-.258),.094,.065)
    beam(WOOD,(-a,b+.132,H+.029),(a,b+.132,H+.029),.046,.041)
    beam('light',(-m+.08,b+.148,H),(m-.08,b+.148,H),.018,.019)
    beam(DARK,(-m,b+.031,H-.313),(m,b+.031,H-.313),.069,.057)
    n=8 if i%2==0 else 5
    dx=2*m/n
    for j in range(n):
        x=-m+j*dx
        # Interlocking horizontal locks. The two courses cross at the uprights.
        path=[(x,-.022),(x,-.192),(x+dx*.46,-.192),
              (x+dx*.46,-.115),(x+dx*.77,-.115),(x+dx*.77,-.205),(x+dx,-.205)]
        chain(path)
        chain([(2*x+dx-q,z) for q,z in path[::-1]],.138,.028)
        chain([(x+dx*.5,-.022),(x+dx*.5,-.123)])
    for k in (-1,1):
        for j in range(3):
            u=m-.111-j*.139
            chain([(k*u,-.312),(k*u,-.643+j*.122),(k*m,-.643+j*.122)],w=.024)
        u=k*(m+.157)
        beam('iron',(u,b+.169,H+.084),(u,b+.224,H-.049),.045,.043)
        p.tube('iron',side(i,u,b+.226,H+.013),side(i,u,b+.26,H-.152),.049,n=10)
        p.tube('paper',side(i,u,b+.26,H-.152),side(i,u,b+.262,H-.159),.043,n=10)


def sign(p):
    # The upper edge leans out over the signboard. Print the three characters
    # right to left, without the personal signature, handwriting or its seal.
    def board(mat,width,t0,t1,y,thickness):
        p.solid(mat,[(x,-D-.223-RAKE*t+y+offset,MID+(t-.5)*TABLET)
                for t in (t0,t1) for x,offset in [(-width,0.),(width,0.),(width,thickness),(-width,thickness)]])
    board(DARK,SIGN+.019,-.046,1.046,.003,.067)
    board('oak',SIGN,0.,1.,0.,.013)
    relief(p,'shadow','lookout',0.,-D-.228-RAKE/2,MID,.008,
           height=TABLET/hypot(RAKE,TABLET),source='lookout-signs.json',
           lean=RAKE/TABLET,south=True)
    for k in (-1,1):
        x=.546*k
        p.beam('brass',(x,-D-.138,H-.17),(x,-D-.228,MID-TABLET/2),.057)
        p.beam(DARK,(x,-D-.149,H+.185),(x,-D-.456,MID+TABLET/2-.003),.079)
        # Replaceable, gilt-edged plain side boards. No copied couplet.
        x=A*k
        p.box(WOOD,x,-D-.169,1.984,.247,.066,1.944)
        p.box(DARK,x,-D-.209,1.984,.214,.017,1.906)
        for v in (-1,1):
            p.box('brass',x+v*.101,-D-.221,1.984,.006,.009,1.876)
            p.box('brass',x,-D-.222,1.984+v*.94,.2,.009,.007)
            p.box('brass',x,-D-.232,1.984+v*.884,.029,.021,.03,pi/4)
            for j in range(4):
                a=j*pi*.5
                p.tube('brass',(x+.031*cos(a),-D-.217,1.984+v*.815+.031*sin(a)),
                       (x+.031*cos(a),-D-.226,1.984+v*.815+.031*sin(a)),.014,n=6)


def frame(s,h):
    p=site(s,'timber','柱枋、挂落和飞椅',h)
    for x in (-A,A):
        for y in (-D,D):
            p.box(DARK,x,y,H/2+.061,.297,.293,H+.131)
            for mat,w,z,height in [('slate',.369,.126,.282),('stone',.394,.289,.052),
                    ('iron',.323,.363,.104),(WOOD,.312,H-.174,.027),
                    (WOOD,.357,H+.101,.129),(DARK,.425,H+.197,.083)]:
                p.box(mat,x,y,z,w,w,height)
    for j in range(4):
        chair(p,j)
        hang(p,j)
    # Beams and a coffered lining seen from below.
    for j in range(-10,11):
        p.box(WOOD if j%3 else DARK,j*.211,0.,H+.161,.203,D*2,.095)
    for j in range(-1,2):
        p.box(DARK,j*1.268,0.,H+.049,.122,D*2,.175)
    for j in range(-2,3):
        p.box(DARK,0.,j*.531,H+.036,A*2,.083,.155)
    sign(site(s,'plaque','匾额和可替换柱牌',h))


def top(i,r,t,dz=0.):
    # Displacement of each of the four eaves. At t=0 the front curve is
    # constrained by the film. At t=1 the facets approach a common apex.
    x,y=(R,S) if i%2==0 else (S,R)
    h=EAVE+LIFT*(.55*r**2+.45*r**6)*(1.-t)**4+2.284*t**1.79+.284*(1-(1.-t)**9)
    return side(i,x*r*(1.-t),y*(1.-t),h+dz)


def facet(p,i):
    # Five segments across a cover tile. A separate end tile projects past
    # the folded wooden fascia. The underside is plank, not a second roof.
    count=38 if i%2==0 else 31
    ts=[0.,.017,.036,.07,.117,.169,.232,.304,.396,.503,.619,.74,.851,.946]
    profile=[(0.,0.),(.16,.005),(.27,.042),(.49,.06),(.73,.041),(.84,.003)]
    rows=[]
    for n in range(count):
        for u,dz in profile:rows.append((-1.+2*(u+n)/count,dz))
    rows.append((1.,0.))
    for mesh,mat,flip in [(rows,'tile',False),([(j*2./count-1.,-.167) for j in range(count+1)],WOOD,True)]:
        verts=[top(i,r,t,dz*(1.-t*.84)) for t in ts for r,dz in mesh]
        w=len(mesh)
        idx=p.verts(verts)
        faces=[]
        for j in range(len(ts)-1):
            for k in range(w-1):
                a=j*w+k
                face=(a,a+1,a+1+w,a+w)
                faces.append(face[::-1] if flip else face)
        p.index(idx,faces,mat)
    # Tie together the apex and the turned ends.
    p.poly('tile',[top(i,-1.,ts[-1]),top(i,1.,ts[-1]),top(i,1.,1.)])
    for k in range(count):
        a,b=[-1.+2*m/count for m in (k,k+1)]
        t=(a+b)*.5
        u,v=top(i,a,.014,-.087),top(i,b,.014,-.087)
        p.beam(DARK,u,v,.087,.195)
        p.beam(WOOD,top(i,a,.012,-.123),top(i,b,.012,-.123),.135,.036)
        X,Y,Z=top(i,t,.0,.004)
        p.tube('grey_tile',(X,Y,Z),side(i,t*(R if not i%2 else S),
                (S if not i%2 else R)+.041,Z-.012),.061,.055,n=10)
        if k%2==0:
            for r,s in pairwise([.031,.091,.164,.274,.376,.521,.783]):
                p.beam(DARK,top(i,t,r,-.168),top(i,t,s,-.168),.061,.102)
    # Roll cap on each hip, returning past the eaves into a taller fin.
    a,b=(R,S) if i%2==0 else (S,R)
    ridge=[top(i,-1.,t,.113) for t in reversed(ts)]
    ridge+=[side(i,-a-.304*t,b+.304*t,EAVE+LIFT+.113+.869*t**1.53)
            for t in (.166,.36,.533,.72,.877,1.)]
    for u,v in pairwise(ridge):
        p.beam('roof',(*u[:2],u[2]-.144),(*v[:2],v[2]-.144),.153,.283)
        p.tube('tile',u,v,.093,n=10)
        p.tube('roof',(*u[:2],u[2]-.194),(*v[:2],v[2]-.194),.091,n=8)
    q=ridge[-1]
    p.tube('iron',q,side(i,-a-.383,b+.383,q[2]+.016),.094,.048,n=10)
    p.beam(DARK,top(i,-1.,.055,-.236),top(i,-1.,.395,-.228),.177,.186)


def toes(s,park,h,floor,z):
    # The outer two steps of the retaining wall merge into the slope.
    p=site(s,'bank','山坡石台和种植槽',h)
    for row in range(3):
        width=1.39+.513*row
        x=4.081+.606*row
        top=-1.959-1.397*row
        bottom=min(floor(x+.676,v) for v in (-width,0.,width))+z-h-.117
        p.slab('stone',x-.585,-width,x+.586,width,bottom,top-.164)
        p.slab('limestone',x+.552,-width-.029,x+.694,width+.029,top-.247,top+.026)
        p.slab('earth',x-.012,-width,x+.558,width,top-.221,top-.072)
        for k in (-1,1):p.box('limestone',x+.276,k*width,top-.113,.644,.133,.235)
        for j in range(row+4):
            v=(2*j/(row+3)-1.)*(width-.264)
            park.local(p,'shrub',x+.288,v,top-.132,j*.771,k=.751+.153*sin(j),
                       mode='spec',conf=(0,1,3,4)[(j+row)%4])


def build(s,h,floor,z,park):
    terrace(s,h,floor,z)
    toes(s,park,h,floor,z)
    frame(s,h)
    cap=site(s,'tiles','四角攒尖与滴水',h)
    for i in range(4):facet(cap,i)
    crown=EAVE+2.568
    for mat,z0,z1,r,t in [('roof',-.276,-.041,.346,.193),('tile',-.041,.047,.258,.263),
            ('iron',.047,.139,.187,.087),('roof',.139,.273,.084,.128),
            ('tile',.273,.426,.128,.022)]:
        cap.tube(mat,(0.,0.,crown+z0),(0.,0.,crown+z1),r,t,n=16)
    s.meta['wanghu']=dict(frame=[2*A,2*D],floor=h,entrance=2*GAP-.129,
                           tile_rows=138,rise=LIFT,peak=h+crown+.426)

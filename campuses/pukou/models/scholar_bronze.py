"""Editable model of the teaching court sculpture. Local front is -Y.

The frontal proportions come from the survey. Facial details, elbows and
the back of the cloak are interpreted forms. No photographic textures.
"""
from contextlib import contextmanager
from math import cos,sin,pi,tau,exp,sqrt
import numpy as np
from scipy.interpolate import PchipInterpolator

import scholar as b
import plaza as s
from details import sign

MAIN="scholar_cast"
LIT="scholar_rim"
SHADE="scholar_oxide"


def shell(p,loops,mat):
    """Side quads and two radial caps with consistent winding."""
    n=len(loops[0])
    m=len(loops)
    xyz=[pt for ring in loops for pt in ring]
    f=[(k+i,k+(i+1)%n,k+n+(i+1)%n,k+n+i)
       for k in range(0,(m-1)*n,n) for i in range(n)]
    last=(m-1)*n
    xyz.extend([np.mean(ring,axis=0) for ring in (loops[0],loops[-1])])
    f.extend((m*n,(i+1)%n,i) for i in range(n))
    f.extend((m*n+1,last+i,last+(i+1)%n) for i in range(n))
    p.add(xyz,f,mat)


def loft(p,rows,mat=MAIN,n=36,shape=None,sub=2):
    """Cross sections given by z, centre x and y, and two radii."""
    z=np.asarray(rows)[:,0]
    samples=np.r_[np.linspace(z[:-1],z[1:],sub,endpoint=False).T.ravel(),z[-1]]
    curve=PchipInterpolator(z,rows,axis=0)
    loops=[]
    for h,x,y,a,d in curve(samples):
        ring=[]
        for i in range(n):
            theta=tau*i/n
            u,v=a*sin(theta),-d*cos(theta)
            coords=(x+u,y+v,h)
            ring.append(shape(*coords,theta) if shape else coords)
        loops.append(ring)
    shell(p,loops,mat)


def sweep(p,points,radii,mat=MAIN,n=8,ratio=1.,sub=2,axis=(0.,-1.,0.)):
    """Rounded rib, finger or seam with a transported oval section."""
    pts=np.asarray(points)
    s0=np.r_[0.,np.linalg.norm(np.diff(pts,axis=0),axis=1).cumsum()]
    at=np.r_[np.linspace(s0[:-1],s0[1:],sub,endpoint=False).T.ravel(),s0[-1]]
    curve=PchipInterpolator(s0,pts,axis=0)
    normal=curve.derivative()(at)
    # At a stationary interpolation knot use the centred secant.
    still=np.linalg.norm(normal,axis=1)<1.e-9
    if np.any(still):normal[still]=np.gradient(curve(at),axis=0)[still]
    normal/=np.linalg.norm(normal,axis=1)[:,None]
    radius=np.broadcast_to(radii,(len(points),))
    u=np.asarray(axis,float)
    loops=[]
    for pt,r,d in zip(curve(at),np.interp(at,s0,radius),normal):
        u=u-d*np.dot(u,d)
        if np.linalg.norm(u)<.0001:
            u=np.cross(d,np.eye(3)[np.argmin(abs(d))])
        u=u/np.linalg.norm(u)
        v=np.cross(d,u)
        loops.append([pt+r*(cos(i*tau/n)*u+ratio*sin(i*tau/n)*v) for i in range(n)])
    shell(p,loops,mat)


def fluting(p,pts,radii,mat=MAIN,depth=.19,centre=(0.,0.),ratio=1.,n=10):
    """Cut a relief into the robe. The root of each rib goes into the cloth."""
    q=np.asarray(pts)
    knots=np.arange(len(pts))
    t=np.arange(2*len(pts)-1)*.5
    arc=PchipInterpolator(knots,q,axis=0)
    loops=[]
    # Use the same tangent convention as sweep, but transport the section
    # toward the garment core. Offset the rise in the radial direction only.
    for loc,tan,r in zip(arc(t),arc.derivative()(t),np.interp(t,knots,radii)):
        normal=tan/np.linalg.norm(tan)
        radial=np.array([loc[0]-centre[0],loc[1]-centre[1],0.])
        root=radial*depth
        side=np.cross(normal,radial)
        side/=np.linalg.norm(side)
        front=np.cross(side,normal)
        row=[]
        for j in range(n):
            a=j*tau/n
            pt=loc+r*ratio*sin(a)*side+r*cos(a)*front
            row.append(pt+min(0.,cos(a))*root)
        loops.append(row)
    shell(p,loops,mat)


@contextmanager
def piece(c,label,detail=0,base=b.DAIS):
    p=c.part(b.KEY,label,detail)
    with p.at(*s.world(b.U,b.V,base),s.ANGLE):
        yield p


def base(c):
    a,d=b.SX,b.SY
    w,r=b.PX,b.PY
    h=b.DAIS-s.LAWN
    lip=b.LIFT
    with piece(c,"plinth",base=s.LAWN) as p:
        p.block(-a+b.INSET,a-b.INSET,-d+b.INSET,d-b.INSET,-.057,lip-.045,"scholar_stone")
        p.block(-a+.027,a-.027,-d+.027,d-.027,.012,lip-.057,"scholar_stone")
        p.block(-a+.075,a-.075,-d+.075,d-.075,lip-.097,lip-.025,"scholar_joint")
        p.block(-a,a,-d,d,lip-.052,lip,"scholar_polish")
        p.block(-w+.032,w-.032,-r+.032,r-.032,lip-.017,h-.09,"scholar_joint")
        rows=np.linspace(lip,h-.087,5)
        for side in (-1,1):
            for l,t in zip(rows,rows[1:]):
                for i in range(3):
                    p.box((i-1)*w*2/3,side*(r-.024),(l+t)/2,2*w/3-.01,.048,t-l-.01,"scholar_stone")
                    p.box(side*(w-.024),(i-1)*(2*r-.108)/3,(l+t)/2,.048,(2*r-.108)/3-.009,
                          t-l-.01,"scholar_stone")
        p.block(-w+.071,w-.071,-r+.057,r-.057,h-.097,h,MAIN)
        p.block(-w+.086,w-.086,-r+.075,r-.075,h-.026,h+.004,LIT)
    with piece(c,"letters",1,s.LAWN) as f:
        sign(f,"孔子行教像",0.,-r+.004,h-1.075,.239,"bright_gold",vertical=True,
             spacing=1.148,serif=True,thick=.011)
        # The smaller columns are illegible in the public view. Show only
        # line weight, without attributing a name or putting words there.
        for x,z,n in ((.486,h-.364,11),(-.437,h-1.383,8),(-.564,h-1.382,10)):
            for i in range(n):
                for j in range(2):
                    f.box(x+.006*sin(3*i+j),-r-.0017,z-.084*i-.02*j,
                          .04+.015*cos(2*i+j),.007,.012,"gold")
        for i in range(-4,5):
            if i:f.box(i*.366,0.,lip-.001,.007,2*d-.02,.004,"scholar_joint")
        for j in (-.75,0.,.75):
            f.box(0.,j,lip-.001,2*a-.02,.0063,.0045,"scholar_joint")
    c.obstacle(b.KEY,*s.world(b.U,b.V),a*2,d*2,s.Z+s.LAWN,b.TOP-s.LAWN,s.ANGLE)


def cloak(c):
    # Underskirt, shoes, the two hanging panels and the swept-back mantle.
    with piece(c,"robe") as p:
        def folds(x,y,z,a):
            amp=.033+.032*max(0.,1.-z*1.71)
            k=1.+amp*(sin(9.*a+.681*z)+.56*cos(15.*a-1.67*z))
            return x*k,y*k,z
        loft(p,[(0.,.012,0.,.634,.44),(.071,.009,-.007,.594,.419),
              (.211,.008,.007,.525,.394),(.432,.009,.024,.455,.346),
              (.867,-.004,.012,.415,.298),(1.278,.003,.011,.385,.267),
              (1.62,0.,.009,.358,.241)],n=68,shape=folds,sub=3)
        for k in (-1,1):
            p.oval(.283*k,-.313,.072,.114,.213,.091,SHADE,18,8)
            p.oval(.287*k,-.413,.077,.109,.124,.107,MAIN,18,9)
        # The lower edge rises over each shoe and dips in the middle.
        for j in range(3):
            line=[]
            for x in np.linspace(-.616,.629,23):
                z=.021+.151*exp(-((abs(x)-.295)/.151)**2)+.044*exp(-(x/.221)**2)
                y=-.447*sqrt(max(.17,1.-(x/.633)**2))+.012*j
                line.append((x,y,z+j*.036))
            sweep(p,line,[.008]+[.025-j*.003]*21+[.008],LIT if j==1 else MAIN,7,sub=1)
        for k in (-1,1):
            for j in range(3):
                x=(.151+.094*j)*k
                y=-.376+.048*j
                z=.296+.089*j
                sweep(p,[(x+.045*k,y+.009,z),(x,y,z+.047),(.9*x,y+.034,z+.172),
                      (.876*x,y+.027,.774),(.724*x,y+.07,1.08)],
                      [.007,.045,.036,.026,.01],MAIN,9,2.02)
        loft(p,[(.237,.007,-.379,.128,.029),(.268,.001,-.377,.164,.039),
               (.321,.003,-.373,.147,.032),(.772,.004,-.312,.156,.055),
               (1.241,.006,-.293,.153,.062)],n=26)
        # A high and narrow torso is visible between the sleeves.
        def ribs(x,y,z,a):
            weight=1.+.031*(cos(11*a+z*1.64)+.55*cos(17*a+.78*z))
            return x*weight,y*weight,z
        loft(p,[(.887,.001,-.014,.368,.322),(1.189,.006,-.014,.392,.317),
               (1.619,.001,-.011,.38,.321),(1.989,.0,-.01,.414,.313),
               (2.164,-.002,-.027,.43,.269),(2.311,-.009,-.042,.419,.236),
               (2.392,-.023,-.062,.368,.214),(2.469,-.023,-.094,.231,.161),
               (2.528,-.022,-.108,.13,.116)],n=56,shape=ribs)
    with piece(c,"mantle") as p:
        # Warp the hem up at the centre and keep the sides gathered.
        def train(x,y,z,a):
            q=.311*max(0.,1.-(z-.782)/.733)**2
            h=q*(.94*exp(-((a-pi)/.893)**2)+exp(-((a if a<pi else a-tau)/.575)**2))
            d=1.+.036*sin(13*a+1.24*z)+.027*sin(7*a-3.21*z)
            return x*d,y*d,z+h
        loft(p,[(.764,.007,.003,.476,.356),(.84,-.004,.007,.523,.384),
                (.936,-.004,.006,.555,.385),(1.132,.005,.009,.498,.357),
                (1.279,.009,.014,.463,.344),(1.57,.002,.011,.416,.343),
                (1.876,.007,.008,.426,.348),(2.163,-.004,-.029,.42,.291),
                (2.281,-.012,-.051,.382,.213)],n=64,shape=train)
    with piece(c,"edging",1) as p:
        for k in (-1,1):
            # The double line from the chest flares out on either side.
            for j in range(4):
                a=j*.043
                pts=[(.056*k,-.374,1.076),((.197+a)*k,-.379+.3*a,.981+.51*a),
                     ((.368+.51*a)*k,-.35+.43*a,.842+.714*a),
                     ((.501+.32*a)*k,-.243+.38*a,.851+1.074*a),
                     ((.548-.255*a)*k-.004,-.144-.88*a,.932+1.457*a),
                     ((.496-.88*a)*k+.008,-.175-1.12*a,1.125+1.15*a),
                     ((.401-1.113*a)*k,-.211-1.11*a,1.447+.45*a),
                     ((.272-.91*a)*k,-.288-.51*a,1.686)]
                fluting(p,pts,[.011,.022,.027,.032,.034,.041,.036,.009],
                        LIT if j==1 else MAIN,.268,ratio=1.21,n=12)
            sweep(p,[(.013*k,-.393,1.083),(.145*k,-.389,1.038),
                    (.251*k,-.361,.967),(.323*k,-.338,.929)], [.017,.021,.02,.011],MAIN,8)
            # Two broad plaits over the back, all inferred.
            for j in range(4):
                x=(.083+j*.084)*k
                pts=[(.54*x,.132,2.387),(.713*x,.263-.021*j,2.17),
                    (x,.354-.035*j,1.783),(.91*x,.342-.032*j,1.45),
                    (1.19*x,.369-.031*j,1.289),(1.276*x,.347-.032*j,1.036)]
                sweep(p,pts,[.008,.029,.023,.017,.023,.005],MAIN,8,1.248)
        # Two shallow ends of the overlap, mostly in shadow under the hands.
        for k in (-1,1):
            x=.041*k
            fluting(p,[(x*.37,-.367,1.061),(x,-.349,1.225),
                     (x*.94,-.339,1.412),(x*.83,-.347,1.651),
                     (x*.56,-.324,1.896)],[.009,.026,.021,.017,.006],
                    MAIN,.251,ratio=1.312)
        for j in range(3):
            h=1.217+.119*j
            sweep(p,[(-.056,-.32,h+.014),(-.031,-.354,h+.014),
                     (.019,-.354,h+.002),(.061,-.32,h)],
                    [.008,.013,.014,.012],MAIN,9,1.47)


def sleeves(c):
    # Each sleeve hangs below its bent forearm. Slit along the lower rim.
    with piece(c,"cuffs") as p:
        for side in (-1,1):
            def weight(x,y,z,a):
                depth=max(0.,min(1.,(2.039-z)/.385))
                bend=.04*depth*sin(3.*a-.38*z)
                return x-.015+.009*sin(8*a+z),y+.017*sin(7*a+.6*z),z+bend
            rows=[(1.341,.248,-.371,.124,.084),(1.384,.269,-.323,.146,.163),
                  (1.512,.301,-.284,.163,.225),(1.701,.332,-.251,.185,.254),
                  (1.838,.342,-.228,.195,.272),(1.926,.321,-.222,.216,.277),
                  (2.038,.331,-.167,.18,.212),(2.164,.346,-.123,.142,.178),
                  (2.265,.327,-.091,.119,.163),(2.356,.288,-.058,.109,.122),
                  (2.392,.243,-.059,.077,.095)]
            loft(p,[(z,x*side,y,w,r) for z,x,y,w,r in rows],n=44,shape=weight)
            sweep(p,[(.414*side,-.116,2.066),(.432*side,-.239,1.949),
                     (.345*side,-.423,1.896),(.187*side,-.542,1.94),
                     (.106*side,-.569,1.997)],[.11,.118,.137,.105,.071],
                  MAIN,27,1.08,4,(0,0,1))
            # Overlapping pipe at the open cuff and a dark recessed oval.
            for x,y,z,r,mat in [(.172,-.533,1.975,.121,LIT),(.154,-.557,1.994,.111,MAIN),
                               (.139,-.568,1.994,.092,SHADE)]:
                p.tube((x*side,y,z),((x-.033)*side,y-.032,z+.008),r,mat,24)
        # One looped relief at the chest as seen on the right.
        sweep(p,[(.275,-.247,2.028),(.277,-.285,2.147),(.273,-.291,2.223)],
              [.057,.043,.037],SHADE,11)
        p.oval(.269,-.294,2.202,.064,.038,.027,LIT,15,8)
        p.oval(.271,-.291,2.185,.062,.033,.024,MAIN,13,7)
    with piece(c,"pleats",1) as p:
        for k in (-1,1):
            for j in range(5):
                a=j*.054
                fluting(p,[((.153+a*.864)*k,-.494+.096*a,1.36+.273*a),
                         ((.167+a)*k,-.529+.139*a,1.467+.193*a),
                         ((.206+a*1.06)*k,-.544+.214*a,1.799),
                         ((.186+a)*k,-.55+.346*a,1.925),
                         ((.167+.69*a)*k,-.54+.36*a,1.984)],
                       [.013,.025,.029,.03,.013],MAIN,
                       .432,(.275*k,-.25),1.18)
            for j in range(2):
                a=j*.068
                fluting(p,[(.245*k,-.323,2.052+.5*a),(.334*k,-.344,2.064+.562*a),
                         (.453*k,-.29,2.044+.83*a),(.494*k,-.166,2.04+.81*a),
                         (.457*k,-.074,2.078+.482*a)],
                        [.012,.021,.031,.027,.007],MAIN,.444,(.339*k,-.142),.964)
            # Criss-cross seams rising through the collar.
            for j in range(2):
                off=j*.042
                seq=[(.126*k,.044,2.469),((.176+off)*k,-.078,2.454),
                    ((.181+off)*k,-.172,2.379),((.129+off)*k,-.272,2.251),
                    (.026*k,-.342,2.083),(-.06*k,-.363,1.942)]
                sweep(p,seq,[.032,.024,.027,.031,.021,.011],MAIN if j else LIT,10,1.13)


def gesture(c):
    # Fold the left hand over the other fist. The fingers on the far side
    # are largely hidden in the 1-02 observation.
    with piece(c,"hands") as p:
        for side in (-1,1):
            sweep(p,[(side*.135,-.501,1.946),(side*.094,-.566,1.99),
                     (side*.044,-.608,2.017)], [.066,.079,.081],MAIN,13)
        p.oval(-.018,-.596,2.022,.096,.093,.096,MAIN,20,10)
        p.oval(.044,-.659,2.035,.086,.061,.092,MAIN,18,10)
        # Four separate rounded fingers across the back of the hand.
        for j in range(4):
            dx=-.018*j
            dy=.004*j
            z=2.104-.035*j
            pts=[(.101+dx*.5,-.668+dy,z-.058),(.065+dx,-.712+dy,z-.024),
                 (-.011+dx,-.714+dy,z+.012),(-.049+dx,-.692+dy,z+.009),
                 (-.079+dx,-.646+dy,z-.013)]
            sweep(p,pts,[.015,.022,.021,.018,.012],MAIN,10,sub=3)
            p.oval(*pts[-1],.013,.014,.013,MAIN,10,5)
        sweep(p,[(-.092,-.632,2.056),(-.075,-.645,2.105),(-.051,-.659,2.134),
                 (.002,-.658,2.125),(.036,-.675,2.113)],[.022,.023,.027,.024,.017],LIT,11)
        sweep(p,[(.099,-.626,2.071),(.089,-.641,2.112),(.053,-.669,2.123),(.012,-.68,2.116)],
              [.027,.029,.024,.014],MAIN,10)


def visage(c):
    # The head is slightly turned. Sculpt a flattened frontal plane, brow
    # ridges, recessed sockets and malar area on the same continuous skin.
    with piece(c,"head") as p,p.at(-.031,-.134,.0,-.069):
        def features(x,y,z,a):
            if y>=-.023:return x,y,z
            cheek=.014*exp(-((abs(x)-.083)/.042)**2-((z-2.615)/.032)**2)
            socket=.013*exp(-((abs(x)-.064)/.041)**2-((z-2.673)/.022)**2)
            forehead=.009*exp(-((z-2.709)/.029)**2)
            return x,y+(socket-cheek-forehead)*cos(a),z
        loft(p,[(2.289,.002,.03,.121,.119),(2.403,.002,.023,.132,.12),
                (2.455,.0,-.011,.106,.117),(2.511,.0,-.014,.124,.117),
                (2.573,.0,-.009,.141,.13),(2.629,0.,-.012,.145,.136),
                (2.686,.0,-.008,.14,.135),(2.757,.0,.0,.142,.135),
                (2.794,.0,.007,.135,.128),(2.838,.0,.018,.111,.099),
                (2.854,.0,.021,.043,.039)],MAIN,54,features,3)
        loft(p,[(2.571,.003,-.141,.012,.009),(2.587,.001,-.158,.039,.034),
                (2.599,.0,-.161,.044,.036),(2.619,.0,-.158,.03,.029),
                (2.668,.0,-.142,.022,.024),(2.712,.0,-.121,.028,.023)],MAIN,22)
        p.oval(0.,-.162,2.599,.026,.038,.021,LIT,18,8)
        for k in (-1,1):
            p.oval(k*.027,-.164,2.586,.009,.016,.005,SHADE,12,6)
            p.oval(k*.14,.003,2.628,.029,.037,.058,MAIN,16,8)
            p.oval(k*.16,-.002,2.634,.011,.021,.032,SHADE,10,6)
            sweep(p,[(k*.138,-.021,2.586),(k*.159,-.022,2.611),
                    (k*.167,.011,2.654),(k*.15,.014,2.678),(k*.131,-.019,2.667)],
                    [.006,.008,.009,.011,.008],LIT,8)
        # Slightly downturned mouth tucked between the moustache and beard.
        p.oval(0.,-.145,2.539,.055,.023,.013,MAIN,16,8)
        sweep(p,[(-.052,-.141,2.539),(0.,-.166,2.543),(.051,-.141,2.541)],
              [.002,.003,.002],SHADE,7)
    with piece(c,"eyes",1) as p,p.at(-.031,-.134,.0,-.069):
        for k in (-1,1):
            p.oval(.061*k,-.122,2.663,.036,.013,.012,SHADE,15,6)
            sweep(p,[(.031*k,-.136,2.66),(.062*k,-.136,2.672),
                     (.095*k,-.116,2.668),(.104*k,-.108,2.661)],
                    [.003,.005,.005,.002],LIT,7)
            sweep(p,[(.034*k,-.13,2.659),(.064*k,-.131,2.652),
                     (.09*k,-.119,2.659)], [.002,.005,.002],MAIN,7)
            sweep(p,[(.014*k,-.144,2.689),(.052*k,-.137,2.701),
                    (.08*k,-.129,2.704),(.105*k,-.101,2.697),(.124*k,-.082,2.684)],
                    [.011,.014,.016,.014,.0018],SHADE,9)
            sweep(p,[(.042*k,-.146,2.603),(.061*k,-.143,2.586),
                     (.083*k,-.123,2.552),(.093*k,-.108,2.533)],
                    [.003,.007,.005,.0016],MAIN,7)
        for h in [2.725,2.744]:
            pts=[(x,-.136*sqrt(1.-(x/.144)**2)-.003,h+.003*cos(62*x))
                 for x in np.linspace(-.081,.081,9)]
            sweep(p,pts,[.0009]+[.0024]*7+[.0009],MAIN,6,sub=1)


def hair(c):
    with piece(c,"hair") as p,p.at(-.031,-.134,.0,-.069):
        # The swept hairline rises towards the forehead. The low knot
        # should break the silhouette in the frontal survey window.
        def fringe(x,y,z,a):
            return x,y,z-.122*min(1.,(2.862-z)/.09)*(1.-cos(a))*.5
        loft(p,[(2.753,.0,.009,.143,.151),(2.782,.001,.011,.148,.149),
               (2.826,.003,.014,.119,.131),(2.86,.004,.026,.072,.079),
               (2.871,.006,.032,.029,.032)],SHADE,35,fringe)
        for k in (-1,1):
            p.oval(.032*k,.038,b.H-.04,.048,.051,.04,MAIN,17,8)
            p.oval(.119*k,.043,2.631,.03,.057,.084,SHADE,14,6)
        loft(p,[(2.107,-.007,-.226,.029,.036),(2.141,-.001,-.224,.076,.047),
                (2.232,.0,-.198,.118,.057),(2.381,.002,-.148,.137,.082),
                (2.496,.001,-.101,.135,.083),(2.542,.0,-.079,.127,.072),
                (2.578,.0,-.04,.123,.07),(2.616,.0,-.019,.122,.046)],
              MAIN,39,sub=2)
        for k in (-1,1):
            sweep(p,[(0.,-.159,2.56),(.043*k,-.164,2.567),(.079*k,-.146,2.55),
                     (.109*k,-.127,2.51),(.127*k,-.132,2.449),(.141*k,-.142,2.391)],
                 [.008,.018,.019,.024,.019,.003],SHADE,10,1.37)
    with piece(c,"strands",1) as p,p.at(-.031,-.134,.0,-.069):
        for i in range(13):
            v=(i-6)/6.
            a=abs(v)
            az=.3*i
            pts=[(.106*v,-.139+.061*a,2.547+.064*a),(.121*v,-.192+.055*a*a,2.476),
                 (.123*v,-.236+.05*a*a+.009*cos(az),2.362),
                 (.116*v+.009*sin(az),-.251+.037*a*a,2.293),
                 (.087*v-.009*cos(az),-.268+.026*a*a,2.196+.031*a),
                 (.023*v,-.26+.004*cos(az),2.113+.032*a)]
            fluting(p,pts,[.004,.011,.013,.013,.009,.002],
                    LIT if i%5==0 else MAIN,.217,(0.,-.082),1.09,9)
        for i in range(13):
            a=tau*i/13
            path=[(.143*sin(a),.009-.15*cos(a),2.766-.065*(1.-cos(a))),
                  (.131*sin(a),.019-.142*cos(a),2.815-.023*(1.-cos(a))),
                  (.079*sin(a),.029-.091*cos(a),2.854),
                  (.051*sin(a),.036-.049*cos(a),2.872)]
            sweep(p,path,[.002,.004,.003,.002],MAIN,7)


def build(c):
    c.group(b.KEY,"教学楼中庭 · 孔子行教像","prop","VR 1-02 / 2-07",
            s.world(b.U,b.V),"measured silhouette and plinth, interpreted detail and rear")
    base(c)
    cloak(c)
    sleeves(c)
    gesture(c)
    visage(c)
    hair(c)
    b.cameras(c)

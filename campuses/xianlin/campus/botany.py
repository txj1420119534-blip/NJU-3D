"""Original metric plant library. Grow meshes once, instance in the site assembly.

LOD is a photographic choice, not a botanical classification. The pencil-like
evergreen and the deciduous fans are separate skeletons, as are bank willows.
Every colour and blade outline is generated here, without image cutouts.
"""
import argparse
from math import atan2, cos, pi, sin, tau
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from mesh import Mesh, vector

# Summer leaves. Red garden forms are restricted to border planting.
# H, characteristic crown radius, first limb height, spiral turns, palette.
TREES = {
    'plane': (10.9,4.1,2.73,12,'4b672c 67832d 7c9139 9da34a'),
    'camphor': (8.64,3.38,2.12,13,'28432c 3d602e 597638 738737'),
    'maidenhair': (10.35,2.96,2.58,18,'566f27 78923c 8f9a36 aab44c'),
    'willow': (7.69,3.82,1.97,10,'384e23 627b36 849432 9ea652'),
    'cedar': (11.43,3.41,.82,28,'203529 2e5138 48643b 68794c'),
    'dawn': (15.92,2.46,2.75,38,'39522d 506c35 657e32 83964b'),
    'maple': (5.31,2.72,1.13,9,'435322 68752a 87913b 9ea73a'),
    'plum': (4.88,2.42,1.19,10,'442b28 64332f 7c3931 954233'),
    'myrtle': (4.24,2.04,.95,9,'415b26 57802f 799033 9da345'),
}
# Normalised silhouette. First vertex is a petiole, last the midrib.
BLADES = {
    'broad': [(0.,0.),(.24,-.75),(.64,-1.),(1.,0.),(.64,1.),(.24,.75)],
    'maple': [(0.,0.),(.37,-.97),(.45,-.49),(.71,-.83),(.62,-.28),
              (1.,0.),(.62,.28),(.71,.83),(.45,.49),(.37,.97)],
    'plane': [(0.,0.),(.25,-.94),(.42,-.62),(.76,-.82),(.65,-.38),
              (1.,0.),(.65,.38),(.76,.82),(.42,.62),(.25,.94)],
    'maidenhair': [(0.,0.),(.68,-1.),(.92,-.64),(1.,-.12),(.83,0.),
                   (1.,.12),(.92,.64),(.68,1.)],
    'lance': [(0.,0.),(.38,-1.),(1.,0.),(.38,1.)],
}
FLATS = {'plane':.515,'maple':.55,'maidenhair':.61,'broad':.331,'lance':.209}


def spray(m, rng, positions, length, rgb, blade='broad', roll=None, el=None,
          flat=False, width=None, align=None):
    pts = np.asarray(positions)
    n = len(pts)
    if n == 0:
        return
    yaw = rng.uniform(0.,tau,n) if align is None else align
    a,b = np.cos(yaw),np.sin(yaw)
    roll = rng.normal(0.,.481,n) if roll is None else np.broadcast_to(roll,n)
    el = rng.uniform(-.89,.855,n) if el is None else np.broadcast_to(el,n)
    inc,run = np.sin(el),np.cos(el)
    v = np.column_stack((a*run,b*run,inc))
    w = np.column_stack((-b,a,np.zeros(n)))*np.cos(roll)[:,None]
    w += np.column_stack((-a*inc,-b*inc,run))*np.sin(roll)[:,None]
    norm = np.cross(v,w)
    half = FLATS[blade] if width is None else width
    size = np.asarray(length*rng.uniform(.713,1.19,n))[:,None]
    v *= size
    w *= size*half
    norm *= size*rng.normal(.14,.057,n)[:,None]
    if flat:
        verts = np.stack([pts,pts+v*.41-w,pts+v-norm,pts+v*.583+w*.91],1)
        tri = np.array([[0,1,2],[0,2,3]])
    else:
        co = BLADES[blade]
        verts = np.stack([pts+v*x+w*y-norm*(x*x-.32*abs(y))
                          for x,y in co]+[pts+v*.453],1)
        tri = np.array([[j,(j+1)%len(co),len(co)] for j in range(len(co))])
    f = (tri[None,:,:]+np.arange(n)[:,None,None]*verts.shape[1]).reshape(-1,3)
    ids = np.asarray([m.id(tag) for tag in rgb])
    # Spring-green tips occur on the outside of the crown.
    score = np.clip(rng.random(n)*.91+np.clip((pts[:,2]-.6)/20.,0.,.22)-.04,0.,.999)
    mat = np.repeat(ids[(score*len(ids)).astype(int)],len(tri))
    m.batch(mat,verts.reshape(-1,3),f,True)


def strand(m, rng, mat, path, radii, sides, wrinkle=.07):
    """Sweep a tapered ring with parallel transport so elbows have no open joints."""
    p = np.asarray(path)
    d = np.gradient(p,axis=0)
    tang = d / np.linalg.norm(d,axis=1,keepdims=True)
    u = np.array([1.,0.,0.]) if abs(tang[0,0])<.93 else np.array([0.,1.,0.])
    samples = []
    angle = np.arange(sides)*tau/sides
    noise = 1.+rng.uniform(-wrinkle,wrinkle,(len(angle),1))
    for t,r,a in zip(tang,radii,p):
        u = u-np.dot(u,t)*t
        u /= np.linalg.norm(u)
        v = np.cross(t,u)
        ring = np.cos(angle)[:,None]*u+np.sin(angle)[:,None]*v
        samples.extend(a+r*ring*noise)
    faces = []
    for k in range(0,len(samples)-sides,sides):
        for j in range(sides):
            a,b = k+j,k+(j+1)%sides
            faces.append((a,b,b+sides,a+sides))
    faces.extend([range(sides-1,-1,-1),range(len(samples)-sides,len(samples))])
    m.poly(mat,samples,faces,True)


def hub(r,ang,z=0.):
    return np.array([r*cos(ang),r*sin(ang),z])


def limb(m,rng,mat,p0,p1,rad,r2,k,n,jitter=.05,bow=.0):
    s = np.linspace(0.,1.,k+1)
    p = p0+(p1-p0)*s[:,None]
    l = np.linalg.norm(p1-p0)
    p[1:-1] += rng.normal(0.,l*jitter,(k-1,3))
    p[:,2] += np.sin(pi*s)*l*bow
    strand(m,rng,mat,p,rad+(r2-rad)*s**.91,n)
    return p


def wood(m,rng,kind,detail):
    h,r,f,branches,_ = TREES[kind]
    h *= rng.uniform(.935,1.056)
    r *= rng.uniform(.912,1.087)
    conifer = kind in ('cedar','dawn')
    forked = kind in ('willow','maple','plum','myrtle')
    trunk = 'willow_bark' if kind=='willow' else ('trunk' if kind=='plane' else 'bark')
    mat = trunk if detail else 'twig'
    girth = (h*.019 if not conifer else h*.0153)*rng.uniform(.85,1.15)
    length = f+(h-f)*(.472 if forked else .978)
    spine = np.r_[[-.26,0.,.26,.74],np.linspace(min(f,1.32),length,int(5.+length))]
    q = rng.normal(0.,1.,2)*(.324 if forked else .115)
    p = np.column_stack([np.outer((spine/length)**2,q)*length*.21,spine])
    p[:,:2] += rng.normal(0.,.055*girth+(.013 if forked else .004),(len(p),2))
    rad = girth*(1.-np.maximum(spine/length,0.)**1.21*.96)
    rad[:3] *= [2.,1.611,1.153]
    strand(m,rng,trunk,p,rad,14 if detail else 8,.144)
    if detail:
        for a in np.arange(0,tau,.723):
            tip = hub(girth*rng.uniform(2.7,4.48),a,-.172)
            limb(m,rng,trunk,hub(girth*.63,a,.476),tip,girth*.561,.024,4,7,.03,-.117)
    clusters = []
    # Spiral primary limbs lead to paired secondary fans. Attach to the real
    # centreline, including on leaning trunks and branching ornamental trees.
    j0 = rng.uniform(0.,tau)
    for i in range(branches):
        ratio = (i+.3)/branches
        az = j0+2.399963*i+rng.uniform(-.25,.25)
        bot = min(length*.984,f+ratio*(length-f)*(.961 if conifer else .81))
        start = np.array([np.interp(bot,spine,p[:,j]) for j in range(3)])
        if conifer:
            span = r*(1.-ratio)**.815*rng.uniform(.84,1.22)
            up = rng.uniform(-.141,.423) if kind=='cedar' else rng.uniform(.25,.97)
            bow = -.115
        else:
            span = r*(.77+.32*sin(pi*ratio))*(1.-ratio**3.68)*rng.uniform(.71,1.15)
            tip = (.283+.718*ratio+.133*sin(pi*ratio))*(h-f)+f
            up = tip-bot+rng.uniform(-.046,.09)*(h-f)
            bow = .193 if kind=='willow' else -.104
        end = start+hub(span*.866,az,up*.832)
        thick = (1.-ratio*.872)*girth*(.243 if conifer else .527)
        branch = limb(m,rng,mat,start,end,thick,thick*.217,5 if detail else 3,
                      7 if detail else 4,.062,bow)
        k = (4 if conifer else 6) if detail else (3 if conifer else 4)
        for j in range(k):
            t = (j+.521)/k
            base = branch[min(len(branch)-1,max(1,round((.32+.89*t)*(len(branch)-1))))]
            ang = az+(-1)**j*rng.uniform(.301,1.41)
            if conifer:
                ext = min(1.,(h-base[2]+.32)*.481)
                q = hub((.46+.27*rng.random())*ext,ang,ext*rng.uniform(-.24,.53))
            else:
                ext = r*.33*rng.uniform(.68,1.03)
                q = hub(ext,ang,ext*rng.uniform(.22,1.36))
            end2 = base+q
            if detail:
                mid = limb(m,rng,mat,base,end2,.023*ext+.007,.006,3,5,.068,bow/2)
                for z in [1,2,3]:
                    bp = mid[z]
                    a = ang+(-1)**z*rng.uniform(.4,1.65)
                    tip2 = bp+hub(rng.uniform(.273,.524)*ext,a,ext*rng.uniform(-.11,.585))
                    m.tube('twig',bp,tip2,.009,.002,n=4,caps=False)
                    clusters.append((bp,tip2))
            else:
                m.tube('twig',base,end2,.026,.005,n=3,caps=False)
                clusters.append((base,end2))
    return np.array(clusters)


def crowns(m,rng,kind,tips,hero):
    h,r,_,_,col = TREES[kind]
    pal = ['leaf_'+s for s in col.split()]
    conifer = kind in ('cedar','dawn')
    blade = kind if kind in BLADES else ('lance' if conifer else 'broad')
    count = round((r**1.46)*(1885 if hero else 411))
    if conifer:
        count = round((h+5)*(1281 if hero else 202))
    if kind=='willow':
        count //= 3
        blade = 'lance'
    a,b = tips[:,0],tips[:,1]
    groups = int(np.ceil(count/(11 if hero else 7)))
    idx = rng.integers(len(tips),size=groups)
    root = a[idx]+(b-a)[idx]*rng.uniform(.18,.999,(groups,1))
    loc = root.copy()
    spread = r*(.059 if hero else .081) if not conifer else (.183 if hero else .215)
    if kind=='dawn':
        spread = np.maximum(.079,(h+4-loc[:,2])*.015)[:,None]
    # A shoot per fan. Bound the span and attach leaves to a bent twig,
    # preventing isolated leaves above and outside a desaturated silhouette.
    u = rng.normal(0.,1.,root.shape)
    u /= np.linalg.norm(u,axis=1)[:,None]
    u[:,2] += .13
    loc += u*spread*2.09
    if hero:
        for p,q in zip(root,loc):
            m.tube('twig',p,q,.0051,.0021,n=3,caps=False)
    v = rng.integers(groups,size=count)
    loc = root[v]+(loc-root)[v]*rng.uniform(.08,1.,(count,1))
    size = .186 if hero else .368
    if conifer:
        size *= 1.27 if hero else 1.19
    if kind in ('maple','plum','myrtle'):
        size *= .845
    spray(m,rng,loc,size,pal,blade,flat=not hero,width=(.315 if hero else .33) if conifer else (None if hero else .369))
    if kind=='myrtle':
        loc = b[b[:,2]>2.45]
        pts = np.repeat(loc,35 if hero else 8,axis=0)+rng.normal(0.,.072,(len(loc)*(35 if hero else 8),3))
        spray(m,rng,pts,.075 if hero else .147,
              ['petal_992951','petal_d95289','petal_f99aad'],'broad',flat=not hero,width=.57)
    if kind=='willow':
        strands = []
        # Long whip branches bend under gravity and drift slightly east.
        for st in b:
            for _ in range(3 if hero else 4):
                l = min(st[2]-.418,rng.uniform(.86,4.14))
                d = hub(rng.uniform(.07,.593),atan2(st[1],st[0])+rng.uniform(-1.58,1.58))
                ns = max(2,int(l*(4.2 if hero else 1.91)))
                s = np.linspace(0.,1.,ns+1)
                c = st+s[:,None]**.414*d
                c[:,2] -= l*s
                c[:,0] += .27*s**2+.027*np.sin(15*s)
                for p,q in zip(c[:-1],c[1:]):
                    if hero:
                        m.tube('twig',p,q,.0052,.004,n=3,caps=False)
                    strands.extend(p+(q-p)*rng.uniform(0.,1.,(6 if hero else 4,1)))
        spray(m,rng,strands,.228 if hero else .313,pal,'lance',el=rng.uniform(-1.3,-.24,len(strands)),
              flat=not hero,width=.135 if hero else .26)


def distant(m,rng,kind):
    """Understory seen against the ridge. Fractal branching, not green solids.

    A small tuft under each limb represents the dark interior. Several angled
    sprays break up its boundary at scales that survive a distant camera.
    The final cut is different for the rising cedar and the broad crowns.
    """
    h,r,f,k,palette = TREES[kind]
    pine = kind in ('cedar','dawn')
    cols = ['tuft_'+s for s in palette.split()]
    bend = hub(rng.uniform(.04,.336),rng.uniform(-pi,pi),0.)
    m.tube('bark',(0.,0.,-.7),bend+[0.,0.,.872*h],.018*h,.004*h,6)
    count = 22 if pine else 16
    n = 5
    for j in range(count):
        t = (j+rng.random()*.61)/count
        a = j*2.399963+rng.uniform(-.335,.335)
        spread = (.76*(1.-t)**.63+.092) if pine else (.78*(1.-t*t)**.38+.19)
        d = r*spread*rng.uniform(.73,1.09)
        z = f+(h-f)*(.049+.842*t if pine else .169+.652*t)
        trunk = bend*(z/h)+[0.,0.,z-(.37 if pine else 1.267)]
        cp = bend*(z/h)+hub(.571*d,a,z)+rng.normal(0.,.08,3)
        m.tube('bark',trunk,cp,.074*(1.-.566*t),.018,n=4,caps=False)
        # Tufts are elongated along the branch. Bottom and cross sections
        # are irregular to avoid a row of identical polygonal apple shapes.
        def local(x,y,z):
            return (hub(x*d*.627,a)+hub(y*(d*.429+.096),a+pi/2.)
                    +np.array([0.,0.,z*(h-f)*(.069 if pine else .167)+x*(.107 if pine else .365)]))
        v = [cp+local(-.31,0.,-.72)]
        fcs,ids = [],[]
        for layer,(dz,radius) in enumerate([(-.336,1.),(.451,.734)]):
            for i in range(n):
                alpha = i*tau/n+.47*layer
                rr = radius*rng.uniform(.669,1.311)
                v.append(cp+local(rr*cos(alpha),rr*sin(alpha),dz+rng.uniform(-.185,.186)))
        v.append(cp+local(-.249,.126,.827))
        for i in range(n):
            p,q = 1+i,1+(i+1)%n
            fcs.extend([(0,q,p),(p,q,p+n),(q,q+n,p+n),(p+n,q+n,len(v)-1)])
            base = int(rng.integers(2))
            ids.extend(m.id(cols[col]) for col in [0,base,base,base+1])
        m.batch(ids,v,fcs,True)
        # Layered sprays partially conceal the mass of the tuft.
        points,yaws,elevation = [],[],[]
        sections = 7 if pine else 9
        for i in range(sections):
            u = i*2.399963
            mid = local(.746*cos(u),.731*sin(u),rng.uniform(-.52,.68))
            tip = cp+mid
            y = atan2(mid[1],mid[0])
            for j2 in range(3):
                points.append(tip+hub(rng.uniform(-.124,.146),y+pi/2.,rng.uniform(-.16,.154)))
                yaws.append(y+(j2-1)*.776)
                elevation.append(rng.uniform(-.637,.167) if pine else rng.uniform(-.293,1.033))
        length = min(1.1,d*.538+.116)
        spray(m,rng,points,length,cols,flat=True,width=.322 if pine else .397,
              align=np.array(yaws),el=np.array(elevation))
    if pine:
        # Irregular multi-leader silhouette above the last tier.
        tip = [bend+hub(.097,(k%5)*tau/5.,h*(.856+.029*(k//5))) for k in range(20)]
        spray(m,rng,tip,.695,cols,'lance',flat=True,width=.214,
              el=rng.uniform(.93,1.4,len(tip)))


HEDGES = {
    'hedge': '28381c 41582d 60772a 899a37',
    'hedge_copper': '443316 773521 94402e c36542',
    'hedge_ruby': '3d1921 61232d 7d202d a5323f',
    'low_ruby': '401e22 60212b 772932 a04339',
    'low_green': '69752a 889632 a9b62d c3c654',
    'shrub': '304326 517025 849538 a4a844',
    'shrub_gold': '52561a 819028 a6b535 bbc152',
    'shrub_gloss': '253e26 344f23 526433 687d45',
    'shrub_red': '382223 571a21 732430 a52a30',
}
FLOWERS = {
    'scarlet': 'a70b09 d01a10 f9220c ff5431',
    'silver': '96ad83 cacfb7 d9d9c9 f8f2e1',
    'marigold': 'e26e06 f69d0f ffb704 f6db49',
    'ruby_flower': '922345 d8213a ff4457 f68b95',
    'lake_flower': '80384c e45a86 ff9bbb ffdcea',
    'viola': '4e289e 5f4ac4 755bd4 8770f4',
    'viola_lilac': '442460 674db2 916fd6 b0a3ed',
    'iris': '45346f 7266a4 9891d8 c2c2eb',
}


def hedge(m,rng,tag):
    small = tag.startswith('low_')
    remote = tag.startswith('shrub')
    r = .443 if small else (.494 if remote else .395)
    count = 183 if small else (93 if remote else 651)
    height = .64 if small else (.986 if remote else .587)
    pal = ['leaf_'+q for q in HEDGES[tag].split()]
    phi = np.linspace(0,tau,10,endpoint=False)
    tiers = []
    for a,b in [(-.173,.312),(.24,.736),(.714,.887),(.879,.386)]:
        shade = rng.uniform(.711,1.054,len(phi))*b*r
        tiers.extend(np.column_stack((shade*np.cos(phi+a),shade*np.sin(phi+a),np.full(len(phi),height*a))))
    faces = [(j,k,k+10,j+10) for j in range(30) for k in [(j//10)*10+(j+1)%10]]
    m.poly(pal[0],tiers,faces+[range(30,40)],True)
    yaw = rng.uniform(0,tau,count)
    levels = rng.uniform(0.,1.,count)
    top = (1.-(levels-.68)**2)**.49
    radius = r*rng.uniform(.79,1.104,count)*top
    radius[levels>.85] *= rng.uniform(.21,.93,sum(levels>.85))
    pos = np.column_stack((radius*np.cos(yaw),radius*np.sin(yaw),levels*height))
    size = .112 if not remote else .231
    spray(m,rng,pos,size,pal,'broad',el=rng.uniform(-.387,1.389,count),
          flat=remote or small,width=.46,align=yaw+rng.uniform(-1.08,1.08,count))


def flower(m,rng,tag):
    pal = ['petal_'+q for q in FLOWERS[tag].split()]
    blades = ['leaf_'+q for q in ('294919','476822','639032','a2ab46')]
    if tag=='silver':
        blades = pal
    if tag.startswith('viola'):
        # Low, five-petal flowers. Five heads share a single leafy stool.
        loc = rng.normal(0.,.051,(96,3))
        loc[:,2] += .089
        spray(m,rng,loc,.081,blades,'broad',flat=True)
        for i in range(9):
            root = hub(.053+.069*rng.random(),i*2.39996,rng.uniform(.187,.235))
            m.tube('leaf_47582d',root*.328,root,.0016,.0013,n=3,caps=False)
            spray(m,rng,np.tile(root,(5,1)),.057,pal,'broad',roll=.138,el=rng.uniform(.05,.581,5),
                  width=.52,align=i+np.arange(5)*tau/5.)
            m.sphere('petal_efcc60',root+[0.,0.,.007],(.006,.006,.006),5,3)
        return
    a = rng.uniform(-pi,pi)
    pos = rng.normal(0.,.068,(150,3))
    pos[:,2] += .114
    spray(m,rng,pos,.111,blades,'broad',el=rng.uniform(-.55,1.42,len(pos)),flat=True)
    for i in range(9 if tag!='silver' else 3):
        root = hub(rng.uniform(.043,.181),a+i*2.4,rng.uniform(.193,.274))
        m.tube('twig',root*.265,root,.003,.002,n=3,caps=False)
        spiral = np.arange(13)*2.39996
        centre = np.broadcast_to(root,(13,3))
        spray(m,rng,centre,.055,pal,'broad',align=spiral,
              width=.58,roll=0.,el=np.linspace(-.168,1.,13),flat=tag=='silver')
        m.sphere('petal_f7af26',root+[0,0,.024],(.012,.012,.013),n=5,m=3)


def grass(m,rng,tag):
    if tag.startswith('lotus_'):
        from lotus import lotus
        return lotus(m,rng,tag)
    reed = tag.startswith('reed_')
    edge = tag.startswith('tufts')
    r = .29 if reed else (.49 if edge else .38)
    n = 112 if reed else (61 if edge else 177)
    colour = '506522 70842c a2a54d c9b55b' if reed else '455720 61772d 7a9736 a2a756'
    if tag=='grass_shade':
        colour = '2e431b 506124 687826 7a8731'
    pal = ['tuft_'+q for q in colour.split()]
    z0 = -.34 if reed else -.055
    length = (.957 if tag=='reed_sedge' else 1.74) if reed else (.096 if edge else .248)
    for i in range(n):
        az = i*2.399963
        dist = rng.uniform(.018,r)
        cp = hub(dist,az,z0)
        yaw = az+rng.uniform(-1.32,1.32)
        h = length*rng.uniform(.63,1.27)*(1.-.239*dist/r)
        lean = h*rng.uniform(.21,.871)
        width = rng.uniform(.009,.023) if not reed else rng.uniform(.019,.047)
        dx = hub(width,yaw+pi*.5)
        low = cp+hub(.086*lean,yaw,(h-z0)*.428)
        high = cp+hub(lean,yaw,.812*h-z0)
        k = rng.integers(4)
        if edge:
            m.poly(pal[k],[cp-dx,high,cp+dx])
        else:
            m.poly(pal[k],[cp-dx,cp+dx,low+dx*.72,low-dx*.72,high],[(0,1,2,3),(3,2,4)],True)
    if tag=='reed_plume':
        for i in range(12):
            tip = hub(.262,2.4*i,rng.uniform(1.24,1.89))
            m.tube('tuft_aba15e',tip*[.7,.7,0.]+[0.,0.,-.21],tip,.008,.005,n=4,caps=False)
            m.tube('tuft_7d5a2e',tip,tip+[.019,.017,.12],.014,.011,n=5)
            m.tube('tuft_b8a579',tip,tip+[.019,.017,.173],.008,.003,n=3)


def boulder(m,rng,i):
    axes = np.array([.67,.36,.44])*rng.uniform(.714,1.217,3)
    count = 11
    pts = []
    dx = rng.uniform(-.41,.26)
    for j,(z,r) in enumerate([(-.66,.741),(-.13,1.),(.35,.921),(.75,.729),(.946,.47)]):
        for k in range(count):
            a = tau*(k+j*.221)/count
            tilt = dx*sin(a)
            pts.append(axes*hub(r*rng.uniform(.817,1.211),a,z+rng.normal(0.,.079)+tilt))
    faces = [(j,k,k+count,j+count) for j in range(4*count) for k in [(j//count)*count+(j+1)%count]]
    faces += [range(count-1,-1,-1),range(count*4,count*5)]
    m.poly('rock' if i%3 else 'quay',pts,faces,i%2==0)


def catalogue():
    for kind in TREES:
        for k in ['high','mid','far']:
            count = (2 if kind in ('plane','camphor','willow','maidenhair','dawn') else 1)
            if kind in ('myrtle','maple','plum') and k=='far':
                continue
            if kind=='willow' and k=='far':
                continue
            for j in range(count):
                tag = f'tree_{kind}_{k}'+('2' if j else '')
                if kind=='maple' and k=='mid':
                    tag = 'maple_green'
                yield tag,kind,k
    for tag in [*HEDGES,*FLOWERS,'reed_sedge','reed_plume','lotus_green','lotus_bloom','lotus_bloom2','lotus_bud',
                'grass_shade','grass_sward','tufts_green',*[f'boulder_{i}' for i in range(7)]]:
        yield tag,tag,''


def generate(dst):
    n = 0
    for name,kind,lod in catalogue():
        seed = np.frombuffer(('XL'+name).encode(),dtype='uint8').tolist()
        rng = np.random.default_rng(seed)
        m = Mesh()
        if kind in TREES:
            if lod=='far':
                distant(m,rng,kind)
            else:
                tips = wood(m,rng,kind,lod=='high')
                crowns(m,rng,kind,tips,lod=='high')
        elif kind in HEDGES:
            hedge(m,rng,name)
        elif kind in FLOWERS:
            flower(m,rng,name)
        elif kind.startswith('boulder_'):
            boulder(m,rng,int(name[-1]))
        else:
            grass(m,rng,name)
        data = m.save(dst,name,'Nursery',prototype=True,note='Original procedural asset · '+kind+' '+lod)
        print(name,data['triangles'])
        n += data['triangles']
    print('total',n)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    generate(p.parse_args().output)

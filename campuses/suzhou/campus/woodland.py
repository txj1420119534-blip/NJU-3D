"""Profiled canopy and shaded woodland ground cover along Zhuangli trails."""
from math import sin,cos,pi
import random
import numpy as np
import shapely as sh
from plants import specimen,COLOURS


def canopy(m,c,close,fine):
    """Lift the branching point above the uphill edge of each walk."""
    from canopy import bough
    rng=random.Random(7183+c*53+int(close))
    if close:
        specimen(m,c,rng,fine)
        points=np.frombuffer(m.xyz,dtype='<f4').reshape(-1,3)
        points[:,:2]*=1.234
        z=points[:,2]
        z+=np.clip((z-.24)*.79,0.,1.46)
        return
    a,b,d=COLOURS[c]
    foliage=random.Random(63442+131*c)
    h=rng.uniform(7.41,8.76)
    root=(.09,.07,3.51)
    m.tube('bark',(0,0,-.46),root,.183,.121,6,False)
    m.tube('bark',root,(.18,-.114,h*.83),.122,.044,5,False)
    for i in range(11):
        r=i/11
        ang=i*2.4+rng.uniform(-.37,.41)
        width=(2.53-.68*r*r)*rng.uniform(.71,1.06)
        z=h*(.598+r*.393)+rng.uniform(-.43,.28)
        x,y=width*cos(ang),width*sin(ang)
        core=(.096,.061,3.28+r*1.74)
        joint=(x*.64,y*.64,(z+core[2])*.51)
        m.tube('bark',core,joint,.069,.028,4,False)
        m.tube('bark',joint,(x,y,z),.031,.008,4,False)
        color=(a,a,b) if r<.43 else (a,b,d)
        bough(m,joint,(x,y,z),ang,1.28,color,foliage,0)
    bough(m,root,(0.,0.,h*.917),1.37,1.19,(a,b,d),foliage,0)


def edge(s,t,net,park):
    lines={k:path for k,path,*_ in net.routes}
    walks=sh.union_all([lines[k] for k in ('n_lake','s_lake','crest','east_wood','west_wood','cross_hill','n_forest')])
    fine_paths=sh.union_all([lines[k] for k in ('n_lake','s_lake','crest')])
    extent=sh.union_all([lines[k] for k in ('east_wood','cross_hill')])
    samples={'close':0,'middle':0,'near':0}
    for key,m in list(park.kind.items()):
        if not key.startswith('leaf_grove_'):continue
        conf=int(key.split('_')[-1])
        F=np.array(m.transforms)
        pts=sh.points(F[:,:2])
        d=sh.distance(pts,walks)
        i0=sh.dwithin(pts,fine_paths,6.54)
        i1=d<7.46
        i2=(d<18.2)|sh.dwithin(pts,extent,34.2)
        for j in np.flatnonzero(i2):
            close=bool(i1[j])
            fine=bool(i0[j])
            name='near' if fine else 'close' if close else 'middle'
            q=park.proto(f'leaf_margin_{conf}_{name}','庄里山 | 林下乔木' if close else '庄里山 | 林缘树冠',
                         0 if close else 1,canopy,conf,close,fine)
            x,y,z,a,k=m.transforms[j]
            q.add(x,y,z,a,max(.963,k*.991))
            samples[name]+=1
        m.transforms[:]=[pose for j,pose in enumerate(m.transforms) if not i2[j]]
    s.meta['south_hill']['crown']=samples
    from knoll_frame import low_branches
    low_branches(s,t,net,park,lines)
    understorey(s,t,net,park,lines)
    verge(s,park)


def verge(s,park):
    """Keep low lateral shoots and ground cover inside the verges.

    Slope and height vary quickly here. Pick a yaw using nearby centre
    heights, then independently clip the mesh against the built walks
    in survey/branchcheck.py. No change to the site random stream.
    """
    from scipy.spatial import cKDTree
    from geometry import wing
    hill=s.meta['south_hill']
    def world(points):
        return np.asarray([[*wing(x,y),z] for x,y,z in points])
    a=world(hill['spine'])
    line=sh.LineString(a[:,:2])
    samples=np.vstack([a[:-1]+t*np.diff(a,axis=0) for t in np.arange(12)/12]+[a[-1]])
    tree=cKDTree(samples[:,:2])
    routes=[(line,1.06)]
    for key in ('s_lake','crest'):
        info=hill['rim'][key]
        routes.append((sh.LineString(world(info['centre'])[:,:2]),info['width']/2))
    turns=[]
    trimmed=0
    for key,m in park.kind.items():
        if not m.transforms:continue
        sedge=key.startswith(('shrub_sedge_','shrub_bracken_'))
        if not sedge and not (key.startswith('leaf_') and key.endswith('_l0')):continue
        v=np.frombuffer(m.xyz,dtype='<f4').reshape(-1,3)
        pos=np.asarray(m.transforms)
        radius=float(np.linalg.norm(v[:,:2],axis=1).max())
        if sedge:
            pts=sh.points(pos[:,:2])
            gap=np.min([sh.distance(path,pts)-w for path,w in routes],axis=0)
            for j in np.flatnonzero(gap<radius*pos[:,4]+.042):
                *p,k=m.transforms[j]
                assert gap[j]>.14
                m.transforms[j]=(*p,(gap[j]-.042)/radius)
                trimmed+=1
            continue
        for j in np.flatnonzero(tree.query(pos[:,:2])[0]<radius*pos[:,4]+1.20):
            x,y,z,angle,k=m.transforms[j]
            for d in (0.,.141,-.141,.277,-.277,.406,-.406,.702,-.702,1.12,-1.12,1.705,-1.705,2.06,-2.06,pi):
                u,w=cos(angle+d)*k,sin(angle+d)*k
                xy=v[:,:2]@np.array([[u,w],[-w,u]])+[x,y]
                dist,index=tree.query(xy)
                if np.any((dist<1.136)&(z+v[:,2]*k<samples[index,2]+2.36)):continue
                if d:
                    m.transforms[j]=(x,y,z,angle+d,k)
                    turns.append([key,int(j),d])
                break
            else:raise ValueError(('low roadside branches',key,j))
    hill['verge']=dict(yaw=turns,trimmed=trimmed)


def tuft(m,c):
    """Curving two-sided sedge blades. The root stays below the planting point."""
    rng=random.Random(11363+c)
    shade=[('box','grass_dark','gan'),('grass_dark','reed','flax'),('gan','flax','pale')][c]
    for i in range(51):
        turn=rng.uniform(0,2*pi)
        q=rng.uniform(.0,.269)
        x,y=q*cos(turn),q*sin(turn)
        t=turn+rng.uniform(-.94,.94)
        w=rng.uniform(.013,.04)
        u,v=cos(t),sin(t)
        h=rng.uniform(.24,.526)-.47*q
        L=q+rng.uniform(.119,.352)
        def at(r,k,z):
            return x+u*L*r-v*w*k,y+v*L*r+u*w*k,h*z
        m.poly(rng.choice(shade[:2]),[at(0,-.85,-.59),at(0,.85,-.59),
                                     at(.48,.684,.886),at(.48,-.684,.886)])
        m.poly(rng.choice(shade),[at(.48,-.684,.886),at(.48,.684,.886),at(1,0,rng.uniform(.53,1.326))])


def bracken(m,c):
    """Leaves in small opposed pairs along a spreading frond."""
    rng=random.Random(17621+c)
    for j in range(11):
        a=j*2.4+rng.uniform(-.41,.33)
        h=rng.uniform(.34,.73)
        l=rng.uniform(.429,.72)
        u,v=cos(a),sin(a)
        def at(t,k=0.,z=0.):
            return (l*t*u-k*v,l*t*v+k*u,h*(-.27+t*(3.98-3.127*t))+z)
        m.tube('box',at(0),at(.41),.009,.006,3,False)
        m.tube('gan',at(.41),at(.73),.006,.005,3,False)
        m.tube('gan',at(.73),at(1.),.005,.003,3,False)
        for i in range(6):
            q=i*.106+.269
            L=.123*(1-.56*q)
            for side in (-1,1):
                k=L*side
                m.poly(rng.choice(('box','gan','green') if c else ('gan','flax','linden')),
                       [at(q),at(q+.027,k*.7,.032),at(q+.124,k,rng.uniform(-.064,.041)),at(q+.096)])


def understorey(s,t,net,park,lines):
    roads=sh.union_all([p.buffer(w/2+.39,quad_segs=3) for k,p,w,*_ in net.routes])
    mask=sh.union_all([t.all_water,roads]).buffer(.286,quad_segs=3)
    sh.prepare(mask)
    rng=random.Random(7737)
    num={}
    for key in ('n_lake','s_lake','cross_hill'):
        way=lines[key]
        for sign in (-1,1):
            for a in np.arange(3.43,way.length-3.6,1.361 if key=='n_lake' else 3.852):
                if sin(a*.471+sign)+rng.uniform(-1,1)<-.35:continue
                x,y=way.interpolate(a).coords[0]
                X,Y=way.interpolate(a+.407).coords[0]
                u,v=np.subtract((X,Y),(x,y))
                u,v=np.array([u,v])/np.hypot(u,v)
                d=rng.uniform(2.281,4.894)+(1.71 if key=='cross_hill' else 0.)
                h=t.ground(x,y)
                if h<.41 and key!='n_lake':continue
                for j in range(5 if key=='n_lake' else 3):
                    U=rng.uniform(-1.18,1.18)
                    V=sign*(d+rng.uniform(-1.,1.08))
                    X=x+u*U-v*V
                    Y=y+v*U+u*V
                    if sh.contains_xy(mask,X,Y) or not sh.contains_xy(t.hill,X,Y):continue
                    z=t.ground(X,Y)
                    r=rng.random()
                    if r<.218 and d>2.94:
                        conf=rng.choice([0,1,1,3,4])
                        obj='bush'
                        q=park.put('shrub',X,Y,z-.041,rng.random()*6.28,k=rng.uniform(.58,1.3),
                                   conf=conf,mode='spec' if key=='n_lake' and j==0 else 1)
                        xyz=np.frombuffer(q.xyz,dtype='<f4').reshape(-1,3)
                        limit=roads.distance(sh.Point(X,Y))+.262
                        radius=float(np.linalg.norm(xyz[:,:2],axis=1).max())
                        *pose,scale=q.transforms[-1]
                        q.transforms[-1]=(*pose,min(scale,limit/radius))
                    else:
                        fern=r<.437
                        c=rng.randrange(2 if fern else 3)
                        obj='bracken' if fern else 'sedge'
                        p=park.proto(f'shrub_{obj}_{c}','林下 | 蕨丛' if fern else '林下 | 草丛',
                                     1,bracken if fern else tuft,c)
                        p.add(X,Y,z-.021,rng.random()*6.28,rng.uniform(.76,1.388))
                    num[obj]=num.get(obj,0)+1
    s.meta['south_hill']['understorey']=num

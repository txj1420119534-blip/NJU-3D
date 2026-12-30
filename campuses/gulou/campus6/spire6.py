"""Optional tree line for the 2017 W47 view. All observations are estimates.

Pixels refer to the 960 x 720 reference. The visible silhouette sometimes
belongs to more than one crown. Keep the surveyed lawn and the camera fixed.
Renewal shoots are independent geometry, including in the shadow pass.
"""
from math import pi,sin,cos
import numpy as np
from lawnfit6 import BASIS
from summerforms6 import Mesh,UP,unit
from summerneedles6 import basis


# Broad extents between the eaves and the front planting. Rows in image
# space. These are upper envelope constraints, not measured tree heights.
LIMIT=(486,494,500,501,478,433,420,462,459,501,466,473,453,438,412,
       468,478,462,423,369)
BACK={'0073':456,'0204':466,'0806':443,'0807':455,'0808':479,'1615':475,'1616':436}
# Newly modeled outer sprays. Root, centre of crown and apparent height
# are related by the fitted perspective camera. No photo texture is read.
LEADERS={12:(-3.56,-26.28,429,2.96),13:(1.53,-24.88,421,3.09),14:(7.92,-27.21,389,3.68)}


def fan(data,rng,idx):
    # A 70 cm lateral with staggered paired, drooping sprays. Each is
    # covered in overlapping folded leaflets. Local axis +Z points out.
    tips=[]
    name=f'spire_spray_{idx:02d}'
    g=Mesh(data,name)
    wood='4a4330/0'
    def axis(t):
        return np.array([.065*t*t,.016*sin(t*5.13),.643*t])
    ts=np.linspace(0.,1.,9)
    g.tube([axis(t) for t in ts],.00271+.00974*(1-ts),wood,6)
    for i in range(18):
        x=(i+rng.uniform(.04,.935))/18.
        a=i*2.39996323+rng.normal(0.,.17)
        d=np.array([cos(a),sin(a),0.])
        q=np.cross(d,UP)
        drift=rng.uniform(-.049,.047)
        root=axis(.064+.929*x)
        span=(.197+.174*(1-x)+rng.uniform(-.063,.065))
        vec=d*span+UP*rng.uniform(.174,.337)
        def line(t):return root+t*vec+q*(drift*sin(t*pi))+d*(.053*sin(t*pi))
        ts=np.linspace(0.,1.,5)
        g.tube([line(t) for t in ts],.00126+.00351*(1-ts),wood,4)
        for j in range(29):
            f=(j+rng.random())/29.
            s=(-1)**j
            p=line(f)
            tangent=unit(line(f+.015)-p)
            length=rng.uniform(.063,.137)*(.958-.365*f)
            b=.93*tangent+s*rng.uniform(.44,1.2)*q+rng.uniform(-.54,.198)*d
            reach=length*unit(b)
            side=unit(np.cross(reach,d+q*rng.uniform(-1.11,1.11)))*rng.uniform(.0102,.0229)
            mid=p+.51*reach+.006*d
            tips.append([p,mid-side,mid+d*.007,p+reach,mid+side])
    mats=[data.material(x+'/1') for x in
          ['203121','2d482b','39542b','42592d','4d6627','677031','7b822e']]
    n=len(tips)
    tri=np.arange(n)[:,None,None]*5+np.array([[0,1,2],[0,2,4],[1,3,2],[2,3,4]])[None]
    m=rng.choice(mats,n,p=[.168,.201,.185,.187,.128,.098,.033])
    g.add(np.array(tips),tri,np.repeat(m,4))
    return data.mesh(name,np.concatenate(g.p),np.concatenate(g.t),np.concatenate(g.m),True)


def renew(data,protos,rng,point,height,radius,key,spine):
    cone=key==14
    g=Mesh(data,f'spire_bole_{key}')
    bark='52432c/0'
    # Use the actual eleven centres of the bent trunk in crown6.habit.
    # Only extend the existing leader. Never add another trunk at the root.
    def axis(f):
        z=point[2]+height*f
        return np.array([np.interp(z,spine[:,2],spine[:,0]),
                         np.interp(z,spine[:,2],spine[:,1]),z])
    begin=(spine[-2,2]-point[2])/height
    if begin<1:
        span=np.linspace(begin,1.,8)
        g.tube([axis(t) for t in span],np.linspace(.032,.007,len(span)),bark,8)
    blockers=[np.array([x,y,-1.865]) for x,y in [(-3.59,-27.72),(2.98,-27.63)]]
    def near_lamp(x):
        return any(-.3<x[2]-p[2]<4.82 and np.linalg.norm((x-p)[:2])<1.27 for p in blockers)
    shoots=0
    def place(where,direction,size):
        nonlocal shoots
        dims=np.array([size*rng.uniform(.77,1.23),size*rng.uniform(.86,1.33),size])
        data.place(f'spire_{key:02d}_{shoots:04d}',int(rng.choice(protos)),
                   basis(direction,rng.uniform(-pi,pi))*dims,where)
        shoots+=1
    count=143 if cone else 108
    for k in range(count):
        u=(k+rng.uniform(0.,.928))/count
        a=k*2.39996+.148*rng.normal()
        d=np.array([cos(a),sin(a),0.])
        other=np.cross(d,UP)
        if cone:
            f=.139+.806*u
            spread=radius*(.54+.46*sin(pi*u**.58))*(1-u)**.383
            lift=.454+.36*u
        else:
            f=.384+.481*u
            spread=radius*(.646+.354*sin(pi*u*.94))*(1-.216*u)
            lift=.064+.843*u
        r=(spread-.23)*(.913+.117*sin(a*4.0+u*8.)+rng.uniform(-.143,.106))
        lift+=rng.uniform(-.423,.446)
        slope=rng.uniform(.071,.388)
        lean=rng.uniform(-.294,.273)
        start=axis(f)
        def line(t):return start+(d*r+UP*lift)*t+(other*lean-UP*slope)*sin(pi*t)
        ts=np.linspace(0,1,7)
        if any(near_lamp(line(t)) for t in ts):continue
        g.tube([line(t) for t in ts],.009+.056*(1-ts)*(1.-u*.69),bark,6)
        for l in range(5):
            t=.386+.122*l
            b=line(t)
            rise=rng.uniform(-.57,.31) if not cone else rng.uniform(-.22,.623)
            twist=(-1)**l*rng.uniform(.203,.62)
            end=b+other*twist+rise*UP+.54*d
            stem=np.array([b,(b+end)*.5-.135*UP,end])
            if any(near_lamp(p) for p in stem):continue
            g.tube(stem,[.0137,.0087,.0041],bark,5)
            aim=unit(other*twist*1.8+d*.443+(rise-.257+u*.179)*UP)
            place(end,aim,rng.uniform(.72,1.21) if not cone else rng.uniform(.66,1.194)*(1.-.257*u))
            if l in (2,4):place(stem[1],aim*.52+UP*.534,rng.uniform(.594,1.013))
    place(axis(.991),UP,.831)
    g.finish()
    return shoots


def align(data,scene,grade,camera):
    rng=np.random.default_rng(72179)
    targets={f'gulou_court_tree_{i:02d}_06':v for i,v in enumerate(LIMIT)}
    targets.update({'gulou_veg_tree_'+k:v for k,v in BACK.items()})
    changes={item['name']:item for item in data.mods}
    anchors={}
    records=[]
    for i,(name,_,k) in enumerate(scene.objects):
        if name not in targets:continue
        if not scene.parts[k]['wind']:raise ValueError(('Tree required',name))
        before=scene.instances[i].astype(float)
        item=changes.get(name)
        if item is None:
            item=dict(id=i,name=name,mesh=scene.parts[k]['name'],before=before.tolist())
            data.mods.append(item)
        tr=before.copy()
        goal=targets.pop(name)
        ident=int(name.split('_')[-2]) if name.startswith('gulou_court_') else -1
        if ident in LEADERS:
            x,y,top,r=LEADERS[ident]
            origin=np.array([x,y,grade.point(x,y)-.075])
            for a in np.arange(40)*(pi/20):
                _,slot=grade.point(x+.56*cos(a),y+.56*sin(a),True)
                if scene.palette[slot]['label']!='gulou_mat_site_lawn_01':
                    raise ValueError(('Root collar outside grass',name))
            tr[:,3]=BASIS.T@origin
            # Invert elevation at the fixed trunk, allowing 72 cm for the
            # uppermost shoot. The exact leaf envelope is checked in render.
            v=(359.5-top)/camera.f
            plane=camera.up-v*camera.fwd
            tall=(camera.pos-origin)@plane/plane[2]-.72
            if not 8.4<tall<14.:raise ValueError(('Leader',ident,tall))
            anchors[ident]=(origin,tall,r)
        origin=BASIS@tr[:,3]
        # Solve the angular constraint on all vertices. For points above
        # the optical centre ray the half-space condition is linear in size.
        shape=scene.geo[k][0]@tr[:,:3].T@BASIS.T
        rel=origin-camera.pos
        plane=camera.up-camera.fwd*((359.5-goal)/camera.f)
        size=min(1.07,-float(rel@plane)/float(np.max(shape@plane)))
        if not .36<size<1.24:raise ValueError(('Crown size',name,size))
        def upper(s):
            eye=rel[None,:]+shape*s
            return round(359.5-camera.f*float(np.max((eye@camera.up)/(eye@camera.fwd))),3)
        records.append([name,upper(1.),goal,upper(size)])
        tr[:,:3]*=size
        item['growth']=size
        item['matrix']=tr.tolist()
        if ident in LEADERS:
            centres=scene.geo[k][0][:11*17].reshape(11,17,3).astype(float).mean(1)
            if not np.allclose(centres[:,2],[-.23,.26,1.2,2.14,3.45,4.93,6.33,7.79,9.05,10.23,10.89],
                               atol=1.e-4):raise ValueError(('Unknown stem',name))
            anchors[ident]+=((centres@tr[:,:3].T+tr[:,3])@BASIS.T,)
    if targets or len(anchors)!=3:raise ValueError(('Missing trees',targets))
    forms=[fan(data,rng,i) for i in range(7)]
    names={}
    for i,(p,h,r,spine) in anchors.items():
        cnt=renew(data,forms,rng,p,h,r,i,spine)
        names[i]=dict(root=p.tolist(),height=h,shoots=cnt,upper=LEADERS[i][2])
    return dict(crowns=records,additions=names,
                note='W47 image coordinates, 960 x 720. Unmeasured trees. Rooted in the original court.')


def trails(data,scene):
    """Model a summer flush from the existing balcony and wall vines.

    The three front window groups lie at 11.83–14.62, 17.44–20.20
    and 21.15–24.48 metres. Keep the middle light of the balcony open.
    All of this layer can be detached without trimming the original ivy.
    """
    from resection6 import geometry
    rng=np.random.default_rng(98112)
    U=rng.uniform
    depths=[-12.21,-12.64,-12.32]
    leaf=np.array([[0,0],[-.21,-.078],[-.38,.016],[-.421,.168],[-.53,.307],
                   [-.646,.624],[-.424,.577],[-.257,.488],[-.219,.742],
                   [-.091,.899],[0,1.031],[.108,.871],[.196,.736],[.237,.49],
                   [.439,.609],[.637,.656],[.506,.302],[.428,.172],[.353,.021],
                   [.194,-.071]])
    # Shallow, downward arching veins meeting in the centre of the lamina.
    outline=np.column_stack([leaf,.148*abs(leaf[:,0])-.13*leaf[:,1]**2])
    ring=np.arange(len(outline))
    faces=np.stack([ring,(ring+1)%len(outline),0*ring+len(outline)],axis=1)
    outline=np.vstack([outline,[0,.324,-.076]])
    palette=[data.material(tag+'/1') for tag in
             ('91a535','515f21','607729','829832','9ea232','6e8d2a','476224','466d1d')]
    total=0
    stems=[]
    # Heights and approximate lengths are guesses from W47. Attach to the
    # original stems in world coordinates instead of a facade rectangle.
    for level,(z,span,w,count) in enumerate([(14.84,2.28,1.09,19),(20.43,2.64,1.23,22),
                                             (24.22,3.11,2.84,36)]):
        source='Garden_Ivy_'+('Balcony' if level==2 else 'Tower')+'_Stems'
        roots=geometry(scene,source)[0]@BASIS.T
        roots=roots[(abs(roots[:,2]-z)<.59)&(abs(roots[:,0])<w+.46)]
        if not len(roots):raise ValueError(source)
        g=Mesh(data,'spire_ivy_%d'%(level+1))
        for j in range(count):
            x=(2*(j+U(.08,.92))/count-1)*w
            side=1 if x>0 else -1
            if level==2 and abs(x)<.59:x=side*(.57+U(.08,.17))
            loc=np.array([x,-11.933,z+U(-.128,.18)])
            root=roots[np.argmin(((roots-loc)**2).sum(1))]
            length=span*U(.78,1.17)
            if level==2 and abs(x)<.92:length*=U(.23,.83)
            if level<2 and abs(x)<.281:length*=U(.38,.83)
            bend=U(-.254,.252)
            phase=U(0,2*pi)
            target=depths[level]+U(-.137,.071)
            def path(u):
                pull=1-(max(0.,1.-u*8))**2
                lateral=bend*u+.107*sin(5.6*u+phase)+.047*cos(11*u)
                if level==2 and abs(x)<1.12:
                    lateral=side*max(.535-abs(x),side*lateral)
                return np.array([root[0]*(1-pull)+(x+lateral)*pull,
                                 root[1]*(1-pull)+pull*(target+.059*cos(12*u+phase)),
                                 root[2]-length*u])
            ts=np.linspace(0,1,int(length*12)+7)
            line=np.array([path(t) for t in ts])
            g.tube(line,.0021+.0034*(1-ts),'514726/0',5)
            leaves=int(21*length)
            for k in range(leaves):
                t=.11+.88*(k+U(.06,.928))/leaves
                current=t*(len(line)-1)
                pt=int(current)
                stem=line[pt]+(line[pt+1]-line[pt])*(current-pt)
                sign=1 if k%2==0 else -1
                ang=sign*U(.084,1.12)
                spread=U(.105,.206)*(1.-.21*t)
                across=unit(np.array([cos(ang),U(-.48,.51),sin(ang)]))
                out=unit(np.cross(across,np.array([sin(ang),U(-.575,.29),-cos(ang)])))
                down=np.cross(out,across)
                end=stem+across*(sign*U(.022,.145))-out*U(.047,.128)+down*U(-.117,.066)
                g.tube([stem,(stem+end)*.5+.018*UP,end],[.0032,.0026,.0019],'5f6631/0',4)
                v=end+spread*(outline@np.array([across*U(.76,1.21),down,out*U(.7,1.63)]))
                g.add(v,faces,[palette[rng.integers(0,len(palette))]]*len(faces))
                total+=1
            stems.append(dict(attachment=source,xyz_m=root.tolist(),tip_m=line[-1].tolist(),
                              leaves=leaves))
        g.finish()
    return dict(stems=stems,leaf_count=total,source='W47 estimated summer coverage, fictional growth')

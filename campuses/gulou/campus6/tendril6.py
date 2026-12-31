"""Close-focus Boston ivy. Tubes, smaller tendrils and folded leaves."""
from math import pi,sin,cos
from mathutils import Vector, Euler
import numpy as np
import bpy
from inscribe6 import xyz,REF,lattice,fast_mesh


def hermite(points,samples):
    c=np.asarray(points,dtype='f')
    base=np.vstack((2*c[0]-c[1],c,2*c[-1]-c[-2]))
    result=[]
    t=np.linspace(0.,1.,samples,endpoint=False)[:,None]
    for p,a,b,q in zip(base,base[1:],base[2:],base[3:]):
        result.append(a+.5*t*(b-p+t*(2*p-5*a+4*b-q+t*(-p+3*a-3*b+q))))
    return np.vstack(result+[c[-1:]])


def trunk(name,points,n=84,sub=26,seed=101):
    # Parallel transport prevents texture flips through curved segments.
    path=hermite([(*xyz(x,y,-d),w) for x,y,d,w in points],sub)
    axis=np.gradient(path[:,:3],axis=0)
    axis/=np.linalg.norm(axis,axis=1,keepdims=True)
    start=np.array([.02,-1.,.02])
    radial=[]
    for line in axis:
        start=start-line*(line@start)
        start/=np.linalg.norm(start)
        radial.append(start)
    radial=np.array(radial)
    perp=np.cross(axis,radial)
    dist=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path[:,:3],axis=0),axis=1))][:,None]
    a=2.*pi*np.arange(n)[None,:]/n
    rng=np.random.default_rng(seed)
    rough=1.+.044*np.sin(a*3.0+dist*11.)+.069*np.cos(a*5.-dist*5.)
    for i in [8,12,19,26,33,37]:
        amp=rng.uniform(.016,.043)
        rough+=amp*np.sin(i*a+dist*rng.uniform(1.,11.)+rng.uniform(0.,pi)+np.sin(dist*17.+a))
    # Longitudinal splits with a scalloped lip, interrupted by knots.
    phase=28.*a+np.sin(3.*a+dist*7.2)*1.17+.49*np.cos(9.1*dist+a*6.)
    recess=np.maximum(.0,np.cos(phase))**3
    rough-=.084*recess
    rough+=.029*rng.normal(size=rough.shape)
    r=path[:,3:]*rough
    v=path[:,None,:3]+(np.cos(a)*r)[:,:,None]*radial[:,None,:]+(np.sin(a)*r)[:,:,None]*perp[:,None,:]
    # U is arc length at mean thickness, V is arc length along the stem.
    grid=np.arange(r.size,dtype='i').reshape((-1,n))
    quads=np.stack([grid[:-1],np.roll(grid[:-1],-1,axis=1),
                    np.roll(grid[1:],-1,axis=1),grid[1:]],axis=-1)
    points=np.vstack((v.reshape((-1,3)),path[[0,-1],:3]))
    start,end=grid[[0,-1]]
    caps=np.vstack((np.column_stack((np.roll(start,-1),start,np.full_like(start,len(points)-2))),
                    np.column_stack((end,np.roll(end,-1),np.full_like(end,len(points)-1)))))
    mesh=fast_mesh(name,points,quads,caps)
    uc=np.linspace(0.,2.*pi*np.mean(path[:,3]),n+1)[None,:]
    uv=np.stack(np.broadcast_arrays(uc,dist),axis=-1)
    q=mesh.uv_layers.new(name='Bark arc').data
    param=np.stack((uv[:-1,:-1],uv[:-1,1:],uv[1:,1:],uv[1:,:-1]),axis=-2)
    coords=param.reshape((-1,2))
    disk=[]
    for k in (0,-1):
        edge=uv[k]
        centre=np.tile((.5*uc[0,-1],dist[k,0]),(n,1))
        disk.append(np.stack((edge[1:],edge[:-1],centre) if k==0 else
                             (edge[:-1],edge[1:],centre),axis=1).reshape((-1,2)))
    q.foreach_set('uv',np.ascontiguousarray(np.vstack([coords,*disk]),dtype='f').ravel())
    if len(mesh.vertices)-len(mesh.edges)+len(mesh.polygons)!=2:raise ValueError('Open vine '+name)
    mesh.update()
    return mesh


def shoot(name,points,w=.0027,thin=.0007):
    c=bpy.data.curves.new(name,'CURVE')
    c.dimensions='3D'
    c.resolution_u=8
    c.bevel_depth=w
    c.bevel_resolution=2
    c.use_fill_caps=True
    for branch in points:
        b=c.splines.new('BEZIER')
        b.bezier_points.add(len(branch)-1)
        for k,(p,v) in enumerate(zip(b.bezier_points,branch)):
            p.co=v
            p.handle_left_type='AUTO'
            p.handle_right_type='AUTO'
            p.radius=1.-(1.-thin/w)*k/(len(branch)-1)
    return c


def leaf(name,tip,span,tilt,seed):
    c=np.array(tip)
    m=np.array(Euler(tilt,'XYZ').to_matrix()).T
    rad=(np.arange(45)+.11)[:,None]/44.11
    t=np.linspace(-2.39,2.39,195)[None,:]
    phi=np.abs(t)
    # Two weak basal lobes and three strong points. A varying margin,
    # rolled-back tips, uneven pleats and luminescent vein ridges.
    a=np.interp(phi,[0,.19,.55,.837,1.04,1.21,1.36,1.51,1.672,1.97,2.22,2.39],
         [1.,.858,.682,.601,.739,.589,.532,.408,.455,.321,.169,.035])
    scallop=.0114*np.arcsin(np.sin(t*84.7+seed))+np.sin(t*17.+seed)*.0081
    b=(a+scallop*rad)*rad
    x=b*np.sin(t)*.824*(1.+.032*np.sin(t*5.+seed))
    z=-b*np.cos(t)
    crinkle=.009*np.sin(t*7.+2.541*rad+.5*seed)*rad+.019*np.sin(4.*t-3.7*rad+.7)
    depth=.012*b+.087*b**2-.082*np.abs(x)+crinkle*rad+.00525*np.sin(t*19.-rad*2.2)*rad**2
    depth+=.051*rad**5*np.sin(4.*t+.21*seed)
    depth+=.039*np.cos(6.*rad+t+.5)*b+(.0235*np.sin(26.7*z+5.1*x+seed))*x
    value=0.
    veins=[]
    for k,angle in enumerate((-1.68,-1.045,0.,1.045,1.68)):
        target=angle+.037*np.sin(rad*3.+seed*.11+k)*rad
        u=t-target
        major=np.exp(-((u*(.09+b)*117.)**2))*(1.-.62*rad)
        # Secondary veins angle towards the tip. The raised tissue
        # runs continuously across the two sides of a leaf.
        dist=np.abs(u)*(.02+b)
        secphase=rad-.72*dist+.046*np.cos(9.*dist+rad*4.7)
        minor=np.exp(-((secphase*7.9-np.round(secphase*7.9))/.084)**2)
        net=major+.44*minor*np.exp(-np.abs(u)*4.6)*(rad>.192)
        value=np.maximum(value,net)
        depth+=.0037*np.sin(10.3*u)*np.exp(-np.abs(u)*6.)-.00335*net
        veins.append(np.argmin(abs(u),axis=1))
    vs=np.stack([x,depth,z],axis=-1)*span@m+c
    mesh=fast_mesh(name,vs,lattice(t.size,rad.size))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
    attr=mesh.attributes.new('rachis','FLOAT','POINT')
    attr.data.foreach_set('value',np.ascontiguousarray(value,dtype='f').ravel())
    mesh.update()
    paths=[]
    for kk,ids in enumerate(veins):
        strand=[Vector(c)]
        for rr in [3,5,9,12,15,18,21,24,27,30,34,37,40,43]:
            q=Vector(vs[rr,ids[rr]])-Vector(m[1])*.000193
            strand.append(q)
        paths.append(strand)
    return mesh,shoot(name+' | petiole',paths,.000771*span/.167,.000088)


def garden(add,bark,lines,vein,leaves):
    def limb(name,points,n=118,m=49,k=101):
        return add(name,trunk('Ivy | '+name,points,n,m,k),bark)
    limb('Old vine',[
        (90,860,.149,.039),(112,597,.138,.041),(128,409,.109,.049),
        (142,292,.118,.043),(135,197,.123,.041),(155,63,.098,.052),(177,-122,.084,.048)])
    limb('Root',[(14,864,.18,.037),(11,558,.142,.033),(66,304,.126,.036),
                 (142,179,.118,.031)],104,44,706)
    limb('Cordon',[(131,165,.111,.038),(225,83,.127,.043),(340,36,.113,.039),
                    (520,26,.09,.036),(693,41,.076,.033),(881,59,.081,.031),
                    (1097,84,.09,.03),(1447,68,.105,.028)],119,56,912)
    details=[
        [(560,16,.113),(508,63,.128),(415,119,.117),(384,115,.107)],
        [(438,25,.110),(500,72,.132),(580,89,.185),(628,95,.197)],
        [(631,38,.087),(670,59,.135),(777,110,.159),(806,132,.169)],
        [(677,41,.09),(715,137,.211),(759,253,.148),(747,359,.128),(757,484,.131)],
        [(704,43,.091),(711,101,.142),(744,171,.168),(790,213,.131)],
        [(715,137,.211),(771,202,.143),(762,334,.123),(758,371,.133)],
        [(928,63,.099),(922,149,.163),(902,250,.143),(889,282,.142)],
        [(747,359,.128),(745,412,.124),(773,479,.109)],
        [(84,755,.159),(133,650,.217),(150,609,.207),(167,547,.153)],
        [(500,72,.132),(536,114,.129),(570,157,.12),(562,179,.129),(564,204,.138)],
        [(998,72,.093),(986,83,.124),(1009,164,.147),(1001,212,.114)],
        [(580,89,.185),(594,94,.201),(614,103,.202)],
        [(711,101,.142),(715,88,.143),(727,84,.141)],
        [(133,650,.217),(123,668,.203),(122,674,.205)]]
    add('Tendrils',shoot('Ivy | Shoots',[[xyz(u,v,-d) for u,v,d in branch] for branch in details],
                          .00246,.00047),lines)
    roots={tuple(pos) for branch in details for pos in branch}
    for i,(u,v,dist,length,rot,col) in enumerate([
        (889,282,.142,.184,(-.162,.188,.184),0),(902,250,.143,.067,(.372,-.39,.2),2),
        (806,132,.169,.148,(-.236,.36,-.261),1),(744,171,.168,.062,(.45,-.211,.891),0),
        (628,95,.197,.081,(-.28,-.494,.542),2),(614,103,.202,.054,(.404,.15,-.293),1),
        (727,84,.141,.099,(.239,.27,1.298),2),(150,609,.207,.068,(.35,.42,-.453),2),
        (133,650,.217,.091,(-.463,.661,.049),0),(122,674,.205,.097,(.13,-.196,.661),0)]):
        title='Boston ivy %02d'%(i+1)
        if (u,v,dist) not in roots:raise ValueError('Detached petiole '+title)
        vtx,b=leaf(title,xyz(u,v,-dist),length,rot,i+14)
        add(title,vtx,leaves[col])
        add(title+' · ribs',b,vein)

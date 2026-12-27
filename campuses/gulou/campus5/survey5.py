"""Northern terrace. Apply once to a loaded 04 campus. See notes/survey-05.md."""
from math import cos, sin
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'campus'),str(HERE.parent/'study')]
from fabric import Parts
from model import uv0

ANGLE = .15872
C,S = cos(ANGLE),sin(ANGLE)
LOCAL = np.array([[C,-S,0],[S,C,0],[0,0,1]])
WEST,EAST = -3.30,.50
FOOT,HEAD = -23.8,-21.
N,RISE = 8,.177
TOP = -.224
BASE = TOP-N*RISE
RUN = (HEAD-FOOT)/N
CHECK_XY = (2.596,-24.118)
DOWN = (0,0,-1)


def xy(u,v):
    return u*C-v*S,u*S+v*C


def refine(data):
    """Split shared edges only once. Keep all original indices and surface classes."""
    points = np.asarray(data['vertices']) @ LOCAL
    vertices = points.tolist()
    tri = np.array(data['faces'])
    bounds = points[tri,:2]
    local = (bounds.min(1) < [36,-11]).all(1) & (bounds.max(1) > [-36,-58]).all(1)
    faces,near = [],[]
    for active,f,m in zip(local,data['faces'],data['index'],strict=True):
        (near if active else faces).append((f,m))

    def cut(axis,value,lo,hi):
        cache,updated = {},[]
        for f,m in near:
            pieces = [f]
            for a,b in zip(f,[*f[1:],f[0]]):
                i,j = sorted((a,b))
                u,v = vertices[i],vertices[j]
                if (u[axis]-value)*(v[axis]-value)>=0:
                    continue
                k = cache.get((i,j))
                if k is None:
                    t = (value-u[axis])/(v[axis]-u[axis])
                    q = [p+(r-p)*t for p,r in zip(u,v)]
                    if not lo<q[1-axis]<hi:
                        continue
                    if min(abs(u[axis]-value),abs(v[axis]-value))<.00015:
                        continue
                    q[axis] = value
                    k = cache[i,j] = len(vertices)
                    vertices.append(q)
                for r,h in enumerate(pieces):
                    if i in h and j in h:
                        other = next(x for x in h if x not in (i,j))
                        pieces[r] = [a,k,other]
                        pieces.append([k,b,other])
                        break
            updated.extend((part,m) for part in pieces)
        near[:] = updated

    for u in (-25.,-18.,-11.,-5.,WEST-.22,WEST,EAST,EAST+.22,5.,11.,18.,25.):
        cut(0,u,-53.,-15.)
    for v in (-19.,HEAD,-22.06,-22.34,FOOT,-26.,-33.,-40.,-47.):
        cut(1,v,-30.,30.)
    faces.extend(near)
    data['faces'] = [p for p,m in faces]
    data['index'] = [m for p,m in faces]
    return np.array(vertices),len(points)


def relax(q,faces):
    # Thin triangles along old path seams may amplify a smooth correction.
    # Constrain linear height gradients on the exposed lawn, leaving the
    # subgrade of the steps and the buttressed bank untouched.
    xx = q[faces]
    patch = ((abs(xx[:,:,0])<25).all(axis=1) &
             (xx[:,:,1].min(axis=1)>-48) & (xx[:,:,1].max(axis=1)<-23.81))
    region = faces[patch]
    a,b,c = q[region].transpose(1,0,2)
    det = (b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b[:,1]-a[:,1])
    dx = np.column_stack((b[:,1]-c[:,1],c[:,1]-a[:,1],a[:,1]-b[:,1]))/det[:,None]
    dy = np.column_stack((c[:,0]-b[:,0],a[:,0]-c[:,0],b[:,0]-a[:,0]))/det[:,None]
    free = q[:,1]>-46.999
    h = q[:,2]
    for _ in range(18):
        vx,vy = (dx*h[region]).sum(1),(dy*h[region]).sum(1)
        steep = np.flatnonzero(np.hypot(vx,vy)>.21)
        if not len(steep):
            break
        for i in steep:
            v = region[i]
            g = dx[i]*vx[i]+dy[i]*vy[i]
            mag = np.hypot(vx[i],vy[i])
            g *= free[v]
            h[v] -= (mag*(mag-.18)/max(float(g@g),1.e-10))*g


def reshape(data):
    q,original = refine(data)
    u,v,z = q.T
    def ease(t):
        a = np.clip(t,0,1)
        return a*a*(3-2*a)
    # Leave the facade apron and the two side buildings fixed.
    lateral = ease((25-abs(u))/16)
    weight = lateral * ease((v+47)/9) * np.clip((-v-19)/2,0,1)
    low = np.interp(v,[-47,-40,-33,-26,FOOT],[-2.16,-2.05,-1.97,-1.82,BASE])
    # A buried foundation under the stair, a steeper bank behind the wall.
    stair = np.clip((v-FOOT)/(HEAD-FOOT),0,1)
    bank = np.clip((v+22.34)/.28,0,1)
    side = np.clip(np.maximum(WEST-u,u-EAST)/.22,0,1)
    target = low+(TOP-low)*(stair*(1-side)+bank*side)
    z += weight*(target-z)
    relax(q,np.asarray(data['faces']))
    xyz = q @ LOCAL.T
    xyz[:original,:2] = np.asarray(data['vertices'])[:,:2]
    data['vertices'] = xyz.tolist()
    f = np.asarray(data['faces'])
    a,b,c = xyz[f].transpose(1,0,2)
    normals = np.cross(b-a,c-a)
    if np.min(normals[:,2])<=0:
        raise ValueError('Reversed or collapsed terrain triangle')
    edges,mult = np.unique(np.sort(f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),
                           axis=0,return_counts=True)
    rim = np.sort(np.array(data['rim']),axis=1)
    if (mult.max()>2 or not np.array_equal(edges[mult==1],np.unique(rim,axis=0))):
        raise ValueError('New terrain crack or boundary change')
    diff = xyz[edges[:,1]]-xyz[edges[:,0]]
    length = np.linalg.norm(diff[:,:2],axis=1)
    valid = length>1
    slope = abs(diff[valid,2])/length[valid]
    return dict(vertices=len(xyz),triangles=len(f),fixed_rim_edges=len(rim),
                area_m2=round(float(normals[:,2].sum()/2),2),
                p95_edge_grade=round(float(np.percentile(slope,95)),5),
                max_edge_grade=round(float(slope.max()),5))


def bvh(data):
    return BVHTree.FromPolygons(data['vertices'],data['faces'],all_triangles=True)


def level(tree,x,y):
    hit = tree.ray_cast((float(x),float(y),50),DOWN)[0]
    if hit is None:
        raise ValueError(('Missing terrace terrain',x,y))
    return hit.z


def follow(scene,raw,old,new):
    """Move stems as rigid instances. Deform joined ground cover and all wind keys."""
    def delta(x,y):
        return level(new,x,y)-level(old,x,y)
    moved = {}
    for ob in scene.objects:
        if ob.name.startswith(('gulou_veg_hedge_','gulou_veg_tree_','gulou_veg_canopy_',
                               'gulou_veg_frontborder_')):
            x,y,_=ob.location
            if abs(x*C+y*S)>27 or not -51<-x*S+y*C<-17:
                continue
            dz=delta(x,y)
            if abs(dz)>.00001:
                ob.location.z += dz
                moved[ob.name]=round(dz,5)

    tally = {}
    for name in ('gulou_veg_verges_03','gulou_veg_grove4_turf','gulou_veg_grove4_fallen','gulou_lamps_02'):
        mesh=scene.objects[name].data
        xyz=np.empty((len(mesh.vertices),3),dtype=np.float32)
        mesh.vertices.foreach_get('co',xyz.ravel())
        dz=np.zeros(len(xyz),dtype=np.float32)
        if name=='gulou_lamps_02':
            if len(xyz)!=44*len(raw['lamps']):
                raise ValueError('Unexpected lamp assembly')
            for j,(x,y) in enumerate(raw['lamps']):
                if abs(x*C+y*S)<27 and -51<-x*S+y*C<-17:
                    dz[j*44:(j+1)*44] = delta(x,y)
        else:
            u,v,_ = (xyz@LOCAL).T
            mask = (abs(u)<27)&(v>-51)&(v<-17)
            indices=np.flatnonzero(mask)
            dz[indices] = np.fromiter((delta(x,y) for x,y in xyz[indices,:2]),np.float32)
            if name!='gulou_veg_grove4_fallen':
                # Lower entire blades under the new flared approach.
                size = 5 if name.endswith('turf') else 3
                t = (FOOT-v)/3.6
                bed = ((t>=0)&(t<1)&(abs(u-(WEST+EAST)/2+.78*t)<(EAST-WEST)/2-.8*t))
                bed |= ((v>=FOOT)&(v<=HEAD)&(u>WEST-.24)&(u<EAST+.24))
                dz[np.repeat(bed.reshape(-1,size).any(1),size)] -= .21
        xyz[:,2] += dz
        mesh.vertices.foreach_set('co',xyz.ravel())
        if mesh.shape_keys:
            for key in mesh.shape_keys.key_blocks:
                key.data.foreach_get('co',xyz.ravel())
                xyz[:,2] += dz
                key.data.foreach_set('co',xyz.ravel())
        mesh.update()
        tally[name] = int(np.count_nonzero(abs(dz)>.00001))
    return dict(instances=moved,adjusted_vertices=tally)


def stone(key,tone):
    mat=bpy.data.materials.new('gulou_mat_terrace_'+key+'_05')
    mat.use_nodes=True
    mat.diffuse_color=(*tone,1)
    tree=mat.node_tree
    make,wire=tree.nodes.new,tree.links.new
    shader=tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value=.62
    coord=make('ShaderNodeTexCoord')
    coord.location=(-980,100)
    grain=make('ShaderNodeTexNoise')
    grain.location=(-735,-240)
    dust=make('ShaderNodeTexNoise')
    dust.location=(-735,150)
    for tex,scale in ((grain,157),(dust,2.7)):
        wire(coord.outputs['Object'],tex.inputs['Vector'])
        tex.inputs['Scale'].default_value=scale
        tex.inputs['Detail'].default_value=5
        tex.inputs['Roughness'].default_value=.67
    ramp=make('ShaderNodeValToRGB')
    ramp.location=(-435,190)
    for stop,t,amp in zip(ramp.color_ramp.elements,(.19,.83),(.41,1.43)):
        stop.position=t
        stop.color=(*[x*amp for x in tone],1)
    wire(dust.outputs['Fac'],ramp.inputs[0])
    wire(ramp.outputs['Color'],shader.inputs['Base Color'])
    bump=make('ShaderNodeBump')
    bump.location=(-427,-209)
    bump.inputs['Strength'].default_value=.42
    bump.inputs['Distance'].default_value=.0026
    wire(grain.outputs['Fac'],bump.inputs['Height'])
    wire(bump.outputs['Normal'],shader.inputs['Normal'])
    return mat


def build(scene,new):
    """Solid treads, paired cheek stones, coursed masonry and a flush approach."""
    palette={key:stone(key,tone) for key,tone in (
        ('stone',(.164,.156,.132)), ('trim',(.19,.18,.163)),
        ('band',(.089,.088,.082)), ('cap',(.22,.201,.168)),
        ('slate',(.069,.066,.060)), ('masonry',(.138,.129,.109)),
        ('weather',(.115,.118,.105)))}
    palette['walk']=bpy.data.materials['gulou_mat_site_walk_01']
    steps=Parts()
    mid=(WEST+EAST)/2
    width=EAST-WEST
    for i in range(N):
        front=FOOT+i*RUN
        z=BASE+(i+1)*RISE
        steps.box('band',mid,front+RUN/2,z-.124,width,RUN,.149)
        for j in range(5):
            x = WEST+(j+.5)*width/5
            mat = 'trim' if (j+3*i)%7==0 else 'stone'
            steps.box(mat,x,front+RUN/2-.006,z-.025,width/5-.002,RUN+.011,.050)
        steps.box('slate',mid,front+.036,z+.0006,width-.12,.009,.0013)
        # Narrow side stones stepping up with the flight.
        for u in (WEST-.115,EAST+.115):
            steps.box('cap',u,front+RUN/2,z-.06,.23,RUN,.248)
    # Smoothly match the broader foot to the previous walk centreline.
    for j in range(9):
        def strip(t):
            u=mid-.78*t
            w=width/2-.8*t
            v=FOOT-3.6*t
            return [(a,v,level(new,*xy(a,v))+.009) for a in (u-w,u+w)]
        a,b=strip(j/9)
        c,d=strip((j+1)/9)
        steps.face('walk',[a,c,d])
        steps.face('walk',[a,d,b])

    wall=Parts()
    rng=Random(1921)
    for left,right in ((-20.5,WEST-.23),(EAST+.23,20.5)):
        # Courses behind the clipped hedges. Step their height down at the ends.
        count=round((right-left)/.86)
        span=(right-left)/count
        for i in range(count):
            u=left+(i+.5)*span
            z=level(new,*xy(u,-22.04))+.087
            bottom=level(new,*xy(u,-22.47))-.137
            h=(z-.085-bottom)/7
            for j in range(7):
                wall.box('weather' if rng.random()<.28 else 'masonry',u,-22.2,
                         bottom+(j+.5)*h,span-.004,.46+rng.uniform(-.006,.006),h-.005)
            wall.box('cap',u,-22.20,z-.043,span-.005,.54,.086)
    objects=[]
    for g,name in ((steps,'gulou_terrace_steps_05'),(wall,'gulou_terrace_wall_05')):
        obj=g.emit(name,palette)
        obj.rotation_euler.z=ANGLE
        uv0(obj.data)
        bevel=obj.modifiers.new('Dressed stone edges','BEVEL')
        bevel.width=.003
        bevel.segments=2
        bevel.limit_method='ANGLE'
        obj['source']='Photo count and 2017 map. Width, rise and construction estimated.'
        objects.append(obj)
    bpy.context.view_layer.update()
    return objects


def apply(scene,raw):
    """Change the already loaded site, leaving all six linked libraries alone."""
    if scene.get('survey05'):
        raise ValueError('Terrace already installed')
    obj=scene.objects['gulou_terrain_site_02']
    data=raw['surface']
    if len(data['vertices'])!=25644 or len(obj.data.polygons)!=50427:
        raise ValueError('Expected campus 04 ground')
    old=bvh(data)
    before=level(old,*CHECK_XY)
    info=reshape(data)
    terrain=raw['report']['terrain']
    terrain.update(info)
    terrain['source']+=' Local northern terrace refined from map and stair photograph.'
    if 'route_errors_m' in terrain:
        terrain['route_errors_04_m']=terrain.pop('route_errors_m')
    g=Parts()
    g.v,g.f=data['vertices'],data['faces']
    g.m=data['index']
    palette={i:bpy.data.materials['gulou_mat_site_'+k+'_01'] for i,k in enumerate(data['materials'])}
    mesh=g.mesh('gulou_terrain_site_05',palette)
    uv0(mesh)
    obj.data=mesh
    obj['source']=terrain['source']
    new=bvh(data)
    after=level(new,*CHECK_XY)
    plants=follow(scene,raw,old,new)
    steps,wall=build(scene,new)
    probes=[]
    for i in range(N):
        expected=BASE+(i+1)*RISE
        for u in (WEST+.22,-1.4,EAST-.22):
            v=FOOT+RUN*(i+.5)
            hit,p,*_=steps.ray_cast((u,v,1),DOWN)
            if not hit or abs(p.z-expected)>.002 or level(new,*xy(u,v))>=expected:
                raise ValueError(('Stair obstruction',u,v,p,expected))
        probes.append(round(expected,4))
    apron = [level(new,*xy(0,v)) for v in (-19,-16,-15)]
    if max(abs(z+.006) for z in apron)>.002 or abs(after+2)>.5:
        raise ValueError(('Survey drift',apron,after))
    report=dict(ground=info,planting=plants,stairs=dict(name=steps.name,wall=wall.name,
                rise_m=RISE,run_m=RUN,u_span=[WEST,EAST],v_span=[FOOT,HEAD],
                risers=N,probes=3*N,heights_m=probes),
                quad_n=dict(xy=CHECK_XY,target_m=-2,previous_m=before,final_m=after,
                            residual_m=abs(after+2)),front_apron_m=apron)
    terrain['terrace05']=report['quad_n']
    scene['survey05']=True
    return report

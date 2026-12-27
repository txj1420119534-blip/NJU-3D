"""Optional independently switchable evening display, generated inside the .blend.

Film and native Cycles share the same nozzle origins, phases, and gravity
curve. Animation uses ordinary shape keys with one arithmetic driver, not a
callback or a linked Python file. No water display appears in day views.
"""
from math import pi,cos,sin,tau
import numpy as np
import bpy

import alignment
import hydraulics as flow

STEPS = 32
RING = 5
TICK = 6
STREAMS = 4
KEY = 'xl_lake_show'
ROOT = 'xl_nozzles'
LINK = 'xl_display_animated'


def trajectories(emitters,t):
    # Emission times are staggered. Recompute each measured trajectory
    # back to the surface at the requested frame, including both end caps.
    paths = []
    for outlet in emitters:
        for k in range(STREAMS):
            end = flow.maxage(outlet,t,k)
            samples = [flow.drop(outlet,t,j*end/STEPS,k) for j in range(STEPS+1)]
            paths.append(samples)
    return np.asarray(paths,dtype='f')


def surface(emitters,t,path=None):
    # Use the local azimuth as reference normal. The gradient stays near
    # vertical on either side of the arc, thus no discontinuities at apex.
    pts = trajectories(emitters,t) if path is None else path
    tangent = np.gradient(pts,axis=1)
    # Arc length is small at the top of a vertical stream.
    def unit(v):
        return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-7)
    k = np.arange(len(pts))
    mid = np.tile([(i.uy,-i.ux,0.) for i in emitters],(1,STREAMS)).reshape(-1,3)
    x = unit(np.cross(tangent,mid[:,None,:]))
    y = unit(np.cross(tangent,x))
    sect = np.arange(RING)*tau/RING
    wrap = np.cos(sect)[None,None,:,None]*x[:,:,None,:]+np.sin(sect)[None,None,:,None]*y[:,:,None,:]
    # Flow broadens just as the stream breaks up into droplets. Accent the
    # illuminated low-pressure haze where filaments meet the pool.
    u = np.arange(STEPS+1)[None,:]/STEPS
    width = np.where(k%STREAMS==0,.018,.0067)[:,None]
    radius = width*(.74+1.23*u**1.41+.52*np.sin(pi*u)+.119*np.cos(43.*u+k[:,None]+tau*9*t/flow.PERIOD))
    v = pts[:,:,None,:]+wrap*radius[:,:,None,None]
    return np.ascontiguousarray(v,dtype='f').reshape((-1,3))


def shell(n):
    ids = np.arange(n*STREAMS*(STEPS+1)*RING).reshape((-1,STEPS+1,RING))
    shifted = np.roll(ids,-1,axis=-1)
    return np.column_stack([q.reshape(-1) for q in
                            (ids[:,:-1],shifted[:,:-1],shifted[:,1:],ids[:,1:])])


def beam(name,colour,energy,alpha):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*colour,1.)
    tree = mat.node_tree
    b = tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*colour,1.)
    b.inputs['Transmission Weight'].default_value = .16
    b.inputs['IOR'].default_value = 1.333
    b.inputs['Roughness'].default_value = .413
    b.inputs['Emission Color'].default_value = (*colour,1.)
    b.inputs['Emission Strength'].default_value = energy
    b.inputs['Alpha'].default_value = alpha
    # The phase of the noise follows the 24 s cycle. Keep the displacement
    # geometric, using a finer optical breakup for filaments down-range.
    nodes=tree.nodes
    uv=nodes.new('ShaderNodeTexCoord')
    uv.location=(-1170,-210)
    scale=nodes.new('ShaderNodeVectorMath')
    scale.operation='MULTIPLY'
    scale.location=(-975,-210)
    scale.inputs[1].default_value=(1.38,22.,1.)
    tree.links.new(uv.outputs['UV'],scale.inputs[0])
    cloud=nodes.new('ShaderNodeTexNoise')
    cloud.noise_dimensions='4D'
    cloud.location=(-754,-210)
    cloud.inputs['Scale'].default_value=2.24
    cloud.inputs['Detail'].default_value=2.6
    cloud.inputs['W'].driver_add('default_value').driver.expression='2.5*sin((frame-1)*pi/32)'
    tree.links.new(scale.outputs[0],cloud.inputs['Vector'])
    cuts=nodes.new('ShaderNodeMapRange')
    cuts.location=(-499,-230)
    cuts.inputs['From Min'].default_value=.314
    cuts.inputs['From Max'].default_value=.64
    cuts.inputs['To Min'].default_value=.07*alpha
    cuts.inputs['To Max'].default_value=min(1.,alpha*1.55)
    tree.links.new(cloud.outputs['Fac'],cuts.inputs[0])
    tree.links.new(cuts.outputs[0],b.inputs['Alpha'])
    return mat


def stream_uv(mesh,strands):
    # Split the angular seam at the final quad rather than crossing a U tile.
    i,j,k=np.indices((strands,STEPS,RING))
    corners=[]
    for dj,dk in [(0,0),(0,1),(1,1),(1,0)]:
        corners.append(np.stack(((k+dk)/RING+i%4,(j+dj)/STEPS+i//4),axis=-1))
    co=np.asarray(np.stack(corners,axis=-2),dtype='f')
    if co.size!=2*len(mesh.loops):
        raise ValueError('Unmatched stream topology')
    mesh.uv_layers.new(name='Nozzle · azimuth and age').data.foreach_set('uv',co.ravel())


def drops(keys, emitters, phase):
    # Falling spray and a second, low impact fan. Interpolate the very same
    # trajectories as the core ribbons and scatter along their normal.
    i,k,angle,u,w,size=keys
    # No temporal random calls. Each step shares a packet identity with
    # the previous frame. Deflections are periodic with the launch pressure.
    t=phase*tau
    path=emitters
    sample=(u*STEPS).astype('i')
    m=i*STREAMS+k
    a,b=path[m,sample],path[m,sample+1]
    centre=a+(b-a)*(u*STEPS-sample)[:,None]
    drift=angle+.46*np.sin(w*11.+t*7)
    fan=(.084+.27*u)*(.33+.68*w)*(.67+.37*np.sin(t*11+angle))
    centre[:,0]+=fan*np.cos(drift)+.083*w
    centre[:,1]+=fan*np.sin(drift)
    centre[:,2]+=.074*np.sin(t*9.+angle)
    spread=w>.735
    a=angle[spread]
    r=(w[spread]-.735)/.265
    ring=.13+.47*r+.085*np.sin(t*13.+a)
    centre[spread]=path[i[spread]*STREAMS,-1]+np.column_stack(
        (ring*np.cos(a),ring*np.sin(a),.088+.52*r*(1-r)+.063*np.cos(13*t+a)))
    # Each glint is a closed, narrow ellipsoid approximated by an octahedron.
    basis=np.array([[1,0,0],[0,1,0],[-1,0,0],[0,-1,0],[0,0,1.62],[0,0,-1.42]])
    scale=size*(.87+.261*np.sin(t*13.+angle*5.))
    return np.ascontiguousarray((centre[:,None,:]+basis[None,:,:]*scale[:,None,None]).reshape(-1,3),'f')


def particles(samples,group):
    n=len(samples[0])//STREAMS*38
    rng=np.random.default_rng(12892)
    params=(np.arange(n)//38,rng.integers(0,STREAMS,n),rng.random(n)*tau,
            rng.uniform(.236,.989,n),rng.random(n),rng.uniform(.0057,.021,n))
    cell=np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4],[1,0,5],[2,1,5],[3,2,5],[0,3,5]])
    faces=(cell[None,:,:]+np.arange(n)[:,None,None]*6).reshape(-1,3)
    mesh=bpy.data.meshes.new('Xianlin | fine spray')
    mesh.from_pydata(drops(params,samples[0],0.).tolist(),[],faces.tolist())
    mesh.update(calc_edges=True)
    uv=np.resize(np.array([0.,0.,1.,0.,.5,1.],'f'),len(mesh.loops)*2)
    mesh.uv_layers.new(name='Glint').data.foreach_set('uv',uv)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),'?'))
    mesh.materials.append(beam('xl_mist',(.662,.356,1.),1.361,.542))
    obj=bpy.data.objects.new('xl_display_glints',mesh)
    obj['xl_dynamic']='ballistic_spray'
    group.objects.link(obj)
    animate(obj,[drops(params,a,j/(len(samples)-1)) for j,a in enumerate(samples)])


def animate(obj,samples):
    frames=round(flow.PERIOD*24.)
    first=obj.shape_key_add(name='Start',from_mix=False)
    keys=obj.data.shape_keys
    keys.use_relative=False
    first.interpolation='KEY_LINEAR'
    for i,co in enumerate(samples[1:],1):
        if not np.isfinite(co).all():
            raise ValueError('Invalid water display sample')
        key=obj.shape_key_add(name='T%04d'%(i*TICK),from_mix=False)
        key.interpolation='KEY_LINEAR'
        key.data.foreach_set('co',co.ravel())
    player=keys.driver_add('eval_time')
    start=first.frame
    step=(keys.key_blocks[-1].frame-start)/frames
    player.driver.expression=f'{start}+((frame-1)%{frames})*{step}'


def jet_mesh(emitters,group):
    mesh = bpy.data.meshes.new('Xianlin | illuminated filaments')
    frames = round(flow.PERIOD*24.)
    samples = [trajectories(emitters,frame/24.) for frame in range(0,frames,TICK)]
    samples.append(samples[0])
    particles(samples,group)
    sections = [surface(emitters,frame*TICK/24.,path) for frame,path in enumerate(samples)]
    paths = sections[0]
    faces = shell(len(emitters))
    mesh.from_pydata(paths.tolist(),[],faces.tolist())
    mesh.update(calc_edges=True)
    indices = np.arange(len(faces))//(RING*STEPS)
    pale = (indices%STREAMS)>0
    groups = np.resize(np.repeat([0,0,0,1,1,2,2,2,1],STREAMS),len(emitters)*STREAMS)
    for i,tint in enumerate([(0.561,.058,.81),(.315,.095,1.),(.152,.101,.813)]):
        mesh.materials.append(beam('xl_plume_'+str(i),tint,.799,.565))
    mesh.materials.append(beam('xl_spray',(.51,.167,1.),.638,.233))
    mesh.polygons.foreach_set('material_index',np.asarray(np.where(pale,3,groups[indices]),'i'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),'?'))
    obj = bpy.data.objects.new(LINK,mesh)
    group.objects.link(obj)
    obj['xl_dynamic'] = 'ballistic_spray'
    obj['source_notes'] = 'NJU 486971 023/027 + winter 490641 018. Show is a staging choice.'
    stream_uv(mesh,len(emitters)*STREAMS)
    animate(obj,sections)
    return obj


def on(scene,enabled):
    root = scene.get(KEY)
    if root:
        c = bpy.data.collections[root]
        c.hide_render = c.hide_viewport = not enabled


def install(scene,group):
    if scene.get(KEY):
        raise ValueError('Duplicate lake display')
    emitters = list(flow.emitters(alignment.OFFSET))
    jet_mesh(emitters,group)
    for i,o in enumerate(emitters):
        if i%3==1:
            lamp = bpy.data.lights.new('xl_lake_led_%02d'%i,'POINT')
            for frame in range(0,scene.frame_end+49,48):
                lamp.color = flow.colour(o,frame/24.)
                lamp.keyframe_insert('color',frame=frame+1)
            lamp.energy = 24.7 if o.tier else 15.8
            lamp.shadow_soft_size = .29
            obj = bpy.data.objects.new(lamp.name,lamp)
            group.objects.link(obj)
            x,y,z = o.location
            obj.location = (x-.112,y+.184,z+.213)
    scene[KEY] = group.name
    on(scene,False)

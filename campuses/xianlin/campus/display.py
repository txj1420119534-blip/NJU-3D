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


def surface(emitters,t):
    # Use the local azimuth as reference normal. The gradient stays near
    # vertical on either side of the arc, thus no discontinuities at apex.
    pts = trajectories(emitters,t)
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
    return mat


def jet_mesh(emitters,group):
    mesh = bpy.data.meshes.new('Xianlin | illuminated filaments')
    paths = surface(emitters,0.)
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
    first = obj.shape_key_add(name='Start',from_mix=False)
    keys = mesh.shape_keys
    keys.use_relative = False
    first.interpolation = 'KEY_LINEAR'
    frames = round(flow.PERIOD*24.)
    for frame in range(TICK,frames+1,TICK):
        co = paths if frame==frames else surface(emitters,frame/24.)
        if not np.isfinite(co).all():
            raise ValueError('Invalid water display sample')
        key = obj.shape_key_add(name='T%04d'%frame,from_mix=False)
        key.interpolation = 'KEY_LINEAR'
        key.data.foreach_set('co',co.ravel())
    player = keys.driver_add('eval_time')
    start = first.frame
    step = (keys.key_blocks[-1].frame-start)/frames
    player.driver.expression = f'{start}+((frame-1)%{frames})*{step}'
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
            lamp.color = flow.colour(o,0.)
            lamp.energy = 24.7 if o.tier else 15.8
            lamp.shadow_soft_size = .29
            obj = bpy.data.objects.new(lamp.name,lamp)
            group.objects.link(obj)
            x,y,z = o.location
            obj.location = (x-.112,y+.184,z+.213)
    scene[KEY] = group.name
    on(scene,False)

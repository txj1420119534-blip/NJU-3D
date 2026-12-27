"""Photo-derived night fixture pattern. Relative estimates; no surveyed coordinates."""
import bpy,bmesh
from fabric import Parts
from mathutils import Vector
from math import sin,cos,pi
import random

def mat(name,c,emission=0):
    m=bpy.data.materials.new('gulou_mat_'+name+'_04')
    m.use_nodes=True
    shader=m.node_tree.nodes['Principled BSDF']
    m.diffuse_color=(*c,1.)
    shader.inputs['Base Color'].default_value=m.diffuse_color
    if emission:
        shader.inputs['Emission Color'].default_value=m.diffuse_color
        shader.inputs['Emission Strength'].default_value=emission
    return m

def rig(scene):
    ob=scene.objects['gulou_gate_hankou_03']
    me=ob.data
    # Isolated downlight housings in the original procedural kit.
    bm=bmesh.new();bm.from_mesh(me)
    remove=[v for v in bm.verts if abs(v.co.x)<3.8 and abs(abs(v.co.y)-.78)<.09 and 5.95<v.co.z<6.01]
    if len(remove)!=14*48:raise ValueError(('Unexpected original downlights',len(remove)))
    bmesh.ops.delete(bm,geom=remove,context='VERTS')
    bm.to_mesh(me);bm.free();me.update()
    g=Parts()
    palette={'brass':mat('fixture_bronze',(.11,.081,.053)),
             'lamp':mat('gate_lamp',(1,.71,.37),4),'metal':mat('aluminium',(.34,.35,.35))}
    light_positions=[]
    def lamp(u,v,h,tilt=False):
        z=h-.056
        g.rod('brass',(u,v,z),(u,v,h+.008),.105,n=24)
        g.rod('lamp',(u,v,z-.004),(u,v,z+.003),.076,n=24)
        data=bpy.data.lights.new('Hankou washer','SPOT')
        data.color=(1,.755,.49)
        data.spot_size=1.85 if tilt else 1.82
        data.spot_blend=.86
        data.shadow_soft_size=.071
        data.energy=13. if tilt else 27.
        src=bpy.data.objects.new('Hankou light',data)
        scene.collection.objects.link(src)
        src.location=ob.matrix_world@Vector((u,v,z-.027))
        src.rotation_euler=(.78 if tilt else 0,0,.112)
        src['washer']=tilt
        light_positions.append([u,v,z])
    for u in (-2.175,-.725,.725,2.175):lamp(u,-2.105,7.085,True)
    for u in (-2.7,0,2.7):lamp(u,.01,5.9885)
    for u in (-7.45,7.45):lamp(u,.01,4.2965)
    for side in (-1,1):
        for h in (1.4,2.58):
            g.box('metal',side*4.251,6.34,h,.077,4.84,.046)
        for i in range(5):
            g.box('metal',side*4.235,5.1+i*.205,1.97,.055,.049,1.17)
        for i in range(9):
            g.box('brass',side*5.18,-1.576,(i+1)*.738,1.88,.012,.011)
        # Small capping stones at the foot of the main pillars.
        g.box('metal',side*5.18,-1.608,.195,1.965,.08,.32)
    o=g.emit('Gulou 04 | gate hardware',palette)
    o.matrix_world=ob.matrix_world.copy()
    bevel=o.modifiers.new('Edge bevel','BEVEL')
    bevel.width=.004;bevel.segments=2
    return dict(fixtures=light_positions,uncertainty='4 top, 3 soffit, one per side assumed symmetric')

def horizon(scene):
    # Distant unregistered city backdrop, kept separate from the site inventory.
    rng=random.Random(1949)
    g=Parts()
    pal=[mat('far_city_%d'%j,c)for j,c in enumerate(((.45,.38,.31),(.49,.49,.48),(.24,.32,.34),(.4,.35,.34),(.16,.23,.27),(.10,.16,.095)))]
    for i in range(232):
        a=i*2*pi/232
        x=cos(a)*rng.uniform(538,740);y=sin(a)*rng.uniform(614,741)-240
        h=rng.uniform(22,122) if i%5 else rng.uniform(75,157)
        h*=.56 if y>35 else .77
        w=rng.uniform(13,44)
        g.box(i%4,x,y,(h-26)/2,w,25,h+26)
        if i%4!=1:g.box(i%4,x,y,h+2.3,.65*w,16,4.8)
        for j in range(1,int(h/4)):
            g.box(4,x,y,h-j*4,w+.13,25.13,1.36)
    g.box(5,0,-200,-23,1950,2200,1.1)
    o=g.emit('Gulou 04 | distant skyline (illustrative)',pal)
    o['accuracy']='Beyond OSM campus boundary. Imagined skyline for aerial shots; no survey value.'
    return 232

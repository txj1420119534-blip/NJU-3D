"""Optional lighting studies. Reload the packed scene before every shot."""
import argparse
from math import radians
from pathlib import Path
import bpy
from mathutils import Vector


def afterglow(scene, sun, bg):
    """Lighting exploration, no claim about installed lighting or occupation."""
    scene.camera = camera = bpy.data.objects['hero']
    eye = Vector((3.2,-48.5,1.63))
    camera.location = eye
    camera.rotation_euler = (Vector((-.04,-9.8,14.65))-eye).to_track_quat('-Z','Y').to_euler()
    camera.data.lens = 28
    scene.view_settings.exposure = .2
    sun.data.energy = .26
    sun.data.color = (.62,.67,1.)
    tree = scene.world.node_tree
    coord = tree.nodes.new('ShaderNodeTexCoord')
    sep = tree.nodes.new('ShaderNodeSeparateXYZ')
    horizon = tree.nodes.new('ShaderNodeValToRGB')
    stops = horizon.color_ramp.elements
    stops[0].color = (.45,.297,.245,1.)
    stops[1].position,stops[1].color = .78,(.014,.048,.158,1.)
    stops.new(.29).color = (.096,.166,.362,1.)
    tree.links.new(coord.outputs['Generated'],sep.inputs[0])
    tree.links.new(sep.outputs['Z'],horizon.inputs[0])
    tree.links.new(horizon.outputs['Color'],bg.inputs['Color'])

    # Inward floodlights, a small pool at the portico, and two lamps over the walk.
    def light(name,xyz,power,radius,rgb,target=None):
        data = bpy.data.lights.new(name,'AREA' if target else 'POINT')
        data.energy,data.color = power,rgb
        ob = bpy.data.objects.new(name,data)
        ob.location = xyz
        if target:
            data.size = radius
            ob.rotation_euler = (Vector(target)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
        else:
            data.shadow_soft_size = radius
        scene.collection.objects.link(ob)

    for sign in (-1,1):
        x = 2.91*sign
        light('Path',(x,-28.65,3.82),312,.32,(1.,.534,.198))
        light('Tower',(3.85*sign,-16.6,10.2),1260,2.9,(1.,.724,.465),(1.26*sign,-11.7,18.4))
        light('Rake',(3.7*sign,-16,26.5),900,2.7,(1.,.762,.554),(0,-9,28))
        light('Eaves',(16*sign,-25,16),3350,10,(.68,.75,1.),(16*sign,-9.,10.5))
        light('Door',(sign*2.6,-14.9,2),270,1.2,(1.,.614,.286),(sign*1.3,-11.7,2.6))
        light('Leaves',(sign*9.2,-26.8,2.2),476,2.5,(1.,.624,.276),(sign*7.5,-20,4.8))
    opal = bpy.data.materials['Garden_Opal'].node_tree.nodes.get('Principled BSDF')
    opal.inputs['Emission Color'].default_value = (1.,.63,.281,1.)
    opal.inputs['Emission Strength'].default_value = 10.
    for key,power in [('curtain',1.6),('interior',.83)]:
        nodes = bpy.data.materials['gulou_mat_'+key+'_01'].node_tree
        rand = nodes.nodes.new('ShaderNodeObjectInfo')
        ramp = nodes.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.interpolation = 'CONSTANT'
        a,b = ramp.color_ramp.elements
        a.color = (.001,.001,.002,1.)
        b.position,b.color = .61,(1.,.57,.24,1.)
        ramp.color_ramp.elements.new(.83).color = (1.,.77,.52,1.)
        bs = nodes.nodes.get('Principled BSDF')
        nodes.links.new(rand.outputs['Random'],ramp.inputs[0])
        nodes.links.new(ramp.outputs[0],bs.inputs['Emission Color'])
        bs.inputs['Emission Strength'].default_value = power


def summer(scene, sun, bg):
    """Fit a temporary June planting variant to Kevin Dooley's south view."""
    import sys
    import random
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import garden
    scene.camera = bpy.data.objects['axis']
    for o in bpy.data.collections['Landscape'].objects:
        if o.location.y < -52:
            o.hide_render = True
    # Keep the 2013 viewport and change only the planting and sky in memory.
    for i,(x,y,r,h) in enumerate([(-3.36,-18.6,1.11,.88),(2.89,-18.05,1.12,.903),
                                  (-1.97,-21.1,1.18,.81),(5.85,-20.7,1.08,.705)]):
        ob = bpy.data.objects[f'Garden_Column_{i}']
        ob.location = (x,y,0.)
        ob.scale = (r,r,h)
    for i,(x,y,h) in enumerate([(-4.5,-26.32,.39),(4.37,-26.76,.35),
                                 (6.18,-24.9,.49),(-5.58,-24.88,.53)]):
        ob = bpy.data.objects[f'Garden_Understory_1_{i}']
        ob.location = (x,y,0.)
        ob.scale = (h,h,h*.88)
    # Replace the regular hedge either side of the walk with uneven low crowns.
    for i,(x,y,r,h) in enumerate([(-4.75,-26.1,.78,.36),(3.83,-25.65,.65,.23),
                                 (6.34,-26.43,.79,.51),(-6.11,-24.2,.95,.26)]):
        shrub = bpy.data.objects[f'Garden_Column_{i}'].copy()
        bpy.data.collections['Landscape'].objects.link(shrub)
        shrub.location,shrub.scale = (x,y,0.),(r,r,h)
        shrub.rotation_euler.z += 1.25
    for ob in bpy.data.collections['Landscape'].objects:
        if ob.name.startswith('Garden_Lower_') and abs(ob.location.x)<8:
            ob.hide_render = True
    for i in range(8):
        mat = bpy.data.materials[f'Garden_Canopy_{i}']
        leaf = tuple(min(1.,c*g) for c,g in zip(mat.diffuse_color,(3.8,2.55,1.86)))+(1.,)
        for node in mat.node_tree.nodes:
            if node.type=='BSDF_PRINCIPLED':
                node.inputs['Base Color'].default_value = leaf
            elif node.type=='BSDF_TRANSLUCENT':
                node.inputs['Color'].default_value = leaf
    garden.creeper(random.Random(20130611),summer_overlay=True)
    # Retain the vein maps, replace russet leaf pigmentation with summer greens.
    for i,source in zip(range(6,10),(5,3,4,2)):
        def stops(index):
            mat = bpy.data.materials[f'Garden_Ivy_{index}']
            return next(n for n in mat.node_tree.nodes if n.type=='VALTORGB').color_ramp.elements
        for dst,src in zip(stops(i),stops(source)):
            dst.color = src.color
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = .77
    sun.data.energy = 2.68
    sun.data.angle = radians(9)
    sun.data.color = (1.,.966,.91)
    sun.rotation_euler = Vector((.27,.5,-1.)).to_track_quat('-Z','Y').to_euler()
    sky = scene.world.node_tree
    rays = sky.nodes.new('ShaderNodeLightPath')
    mix = sky.nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value = (1.12,1.22,1.42,1.)
    mix.inputs[2].default_value = (3.1,4.62,5.53,1.)
    sky.links.new(rays.outputs['Is Camera Ray'],mix.inputs[0])
    sky.links.new(mix.outputs[0],bg.inputs['Color'])


def shoot(scene, shot):
    lamp = bpy.data.objects['South east']
    lamp.data.angle = radians(1.8)
    lamp.data.energy = 6.45
    lamp.data.color = (1.,.69,.414)
    lamp.rotation_euler = Vector((-.98,.78,-.536)).to_track_quat('-Z','Y').to_euler()
    world = scene.world
    tree = world.node_tree
    bg = tree.nodes.get('Background')
    tree.links.remove(bg.inputs['Color'].links[0])
    scene.view_settings.exposure = -.18
    if shot == 'summer':
        return summer(scene,lamp,bg)
    if shot == 'dusk':
        return afterglow(scene,lamp,bg)
    if shot == 'night':
        scene.camera = bpy.data.objects['reverse']
        for o in bpy.data.collections['Landscape'].objects:
            if o.name.startswith('Garden_Tree_') and o.location.y > 10:
                o.hide_render = True
        bg.inputs['Color'].default_value = (.027,.026,.035,1)
        lamp.data.energy = .09
        lamp.data.color = (.51,.63,1.)
        lamp.rotation_euler = Vector((.2,-.7,-1)).to_track_quat('-Z','Y').to_euler()

        def area(label,eye,target,watts,size,color):
            data = bpy.data.lights.new(label,'AREA')
            data.energy,data.size,data.color = watts,size,color
            light = bpy.data.objects.new(label,data)
            light.location = eye
            light.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
            scene.collection.objects.link(light)

        area('Walk light',(-5,17,3),(0,9.5,7),1140,4,(1,.78,.56))
        area('Upper fill',(4,18,6),(1,9.5,10.7),660,5,(1,.88,.71))
        area('Tower wash',(-1,8,18.55),(0,-1,22),1220,4,(1,.85,.61))
        area('Backlight',(2,12,1),(0,14,3),175,1.6,(1,.49,.24))
        return
    sky = tree.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'NISHITA'
    sky.sun_disc = False
    sky.sun_elevation,sky.sun_rotation = radians(23),radians(-128)
    sky.dust_density,sky.air_density = 2.7,1.1
    tree.links.new(sky.outputs[0],bg.inputs['Color'])
    bg.inputs['Strength'].default_value = .225
    if shot in ('garden','southwest'):
        eye,aim,focal = ((14,-52,1.72),(0,-6,14.42),31) if shot=='garden' else (
            (-22,-49,2.6),(0,-7,14.5),29)
        camera = bpy.data.objects['hero']
        camera.location = eye
        camera.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        camera.data.lens = focal
        scene.camera = camera
    elif shot == 'stonework':
        scene.camera = bpy.data.objects['cornerstone']
    elif shot == 'masonry':
        camera = bpy.data.objects['sash']
        eye,aim = (2.22,-14.1,5.20),(2.84,-11.70,5.39)
        camera.location = eye
        camera.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        camera.data.lens = 48
        camera.data.dof.use_dof = True
        camera.data.dof.focus_distance = 2.31
        camera.data.dof.aperture_fstop = 3.5
        scene.camera = camera
    else:
        scene.camera = bpy.data.objects['return']


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run',type=Path)
    ap.add_argument('--width',type=int,default=1440)
    ap.add_argument('--samples',type=int,default=16)
    ap.add_argument('--shots',nargs='+',choices=('garden','night','masonry','southwest',
                                                  'stonework','canopy','dusk','summer'),required=True)
    ap.add_argument('--output',type=Path)
    args = ap.parse_args()
    for shot in args.shots:
        path = ((args.output or args.run)/(shot+'.png')).resolve()
        if path.exists():
            raise FileExistsError(path)
        bpy.ops.wm.open_mainfile(filepath=str(args.run.resolve()/'north-study.blend'),
                                 load_ui=False,use_scripts=False)
        scene = bpy.context.scene
        shoot(scene,shot)
        scene.cycles.samples = args.samples
        scene.render.resolution_x = args.width
        scene.render.resolution_y = round(args.width/scene.camera['aspect'])
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    main()

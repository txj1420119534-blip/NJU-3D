"""Optional lighting studies. Reload the packed scene before every shot."""
import argparse
from math import radians
from pathlib import Path
import bpy
from mathutils import Vector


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
        eye,aim = (2.22,-14.1,5.20),(2.84,-11.535,5.39)
        camera.location = eye
        camera.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        camera.data.lens = 48
        camera.data.dof.use_dof = True
        camera.data.dof.focus_distance = 2.46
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
                                                  'stonework','canopy'),required=True)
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

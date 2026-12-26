"""Render a non-destructive section from a packed north.blend or hall.blend.

Run in its own background process. Cuts are operations on in-memory mesh
copies. The terracotta faces identify cut material, not measured finishes.
"""
import argparse
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector


def finish(name, rgba, fill=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    node = mat.node_tree.nodes['Principled BSDF']
    node.inputs['Base Color'].default_value = rgba
    node.inputs['Roughness'].default_value = .91
    node.inputs['Emission Color'].default_value = rgba
    node.inputs['Emission Strength'].default_value = fill
    return mat


def section(scene, north):
    cap = finish('Section clay', (.316,.069,.031,1.), .3)
    # Normals point towards the discarded half-space.
    cuts = [(Vector((-1,0,0)),0.),(Vector((1,0,0)),4.71)] if north else [
        (Vector((0,0,1)),2.20)]
    if not north:
        for name in ('02 Tiled roofs','04 Courtyard'):
            bpy.data.collections[name].hide_render = True
        scene.objects['gulou_hall_ceiling'].hide_render = True
    bounds = []
    caps = 0
    for obj in scene.objects:
        if obj.type=='LIGHT':
            if obj.data.type!='SUN':
                # Light sources outside a cut no longer represent a closed room.
                if any(n.dot(obj.matrix_world.translation)>d+.01 for n,d in cuts):
                    obj.hide_render = True
            continue
        if (obj.type!='MESH' or obj.hide_render
                or all(c.hide_render for c in obj.users_collection)):
            continue
        matrix = obj.matrix_world
        corners = [matrix@Vector(v) for v in obj.bound_box]
        active = []
        for normal, distance in cuts:
            values = [normal.dot(p)-distance for p in corners]
            if min(values)>=-1.e-6:
                obj.hide_render = True
                break
            if max(values)>1.e-6:
                active.append((normal,distance))
        if obj.hide_render:
            continue
        if active:
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bm.transform(matrix)
            slot = len(obj.data.materials)
            for normal,distance in active:
                geom = list(bm.verts)+list(bm.edges)+list(bm.faces)
                result = bmesh.ops.bisect_plane(bm,geom=geom,plane_co=distance*normal,
                                                plane_no=normal,dist=1.e-6,clear_outer=True)
                boundary = [e for e in result['geom_cut'] if isinstance(e,bmesh.types.BMEdge)
                            and e.is_valid and e.is_boundary]
                if boundary:
                    # Fill only the exposed section rings. Do not touch other open edges.
                    faces = bmesh.ops.holes_fill(bm,edges=boundary,sides=0)['faces']
                    for face in faces:
                        face.material_index = slot
                        face.smooth = False
                    caps += len(faces)
            if not bm.faces:
                bm.free()
                obj.hide_render = True
                continue
            data = obj.data.copy()
            data.materials.append(cap)
            bm.transform(matrix.inverted())
            bm.normal_update()
            bm.to_mesh(data)
            bm.free()
            data.update()
            obj.data = data
        bounds.extend(corners if not active else (matrix@v.co for v in obj.data.vertices))
    if not caps or not bounds:
        raise ValueError('Expected exposed building sections')
    return bounds,caps


def studio(scene,north,points):
    # Fit all section vertices to an orthographic oblique projection with
    # equal horizontal and vertical scale. Keep east on the right in the chapel.
    eye = Vector((-36,10,7.7) if north else (9.,-30.,67.))
    rotation = (-eye).to_track_quat('-Z','Y')
    local = [rotation.inverted()@p for p in points]
    low = Vector(tuple(min(p[i] for p in local) for i in range(3)))
    high = Vector(tuple(max(p[i] for p in local) for i in range(3)))
    centre = rotation@((low+high)*.5)
    aspect = 1.46 if north else 1.375
    optics = bpy.data.cameras.new('Section')
    optics.type = 'ORTHO'
    optics.sensor_fit = 'HORIZONTAL'
    optics.ortho_scale = 1.125*max(high.x-low.x,aspect*(high.y-low.y))
    camera = scene.camera = bpy.data.objects.new('Section',optics)
    scene.collection.objects.link(camera)
    camera.location = centre+eye
    camera.rotation_euler = rotation.to_euler()
    scene.render.resolution_y = round(scene.render.resolution_x/aspect)
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False
    world = bpy.data.worlds.new('Section daylight')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (.76,.817,.925,1.)
    scene.world = world
    sun = scene.objects['Morning sun']
    sun.data.angle = .235
    sun.data.energy = 2.1
    sun.data.color = (1.,.92,.80)
    direction = Vector((1.,-.43,-1.72) if north else (-.53,.78,-1.48))
    sun.rotation_euler = direction.to_track_quat('-Z','Y').to_euler()
    # A warm matte ground catches the cut model's contact shadows.
    floor = bpy.data.meshes.new('Studio ground')
    z = min(v.z for v in points)-.012
    floor.from_pydata([(-80,-80,z),(80,-80,z),(80,80,z),(-80,80,z)],[],[(0,1,2,3)])
    floor.materials.append(finish('Paper',(.825,.79,.71,1.),.42))
    scene.collection.objects.link(bpy.data.objects.new('Paper',floor))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('asset',choices=('north','hall'))
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--width',type=int,default=1024)
    parser.add_argument('--samples',type=int,default=6)
    args = parser.parse_args()
    if not bpy.app.background:
        raise RuntimeError('Use a separate background job')
    folder = (args.output or args.directory).resolve()
    folder.mkdir(parents=True,exist_ok=True)
    path = folder/(args.asset+'-section.png')
    if path.exists():
        raise FileExistsError(path)
    src = args.directory.resolve()/(args.asset+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    if scene.get('study')!=args.asset:
        raise ValueError('Mismatched scene')
    bpy.context.view_layer.update()
    north = args.asset=='north'
    points,caps = section(scene,north)
    scene.render.resolution_x = args.width
    scene.cycles.samples = args.samples
    studio(scene,north,points)
    scene.render.filepath = str(path)
    print(f'Cut faces {caps}, width {scene.camera.data.ortho_scale:.3f} m',flush=True)
    bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    main()

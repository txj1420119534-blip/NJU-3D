"""Pack evaluated Blender meshes and real instances for the Xianlin motion pass.

Run locally on a project build. Geometry Nodes point instances keep their
matrices. Linked collections, object modifiers, original surface UVs, smooth
shading and material assignments survive reopening the file. This is a local
render cache, not a substitute for a general asset exchange format.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct
import sys
import time

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from surfaces import TILES, HARD, WATER
from cache import MANIFEST

NAMES = [name for name,data in MANIFEST.items() if any('_diff_' in k for k in data['files'])]
NAMES += ['cover']
# Numerical values are the Kind enum in stage.hpp.
MATTE, LEAF, GLAZE, SHEET, POND, GOLD, BARK, MASON, TIMBER, PAVER = range(10)
BRICK, SKYLINE, EMITTER, ALLOY, CURTAIN, POLISHED, AGGREGATE, MEADOW, CLOTH = range(10,19)


def appearance(mat):
    if mat is None:
        return ((.29,.278,.248,.61,0.,0.,0.,0.,MATTE,-1), '')
    original = mat.name.lower()
    dx = original.startswith('xianlin_mat_duxia_')
    site = 'role' in mat
    name = mat.get('role',original)
    for prefix in ('xl_mat_hero_','xl_mat_northcourt_','xianlin_mat_duxia_','xl_mat_'):
        if name.startswith(prefix):
            name = name[len(prefix):].removesuffix('_01')
            break
    col = mat.diffuse_color[:3]
    rough,metal = mat.roughness,mat.metallic
    emission = transmission = strength = 0.
    mode,tex = MATTE,-1
    if not site:
        if name.startswith('sishan_') or original.startswith('xl_arc_'):
            # The revised entrance libraries provide their own finishes.
            # Keep these distinct from unrelated similarly named campus slots.
            detail = (name.removeprefix('sishan_') if name.startswith('sishan_') else
                      original.removeprefix('xl_arc_'))
            shader = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'),None)
            if shader:
                rough = shader.inputs['Roughness'].default_value
                metal = shader.inputs['Metallic'].default_value
                emission = shader.inputs['Emission Strength'].default_value
            if detail in ('case','pane','lobby','frost'):
                mode,rough,metal = SHEET,.052,.08
                transmission = dict(case=.827,pane=.613,lobby=.72,frost=.42)[detail]
            elif detail in ('lamp','tube','glow'):
                mode,emission = EMITTER,min(4.73,emission)
            elif detail in ('nickel','chrome','zinc','mullion','iron','tie','wire'):
                mode = ALLOY
            elif detail in ('kiln','warm'):
                mode = BRICK
            elif detail in ('shade','pleat','linen'):
                mode = CURTAIN
            elif detail in ('bark','bench','door'):
                mode = TIMBER
            elif detail in ('quartz','quartz2','marble','step','tile','tile2','tile3','granite',
                            'granite2','granite3','apron','riser','riser2','riser3','wall','render'):
                mode = MASON
        elif dx and mat.diffuse_color[3]<.99999 and mat.node_tree and any(
                node.type=='BSDF_TRANSPARENT' for node in mat.node_tree.nodes):
            # library/surface.finish stores the weight of its transparent
            # closure in alpha. Test before matching timber by substring.
            mode,transmission = SHEET,1.-mat.diffuse_color[3]
        elif name in ('clear','window','frost','mist'):
            mode = SHEET
            transmission = dict(clear=.96,window=.66,frost=.46,mist=.43)[name]
            metal,rough = .02,.052
        elif name.startswith('glass') or name in ('pv','lagoon'):
            mode = GLAZE
            rough,metal = .087,.23
        elif name=='lamp_course':
            mode,emission = EMITTER,3.87
        elif name in ('course_bronze','course_return','class_rail','class_steel','foyer_silver'):
            mode,metal,rough = ALLOY,.644,.355
        elif name in ('class_tile','foyer_cement'):
            mode,rough = POLISHED,.33
        elif name in ('course_red','course_reveal','course_clay','course_grout'):
            mode = BRICK
        elif name.startswith('course_') or name=='class_stone':
            mode = MASON
        elif name in ('class_birch','class_maple','class_oak','class_veneer','foyer_walnut'):
            mode,rough = TIMBER,.481
        elif name in ('class_screen','class_whiteboard'):
            mode,rough = POLISHED,.291
        elif name in ('strip','light','lamp','lamp_hid','diffuser','lamp_white','led','room_light'):
            mode,emission = EMITTER,3.26 if dx else 1.43
            if name in ('lamp_hid','lamp_white'):
                emission = .62
        elif name.startswith(('vine','leaf','sprig','canopy','shoot','blossom','foliage')):
            mode = LEAF
        elif name in ('gold','gilt','brass','golden','foil'):
            mode,metal,rough = GOLD,.76,.31
        elif name in ('brick','coolbrick','gymred','clay','claret','rust','library_red'):
            mode = BRICK
        elif name in ('aluminium','steel','metal','nickel','fin','anodized','brushed','silver','joinery',
                      'darkmetal','transom','bamboo','handle','graphite','frame','zinc','profile','battens'):
            mode = ALLOY
            if not dx:
                metal,rough = .471,.35
        elif name in ('ashlar','ash','limestone','granite','basalt','agate','slab','concrete',
                      'rhyolite','panels','quartz','slate','sill','pewter','stone','sandstone'):
            mode = MASON
        elif name in ('bark','vein'):
            mode = BARK
        elif any(k in name for k in ('veneer','walnut','oak','wood','timber','spines','boards','millwork','pine')):
            mode = TIMBER
        elif name in ('floor','ic_floor','terrazzo','readingfloor','tile','ceramic','porcelain','hotel_floor','foyer'):
            mode = POLISHED
        elif name in ('paver','deck','paving','concrete'):
            mode = PAVER
        elif name in ('blind','curtain','linen','perforation','shade'):
            mode = CURTAIN
        elif name in ('warmroom','coolroom','darkroom'):
            emission = .085 if name!='darkroom' else .011
    else:
        if name in TILES:
            tile,col,strength = TILES[name]
            tex = NAMES.index(tile)
        if name in ('rural','hills'):
            mode,tex = SKYLINE,NAMES.index('cover')
        elif name in ('glass','glass_soft','glass_green','distant_glass','glass_dark','ice','screen','aquamarine'):
            mode = GLAZE
        elif name=='crystal':
            mode,transmission,rough = SHEET,.94,.033
        elif name in WATER:
            mode = POND
        elif name in ('leaf_gold','gilt','satin','brass','brass_old','inlay'):
            mode,metal,rough = GOLD,.73,.31
        elif name.startswith(('leaf_','petal_','tuft_')):
            mode = LEAF
        elif name in ('bulb','signal','room_light'):
            mode,emission = EMITTER,1.51 if name!='room_light' else .23
        elif name.startswith(('paint_','rub_')) or name in HARD or name in ('bronze','verdigris'):
            mode = ALLOY
        elif name in ('trunk','bark','willow_bark','twig'):
            mode = BARK
        elif name=='bush_hammer':
            mode = AGGREGATE
        elif name.startswith('stone_') or name in ('granite','cement','quay','concrete','gate_wall','stone','lip',
                                                 'flint','stairs','treads','border','charcoal','joint','agate'):
            mode = MASON
        elif name in ('grass','lawn','cover','dry','woods','turf','turf_alt'):
            mode = MEADOW
        elif name in ('timber','oak','wood'):
            mode = TIMBER
        elif name in ('terracotta','clay','shale'):
            mode = BRICK
        elif name.startswith('cloth_'):
            mode = CLOTH
        elif name.startswith('paving') or name in ('base','asphalt','plaza','avenue','path','stone_path','cobbles'):
            mode = PAVER
    return ((*col,rough,metal,transmission,emission,strength,mode,tex),original)


def motion(name):
    if name.startswith(('xl_tree_','xl_maple_')):
        return 1
    if name.startswith(('xl_grass_','xl_reed_','xl_tufts_','xl_lotus_')):
        return 2
    if name.startswith(('xl_hedge','xl_shrub','xl_low_','xl_viola','xl_ruby_flower')):
        return 3
    if name=='xl_Banner':
        return 4
    return 0


def array(owner, field, n, dtype):
    data = np.empty(n,dtype=dtype)
    owner.foreach_get(field,data)
    return data


def smooth_normals(mesh, smooth):
    normal = array(mesh.vertices, 'normal', 3 * len(mesh.vertices), '<f4').reshape(-1, 3)
    if mesh.name not in ('xl_FourTablets', 'xl_NanjingUniversity') or not mesh.has_custom_normals:
        return normal
    # At a cut edge the stone front or gold leaf shares positions with
    # flat side faces. The generic vertex normal mixes both sides. Use
    # the evaluated smooth loops, after the actual bevel modifiers. This
    # cache stores one normal per vertex and flat faces use their cross
    # product, so a vertex may belong to only one distinct smooth fan.
    n = len(mesh.loop_triangles)
    corners = array(mesh.loop_triangles, 'loops', 3 * n, '<i4').reshape(-1, 3)[smooth].ravel()
    vertices = array(mesh.loop_triangles, 'vertices', 3 * n, '<i4').reshape(-1, 3)[smooth].ravel()
    limit = array(mesh.corner_normals, 'vector', 3 * len(mesh.loops), '<f4').reshape(-1, 3)[corners]
    normal[vertices] = limit
    if not np.array_equal(normal[vertices], limit) or not np.isfinite(limit).all():
        raise ValueError('Split gate normal requires separate cache vertices: ' + mesh.name)
    print('Gate shading', mesh.name, len(corners), 'smooth corners', flush=True)
    return normal


def write(mesh, mats, out):
    nv,nt = len(mesh.vertices),len(mesh.loop_triangles)
    slots = np.array([mats.setdefault(k,len(mats)) for k in mesh.materials] or
                     [mats.setdefault(None,len(mats))],dtype='<u4')
    layer = mesh.uv_layers.active
    tile = layer is not None and any(k and appearance(k)[0][-1]>=0 for k in mesh.materials)
    smooth = array(mesh.loop_triangles,'use_smooth',nt,'?')
    shading = bool(smooth.any())
    flags = motion(mesh.name)+(int(tile)<<8)+(int(shading)<<9)
    out.write(struct.pack('<III',nv,nt,flags))
    array(mesh.vertices,'co',3*nv,'<f4').tofile(out)
    array(mesh.loop_triangles,'vertices',3*nt,'<i4').tofile(out)
    tag = slots[array(mesh.loop_triangles,'material_index',nt,'<i4')]
    tag[smooth] |= 1<<31
    tag.tofile(out)
    if shading:
        normal = smooth_normals(mesh, smooth)
        np.rint(np.clip(normal,-1.,1.)*32766).astype('<i2').tofile(out)
    if tile:
        uv = array(layer.data,'uv',len(mesh.loops)*2,'<f4').reshape(-1,2)
        uv[array(mesh.loop_triangles,'loops',3*nt,'<i4')].tofile(out)
    return nt


def area_lights(scene):
    """Linked day and evening banks in world coordinates, including hidden twilight."""
    lamps = []
    active_dusk = scene.get('xl_library_dusk')
    for root in scene.objects:
        col = root.instance_collection
        if not col or root.instance_type!='COLLECTION':
            continue
        for obj in col.all_objects:
            if obj.type!='LIGHT' or obj.data.type!='AREA':
                continue
            # A hidden collection may retain an unevaluated identity
            # matrix_world. All area lamps here are authored on unparented
            # objects. The local transform is valid even when hidden.
            if obj.parent or root.parent:
                raise ValueError('Expected unparented light bank and luminaire')
            m = root.matrix_basis @ obj.matrix_basis
            lamp = obj.data
            night = root.name==active_dusk
            size = [lamp.size,lamp.size_y if lamp.shape=='RECTANGLE' else lamp.size]
            x,y = [m.col[i].xyz*(.5*size[i]) for i in range(2)]
            row = [*m.translation,*x,*y,*lamp.color,lamp.energy,float(night)]
            if not np.isfinite(row).all() or min(size)<=0:
                raise ValueError('Invalid area lamp: '+obj.name)
            lamps.append((obj.name, row))
    if sum(row[2]==0 for _,row in lamps)>2:
        raise ValueError('Unexpected lamps at ground level')
    return lamps


def course_lamps(pool,refs):
    """Sample ceiling diffuser bottoms. Preserve position and rectangle area.

    The Cycles scene uses the real, emissive down-facing mesh. Convert just
    those faces into equivalent rectangular sources for the irradiance grid.
    No phantom light through floors or duplicate sun lamps in the cache.
    """
    from mathutils import Vector
    fixtures={}
    for mesh,i in pool.items():
        slots={j for j,m in enumerate(mesh.materials) if m and m.name=='xl_mat_hero_lamp_course_01'}
        if not slots:
            continue
        fixtures[i]=[]
        for face in mesh.polygons:
            if face.material_index not in slots or face.normal.z>-.99:
                continue
            if len(face.vertices)!=4:
                raise ValueError('Expected a rectangular ceiling diffuser')
            fixtures[i].append([mesh.vertices[j].co.copy() for j in face.vertices])
    count=0
    for i,m in refs:
        if i not in fixtures:
            continue
        for quad in fixtures[i]:
            a,b,c,d=(m@v for v in quad)
            x=(b-a)*.5
            y=(d-a)*.5
            if x.cross(y).z<0.:
                x,y=y,x
            area=x.cross(y).z*4.
            if area<.001 or abs(x.dot(y))>.0001:
                raise ValueError('Bad classroom light plane')
            # Calibrated against the lecture interior. Keep lamp area in
            # the energy estimate so the corridor strips can be much longer.
            centre=(a+c)*.5+Vector((0.,0.,-.011))
            yield ('Course_%03d'%count,[*centre,*x,*y,1.,.874,.705,138.*area,0.])
            count+=1


def export(folder):
    if sys.byteorder!='little':
        raise RuntimeError('Use the little-endian cache writer')
    t0 = time.monotonic()
    scene = bpy.context.scene
    scene.frame_set(1)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pool, mats, refs, actors = {},{},[],{}
    for inst in dg.object_instances:
        obj = inst.object
        if obj.type!='MESH' or obj.hide_render or not inst.show_self:
            continue
        mesh = obj.data
        if not mesh.polygons:
            continue
        i = pool.setdefault(mesh,len(pool))
        actor = obj.original.get('xl_rig')
        if actor is not None:
            if actor in actors:
                raise ValueError('Actor mesh must have one world transform: '+actor)
            actors[actor] = i
            continue
        refs.append((i,inst.matrix_world.copy()))
    lights = area_lights(scene)
    lights.extend(course_lamps(pool,refs))
    target = folder/'stage.xl'
    print('Mesh prototypes and static references',len(pool),len(refs),flush=True)
    with target.open('xb') as out:
        out.write(struct.pack('<8sII',b'XLstage2',len(pool),len(refs)))
        counts = [write(m,mats,out) for m in pool]
        indices = np.asarray([i for i,_ in refs],dtype='<u4')
        transform = np.float32([np.asarray(a)[:3] for _,a in refs])
        if not np.isfinite(transform).all() or (np.abs(np.linalg.det(transform[:,:,:3]))<1.e-13).any():
            raise ValueError('Singular world matrix')
        indices.tofile(out)
        transform.tofile(out)
        out.write(struct.pack('<I',len(mats)))
        records = [appearance(m) for m in mats]
        for row,_ in records:
            out.write(struct.pack('<8fii',*row))
        out.write(struct.pack('<I',len(lights)))
        for _, values in lights:
            out.write(struct.pack('<14f',*values))
    data = dict(area_lights=dict(lights),unique_triangles=sum(counts),expanded=sum(counts[i] for i,_ in refs),
                prototypes=len(pool),static=len(refs),actors=actors,slots=len(mats),
                textures=NAMES,materials=[dict(name=n,values=row) for row,n in records],
                prototype_names=[m.name for m in pool],bytes=target.stat().st_size)
    (folder/'stage.json').write_text(json.dumps(data,ensure_ascii=False,indent=1))
    print('Triangles, material count, bytes, seconds',data['expanded'],len(mats),data['bytes'],
          round(time.monotonic()-t0,2),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scene',type=Path)
    parser.add_argument('cache',type=Path)
    parser.add_argument('--portable',action='store_true',
                        help='Verify the master and mounted libraries against libraries.json')
    a = parser.parse_args()
    if a.portable:
        from edition import inspect
        master=a.scene.resolve(strict=True)
        manifest,_=inspect(master.parent)
        if master.name != manifest['main']['file']:
            parser.error('Use the portable campus master')
    a.cache.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(a.scene.resolve()),load_ui=False,use_scripts=False)
    if a.portable:
        if bpy.context.scene.name != 'NJU · Xianlin / 01':
            parser.error('Open the campus scene, not a playback scene')
        linked = {Path(bpy.path.abspath(lib.filepath)).resolve() for lib in bpy.data.libraries
                  if lib.filepath.startswith('//') and not lib.is_missing}
        files = {master.parent/'Libraries'/f for f in manifest['links']}
        if linked != files or len(bpy.data.libraries) != len(files):
            parser.error('Check relative paths and the district libraries')
    export(a.cache)
    bpy.ops.wm.read_factory_settings(use_empty=True)

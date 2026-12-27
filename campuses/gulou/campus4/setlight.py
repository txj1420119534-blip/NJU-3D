"""A late-autumn sky, a low warm key and recently damp stone. All maps packed."""
import bpy, math
from mathutils import Vector

def bitmap(path):
    x=bpy.data.images.load(str(path.resolve()),check_existing=False)
    if 'nor_gl' in x.name or 'rough' in x.name:x.colorspace_settings.name='Non-Color'
    x.pack()
    x.filepath_raw='//maps/'+path.name
    return x

def light(scene,maps):
    world=bpy.data.worlds.new('Gulou 04 | Broken cloud')
    scene.world=world
    world.use_nodes=True
    n=world.node_tree.nodes; link=world.node_tree.links.new
    tex=n.new('ShaderNodeTexEnvironment')
    tex.image=bitmap(maps/'kloppenheim_06_puresky_2k.hdr')
    coord=n.new('ShaderNodeTexCoord')
    mat=n.new('ShaderNodeMapping')
    link(coord.outputs['Generated'],mat.inputs[0])
    mat.inputs['Rotation'].default_value[2]=.424
    link(mat.outputs[0],tex.inputs[0])
    link(tex.outputs[0],n['Background'].inputs[0])
    n['Background'].inputs[1].default_value=.52
    for o in scene.objects:
        if o.type=='LIGHT' and o.data.type=='SUN' and not o.library:
            o.rotation_euler=Vector((.64,.735,-.585)).to_track_quat('-Z','Y').to_euler()
            o.data.energy=5.15
            o.data.angle=.039
            o.data.color=(1,.718,.469)
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=-.1
    scene.cycles.max_bounces=5
    scene.cycles.diffuse_bounces=3
    scene.cycles.glossy_bounces=3
    scene.cycles.transparent_max_bounces=8
    scene.cycles.use_denoising=True

def stone(scene,maps):
    gate=scene.objects['gulou_gate_hankou_03']
    # Object space stays in metres. Photographic reflectance is modulated by a
    # low-frequency wetness field. Derive normals in box space to avoid UV seams.
    textures={}
    for name in ('concrete_pavement','concrete_wall_006'):
        textures[name]=[bitmap(maps/(name+'_'+tag+'_2k.jpg'))for tag in ('diff','nor_gl','rough')]
    def material(name,wall=False):
        x=bpy.data.materials.new(name)
        x.diffuse_color=(.54,.505,.443,1)if wall else (.285,.234,.196,1)
        x.use_nodes=True
        n=x.node_tree.nodes;link=x.node_tree.links.new
        bs=n['Principled BSDF']
        co=n.new('ShaderNodeTexCoord')
        mul=n.new('ShaderNodeVectorMath');mul.operation='SCALE'
        mul.inputs['Scale'].default_value=.50 if wall else .55555556
        link(co.outputs['Object'],mul.inputs[0])
        out=[]
        for image in textures['concrete_wall_006' if wall else 'concrete_pavement']:
            node=n.new('ShaderNodeTexImage')
            node.image=image;node.projection='BOX';node.projection_blend=.03
            link(mul.outputs[0],node.inputs[0]);out.append(node.outputs[0])
        noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.83
        noise.inputs['Detail'].default_value=5
        link(co.outputs['Object'],noise.inputs[0])
        wet=n.new('ShaderNodeMapRange')
        link(noise.outputs[0],wet.inputs[0])
        for i,y in enumerate((.41,.59,.46 if wall else .045,.71 if wall else .28),1):wet.inputs[i].default_value=y
        rough=n.new('ShaderNodeMath');rough.operation='MULTIPLY_ADD'
        link(out[2],rough.inputs[0]);rough.inputs[1].default_value=.20;link(wet.outputs[0],rough.inputs[2])
        link(rough.outputs[0],bs.inputs['Roughness'])
        color=n.new('ShaderNodeMixRGB');color.blend_type='MULTIPLY'
        color.inputs[0].default_value=.44 if wall else .94
        color.inputs[1].default_value=(.68,.642,.61,1) if wall else (.96,.98,1.,1.)
        link(out[0],color.inputs[2])
        link(color.outputs[0],bs.inputs['Base Color'])
        bump=n.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value=.004 if wall else .011
        bump.inputs['Strength'].default_value=.31 if wall else .45
        link(out[0],bump.inputs['Height'])
        if wall:
            link(bump.outputs[0],bs.inputs['Normal'])
        else:
            normal=n.new('ShaderNodeNormalMap')
            normal.space='OBJECT'
            link(out[1],normal.inputs['Color'])
            normal.inputs['Strength'].default_value=.44
            link(normal.outputs[0],bump.inputs['Normal'])
            link(bump.outputs[0],bs.inputs['Normal'])
            bs.inputs['Coat Weight'].default_value=.47
            bs.inputs['Coat Roughness'].default_value=.21
        return x
    pavement=material('gulou_mat_apron_wet_04')
    walls=material('gulou_mat_wall_weathered_04',True)
    mesh=gate.data
    lookup=[m.name for m in mesh.materials]
    mesh.materials.append(pavement)
    mat=len(mesh.materials)-1
    for poly in mesh.polygons:
        if -.72<poly.center.z<.32 and poly.normal.z>.94 and any(k in lookup[poly.material_index] for k in ('_stone_','_band_','_asphalt_')):
            poly.material_index=mat
    for j,label in enumerate(lookup):
        if 'panels_03' in label:mesh.materials[j]=walls
    for ob in scene.objects:
        if not ob.name.startswith('gulou_hankou_letter_'):continue
        if ob.name[-1] in '南京大学':
            ob.scale*=1.37
            ob.location.z+=.035
        else:
            ob.scale*=1.38
            ob.location.z=gate.location.z+4.38+(ob.location.z-gate.location.z-4.10)*1.16
    for m in bpy.data.materials:
        if m.library or not m.name.startswith('gulou_mat_site_'):continue
        if '_walk_' in m.name:
            bs=m.node_tree.nodes.get('Principled BSDF')
            if bs:
                bs.inputs['Coat Weight'].default_value=.245
                bs.inputs['Coat Roughness'].default_value=.28
    return dict(paved_faces=sum(p.material_index==mat for p in mesh.polygons),
                packed=[im.name for im in bpy.data.images if im.packed_file and not im.library])

def twilight(scene):
    for lamp in scene.objects:
        if lamp.type!='LIGHT' or lamp.library:continue
        if lamp.data.type=='SUN':lamp.data.energy=.037
        if 'washer' in lamp:lamp.data.energy=92 if lamp['washer'] else 135
    bg=scene.world.node_tree.nodes['Background']
    bg.inputs[1].default_value=.11
    n=scene.world.node_tree.nodes;link=scene.world.node_tree.links.new
    col=n.new('ShaderNodeMixRGB');col.blend_type='MULTIPLY'
    col.inputs[0].default_value=.87
    col.inputs[2].default_value=(.45,.61,1,1)
    link(next(t for t in n if t.type=='TEX_ENVIRONMENT').outputs[0],col.inputs[1])
    link(col.outputs[0],bg.inputs[0])
    scene.view_settings.exposure=.71
    gate=scene.objects['gulou_gate_hankou_03']
    camera=scene.objects['hankou']
    camera.name='lanterns'
    camera.data.lens=30.
    eye=gate.matrix_world@Vector((-8.45,-12.01,1.48))
    aim=gate.matrix_world@Vector((-.2,-.35,4.21))
    camera.location=eye
    camera.rotation_euler=(aim-eye).to_track_quat('-Z','Y').to_euler()
    camera['aspect']=1.50

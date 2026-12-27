"""NJU 490641 visual check. Wet stone and overcast daylight for the entrance.

Apply only to a disposable in-memory copy after opening the assembled file.
No image planes or photographic overlay. The winter palette and degree of
leaf loss are estimates for comparing a single seasonal photograph.
"""

import bpy


def node(tree,kind,x,y):
    n=tree.nodes.new('ShaderNode'+kind)
    n.location=x,y
    return n


def math_node(tree,kind,a,b,x,y):
    n=node(tree,'Math',x,y)
    n.operation=kind
    for slot,value in enumerate((a,b)):
        if isinstance(value,(int,float)):
            n.inputs[slot].default_value=value
        else:
            tree.links.new(value,n.inputs[slot])
    return n.outputs[0]


def sky(scene):
    sky=bpy.data.worlds.new('xl_sky_overcast')
    sky.use_nodes=True
    tree=sky.node_tree
    tree.nodes.clear()
    wire=tree.links.new
    tex=node(tree,'TexCoord',-1130,30)
    split=node(tree,'SeparateXYZ',-920,36)
    wire(tex.outputs['Generated'],split.inputs[0])
    # Standard overcast luminance increases as (1 + 2 sin(altitude)) / 3.
    up=math_node(tree,'MAXIMUM',split.outputs[2],0.,-703,53)
    slope=math_node(tree,'MULTIPLY',up,2.,-496,53)
    profile=math_node(tree,'ADD',slope,1.,-270,56)
    cloud=node(tree,'TexNoise',-907,-188)
    wire(tex.outputs['Generated'],cloud.inputs['Vector'])
    cloud.inputs['Scale'].default_value=3.51
    cloud.inputs['Detail'].default_value=5.17
    cloud.inputs['Roughness'].default_value=.568
    pattern=math_node(tree,'MULTIPLY',cloud.outputs['Fac'],.237,-668,-217)
    gain=math_node(tree,'ADD',pattern,.564,-461,-219)
    k=math_node(tree,'MULTIPLY',profile,gain,-62,11)
    ray=node(tree,'LightPath',-251,-341)
    haze=math_node(tree,'MULTIPLY',ray.outputs['Is Camera Ray'],1.437,0,-204)
    field=math_node(tree,'ADD',k,haze,171,19)
    dome=node(tree,'Background',363,16)
    wire(field,dome.inputs['Strength'])
    dome.inputs[0].default_value=(.868,.905,1.,1.)
    output=node(tree,'OutputWorld',616,12)
    wire(dome.outputs[0],output.inputs['Surface'])
    scene.world=sky
    sun=bpy.data.objects['xl_sun'].data
    sun.energy=.218
    sun.color=(.978,.969,1.)
    sun.angle=.435
    scene.node_tree.nodes['Air'].inputs[2].default_value=(.668,.704,.84,1.)
    if 'AirDepth' in scene.node_tree.nodes:
        scene.node_tree.nodes['AirDepth'].inputs[1].default_value=247.
    scene.view_settings.look='AgX - Medium Low Contrast'
    scene.view_settings.exposure=1.063


def tint(tree,shader,colour,strength,mode='MIX'):
    socket=shader.inputs['Base Color']
    blend=node(tree,'MixRGB',shader.location.x-224,shader.location.y+389)
    blend.blend_type=mode
    if socket.is_linked:
        tree.links.new(socket.links[0].from_socket,blend.inputs[1])
    else:
        blend.inputs[1].default_value=socket.default_value
    blend.inputs[0].default_value=strength
    blend.inputs[2].default_value=(*colour,1.)
    tree.links.new(blend.outputs[0],socket)


def deciduous(tree):
    out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
    if not out.inputs[0].is_linked:
        return
    base=out.inputs[0].links[0].from_socket
    x,y=out.location
    out.location.x+=530
    geom=node(tree,'NewGeometry',x,y-405)
    cut=math_node(tree,'LESS_THAN',geom.outputs['Random Per Island'],.728,x+218,y-341)
    gone=node(tree,'BsdfTransparent',x,y-196)
    drop=node(tree,'MixShader',x+262,y)
    tree.links.new(cut,drop.inputs[0])
    tree.links.new(base,drop.inputs[1])
    tree.links.new(gone.outputs[0],drop.inputs[2])
    tree.links.new(drop.outputs[0],out.inputs[0])


def winter_beds(scene):
    """Reuse the positions on all sixteen planters. Change only this render.

    The older red flowerbed lives in a different collection. Its foreground
    baskets and the source nursery should keep the original colours.
    """
    import numpy as np
    swaps = {'scarlet':'viola', 'silver':'viola_lilac', 'ruby_flower':'viola'}
    planted = 0
    for name in ('viola', 'viola_lilac', *swaps):
        ob = scene.objects.get('xl_array_South_'+name)
        if not ob:
            continue
        mesh = ob.data
        pos = np.empty((len(mesh.vertices),3),dtype='f')
        mesh.vertices.foreach_get('co',pos.ravel())
        pots = pos[:,1] < -439.
        if name in swaps:
            if not pots.all():  # Early versions also had this species at ground level.
                continue
            tree = ob.modifiers['Point instances'].node_group
            info = next(n for n in tree.nodes if n.bl_idname=='GeometryNodeObjectInfo')
            info.inputs['Object'].default_value = bpy.data.objects['xl_'+swaps[name]]
        if not pots.any():
            continue
        scale = mesh.attributes['scale_xyz'].data
        sizes = np.empty_like(pos)
        scale.foreach_get('vector',sizes.ravel())
        sizes[pots] *= [1.17, 1.17, 1.23]
        scale.foreach_set('vector',sizes.ravel())
        mesh.update()
        planted += int(pots.sum())
    return planted


def season(scene):
    print("Potted pansies",winter_beds(scene),flush=True)
    # Choose by prototype so evergreen camphor and cedar retain their leaves.
    shed=set()
    keep=set()
    for mesh in bpy.data.meshes:
        if mesh.name.startswith(('xl_tree_','xl_maple_')):
            bank=keep if 'camphor' in mesh.name or 'cedar' in mesh.name else shed
            bank.update(t.name for t in mesh.materials if t)
    for mat in bpy.data.materials:
        if mat.library or not mat.use_nodes or not mat.name.startswith('xl_mat_'):
            continue
        tree=mat.node_tree
        b=next((n for n in tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not b:
            continue
        tag=mat.name[7:]
        if tag.startswith('leaf_') and tag!='leaf_gold':
            if mat.name in shed and mat.name not in keep:
                tint(tree,b,(.334,.133,.057),.653)
                deciduous(tree)
            else:
                tint(tree,b,(.784,.464,.496),.589,'MULTIPLY')
        if tag in ('lawn','grass','dry','woods','field','turf','turf_alt') or tag.startswith('tuft_'):
            tint(tree,b,(2.16,1.47,.62),.86,'MULTIPLY')
        if tag in ('avenue','asphalt','gate_wall','border','bush_hammer','plaza','stone_path'):
            road=tag in ('avenue','asphalt')
            tint(tree,b,(.528,.541,.54) if road else (.96,.94,.99),.78,'MULTIPLY')
            b.inputs['Coat Weight'].default_value=.791 if road else .178
            b.inputs['Coat Roughness'].default_value=.222 if road else .354
    scene.cycles.transparent_max_bounces=24
    print('Winter: deciduous materials',len(shed-keep),'retained',len(keep),flush=True)

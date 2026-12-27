"""Single-library Gulou V pass. The input and all preceding versions stay read-only."""
import argparse
import hashlib
import json
from math import cos, pi, sin
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/d) for d in ('campus', 'study', 'court')]
from fabric import Parts
from model import uv0
import shoot
import north as entry

# Average colour multipliers (linear), local tint range, streak length, film roughness.
RESPONSE = {
    'brick': ((.89,.967,1.01), .29, .17, .53),
    'granite': ((.938,.932,.899), .245, .24, .46),
    'glaze': ((1.19,1.17,1.105), .292, .76, .29),
    'brass': ((1.04,.985,.87), .28, .16, .245),
    'terrazzo': ((.87,.899,.912), .117, .82, .255),
    'paint': ((.935,.96,.976), .105, .32, .625),
    'glass': ((.83,.971,1.046), .064, .115, .085),
    'rail': ((1.107,.951,.922), .154, .138, .226),
    'veneer': ((1.085,.94,.905), .152, .136, .255),
    'weave': ((.95,.975,.99), .135, .48, .74),
}


def shader(m, role):
    tree = m.node_tree
    bs = tree.nodes.get('Principled BSDF')
    if not bs:
        return
    if 'craft05' in m:
        raise ValueError('Already finished: '+m.name)
    tint, span, scale, polish = RESPONSE[role]
    if m.name == 'gulou_mat_north_dado_01':
        tint = (.99,.734,.748)
    if m.name in ('gulou_mat_chapel_red_01','gulou_mat_chapel_panel_01','gulou_mat_chapel_rail_01'):
        tint = (1.95,.79,.73)
    if m.name == 'gulou_mat_red_01':
        tint = (1,1,1)
    m.diffuse_color = tuple(min(1,a*b) for a,b in zip(m.diffuse_color,tint))+(m.diffuse_color[3],)
    m['craft05'] = role
    # Share the underlying packed maps and older bump/roughness stacks intact.
    create, link = tree.nodes.new, tree.links.new

    def node(kind,x,y):
        n = create('ShaderNode'+kind)
        n.location = (x,y)
        n.label = 'V / '+role
        return n

    co = node('TexCoord',-1300,-1780)
    v = node('VectorMath',-1080,-1780)
    v.operation = 'MULTIPLY'
    v.inputs[1].default_value = (1.,1.,scale) if role!='rail' else (.15,1.,1.)
    link(co.outputs['Object'],v.inputs[0])
    n = node('TexNoise',-860,-1780)
    link(v.outputs[0],n.inputs[0])
    n.inputs['Scale'].default_value = 1.39 if role in ('brick','glaze','granite','paint') else 6.9
    n.inputs['Detail'].default_value = 3.2
    n.inputs['Distortion'].default_value = .135
    ramp = node('ValToRGB',-598,-1750)
    link(n.outputs[0],ramp.inputs[0])
    for e,s,p in zip(ramp.color_ramp.elements,(-1,1),(.27,.73)):
        e.position = p
        e.color = tuple(t*(1+s*span) for t in tint)+(1,)
    mix = node('MixRGB',-270,-1660)
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1.
    colour = bs.inputs['Base Color']
    if colour.is_linked:
        link(colour.links[0].from_socket,mix.inputs[1])
    else:
        mix.inputs[1].default_value = colour.default_value
    link(ramp.outputs[0],mix.inputs[2])
    link(mix.outputs[0],colour)
    rough = bs.inputs['Roughness']
    wet = node('MixRGB',-270,-1960)
    wet.inputs[0].default_value = .27
    if rough.is_linked:
        link(rough.links[0].from_socket,wet.inputs[1])
    else:
        wet.inputs[1].default_value = (rough.default_value,)*3+(1,)
    wet.inputs[2].default_value = (polish,)*3+(1,)
    link(wet.outputs[0],rough)
    if role in ('rail','veneer','glass','glaze','brass'):
        bs.inputs['Coat Roughness'].default_value = polish
        bs.inputs['Coat Weight'].default_value = .47 if role=='glass' else .295
    if role=='weave':
        bs.inputs['Sheen Weight'].default_value = .34


def palette():
    materials = {}
    for k,hexcolour,r in (
        ('stone','ac9d84',.71),('lime','d7cfb7',.76),('joint','948777',.72),
        ('brick_a','65594c',.8),('brick_b','786a5a',.79),('brick_c','62564c',.84),
        ('brick_d','554f48',.75),('tile','65645f',.38),('ridge','827e72',.42),
        ('wood','5e2922',.36),('oak','874c38',.31),('gold','c39151',.27),
        ('brass','725332',.34),('bronze','583f30',.37),('iron','413e36',.51),
        ('paper','d3c8af',.73),('velvet','41534b',.74)):
        m = bpy.data.materials.new('gulou_mat_patina_'+k+'_05')
        m.diffuse_color = tuple((v/255)**2.2 for v in bytes.fromhex(hexcolour))+(1,)
        m.use_nodes = True
        bs = m.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value = m.diffuse_color
        bs.inputs['Roughness'].default_value = r
        if k in ('gold','brass','bronze','iron'):
            bs.inputs['Metallic'].default_value = .715
        role = ('brick' if k.startswith('brick') else
                {'wood':'veneer','oak':'rail','stone':'granite','ridge':'glaze','tile':'glaze',
                 'iron':'brass','bronze':'brass','gold':'brass','brass':'brass','velvet':'weave'}.get(k,'paint'))
        shader(m,role)
        materials[k] = m
    return materials


def crest():
    # Move only the two ends of the transverse ridge. Apply the same continuous
    # field across the tile/ridge/slate batches so their shared seams stay joined.
    moved = 0
    for o in bpy.context.scene.objects:
        if not o.name.startswith('gulou_bld_north_01_towerroof_'):
            continue
        world = o.matrix_world.copy()
        local = world.inverted()
        def falloff(t):
            t = min(1,max(0,t))
            return t*t*(3-2*t)
        for v in o.data.vertices:
            pt = world @ v.co
            if pt.z<=28.41 or abs(pt.x)<=1.35 or abs(pt.y+6.69)>=1.77:
                continue
            t = falloff((pt.z-28.41)/1.51)*falloff((abs(pt.x)-1.35)/1.085)
            t *= falloff((1.77-abs(pt.y+6.69))/1.21)
            pt.x += (.365 if pt.x>0 else -.365)*t
            v.co = local @ pt
            moved += 1
        o.data.update()
    if not moved:
        raise ValueError('No transverse ridge')
    return dict(moved_vertices=moved,max_each_side_m=.365)


def masonry(g):
    rng = Random(1921)
    # Retain the open axial view. Lower wall wainscot returns at the corridor,
    # in small separate courses with pale mortar. All dimensions in metres.
    for d in (-1,1):
        for sign,y,a,b in ((1,1.359,1.064,5.686),(-1,-2.199,2.339,5.794)):
            g.box('joint',d*(a+b)/2,y,1.664,b-a,.025,1.048)
            for row in range(7):
                x = a
                while x < b-.01:
                    w = min(b-x, .263 if row%2 and x==a else .532)
                    if b-x-w<.107:
                        w = b-x
                    g.box(rng.choice(['brick_a','brick_b','brick_c','brick_d']),d*(x+.5*w),
                          y-sign*.014,1.217+.149*row,w-.01,.021,.138)
                    x += w
            g.box('stone',d*(a+b)/2,y,2.198,b-a,.076,.043)
        # Picked stone joints under the two side lights.
        for i in range(1,5):
            g.box('joint',d*1.857,-11.882,1.072+i*.179,.884,.009,.006)
        for i in range(5):
            g.box('joint',d*(1.857+.143*(-1)**i),-11.882,1.161+i*.179,.005,.009,.171)
        # Mortar joints and a double drip groove on the masonry returns.
        for i in range(6):
            for face in (-1,1):
                x = d*3.046+face*.152
                g.box('joint',x,-13.011,.151+i*.158,.006,2.084,.008)
                for j in range(3):
                    g.box('joint',x,-13.706+j*.544+.21*(i%2),.229+i*.158,.006,.009,.151)
        for x in (.137,.153):
            g.box('joint',d*(3.046-x),-13.012,1.09,.006,2.082,.013)
        # Small downturned brackets, three tongue layers under each reveal.
        for x in (1.236,2.488):
            for dx in (-.165,.165):
                for j in range(3):
                    g.box('stone',d*x+dx,-12.163-j*.019,4.063+j*.041,.059,.093+j*.03,.042)
        # Inside the porch, return of the stem plates and plaque backing.
        for y in (-4.397,-8.944):
            for side in (-1,1):
                for z in (1.76,3.704):
                    g.rod('brass',(d*2.39+side*.138,y-.193,z),
                          (d*2.39+side*.138,y-.209,z),.013,.73,10)
            for z in (1.352,1.398):
                g.box('wood',d*2.39,y,z,.41,.409,.027)
        for z in (3.461,3.981):
            for dx in (-.061,.061):
                g.rod('gold',(d*(.992+dx),-2.663,z),(d*(.992+dx),-2.68,z),.012,.68,8)
    # Four separately turned clay ridges receive bead bands where caps lap.
    for j in range(4):
        a = j*pi/2
        def pos(u,v,z):
            return u*cos(a)+v*sin(a),-6.69+u*sin(a)-v*cos(a),z
        for x in (-1,1):
            for i in range(1,10):
                f = i/10
                u,v = x*3.065*f,2.759+.429*f
                z = 30.206-3.146*f
                g.rod('ridge',pos(u-.024*x,v,z+.026),pos(u+.024*x,v,z-.026),.153,n=10)
        for i in range(-21,22):
            x = i*.275
            z = 25.435+.731*abs(x/6.35)**8
            g.rod('tile',pos(x,6.31,z),pos(x,6.388,z),.078,.89,10)
            g.rod('ridge',pos(x,6.382,z),pos(x,6.395,z),.044,.74,8)


def build(source, dest, key):
    path, target = source/(key+'.blend'), dest/(key+'.blend')
    report_path = dest/(key+'-craft.json')
    dest.mkdir(parents=True,exist_ok=True)
    if target.exists() or report_path.exists():
        raise FileExistsError(target)
    scene = shoot.load(path)
    if bpy.data.libraries or 'edition05' in scene:
        raise ValueError('Expected a standalone fourth-pass library')
    cameras = {c.name:shoot.pose(c) for c in scene.objects if c.type=='CAMERA'}
    collections = sorted(c.name for c in bpy.data.collections)
    original = {o.name for o in scene.objects}
    for m in list(bpy.data.materials):
        if m.get('study03') in RESPONSE and m.use_nodes and m.users:
            shader(m,m['study03'])
    p = palette()
    result = {}
    if key=='north':
        result['crest'] = crest()
        g = Parts()
        masonry(g)
        layers = [(key,g,'North | Interior',0,1)]
    else:
        from craft_detail import geometry
        layers = geometry(key)
    names = []
    for label,g,col,angle,scale in layers:
        name = 'gulou_bld_'+label+'_patina_05'
        mesh = g.mesh(name,p)
        if angle or scale!=1:
            mesh.transform(Matrix.Rotation(angle,4,'Z') @ Matrix.Scale(scale,4))
        uv0(mesh)
        ob = bpy.data.objects.new(name,mesh)
        bpy.data.collections[col].objects.link(ob)
        names.append(name)
    scene['edition05'] = 'Gulou 05 | Estimated detailing, not surveyed.'
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
    scene = shoot.load(target)
    if original-set(scene.objects.keys()) or collections!=sorted(c.name for c in bpy.data.collections):
        raise ValueError('Collection or object drift')
    if cameras!={c.name:shoot.pose(c) for c in scene.objects if c.type=='CAMERA'}:
        raise ValueError('Camera drift')
    if key=='north':
        result['probes'] = entry.verify()
    sizes = {}
    for name in names:
        mesh = bpy.data.objects[name].data
        count = sum(t.area<1.e-10 for t in mesh.loop_triangles)
        if not mesh.uv_layers.get('UV0') or count:
            raise ValueError((name,count))
        sizes[name] = len(mesh.loop_triangles)
    finishes = {m.name:m['craft05'] for m in bpy.data.materials if 'craft05' in m}
    result.update(source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                  sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                  base_triangles=sizes, cameras=list(cameras), finishes=finishes)
    with report_path.open('x') as stream:
        json.dump(result,stream,indent=2)
        stream.write('\n')


if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('key',choices=['north','hall','west','east','museum','quads'])
    args = p.parse_args()
    build(args.source.resolve(),args.dest.resolve(),args.key)

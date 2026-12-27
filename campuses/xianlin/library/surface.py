"""In-file, metre-scaled shader networks. No photo pixels are embedded."""
import bpy
from model import MATERIALS


def tone(code):
    return tuple((x/255)**2.2 for x in bytes.fromhex(code))+(1.,)


def finish(key,hexcode,rough=.47,metal=0.,var=0.,grain=1.6,glaze=0.,lamp=0.):
    m = bpy.data.materials.new('xianlin_mat_duxia_'+key+'_01')
    MATERIALS[key] = m
    m.use_nodes = True
    tree = m.node_tree
    def node(kind,x,y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = x,y
        return n
    link = tree.links.new
    base = tone(hexcode)
    m.diffuse_color = base[:3]+(1-glaze,)
    m.roughness, m.metallic = rough,metal
    bs = tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = base
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    if var:
        source = node('TexCoord',-1490,-70).outputs['Object']
        if key in ('oak','walnut','lightwood','ash','copper','vein','honey','latte'):
            mul = node('VectorMath',-1280,-70)
            mul.operation = 'MULTIPLY'
            mul.inputs[1].default_value = (.21,1.,8.)
            if key=='vein':
                mul.inputs[1].default_value = (1.8,1.,1.15)
            link(source,mul.inputs[0])
            source = mul.outputs[0]
        n = node('TexNoise',-1030,-25)
        n.inputs['Scale'].default_value = grain
        n.inputs['Distortion'].default_value = .87 if key=='vein' else .26
        n.inputs['Detail'].default_value = 5.35
        n.inputs['Roughness'].default_value = .685
        link(source,n.inputs['Vector'])
        ramp = node('ValToRGB',-785,92)
        for e,d in zip(ramp.color_ramp.elements,(-1,1)):
            e.position = .5+d*.165
            e.color = tuple(min(1,t*(1+d*var)) for t in base[:3])+(1,)
        link(n.outputs[0],ramp.inputs[0])
        colour = ramp.outputs[0]
        if key in ('ashlar','limestone','tile'):
            brick = node('TexBrick',-780,-460)
            brick.offset = 0.
            link(node('TexCoord',-1020,-465).outputs['UV'],brick.inputs['Vector'])
            for field,value in {'Color1':(1.,1.,1.,1.),'Color2':(.814,.804,.795,1),
                                'Mortar':(.44,.42,.39,1.),'Scale':1.,'Mortar Size':.004,
                                'Mortar Smooth':.0012,'Brick Width':1.15,'Row Height':.63 if key!='tile' else 1.15}.items():
                brick.inputs[field].default_value = value
            mix = node('MixRGB',-420,210)
            mix.blend_type = 'MULTIPLY'
            mix.inputs[0].default_value = 1
            link(colour,mix.inputs[1])
            link(brick.outputs[0],mix.inputs[2])
            colour = mix.outputs[0]
        link(colour,bs.inputs['Base Color'])
        grit = node('TexNoise',-750,-920)
        grit.inputs['Scale'].default_value = 63
        grit.inputs['Detail'].default_value = 2.4
        link(source,grit.inputs['Vector'])
        bump = node('Bump',-390,-660)
        bump.inputs['Strength'].default_value = .17
        bump.inputs['Distance'].default_value = .0012 if rough>.28 else .00018
        link(grit.outputs[0],bump.inputs['Height'])
        link(bump.outputs[0],bs.inputs['Normal'])
    if lamp:
        bs.inputs['Emission Color'].default_value = base
        bs.inputs['Emission Strength'].default_value = lamp
        m.cycles.emission_sampling = 'NONE'
    if glaze:
        glass = node('BsdfTransparent',55,-220)
        mix = node('MixShader',390,170)
        mix.inputs[0].default_value = glaze
        link(bs.outputs[0],mix.inputs[1])
        link(glass.outputs[0],mix.inputs[2])
        out = tree.nodes['Material Output']
        out.location.x = 640
        link(mix.outputs[0],out.inputs['Surface'])


def palette():
    for args in (
        ('ashlar','757a7d',.62,0,.19),('limestone','d6d0bf',.57,0,.13),
        ('cap','838380',.56,.09,.12),('sill','858891',.67,.14,.16),
        ('tile','c9c1ae',.118,.08,.095,3.),('slate','6d6e72',.74,0,.26),
        ('paving','9f9d97',.59,0,.25,2.3),('roof','a8a6a0',.67,0,.15),
        ('black','22242a',.175,.13,.23,8.),('vein','d5d2c6',.194,.041,.255,1.38),
        ('oak','784b32',.41,0,.39,4.),('walnut','562d20',.42,0,.45,3.),
        ('honey','c08453',.43,0,.28,5.),('lightwood','cb976e',.39,0,.21,3.),
        ('carpet','898e92',.78,0,.21,48.),('silver','b5b8bb',.33,.52),
        ('fin','9ca4aa',.345,.35),('foil','6b7579',.34,.56),
        ('charcoal','323638',.355,.6),('woodframe','732b25',.34,.37),
        ('clear','afcbce',.052,.92,0.,1.,.897),('window','43636e',.094,.93,0.,1.,.548),
        ('slit','4a6676',.102,.74,0.,1.,.442),('screen','253344',.16,.33),
        ('aqua','aecaca',.36),('white','e9e6de',.57),('ivory','e8dec7',.5),
        ('rust','cd5126',.59,0,.14,45.),('flax','c6a658',.5),('cover','688480',.54),
        ('ink','273c55',.45),('red','952c24',.56),('dust','78665b',.54),
        ('paper','ece5d7',.65),('leaf','49743d',.55),('leaf2','7ea14c',.52),
        ('light','fff5db',.34,0,0,1,0,6.),('strip','e3f1ff',.3,0,0,1,0,3.9),
        ('led','6da2b5',.46,0,0,1,0,.63)):
        finish(*args)

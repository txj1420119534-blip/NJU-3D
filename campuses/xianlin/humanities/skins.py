"""Faculty exteriors. Local X walks along a facade, local Y points indoors."""
import bpy
from kit import Kit, pigment, material

# The shared Kit gives one UV unit per two metres. Sizes below are in metres.
MASONRY = {
    'library_red': ('a65f47', .244, .075, .008),
    'purple_red': ('8a4439', .242, .068, .008),
    'coolbrick': ('77746d', .232, .067, .007),
    'cliff': ('85807a', .315, .085, .008),
    'gate': ('a9a7a0', .98, .57, .009),
    'tile': ('575451', .28, .39, .008),
}


class Courts(Kit):
    def surface(self, tag):
        if tag in self.materials:
            return self.materials[tag]
        if tag not in MASONRY:
            m = material(tag)
        else:
            rgb, w, h, gap = MASONRY[tag]
            c = pigment(rgb)
            m = bpy.data.materials.new('Baked colour')
            m.diffuse_color = c
            m.use_nodes = True
            tree = m.node_tree
            bs = tree.nodes['Principled BSDF']
            bs.inputs['Base Color'].default_value = c
            bs.inputs['Roughness'].default_value = .64
            uv = tree.nodes.new('ShaderNodeTexCoord')
            uv.location = (-1040, 30)
            brick = tree.nodes.new('ShaderNodeTexBrick')
            brick.location = (-805, 20)
            brick.offset = 0 if tag in ('gate','tile') else .5
            for name, value in (('Scale',2.), ('Brick Width',w), ('Row Height',h),
                                ('Mortar Size',gap*.5), ('Mortar Smooth',.25)):
                brick.inputs[name].default_value = value
            for key, value in (('Color1',.77),('Color2',1.18),('Mortar',.61)):
                brick.inputs[key].default_value = (*(ch*value for ch in c[:3]),1)
            tree.links.new(uv.outputs['UV'],brick.inputs[0])
            noise = tree.nodes.new('ShaderNodeTexNoise')
            noise.location = (-800,370)
            noise.inputs['Scale'].default_value = .74
            noise.inputs['Detail'].default_value = 6
            tree.links.new(uv.outputs['Object'],noise.inputs[0])
            tone = tree.nodes.new('ShaderNodeMixRGB')
            tone.location = (-510,168)
            tone.blend_type = 'OVERLAY'
            tone.inputs[0].default_value = .48
            tree.links.new(brick.outputs[0],tone.inputs[1])
            tree.links.new(noise.outputs[0],tone.inputs[2])
            tree.links.new(tone.outputs[0],bs.inputs['Base Color'])
            bump = tree.nodes.new('ShaderNodeBump')
            bump.location = (-270,-90)
            bump.invert = True
            bump.inputs['Distance'].default_value = .004
            bump.inputs['Strength'].default_value = .42
            tree.links.new(brick.outputs[1],bump.inputs['Height'])
            tree.links.new(bump.outputs[0],bs.inputs['Normal'])
        m.name = 'xl_mat_northcourt_'+tag+'_01'
        self.materials[tag] = m
        return m


# Storeys, storey pitch, bay rhythm, primary material, ground-floor risers,
# front ring's starting vertex for the entrance, relative location, clear width.
FAMILIES = {
    'archive':    (3, 4.5, 3.18, 'library_red', 11, 1, .65, 10.5),
    'network':    (3, 4.8, 4.8,  'purple_red',  8, 1, .27, 8.8),
    'foreign':    (4, 4.0, 4.08, 'coolbrick',   4, 4, .64, 12.3),
    'society':    (4, 4.2, 4.0,  'coolbrick',   2, 1, .48, 10.0),
    'letters':    (4, 4.1, 4.2,  'cliff',       3, 7, .43, 11.4),
    'journalism': (4, 4.4, 3.5,  'purple_red',  3, 5, .63, 9.0),
    'philosophy': (4, 4.1, 4.2,  'cliff',      10, 1, .43, 11.2),
    'government': (4, 4.1, 4.08, 'coolbrick',   5, 3, .51, 11.7),
    'astronomy':  (5, 4.1, 3.66, 'coolbrick',   3, 2, .50, 14.7),
    'history':    (4, 4.2, 4.0,  'coolbrick',   4, 0, .53, 11.0),
    'management': (4, 4.1, 4.05, 'cliff',       3, 1, .38, 10.1),
    'kuang':      (4, 4.1, 4.10, 'coolbrick',   3, 2, .52, 10.4),
}


def pane(g, start, w, z, h, colour, metal='darkmetal', seed=0, inset=.34, clear=False):
    """Recessed sash with blind and a visible reveal. Frame depths stay in metres."""
    x = start+w/2
    g.box('shadow',x,inset+.46,z,w+.024,.092,h)
    if not clear:
        curtain = ('curtain','cloth','blind','darkroom','coolroom','cloth','shadow')[seed%7]
        lift = (seed%4)*.09*h
        g.box(curtain,x,inset+.24,z+lift,w,.054,h-lift)
    g.box(colour,x,inset,z,w,.035,h)
    for u in (start+.035,start+w-.035):
        g.box(metal,u,inset-.025,z,.064,.104,h)
    count = max(2,round(w/1.16))
    for j in range(1,count):
        g.box(metal,start+j*w/count,inset-.04,z,.052,.116,h)
    for i in (.035, h*.69, h-.035):
        g.box(metal,x,inset-.046,z+i-.028,w,.104,.058)


def bay(g, family, level, index, w, floor, h, seed, wall, count, courtyard):
    """A contemporary brick bay, or one of the special screened / arcaded bays."""
    z = floor+h*level
    top = level==count-1
    rail = family in ('foreign','letters','philosophy')
    high = top and family in ('history','society','government','management','kuang')
    media = family=='journalism'
    ash = family=='archive'
    network = family=='network'
    colonnade = level==0 and (media or (family=='society' and count==3))
    space = w*(.94 if colonnade else .53 if media else .63 if high else
               .75 if ash else .81 if rail else .89 if network else .71)
    low = .08 if colonnade else .67 if high else .78 if rail else .95 if ash else .81
    clear = h-low-(.35 if colonnade else .39 if media else .81 if ash else .55)
    jamb = (w-space)/2
    if colonnade:
        g.box('coolbrick',0,.0,z,.57,.61,h)
        g.box('shadow',w/2,1.45,z,w,.46,h)
        pane(g, .06, w-.12, z+.04, h-.37, 'glass_shop', inset=1.21)
        g.box('pewter',w/2,.36,z+h-.28,w,2.04,.28)
        return
    if high:
        wall='library_red'
    if network and level:
        wall='darkmetal'
    if family=='astronomy' and level and index%5==4:
        wall='purple_red'
    face = -.19 if ash else -.023
    for x in (jamb/2, w-jamb/2):
        g.box(wall,x,face+.32,z,jamb,.64,h-.005)
    g.box(wall,w/2,.315,z,space,.68,low)
    g.box(wall,w/2,.315,z+low+clear,space,.68,h-low-clear)
    window,shift = space,jamb
    if rail and level:
        accent = min(1.02,space*.26)
        gr = .09 if index%2 else .115
        g.box('library_red',jamb+(accent*.5 if index%2 else space-accent*.5),
              .31,z+low,accent,.52,clear)
        window -= accent
        if index%2:
            shift += accent
        if not courtyard:
            g.box('aluminium',shift+window/2,.005,z+low+.76,window,.062,.046)
            for j in range(14):
                g.box('nickel',shift+(j+.5)*window/14,.008,z+low,.029,.038,.76)
        g.box('steel',w/2,gr-.14,z+low+clear-.12,space,.32,.12)
    glass = ('glass_shadow','glass_sage','glass_blue','glass_silver','glass_shadow')[seed%5]
    pane(g,shift,window,z+low,clear,glass,'aluminium' if ash else 'darkmetal',seed)
    g.box('rhyolite' if ash else 'steel',w/2,.16,z+low-.04,space+.04,.46,.07)
    if network and level:
        if top:
            g.box('steel',w/2,-.045,z,w,.12,h)
        n = max(1,round(w/(.30 if top else .61)))
        for i in range(n):
            g.box('steel',w*(i+.5)/n,-.27,z,.082,.40,h)
        g.box('nickel',w/2,-.43,z,w,.15,.096)
    elif family in ('management','government','history','kuang'):
        g.box('rust' if not high else 'steel',w/2,.012,z+.18,space,.156,.21)
        for j in range(4):
            g.box('aluminium',w/2,-.024,z+.413+.083*j,space,.14,.034)
        if not high:
            g.box('nickel',w/2,.066,z+low+clear-.13,space,.33,.12)
    elif family=='astronomy' and level:
        g.box('purple_red',w/2,-.063,z+.22,w,.23,.36)
        g.box('aluminium',w/2,-.17,z+.94,w,.069,.046)
        if not courtyard and (seed+index)%3==1:
            g.box('blind',.81,-.32,z+.24,.86,.49,.60)
            for j in range(5):
                g.box('steel',.81,-.572,z+.32+.098*j,.64,.047,.044)

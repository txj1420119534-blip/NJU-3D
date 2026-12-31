"""Colour carried by North's original UV maps and timber ramps.

Build a new material from the inherited albedo graph and the scanned
grain, roughness and normal group. All connections remain inspectable.
No destructive update, baking or dependency on an unpacked image.
"""
from bindery6 import Tree


# Original pigment fraction (linear RGB), roughness, varnish, grain,
# relief. Age and gloss are inferred, without a site reflectance survey.
LAYERS={
    'stone_01':(.68,.674,.022,.675,.65),
    'wood_01':(.55,.40,.182,.481,.71),
    'tile_01':(.51,.49,.172,.296,.41),
    'north_lime_01':(.56,.78,.009,.195,.233),
    'north_stone_01':(.713,.592,.081,.49,.553),
    'north_stone_flight_04':(.59,.58,.048,.44,.59),
    'north_oak_01':(.82,.397,.269,.519,.774),
    'north_oak_post_01':(.81,.373,.268,.488,.77),
    'north_rosewood_01':(.789,.334,.329,.452,.615),
    'north_veneer_01':(.81,.396,.264,.426,.663),
    'north_wood_dark_04':(.696,.416,.212,.471,.701),
    'north_wood_ink_04':(.658,.339,.278,.391,.645),
    'north_wood_red_04':(.667,.329,.326,.414,.773),
    'north_wood_rail_04':(.596,.286,.352,.438,.632)}
RECIPES={'gulou_mat_'+k:v for k,v in LAYERS.items()}


def undercoat(src,old):
    origin=src['gulou_origin']
    if old.name!=origin:raise ValueError(('Undercoat source',origin,old.name))
    fraction,rough,coat,grain,relief=RECIPES[origin]
    base,=[n for n in src.node_tree.nodes if n.type=='GROUP']
    m=old.copy()
    m.name='VI / Undercoat | '+origin.removeprefix('gulou_mat_')
    for k in ('gulou_origin','gulou_finish','gulou_sheltered','gulou_from_file'):
        if k in src:m[k]=src[k]
    m['gulou_colour_fraction']=fraction
    t=Tree.__new__(Tree)
    t.t=m.node_tree
    bs,=[n for n in t.t.nodes if n.type=='BSDF_PRINCIPLED']
    col=bs.inputs['Base Color']
    if not col.is_linked:raise ValueError('Unexpected flat source '+origin)
    pigment=col.links[0].from_socket
    if pigment.node.type not in ('VALTORGB','TEX_IMAGE','MIX_RGB'):raise ValueError(origin)
    if pigment.node.type=='TEX_IMAGE':
        if not pigment.node.image.packed_file:raise ValueError('Loose texture')
    # Keep exactly the upstream pigment graph. Do not duplicate the
    # source BSDF, normal or roughness branch.
    keep=set()
    def upstream(n):
        if n in keep:return
        keep.add(n)
        for s in n.inputs:
            for e in s.links:upstream(e.from_node)
    upstream(pigment.node)
    for n in list(t.t.nodes):
        if n not in keep:t.t.nodes.remove(n)
    ink=t.mix(src.diffuse_color[:3],pigment,fraction,'Original surface pigment')
    if origin=='gulou_mat_stone_01':
        # Additional dirt band at the stone base. The height datum of
        # the threshold is inherited from the source geometry.
        pos=t.node('NewGeometry','Position in metres').outputs['Position']
        height=t.split(pos)[2]
        op=t.math
        salt=t.node('TexNoise','Stone mottling')
        for k,v in [('Vector',pos),('Scale',4.47),('Detail',5.),('Roughness',.662)]:
            t.plug(v,salt.inputs[k])
        noise=op('SUBTRACT',salt.outputs[0],.5)
        band=op('SUBTRACT',op('SUBTRACT',1.73,height),op('MULTIPLY',noise,.967),'Stone foot')
        band=op('MULTIPLY',band,1.443)
        band.node.use_clamp=True
        tone=op('ADD',op('SUBTRACT',1.01,op('MULTIPLY',band,.217)),op('MULTIPLY',noise,.266))
        ink=t.vec('SCALE',ink,tone,'Damp course')
    g=t.node('Group','Grain and relief')
    g.node_tree=base.node_tree
    for k,v in [('Pigment',ink),('Grain',grain),('Relief',relief),('Roughness',rough),
                ('Varnish',coat),('Map scale',base.inputs['Map scale'].default_value)]:
        t.plug(v,g.inputs[k])
    t.plug(g.outputs[0],t.node('OutputMaterial','Surface').inputs[0])
    t.layout()
    g.width=276
    return m

def blue_brick(src,old):
    """A single bond. Retain exact 2048 px bed, normal and colour maps.

    The scan of a different bond cannot just be layered on this wall.
    Modulate fields of rain, fine texture and roughness in metres instead.
    """
    if old.name!='gulou_mat_brick_01':raise ValueError(old.name)
    m=old.copy()
    m.name='VI / Blue brick | North'
    for k in ('gulou_origin','gulou_finish','gulou_sheltered','gulou_from_file'):
        if k in src:m[k]=src[k]
    m['gulou_module']=(.44,.12)
    t=Tree.__new__(Tree)
    t.t=m.node_tree
    p,=[n for n in t.t.nodes if n.type=='BSDF_PRINCIPLED']
    maps=[n.image for n in t.t.nodes if n.type=='TEX_IMAGE']
    if len(maps)!=3 or any(i.size[0]!=2048 or not i.packed_file for i in maps):
        raise ValueError('Wrong bond')
    inputs=p.inputs
    rgb,r,n=(inputs[k].links[0].from_socket for k in ('Base Color','Roughness','Normal'))
    xyz=t.node('NewGeometry','World metres').outputs['Position']
    def noise(coord,scale,name):
        q=t.node('TexNoise',name)
        for k,v in [('Vector',coord),('Scale',scale),('Detail',3.7),('Roughness',.592)]:
            t.plug(v,q.inputs[k])
        return q.outputs['Fac']
    op=t.math
    moisture=noise(t.vec('MULTIPLY',xyz,(1.75,1.75,.41)),1.15,'Runoff across courses')
    dust=noise(xyz,125.2,'Fine surface')
    high=noise(xyz,82.6,'Mineral grains')
    patch=op('SUBTRACT',op('MULTIPLY',moisture,1.89),.451,'Blue-grey variation')
    patch.node.use_clamp=True
    tint=t.mix((.708,.716,.691),(1.283,1.248,1.213),patch,'Tone across bonds')
    ground=t.vec('MULTIPLY',tint,rgb,'Historic pigment')
    flake=op('ADD',op('MULTIPLY',dust,.312),.873)
    base=t.vec('SCALE',ground,flake,'Surface colour')
    micro=op('SUBTRACT',op('MULTIPLY',high,.218),.102)
    sheen=op('ADD',op('MULTIPLY',r,.918),micro,'Micro-roughness')
    edge=t.node('Bump','Chipped skin')
    for k,v in [('Height',dust),('Distance',.00091),('Strength',.37),('Normal',n)]:
        t.plug(v,edge.inputs[k])
    for k,v in [('Normal',edge.outputs[0]),('Roughness',sheen),('Base Color',base)]:
        t.plug(v,inputs[k])
    t.layout()
    return m

def plaster_soffit(m):
    """Paint only down-facing plaster under the 2nd floor.

    One mesh in north_wings.corridor spans slabs, miscellaneous trim and
    stair pieces. Its top and bottom must not share the same finish.
    """
    t=Tree.__new__(Tree)
    t.t=m.node_tree
    op=t.math
    g=t.node('NewGeometry','Base frame · metres')
    z=t.split(g.outputs['Position'])[2]
    nz=t.split(g.outputs['True Normal'])[2]
    height=op('LESS_THAN',op('ABSOLUTE',op('SUBTRACT',z,4.565-.212)),.016)
    mask=op('MULTIPLY',height,op('LESS_THAN',nz,-.88),'Underside of 2F')
    n=t.node('TexNoise','Limewash')
    for k,val in [('Vector',g.outputs['Position']),('Scale',39.1),('Detail',4.2),('Roughness',.641)]:
        t.plug(val,n.inputs[k])
    mud=n.outputs[0]
    pigment=t.mix((.573,.516,.429),(.824,.778,.692),mud,'Plaster')
    b=t.node('Bump','Fine plaster')
    for k,val in [('Height',mud),('Strength',.226),('Distance',.00068)]:t.plug(val,b.inputs[k])
    p=t.node('BsdfPrincipled','Lime paint · overhead')
    for k,val in [('Base Color',pigment),('Normal',b.outputs[0]),('Roughness',.851)]:
        t.plug(val,p.inputs[k])
    out,=[j for j in t.t.nodes if j.type=='OUTPUT_MATERIAL']
    prev=out.inputs[0].links[0].from_socket
    mix=t.node('MixShader','Preserve all other stone')
    for i,v in enumerate((mask,prev,p.outputs[0])):t.plug(v,mix.inputs[i])
    t.plug(mix.outputs[0],out.inputs[0])
    m['gulou_soffit_z']=4.353
    t.layout()
    return m


def gilt(src):
    """Letter brush marks and a sparse patina, distinct from ironwork."""
    m=src.copy()
    m.name='VI / Gilding | North'
    t=Tree.__new__(Tree)
    t.t=m.node_tree
    t.t.nodes.clear()
    op=t.math
    point=t.node('TexCoord','Local timber frame').outputs['Object']
    def noise(x,f,d,name):
        n=t.node('TexNoise',name)
        for k,v in [('Vector',x),('Scale',f),('Detail',d),('Roughness',.583)]:t.plug(v,n.inputs[k])
        return n.outputs['Fac']
    stroke=noise(t.vec('MULTIPLY',point,(371.,168.,57.)),1.,2.16,'Brush')
    leaf=noise(point,147.,2.29,'Leaf joints')
    age=noise(point,15.351,4.82,'Oxide')
    pit=op('MULTIPLY',op('SUBTRACT',age,.615),6.3)
    pit.node.use_clamp=True
    raw=t.mix((.512,.207,.053),(.913,.543,.157),stroke,'Gold leaf')
    col=t.mix(raw,(.286,.144,.055),op('MULTIPLY',pit,.764),'Slight tarnish')
    rough=op('ADD',op('ADD',.234,op('MULTIPLY',leaf,.216)),op('MULTIPLY',pit,.142))
    b=t.node('Bump','Gilding')
    for k,v in [('Height',stroke),('Distance',.000106),('Strength',.3)]:t.plug(v,b.inputs[k])
    p=t.node('BsdfPrincipled','Gold over lacquer')
    for k,v in [('Base Color',col),('Metallic',.659),('Normal',b.outputs[0]),('Roughness',rough),
                ('Coat Weight',.164),('Coat Roughness',.229)]:
        t.plug(v,p.inputs[k])
    t.plug(p.outputs[0],t.node('OutputMaterial','Surface').inputs[0])
    t.layout()
    return m

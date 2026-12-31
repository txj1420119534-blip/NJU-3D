"""Camera-distance surfaces for the North gable in metres, Blender 4.5.

These layers are interpretations. The coloured archive photograph does
not establish a particular glaze formulation or the actual substrate of
the folded star. Nothing here replaces the verified 06 or 05 meshes.
"""
import laps6
from fossil6 import Paint
from bindery6 import linear

PALETTE={
    'tile':'585a5f','ridge':'52575c','slate':'4c4e51','old_slate':'4e5255',
    'ridge_lip':'747575','ridge_body':'464d53','ridge_chip':'939088',
    'enamel_star':'cf1823','enamel_star_dim':'b31220','enamel_star_edge':'da2325',
    'star_clasp':'6a1625','brass':'b57936','wood':'603320'}
CREASE='VI_seam_m'


class Coat(Paint):
    def __init__(self,kind):
        self.base=PALETTE[kind]
        super().__init__(kind,self.base)
        self.m.name='VI / Roof | '+kind
        self.m['crown_finish']=kind
        self.geo=self.pos.node
        self.pos=self.node('TexCoord','Local metres').outputs['Object']
        self.piece=self.geo.outputs['Random Per Island']

    def bias(self,x,lo,hi):
        return self.math('ADD',lo,self.math('MULTIPLY',x,hi-lo))

    def product(self,*values):
        a=values[0]
        for b in values[1:]:a=self.math('MULTIPLY',a,b)
        return a

    def film(self,color,rough,metal,coat,top,normal,under=None):
        p=self.node('BsdfPrincipled','Kiln · surface')
        if self.m['crown_finish'] in ('tile','ridge','slate','old_slate','ridge_lip','ridge_chip','ridge_body'):
            self.plug(.325,p.inputs['Specular IOR Level'])
        for name,val in [('Base Color',color),('Roughness',rough),('Metallic',metal),
            ('Coat Weight',coat),('Coat Roughness',top),('Coat IOR',1.483),
            ('Normal',normal),('Coat Normal',normal if under is None else under)]:
            self.plug(val,p.inputs[name])
        self.plug(p.outputs[0],self.node('OutputMaterial','To camera').inputs[0])
        self.layout()
        for n in self.t.nodes:
            if n.type in ('VALTORGB','MAP_RANGE'):n.width=247.
        return self.m

    def worn(self,spread,label):
        ao=self.node('AmbientOcclusion',label)
        ao.samples=3
        ao.only_local=False
        self.plug(spread,ao.inputs['Distance'])
        return self.math('SUBTRACT',1.,ao.outputs['AO'])


def ceramic(kind):
    p=Coat(kind)
    op,v,scale,mul=p.math,p.vec,p.bias,p.product
    drift=p.field(2.3,3.6,.708,'Rain exposure',v('MULTIPLY',p.pos,(1.7,1.64,.55)),.196)
    salt=p.field(19.6,4.8,.65,'Salt and clouding',distort=.148)
    grit=p.field(248.,2.13,.537,'Fired clay pores')
    z=v('DOT_PRODUCT',p.geo.outputs['True Normal'],(0,0,1),'Skyward')
    top=p.levels(z,-.11,.83)
    trapped=p.worn(.072,'Dust at overlaps')
    # Coherent stoneware colour across any number of adjacent polygons.
    batch=scale(p.piece,.76,1.216)
    old=op('ADD',mul(trapped,.24),mul(top,.187))
    patina=p.levels(op('ADD',op('ADD',mul(.43,drift),mul(.57,salt)),old),.779,.853)
    granules=p.levels(grit,.61,.72)
    milky=op('ADD',op('ADD',mul(.45,salt),mul(.36,drift)),mul(.19,grit))
    amount=mul(batch,scale(milky,.13,1.88),scale(trapped,1.,.639))
    # A long pipe in the source geometry contains many lapped pieces.
    # The reconstructed course field separates them without adding joints
    # to e.g. the lower drip relief, where the loft test fails.
    lip=0.
    if kind in laps6.KINDS:
        tag=p.node('Attribute','Burn, phase, present')
        tag.attribute_name=laps6.FIELD
        burn,phase,present=p.split(tag.outputs['Vector'])
        lot=op('ADD',1.,mul(present,scale(burn,-.54,.62)))
        bottom=mul(present,p.levels(phase,.933,.997))
        topedge=mul(present,p.levels(phase,.131,.013))
        lip=mul(bottom,scale(salt,.35,1.16))
        amount=mul(amount,lot,scale(topedge,1.,.385))
    pig=v('SCALE',linear(p.base),amount,'Individual firing')
    if kind in laps6.KINDS:
        pig=p.mix(pig,linear('a89e8a'),mul(lip,.217),'Clay at the lower edge')
    pig=p.mix(pig,linear('7b7652'),mul(patina,.619),'Weathered crown')
    pig=p.mix(pig,linear('b1a587'),mul(granules,.14),'Clay inclusions')
    wear=p.levels(op('ADD',op('ADD',salt,mul(.21,drift)),mul(.165,old)),.508,.78)
    # The top layer is polished in places, with discontinuous thin deposits.
    softened=p.node('Bevel','Worn edges')
    softened.samples=4
    p.plug(.00175 if kind in ('tile','ridge_lip','ridge_chip') else .0026,softened.inputs['Radius'])
    cloud=p.relief(salt,.0034,.47,'Fine glaze ripples',softened.outputs[0])
    h=op('ADD',grit,mul(.31,patina))
    norm=p.relief(h,.00095,.57,'Exposed clay',cloud)
    rough=scale(wear,.354,.714)
    coat=scale(wear,.156,.024)
    return p.film(pig,rough,.014,coat,scale(wear,.228,.529),norm,cloud)


def scarlet(kind,panels):
    p=Coat(kind)
    op,v,scale,mul=p.math,p.vec,p.bias,p.product
    # Vertically dragged fine colour fluctuations, interrupted near folded
    # edges by the actual distances to the three seams, in object metres.
    runs=p.field(8.86,4.2,.646,'Water marks',v('MULTIPLY',p.pos,(3.37,2.91,.48)),.243)
    fleck=p.field(53.,4.2,.58,'Baked pigment',distort=.397)
    orange=p.field(362.,2.59,.52,'Orange peel')
    roll=p.field(4.6,3.6,.558,'Folded metal')
    grit=p.levels(orange,.659,.76)
    if panels:
        n=p.node('Attribute','Rim, ridge, valley')
        n.attribute_name=CREASE
        rim,high,low=p.split(n.outputs['Vector'])
        lo=p.levels(low,.06,.002)
        hi=p.levels(high,.043,.004)
        lip=p.levels(rim,.036,.0026)
        metal=p.levels(op('ADD',op('ADD',mul(.63,fleck),mul(.37,runs)),mul(lip,.247)),.887,.929)
        shade=scale(mul(lo,scale(runs,.48,1.25)),1.,.529)
        fade=scale(mul(hi,scale(fleck,.42,1.1)),1.,1.232)
        brightness=mul(shade,fade,scale(lip,1.,.756))
    else:
        metal=p.levels(op('ADD',mul(.69,fleck),mul(.31,runs)),.682,.761)
        brightness=scale(p.piece,.831,1.14)
    flow=op('ADD',mul(runs,.65),mul(fleck,.35))
    light=mul(brightness,scale(flow,.64,1.361),scale(orange,.78,1.22))
    col=v('SCALE',linear(p.base),light,'Red lacquer')
    col=p.mix(col,linear('efaca5'),mul(.091,grit),'Speckled pigment')
    col=p.mix(col,linear('665553'),metal,'Exposed seam')
    shallow=p.relief(roll,.00386,.413,'Slight undulation')
    film=p.relief(orange,.000162,.68,'Top coat texture',shallow)
    varnish=scale(metal,.324,.013)
    gloss=op('ADD',scale(flow,.214,.494),mul(.132,metal))
    return p.film(col,gloss,scale(metal,.159,.727),varnish,scale(flow,.157,.356),film)


def screen(kind):
    p=Coat(kind)
    v,op,mul=p.vec,p.math,p.product
    wood=kind=='wood'
    axis=(.236,4.5,4.5) if wood else (2.16,2.11,.65)
    grain=p.field(31.,4.1,.62,'Horizontal fibres' if wood else 'Oxide',
                  v('MULTIPLY',p.pos,axis),.412)
    wash=p.field(6.3,3.3,.543,'Rain')
    comb=p.field(256.,2.68,.568,'Small pits')
    cavity=p.worn(.047,'Sheltered screen')
    shade=mul(p.bias(p.piece,.824,1.174),p.bias(cavity,1.,.498),
              p.bias(grain,.15,1.862),p.bias(wash,.625,1.394))
    body=v('SCALE',linear(p.base),shade,'Warm louvres')
    spot=p.levels(op('ADD',op('ADD',mul(.55,comb),mul(.45,grain)),mul(.19,cavity)),.704,.785)
    col=p.mix(body,linear('321f12' if wood else '566053'),spot,'Age on sheltered edges')
    norm=p.relief(grain,.0022,.528,'Roughened grain')
    norm=p.relief(comb,.00046,.459,'Surface pits',norm)
    return p.film(col,op('ADD',.36,mul(cavity,.305)),.013 if wood else .36,
                  .114 if wood else .172,.294,norm)


def recipe(name):
    if name.endswith('_brass'):return 'brass'
    if name.endswith('_wood'):return 'wood'
    for k in sorted(PALETTE,key=len,reverse=True):
        if '_'+k in name:return k
    raise ValueError('Unregistered finish '+name)


def material(kind,panels):
    if kind in ('wood','brass'):return screen(kind)
    if 'star' in kind:
        m=scarlet(kind,panels)
        if panels:m['seam_field']=CREASE
        return m
    return ceramic(kind)

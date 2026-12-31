"""Metric, self-contained Cycles shaders for the SW date study."""
import bpy
from bindery6 import Tree,linear


class Paint(Tree):
    def __init__(self,name,tone):
        self.m=bpy.data.materials.new('19 | '+name)
        self.m.use_nodes=True
        self.m.diffuse_color=(*linear(tone),1.)
        self.t=self.m.node_tree
        self.t.nodes.clear()
        self.pos=self.node('NewGeometry','Site metres').outputs['Position']

    def attr(self,key):
        n=self.node('Attribute',key)
        n.attribute_name=key
        return n.outputs['Fac']

    def field(self,s,detail=3.5,d=.562,name='Minerals',pos=None,distort=0.):
        n=self.node('TexNoise',name)
        for k,x in [('Vector',self.pos if pos is None else pos),('Scale',s),
                    ('Detail',detail),('Roughness',d),('Distortion',distort)]:
            self.plug(x,n.inputs[k])
        return n.outputs['Fac']

    def ramp(self,x,stops,name):
        r=self.node('ValToRGB',name)
        self.plug(x,r.inputs['Fac'])
        es=r.color_ramp.elements
        for i,(w,c) in enumerate(stops):
            a=es[i] if i<2 else es.new(w)
            a.position=w
            a.color=(*linear(c),1.)
        return r.outputs['Color']

    def levels(self,value,lo,hi):
        q=self.node('MapRange','Levels')
        q.clamp=True
        for k,v in [('Value',value),('From Min',lo),('From Max',hi)]:self.plug(v,q.inputs[k])
        return q.outputs['Result']

    def relief(self,h,scale,amount,label,base=None):
        b=self.node('Bump',label)
        for k,v in [('Height',h),('Strength',amount),('Distance',scale)]:self.plug(v,b.inputs[k])
        if base is not None:self.plug(base,b.inputs['Normal'])
        return b.outputs['Normal']

    def complete(self,tone,gloss,norm,trans=.0,coat=.0):
        p=self.node('BsdfPrincipled','Surface response')
        for k,v in [('Base Color',tone),('Roughness',gloss),('Normal',norm),
                    ('Coat Weight',coat),('Coat Roughness',.318)]:
            self.plug(v,p.inputs[k])
        view=p.outputs[0]
        if trans:
            leaf=self.node('BsdfTranslucent','Light through cells')
            self.plug(tone,leaf.inputs['Color'])
            self.plug(norm,leaf.inputs['Normal'])
            m=self.node('MixShader','Transmission')
            for k,v in enumerate([trans,view,leaf.outputs[0]]):self.plug(v,m.inputs[k])
            view=m.outputs[0]
        self.plug(view,self.node('OutputMaterial','To camera').inputs[0])
        self.layout()
        for n in self.t.nodes:
            if n.type in ('VALTORGB','MAP_RANGE'):n.width=240
        return self.m


def stone(name,base,tile=False,lower=False,ground=False):
    t=Paint(name,base)
    op,v=t.math,t.vec
    pores=t.field(639.,1.76,.562,'Mineral pores')
    grains=t.field(263.,2.86,.662,'Sand inclusions')
    chalk=t.field(47.6,4.8,.589,'Stone blooms',distort=.249)
    wash=t.field(6.41,4.2,.701,'Rain and age',v('MULTIPLY',t.pos,(1.54,1.49,.676)))
    value=t.attr('tool_patina')
    black=t.levels(pores,.623,.791)
    rusty=t.levels(grains,.623,.728)
    vein=t.levels(chalk,.29,.654)
    bg=v('MULTIPLY',linear(base),t.mix((.621,.587,.549),(1.198,1.203,1.236),vein,'Clouded stone'))
    col=t.mix(bg,linear('7e6246'),op('MULTIPLY',rusty,.34),'Ferrous specks')
    col=t.mix(col,linear('433e34'),op('MULTIPLY',black,.79),'Exposed grains')
    col=v('SCALE',col,op('ADD',.665,op('MULTIPLY',pores,.644)),'Crystalline grains')
    damp=t.levels(wash,.306,.665)
    wet=t.mix((.275,.268,.234) if lower else (.67,.65,.61),(1.211,1.21,1.18),damp,'Wetting')
    col=v('MULTIPLY',col,wet)
    # The darkening is local abrasion, not a painted numeral layer.
    mineral=t.mix((1.,1.,1.),(.098,.086,.071),value,'Stone weather at edges')
    col=v('MULTIPLY',col,mineral)
    # Patchy loss of pale surface binder on the rougher courses. The
    # exposed areas have both a colour and a change in actual relief.
    if lower:
        rills=t.field(18.21,5.3,.72,'Water channels',v('MULTIPLY',t.pos,(1.73,1.73,.72)),.43)
        w=op('ADD',op('MULTIPLY',rills,.63),op('MULTIPLY',wash,.37))
        stain=t.levels(op('ADD',w,op('MULTIPLY',grains,.182)),.604,.671)
        lime=t.levels(op('ADD',wash,op('MULTIPLY',pores,.235)),.603,.652)
        rich=v('MULTIPLY',col,(1.296,1.26,1.235))
        col=t.mix(col,rich,lime,'Salt deposits')
        col=t.mix(col,v('MULTIPLY',col,(.267,.287,.249)),stain,'Dark film')
        col=v('SCALE',col,.779)
        chalk=op('SUBTRACT',chalk,op('MULTIPLY',stain,.35))
    rough=op('ADD',.437 if tile else .56,op('MULTIPLY',grains,.425))
    if ground:
        # Local relief over the dressed and split stones of the lower
        # courses. The datum is the North plinth, independent of UVs.
        z=t.split(t.pos)[2]
        spot=t.field(57.43,2.81,.673,'Damp boundary',distort=.14)
        tide=op('ADD',z,op('MULTIPLY',wash,.347))
        flood=op('SUBTRACT',1.,t.levels(tide,.187,.459))
        cap=t.levels(op('ADD',w,op('MULTIPLY',spot,.293)),.568,.794)
        moss=op('MULTIPLY',flood,cap)
        col=t.mix(col,v('MULTIPLY',col,(.386,.451,.227)),flood,'Capillary darkening')
        col=t.mix(col,linear('3d4021'),op('MULTIPLY',moss,.671),'Growth in shade')
        ice=t.field(94.21,1.41,.684,'Chisel chatter',distort=.093)
        chipped=t.relief(ice,.00738,.725,'Split stone')
        medium=t.relief(chalk,.00571,.726,'Granular relief',chipped)
    else:
        medium=t.relief(chalk,.00418,.655,'Granular relief')
    fine=t.relief(op('SUBTRACT',grains,op('MULTIPLY',black,.393)),.00174,.648,'Coarse pores',medium)
    grit=t.relief(pores,.00029,.472,'Microscopic grains',fine)
    return t.complete(col,rough,grit,coat=.016 if tile else 0.)


def bark():
    t=Paint('Old vine · russet fissures','463823')
    v,op=t.vec,t.math
    uv=t.node('TexCoord','Bark chart').outputs['UV']
    chart=v('MULTIPLY',uv,(3.8,.582,1.))
    ribs=t.field(13.28,4.3,.68,'Long ridges',chart,.44)
    cut=t.field(48.,3.6,.65,'Wood grain',chart,.267)
    grit=t.field(424.,3.,.63,'Grains')
    patches=t.field(8.7,3.8,.645,'Lichen and sunlight')
    tone=t.ramp(ribs,[(.247,'170f0b'),(.731,'938675'),(.48,'4c402f'),(.626,'665d54')],'Aged bark')
    tone=t.mix(tone,linear('8b9260'),op('MULTIPLY',t.levels(patches,.53,.78),.31),'Moss')
    tone=v('SCALE',tone,op('ADD',.221,op('MULTIPLY',cut,1.569)))
    tone=v('SCALE',tone,op('ADD',.48,op('MULTIPLY',grit,.987)))
    norm=t.relief(ribs,.018,.952,'Weather cracks')
    norm=t.relief(cut,.00283,.758,'Grain',norm)
    norm=t.relief(grit,.000513,.43,'Pores',norm)
    return t.complete(tone,.852,norm)


def background(col):
    t=Paint('Distant leaf · '+col,col)
    light=t.field(14.7,2.53,.642,'Spots of light')
    haze=t.field(36.5,2.38,.563,'Translucent lamina')
    c=t.mix((.344,.442,.317),(1.753,1.38,1.578),t.levels(light,.277,.753),'Understory')
    tone=t.vec('MULTIPLY',linear(col),c)
    normal=t.relief(haze,.022,.737,'Gentle fold')
    return t.complete(tone,.61,normal,.318)


def leaf(name,col):
    t=Paint('Ivy · '+name,col)
    v,op=t.vec,t.math
    speck=t.field(296.,3.8,.64,'Cells')
    patches=t.field(44.1,4.6,.62,'Sun bleach')
    dust=t.field(829.,1.36,.61,'Wax')
    veins=t.attr('rachis')
    hue=t.mix((.423,.613,.447),(1.738,1.34,1.192),patches,'Tints')
    tone=v('MULTIPLY',hue,linear(col))
    tone=t.mix(tone,linear('a78726'),op('MULTIPLY',t.levels(speck,.665,.758),.651),'Pitting')
    tone=t.mix(tone,linear('afb468'),op('MULTIPLY',veins,.57),'Minor veins')
    h=op('ADD',op('MULTIPLY',speck,.622),op('MULTIPLY',veins,1.18))
    norm=t.relief(h,.00078,.405,'Living skin')
    norm=t.relief(dust,.00017,.177,'Cuticle',norm)
    return t.complete(tone,op('ADD',.413,op('MULTIPLY',dust,.454)),norm,.288,.024)

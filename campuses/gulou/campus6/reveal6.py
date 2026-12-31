"""Cycles retake at North Building. Control light spill and edit local finishes.

All positions use the original building-local frame. The thin, imperfect
window treatment is a straight-through coating model, not solid refraction.
Finish changes are deliberately limited to the South entrance assembly and
the vines of North Building. No new image sources or mesh edits.
"""
from collections import Counter

import bpy
from mathutils import Vector
import pull6
import undercoat6

ROOT='gulou_bld_north_02'
PANES='gulou_mat_north_lobby_panes_01'
FLOOR=('gulou_mat_north_cream_01','gulou_mat_north_ivory_01',
       'gulou_mat_north_jade_01','gulou_mat_north_rust_01')
LAMPS={
 # Width, height, W and aim (in local y/z). Small enough for the
 # opening above the sill, avoiding the outside of the drum walls.
 'Fanlight bounce':(2.158,1.624,93.,(0,1,-.293)),
 'Seminar daylight':(4.290,2.041,163.,(0,-1,-.472))}


def pane(src):
    """Two faces, each reflecting with Schlick's law at n=1.515."""
    m=bpy.data.materials.new('VI / Thin window | North')
    m.diffuse_color=(.094,.173,.18,.42)
    m.use_nodes=True
    t=m.node_tree
    t.nodes.clear()
    def node(k,label,x,y,w=171):
        n=t.nodes.new('ShaderNode'+k)
        n.label=n.name=label;n.width=w;n.location=(x,y)
        return n
    def put(value,dest):
        if isinstance(value,bpy.types.NodeSocket):t.links.new(value,dest)
        else:dest.default_value=value
    def calc(kind,label,a,b,x,y):
        n=node('Math',label,x,y)
        n.operation=kind
        put(a,n.inputs[0]);put(b,n.inputs[1])
        return n.outputs[0]
    geo=node('NewGeometry','Surface',-1510,280)
    v=node('VectorMath','Vertical traces',-1252,340)
    v.operation='MULTIPLY'
    put(geo.outputs['Position'],v.inputs[0]);put((4.4,4.4,.72),v.inputs[1])
    noise=node('TexNoise','Uneven polish',-1030,375)
    put(v.outputs[0],noise.inputs['Vector'])
    for name,value in [('Scale',1.52),('Detail',4.),('Roughness',.54)]:
        put(value,noise.inputs[name])
    bump=node('Bump','Minute waviness',-768,387)
    put(.21,bump.inputs['Strength']);put(.00084,bump.inputs['Distance'])
    put(noise.outputs['Fac'],bump.inputs['Height'])
    dot=node('VectorMath','Cosine',-758,75)
    dot.operation='DOT_PRODUCT'
    put(geo.outputs['Incoming'],dot.inputs[0]);put(geo.outputs['Normal'],dot.inputs[1])
    c=calc('ABSOLUTE','Two faces',dot.outputs['Value'],0,-538,58)
    angle=calc('SUBTRACT','Grazing',1.,c,-334,58)
    falloff=calc('POWER','Power 5',angle,5.,-119,58)
    f0=((1.515-1.)/(1.515+1.))**2
    r=calc('MULTIPLY','Range',falloff,1.-f0,84,58)
    f=calc('ADD','Fresnel',r,f0,295,58)
    smudge=calc('MULTIPLY','Bloom',noise.outputs['Fac'],.099,-561,531)
    rough=calc('ADD','Micro roughness',smudge,.028,-304,531)
    trans=node('BsdfTransparent','Green edge',277,-230,189)
    put((.742,.831,.813,1.),trans.inputs['Color'])
    reflect=node('BsdfAnisotropic','Silver reflection',270,575,197)
    put((.989,.991,.998,1.),reflect.inputs['Color'])
    put(rough,reflect.inputs['Roughness'])
    put(bump.outputs[0],reflect.inputs['Normal'])
    mix=node('MixShader','Thin pane',554,175)
    put(f,mix.inputs[0]);put(trans.outputs[0],mix.inputs[1]);put(reflect.outputs[0],mix.inputs[2])
    out=node('OutputMaterial','Window',792,175)
    put(mix.outputs[0],out.inputs['Surface'])
    m['gulou_origin']=src.name
    m['gulou_glass_ior']=1.515
    return m


def fanlight(src):
    m=pane(src)
    m.name='VI / Transom | North'
    # Higher tint through the double face. Keep the transom separate
    # from the many clear panes along the stairs and corridor.
    m.node_tree.nodes['Green edge'].inputs['Color'].default_value=(.55,.697,.691,1.)
    return m


def floor(src):
    # Preserve the colour pattern, bump and original tile separations.
    # Break up the second, polished lobe where the sunlight reflects.
    m=src.copy()
    m.name='VI / Terrazzo | '+src.name[16:]
    t=m.node_tree
    p,=[node for node in t.nodes if node.type=='BSDF_PRINCIPLED']
    for key,value in [('Roughness',.43),('Coat Weight',.122),('Coat Roughness',.284)]:
        dst=p.inputs[key]
        if dst.is_linked:
            # Reuse the material's original roughness variations.
            if key!='Roughness':raise ValueError(('Unexpected coating',src.name,key))
            old=dst.links[0].from_socket
            op=t.nodes.new('ShaderNodeMath')
            op.operation='MULTIPLY_ADD'
            op.name=op.label='Honed stone'
            op.location=p.location+Vector((-280,-556))
            op.inputs[1].default_value=.394
            op.inputs[2].default_value=.318
            t.links.new(old,op.inputs[0]);t.links.new(op.outputs[0],dst)
        else:dst.default_value=value
    m['gulou_origin']=src.name
    return m


def wax(src):
    m=src.copy()
    m.name='VI / Leaf | '+src.name[5:48]
    g,=[n for n in m.node_tree.nodes if n.type=='GROUP']
    for k,v in [('Roughness',.621),('Varnish',.019),('Relief',1.11)]:
        g.inputs[k].default_value=v
    return m


def controlled(sc,tower,finish=True,transom=True,hardware=False,study=False,heritage=False,paint=False):
    """Copy only affected links. Objects retain the original mesh pointer."""
    cache={}
    mats={}
    cols={}
    counts=Counter()
    adjusted={}
    targets={}
    def object_copy(x):
        if x in cache:return cache[x]
        copy=x
        if x.type=='LIGHT' and x.name in LAMPS:
            if x.data.type!='AREA':raise ValueError('Panel required')
            w,h,power,axis=LAMPS[x.name]
            copy=x.copy()
            lamp=copy.data=x.data.copy()
            lamp.shape='RECTANGLE';lamp.size=w;lamp.size_y=h;lamp.energy=power
            copy.rotation_euler=Vector(axis).to_track_quat('-Z','Y').to_euler()
            copy['gulou_source_watts']=x.data.energy
            copy['gulou_source_width']=x.data.size
            if x.name=='Fanlight bounce':
                # The panel used to stick through the solid walls at
                # both lower corners. Centre its entire span indoors.
                copy.location.y+=.266
                if transom:
                    copy.visible_glossy=False
                    copy.visible_transmission=False
            else:
                # A photographic fill used where the garden is missing.
                # Actual lighting at this window has not been measured.
                copy.visible_glossy=False
            adjusted[x.name]=dict(before=[x.data.size,x.data.size,x.data.energy],after=[w,h,power],
                position=list(copy.location),glossy=bool(copy.visible_glossy))
        if finish and x.type=='MESH':
            for i,slot in enumerate(x.material_slots):
                m=slot.material
                if not m:continue
                if hardware and x.name in pull6.PARTS:
                    if x.data.materials[i].name!=pull6.METAL:raise ValueError(x.name)
                    build=pull6.rubbed
                elif m.name==PANES:build=pane
                elif transom and x.name.endswith('tower_s_glass_tree') and m.name=='gulou_mat_glass_tree_01':
                    build=fanlight
                elif '_lobby_floor_' in x.name and m.name in FLOOR:build=floor
                elif m.get('gulou_finish')=='blade':build=wax
                elif heritage and m.get('gulou_origin') in undercoat6.RECIPES:
                    build=undercoat6.undercoat
                elif heritage and m.get('gulou_origin')=='gulou_mat_brick_01':
                    build=undercoat6.blue_brick
                elif paint and m.get('gulou_origin')=='gulou_mat_north_gold_04':
                    build=undercoat6.gilt
                else:continue
                if copy==x:copy=x.copy()
                if m not in mats:
                    if build==pull6.rubbed:mats[m]=build(m,study)
                    elif build in (undercoat6.undercoat,undercoat6.blue_brick):
                        mats[m]=build(m,x.data.materials[i])
                        if paint and m.get('gulou_origin')=='gulou_mat_north_stone_01':
                            undercoat6.plaster_soffit(mats[m])
                    else:mats[m]=build(m)
                    mats[m]['gulou_retake']=build.__name__
                target=copy.material_slots[i]
                target.link='OBJECT'
                target.material=mats[m]
                counts[build.__name__]+=1
                if build==pull6.rubbed:targets[x.name]=copy
            if copy.data!=x.data:raise ValueError('Changed mesh')
        cache[x]=copy
        return copy
    def walk(col):
        if col in cols:return cols[col]
        pending=[]
        for child in col.children:
            out=walk(child)
            if out!=child:pending.append(('children',child,out))
        for ob in col.objects:
            sub=object_copy(ob)
            if sub!=ob:pending.append(('objects',ob,sub))
        out=col
        if pending:
            out=col.copy()
            for attr,ob,copy in pending:
                group=getattr(out,attr)
                group.unlink(ob);group.link(copy)
        cols[col]=out
        return out
    before=tower.instance_collection
    after=walk(before)
    for src,new in cache.items():
        if src.parent and src.parent in cache and cache[src.parent]!=src.parent:
            if src==new:raise ValueError('Unexpected child '+src.name)
            new.parent=cache[src.parent]
    if len(after.all_objects)!=len(before.all_objects):raise ValueError('Changed tower count')
    if set(adjusted)!=set(LAMPS):raise ValueError('Fill lights')
    expected={'wax','pane','floor'}
    if transom:expected.add('fanlight')
    if heritage:expected.update(('undercoat','blue_brick'))
    if paint:
        if not any(m.get('gulou_soffit_z') for m in mats.values()):raise ValueError('Soffit')
        expected.add('gilt')
    heads=0
    if hardware:
        if finish:expected.add('rubbed')
        else:targets={x.name:x for x in after.all_objects if x.name in pull6.PARTS}
        heads=pull6.add_heads(after,targets)
    if finish and set(counts)!=expected:raise ValueError(('Partial binding',counts))
    if tower.library:
        new=tower.copy()
        sc.collection.objects.unlink(tower)
        sc.collection.objects.link(new)
        tower=new
    tower.instance_collection=after
    bpy.context.view_layer.update()
    notes=dict(slots=dict(counts),materials=len(mats),lights=adjusted,slotted_heads=heads)
    print('Retake',notes,flush=True)
    return tower,notes

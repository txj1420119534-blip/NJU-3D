"""Portable Blender 4.5 studio and node groups for the material tests.

The campus file is never appended or modified here. Its editable finish
variant is assembled by atelier6.py. Studio samples are in metres, the
same as the site. No units or map sizes depend on the size of the object.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import random
import sys
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
# Input scan, base colour (sRGB), grain weight, relief, roughness, coat.
# Only small surface statistics from the plaster enter the fired roof.
RECIPES={
    'masonry':('brick_wall_08','81786a',.95,.71,.77,0.),
    'fired':('granular_concrete','8d624e',.62,.36,.76,0.),
    'road':('asphalt_07','474749',.96,.68,.76,.075),
    'bark':('bark_platanus','8f825d',.64,.51,.84,0.),
    'wood':('fine_grained_wood','75341f',.72,1.2,.47,.18),
    'tile':('grey_plaster','454a50',.28,.33,.46,.21),
    'stone':('granular_concrete','a89f8f',.53,.44,.68,.013),
    'lime':('grey_plaster','aaa598',.65,.43,.81,0.),
    'stripe':('asphalt_07','dfb755',.27,.2,.49,.12),
    'blade':('blade','667b2c',1.,.83,.52,.059),
    'enamel':('grey_plaster','ba2524',.13,.15,.313,.34),
    'metal':('grey_plaster','706e6a',.18,.22,.37,.08)
}
E=(.98743,.15805,0.)
N=(-.15805,.98743,0.)
UP=(0.,0.,1.)


def digest(p):
    with p.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()


def linear(css):
    def channel(q):
        a=int(q,16)/255.
        return a/12.92 if a<.04045 else ((a+.055)/1.055)**2.4
    return tuple(channel(css[k:k+2]) for k in (0,2,4))


def image(key,path,colour=False):
    im=bpy.data.images.load(str(path),check_existing=False)
    im.name='G06_'+key
    im.colorspace_settings.name='sRGB' if colour else 'Non-Color'
    im.pack()
    if not im.packed_file:raise ValueError('Missing packed data '+key)
    im.filepath_raw='//Gulou-Surfaces/'+path.name
    im['gulou_source_sha256']=digest(path)
    return im


def sources(folder,stock):
    src=json.loads((HERE/'patina6.json').read_bytes())
    stats=json.loads((stock/'surface.json').read_bytes())
    if stats['source']!=digest(HERE/'patina6.json'):raise ValueError('Check the scan register')
    table={}
    for name,s in src.items():
        row=dict(metres=s['metres'][0],linear=stats['textures'][name]['linear'],
                 avg=stats['textures'][name]['rough'])
        if s['license']!='CC0-1.0':raise ValueError(name)
        for key,spec in s['files'].items():
            p=folder/spec['url'].split('/')[-1]
            if digest(p)!=spec['sha256']:raise ValueError(str(p))
            row[key]=image(name+'_'+key,p,key=='Diffuse')
            row[key]['gulou_source']=s['source']
        table[name]=row
    table['blade']={k:image('leaf_'+k,stock/('blade_'+k+'.png')) for k in ('anatomy','slope','speckle')}
    notes=bpy.data.texts.new('G06_sources.json')
    notes.write(json.dumps(dict(maps=src,leaves='Eight original generated G06 blade fields',
                                project='NJU-3D, Gulou 06'),ensure_ascii=False,indent=2))
    notes.use_fake_user=True
    return table


class Tree:
    def __init__(self,tag):
        self.t=bpy.data.node_groups.new('G06_surf_'+tag,'ShaderNodeTree')
        self.t['gulou_finish']=tag
        self.t.use_fake_user=True
        self.tag=tag

    def node(self,kind,label):
        n=self.t.nodes.new('ShaderNode'+kind if not kind.startswith('Node') else kind)
        n.label=label
        return n

    def plug(self,value,slot):
        if hasattr(value,'node'):self.t.links.new(value,slot)
        else:
            if slot.type in ('RGBA','VECTOR'):
                if isinstance(value,(int,float)):value=(value,)*3
                if slot.type=='RGBA':value=tuple(value[:3])+(1.,)
            slot.default_value=value

    def ports(self):
        key,css,k,scale,r,coat=RECIPES[self.tag]
        for name,value in [('Pigment',linear(css)),('Grain',k),('Relief',scale),
                           ('Roughness',r),('Varnish',coat),('Map scale',1.)]:
            item=self.t.interface.new_socket(name=name,in_out='INPUT',
                socket_type='NodeSocketColor' if name=='Pigment' else 'NodeSocketFloat')
            if name=='Pigment':item.default_value=(*value,1.)
            else:
                item.default_value=value
                item.min_value=.05 if name=='Map scale' else 0.
                item.max_value=8. if name=='Map scale' else 2. if name=='Relief' else 1.
        self.t.interface.new_socket(name='Surface',in_out='OUTPUT',socket_type='NodeSocketShader')
        self.g=self.node('NodeGroupInput','Pigment and finish').outputs
        self.out=self.node('NodeGroupOutput','To surface').inputs[0]
        self.geo=self.node('NewGeometry','Shading point')

    def math(self,op,a,b=0,name=''):
        n=self.node('Math',name or op.title());n.operation=op
        self.plug(a,n.inputs[0]);self.plug(b,n.inputs[1])
        return n.outputs[0]

    def vec(self,op,a,b=0,name=''):
        n=self.node('VectorMath',name or op.title());n.operation=op
        self.plug(a,n.inputs[0])
        if op!='NORMALIZE':
            self.plug(b,n.inputs['Scale'] if op=='SCALE' else n.inputs[1])
        return n.outputs['Value' if op in ('DOT_PRODUCT','LENGTH') else 'Vector']

    def split(self,value):
        n=self.node('SeparateXYZ','Split channels');self.plug(value,n.inputs[0])
        return n.outputs[:3]

    def combine(self,a,b,c=0):
        n=self.node('CombineXYZ','Combine channels')
        for k,v in enumerate((a,b,c)):self.plug(v,n.inputs[k])
        return n.outputs[0]

    def mix(self,a,b,f,label):
        n=self.node('MixRGB',label)
        for i,u in enumerate((f,a,b)):self.plug(u,n.inputs[i])
        return n.outputs[0]

    def tex(self,source,uv,name):
        n=self.node('TexImage',name);n.image=source
        n.extension='REPEAT'
        n.interpolation='Linear'
        self.plug(uv,n.inputs['Vector'])
        return n.outputs['Color']

    def layout(self):
        # Left to right dependency graph, no nodes on top of one another.
        depth={}
        def rank(n):
            if n not in depth:
                ins=[q.from_node for s in n.inputs for q in s.links]
                depth[n]=1+max((rank(x) for x in ins),default=-1)
            return depth[n]
        by=defaultdict(list)
        for node in self.t.nodes:by[rank(node)].append(node)
        for i,items in by.items():
            def height(n):
                if n.type=='BSDF_PRINCIPLED':return 800
                if n.type in ('TEX_IMAGE','TEX_NOISE'):return 500
                return 374
            y=sum(height(n) for n in items)*.5
            for node in items:
                node.width=254 if node.type in ('TEX_IMAGE','BSDF_PRINCIPLED') else 183
                node.location=((i-max(by))*352,y)
                node.select=False
                y-=height(node)

    def scanned(self,row):
        v,op,g=self.vec,self.math,self.g
        n=self.geo.outputs['Normal']
        pos=self.geo.outputs['Position']
        ex,ny,up=[op('ABSOLUTE',v('DOT_PRODUCT',n,x)) for x in (E,N,UP)]
        flat=op('GREATER_THAN',up,.59)
        sel=op('MAXIMUM',op('GREATER_THAN',ny,ex),flat)
        axis=self.mix(N,E,sel,'Course axis')
        high=self.mix(UP,N,flat,'Rise or depth')
        point=self.combine(v('DOT_PRODUCT',pos,axis),v('DOT_PRODUCT',pos,high))
        uv=v('SCALE',point,op('DIVIDE',g['Map scale'],row['metres']),'Metre grid')
        diff=self.tex(row['Diffuse'],uv,'sRGB reflectance')
        nm=self.tex(row['nor_gl'],uv,'Normal | +Y')
        rough=self.tex(row['Rough'],uv,'Linear roughness')
        ao=self.tex(row['AO'],uv,'Ambient cavities')
        normed=v('DIVIDE',diff,row['linear'],'Preserve site pigment')
        tint=self.mix(1,normed,g['Grain'],'Texture strength')
        cavities=self.mix(1,ao,.19 if self.tag!='stone' else .13,'Small cavities')
        colour=v('MULTIPLY',g['Pigment'],v('MULTIPLY',tint,cavities))
        slope=v('SUBTRACT',v('SCALE',nm,2),1)
        x,y,_=self.split(slope)
        ray=v('ADD',v('SCALE',axis,x),v('SCALE',high,y))
        sn=v('NORMALIZE',v('ADD',n,v('SCALE',ray,g['Relief'])),'Mapped normal')
        gloss=op('ADD',g['Roughness'],op('SUBTRACT',rough,row['avg']))
        return colour,sn,gloss

    def blade(self,row):
        v,op,g=self.vec,self.math,self.g
        coord=self.node('UVMap','Authored blade UV');coord.uv_map='Blade'
        island=self.geo.outputs['Random Per Island']
        num=op('MINIMUM',7,op('FLOOR',op('MULTIPLY',island,8)))
        offset=self.combine(op('MODULO',num,4),op('FLOOR',op('DIVIDE',num,4)))
        uv=v('MULTIPLY',v('ADD',coord.outputs[0],offset),(.25,.5,1),'Eight vein networks')
        anatomy=self.tex(row['anatomy'],uv,'Ribs | colour | margin')
        normal=self.tex(row['slope'],uv,'Relief X Y | roughness')
        marks=self.tex(row['speckle'],uv,'Oxidation | dry rim')
        vein,grain,tip=self.split(anatomy)
        spot,rim,_=self.split(marks)
        dry=op('ADD',op('MULTIPLY',tip,.24),op('MULTIPLY',rim,.61))
        albedo=v('SCALE',g['Pigment'],op('ADD',.551,op('MULTIPLY',grain,.89)))
        mixed=self.mix(albedo,(.394,.186,.033),dry,'Dry edge')
        mixed=self.mix(mixed,(.092,.042,.007),spot,'Pigment loss')
        col=v('ADD',mixed,v('SCALE',(.132,.119,.043),vein))
        col=self.mix(g['Pigment'],col,g['Grain'],'Variegation')
        sx,sy,r=self.split(normal)
        col_n=self.combine(sx,sy,1)
        nor=self.node('NormalMap','Raised ribs')
        nor.space='TANGENT'
        nor.uv_map='Blade'
        self.plug(col_n,nor.inputs['Color']);self.plug(g['Relief'],nor.inputs['Strength'])
        return col,nor.outputs[0],op('ADD',g['Roughness'],op('SUBTRACT',r,.46))

    def build(self,row):
        self.ports()
        col,norm,rough=(self.blade if self.tag=='blade' else self.scanned)(row)
        p=self.node('BsdfPrincipled','Reflectance | '+self.tag)
        for name,value in [('Base Color',col),('Normal',norm),('Roughness',rough),
                           ('Coat Weight',self.g['Varnish']),('Coat Roughness',.275),
                           ('Metallic',.73 if self.tag=='metal' else 0.)]:
            self.plug(value,p.inputs[name])
        surface=p.outputs[0]
        if self.tag=='blade':
            a=self.node('BsdfTranslucent','Green transmission')
            self.plug(col,a.inputs['Color']);self.plug(norm,a.inputs['Normal'])
            mix=self.node('MixShader','Two-sided leaf')
            for i,v in enumerate((.273,surface,a.outputs[0])):self.plug(v,mix.inputs[i])
            surface=mix.outputs[0]
        self.plug(surface,self.out)
        self.layout()
        return self.t


def plug_material(name,group,pigment,base=None):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*pigment[:3],1.)
    m.use_nodes=True
    t=m.node_tree
    t.nodes.clear()
    n=t.nodes.new('ShaderNodeGroup')
    n.node_tree=group
    n.inputs['Pigment'].default_value=m.diffuse_color
    n.width=276
    n.location=(-313,88)
    if base is not None:
        m['gulou_origin']=base.name
        m['gulou_finish']=group['gulou_finish']
    o=t.nodes.new('ShaderNodeOutputMaterial')
    o.location=(73,40)
    t.links.new(n.outputs[0],o.inputs['Surface'])
    return m


def set_view(scene):
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.use_denoising=True
    scene.cycles.samples=48
    scene.cycles.max_bounces=6
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.027
    scene.cycles.seed=681056
    scene.render.resolution_x=2400
    scene.render.resolution_y=1650
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.world=bpy.data.worlds.new('G06 • studio')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.27,.32,.41,1.)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.295
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.


def grey(name,pigment):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*linear(pigment),1.)
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=m.diffuse_color
    return m


def block(name,at,dims,mat,bevel=.006):
    bpy.ops.mesh.primitive_cube_add(size=1.,location=at)
    ob=bpy.context.object;ob.name=name
    ob.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.name='Sample · '+name
    ob.data.materials.append(mat)
    if bevel:
        b=ob.modifiers.new('Rounded edge','BEVEL')
        b.width=bevel;b.segments=5;b.harden_normals=True
        b.limit_method='ANGLE'
        ob.modifiers.new('Surface normals','WEIGHTED_NORMAL')
    return ob


def label(line,at,height,mat):
    font=bpy.data.curves.new('Label • '+line,'FONT')
    font.body=line;font.size=height
    font.align_x='LEFT';font.align_y='CENTER'
    font.extrude=.00043
    ob=bpy.data.objects.new(line,font)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_euler=(math.pi/2,0,0)
    ob.location=at
    font.materials.append(mat)
    return ob


def aim(name,pos,target,data):
    o=bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(o)
    o.location=pos
    o.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return o


def specimens(name,at,base):
    # Several folded, detached five-lobed specimens in a tray. Their
    # per-island coordinates have the same definition as Garden_Ivy.
    half=[(.24,-.69),(.45,-.70),(.69,-.51),(.79,-.32),(.73,-.23),(.92,.06),
          (1.04,.35),(.60,.26),(.56,.49),(.44,.47),(.35,.75),(.26,.72),(.19,.99)]
    shape=[(0,-.14),(0,-.52),*half,(0,1.28),*((-u,v) for u,v in reversed(half))]
    vert=[];uv=[];faces=[]
    rng=random.Random(66)
    for i,(x,z,scale,r) in enumerate(((-.123,.052,.072,.52),(-.021,.009,.101,-.37),
                    (.118,.072,.066,-.66),(.118,-.073,.061,.58),(-.119,-.068,.058,-.45))):
        start=len(vert)
        for j,(a,b) in enumerate(shape):
            u=(a*math.cos(r)-b*math.sin(r))*scale
            v=(b*math.cos(r)+a*math.sin(r))*scale
            y=-.043-.007*i-.08*v+.073*u+.009*abs(a)+rng.uniform(-.004,.004)
            vert.append((x+u,y,z-v))
            uv.append(((a+1.2)/2.4,(1.5-b)/2.4))
        for j in range(1,len(shape)):faces.append((start,start+1+j%(len(shape)-1),start+j))
    mesh=bpy.data.meshes.new('G06 • separate leaves')
    mesh.from_pydata(vert,[],faces)
    mesh.update()
    layer=mesh.uv_layers.new(name='Blade')
    for v in mesh.loops:layer.data[v.index].uv=uv[v.vertex_index]
    for f in mesh.polygons:f.use_smooth=True
    ob=bpy.data.objects.new(name,mesh);ob.location=at
    mesh.materials.append(base)
    bpy.context.scene.collection.objects.link(ob)


def studio(samples):
    scene=bpy.context.scene
    scene.name='Gulou VI | 12 finishes'
    set_view(scene)
    slate=grey('G06 studio • slate','172327')
    brass=grey('G06 studio • brass','c69d66')
    bone=grey('G06 studio • type','e1ddca')
    foam=grey('G06 studio • mount','273137')
    block('Wall',(0,.069,0),(5.,.065,4.),slate)
    block('Carrier',(0,.028,0),(2.229,.041,1.504),foam,.027)
    lab=['BRICKWORK','FIRED CLAY','ASPHALT','PLANE BARK','VARNISHED WOOD','GLAZED TILE',
         'DRESSED STONE','LIME RENDER','LINE PAINT','BOSTON IVY','RED ENAMEL','CAST METAL']
    for i,(tag,material) in enumerate(samples.items()):
        x=(i%4-1.5)*.535
        z=(1-i//4)*.443
        block('Back '+tag,(x,.003,z),(.49,.036,.365),slate)
        if tag=='blade':
            specimens(tag,(x,-.018,z+.021),material)
        else:
            block('Surface '+tag,(x,-.027,z+.015),(.473,.046,.32),material,.009)
        block('Fillet '+tag,(x-.229,-.024,z-.181),(.011,.007,.011),brass,.0018)
        label('%02d    %s'%(i+1,lab[i]),(x-.205,-.022,z-.181),.023,bone)
    label('NJU    /    GULOU    VI      •      SURFACE STUDIES',(-1.035,-.011,.692),.036,brass)
    label('METRIC     /     Z UP',(.806,-.011,.692),.026,bone)
    # Modelled 100 mm rule, divided into 10 mm markings.
    for j in range(11):
        block('10 mm tick',(.927+.010*j,-.005,-.695),(.0017,.006,.023 if j%5==0 else .011),
              brass,.0004)
    label('100 mm',(.79,-.01,-.692),.027,bone)
    cam=bpy.data.cameras.new('Orthographic • 2.39 m')
    cam.type='ORTHO';cam.ortho_scale=2.39
    scene.camera=aim('Print',(.26,-4.6,.396),(0,0,0),cam)
    for name,at,energy,size,rgb in [
            ('West softbox',(-1.75,-1.55,1.76),136,1.24,(1.,.869,.73)),
            ('Open shade',(1.69,-2.05,.418),62,1.93,(.76,.88,1.)),
            ('Top skim',(.775,-.26,1.846),62,.84,(1.,.924,.783))]:
        lamp=bpy.data.lights.new(name,'AREA')
        lamp.energy=energy;lamp.shape='DISK';lamp.size=size;lamp.color=rgb
        aim(name,at,(0,0,.07),lamp)
    bpy.ops.object.select_all(action='DESELECT')
    return scene


def inspect(p):
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    groups=[a for a in bpy.data.node_groups if a.get('gulou_finish')]
    if set(g['gulou_finish'] for g in groups)!=set(RECIPES) or bpy.data.libraries:
        raise ValueError('Missing recipe or unexpected reference')
    refs={im.name:im for im in bpy.data.images if im.get('gulou_source_sha256')}
    if len(refs)!=27:raise ValueError('Expected 27 packed sources')
    for key,im in refs.items():
        if not im.packed_file or hashlib.sha256(im.packed_file.data).hexdigest()!=im['gulou_source_sha256']:
            raise ValueError('Packing '+key)
    for g in groups:
        if any(n.type=='TEX_IMAGE' and (not n.image or n.image.name not in refs) for n in g.nodes):
            raise ValueError('Missing node texture')
        if any(not link.is_valid for link in g.links):raise ValueError(g.name)
        output,=[n for n in g.nodes if n.type=='GROUP_OUTPUT']
        if not output.inputs['Surface'].is_linked:raise ValueError('Disconnected finish')
    print('Studio',len(groups),'groups',len(refs),'packed images',len(bpy.context.scene.objects),'objects',digest(p))
    return dict(groups=[g.name for g in groups],sources={k:im['gulou_source_sha256'] for k,im in refs.items()},
                bytes=p.stat().st_size,sha256=digest(p),version=bpy.app.version_string)


def build(folder,stock,p):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    library=sources(folder,stock)
    samples={}
    for tag,(source,css,*_) in RECIPES.items():
        group=Tree(tag).build(library[source])
        samples[tag]=plug_material('G06_sample_'+tag,group,linear(css))
        print(tag,len(group.nodes),'nodes',flush=True)
    studio(samples)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=False)
    doc=inspect(p)
    with p.with_suffix('.bindery.json').open('x') as out:json.dump(doc,out,indent=2)
    return doc


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('dest',type=Path)
    a.add_argument('--new',type=Path,nargs=2,metavar=['CC0','STOCK'])
    a.add_argument('--proof',type=Path)
    a.add_argument('--samples',type=int,default=8)
    a.add_argument('--width',type=int,default=1152)
    a.add_argument('--threads',type=int,default=2)
    args=a.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    p=args.dest.resolve()
    if args.new:
        if p.suffix!='.blend' or p.exists() or p.with_suffix('.bindery.json').exists():raise FileExistsError(p)
        build(*args.new,p)
    else:inspect(p)
    if args.proof:
        out=args.proof.resolve()
        if out.exists() or out.suffix!='.png':raise FileExistsError(out)
        sc=bpy.context.scene
        sc.render.resolution_x=args.width;sc.render.resolution_y=round(args.width*11/16)
        sc.cycles.samples=args.samples
        sc.render.threads_mode='FIXED';sc.render.threads=args.threads
        sc.render.filepath=str(out)
        bpy.ops.render.render(write_still=True)
        print('Proof',out.name,digest(out))

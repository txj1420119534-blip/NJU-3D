"""Blender construction tools for the two small camera sets in the old court."""
import math,random
from math import pi,tau,sin,cos
from mathutils import Vector,Matrix
import bpy
import numpy as np


def rgb(v):
    f=np.frombuffer(bytes.fromhex(v),dtype='u1').astype(float)/255.
    return tuple(np.where(f<=.04045,f/12.92,((f+.055)/1.055)**2.4))+(1.,)


def finish(name,c,rough=.55,metal=0.,texture=None,tone=None,glow=0.,sheen=0.):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=rgb(c)
    mat.use_nodes=True
    graph=mat.node_tree
    add=graph.nodes.new
    link=graph.links.new
    bs=graph.nodes['Principled BSDF']
    attrs={'Base Color':rgb(c),'Roughness':rough,'Metallic':metal,'IOR':1.456}
    if glow:attrs.update({'Emission Color':rgb(c),'Emission Strength':glow})
    if sheen:attrs.update({'Sheen Weight':sheen,'Sheen Roughness':.738})
    for k,v in attrs.items():bs.inputs[k].default_value=v
    if texture=='glass':
        # Thin glazing. A colourless transmitted ray and the front reflection
        # share the same normal. Do not darken the shadow behind the sheet.
        out=graph.nodes['Material Output']
        mix=add('ShaderNodeMixShader')
        mix.inputs[0].default_value=.046
        mix.location=300,210
        tr=add('ShaderNodeBsdfTransparent')
        tr.location=-20,650
        tr.inputs['Color'].default_value=(.953,.98,.968,1.)
        link(tr.outputs[0],mix.inputs[1])
        link(bs.outputs[0],mix.inputs[2])
        out.location=570,210
        link(mix.outputs[0],out.inputs[0])
    elif texture:
        scale,rate,grit,bump,depth={
            'grain':((.9,12.,13.),4.,.578,.19,.0012),
            'grainy':((14.,1.,12.),4.2,.618,.19,.0012),
            'reed':((8.,9.,1.),5.5,.621,.16,.00094),
            'wall':((1.,1.,1.),5.24,.76,.19,.0025),
            'stone':((1.,1.,1.),32.,.765,.27,.00124),
            'rag':((1.,1.,1.),227.,.57,.25,.00048),
            'hide':((1.,1.,1.),94.,.76,.21,.00079)
        }[texture]
        tc=add('ShaderNodeTexCoord')
        tc.location=-1290,260
        stretch=add('ShaderNodeVectorMath')
        stretch.operation='MULTIPLY'
        stretch.inputs[1].default_value=scale
        stretch.location=-1100,255
        link(tc.outputs['Object'],stretch.inputs[0])
        grain=add('ShaderNodeTexNoise')
        grain.location=-884,250
        for k,v in [('Scale',rate),('Detail',4.5),('Roughness',grit),('Distortion',.25)]:
            grain.inputs[k].default_value=v
        link(stretch.outputs[0],grain.inputs['Vector'])
        ramp=add('ShaderNodeValToRGB')
        ramp.location=-600,295
        a,b=ramp.color_ramp.elements
        a.position=.25
        b.position=.78
        a.color=rgb(tone) if tone else tuple(k*.63 for k in mat.diffuse_color[:3])+(1.,)
        b.color=rgb(c)
        link(grain.outputs['Fac'],ramp.inputs[0])
        link(ramp.outputs[0],bs.inputs['Base Color'])
        if bump:
            node=add('ShaderNodeBump')
            node.location=-534,-22
            node.inputs['Strength'].default_value=bump
            node.inputs['Distance'].default_value=depth
            link(grain.outputs['Fac'],node.inputs['Height'])
            link(node.outputs[0],bs.inputs['Normal'])
    return mat


def materials():
    table={
        'milk':('f3efdf',.64,0,'wall','d0cabe'),
        'chalk':('e5dccc',.76,0,'wall','baad9b'),
        'apron':('baa795',.53,0,'wall','8d8474'),
        'pale':('f6f7f5',.534,0,'wall','e2e4df'),
        'shell':('d6d4c6',.434,0,'wall','b0b7ae'),
        'pine':('cd9658',.434,0,'grain','884422'),
        'desk':('b1683d',.413,0,'grain','642f19'),
        'ash':('b89568',.54,0,'grainy','886440'),
        'end':('84401f',.393,0,'reed','422616'),
        'oak':('86522f',.39,0,'grain','44281a'),
        'leg':('9a5831',.421,0,'reed','573426'),
        'brown':('603b29',.37,0,'reed','301e17'),
        'base':('6a442d',.385,0,'grain','331f16'),
        'sash':('6b3026',.421,0,'reed','431913'),
        'sash2':('763027',.396,0,'grain','4e2118'),
        'sill':('afaa9b',.55,0,'stone','78756a'),
        'glass':('c2dce5',.126,.84,'glass'),
        'cork':('c48452',.82,0,'stone','704d35'),
        'red':('8c2623',.61,0,'hide','651413'),
        'seal':('b43324',.361),'clay':('b45732',.614,0,'stone','733825'),
        'lead':('434846',.356,.32),'iron':('3b3e3c',.3,.825),
        'silver':('d5d7d4',.277,.86),'tin':('939a99',.475,.617),
        'gold':('c59047',.323,.742),'bronze':('876438',.394,.68),
        'ink':('2a3940',.72),'paper':('fff7df',.81),'ivory':('ebe0be',.74),
        'grey':('a59378',.656),'card':('c7cbbc',.854),
        'green':('285647',.42),'fir':('114a40',.61,0,'hide','112f29'),
        'sea':('31686c',.313,.338),'fir2':('466b5e',.49),
        'blue':('1b3247',.633,0,'hide','0d2228'),
        'china':('f4efe1',.249),'edge':('133558',.292),
        'coffee':('341a0c',.182),'copper':('bd6033',.328,.798),
        'tea':('758a57',.639),'leaf':('55742a',.59),'sap':('91a553',.532),
        'moss':('33471f',.625),'paleleaf':('a19e43',.59),'soil':('423324',.812),
        'charcoal':('232625',.398),'bezel':('141b1e',.36),
        'plastic':('f3f4f1',.375),'greykey':('4e5357',.554),
        'screen':('233e50',.323,.0,None,None,.529),
        'ruling':('3f6374',.37,0,None,None,.44),
        'diagram':('a1e6e3',.39,0,None,None,1.11),
        'amber':('ffc87c',.39,0,None,None,.923),
        'lamp':('ffda95',.6,0,None,None,4.12),
        'bulb':('ffcb75',.49,0,None,None,24.),
        'cold':('eef9ff',.55,0,None,None,3.35),
        'canvas':('d3c4a1',.857,0,'rag','877e6c',0.,.126),
        'pillow':('f3ead3',.792,0,'rag','e1ceb0',0.,.114),
        'sheet':('eee5cf',.78,0,'rag','baaf99',0.,.163),
        'bluewool':('324b63',.891,0,'rag','0e2238',0.,.116),
        'blueweft':('395d6a',.849,0,'rag','152938',0.,.147),
        'line':('d3b87f',.856,0,'rag','887d57',0.,.12),
        'blanket':('817767',.83,0,'rag','605948',0.,.134),
        'velvet':('9f492c',.767,0,'rag','652c20',0.,.209),
        'linen':('d4dfcd',.876,0,'rag','91aaa3',0.,.162),
        'hem':('597769',.753,0,'rag','374d43',0.,.137),
        'leather':('76422e',.546,0,'hide','482c24')
    }
    return {k:finish('G06 · '+k,*p) for k,p in table.items()}


CUBE=[(-1.,-1.,-1.),(1.,-1.,-1.),(1.,1.,-1.),(-1.,1.,-1.),
      (-1.,-1.,1.),(1.,-1.,1.),(1.,1.,1.),(-1.,1.,1.)]
SIDES=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]


class Set:
    def __init__(self,scene,tag):
        self.scene=scene
        self.tag=tag
        self.swatch=materials()
        self.rng=random.Random(2219112)
        self.groups={}
        self.cam=None
        self.occluders=[]

    def group(self,key):
        if key not in self.groups:
            slot=self.groups[key]=bpy.data.collections.new(key)
            self.scene.collection.children.link(slot)
        self.current=self.groups[key]

    def add(self,name,data,xyz=(0.,0.,0.)):
        ob=bpy.data.objects.new(name,data)
        self.current.objects.link(ob)
        ob.location=xyz
        return ob

    def mesh(self,name,m,xyz,verts,faces,rounding=0.,smooth=False):
        me=bpy.data.meshes.new(name)
        me.from_pydata(verts,[],faces)
        me.materials.append(self.swatch[m])
        me.update()
        ob=self.add(name,me,xyz)
        if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
        if rounding>0:
            mod=ob.modifiers.new('edge highlight','BEVEL')
            mod.width=rounding
            mod.segments=3 if rounding>.005 else 2
            mod.limit_method='ANGLE'
            mod.harden_normals=True
            mod=ob.modifiers.new('face normals','WEIGHTED_NORMAL')
            mod.keep_sharp=True
        return ob

    def box(self,name,m,x,y,z,w,d,h,edge=.002,angle=0.):
        if min(w,d,h)<=0:raise ValueError(name)
        v=[(s*w*.5,t*d*.5,u*h*.5) for s,t,u in CUBE]
        ob=self.mesh(name,m,(x,y,z),v,SIDES,min(edge,min(w,d,h)*.445))
        ob.rotation_euler.z=angle
        return ob

    def blocks(self,name,m,rows,edge=0.):
        # Rows are (xyz, dimensions) in metres. Preserve each solid's own
        # winding, even in large fields of small repeated type or millwork.
        if not rows:return
        a=np.array(rows,dtype=float)
        if a.shape!=(len(rows),6) or a[:,3:].min()<=0:raise ValueError(name)
        ref=np.mean(a[:,:3],axis=0)
        v=(a[:,None,:3]-ref+np.array(CUBE)[None]*a[:,None,3:]*.5).reshape(-1,3)
        f=(np.arange(len(a))[:,None,None]*8+np.array(SIDES)[None]).reshape(-1,4)
        return self.mesh(name,m,ref,v.tolist(),f.tolist(),edge)

    def line(self,name,m,points,r=.003,closed=False):
        return self.lines(name,m,[points],r,closed)

    def lines(self,name,m,lines,r=.002,closed=False):
        if not lines:return
        co=Vector(lines[0][0])
        cu=bpy.data.curves.new(name,'CURVE')
        cu.dimensions='3D'
        cu.bevel_depth=r
        cu.bevel_resolution=1
        cu.use_fill_caps=True
        cu.materials.append(self.swatch[m])
        for p in lines:
            spline=cu.splines.new('POLY')
            spline.points.add(len(p)-1)
            for q,d in zip(spline.points,p):q.co=(*(Vector(d)-co),1.)
            spline.use_cyclic_u=closed
        return self.add(name,cu,co)

    def rod(self,name,m,p,q,r,t=None,n=16):
        d=Vector(q)-Vector(p)
        rot=d.to_track_quat('Z','Y')
        h=d.length*.5
        if t is None:t=r
        ob=self.lathe(name,m,(Vector(p)+Vector(q))*.5,[(r,-h),(t,h)],n)
        ob.rotation_euler=rot.to_euler()
        return ob

    def lathe(self,name,m,p,profile,n=32,cap=True):
        v=[(r*cos(t*tau/n),r*sin(t*tau/n),z) for r,z in profile for t in range(n)]
        quads=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
               for j in range(len(profile)-1) for i in range(n)]
        if cap:quads.extend([list(reversed(range(n))),list(range(len(v)-n,len(v)))])
        obj=self.mesh(name,m,p,v,quads,smooth=True)
        if cap:
            for f in obj.data.polygons[-2:]:f.use_smooth=False
        return obj

    def ellipse(self,name,m,x,y,z,w,d,h,n=24,k=12):
        a=[(0.,0.,-h)]
        for j in range(1,k):
            t=j*pi/k
            a.extend([(w*cos(b*tau/n)*sin(t),d*sin(b*tau/n)*sin(t),-h*cos(t)) for b in range(n)])
        a.append((0.,0.,h))
        faces=[]
        for i in range(n):
            d0=1+i
            d1=1+(i+1)%n
            faces.append((0,d1,d0))
            for j in range(k-2):
                faces.append((d0,d1,d1+n,d0+n))
                d0+=n
                d1+=n
            faces.append((d0,d1,len(a)-1))
        return self.mesh(name,m,(x,y,z),a,faces,smooth=True)

    def patch(self,name,m,rows,cols,sample,thick=0.,back=False):
        v=[sample(i/cols,j/rows) for j in range(rows+1) for i in range(cols+1)]
        ref=np.mean(np.array(v),axis=0)
        faces=[]
        for j in range(rows):
            for i in range(cols):
                k=j*(cols+1)+i
                f=(k,k+1,k+cols+2,k+cols+1)
                faces.append(f[::-1] if back else f)
        colors=list(m) if type(m) in (tuple,list) else [m]
        ob=self.mesh(name,colors[0],ref,(np.array(v)-ref).tolist(),faces,smooth=True)
        for color in colors[1:]:ob.data.materials.append(self.swatch[color])
        if thick:
            mod=ob.modifiers.new('sewn edges','SOLIDIFY')
            mod.thickness=thick
            mod.offset=0.
        return ob

    def light(self,name,kind,position,energy,tint,radius,target=None,size_y=0.):
        lamp=bpy.data.lights.new(name,kind)
        lamp.energy=energy
        lamp.color=tint
        if kind=='SUN':lamp.angle=radius
        if kind=='POINT':lamp.shadow_soft_size=radius
        if kind=='AREA':
            lamp.shape='RECTANGLE'
            lamp.size=radius
            lamp.size_y=size_y or radius
        ob=self.add(name,lamp,position)
        if target is not None:ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
        return ob

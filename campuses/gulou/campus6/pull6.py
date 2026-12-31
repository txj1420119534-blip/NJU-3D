"""Small-scale details in the object space of the existing two door leaves.

The 126 by 295 mm backplates and D pulls are inherited. Finish and screws
are inferred. The ±Y sides remain registered when each door swings.
"""
from math import asin,cos,sin,pi
from mathutils import Vector,Quaternion
import bpy

from bindery6 import Tree

PARTS={f'gulou_bld_north_lobby_door_{s}_bronze':s for s in (-1,1)}
METAL='gulou_mat_north_bronze_01'


def rubbed(src,study=False):
    m=bpy.data.materials.new('VI / Door pull | Rubbed brass')
    m.use_nodes=True
    m.diffuse_color=(.62,.356,.105,1.)
    t=Tree.__new__(Tree)
    t.t=m.node_tree
    t.t.nodes.clear()
    op=t.math
    point=t.node('TexCoord','Door frame').outputs['Object']
    _,y,_=t.split(point)
    depth=op('ABSOLUTE',y)
    weight=op('MULTIPLY',op('SUBTRACT',depth,.063),55.56,'Wear at contact')
    weight.node.use_clamp=True
    def noise(p,freq,detail,name):
        q=t.node('TexNoise',name)
        for k,v in [('Vector',p),('Scale',freq),('Detail',detail),('Roughness',.62)]:
            t.plug(v,q.inputs[k])
        return q.outputs['Fac']
    # Keep the long axial study for comparison. The final pull has
    # shorter and shallower traces, interrupted by handling.
    scales=(1730.,1270.,47.) if study else (1420.,1480.,354.)
    marks=noise(t.vec('MULTIPLY',point,scales),1.,2.25,'Axial marks')
    patches=noise(point,33.6,5.,'Uneven oxidation')
    f=op('SUBTRACT',op('MULTIPLY',patches,1.79),.46)
    f.node.use_clamp=True
    plate=t.mix((.176,.078,.027),(.473,.215,.054),f,'Plate')
    handle=t.mix((.554,.285,.084),(.982,.619,.257),patches,'Hand polish')
    col=t.mix(plate,handle,weight,'Touch zone')
    if study:
        gloss=op('ADD',op('MULTIPLY',marks,.248),
                 op('SUBTRACT',.266,op('MULTIPLY',weight,.138)),'Brushed roughness')
    else:
        pepper=noise(point,371.,3.,'Small pits')
        etched=op('ADD',op('MULTIPLY',marks,.077),op('MULTIPLY',pepper,.077))
        cloud=op('ADD',op('MULTIPLY',patches,.112),etched,'Distinct length scales')
        gloss=op('ADD',op('SUBTRACT',.287,op('MULTIPLY',weight,.204)),cloud,'Worn by hands')
    bump=t.node('Bump','Fine scratches')
    for k,v in [('Height',marks),('Distance',.000037 if study else .000014),
                ('Strength',.258 if study else .116)]:
        t.plug(v,bump.inputs[k])
    if not study:
        edge=t.node('Bevel','Rolled edge in Cycles')
        edge.samples=6
        edge.inputs['Radius'].default_value=.0018
        t.plug(edge.outputs[0],bump.inputs['Normal'])
    p=t.node('BsdfPrincipled','Brass')
    for k,val in [('Base Color',col),('Metallic',.853),('Roughness',gloss),('Normal',bump.outputs[0])]:
        t.plug(val,p.inputs[k])
    t.plug(p.outputs[0],t.node('OutputMaterial','Surface').inputs[0])
    t.layout()
    m['gulou_origin']=src.get('gulou_origin',src.name)
    return m


def fastener():
    # Two raised lips and a true recessed slot. Both lips share edges
    # with the base. Each edge should have two oppositely wound users.
    verts=[];faces=[];channels=[]
    r=.00492
    a=asin(.000475/r)
    arc=[a+(pi-2*a)*i/18 for i in range(19)]
    angles=arc+[v+pi for v in arc]
    n=len(angles);h=n//2
    def ring(radius,z):
        ids=[]
        for angle in angles:
            ids.append(len(verts))
            verts.append((radius*cos(angle),radius*sin(angle),z))
        return ids
    base=ring(r*.984,-.0004)
    top=ring(r,.00068)
    ridges=ring(r*.912,.00149)
    faces.append(base[::-1])
    for i in range(n):
        j=(i+1)%n
        faces.append([base[i],base[j],top[j],top[i]])
        if j not in (0,h):faces.append([top[i],top[j],ridges[j],ridges[i]])
    for first in [0,h]:
        last=first+h-1
        faces.append(ridges[first:last+1])
        channels.append(len(faces))
        faces.append([top[last],top[first],ridges[first],ridges[last]])
    channels.append(len(faces))
    faces.append([top[0],top[h-1],top[h],top[-1]])
    mesh=bpy.data.meshes.new('VI | 9.84 mm slotted head')
    mesh.from_pydata(verts,[],faces)
    if mesh.validate(verbose=False):raise ValueError('Invalid hardware')
    for k,col in enumerate([(.479,.252,.082,1.),(.072,.027,.009,1.)]):
        mat=bpy.data.materials.new(('VI / Head | Copper','VI / Head | Recess')[k])
        mat.diffuse_color=col;mat.use_nodes=True
        p=mat.node_tree.nodes.get('Principled BSDF')
        for name,v in [('Base Color',col),('Metallic',.79),('Roughness',.304 if k==0 else .524)]:
            p.inputs[name].default_value=v
        mesh.materials.append(mat)
    for i in channels:mesh.polygons[i].material_index=1
    mesh.update()
    edges=set()
    for face in faces:
        for u,v in zip(face,face[1:]+face[:1]):
            if (u,v) in edges:raise ValueError('Duplicated edge')
            edges.add((u,v))
    if not all((v,u) in edges for u,v in edges):raise ValueError('Open fastener')
    return mesh


def add_heads(col,targets):
    if set(targets)!=set(PARTS):raise ValueError(('Door plates',list(targets)))
    mesh=fastener()
    count=0
    for name,parent in sorted(targets.items()):
        s=PARTS[name]
        if (len(parent.data.materials)!=1 or parent.data.materials[0].name!=METAL or
            abs(parent.scale.x-1)>.001):raise ValueError('Inherited plate')
        for side in [-1,1]:
            for i in [-1,1]:
                for j in [-1,1]:
                    count+=1
                    head=bpy.data.objects.new('VI | 门扇铜件 %02d'%count,mesh)
                    col.objects.link(head)
                    head.parent=parent
                    head.location=(s*.366+i*.045,side*.0615,1.036+j*.1205)
                    head.rotation_mode='QUATERNION'
                    q=Vector((0,side,0)).to_track_quat('Z','Y')
                    head.rotation_quaternion=q@Quaternion((0,0,1),(count*1.71+.07*s)%pi)
                    head['gulou_estimated_detail']='recessed slotted head'
    return count

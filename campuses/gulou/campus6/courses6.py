"""Metric ashlar return courses for the four sides of the North Building.

Stone names, joint heights and the first end stone are picked up from
stoneplate6, the existing wall thickness and side openings from study.
Each piece is a reusable mesh. Grime and pigment remain in world metres.
Do not attach this overlay to the pre-inscription North prototype.
"""
from math import pi
import random
import numpy as np
import bpy
from mathutils import Matrix,Vector
import inscribe6 as die
from dimensions import SPAN,DEPTH,TOWER
from stoneplate6 import rect
import fossil6 as paint

FACING='VI | North · 石砌勒脚'
FIRST=.005+die.W+1.08
BATTS=[(3,2,1.383,2.195),(2,2,1.332,2.407),(1,3,1.594,2.085),(4,1,1.869,2.518)]
HALF=SPAN*.5
BAY=TOWER*.5
DEP=DEPTH*.5
SIDEDOOR=1.849  # opening, both stone stair cheeks and a 20 mm setback
# House floor coordinates, lowest to highest. The first three rows
# match the joints and the bottom goes just below the site plane.
ROWS=[(-.025,.251,.781),(.256,.445,.716),(.457,.633,.616),(.644,1.003,.843)]
AREAS=[
    ('SW',0.,(0.,-DEP,0.),-HALF+FIRST,-BAY-.006,4),
    ('SE',0.,(0.,-DEP,0.),BAY+.006,HALF-.002,4),
    ('N',pi,(0.,DEP,0.),-HALF+.002,HALF-.002,4),
    ('ES',pi/2,(HALF,0.,0.),-DEP-.216,-SIDEDOOR,3),
    ('EN',pi/2,(HALF,0.,0.),SIDEDOOR,DEP+.216,3),
    ('WN',-pi/2,(-HALF,0.,0.),-DEP-.216,-SIDEDOOR,3),
    ('WS',-pi/2,(-HALF,0.,0.),SIDEDOOR,DEP+.216,3)]


def run(lo,hi,width,previous,rng):
    # Break the vertical joints. Dressed ashlar requires more varied
    # lengths than fired brick. Only adjust non-terminal joints.
    pieces=round((hi-lo)/width)
    best=None
    for _ in range(200):
        sizes=np.array([rng.uniform(.667,1.356) for _ in range(pieces)])
        sizes*=(hi-lo)/sum(sizes)
        seams=lo+sizes.cumsum()[:-1]
        if len(previous):
            for i in range(len(seams)):
                j=(np.abs(previous-seams[i])).argmin()
                delta=seams[i]-previous[j]
                if abs(delta)<.13:
                    left=seams[i-1] if i else lo
                    right=seams[i+1] if i<len(seams)-1 else hi
                    alternatives=np.array([previous[j]-.131,previous[j]+.131])
                    targets=np.minimum(alternatives-left,right-alternatives)
                    seams[i]=alternatives[targets.argmax()]
            if np.abs(seams[:,None]-previous).min()<.077:continue
        coords=np.r_[lo,seams,hi]
        d=np.diff(coords)
        score=np.min(d)-.23*np.std(d)
        if best is None or best[0]<score:best=(score,coords)
        if d.min()>.39 and d.max()<1.185:return coords
    if best is None or best[0]<.282:raise ValueError('Course spacing')
    return best[1]


def shell(row,n):
    rng=np.random.default_rng(77125+row*1309+n)
    a,b,width=ROWS[row]
    h=b-a
    # More samples at the chipped arris than on the weathered field.
    def axis(extent,count):
        return np.r_[0.,.0025/extent,.006/extent,
                     np.linspace(.011/extent,1-.011/extent,count),
                     1-.006/extent,1-.0025/extent,1.]
    u,w=np.meshgrid(axis(width,37),axis(h,17))
    x,z=u*width,w*h
    def grain(a,b):return die.grain(u.shape,a,b,rng)
    cloud=grain(9,5)
    pick=grain(26,16)
    pore=grain(45,25)
    rim=np.minimum(np.minimum(x,width-x),np.minimum(z,h-z))
    chipped=np.maximum(0,.00266*pick+.00152*pore+.00244*cloud)
    lip=.008+chipped
    relief=.00266*cloud+.00185*pick+.00119*pore
    if row==3:
        lip*=.86
        relief*=.718
    skin=np.maximum(.0,lip-rim)*.913+relief
    grime=np.clip(.196+.116*cloud+.094*np.maximum(pore,0)+.354*die.step((lip+.002-rim)*94.),.025,.835)
    d=np.stack((u,np.clip(skin,-.011,.022),w),axis=-1)
    # Carry the exposed side returns back to the outer corner line.
    # The inner part of every stone is intentionally embedded.
    return die.close_grid('Stretcher · %d.%02d'%(row+1,n+1),d,.235,grime)


def break_joint(zone,lo,row):
    return -HALF+.005+BATTS[row][3] if zone=='SW' else lo


def stagger(sc,original,section):
    """Re-use the original relief meshes. Break the temporary straight
    seam at the edge of the close-up. Only copy the object and wrapper.
    """
    import corner6 as joint
    item=original.copy()
    if original not in set(sc.collection.objects):raise ValueError('Original parent')
    sc.collection.objects.unlink(original)
    sc.collection.objects.link(item)
    body=original.instance_collection
    revised=item.instance_collection=body.copy()
    revised.name='VI | North · Long courses'
    old=joint.one(body.children,joint.TITLE)
    c=old.copy()
    revised.children.unlink(old);revised.children.link(c)
    c.name='VI | Long bond'
    last={f'SW | Ashlar {k:02d} {j}':(x,end) for k,j,x,end in BATTS}
    maps=sorted({ob.material_slots[0].material for ob in section.objects if ob.get('course')},
                key=lambda m:m.name)
    if len(maps)!=7:raise ValueError('Tones')
    counter=0
    for ob in old.objects:
        if not ob.name.startswith('SW | Ashlar '):continue
        a=ob.copy()
        c.objects.unlink(ob);c.objects.link(a)
        a['earlier_stone']=ob.name
        a.scale.y=.571
        a.location.y=.003
        a.material_slots[0].link='OBJECT'
        k=int(ob.material_slots[0].material.name.rsplit(' ',1)[-1])-1
        a.material_slots[0].material=maps[[2,1,2,4,0,1][k]]
        if ob.name in last:
            left,stop=last.pop(ob.name)
            if abs(min(v[0] for v in ob.bound_box)-left)>.00001:
                raise ValueError(('Previous beginning',ob.name))
            factor=(stop-.003-left)/(die.W+1.08-.003-left)
            a.location.x=left*(1.-factor)
            a.scale.x=factor
        counter+=1
    if counter!=12 or last:raise ValueError(('Stone return',counter,last))
    bpy.context.view_layer.update()
    if not np.allclose(item.matrix_world,original.matrix_basis,rtol=0,atol=2.e-6):
        raise ValueError('Site coordinates')
    return item


def build(owner,matrix):
    c=bpy.data.collections.new(FACING)
    owner.children.link(c)
    anchor=bpy.data.objects.new('VI | Joints · datum',None)
    c.objects.link(anchor)
    anchor.matrix_world=matrix
    anchor.empty_display_size=.117
    anchor['registration']='North, ground floor · metres'
    rng=random.Random(1919017)
    stones=[]
    for i,k in enumerate(('999586','928d82','847e6e','9a9487','aca69b','a49e96','b4aea1')):
        stones.append(paint.stone('Bond %02d'%(i+1),k,lower=True,ground=True))
    bed=bpy.data.materials.new('VI | Recessed lime')
    bed.use_nodes=True
    bed.diffuse_color=(.069,.064,.052,1.)
    p=bed.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=bed.diffuse_color
    p.inputs['Roughness'].default_value=.906
    bank=[[shell(row,n) for n in range(7)] for row in range(4)]
    for ms in bank:
        for m in ms:m.materials.append(stones[0])
    for zone,theta,axis,lo,hi,n in AREAS:
        old=[]
        orient=Matrix.Rotation(theta,4,'Z')
        base=Vector(axis)
        def item(code,m,xyz):
            ob=bpy.data.objects.new('Bond | '+zone+' '+code,m)
            c.objects.link(ob)
            ob.parent=anchor
            ob.matrix_parent_inverse=Matrix.Identity(4)
            ob.location=base+orient.to_3x3()@Vector(xyz)
            ob.rotation_euler[2]=theta
            ob['wall_segment']=zone
            return ob
        side=n==3
        # Cover the long joint and let the supporting band overlap the
        # old smooth plinth. Keep the slim bead and cornice exposed.
        front=-.235 if side else -.217
        cap=.624 if side else 1.037
        depth=.207 if side else .098
        m=rect('Mortar · '+zone,(hi-lo,depth,cap+.023))
        m.materials.append(bed)
        item('bed',m,((hi+lo)*.5,front+.026+depth*.5,(cap-.023)*.5))
        for row,(z0,z1,width) in enumerate(ROWS[:n]):
            joints=run(break_joint(zone,lo,row),hi,width,old,rng)
            old=joints[1:-1]
            last=-1
            mode=-1
            for num,(xx,yy) in enumerate(zip(joints[:-1],joints[1:])):
                begin=xx+rng.uniform(.0023,.0042)
                span=yy-begin-rng.uniform(.0023,.0042)
                stone=rng.choice([v for v in range(7) if v!=last])
                last=stone
                offset=rng.uniform(-.003,.0028)
                ob=item('%d · %03d'%(row+1,num+1),bank[row][stone],(begin,front+offset,z0))
                ob.scale=(span,1.,z1-z0)
                ob['course']=row+1
                ob['seam_x']=[float(begin),float(begin+span)]
                tone=rng.choice([v for v in ([3,4,5,6] if row==3 else [0,1,2,3,4,5]) if v!=mode])
                mode=tone
                slot=ob.material_slots[0]
                slot.link='OBJECT'
                slot.material=stones[tone]
    bpy.context.view_layer.update()
    return c

def inspect(c,matrix):
    import hashlib
    anchor,=[ob for ob in c.objects if not ob.parent]
    if not np.allclose(matrix,anchor.matrix_world,atol=2.e-6,rtol=0):raise ValueError('House moved')
    data=set()
    groups={}
    signature=hashlib.sha256()
    for ob in sorted(c.objects,key=lambda x:x.name):
        if ob==anchor:continue
        if ob.parent!=anchor:raise ValueError(ob.name)
        group=(ob['wall_segment'],ob.get('course',0))
        groups.setdefault(group,[]).append(ob)
        mat=ob.material_slots[0]
        if group[1] and mat.link!='OBJECT':raise ValueError('Individual material')
        signature.update((ob.name+'|'+mat.material.name).encode())
        signature.update(np.asarray(ob.matrix_world,dtype='<f4').round(5).tobytes())
        data.add(ob.data)
    zones={}
    gaps=[];variation=[]
    for zone,theta,base,lo,hi,n in AREAS:
        bed,=groups.pop((zone,0))
        if 'Mortar' not in bed.data.name:raise ValueError('Backing')
        last=None
        count=[]
        axis=Matrix.Rotation(theta,3,'Z')
        for row in range(n):
            start,end,_=ROWS[row]
            actors=sorted(groups.pop((zone,row+1)),key=lambda ob:ob['seam_x'][0])
            arr=[]
            for ob in actors:
                x0,x1=ob['seam_x']
                pos=(axis.transposed()@(ob.location-Vector(base)))
                if (abs(pos.x-x0)>1.e-5 or abs(ob.scale.x-x1+x0)>1.e-5 or
                    abs(pos.z-start)>1.e-5 or abs(pos.z+ob.scale.z-end)>1.e-5):
                    raise ValueError(('Band changed',ob.name))
                if not np.allclose(ob.rotation_euler.to_matrix(),axis,rtol=0,atol=1.e-6):
                    raise ValueError('Facing')
                arr.append((x0,x1))
            p,q=np.array(arr).T
            gaps.extend((p[1:]-q[:-1])*1000.)
            if abs(p[0]-break_joint(zone,lo,row))>.00421 or abs(hi-q[-1])>.00421:
                raise ValueError('Interrupted band')
            joints=(p[1:]+q[:-1])*.5
            if last is not None:variation.append(float(abs(joints[:,None]-last).min()*1000))
            last=joints
            count.append(len(p))
        zones[zone]=dict(count=count,length=round(hi-lo,5))
    if groups or len(data)!=35 or min(gaps)<4.5 or max(gaps)>8.5 or min(variation)<75:
        raise ValueError(('Joints',len(data),min(gaps),max(gaps),min(variation)))
    tri={}
    for m in sorted(data,key=lambda m:m.name):
        if len(m.vertices)-len(m.edges)+len(m.polygons)!=2:raise ValueError('Broken '+m.name)
        x=np.zeros(len(m.vertices)*3,dtype='f')
        m.vertices.foreach_get('co',x)
        f=np.zeros(len(m.loops),dtype='i')
        m.loops.foreach_get('vertex_index',f)
        if not np.isfinite(x).all():raise ValueError('Positions')
        signature.update(m.name.encode());signature.update(x);signature.update(f)
        if 'Mortar' not in m.name:
            pat=np.zeros(len(m.vertices),dtype='f')
            m.attributes['tool_patina'].data.foreach_get('value',pat)
            if np.ptp(pat)<.1:raise ValueError(m.name)
            signature.update(pat)
        tri[m.name]=len(m.loops)-2*len(m.polygons)
    return dict(sections=zones,stones=len(c.objects)-8,meshes=len(data),
                triangles=sum(tri.values()),instanced=sum(tri[ob.data.name] for ob in c.objects if ob.data),
                joints_mm=np.round([min(gaps),max(gaps)],3).tolist(),minimum_lap_mm=round(min(variation),3),
                signature=signature.hexdigest())

def check_edges(north):
    import corner6 as joint
    child=joint.one(north.instance_collection.children,'VI | Long bond')
    result={}
    checks={f'SW | Ashlar {k:02d} {j}':(x,end) for k,j,x,end in BATTS}
    for ob in child.objects:
        key=ob.get('earlier_stone')
        if not key:continue
        if key in result or abs(ob.scale.y-.571)>1.e-6 or ob.parent.name!=joint.LABEL:
            raise ValueError('Stone')
        if not ob.data.library or ob.data.library.filepath.split('/')[-1]!='Gulou-1919.blend':
            raise ValueError('Expected a linked mesh')
        values=np.array([ob.matrix_basis@Vector(v) for v in ob.bound_box])
        a=values.min(0)
        b=values.max(0)
        if key in checks:
            x,end=checks.pop(key)
            if abs(a[0]-x)>1.e-5 or abs(b[0]-end+.003)>1.e-5:raise ValueError('SW joint mismatch')
        result[key]=dict(span_mm=np.round([a[0]*1000,b[0]*1000],3).tolist(),tone=ob.material_slots[0].material.name)
    if len(result)!=12 or checks:raise ValueError('Seam not closed')
    return result

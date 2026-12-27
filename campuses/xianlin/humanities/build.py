"""Build the northern courts from the Du Xia origin and a reviewed vector index."""
from pathlib import Path
from math import cos, sin, pi, hypot
import sys, json, time
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'landmarks')]
from kit import Batch, edges
from skins import FAMILIES, Courts, bay, pane
from porches import porch, title
from journalism import press


def ventilation(g,row,top,network):
    x,y,clearance = row['plant']
    if clearance<3.6:
        return
    g.box('steel',x,y,top,4.9,3.2,.24)
    g.box('rhyolite',x,y,top+.24,4.54,3.1,1.67)
    g.box('nickel',x,y,top+1.91,4.75,3.23,.134)
    for i in range(12):
        g.box('darkmetal',x,y-1.555,top+.31+i*.122,4.28,.068,.064)
    for j in range(3):
        u = x+(j-1)*1.45
        g.rod('darkmetal',(u,y,top+2.03),(u,y,top+2.22),1.33,18)
        g.rod('ash',(u,y,top+2.22),(u,y,top+2.25),.35,12)
        for k in range(6):
            g.turn(u,y,k*pi/3).box('steel',.39,.0,top+2.224,.43,.19,.01)
    if network:
        for i in range(6):
            for j in (-1,1):
                u = x-7.55+3.02*i
                v = y+j*6.34
                g.box('nickel',u,v,top,2.24,1.35,1.04)
                g.box('pv',u,v,top+1.04,2.21,1.32,.076)
                for side in (-1,1):
                    g.rod('steel',(u+side*.58,v,top+1.11),(u+side*.58,v,top+1.19),.96,15)
        for j in range(3):
            g.rod('aluminium',(x-8,y+3.+.31*j,top+.32),(x+8,y+3.+.31*j,top+.32),.21,9)


def roof(g,row,top):
    if 'roof' in row:
        r = row['roof']
        g.add('tile',[(x,y,z+top+.21) for x,y,z in r['vertices']],r['faces'])
        for a,b in r['ridges']:
            if hypot(a[0]-b[0],a[1]-b[1])>.06:
                g.rod('slate',(*a,top+3.06),(*b,top+3.06),.19,8)
    else:
        ventilation(g,row,top,row['key']=='network')
    for loop in row['loops']:
        for i,j in edges(loop):
            a,b = row['vertices'][i],row['vertices'][j]
            d = hypot(a[0]-b[0],a[1]-b[1])
            f = g.side(a,b)
            if 'roof' in row:
                f.box('nickel',d*.5,-.255,top-.18,d+.27,.95,.235)
                f.box('ashlar',d*.5,-.277,top-.215,d+.22,.90,.047)
            elif i not in row['shared'] and row['key']!='journalism':
                f.box('cliff',d*.5,.16,top,d,.31,.54)
                f.box('nickel',d*.5,.14,top+.54,d+.063,.39,.097)


def marker(g):
    # Stone freestanding sign on the south-west rounded corner of the journalism court.
    g.box('purple_red',0,0,-.24,8.12,1.21,1.36)
    g.box('gate',0,-.21,.41,7.34,.95,1.71)
    title(g,'新闻传播学院',0,-.733,1.52,.59,5.40)
    title(g,'SCHOOL OF JOURNALISM AND COMMUNICATION',0,-.733,.78,.18,6.23)


def add_edge(g,group,idx,row,i,j,inner,level_count):
    family=group['key']
    _,h,pitch,wall,n,front,ratio,entrance = FAMILIES[family]
    base = n*.15
    a,b=row['vertices'][i],row['vertices'][j]
    d = hypot(a[0]-b[0],a[1]-b[1])
    f = g.side(a,b)
    if i in row['shared']:
        if family=='history':
            return
        f.box('coolbrick',d/2,.175,base,d,.25,h*level_count)
        return
    if family=='history' and idx==1:
        f.box('ashlar',d*.5,.095,base+3.93,d,.44,.31)
        pane(f,0,d,base+4.24,h-.41,'glass_sage',inset=.17)
        return
    if family=='astronomy' and idx==1 and i!=2:
        for level in range(1,4):
            pane(f,0,d,base+h*level,h-.10,'glass_shadow',inset=.18)
            f.box('steel',d/2,-.03,base+h*level,d,.22,.24)
            f.box('aluminium',d/2,-.04,base+h*level+2.37,d,.19,.12)
        return
    if not idx and family=='journalism' and i==3:
        marker(f.turn(d*.5,-6.21,.19))
    if not idx and family=='kuang' and i==1:
        # Nearly blank west end and perforated return beside the staircase.
        f.box(wall,7.5,.31,base,15.,.58,h*level_count)
        for k in range(48):
            f.box('coolbrick',6.1,-.183,base+k*.34,4.66,.43,.181)
            for u in range(13):
                f.box('coolbrick',3.91+u*.35,-.17,base+k*.34+.181,.141,.40,.16)
        f=f.turn(15.,0)
        d-=15.
    if not idx and family=='kuang' and i==2:
        f.box('coolbrick',5.52,.27,base,11.04,.65,h*level_count)
        f.box('cliff',14.63,.255,base,1.54,.61,h*level_count)
        for k in range(level_count):
            z=base+k*h
            pane(f,11.04,2.82,z,h-.03,'glass_sage')
            pane(f,d-15.4,15.4,z,h-.03,'glass_silver')
            f.box('aluminium',d-7.7,.08,z,15.4,.24,.073)
            f.box('steel',d-7.7,.12,z+h*.48,15.4,.18,.075)
        f=f.turn(15.4,0)
        ratio=(ratio*d-15.4)/(d-30.8)
        d-=30.8
    if family=='philosophy' and i==2:
        # Tall masonry screen around the end stair in ADINJU 94, image 1.
        high = base+level_count*h+3.68
        f.box('cliff',d*.5,2.18,base,d,4.59,high-base)
        f.box('ash',d*.5,2.17,high,d+.19,4.72,.14)
        f.box('shadow',d*.5,-.16,base+.39,d-1.45,.12,high-base-.74)
        for k in range(163):
            f.box('coolbrick',d*.5,-.233,base+.42+k*.114,d-1.82,.19,.082)
        for j in (0,d):
            f.box('cliff',j,-.09,base,.25,.56,high-base)
        return
    if family=='government' and not idx and i==3:
        f.box('coolbrick',d-1.62,-.1,base,3.24,.46,h*(level_count-1))
        for j,c in enumerate('圣达楼'):
            title(f,c,d-1.63,-.38,base+h*(level_count-1)-1.22-.96*j,.71,.73,'nickel')
    front_edge = idx==(1 if family=='astronomy' else 0) and i==front and not inner
    low,high = d*ratio-entrance/2,d*ratio+entrance/2
    if front_edge:
        portal = Batch(g.kit).turn(*f.at(d*ratio,0),f.a)
        depth,fit=porch(portal,family,entrance,n,h)
        group['front']=dict(xy=portal.at(0,0),toe=portal.at(0,-depth),axis=f.a,threshold=base,
                            width=entrance,depth=depth,sign=family)
        if family=='astronomy':
            for j in range(2,level_count):
                pane(portal,-entrance*.5,entrance,base+j*h,h-.09,'glass_shadow',inset=.16)
                portal.box('darkmetal',0,.025,base+j*h,entrance,.14,.16)
        portal.emit(family+"_portal")
    end_level=1 if family=='journalism' and not inner else level_count
    for level in range(end_level):
        z=base+h*level
        if front_edge and (h*level<fit-.02 or family=='astronomy'):
            pieces=((0,low),(high,d))
        else:
            pieces=((0,d),)
        for x0,x1 in pieces:
            length=x1-x0
            if length<.007:
                continue
            if family=='journalism' and not inner and length<3.2:
                f.box('darkmetal',x0+.04,.59,z,.25,.38,h)
                pane(f,x0,length,z+.1,h-.27,'glass_sage',inset=.72)
                continue
            if length<2.56:
                f.box(wall,(x0+x1)*.5,.25,z,length,.55,h-.003)
                continue
            count=max(1,round(length/pitch))
            width=length/count
            for u in range(count):
                pg=f.turn(x0+width*u,0)
                seed=level*13+u*23+i*11+idx*3
                bay(pg,family,level,u,width,base,h,seed,wall,level_count,inner)
    if d>13 and family not in ('journalism','archive','network'):
        f.rod('steel',(.53,-.18,base+.09),(.53,-.18,base+level_count*h),.091)
    if family=='network' and i==1:
        f.box('darkmetal',d*.5,-.303,base+h*3-.14,d+.34,.84,.21)


def model(kit,group,rows):
    g=kit.begin(group)
    family=group['key']
    count,h,_,_,risers,*_=FAMILIES[family]
    base=risers*.15
    group['bodies']=[]
    for idx,(row,code) in enumerate(zip(rows,group['ids'])):
        levels={'w1389329106':2,'w1389329107':3,'w1389329108':3,'w448907844':2,
                'r2531768.2':3,'w471432390':4}.get(code,count)
        upper = code=='w448907844'
        top=base+levels*h
        floors=Batch(kit)
        if not upper:
            floors.slab('gate',row,-1.1-.01*idx,base)
        for level in range(1,levels):
            z=base+h*level
            floors.slab('rhyolite',row,z-.23,z)
        floors.slab('ash',row,top-.21,top)
        roof(floors,row,top)
        floors.emit(code+'_slabs')
        for no,loop in enumerate(row['loops']):
            ring=Batch(kit)
            for i,j in edges(loop):
                add_edge(ring,group,idx,row,i,j,no>0,levels)
            if no==0 and family=='journalism':
                press(ring,row,base,h)
            ring.emit(code+'_outer' if no==0 else code+'_inner')
        group['bodies'].append(dict(id=code,levels=levels,height=top,projected_area=row['area'],
                                    hip_roof='roof' in row,upper_link=upper))
    x,y=group['anchor']
    a=group['yaw']
    def world(uv):
        u,v=uv
        return x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)
    for ob in kit.collection.objects:
        ob.location=(*world(ob.location.xy),ob.location.z)
        ob.rotation_euler.z+=a
        ob.data.name='mesh_'+ob.name
    front=group['front']
    for k in ('xy','toe'):
        front[k]=world(front[k])
    front['axis']+=a


def inspect(report):
    objects=0
    triangles=0
    areas=[]
    for g in report['groups']:
        c=bpy.data.collections[g['collection']]
        labels=[]
        t=0
        for ob in c.objects:
            mesh=ob.data
            if ob.type!='MESH' or not mesh.uv_layers or not np.isfinite(ob.matrix_world).all():
                raise ValueError(ob.name)
            if 'label' in ob:
                labels.append(ob['label'])
            loop=mesh.loop_triangles
            t+=len(loop)
            samples=np.empty(len(loop),dtype=np.float32)
            loop.foreach_get('area',samples)
            edge_ids=np.empty(len(mesh.loops),dtype=np.int32)
            mesh.loops.foreach_get('edge_index',edge_ids)
            counts=np.bincount(edge_ids,minlength=len(mesh.edges))
            if np.any(counts!=2):
                raise ValueError(('Check mesh boundary',ob.name,np.bincount(counts)))
            if not np.isfinite(samples).all() or min(samples)<=1e-9:
                raise ValueError(('Triangle area',ob.name,min(samples)))
            areas.append(float(min(samples)))
        if not labels:
            raise ValueError(('Unlabelled',g['key']))
        objects+=len(c.objects)
        triangles+=t
        g.update(objects=len(c.objects),triangles=t,lettering=labels)
    if triangles>3000000 or objects!=len(bpy.context.scene.objects) or list(bpy.utils.blend_paths()):
        raise ValueError('Review links, object count or budget')
    report.update(objects=objects,triangles=triangles,materials=len(bpy.data.materials),min_area=min(areas))


def build(src,out):
    started=time.monotonic()
    data=json.loads(src.read_text())
    report=data['report']
    out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='Xianlin · Faculties north of Du Xia'
    scene.unit_settings.system='METRIC'
    scene['attribution']=report['attribution']
    scene['source_sha256']=report['source_sha256']
    kit=Courts(data)
    for group in report['groups']:
        model(kit,group,[data['bodies'][i] for i in group['ids']])
        print(group['key'],len(kit.collection.objects),flush=True)
    if kit.font:
        bpy.data.fonts.remove(kit.font)
    bpy.context.view_layer.update()
    inspect(report)
    filename=str((out/'humanities.blend').resolve())
    bpy.ops.wm.save_as_mainfile(filepath=filename,compress=True)
    bpy.ops.wm.open_mainfile(filepath=filename)
    inspect(report)
    report['elapsed']=time.monotonic()-started
    (out/'humanities.json').write_text(json.dumps(report,ensure_ascii=False,indent=1)+'\n')
    print(report['objects'],report['triangles'],report['elapsed'])


if __name__=='__main__':
    build(*map(Path,sys.argv[1:]))

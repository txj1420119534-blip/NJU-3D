"""Instance the urban tree backdrop, roof units and lane paint. Units: m."""
from math import sin,cos,pi,tau
from random import Random

import bpy
from kit import COLOURS,Batch,Palette,mesh_check

COLOURS.update(back_asphalt='878780',back_grass='6e7556',back_paint='e0d8c7',
               back_lane='cec18f',back_roof='9b9991',back_vent='8c9695',
               zf_core='73959f',zf_curtain_glass='5c8a97',zf_cap='aab1af',
               zf_spacer='626670',zf_steel='869398')
SWATCHES=[
 '344825 54642c 768441 8d9044', '324124 354926 575d35 6c6d34',
 '243d2d 334d38 4c6542 5e7647','4e4921 705f2b 9b782f ae893c',
 '354524 57632a 657532 859148','5d3924 754331 925436 a94831',
 '435532 576832 747336 8a8b47']


def canopy(i):
    rng=Random(34435+i*17)
    k=i%len(SWATCHES)
    for j,col in enumerate(SWATCHES[k].split()):
        COLOURS['shade_leaf_%d_%d'%(k,j)]=col
    tree=Batch()
    h=rng.uniform(7.32,11.78)
    scale=rng.uniform(.217,.349)*h
    if k==5:h*=.886
    tree.rod('bark',(0,0,-.227),(.22,0,h*.662),rng.uniform(.124,.227),.414,7)
    # Small clusters, with holes against the sky and darker lower crowns.
    n=14
    for j in range(n):
        phi=j*2.399963
        a=h*(.511+.411*(j+.5)/n)+rng.uniform(-.25,.25)
        radius=scale*(.328+.534*sin(pi*(j+2)/n))*rng.uniform(.74,1.154)
        x,y=cos(phi)*radius,sin(phi)*radius
        if j>=n-2:x*=.55;y*=.55
        tree.rod('bark',(.12,0,min(.594*h,a-1.671)),(x*.89,y*.89,a),.097,.277,5)
        for l in range(10):
            size=scale*rng.uniform(.191,.347)
            r=scale*rng.uniform(.09,.412)
            t=l*2.4+phi
            xx=x+r*cos(t)
            yy=y+r*sin(t)
            zz=a+scale*rng.uniform(-.194,.223)
            tint=min(3,max(0,int(1.788+1.31*(zz/h-.65)+rng.uniform(-1.,1.26))))
            leaf='shade_leaf_%d_%d'%(k,tint)
            tree.ball(leaf,xx,yy,zz,size*rng.uniform(.91,1.445),size,
                      size*rng.uniform(.537,1.19),n=5,rings=3,angle=phi+t)
    return tree


def add(group,marks):
    palette=Palette('gulou_surround06')
    plant=Batch()
    for x,y,z,a,w,d,h,key in marks['plant']:
        ca,sa=cos(a),sin(a)
        def offset(u,v):return x+u*ca-v*sa,y+u*sa+v*ca
        k='back_vent' if h<1.48 else 'back_roof'
        plant.box(k,x,y,z+h*.49,w,d,h*1.02,a)
        plant.box('weather',x,y,z+h+.057,w+.151,d+.121,.127,a)
        if k=='back_vent':
            if min(w,d)<1.274:continue
            plant.rod('steel',(x,y,z+h+.119),(x,y,z+h+.183),.387,n=8)
            plant.rod('rail',(x,y,z+h+.181),(x,y,z+h+.194),.259,n=8)
            for i in (-2,-1,0,1,2):
                plant.box('silvery',*offset(0,i*.116),z+h+.209,.62,.036,.032,a)
        else:
            for s in (-1,1):
                plant.box('steel',*offset(w*.187,s*(.5*d+.018)),z+h*.517,
                          w*.32,.064,h*.31,a)
            plant.box('concrete',*offset(-.239*w,0),z+h+.37,.721,.669,.506,a)
    unit=plant.build('gulou_urban_plant_06',palette,group)
    paint=Batch()
    for x,y,z,u,v,h,left in marks['strokes']:
        d=((u-x)**2+(v-y)**2)**.5
        w=.078/d if not left else .061/d
        q,t=(y-v)*w,(u-x)*w
        paint.face('back_paint' if left else 'back_lane',
                   [(x-q,y-t,z+.026),(u-q,v-t,h+.026),(u+q,v+t,h+.026),(x+q,y+t,z+.026)])
    stripes=paint.build('gulou_urban_lane_06',palette,group)
    meshes=[]
    for i in range(21):
        g=canopy(i)
        label=f'gulou_urban_crown_{i:02}_06'
        data=g.mesh(label,palette)
        from model import uv0
        uv0(data)
        meshes.append(data)
    for j,(x,y,z,turn,scale,idx) in enumerate(marks['trees']):
        ob=bpy.data.objects.new(f'gulou_urban_green_{j:05}_06',meshes[int(idx)])
        group.objects.link(ob)
        ob.location=(x,y,z);ob.rotation_euler.z=turn
        ob.scale=(scale,)*3
    return dict(roof_units=mesh_check(unit.data),street_mark=mesh_check(stripes.data),
                canopy=sum(mesh_check(d) for d in meshes))

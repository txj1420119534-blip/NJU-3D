"""Pei Yi Li building. Shared design coordinates with campus2/west2.py.
A10651 plan, 10651 elevations, M108/M308 for fittings but not room locations.
One unit here becomes exactly 51/56.96 site metres at the library boundary.
"""
from math import pi,cos,sin,tau
from random import Random
import sys
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
from kit import Batch,Edge,COLOURS,letters
from halls6 import WorkingGrid,WEST,through
import joinery6 as j

COL='06 West joinery'
RIG='05 West rig'
S=WEST[1]
L1,L2,L3=1.548,6.05,10.478
A,B=-3.386,-7.226
IN,OUT=9.261,10.802
D=.32
WINDS=(9.46,12.125,20.02)
COLOURS.update(west_lime='dfd9cf',west_stone='a9a097',west_zinc='87827a',
       west_floor='c1b3a2',west_landing='b9aba0',west_step='a69683',
       west_fascia='b8ae9e',rose_pin='773927',old_rose='632a21',
       carved_pin='9b6640',iron_stair='4e4741',lip_west='725943',
       board_mat='146158',board_cream='b8b58d',briefing='eadac2',
       maple_strip='c79b65',terrazzo_joint='877c70',west_paint='ebe9e2',
       strap='786c60',west_diffuser='f2e6cf',west_copper='b58d58',
       deck='c5a580',beam_west='644031',dado_west='aaa193')


def object_grid(w,tag,n):
    a=WorkingGrid(w.scene.objects['gulou_bld_west_'+tag],WEST)
    if len(a.p)!=n:raise ValueError(('Unexpected West mesh',tag,len(a.p)))
    return a


def doors(w):
    a=object_grid(w,'level_01',1480)
    b=object_grid(w,'fittings_03',2320)
    g=Batch()
    for s in (-1,1):
        for c in WINDS:
            y=c*s
            hinge=1.0235,y-s*.493
            angle=-s*pi/2
            for grid,ids in (
                    (a,a.zone((.835,y-.498,L1-.005),(1.099,y+.498,4.049),48,True)),
                    (b,b.zone((.863,y-.484,2.65),(.939,y+.484,4.042),32))):
                grid.turn(ids,*hinge,angle)
                grid.p[ids,1]+=s*.023
            for z in (1.849,2.79,3.775):
                g.rod('west_copper',(1.107,hinge[1],z-.096),(1.107,hinge[1],z+.096),.021,.972,10)
            # The latch on the original mesh has no escutcheon or return.
            for k in (-1,1):
                v=hinge[1]+s*.023+k*.079
                g.box('brass',1.903,v,2.58,.066,.026,.245)
                g.rod('west_copper',(1.898,v,2.609),(1.898,v+.076*k,2.609),.021,.947,10)
                g.rod('west_copper',(1.913,v+.057*k,2.609),(1.745,v+.057*k,2.609),.016,1.35,10)
            g.box('west_stone',1.042,y,L1+.004,.35,.972,.014)
            g.box('brass',.738,y,4.957,.03,.437,.127)
            for t in (-1,1):g.box('iron_stair',.715,y+.197*t,4.951,.01,.005,.083)
    a.finish()
    b.finish()
    w.add('west','hinges',g,COL,WEST)
    return len(WINDS)*2


def split_slabs(w,g):
    """Trim three original boxes, then rebuild the west strip around the wells.
    The top landing sits east of the transverse roof, never under the low eave.
    """
    a=object_grid(w,'vestibule',872)
    for k,h in ((0,L2),(8,L3),(16,L1)):
        q=a.p[k:k+8]
        if not np.allclose(q.min(0)[:2],(-9.9,-28.24),atol=.0001) or abs(q[:,2].max()-h)>.001:
            raise ValueError(('Unexpected floor bounds',k))
        bottom=q[:,2].min()
        q[q[:,0]<-9.8,0]=A
        def floor(x0,x1,y0,y1):
            colour='west_floor' if k==16 else 'west_lime'
            g.box(colour,(x0+x1)/2,(y0+y1)/2,(h+bottom)/2,x1-x0,y1-y0,h-bottom)
        floor(-9.9,A,-8.605,8.605)
        if k in (0,8):floor(-12.516,-9.9,-8.466,8.466)
        for s in (-1,1):
            floor(-9.9,A,*sorted((11.463*s,28.24*s)))
            if k!=16:
                # The old, 232 mm partition on level one ends at 5.789.
                # Set the new face proud and overlap the slab. With the
                # old depth these surfaces coincided at |Y|=8.606, and the
                # previous constant-height wall left a slit above level two.
                base=L1 if k==0 else L2
                for edge in (8.493,11.576):
                    sign=1 if edge<9 else -1
                    g.box('west_lime',-6.345,s*edge,.5*(base+h),6.571,.246,h-base+.012)
                    g.box('dado_west',-6.345,s*(edge+sign*.127),base+.637,
                          6.515,.034,1.274)
                    g.box('west_nut',-6.345,s*(edge+sign*.136),base+1.285,
                          6.529,.046,.053)
                # Wall on the attic level follows the slope of the roof.
                if k==8:
                    for edge in (8.493,11.576):
                        x=-5.495
                        g.box('west_lime',x,edge*s,L3+1.09,4.222,.223,2.18)
                        g.box('beam_west',x,edge*s,L3+2.189,4.24,.226,.159)
    a.finish()


def handrail(g,a,b,width=.047):
    g.rod('old_rose',a,b,width,1.,10)
    g.rod('carved_pin',Vector(a)+Vector((0,0,.039)),Vector(b)+Vector((0,0,.039)),width*.63,1.,9)


def flight(g,p,q,y,width,z0,z1,count,rail_side):
    dy=y+rail_side*(width/2-.068)
    pitch=(q-p)/count
    rise=(z1-z0)/count
    axis=1 if pitch>0 else -1
    for i in range(count):
        x=p+pitch*(i+.5)
        z=z0+rise*(i+1)
        g.box('west_step',x,y,z-.127,abs(pitch),width,.254)
        g.box('west_landing',x,y,z-.026,abs(pitch)+.009,width+.015,.053)
        edge=x-.5*pitch
        g.box('west_stone',edge,y,z-.026,.043,width-.009,.059)
        for k in (.023,.043):
            g.box('lip_west',edge+k*axis,y,z-.001,.006,width-.126,.005)
        major=i in (0,count-1)
        h=.992 if major else .924
        g.rod('rose_pin' if major else 'iron_stair',(x,dy,z-.03),(x,dy,z+h),.049 if major else .022,1.,9)
        if major:
            g.ball('old_rose',x,dy,z+h,.081,.081,.082,12,7)
            g.box('rose_pin',x,dy,z+.092,.137,.137,.204)
        for dh in (.171,.796):
            g.rod('west_copper',(x,dy,z+dh),(x,dy,z+dh+.048),.049 if major else .033,.89,9)
        if i:
            g.rod('iron_stair',(x-pitch,dy,z+.206-rise),(x,dy,z+.206),.023,1.,7)
            g.rod('iron_stair',(x-.46*pitch,dy,z+.19-.46*rise),
                  (x-.46*pitch,dy,z+.926-.46*rise),.014,1.,7)
    handrail(g,(p+pitch*.5,dy,z0+rise+.906),(q-pitch*.5,dy,z1+.906))
    # Painted inclined underside. Shallow rectangular mouldings define each side.
    def beam(y0,w,depth,thickness,k):
        u,v=sorted(((p,z0+rise*.5-depth),(q,z1+rise*.5-depth)))
        g.add(k,[(x,y0+side*w*.5,z-h) for h in (thickness,0) for x,z,side in
                  ((*u,-1),(*v,-1),(*v,1),(*u,1))],
              [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    beam(y,width,.197,.132,'west_fascia')
    for s in (-1,1):beam(y+s*(width*.5-.046),.085,.162,.204,'old_rose')


def stairs(w):
    g=Batch()
    split_slabs(w,g)
    for s in (-1,1):
        # Below the front datum there is a rear entrance on the lower grade.
        # Model its flight and landing only; no guessed lower laboratory plan.
        base=-1.524
        toe=A-18*.291
        flight(g,toe,A,s*OUT,1.322,base,L1,18,-s)
        g.box('west_lime',(toe-9.786)*.5,s*10.034,base-.119,toe+9.786,2.858,.238)
        g.box('west_lime',(A-9.786)*.5,9.266*s,base-.119,A+9.786,1.322,.238)
        for side in (8.501,11.574):
            g.box('west_lime',-6.37,s*side,-.074,6.766,.202,3.11)
        # Both pairs of returns fit beneath the tiled eaves.
        for floor,(low,high) in enumerate(((L1,L2),(L2,L3))):
            turn=.5*(low+high)
            flight(g,A,B,s*IN,1.311,low,turn,12,s)
            flight(g,B,A,s*OUT,1.321,turn,high,12,-s)
            g.box('west_landing',.5*(B-9.717),s*10.034,turn-.139,9.717+B,2.858,.278)
            g.box('lip_west',B-.117,s*10.034,turn+.001,.036,2.591,.004)
            g.box('west_stone',-8.421,s*10.034,turn-.204,2.454,2.868,.118)
            handrail(g,(B+.16,s*(IN+.588),turn+.906),
                     (B+.16,s*(OUT-.592),turn+.906+(high-low)/24))
            if not floor:
                handrail(g,(A-.16,s*(OUT-.592),high+.906),(A-.16,s*(IN+.588),high+.906+(L3-L2)/24))
        g.box('old_rose',A-.067,s*10.029,L1+.231,.266,.204,.501)
        # Fixed gap cover on the upstairs landing.
        for p,z in ((A,L1),(A,L2)):
            g.box('west_zinc',p+.053,s*10.036,z+.004,.047,2.758,.009)
    w.add('west','wells',g,COL,WEST)


def layers(w):
    import seminar6,westrun6
    n=doors(w)
    stairs(w)
    for k,power in (('drop_lamp',2.4),('display_face',.61),
                    ('indigo_mark',.12),('west_diffuser',1.37)):
        mat=w.p[k]
        node=mat.node_tree.nodes.get('Principled BSDF')
        node.inputs['Emission Color'].default_value=mat.diffuse_color
        node.inputs['Emission Strength'].default_value=power
    for tag in ('corridor','level_01','rear_stairs_1','rear_stairs_-1','lecture','east'):
        m=w.scene.objects['gulou_bld_west_'+tag].data
        for idx,material in enumerate(m.materials):
            if material.name=='gulou_mat_west_pane_01' or (
                material.name=='gulou_mat_west_reflection_01' and tag not in ('east','level_01')):
                m.materials[idx]=w.p['clear_glass']
    return dict(operable=n,scale=S,academic=seminar6.principal(w),circuit=westrun6.layers(w))


def check(sc):
    dg=bpy.context.evaluated_depsgraph_get()
    result={}
    def head(x,y,z,index):
        t=Vector((x,y,z+.123))*S
        ok,q,_,_,o,_=sc.ray_cast(dg,t,Vector((0.,0.,-1.)),distance=.32)
        if not ok or abs(q.z-S*z)>.014:raise ValueError(('West step',index,t,q,o and o.name,z))
        ok,p,_,_,o,_=sc.ray_cast(dg,q+Vector((0,0,.021)),Vector((0,0,1)),distance=9)
        h=p.z-q.z if ok else 9.
        if h<1.968:raise ValueError(('West head',index,q,h,o.name))
        return h
    result['entrance']=[head(5.386-.289*(i+.5),0.,.12+(L1-.12)*(i+1)/9,i) for i in range(9)]
    result['foyer']=through(sc,WEST,[(10.917,0),(5.501,0)],.121,.292)
    result['hall']=through(sc,WEST,[(2.746,0),(-.724,0)],L1,.292)
    result['lecture_path']=through(sc,WEST,[(-.806,10.81),(1.08,10.81),(1.08,6.177),(-7.413,6.177),
                                              (-7.413,-6.183),(-1.416,-6.183)],L3,.292)
    for s in (-1,1):
        for c in WINDS:
            result[f'door_{s}_{c}']=through(sc,WEST,[(-.71,c*s),(2.566,c*s)],L1,.292)
        for c in (5.84,12.805,20.42):
            result[f'back_{s}_{c}']=through(sc,WEST,[(-.71,c*s),(-6.225,c*s)],L1,.292)
        result[f'corridor_{s}']=through(sc,WEST,[(-.804,0),(-.804,s*26.864)],L1,.292)
        for lev,(low,high) in enumerate(((L1,L2),(L2,L3))):
            t=.5*(low+high)
            stairs=[]
            for c,x0,dx,j in ((IN,A,-D,0),(OUT,B,D,12)):
                for i in range(12):
                    z=low+(high-low)*(i+j+1)/24
                    for u in (-.311,0.,.311):
                        for v in (-.117,.0,.117):stairs.append(head(x0+dx*(i+.5)+v,s*c+u,z,(s,lev,i+j)))
            stairs_down=through(sc,WEST,[(-.804,s*IN),(A+.058,s*IN)],low,.292)
            landing=through(sc,WEST,[(B-.056,s*IN),(B-.659,s*IN),(B-.659,s*OUT),(B-.061,s*OUT)],t,.292)
            stairs_up=through(sc,WEST,[(A+.061,s*OUT),(-.804,s*OUT)],high,.292)
            result[f'stair_{s}_{lev}']=dict(min_headroom=min(stairs),pairs=len(stairs),
                        down=stairs_down,turn=landing,up=stairs_up)
    import westrun6
    westrun6.review(sc,result)
    return result

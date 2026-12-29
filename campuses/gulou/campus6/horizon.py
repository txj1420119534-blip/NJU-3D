"""Independent urban context library, clipped to the actual rim of Gulou."""
import sys
import json
from pathlib import Path
from random import Random
import numpy as np
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from kit import Batch,edges,Palette,mesh_check,json_write
from district import light,aim,shoot


def city(g,r,detail=False):
    key=r['id']
    z0,z1=r['z']
    low=r['ground']+z0
    high=r['ground']+z1
    h=high-low
    special=bool(r['group'])
    glazed=special or (z1>62 and key%3!=1)
    rng=Random(key)
    glass=rng.choice(('sky_glass','glass','steel','zinc'))
    wall=rng.choice(('weather','sand','limestone','concrete','lightstone','plaster','taupe','silvery'))
    if glazed:wall='sky_glass' if special or key%3 else 'steel'
    if special:glass='glass' if z0!=137 else 'zinc'
    if z0>=369:wall='zinc'
    if special and detail and z0<369:
        glass='zf_cap' if z0==137 else 'zf_spacer'
        wall='zf_curtain_glass' if z0>34 else 'zf_core'
    ring=r['ring']
    g.wall(wall,ring,low-(.038 if z0>0 else 5.31),high)
    floors=max(1,round(h/(4.15 if special else 3.687 if glazed else 3.32)))
    for e in edges(g,ring):
        L=e.length
        d=L*.5
        if L<.452:continue
        if z0>=369:
            for i in range(15):
                e.face('steel',d,.037,low+(i+.42)*h/15,L,.738)
            continue
        span=.996 if glazed else rng.uniform(.697,.94)
        for j in range(floors):
            v=low+(j+.514)*(h/floors)
            e.face(glass,d,.042,v,L*span,(.253 if glazed else .49)*h/floors)
        if L>4.63:
            n=max(1,round(L/(2.67 if special else 4.117 if glazed else 3.527)))
            for i in range(1,n):
                e.face('silvery' if glazed else wall,L*i/n,.093,(low+high)/2,
                       .184 if special else .279 if glazed else .694,h)
        if L>7.1 and h>18 and not glazed and key%3==0:
            e.face(wall,.218*L,.141,.5*(high+low),min(.117*L,2.61),h)
        if special or not glazed:
            e.face('zinc',d,.096,high-.087,L,.184)
        if h>72 and not special:
            e.face('porcelain',d,.104,high-1.163,L,1.25)
        if special and z0>20 and z0<334:
            e.box('silvery',.099,.011,.5*(low+high),.253,.462,h)


def build(src,out,test,readings=None,margin=None):
    raw=json.loads(src.read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='Gulou 06 | Surrounds'
    scene.unit_settings.system='METRIC'
    group=bpy.data.collections.new('G06_context')
    group['attribution']=raw['report']['attribution']
    group['accuracy']='Outside campus. Heights from map or inferred. Not a survey.'
    scene.collection.children.link(group)
    palette=Palette('far_city_06')
    assets={}
    def commit(g,label,palette=palette):
        o=g.build('gulou_urban_'+label+'_06',palette,group)
        assets[label]=mesh_check(o.data)
        return o
    mask=set()
    revision={}
    if margin:
        from surround6 import add
        data=json.loads(margin.read_text())
        assets.update(add(group,data))
        revision['margin']=data['report']
    if readings:
        from backdrop6 import load,TOWER,FLATS
        mask={TOWER,FLATS}
        data=json.loads(readings.read_text())
        g,detail=load(raw['towers'],data)
        ob=commit(g,'north_context',Palette('gulou_skyline06'))
        ob['osm_keys']=','.join(map(str,sorted(mask)))
        revision.update(skyline=data,massing=detail)
    for token,selected in [('zifeng',lambda b:b['group']),
                            ('towers',lambda b:not b['group'] and b['z'][1]>54),
                            ('city',lambda b:not b['group'] and b['z'][1]<=54)]:
        g=Batch()
        records=[b for b in raw['towers'] if selected(b) and b['id'] not in mask]
        for b in records:city(g,b,margin is not None)
        obj=commit(g,token,Palette('gulou_zifeng06') if margin and token=='zifeng' else palette)
        obj['osm_keys']=','.join(str(b['id']) for b in records)
        if token=='zifeng':
            obj['osm_relation']='21635107'
            if abs(obj.dimensions.z-456.21)>.003:raise ValueError(obj.dimensions.z)
    apron=Batch()
    for i,s in enumerate(raw['apron']):
        finishes=('back_asphalt','back_grass') if margin else ('zinc','moss')
        apron.add(finishes[i],s['vertices'],s['faces'])
    apron.box('olive',0,0,-28,7030,7200,1)
    commit(apron,'streets',Palette('offcampus_06'))
    light(scene)
    aim(scene,(-415,-1314,456),(-94,37,72),42)
    out.mkdir(parents=True,exist_ok=False)
    dst=out/'context.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dst),use_scripts=False,load_ui=False)
    check=bpy.data.collections['G06_context']
    if sum(mesh_check(m) for m in {o.data for o in check.objects})!=sum(assets.values()):raise ValueError('Reopen')
    if margin and sum(o.name.startswith('gulou_urban_green_') for o in check.objects)!=revision['margin']['trees']:
        raise ValueError('Context tree count')
    json_write(out/'context.json',dict(**raw['report'],triangles=assets,**revision))
    print('Urban geometry reopened',assets,flush=True)
    if test:
        scene=bpy.context.scene
        for key,eye,look,lens in [('skyline',(-415,-1314,496),(-94,37,110),39),
                                  ('tower',(-21,-153,77),(161,413,194),27),
                                  ('urban',(-183,-196,861),(-52,31,23),24)]:
            aim(scene,eye,look,lens)
            shoot(scene,out/(key+'.png'),644,412,4)


if __name__=='__main__':
    fit=Path(sys.argv[sys.argv.index('--skyline')+1]) if '--skyline' in sys.argv else None
    margin=Path(sys.argv[sys.argv.index('--margin')+1]) if '--margin' in sys.argv else None
    build(Path(sys.argv[1]),Path(sys.argv[2]).resolve(),'--render' in sys.argv,fit,margin)

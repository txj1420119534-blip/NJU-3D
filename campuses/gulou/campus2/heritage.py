"""Rebuild the two older studies, then add a reversible joinery / presentation pass."""
import argparse
import json
from math import cos, sin, radians, tau
from pathlib import Path
import subprocess
import sys
import tempfile

import bpy
from mathutils import Vector

BASE = Path(__file__).resolve().parents[1] / 'campus'
sys.path[:0] = [str(BASE), str(BASE.parent/'court')]
import check
from build import group
from auditorium import Batch, area


def fit(g, key, bevel=.003):
    ob = g.finish(key)
    ob.name = 'gulou_bld_'+key+'_02'
    ob.data.name = ob.name
    if bevel:
        edge = ob.modifiers.new('Rolled edges', 'BEVEL')
        edge.width = bevel
        edge.segments = 2
        edge.limit_method = 'ANGLE'
        edge.harden_normals = True
    return ob


def sun(strength, height, angle):
    light = next(o for o in bpy.context.scene.objects if o.type=='LIGHT' and o.data.type=='SUN')
    light.data.energy = strength
    light.data.angle = radians(1.05)
    light.rotation_euler = (radians(90-height), 0, radians(angle))


def north():
    from north_lobby import F1
    group('North | Door hardware and panelling')
    p = {k:bpy.data.materials['gulou_mat_north_'+k+'_01']
         for k in ('oak','oak_post','bronze','veneer','rosewood','opal','dado')}
    # The original closed leaves terminate at x = +/- 13 mm.
    for s, side in [(1,'w'),(-1,'e')]:
        g = Batch(p)
        if s==1:
            g.box('rosewood',.919,-.069,1.05,.089,.035,2.094)
            g.box('bronze',.919,-.087,1.05,.009,.004,2.083)
            g.box('rosewood',.916,0,1.05,.022,.094,2.09)
        for v in (-1,1):
            for h in (.255,.52,.657):
                g.box('oak',s*.453,v*.058,h,.563,.018,.022)
            for i in range(5):
                g.box('oak_post',s*(.209+i*.122),v*.057,.387,.018,.019,.26)
            for h in (.285,1.853):
                g.box('bronze',s*.108,v*.052,h,.19,.011,.046)
                for i in range(3):
                    g.rod('bronze',(s*(.052+i*.056),v*.057,h),(s*(.052+i*.056),v*.064,h),.008)
        fit(g,'north_astragal_'+side,.0015).parent = bpy.data.objects['gulou_bld_north_hinge_'+side]
    # Pilaster panel mouldings and paired milk-glass shades fixed to the hall piers.
    g = Batch(p)
    for s in (-1,1):
        x = s*2.39
        for y in (-4.397,-8.944):
            for i in (-1,1):
                g.box('oak_post',x+i*.143,y+.183,F1+.68,.021,.024,.786)
                g.box('oak',x,y+.184,F1+.68+i*.386,.29,.024,.02)
                g.box('oak_post',x+i*.142,y+.172,F1+2.106,.029,.034,1.715)
            g.box('bronze',x,y+.169,F1+1.945,.11,.028,.29)
            g.rod('bronze',(x,y+.164,F1+1.876),(x,y+.351,F1+1.876),.019)
            for z,r,key in [(1.871,.111,'bronze'),(1.903,.092,'bronze'),
                            (1.935,.088,'opal'),(2.134,.098,'bronze')]:
                g.rod(key,(x,y+.318,F1+z),(x,y+.318,F1+z+(.199 if key=='opal' else .027)),r,24)
            for j in range(6):
                a = j*tau/6
                u,v = x+.088*cos(a),y+.318+.088*sin(a)
                g.rod('bronze',(u,v,F1+1.919),(u,v,F1+2.145),.005)
    fit(g,'north_pier')
    group('North | Practical lights')
    for i in (-1,1):
        for y in (-4.397,-8.944):
            area('pier', (i*2.39,y+.45,F1+2.045),(i*2.39,y,F1+2.13),11,.32,(1,.59,.28))
    sun(4.8,34,30)
    bpy.context.scene['edition'] = 'campus-02 / speculative lanterns and fittings on campus-01 structure'


def hall():
    p = {m.name.removeprefix("gulou_mat_chapel_")[:-3]:m for m in bpy.data.materials if m.name.startswith('gulou_mat_chapel_')}
    p.update({m.name.removeprefix("gulou_mat_hall_")[:-3]:m for m in bpy.data.materials if m.name.startswith('gulou_mat_hall_')})
    group('08 Auditorium | Soffits and fascia')
    b = Batch(p)
    # Transom fittings, drip edges and downpipes secured at each outer corner.
    for s in (-1,1):
        for i in range(19):
            u = s*(4.517+.162*i)
            b.box('shadow',16.973,u,5.288,.108,.083,.084)
        for z,w in ((.19,.12),(.44,.035),(5.17,.043),(5.345,.075)):
            b.box('stone',16.99,5.975*s,z,.148,3.056,w)
        for z in (.23,1.67,3.46,4.93):
            b.rod('ironwork',(16.936,7.49*s,z),(17.018,7.545*s,z),.033)
        b.rod('lead',(17.018,7.545*s,-.52),(17.018,7.545*s,5.187),.052,18)
        for z in (.23,1.67,3.46,4.93):
            b.rod('ironwork',(17.018,7.545*s,z-.035),(17.018,7.545*s,z+.035),.061,18)
        b.rod('lead',(17.018,7.545*s,-.505),(17.204,7.545*s,-.648),.052,18)
        for j in range(3):
            u = j*2.64-2.64
            b.box('ironwork',14.727,u+.796*s,6.766,.083,.028,1.576)
            for i in range(4):
                b.box('bronze',14.762,u+.796*s,6.12+i*.423,.039,.058,.077)
    fit(b,'chapel_masonry')
    b = Batch(p)
    # Reeded fascia and thin metal band follow the curved stage front at 52 chords.
    for i in range(52):
        a,c = (6.23*(j/26-1) for j in (i,i+1))
        for z,r in ((.123,.014),(.613,.008),(.639,.009)):
            b.rod('bronze',*((-9.191-.94*(t/6.23)**2,t,z) for t in (a,c)),r)
    for i in range(26):
        y = 6.23*((i+.5)/13-1)
        x = -9.192-.94*(y/6.23)**2
        for j in (-1,0,1):
            t = y+j*.079
            b.rod('edge',(x-.05,t,.156),(-9.184-.94*(t/6.23)**2,t,.59),.014)
    # Fabric fringe, metal louver rails across the 27 light boxes.
    for i in range(236):
        y = (i-117.5)*.049
        z = 6.054+.015*cos(4.7*i)
        x = -10.301+.025*sin(.63*i)
        b.rod('gold',(x,y,z),(x-.092,y,6.158),.009,6)
    for i in range(9):
        for y in (-2.862,0,2.862):
            for j in range(7):
                b.box('steel',-7.685+i*2.265,y+.168*(j-3),7.342,.434,.013,.035)
    fit(b,'chapel_fascia',.002)
    group('09 Auditorium | Lecture lighting')
    for s in (-1,1):
        for j in range(3):
            src = bpy.data.lights.new('Framed beam','SPOT')
            src.energy = [370,475,535][j]
            src.color = (1.,.64,.34)
            src.shadow_soft_size = .13
            src.spot_size = radians(42)
            src.spot_blend = .83
            ob = bpy.data.objects.new('Lecture beam',src)
            bpy.context.collection.objects.link(ob)
            ob.location = (-9.59,s*(1.52+.91*j),6.574)
            target = Vector((-11.4-.4*j,s*(2.63+1.05*j),.89))
            ob.rotation_euler = (target-ob.location).to_track_quat('-Z','Y').to_euler()
    for light in bpy.data.lights:
        if light.name.startswith('gulou_hall_aisle'):
            light.energy *= .38
        if light.name.startswith('gulou_hall_house'):
            light.energy *= .30
            light.color = (.65,.78,1.)
    p['lamp'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 3.6
    sun(4.15,28,58)
    bpy.context.scene['edition'] = 'campus-02 / lecture lighting, metalwork and downpipes inferred'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('key',choices=('north','hall'))
    parser.add_argument('dest',type=Path)
    parser.add_argument('--previous',type=Path,help='Optional unmodified campus-01 source directory')
    args = parser.parse_args()
    key = args.key
    out = args.dest.resolve()
    out.mkdir(exist_ok=True,parents=True)
    target, report = out/(key+'.blend'),out/(key+'-qa.json')
    if target.exists() or report.exists():
        raise FileExistsError(out)
    with tempfile.TemporaryDirectory(dir=out) as temp:
        if not args.previous:
            subprocess.run([sys.executable,'-I',str(BASE/(key+'.py')),temp],check=True)
        source = (args.previous or Path(temp)).resolve()/target.name
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
        {'hall':hall,'north':north}[key]()
        bpy.context.view_layer.update()
        bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
    result = check.inspect(target)
    with report.open('x') as f:
        json.dump(result,f,indent=2)


if __name__=='__main__':
    main()

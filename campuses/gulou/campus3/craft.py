"""Gulou 03. Non-destructive layer of survey-independent finish and fitting studies.

Run from bpy 4.5 against one standalone library at a time. No source imagery is
loaded, embedded, or used at runtime. Set dressing is for visual research.
"""
from argparse import ArgumentParser
from math import pi, sin, cos, tau
from pathlib import Path
from random import Random
import hashlib
import json
import sys

import bpy
from mathutils import Matrix

HERE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(HERE/'campus'),str(HERE/'study')]
from fabric import Parts
from model import uv0

# Each treatment uses metric object coordinates. Noise frequencies are cycles
# per metre. The extra relief is chained *after* the old mortars and baked maps.
#                    frequency, stretch, roughness contrast, bump distance
RECIPES={
    'brick':(18,(1,1,1.45),.28,.0023),
    'granite':(74,(1,1,1.2),.36,.0018),
    'terrazzo':(98,(1,1,1),.48,.00055),
    'glaze':(34,(1,1,1),.29,.00053),
    'paint':(40,(1,1,1),.16,.00058),
    'veneer':(3.7,(17,18,1.05),.28,.00096),
    'rail':(4.2,(1.04,16,19),.27,.00078),
    'brass':(27,(2,2,.41),.45,.00048),
    'glass':(2.25,(1,1,.3),.08,.00054),
    'weave':(125,(1,.61,1.55),.14,.00125)
}
ROLES={
    'granite':'sill stone carve granite schist grout paver plinth ash',
    'terrazzo':'floor cream ivory jade rust',
    'glaze':'slate tile pan roll ridge',
    'paint':'lime wheat pearl white plaster dado ceiling',
    'veneer':'panel wood oak_post red veneer rosewood walnut board maple pine',
    'rail':'oak rail rafter edge',
    'brass':'steel brass bronze iron ironwork grille lead',
    'glass':'pane glass window lobby_panes glass_cloud glass_tree reflection',
    'weave':'chair curtain velvet carpet piping valance linen'
}
ROLE={name:family for family,names in ROLES.items() for name in names.split()}


def finish_group(family):
    """One editable shader group per family, shared between material variants."""
    scale,stretch,contrast,distance=RECIPES[family]
    tree=bpy.data.node_groups.new('Gulou 03 | '+family,'ShaderNodeTree')
    new=tree.nodes.new
    link=tree.links.new
    for mode in ('INPUT','OUTPUT'):
        for name,t in [('Colour','Color'),('Polish','Float'),('Normal','Vector')]:
            tree.interface.new_socket(name=name,in_out=mode,socket_type='NodeSocket'+t)
    def node(kind,x,y):
        n=new(kind)
        n.location=x,y
        return n
    src=node('NodeGroupInput',-1250,630)
    dest=node('NodeGroupOutput',530,445)
    co=node('ShaderNodeTexCoord',-1260,236)
    def noise(v,x,y,size,detail,warp):
        vm=node('ShaderNodeVectorMath',x,y)
        vm.operation='MULTIPLY'
        vm.inputs[1].default_value=v
        link(co.outputs['Object'],vm.inputs[0])
        n=node('ShaderNodeTexNoise',x+195,y)
        link(vm.outputs[0],n.inputs['Vector'])
        for key,val in zip(('Scale','Detail','Roughness','Distortion'),(size,detail,.59,warp)):
            n.inputs[key].default_value=val
        return n.outputs['Fac']
    def ramp(fac,x,y,bottom,top,a=.285,b=.715):
        n=node('ShaderNodeValToRGB',x,y)
        l,r=n.color_ramp.elements
        l.position,r.position=a,b
        l.color,r.color=(*bottom,1),(*top,1)
        link(fac,n.inputs[0])
        return n.outputs[0]
    timber=family in ('veneer','rail')
    grain=noise(stretch,-1020,-240,scale,2.55,.52 if timber else .113)
    weather=family in ('brick','granite','glaze','brass')
    stain=noise((1,1,.28),-1020,212,2.8 if family!='brass' else 8.1,3.15,.21) if weather else grain
    dark,pale={
        'brick':((.46,.465,.414),(1.29,1.27,1.18)),
        'granite':((.52,.487,.435),(1.18,1.18,1.17)),
        'glaze':((.46,.51,.56),(1.47,1.47,1.38)),
        'brass':((.4,.58,.54),(1.21,1.13,1.05)),
        'paint':((.861,.865,.852),(1.093,1.091,1.084)),
        'glass':((.76,.84,.88),(1.12,1.13,1.14)),
        'weave':((.48,.49,.45),(1.45,1.45,1.43)),
        'terrazzo':((.36,.345,.30),(1.242,1.23,1.212))
    }.get(family,((.41,.35,.28),(1.42,1.34,1.25)))
    tint=ramp(stain,-464,400,dark,pale,.228,.613)
    blend=node('ShaderNodeMixRGB',-98,610)
    blend.blend_type='MULTIPLY'
    blend.inputs[0].default_value=.91
    link(src.outputs[0],blend.inputs[1])
    link(tint,blend.inputs[2])
    link(blend.outputs[0],dest.inputs[0])
    # Signed variation stays centred on the original roughness texture.
    rough=node('ShaderNodeMath',-370,63)
    rough.operation='MULTIPLY_ADD'
    link(stain,rough.inputs[0])
    rough.inputs[1].default_value=-contrast
    rough.inputs[2].default_value=.5*contrast
    add=node('ShaderNodeMath',-100,74)
    add.operation='ADD'
    add.use_clamp=True
    link(src.outputs[1],add.inputs[0])
    link(rough.outputs[0],add.inputs[1])
    link(add.outputs[0],dest.inputs[1])
    bump=node('ShaderNodeBump',-95,-201)
    bump.inputs['Strength'].default_value=.62
    bump.inputs['Distance'].default_value=distance
    link(src.outputs[2],bump.inputs['Normal'])
    link(grain,bump.inputs['Height'])
    link(bump.outputs['Normal'],dest.inputs[2])
    return tree


def finish_all():
    groups={}
    changes={}
    for m in bpy.data.materials:
        if not m.use_nodes or not m.name.startswith('gulou_mat_'):
            continue
        stem=m.name.removeprefix('gulou_mat_').split('.')[0].rsplit('_',1)[0]
        if stem.split('_')[0] in ('north','east','west','hall','chapel','museum','site','craft'):
            stem=stem.split('_',1)[1]
        family='brick' if stem.startswith('brick') else ROLE.get(stem)
        if not family:
            continue
        n=m.node_tree.nodes
        bs=n.get('Principled BSDF')
        if bs is None:
            continue
        if family not in groups:
            groups[family]=finish_group(family)
        link=m.node_tree.links.new
        g=n.new('ShaderNodeGroup')
        g.node_tree=groups[family]
        g.label='03 / '+family
        g.width=200
        g.location=bs.location.x-250,bs.location.y+285
        for i,k in enumerate(('Base Color','Roughness','Normal')):
            port=bs.inputs[k]
            if port.is_linked:
                link(port.links[0].from_socket,g.inputs[i])
            elif k=='Normal':
                geo=n.new('ShaderNodeNewGeometry')
                geo.location=g.location.x-222,g.location.y+70
                link(geo.outputs['Normal'],g.inputs[i])
            else:
                g.inputs[i].default_value=port.default_value
            link(g.outputs[i],port)
        if family=='glass':
            bs.inputs['IOR'].default_value=1.513
            bs.inputs['Coat Weight'].default_value=.33
            bs.inputs['Coat Roughness'].default_value=.081
        elif family in ('rail','veneer','terrazzo'):
            bs.inputs['Coat Weight'].default_value=.2 if family!='terrazzo' else .29
            bs.inputs['Coat Roughness'].default_value=.215
        elif family=='weave':
            bs.inputs['Sheen Weight'].default_value=.235
            bs.inputs['Sheen Roughness'].default_value=.68
        elif family=='brass':
            bs.inputs['Metallic'].default_value=max(.55,bs.inputs['Metallic'].default_value)
        m['study03']=family
        changes[m.name]=family
    return changes


def swatches():
    p={}
    for key,col,r in [
            ('bronze','bb8c4b',.29),('walnut','6c3528',.31),('iron','343134',.47),
            ('linen','b2b5a5',.79),('ivory','e7dbc0',.47),('slate','294341',.71),
            ('paper','ebdfc0',.76),('red','7f352a',.38),('jade','324846',.4),
            ('dado','a8927c',.71),('velvet','224045',.81),('oak','975231',.39)]:
        m=bpy.data.materials.new('gulou_mat_craft_'+key+'_03')
        m.diffuse_color=tuple((x/255)**2.2 for x in bytes.fromhex(col))+(1.,)
        m.use_nodes=True
        bs=m.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value=m.diffuse_color
        bs.inputs['Roughness'].default_value=r
        p[key]=m
    return p


def attach(g,p,key,col,angle=0,scale=1):
    title='gulou_bld_'+key+'_fittings_03'
    mesh=g.mesh(title,p)
    if angle or scale!=1:
        mesh.transform(Matrix.Rotation(angle,4,'Z') @ Matrix.Scale(scale,4))
    uv0(mesh)
    if mesh.validate():
        raise ValueError('Unexpected degeneracy in '+title)
    ob=bpy.data.objects.new(title,mesh)
    bpy.data.collections[col].objects.link(ob)
    # The dorms have 68 gathered curtains plus hundreds of discontinuous
    # hems and fine guides. Preserve their silk-thin edge instead of adding
    # thousands of unnecessary bevel segments in the campus shot.
    if key not in ('jia','bing','xin','wu','se','sw'):
        mod=ob.modifiers.new('Craft | softened arrises','BEVEL')
        mod.width=.0014
        mod.segments=2
        mod.limit_method='ANGLE'
        mod.harden_normals=True
    ob['status']='Interpretation. Removable layer of nonstructural details.'
    return ob


def north(g):
    # A coffer surround, corner diamonds, pier shoes, caged pendant.
    # Lowest central point remains above 3.5 m absolute (F1=1.065).
    for side in (-1,1):
        x=side*2.151
        for y in (-8.944,-4.397):
            for z,w,h,mat in [(1.19,.47,.022,'bronze'), (2.201,.426,.033,'walnut'),
                               (3.95,.373,.027,'walnut'), (4.061,.425,.018,'bronze')]:
                g.box(mat,2.39*side,y,z,w,w,h)
            for sy in (-1,1):
                g.box('oak',2.214*side,y+sy*.128,3.087,.033,.019,1.56)
            for z in (2.311,3.847):
                g.box('bronze',2.211*side,y,z,.024,.294,.018)
            for x2 in (-.092,0,.092):
                g.rod('bronze',(2.39*side+x2,y+.167,2.019),
                      (2.39*side+x2,y+.185,2.019),.006,n=10)
        g.box('oak',x,-6.68,4.317,.034,3.91,.055)
        g.box('oak',0,-6.68+1.947*side,4.317,4.332,.039,.055)
        for yc in (-8.944,-4.397):
            g.box('walnut',0,yc+.17*side,4.197,4.34,.034,.041)
            g.box('bronze',0,yc+.17*side,4.177,4.325,.052,.011)
            for j in range(19):
                c=(j-9)*.218
                g.box('ivory',c,yc+.159*side,4.254,.089,.034,.072)
    for y,bottom in [(-6.653,3.853),(-6.41,8.185)]:
        for k in range(8):
            a=k*tau/8
            points=[(r*cos(a),y+r*sin(a),bottom+z) for z,r in
                    [(.117,.182),(.042,.199),(-.109,.157),(-.173,.098),(-.226,.043)]]
            for p,q in zip(points,points[1:]):
                g.rod('bronze',p,q,.005,n=8)
        for k in range(48):
            a,b=k*tau/48,(k+1)*tau/48
            g.rod('bronze',(.199*cos(a),y+.199*sin(a),bottom+.042),
                  (.199*cos(b),y+.199*sin(b),bottom+.042),.006,n=6)
    # Floor perimeter inlay kept clear of the centre walking line.
    for side in (-1,1):
        for i in range(12):
            y=-9.71+i*.535
            g.box('bronze',side*1.668,y,1.068,.063,.063,.003,pi/4)
            g.box('jade',side*1.668,y,1.070,.039,.039,.002,pi/4)


def hall(g):
    # Orchestra-side brass appliqué, cabinet reeds, footlight studs.
    for side in (-1,1):
        for u in (5.868,7.076):
            y=side*u
            g.rod('bronze',(-10.402,y,.544),(-10.402,y,6.637),.011,n=8)
            for i in range(9):
                z=.61+i*.739
                g.rod('bronze',(-10.463,y,z),(-10.365,y,z),.028,n=12)
        for z in (.441,6.714,6.942):
            g.box('bronze',-10.281,side*6.47,z,.05,1.389,.025)
        for i in range(5):
            h=(i+1)*.1596
            g.box('bronze',-9.86,side*(7.70-i*.301),h+.001,1.137,.029,.004)
    # Discrete covers and retaining straps on the overhead panel lamps.
    for y in (-2.862,0,2.862):
        for i in range(9):
            x=-7.685+i*2.265
            for s in (-1,1):
                g.box('bronze',x+s*.219,y,7.317,.022,1.058,.028)
                g.box('bronze',x,y+s*.526,7.317,.462,.023,.028)
    for i in range(33):
        y=(i-16)*.409
        g.box('bronze',-10.23,y,7.089,.065,.052,.225)


def west(g):
    # Legacy construction coordinates. Apply the 51/56.96 scale once on export.
    for side in (-1,1):
        for pos in (9.46,12.125,20.02):
            y=side*pos
            for dy in (-.43,.43):
                for z in (2.741,3.996):
                    g.box('bronze',.896,y+dy,z,.045,.073,.068)
            g.box('jade',.704,y,4.949,.089,.573,.211)
            for dy in (-.257,.257):
                g.rod('bronze',(.655,y+dy,4.947),(.633,y+dy,4.947),.014,n=10)
        for j in range(3):
            y=side*(.307+j*.556)
            g.box('bronze',-2.319,y,2.277,.14,.025,.134)
            for dz in (-.053,.053):
                g.rod('bronze',(-2.385,y,2.277+dz),(-2.287,y,2.277+dz),.012)
    for i in range(19):
        y=(i-9)*2.92
        for side in (-1,1):
            g.box('ivory',-.932,y+side*.137,5.575,3.35,.063,.108)
            if i%2:
                g.box('bronze',-.915+side*.175,y,5.403,.019,.444,.073)
                g.box('bronze',-.915,y+side*.213,5.403,.375,.019,.073)
    for y in (8.22,-8.22,14.72,-14.72,23.176,-23.176):
        g.box('walnut',-2.605,y,3.576,.146,1.187,1.473)
        g.box('dado',-2.521,y,3.576,.039,1.079,1.367)
        for i in (-1,1):
            g.box('paper',-2.491,y+.249*i,3.639,.023,.411,.561)
            for j in range(9):
                g.box('iron',-2.478,y+.249*i,3.835-.047*j,.006,.292-.039*(j%3),.006)


def east(g):
    for z in (.1,3.6,7.1):
        for side in (-1,1):
            for y in (-1.304,-4.092):
                g.box('oak',side*13.33,y,z+3.174,10.60,.061,.047)
                for u in (11.08,13.92,16.4):
                    g.box('ivory',side*u,y,z+3.113,.113,.079,.128)
            # Inset door strips, anchor points, inspection hatch.
            for u in (12.279,17.):
                x=side*u
                for h in (.187,.774,.865,1.935):
                    g.box('walnut',x,-1.302,z+h,.901,.043,.037)
                for dx in (-.417,.417):
                    g.rod('bronze',(x+dx,-1.299,z+1.404),(x+dx,-1.328,z+1.404),.018)
            for x in (10.555,10.994):
                if z==.1:
                    if side==1:
                        for i in range(7):
                            g.box('iron',x,-1.506,2.193+i*.031,.284,.014,.01)
                    g.rod('bronze',(x+.139*side,-1.503,2.602),(x+.139*side,-1.52,2.602),.01)
        for i in range(9):
            x=(i-4)*4
            g.box('dado',x,-2.707,z+3.305,.022,2.714,.037)
    g.rod('iron',(10.772,-1.366,2.819),(10.772,-1.366,3.384),.019)
    # An additional fire-point surround, away from the landing and stair rays.
    g.box('red',18.291,-1.818,.471,.703,.023,.623)
    g.box('paper',18.291,-1.837,.58,.411,.012,.131)
    for x in (18.126,18.449):
        g.box('iron',x,-1.851,.339,.064,.014,.118)


def museum(g):
    # Short pilaster flutes, gold filets, corner slats and recessed wall fixings.
    for side in (-1,1):
        for x,y in [(3.374*side,-2.529),(3.374*side,3.177)]:
            for z in (.798,1.843,3.756):
                g.box('bronze',x,y,z,.718,.718,.021)
            for offset in (-.276,.276):
                g.box('oak',x+offset,y-.349,2.376,.043,.026,2.734)
                g.box('bronze',x+offset,y-.365,2.376,.009,.009,2.722)
        for z in (1.12,2.939):
            g.box('bronze',side*1.16,3.079,z,2.27,.047,.023)
        for i in range(7):
            x=side*(1.779+i*.052)
            g.box('bronze',x,3.072,1.21,.027,.029,.047)
        for y in (-9.454+1.371*i for i in range(10)):
            g.box('bronze',0,y+side*.508,3.868,6.615,.016,.027)
    # Sides of the glass case and angled programme sheets.
    for x in (-2.498,-1.887):
        for y in (2.412,2.818):
            g.box('bronze',x,y,1.614,.018,.018,.412)
    g.box('velvet',-2.193,2.606,1.517,.601,.388,.029)
    g.box('paper',-2.193,2.609,1.543,.38,.247,.027,.049)
    for j in range(8):
        g.box('walnut',-2.233,2.523+j*.022,1.559,.211,.004,.003)
    for x in (1.691,2.328):
        g.box('bronze',x,-4.203,1.385,.299,.113,.027)
        for i in range(4):
            g.box('jade',x,-4.247,1.427+i*.025,.183,.015,.006)
    for i in range(-3,4):
        for side in (-1,1):
            g.box('jade',side*2.612,-3.142+i*1.176,.555,.042,1.17,.007)


def curtains(g,x,y,bottom,height,half,rng):
    """Gathered side drapes with a turned hem and independent hanging rings."""
    g.rod('bronze',(x-half-.12,y,bottom+height),(x+half+.12,y,bottom+height),.018,n=8)
    for side in (-1,1):
        a=rng.uniform(.13,.44)
        end=rng.uniform(.004,.027)
        points=[]
        for j in range(10):
            t=j/9
            for i in range(31):
                u=i/30
                w=(.077+.003*sin(t*pi)+a*(.73+.27*t)*u)
                xx=x+side*(half+.1-w+.09*sin(t*pi))
                yy=y+.037*cos(5*tau*u+side*t*.87)*(.5+t)+.013*sin(t*tau)
                zz=bottom+height*(1-t)-.038+end*sin(u*3*tau)*t
                points.append((xx,yy,zz))
                if not j and not i%6:
                    g.rod('iron',(xx,y,bottom+height),(xx,yy,zz-.019),.008,n=6)
        faces=[(j*31+i,j*31+i+1,j*31+i+32,j*31+i+31) for j in range(9) for i in range(30)]
        g.add('linen',points,faces)
        for p,q in zip(points[-31:-1],points[-30:]):
            g.rod('dado',p,q,.006,n=4)


def dorm(g,k):
    rng=Random(1953+sum(map(ord,k)))
    modern=k=='wu'
    long=k in ('wu','xin')
    w,n,d=(45,15 if modern else 14,6.24) if long else (31.56,10,5.98)
    for j in (0,1):
        z=.48+j*3.48
        for i in range(n):
            x=w*((i+.5)/n-.5)
            y=d-.512
            if not modern:
                curtains(g,x,y,z+.747,2.32,.61,rng)
                g.box('walnut',x,d-.414,z+.096,w/n-.167,.063,.186)
                if i<n-1:
                    g.box('walnut',x+w/(2*n)-.09,(d+1.075)/2,z+.091,.07,d-1.91,.182)
                    # Pin board and a pinned floor sketch on the wall beside the desk.
                    u=x+w/(2*n)-.086
                    g.box('oak',u,3.96,z+1.72,.058,1.303,.837)
                    g.box('dado',u-.036,3.96,z+1.72,.029,1.224,.758)
                    for q in (-1,1):
                        g.box('paper',u-.054,3.964+q*.253,z+1.721,.011,.403,.54)
                        g.rod('red',(u-.053,3.962+q*.253,z+1.958),(u-.079,3.962+q*.253,z+1.958),.013,n=8)
                        for j0 in range(5):
                            g.box('jade',u-.06,3.955+q*.253,z+1.551+j0*.055,.005,.228-.022*(j0%2),.006)

            if not modern and (i+j)%3!=1:
                # Woollen throw draped across the foot of the bed.
                g.box('velvet',x-.84,2.916,z+.603,.94,1.313,.069)
                for offset in (-1,1):
                    for l in (.019,.055,.074):
                        g.box('linen',x-.84,2.916+offset*(.64-l),z+.639,.942,.013,.009)
                g.box('oak',x-.84,4.193,z+.368,.992,.068,.731)
                # Return panels and two handles on wardrobe doors.
                for s in (-1,1):
                    for h,b in [(1.,.527),(.893,1.554)]:
                        g.box('walnut',x+.78+.184*s,1.892,z+b,.345,.023,h)
                    g.box('bronze',x+.78+.071*s,1.928,z+.965,.023,.071,.138)
                g.box('oak',x+.664,4.468,z+.772,1.201,.74,.083)
                for y0 in (4.21,4.738):
                    for dx in (.145,1.183):
                        g.box('walnut',x+dx,y0,z+.371,.064,.074,.743)
                for l,c in enumerate(('red','paper','jade')):
                    g.box(c,x+.876,4.512,z+.838+l*.049,.314,.247,.048,.067*(l-1))
                g.box('paper',x+.419,4.312,z+.82,.238,.28,.012,.074)
                for t in range(9):
                    g.box('iron',x+.421,4.383-t*.021,z+.828,.142,.003,.002,.069)
                g.rod('iron',(x+.224,4.65,z+.81),(x+.224,4.65,z+.861),.097,n=14)
                g.rod('bronze',(x+.224,4.65,z+.858),(x+.224,4.65,z+1.254),.012)
                g.rod('jade',(x+.224,4.65,z+1.201),(x+.224,4.65,z+1.346),.145,.36,n=16)
                g.rod('walnut',(x+.52,3.763,z+.39),(x+.52,3.763,z+.446),.238,n=14)
                for t in range(3):
                    u,v=cos(t*tau/3),sin(t*tau/3)
                    g.rod('oak',(x+.52+.242*u,3.763+.242*v,z),
                          (x+.52+.136*u,3.763+.136*v,z+.421),.026)
            else:
                # Data strip at the desk and sketchbook on the operator's right.
                g.box('jade',x,3.676,z+1.14,.526,.009,.302)
                g.box('red',x+.51,3.49,z+.82,.27,.32,.044,.049)
                g.rod('ivory',(x-.52,3.583,z+.798),(x-.52,3.583,z+.921),.052,n=10)
                for t in range(4):
                    g.rod('oak',(x-.52,3.583,z+.906),(x-.566+.031*t,3.584,z+1.024),.006)
                if modern:
                    g.box('velvet',x,4.02,z+1.008,1.61,.081,.515)
                    for s in (-1,1):
                        g.box('iron',x+.709*s,4.021,z+.637,.043,.095,1.272)
            # Number-plate blank, bronze screws and raised heads of door trim.
            if not modern or min(i,n-1-i)<2:
                g.box('walnut',x,.936,z+2.711,1.272,.121,.074)
                g.box('jade',x,.941,z+2.883,.283,.066,.121)
                for dx in (-.114,.114):
                    g.rod('bronze',(x+dx,.91,z+2.883),(x+dx,.898,z+2.883),.011,n=6)


def school(g):
    # Archive photos 2741 and 2681 show light, continuous vertical pilasters
    # framing paired upper bays. Work between the fixed 2 m window axes.
    for side in (-1,1):
        for j in (5,9,13,17,21):
            x=side*j
            g.box('ivory',x,-14.071,8.463,.459,.177,7.856)
            for z in (4.618,8.507,12.101):
                g.box('dado',x,-14.114,z,.481,.142,.054)
            for u in (-1,1):
                g.box('dado',x+u*.205,-14.156,8.569,.024,.033,6.846)
        x=side*21.55
        g.rod('iron',(x,-14.219,.262),(x,-14.219,12.384),.059,n=12)
        g.rod('iron',(x,-14.219,.281),(x,-14.493,.116),.059,n=12)
        for j in range(7):
            z=.757+1.89*j
            g.rod('iron',(x,-14.219,z-.042),(x,-14.219,z+.042),.068,n=12)
            g.rod('iron',(x,-14.219,z),(x,-13.963,z),.022,n=8)
        for z in (4.414,8.486):
            g.box('ivory',side*13.048,-14.039,z,17.894,.136,.108)
        for j in range(4):
            y=-15.739-j*.312
            g.box('bronze',side*3.481,y,8.335,.659,.051,.049)
    for j in range(-20,21):
        x=j*.204
        g.rod('slate',(x,-17.192,8.991),(x,-17.232,8.991),.083,n=12)
        g.rod('dado',(x,-17.232,8.991),(x,-17.251,8.991),.036,n=8)

    # Seat stanchions and timber feet to the stepped lecture rooms.
    for side in (-1,1):
        for x in (-10,10):
            y=-5+side*5.16
            for i in range(4):
                x0=x+(i-1.5)*1.20
                base=.48+.132*(4-i)
                for j in range(-3,4):
                    yy=y+.676*j
                    g.box('iron',x0-.271,yy,base+.222,.079,.109,.443)
                    g.box('iron',x0-.271,yy,base+.019,.259,.173,.039)
                    g.box('oak',x0-.555,yy,base+.673,.017,.471,.491)
                    g.box('bronze',x0-.565,yy,base+.837,.009,.101,.043)
                    for sign in (-1,1):
                        g.box('iron',x0+.317,yy+.246*sign,base+.378,.083,.049,.753)
                    if not (2*i+j)%3:
                        g.box('paper',x0+.311,yy,base+.838,.21,.307,.025,.16)
            # The prior board was reflective like glazing. Use a matte face,
            # original chalk diagram and timber perimeter with corner ferules.
            v=x+3.781
            g.box('slate',v,y,2.531,.039,4.76,1.848)
            for s in (-1,1):
                g.box('oak',v,y+s*2.369,2.531,.057,.084,1.91)
                g.box('oak',v,y,2.531+.917*s,.061,4.738,.053)
            v-=.022
            g.rod('paper',(v,y-1.868,2.45),(v,y+1.868,2.45),.005)
            g.rod('paper',(v,y,1.903),(v,y,3.19),.005)
            for j in range(-9,10):
                g.box('paper',v,y+j*.196,2.45,.019,.011,.073)
            trace=[(v,y+t*.036,2.45+.475*sin(pi*t/24)) for t in range(-50,51)]
            for p,q in zip(trace,trace[1:]):
                g.rod('ivory',p,q,.012,n=5)


def cameras():
    bpy.context.view_layer.update()
    return {o.name:(tuple(tuple(r) for r in o.matrix_world),o.data.lens,
                    o.data.type,o.data.ortho_scale,o.data.shift_x,o.data.shift_y)
            for o in bpy.context.scene.objects if o.type=='CAMERA'}


def create(old,dest,key,dressing=None):
    old=old.resolve()
    dest=dest.resolve()
    dest.mkdir(parents=True,exist_ok=True)
    path=dest/(key+'.blend')
    qa=dest/(key+'-craft.json')
    if path.exists() or qa.exists():
        raise FileExistsError(path)
    bpy.ops.wm.open_mainfile(filepath=str(old/path.name),load_ui=False,use_scripts=False)
    if bpy.data.libraries:
        raise ValueError('Expected a standalone asset')
    before=cameras()
    p=swatches()
    layers=[]
    if key=='quads':
        for tag,turn in dict(sw=1,se=-1,jia=-1,bing=0,wu=1,xin=1).items():
            g=Parts()
            if tag in ('sw','se'):
                school(g)
            else:
                dorm(g,tag)
            layers.append(attach(g,p,tag,'Asset '+tag,turn*pi/2))
    else:
        action,col,rotation,scale={
            'north':(north,'North | Interior',0,1),
            'hall':(hall,'03 Auditorium',0,1),
            'east':(east,'Asset east',-pi/2,1),
            'west':(west,'06 West joinery',0,51/56.96),
            'museum':(museum,'Asset museum',pi,1)
        }[key]
        g=Parts()
        action(g)
        layers.append(attach(g,p,key,col,rotation,scale))
    log=finish_all()
    if not log:
        raise ValueError('No finishes assigned')
    details={o.name:dict(vertices=len(o.data.vertices),base_triangles=len(o.data.loop_triangles),
                         uv=o.data.uv_layers.active.name) for o in layers}
    scene=bpy.context.scene
    scene['craft']='Campus 03 | layered finishes, nonstructural fittings. Dimensions inferred.'
    garden=dressing(key) if dressing else {}
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    if cameras()!=before or bpy.data.libraries:
        raise ValueError('Camera or library regression')
    for name in details:
        o=bpy.data.objects[name]
        if not o.data.uv_layers.get('UV0') or min(f.area for f in o.data.polygons)<=1e-10:
            raise ValueError(name)
    saved={m.name:m['study03'] for m in bpy.data.materials if 'study03' in m}
    if not saved or set(saved)-set(log):
        raise ValueError('Finish readback')
    report=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),units='m',
                unchanged_cameras=sorted(before),garden=garden,finishes=saved,additions=details)
    with qa.open('x') as stream:
        json.dump(report,stream,indent=2)
        stream.write('\n')
    print(key,len(saved),'finishes',len(layers),'detail layers',flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('previous',type=Path)
    parser.add_argument('dest',type=Path)
    parser.add_argument('key',choices=['north','hall','east','west','museum','quads'])
    args=parser.parse_args()
    create(args.previous,args.dest,args.key)

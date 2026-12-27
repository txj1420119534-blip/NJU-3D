"""Gulou wings and dormitory court. Metric study, not as-built drawings.

Build standalone with .venv-bpy/bin/python -I campuses/gulou/campus2/quads.py NEW_DIR
Link only "Asset <key>" at the matching survey frame. Each staged turntable
instance counter-rotates its local plan so the principal doorway faces south.
Sources, limits and plan choices are in the accompanying reconstruction notes.
"""
from math import sin, cos, pi
from pathlib import Path
from random import Random
import sys
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE / k) for k in ('campus2', 'campus', 'court', 'study')]
from fabric import Parts, swatches
from landscape import crown
from west import finishes
from chapel import Plane, pigment
from model import uv0
from build import illuminate

# Standard figure views look along +Y. Plan rotate to survey X/Y *inside*
# each asset. Rotation of the *instance* is only for the local photo set.
TURNS = dict(sw=1, se=-1, jia=-1, bing=0, wu=1, xin=1)
BASE = .48
DORM = 3.48
WING = 4.04


def palette():
    p = {**swatches(), **finishes()}
    for name in ('brick', 'slate'):
        mat = p[name]
        n, link = mat.node_tree.nodes, mat.node_tree.links.new
        shader = n.get('Principled BSDF')
        uv = n.new('ShaderNodeTexCoord')
        brick = n.new('ShaderNodeTexBrick')
        link(uv.outputs['UV'], brick.inputs['Vector'])
        roof = name == 'slate'
        brick.offset = 0 if roof else .5
        brick.inputs['Scale'].default_value = 2.88
        brick.inputs['Brick Width'].default_value = .18 if roof else .42
        brick.inputs['Row Height'].default_value = .28 if roof else .113
        brick.inputs['Mortar Size'].default_value = .007
        brick.inputs['Mortar Smooth'].default_value = .65
        for key, rgb in zip(('Color1', 'Color2', 'Mortar'),
                            ('303038','505562','20242c') if roof else ('575756','999484','b1afa2')):
            brick.inputs[key].default_value = pigment(rgb)
        mix = n.new('ShaderNodeMixRGB')
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = .20
        link(brick.outputs[0], mix.inputs[1])
        link(shader.inputs['Base Color'].links[0].from_socket, mix.inputs[2])
        link(mix.outputs[0], shader.inputs['Base Color'])
        bump = n.new('ShaderNodeBump')
        bump.invert = True
        bump.inputs['Distance'].default_value = .014
        bump.inputs['Strength'].default_value = .42
        link(brick.outputs[1], bump.inputs['Height'])
        link(bump.outputs['Normal'], shader.inputs['Normal'])
    shader = p['pane'].node_tree.nodes.get('Principled BSDF')
    shader.inputs['Alpha'].default_value=.46
    shader.inputs['Base Color'].default_value=pigment('344045')
    return p


class Block:
    def __init__(self, key, paints):
        self.key = key
        self.paints = paints
        self.angle = TURNS[key]*pi/2
        self.collection = bpy.data.collections.new('Asset '+key)
        self.faces = []

    def face(self, *args):
        f = Plane(*args)
        self.faces.append(f)
        return f

    def finish(self, name, g=None):
        if g is None:
            g = Parts()
        for f in self.faces:
            offset = len(g.v)
            g.v.extend(f.verts)
            g.f.extend(tuple(offset+i for i in q) for q in f.faces)
            g.m.extend(f.slots)
        self.faces.clear()
        title = f'gulou_bld_{self.key}_{name}_01'
        mesh = g.mesh(title, self.paints)
        uv0(mesh)
        ob = bpy.data.objects.new(title, mesh)
        self.collection.objects.link(ob)
        ob.rotation_euler.z = self.angle
        print(title, len(mesh.polygons), 'faces', flush=True)

    def light(self, x, y, z, power, size):
        light = bpy.data.lights.new(f'{self.key} downlight','AREA')
        light.energy, light.size = power, size
        light.color = (1.,.973,.948)
        ob = bpy.data.objects.new(light.name, light)
        ob.location = (x*cos(self.angle)-y*sin(self.angle),y*cos(self.angle)+x*sin(self.angle),z)
        self.collection.objects.link(ob)


def entry(f, u, z, wide):
    a = 2.04 if wide else 1.06
    t = z+2.84 if wide else z+2.58
    # Timber double leaves return into the reveals, opening towards the street.
    for s in (-1,1):
        j = u+s*a
        f.rect('red',j-.085,j+.085,z,t,-.31,-.08)
        f.rect('carve',j-.19,j+.19,z,t+.14,-.044,.16)
        f.rect('rail',j-.052,j+.052,z,z+2.22,-.135,a-.14)
        for h in (.25,.62,1.91):
            f.rect('panel',j-.06,j+.06,z+h,z+h+.12,-.145,a-.14)
        f.rect('bronze',j-.085,j+.085,z+.91,z+1.15,a-.27,a-.24)
    if wide:
        for side in (-1,1):
            x = u+side*1.648
            f.rect('red',x-.386,x+.386,z,z+2.23,-.24,-.14)
            f.rect('panel',x-.32,x+.32,z+.115,z+.623,-.25,-.12)
            f.rect('reflection',x-.32,x+.32,z+.76,z+2.15,-.25,-.12)
            f.rect('rail',x-.031,x+.031,z+.76,z+2.15,-.14,-.10)
        f.rect('red',u-a,u+a,z+.006,z+.024,-.5,1.087)
    f.rect('pane',u-a,u+a,z+2.23,t,-.21,-.19)
    f.rect('rail',u-a,u+a,z+2.19,z+2.26,-.26,-.096)
    for k in range(-3,4):
        j = u+k*a/4
        f.rect('rail',j-.022,j+.022,z+2.21,t,-.22,-.125)
    f.rect('stone',u-a-.19,u+a+.19,t,t+.22,-.04,.145)
    if not wide:
        for i in range(12):
            l = (a+.44)*(i/6-1)
            r = (a+.44)*((i+1)/6-1)
            f.strip('carve',(u+l,t+.22+.08*l*l),(u+r,t+.22+.08*r*r),.14,-.04,.32)
        for i in range(3):
            f.rect('granite',u-a-.2,u+a+.2,.0,z*(3-i)/3,i*.325,(i+1)*.325)
    return u-a,u+a,z,t


def facade(f, left, right, xs, levels, tall=False, doors=()):
    """Wall bands clipped exactly at sill and head. UV follows metric brick pitch."""
    step = WING if tall else DORM
    doors = dict(doors)
    frame = 'black' if tall else 'panel'
    for j in levels:
        z = BASE+step*j
        colour = 'lime' if tall and not j else 'brick'
        openings = []
        for u, level in doors.items():
            if j == level:
                openings.append(entry(f,u,z,tall and level==1))
        for u in xs:
            if any(abs(x-u)<(3.1 if tall and level==1 else 1.87) and j==level
                   for x,level in doors.items()):
                continue
            w = 1.39 if tall else 1.22
            b,t = z+.86,z+step-.52
            l,r = u-w/2,u+w/2
            openings.append((l,r,b,t))
            f.rect('pane',l,r,b,t,-.155,-.14)
            for i in range(5):
                x = l+w*i/4
                a = .036 if i%2==0 else .013
                f.rect(frame,x-a,x+a,b,t,-.205,-.081)
            for i in range(7):
                h = b+(t-b)*i/6
                a = .04 if i%3==0 else .014
                f.rect(frame,l,r,h-a,h+a,-.181,-.094)
            f.rect('stone',l-.08,r+.08,b-.095,b,-.38,.09)
            if not tall:
                f.rect('carve',l-.081,r+.081,t,t+.125,-.029,.064)
        cuts = sorted({z,z+step}|{v for op in openings for v in op[2:]})
        for low, high in zip(cuts,cuts[1:]):
            start = left
            for l,r,b,t in sorted(openings)+[(right,right,z,z+step)]:
                if b<=low and t>=high:
                    f.rect(colour,start,l,low,high,-.2,0)
                    f.rect('lime',start,l,low,high,-.39,-.2)
                    start = r
        if not any(v==j for v in doors.values()):
            f.rect('stone',left,right,z-.045,z+.07,-.04,.056)
        if tall and j:
            # Pale spandrels parapet the paired courses of dark casements.
            f.rect('cream',left,right,z+step-.48,z+step-.06,-.012,.045)
            if not any(v==j for v in doors.values()):
                f.rect('cream',left,right,z,z+.795,-.011,.045)
    z0 = BASE+min(levels)*step
    f.rect('granite',left,right,z0-.68,z0,-.42,.063)
    z1 = BASE+(max(levels)+1)*step
    for i in range(3):
        f.rect('wood' if tall else 'brick4',left,right,z1-.093*(3-i),z1-.093*(2-i),-.06,.09+.075*i)


def axis(n, width, center=0):
    return [center+width*((i+.5)/n-.5) for i in range(n)]


def floor(g, z, x0, x1, y0, y1, wells=()):
    """Stripe-split a slab around stairs. Each well is a non-overlapping x interval."""
    def slab(a,b,c,d):
        if b>a and d>c:
            g.box('paver',(a+b)/2,(c+d)/2,z-.112,b-a,d-c,.224)
            g.box('paper',(a+b)/2,(c+d)/2,z-.23,b-a,d-c,.012)
    cur = x0
    for x,lo,hi in sorted(wells):
        slab(cur,x-1.32,y0,y1)
        slab(x-1.32,x+1.32,y0,lo)
        slab(x-1.32,x+1.32,hi,y1)
        cur = x+1.32
    slab(cur,x1,y0,y1)


def stair(g, x, y, z, h, sign=1):
    """Dogleg stairs with landing opposite the corridor, 22 rises per storey."""
    for s in (-1,1):
        a = x+.665*s
        for i in range(11):
            v = i if s<0 else 10-i
            b = y+sign*(v+.5)*.271
            c = z+h*((i+1 if s<0 else i+12)/22)
            g.box('schist',a,b,c-.112,1.29,.271,.224)
            g.box('stone',a,b-.133*sign,c-.018,1.29,.055,.036)
            if not i%2:
                g.box('cream',x+s*.047,b,c+.45,.055,.055,.92)
        g.rod('wood',(x+s*.046,y,z+(.94 if s<0 else h+.94)),
              (x+s*.046,y+sign*2.98,z+h/2+.94),.046)
    g.box('schist',x,y+sign*3.57,z+h/2-.115,2.62,1.18,.23)


def partition(f, u, half, z, h, opened=False, modern=False):
    """Actual corridor wall, wainscot, timber glazed transom and room opening."""
    l,r = u-.53,u+.53
    for a,b,j in [(u-half,l,l),(r,u+half,r)]:
        f.rect('lime',a,b,z,z+h-.207,-.15,0)
        f.rect('stone' if not modern else 'paper',a,b,z,z+1.02,-.012,.022)
        f.rect('schist',a,b,z,z+.104,.02,.045)
        f.rect('granite',a,b,z+1.02,z+1.06,.015,.035)
        f.rect('wood',j-.062,j+.062,z,z+2.69,-.17,.045)
    f.rect('lime',l,r,z+2.68,z+h-.207,-.15,0)
    f.rect('pane',l,r,z+2.215,z+2.68,-.082,-.053)
    for v in [2.206,2.66]:
        f.rect('wood',l,r,z+v-.045,z+v+.045,-.17,.036)
    f.rect('wood',u-.026,u+.026,z+2.21,z+2.67,-.13,-.029)
    if not opened:
        f.rect('cream' if not modern else 'wood',l,r,z,z+2.21,-.12,-.032)
        for a,b in [(.13,.75),(.89,2.06)]:
            f.rect('stone' if not modern else 'panel',l+.1,r-.1,z+a,z+b,-.034,-.016)
        f.rect('bronze',r-.23,r-.14,z+.907,z+.98,-.081,.065)


def workstation(g,x,y,z,modern):
    g.box('paper' if modern else 'floor',x,y,z+.758,1.47,.76,.082)
    for s in (-1,1):
        g.box('grille',x+.61*s,y,z+.36,.05,.66,.72)
        g.box('grille',x+.22*s,y-.59,z+.231,.035,.415,.465)
    g.box('black',x,y+.19,z+1.14,.575,.036,.337)
    g.box('grille',x,y+.2,z+.915,.095,.051,.23)
    g.box('black',x,y-.161,z+.805,.42,.157,.018)
    g.box('cream',x,y-.59,z+.469,.49,.45,.052)
    g.box('cream',x,y-.811,z+.692,.49,.049,.468)


def lantern(g,x,y,z,across=True):
    w,d = (1.8,.176) if across else (.176,1.8)
    g.box('grille',x,y,z-.274,w+.04,d+.04,.092)
    g.box('lantern',x,y,z-.33,w,d,.041)


def dorm_stair(g,x,z):
    """Retain passage along one side of the return flights from the street."""
    for s in (-1,1):
        a = x+.517*s
        for j in range(10):
            v = j if s<0 else 9-j
            b = -1.025-(v+.5)*.25
            c = z+DORM*((j+1 if s<0 else j+11)/20)
            g.box('stone',a,b,c-.109,.979,.25,.218)
            g.box('floor',a,b+.122,c-.015,.98,.05,.03)
            g.box('cream',x+s*.049,b,c+.42,.039,.039,.85)
        g.rod('wood',(x+s*.047,-1.027,z+(.90 if s<0 else DORM+.90)),
              (x+s*.047,-3.525,z+DORM/2+.90),.047)
    g.box('schist',x,-4.026,z+DORM/2-.093,2.02,1.01,.186)


def bookcase(g,x,y,z,random):
    for j in range(-1,2):
        g.box('shadow',x+j*.851,y,z+1.139,.035,.394,2.278)
    for i in range(7):
        g.box('shadow',x,y,z+i*.375+.02,1.70,.42,.04)
        if i==6:
            break
        for j in range(18):
            h = random.uniform(.217,.332)
            g.box(random.choice(('red','paper','cream','black','panel','wood')),
                  x+(j-8.5)*.087,y,z+i*.375+.04+h/2,.08,.287,h)


def dorm(block):
    from quad_roofs import roof
    key = block.key
    deeper = key in ('wu','xin')
    modern = key=='wu'
    w,d = (45,6.24) if deeper else (31.56,5.98)
    levels = [-1,0,1] if deeper else [0,1]
    units = 3 if modern else 2
    n = 15 if deeper else 10
    if key=='xin':
        # The two-unit structure is undocumented in plan. Keep an odd number of
        # room bays in each half so the doors line up with the stair windows.
        n = 14
    half = w/2
    stairs = axis(units,w)
    openings = axis(n,w)
    for side in [-1,1]:
        f=block.face(0,side*d,0,side)
        facade(f,-half,half,openings,levels,doors=[] if side>0 else [(x,0) for x in stairs])
        f=block.face(side*half,0,side,0)
        facade(f,-d+.39,d-.39,axis(3,2*d-1.72),levels)
    block.finish('envelope')
    g=Parts()
    office=Parts()
    block.light(-half+1.64,3.14,BASE+2.99,142,1.17)
    block.light(half-1.64,3.14,BASE+2.99,142,1.17)
    rng = Random(1915)
    for j in levels+[2]:
        z=BASE+DORM*j
        wells = [(x+.434,-4.53,-1.025) for x in stairs] if j!=levels[0] else []
        # Narrower well than the broad teaching block stair.
        prev = -half+.39
        for x,lo,hi in wells:
            floor(g,z,prev,x-1.04,-d+.39,d-.39)
            floor(g,z,x-1.04,x+1.04,-d+.39,lo)
            floor(g,z,x-1.04,x+1.04,hi,d-.39)
            prev=x+1.04
        floor(g,z,prev,half-.39,-d+.39,d-.39)
        if j==2:
            for x in stairs:
                for i in (-1,1):
                    # Follow the sloping soffit at the bottom of the attic stair.
                    guard=block.face(x+.434+i*1.04,0,1,0)
                    guard.prism('cream',[(-4.532,z),(-1.022,z),(-1.022,z+1),
                                         (-4.532,z+.692)],-.049,.049)
            for x in (-6,6):
                for k in range(-2,3):
                    office.box('floor',x+k*1.4,.58,z+.77,1.38,1.78,.082)
                    for s in (-1,1):
                        office.box('wood',x+k*1.4,.58+.71*s,z+.37,.095,.073,.74)
                        office.box('paper',x+k*1.4,.58+1.22*s,z+.26,.42,.42,.52)
            for x in (-half*.59,0,half*.59):
                block.light(x,0,z+2.8,274,3.)
            continue
        for x in stairs:
            dorm_stair(g,x+.434,z)
            for s in (-1,1):
                g.box('cream',x+1.494*s,-3.26,z+(DORM-.21)/2,.116,4.52,DORM-.21)
                for k in range(26):
                    g.box('paper',x+1.431*s,-3.26,z+.119*k,.013,4.52,.111)
        for side in (-1,1):
            f=block.face(0,side*.97,0,-side)
            for i,u in enumerate(openings):
                a = w/(2*n)
                is_stair = any(abs(u-x)<.05 for x in stairs) and side<0
                if not is_stair:
                    if not modern or min(i,n-1-i)<2:
                        partition(f,side*u,a,z,DORM,i%3==1,modern)
                    else:
                        g.box('white',u-a,side*.993,z+1.69,.18,.21,3.38)
                        g.box('wood',u,side*.987,z+.007,2*a,.158,.014)
                    if modern or (i+j)%3==1:
                        workstation(office,u,side*3.51,z,modern)
                    else:
                        # Representative residence fit-out; no surviving furnishing plan.
                        office.box('wood',u-.84,side*3.14,z+.228,.966,2.09,.449)
                        office.box('paper',u-.84,side*3.14,z+.508,.951,2.04,.125)
                        office.box('cream',u-.84,side*3.83,z+.617,.74,.49,.129)
                        office.box('wood',u+.78,side*1.62,z+1.02,.76,.53,2.04)
                    if not modern and i<n-1 and not (side<0 and any(abs(u+2*a-x)<.05 for x in stairs)):
                        g.box('lime',u+a,side*(d+.70)*.5,z+(DORM-.21)/2,.136,d-1.46,DORM-.21)
                if not i%2:
                    lantern(g,u,0,z+DORM,False)
                if modern:
                    lantern(g,u,3.38*side,z+DORM,False)
        if modern:
            for x in (-19.2,19.2):
                bookcase(office,x,1.24,z,rng)
            for k in range(-15,16):
                g.box('white',0,k*.252,z+DORM-.309,33.42,.05,.176)
        for x in (-half*.69,0,half*.69):
            block.light(x,0,z+DORM-.41,225 if modern else 121,3)
    block.finish('interior',g)
    block.finish('joinery',office)
    g=Parts()
    vents = [-7.5,7.5] if modern else [0]
    roof(g,0,0,half,d,BASE+2*DORM,4.45,dorm=True,vents=vents)
    block.finish('roof',g)


def main_gate(block):
    """Broad east staircase, stone parapets, portico and tiled shelter."""
    g=Parts()
    z=BASE+WING
    g.box('granite',0,-15.19,z/2,7.27,2.38,z)
    for i in range(26):
        h = z*(26-i)/26
        y = -16.38-(i+.5)*.267
        g.box('stone',0,y,h/2,6.96,.267,h)
        g.box('carve',0,y-.118,h-.039,7.03,.076,.078)
        for s in (-1,1):
            g.box('granite',s*3.49,y,h/2+.33,.46,.267,h+.66)
    for s in (-1,1):
        x=3.49*s
        g.rod('carve',(x,-16.38,z+.77),(x,-23.33,.77),.262,n=4)
        for y,h in [(-23.33,.085),(-16.42,z)]:
            g.box('carve',x,y,h+.584,.57,.57,1.16)
            g.box('granite',x,y,h+1.15,.76,.76,.135)
            g.box('carve',x,y,h+1.31,.46,.46,.244)
        g.box('carve',x,-15.23,z+1.92,.59,2.54,3.84)
        for i in range(3):
            g.box('granite',x,-15.29,z+3.39+.156*i,.66+i*.157,2.58+.14*i,.146)
        g.box('stone',x,-16.523,z+2.19,.46,.072,1.76)
        for k in range(8):
            g.box('red',x,-16.563,z+2.7-.177*k,.122,.028,.09)
    for i in range(4):
        g.box('carve',0,-15.23,z+3.84+.142*i,7.65+.24*i,2.75+.132*i,.146)
        g.box('slate',0,-15.24,z+4.46+.14*i,8.8-.47*i,3.64-.47*i,.15)
    for k in range(-20,21):
        x = .204*k
        g.rod('ridge',(x,-17.17,z+4.47),(x*.825,-16.15,z+4.95),.078)
    g.rod('ridge',(-2.96,-15.25,z+5.08),(2.96,-15.25,z+5.08),.157, n=8)
    for s in (-1,1):
        g.rod('ridge',(s*2.62,-15.25,z+5.08),(s*3.16,-15.25,z+5.51),.226,.6)
        g.rod('ridge',(s*2.89,-15.25,z+5.15),(s*4.56,-17.16,z+4.81),.114)
        g.rod('ridge',(s*4.41,-17.16,z+4.81),(s*4.69,-17.16,z+5.01),.141,.54)
        x=s*3.49
        g.box('grille',x,-16.62,z+2.24,.335,.365,.75)
        g.box('lantern',x,-16.684,z+2.24,.272,.33,.532)
        for i in (-1,0,1):
            g.box('black',x+i*.135,-16.856,z+2.24,.025,.048,.58)
        for j in range(7):
            g.box('stone',x,-16.532,z+.45*j, .56,.046,.032)
        for j in range(4):
            y=-16.37-j*2.303
            c=z*(1-j/3)
            g.box('stone',x,y,c+.724,.513,.542,1.405)
            g.box('carve',x,y,c+1.5,.592,.589,.162)
        g.rod('carve',(x,-16.38,z+1.355),(x,-23.33,1.355),.168,n=6)
    g.box('shadow',0,-14.19,z+3.17,4.34,.143,.646)
    g.box('red',0,-14.28,z+3.17,4.18,.06,.55)
    block.finish('portal',g)


def school(block):
    from quad_roofs import roof
    levels=[0,1,2]
    for s in [-1,1]:
        f=block.face(0,-5+s*9,0,s)
        facade(f,-22,22,axis(21,42),levels,True,[(0,1 if s<0 else 0)])
        for side in (-1,1):
            f=block.face(side*31,s*24,0,s)
            facade(f,-9,9,axis(7,16.5),levels,True,[(0,0)])
        f=block.face(s*40,0,s,0)
        facade(f,-23.61,23.61,axis(21,46),levels,True)
        # The link opens into both wings. Only the detached portions have windows.
        for a,b in [(-23.61,-14),(4,23.61)]:
            f=block.face(s*22,(a+b)/2,-s,0)
            facade(f,(a-b)/2,(b-a)/2,axis(round((b-a)/2.25),b-a-.51),levels,True)
    block.finish('envelope')
    main_gate(block)
    g=Parts()
    fit=Parts()
    for j in [0,1,2,3]:
        z = BASE+j*WING
        floor(g,z,-22,22,-13.61,3.61,[(0,-3.37,.79)] if j else [])
        for s in (-1,1):
            x = s*31
            floor(g,z,x-8.61,x+8.61,-23.61,23.61,[(x+4.49*s,-3.37,.79)] if j else [])
            # Narrow slab at the open junction to each wing.
            floor(g,z,22.0*s-.195+.195*s,22.0*s+.195+.195*s,-13.61,3.61)
        if j==3:
            for x in [-19,-10,0,10,19]:
                block.light(x,-5,z+2.57,382,4.)
                fit.box('lantern',x,-5,z+3.045,1.56,.143,.059)
                for t in (-.68,.68):
                    fit.box('black',x+t,-5,z+4.184,.04,.04,2.23)
                for s in (-1,1):
                    for k in range(-18,19):
                        fit.box('cream',x+k*.242,-5+s*2.1,z+.515,.045,.08,1.02)
                    fit.box('grille',x,-5+s*2.1,z+1.05,8.93,.12,.065)
            continue
        for x in [-35.49,0,35.49]:
            stair(g,x,-3.37,z,WING)
        # Main 3 m corridor between lecture rooms.
        for s in [-1,1]:
            f=block.face(0,-5+s*1.50,0,-s)
            for x in [-18,-10,10,18]:
                partition(f,s*x,4.,z,WING,abs(x)==10)
                g.box('lime',x-4 if x>0 else x+4,-5+s*5.08,z+1.924,.206,7.184,3.85)
                for i in range(4):
                    lantern(g,x,-5+s*(2.73+i*1.47),z+WING)
                # Raked rows and a lectern, inferred from plan stairs.
                if j==0 and abs(x)==10:
                    for i in range(4):
                        q=x+(i-1.5)*1.20
                        h=.132*(4-i)
                        y=-5+s*5.16
                        fit.box('floor',q,y,z+h/2,1.2,5.11,h)
                        fit.box('wood',q+.30,y,z+h+.78,.428,5.02,.09)
                        for k in range(-3,4):
                            fit.box('wood',q-.28,y+.676*k,z+h+.479,.492,.568,.077)
                            fit.box('panel',q-.515,y+.676*k,z+h+.502,.063,.567,.986)
                    fit.box('wood',x+3.916,-5+s*5.12,z+2.05,.047,5.,2.13)
                    fit.box('glass',x+3.85,-5+s*5.12,z+2.05,.09,4.85,1.95)
                    fit.box('stone',x+3.79,-5+s*5.12,z+1.08,.213,5.01,.064)
                    for k in range(4):
                        fit.box('paper',x+3.748,-4.34+k*.23+s*5.12,z+1.133,.018,.074,.024)
                else:
                    for i in [-1,0,1]:
                        workstation(fit,x+i*1.65,-5+s*5.21,z,False)
                if j==0:
                    block.light(x,-5+s*5.16,z+3.43,473,2.87)
            # Wing plan comprises two room bands and a narrow longitudinal hall.
            for q in [-1,1]:
                x=s*31+q*1.25
                f=block.face(x,0,-q,0)
                for a,b in [(-23.6,-14.1),(-14.1,-6.5),(-3.50,5.),(5.,13.6),(13.6,23.6)]:
                    y=(a+b)/2
                    if b==5. and s==q:
                        continue
                    partition(f,-q*y,(b-a)/2,z,WING,b==13.6)
                    g.box('lime',s*31+q*4.95,b,z+1.907,7.37,.19,3.82)
                    workstation(fit,s*31+q*5,y,z,False)
                    lantern(g,s*31+q*5,y,z+WING)
            for y in range(-20,24,4):
                lantern(g,31*s,y,z+WING,False)
            for y in (-13,9):
                block.light(s*31,y,z+3.63,271,3.5)
        for x in range(-28,29,4):
            lantern(g,x,-5,z+WING)
        for x in [-24,-13,0,13,24]:
            block.light(x,-5,z+3.49,419,3.8)
    block.finish('interior',g)
    block.finish('teaching',fit)
    g=Parts()
    top=BASE+3*WING
    roof(g,0,-5,31,9,top,6.18,through=True)
    for s in (-1,1):
        roof(g,s*31,0,24,9,top,6.18,turn=True)
    block.finish('roof',g)


def stage(block,slot,trees):
    """Freestanding photographic sets. No plants or lights baked into façades."""
    scene=bpy.context.scene
    shift=Vector(((slot-2.5)*183,0,0))
    inst=bpy.data.objects.new('Study '+block.key,None)
    inst.instance_type='COLLECTION'
    inst.instance_collection=block.collection
    inst.location=shift
    inst.rotation_euler.z=-block.angle
    scene.collection.objects.link(inst)
    site=Parts()
    big=block.key in ('se','sw')
    rng=Random(1954)
    def tree(x,y,factor):
        t=bpy.data.objects.new('Study garden',rng.choice(trees))
        t.location=shift+Vector((x,y,0))
        t.rotation_euler.z=rng.random()*2*pi
        t.scale=(factor,)*3
        scene.collection.objects.link(t)
    site.box('grass',0,0,-.068,183,420,.105)
    if big:
        for k in range(-3,4):
            for j in range(17):
                site.box('paver' if k%3 and j%5 else 'granite',k*1.75,-17.1-j*1.79,-.04,1.747,1.785,.11)
        for s in (-1,1):
            site.box('paver',0,s*25,-.061,83,2.7,.15)
            site.box('paver',43*s,0,-.061,4,56,.15)
            for t in range(-24,10,6):
                tree(s*49,t,rng.uniform(.84,1.34))
            tree(s*12,-21,1.11)
            tree(s*17,-18,1.16)
            tree(s*17,-28,.87)
        for i in range(-8,9):
            tree(i*6,32+rng.uniform(-2,2),rng.uniform(.9,1.56))
            tree(i*7,42+rng.uniform(-2,2),rng.uniform(.95,1.56))
        shots={
            'hero':((.42,-55.,4.25),(0,-14,6.10),42.),
            'above':((51,-92,75),(0,0,2.0),39.),
            'inside':((-25.32,-4.87,2.04),(4,-5,2.37),27.),
            'lecture':((6.41,-7.06,2.24),(13.5,-10.61,1.91),21.5),
            'attic':((-18.21,-5.46,14.20),(5,-4.84,15.38),20.)
        }
    else:
        d=6.24 if block.key in ('wu','xin') else 5.98
        site.box('paver',0,-d-2,-.061,58,5,.149)
        for i in range(-30,30):
            site.box('walk',i,-d-2,-.061,.975,4.982,.156)
        for s in (-1,1):
            for i in range(4):
                tree(s*(28+i*2),rng.uniform(-8,14),rng.uniform(.85,1.38))
        for i in range(-5,6):
            tree(i*5,13+rng.uniform(-1,2),rng.uniform(.9,1.5))
        long = block.key in ('wu','xin')
        m = 1 if long else .78
        w2=22.5 if long else 15.78
        shots={
            'hero':((13*m,-54*m,10.18),(0,0,5.53),34.),
            'above':((16*m,-29*m,46*m),(0,0,2),31.),
            'inside':((-13.9 if not long else -16.1,-.06,2.00),(6,.28,2.03),24.),
            'room':(((-w2+.58),1.43,1.95),(-w2+1.88,4.6,1.52),22.0),
            'attic':((-2.3,-.114,8.55),(7,.11,8.47),19.5),
        }
    ob=site.emit('Stage '+block.key,block.paints)
    ob.location=shift
    for tag,(p,q,lens) in shots.items():
        data=bpy.data.cameras.new(block.key+'_'+tag)
        data.lens=lens
        data.clip_end=390
        ob=bpy.data.objects.new(data.name,data)
        if tag=='hero' and big:
            ob['aspect']=1.375
        ob.location=shift+Vector(p)
        ob.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
        scene.collection.objects.link(ob)
        if not scene.camera:
            scene.camera=ob


def main(dest):
    path=dest/'quads.blend'
    dest.mkdir(parents=True,exist_ok=True)
    if path.exists():
        raise FileExistsError(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.render.threads_mode='FIXED'
    scene.render.threads=3
    scene.unit_settings.system='METRIC'
    scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.samples=7
    scene.cycles.seed=1954
    scene.cycles.diffuse_bounces=2
    scene.cycles.max_bounces=5
    scene.render.use_persistent_data=True
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.render.resolution_x,scene.render.resolution_y=960,600
    scene.render.resolution_percentage=100
    illuminate(scene)
    paints=palette()
    apron=Parts()
    apron.box('grass',0,0,-.24,1960,930,.21)
    apron.emit('Backdrop',paints)
    trees=[crown(i,paints) for i in (0,1,2,3,4)]
    for i,key in enumerate(TURNS):
        block=Block(key,paints)
        if key in ('se','sw'):
            school(block)
        else:
            dorm(block)
        stage(block,i,trees)
    bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()),compress=True)


if __name__=='__main__':
    main(Path(sys.argv[1]))

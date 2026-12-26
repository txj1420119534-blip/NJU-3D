"""West Building, Gulou campus, contemporary exterior and entrance study.

NJU Archives article 10651, first-floor plan and east/west elevations.
Metres, east/north/up. XY zero at centre of rectangular core, Z at front
walk. No surveyed height or scale bar. Normalize three floor outlines to
the published gross area, 3604 m². Aerial views constrain the return roof.
Gallery and room fit-out, slope, ivy and garden placement are provisional.
"""
import argparse
from math import cos, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'court'),str(HERE.parent/'study')]
from build import group, illuminate
from chapel import Plane, wall, materials, pigment
import west_roof
from model import uv0

# 772 x 275 and a 234 x 36 rear projection on the plan resized to 920 px.
SCALE = (3604/(3*(772*275+234*36)))**.5
Y = round(386*SCALE,2)
X = round(137.5*SCALE,2)
BAY = round(117*SCALE,2)
RETURN = X+round(36*SCALE,2)
BASE = -1.59
F1,F2 = 1.548,6.05
EAVE = 11.098
SITE = '04 West garden'
VIEWS = {
    'west_hero': ((79.2,.42,11.302),(0,0,9.757),36.7),
    'west_front': ((110,0,11.2),(0,0,11.2),66.),
    'west_reverse': ((-110,0,11.2),(0,0,11.2),66.),
    'west_detail': ((26.55,0,1.724),(9.2,0,3.392),34.65),
    'west_above': ((68,-38,57),(0,0,7.6),36.7),
    'west_lobby': ((9.794,-.45,1.72),(.357,.93,2.33),22.9),
    'west_corner': ((38,41,4.6),(1.8,7.85,10.34),30.),
}
ORTHO = ('west_front','west_reverse')


def finishes():
    p = materials()

    def surface(key,rgb,rough,metal=.0,glow=.0):
        mat = bpy.data.materials.new('gulou_mat_west_'+key+'_01')
        mat.diffuse_color = pigment(rgb)
        mat.use_nodes = True
        node = mat.node_tree.nodes.get('Principled BSDF')
        node.inputs['Base Color'].default_value = mat.diffuse_color
        node.inputs['Roughness'].default_value = rough
        node.inputs['Metallic'].default_value = metal
        if glow>0:
            node.inputs['Emission Color'].default_value = mat.diffuse_color
            node.inputs['Emission Strength'].default_value = glow
        p[key] = mat

    surface('reflection','4e5b62',.105,.57)
    surface('plaque','808e96',.37,.32)
    surface('paper','f2e9da',.51)
    surface('lantern','ffdcaa',.31,glow=5)
    surface('cream','dfd4bc',.49)
    surface('ac','cdcabb',.48,.1)
    surface('grille','545558',.61,.1)
    surface('shadow','281e1c',.76)
    surface('hedge','2f3b22',.88)
    for i,rgb in enumerate('344424 546329 657437 6f7a36 878536 756932'.split()):
        surface('bush%d'%i,rgb,.78)
    for i,rgb in enumerate('64442f 975134 ac492d b34129 cc5829 585229 827d38 834330'.split()):
        surface('leaf%d'%i,rgb,.69)
    for mat in p.values():
        mat.name = mat.name.replace('gulou_mat_chapel','gulou_mat_west')
    return p


def window(f,u,b,t,w,transparent=False):
    l,r = u-w/2,u+w/2
    f.rect('stone',l-.097,r+.097,b-.118,b,-.54,.065)
    f.rect('pane' if transparent else 'reflection',l,r,b,t,-.184,-.165)
    for a in (l,r):
        f.rect('panel',a-.047,a+.047,b,t,-.253,-.114)
    mid = b+(t-b)*.5
    for h in (b+.033,mid,t-.034):
        f.rect('red',l,r,h-.041,h+.041,-.224,-.104)
    for z in (b,mid):
        step = (t-b)/2.
        for s in (-1,1):
            x = u+w*.285*s
            f.rect('rail',x-.016,x+.016,z,z+step,-.211,-.136)
        for q in (.135,.83):
            h = z+q*step
            f.rect('rail',l,r,h-.017,h+.017,-.207,-.13)
        f.rect('rail',u-.014,u+.014,z+.83*step,z+step,-.211,-.136)
        f.rect('rail',u-.014,u+.014,z,z+.135*step,-.211,-.136)


def facade(f,p,rng,key,half,groups,front=False,back=False,raised=False):
    # Each group contains a centre line and a window count. Short cellar
    # openings travel below datum on the downhill west side.
    rows = [(2.27,5.22),(6.77,9.71)]
    if raised:
        rows.append((11.31,14.32))
    ytop = 15.328 if raised else EAVE
    openings = []
    if front:
        openings.append((-1.1,1.1,0,4.44))
    for i,(b,t) in enumerate([(BASE+.29 if back else .22, .718)]+rows):
        for centre,count in groups:
            if front and centre==0 and i<2:
                continue
            w = 1.19 if count!=8 else 1.23
            spacing = 1.615 if count!=8 else 1.79
            a = centre-(count-1)*spacing/2
            j = a+w/2+(count-1)*spacing
            first = a-w/2
            f.rect('carve',first-.206,j+.206,t,t+(.406 if i else .296),-.541,.056)
            if i:
                f.rect('stone',first-.201,j+.201,b-.16,b-.071,-.13,.08)
            for k in range(count):
                u = a+k*spacing
                openings.append((u-w/2,u+w/2,b,t))
                if i==0:
                    f.rect('reflection',u-w/2,u+w/2,b,t,-.185,-.149)
                    for side in (-1,0,1):
                        x = u+side*w*.464
                        f.rect('panel',x-.024,x+.024,b,t,-.199,-.104)
                    continue
                window(f,u,b,t,w,front and centre==0)
    wall(f,rng,-half,half,BASE-.047,ytop,openings)
    for z,t,d in [(1.053,1.199,.066),(1.199,1.277,.123),(1.277,1.322,.084),
                  (ytop-.961,ytop-.829,.075),(ytop-.578,ytop-.516,.083),
                  (ytop-.498,ytop-.28,.143)]:
        limits = ((-half,-2.1),(2.1,half)) if front and z<2 else ((-half,half),)
        for a,b in limits:
            f.rect('granite' if z<2 else 'stone',a,b,z,t,-.044,d)
    for j in range(int(half*2/.457)):
        u = -half+.137+j*.457
        f.rect('brick2',u,u+.239,ytop-.796,ytop-.578,-.015,.058)
        f.rect('red',u+.037,u+.191,ytop-.276,ytop-.135,-.084,.492)
        f.rect('panel',u+.016,u+.22,ytop-.159,ytop-.025,-.134,.799)
    if front or back:
        for s in (-1,1):
            u = s*21.503
            if abs(u)<half:
                f.rect('brick5',u-.108,u+.108,1.322,ytop-.54,-.048,.075)
                f.rect('stone',u-.185,u+.185,1.324,1.552,-.077,.08)
    f.finish(key,p)


def walls(p,rng):
    front = Plane(X,0,1,0)
    groups = [(0,3)]
    for s in (-1,1):
        groups += [(s*c,n) for c,n in ((4.,1),(7.98,3),(13.47,3),(18.99,3),(24.96,2))]
    facade(front,p,rng,'east',Y,groups,front=True)
    facade(Plane(-RETURN,0,-1,0),p,rng,'lecture',BAY,[(0,8)],back=True,raised=True)
    for s in (-1,1):
        rear = Plane(-X,s*(Y+11.48)*.5,-1,0)
        groups = [(s*((Y+11.48)*.5-i),2) for i in (14.11,18.94,24.95)]
        facade(rear,p,rng,'rear_'+str(s),(Y-11.48)*.5,groups,back=True)
        side = Plane(0,s*Y,0,s)
        groups = [(-s*c,2) for c in (-6.96,-3.03,.78,4.79,8.28)]
        # End fenestration derives from the plan; modern subdivisions vary.
        facade(side,p,rng,'side_'+str(s),X,groups,back=True)
        return_wall = Plane(-(X+RETURN)/2,s*BAY,0,s)
        wall(return_wall,rng,-(RETURN-X)/2,(RETURN-X)/2,BASE,15.371)
        return_wall.finish('return_'+str(s),p)

        stair = Plane(-X,s*(11.48+BAY)/2,-1,0)
        w = (11.48-BAY)/2
        windows = [(-.619,.619,a,b) for a,b in ((.94,3.42),(4.03,6.49),(7.11,9.71))]
        wall(stair,rng,-w,w,BASE,EAVE,windows+[(-.976,.976,BASE,.58)])
        for l,r,b,t in windows:
            window(stair,0,b,t,r-l)
            stair.rect('carve',l-.2,r+.2,t,t+.316,-.554,.101)
        for j in (-1,1):
            u = j*.47
            stair.rect('panel',u-.49,u+.49,BASE,.623,-.224,-.135)
            stair.rect('red',u-.39,u+.39,BASE+.181,.489,-.154,-.111)
            for t in (BASE+.28,-.5):
                stair.rect('panel',u-.313,u+.313,t,t+.74,-.139,-.092)
        stair.finish('rear_stairs_'+str(s),p)


def lettering(p):
    font = Path('/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc')
    if not font.exists():
        return
    letter = bpy.data.fonts.load(str(font))
    for i,char in enumerate('數學系'):
        glyph = bpy.data.curves.new('Door sign','FONT')
        glyph.font,glyph.body,glyph.size = letter,char,.485
        glyph.align_x = glyph.align_y = 'CENTER'
        glyph.extrude = .009
        obj = bpy.data.objects.new('gulou_bld_west_01_text_%d'%i,glyph)
        bpy.context.collection.objects.link(obj)
        obj.location = (11.512,2.15,2.71-.426*i)
        obj.rotation_euler = Matrix(((0,0,1),(1,0,0),(0,1,0))).to_euler()
        glyph.materials.append(p['shadow'])
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.convert(target='MESH')
        obj.select_set(False)


def entrance(p):
    f = Plane(0,0,1,0)
    f.rect('granite',-2.765,2.765,-.04,.053,X-.083,12.011)
    f.rect('carve',-2.80,2.80,4.715,5.342,X-.088,11.404)
    f.rect('stone',-2.845,2.845,5.341,5.512,X-.088,11.529)
    f.rect('carve',-2.86,2.86,5.51,5.644,X-.088,11.541)
    f.rect('shadow',-2.85,2.85,5.62,5.858,X-.088,11.499)
    f.rect('carve',-1.653,1.653,4.12,4.727,X-.031,11.095)
    f.rect('panel',-1.15,1.15,2.972,4.187,X-.018,11.062)
    for s in (-1,1):
        u = s*2.166
        f.rect('carve',u-.54,u+.54,.052,4.765,X-.087,11.37)
        f.rect('carve',s*1.4-.29,s*1.4+.29,.052,4.755,X-.077,11.082)
        f.rect('panel',s*1.045-.092,s*1.045+.092,3.12,4.186,X-.57,11.076)
        for a,b,r,d in ((.05,.255,.586,11.481),(.255,.39,.55,11.466),(.39,.855,.454,11.443),
                        (.855,.933,.554,11.494),(.933,1.039,.59,11.534),(1.039,1.172,.542,11.49),
                        (1.172,4.547,.515,11.421),(4.547,4.742,.551,11.477)):
            f.rect('carve',u-r,u+r,a,b,10.925,d)
        f.rect('granite',u-.416,u+.416,1.327,4.411,11.41,11.429)
        f.rect('stone',u-.387,u+.387,1.387,4.382,11.423,11.456)
        for side in (-1,1):
            v = u+side*.426
            f.rect('carve',v-.027,v+.027,1.251,4.519,11.415,11.464)
        for z in (1.27,1.42,4.396):
            f.rect('carve',u-.446,u+.446,z-.034,z+.034,11.417,11.466)
        f.rect('panel',s*1.045-.092,s*1.045+.092,.053,3.346,X-.57,11.062)
        # Two open leaves against the reveals.
        f.rect('red',s*.942-.042,s*.942+.042,.073,2.965,9.104,10.901)
        centre = .528*s
        f.rect('reflection',centre-.441,centre+.441,3.198,4.062,10.978,11.075)
        for d in (-1,1):
            for j in range(-7,8):
                lo,hi = max(-.45,j*.111-.407),min(.45,j*.111+.407)
                f.strip('rail',(centre+lo,3.638+d*(lo-j*.111)),(centre+hi,3.638+d*(hi-j*.111)),
                        .016,11.071,11.101)
    for base in (1.626,2.39):
        f.rect('plaque',-2.57,-1.765,base,base+.584,11.455,11.49)
        for i in range(4):
            f.rect('grille',-2.463,-1.897,base+.102+i*.067,base+.12+i*.067,11.485,11.492)
    f.rect('plaque',1.956,2.351,1.584,2.936,11.455,11.506)
    f.rect('bronze',-.169,.169,4.555,4.73,11.212,11.375)
    f.rect('lantern',-.137,.137,4.461,4.561,11.208,11.38)
    f.finish('portal',p)
    lettering(p)


def vestibule(p):
    f = Plane(0,0,1,0)
    f.rect('schist',-Y+.24,Y-.24,F2-.268,F2,-X+.24,X-.24)
    f.rect('lime',-Y+.24,Y-.24,10.176,10.478,-X+.24,X-.24)
    f.rect('floor',-Y+.24,Y-.24,F1-.21,F1,-X+.24,2.953)
    f.rect('floor',-BAY+.24,BAY-.24,F1-.21,F1,-RETURN+.24,-X+.24)
    for s in (-1,1):
        start,end = sorted((2.767*s,(Y-.332)*s))
        f.rect('floor',start,end,F1-.213,F1,2.928,X-.226)
        y = s*2.767
        f.rect('lime',y-.227,y+.227,-.53,5.859,1.163,9.72)
        f.rect('brick2',y-.228,y+.228,5.858,10.181,1.163,9.72)
        for key,a,b,w in [('stone',.103,.217,.253),('granite',.216,1.231,.24),('stone',1.23,1.36,.268)]:
            f.rect(key,y-w,y+w,a,b,3.34,9.72)
        # Return jambs and trim leading from the hall.
        f.rect('lime',s*2.29-.311,s*2.29+.311,F1,5.881,.9,1.292)
        f.rect('red',s*1.954-.058,s*1.954+.058,F1,5.478,.89,1.34)
        f.rect('red',s*2.461-.09,s*2.461+.09,.128,3.961,9.03,9.241)
    f.rect('lime',-2.05,2.05,5.429,5.844,.888,1.302)
    f.rect('red',-2.021,2.021,5.219,5.497,.89,1.345)
    f.rect('lime',-Y+.277,Y-.277,F1,5.906,-2.63,-2.169)
    f.rect('granite',-Y+.277,Y-.277,F1,2.575,-2.186,-2.122)
    f.rect('stone',-Y+.277,Y-.277,2.571,2.677,-2.186,-2.091)
    for y in (-16.24,-11.88,-6.32,0,6.32,11.88,16.24):
        f.rect('panel',y-.931,y+.931,F1,4.684,-2.177,-2.053)
        for s in (-1,1):
            mid = y+s*.441
            f.rect('rail',mid-.413,mid+.413,F1+.074,4.112,-2.074,-2.032)
            f.rect('reflection',mid-.324,mid+.324,2.775,4.024,-2.036,-2.011)
            f.rect('red',mid-.033,mid+.033,2.775,4.024,-2.012,-1.98)
            f.rect('red',mid-.369,mid+.369,3.33,3.381,-2.012,-1.98)
            f.rect('panel',mid-.337,mid+.337,F1+.187,2.666,-2.036,-2.025)
            f.rect('bronze',y+.126*s-.022,y+.126*s+.022,2.429,2.714,-2.033,-1.939)
            f.rect('pane',mid-.35,mid+.35,4.183,4.573,-2.06,-2.029)
    f.rect('granite',-2.551,2.551,-.244,.12,5.22,X+.557)
    f.rect('granite',-1.224,1.224,.004,.078,X-.336,11.153)
    for i in range(9):
        z = .12+(F1-.12)*(i+1)/9
        edge = 5.386-.289*i
        f.rect('granite',-2.55,2.55,-.037,z,edge-.29,edge)
        f.rect('stone',-2.55,2.55,z-.047,z,edge,edge+.038)
    for i in range(7):
        for j in range(8):
            y = (j-4)*.636
            x = 5.387+i*.637
            f.rect('paver',y+.003,y+.633,.12,.13,x,x+.632)
    for x in (2.35,5.29,8.3):
        f.rect('stone',-2.613,2.613,5.547,5.794,x-.152,x+.152)
        f.rect('bronze',-.26,.26,5.416,5.566,x-.201,x+.201)
        f.rect('lantern',-.22,.22,5.353,5.421,x-.17,x+.17)
    # Tread nosings and the wall-mounted brass baluster rails.
    for s in (-1,1):
        a,b = sorted((-2.431*s,-2.383*s))
        side = Plane(0,0,0,-1)
        side.strip('red',(2.91,2.511),(5.411,1.181),.077,a,b)
        side.strip('bronze',(2.91,2.456),(5.411,1.126),.022,a,b)
        for i in range(4):
            x = 3.08+i*.713
            z = 2.51-(x-2.91)*.532
            side.rect('bronze',x-.032,x+.032,z-.136,z,a,b)
            side.rect('bronze',x-.034,x+.034,z-.145,z-.10,min(a,-2.55*s),max(b,-2.55*s))
        side.finish('rail_'+str(s),p)
    f.finish('vestibule',p)
    for x in (-.52,3.461,7.64):
        data = bpy.data.lights.new('Warm opal','POINT')
        data.energy = 196 if x>1 else 101
        data.color = (1.,.786,.577)
        data.shadow_soft_size = .56
        lamp = bpy.data.objects.new('West lantern',data)
        bpy.context.collection.objects.link(lamp)
        lamp.location = (x,0,4.973)


def foliage(p,rng):
    """Heavier autumn runners on the north half. Intentional two-sided blades."""
    f = Plane(X,0,1,0)

    def leaf(x,z,d,tint):
        a = rng.uniform(-.77,.77)
        sc = rng.uniform(.044,.108)
        x0 = x+rng.uniform(-.045,.045)
        i = len(f.verts)
        for u,v,depth in [(0,0,0),(-.84,.32,.02),(-.71,-.27,.038),
                          (-.22,-.68,.047),(.12,-1.05,.074),(.61,-.37,.04),(.79,.33,.018)]:
            f.verts.append(f.point(x0+sc*(u*cos(a)+v*sin(a)),z+sc*(-u*sin(a)+v*cos(a)),d+depth))
        for j in range(1,6):
            f.faces.append((i,i+j,i+j+1))
            f.slots.append('leaf%d'%max(0,min(7,tint+rng.choice((-1,0,0,1)))))

    def runner(u,z,theta,steps,size,color):
        depth = rng.uniform(.089,.173)
        for j in range(steps):
            theta = .926*theta+rng.uniform(-.28,.28)
            v,t = u+.137*sin(theta),z+.133*cos(theta)
            if abs(v)>Y-.06 or (abs(v)<2.97 and t<6.4) or t>10.52:
                return
            f.strip('shadow',(u,z),(v,t),size,depth,depth+size)
            if size>.014 and j%5==1:
                runner(v,t,theta+rng.choice((-1.71,1.71)),rng.randint(7,26),.006,color)
            if t>1.9 and (v>6.15 or rng.random()<.35) and rng.random()<.74:
                leaf(v,t,depth+.01,color)
                leaf(v+.052,t-.033,depth+.011,color)
            u,z = v,t
    for start in [-26,-20.8,-13.16,-6.47,-5.93,-3.73,3.1,4.98,6.03,7.6,9.21,11,11.56,13.6,
                  14.19,15.37,16.55,17.54,19.33,20.22,21.,21.83,23.63,24.81,26.71,27.26]:
        runner(start,.45,0.,rng.randint(69,112),.021,rng.choice((1,2,2,3,4,5,7)))
    # A few dropped runners at the portal.
    for x in (.34,1.5,2.88):
        for j in range(16):
            t = 6.2-.086*j
            dx = .117*cos(.61*j+x)
            f.strip('shadow',(x+dx,t),(x+.117*cos(.61*(j+1)+x),t-.086),.009,1.616,1.629)
            if j%3==0:
                leaf(x+dx,t,1.638,2)
    f.finish('autumn',p)


def equipment(p):
    f = Plane(X,0,1,0)
    for x,z in ((4.25,1.31),(-4.097,5.994),(18.69,1.32),(22.63,5.997),(-16.31,1.31)):
        for s in (-1,1):
            u = x+.348*s
            f.rect('grille',u-.031,u+.031,z-.087,z,-.055,.56)
            f.rect('grille',u-.031,u+.031,z-.413,z-.01,.02,.07)
        f.rect('ac',x-.56,x+.56,z,z+.77,.059,.501)
        u = x-.118
        f.prism('grille',[(u+.339*cos(tau*i/28),z+.377+.339*sin(tau*i/28))
                          for i in range(28)],.499,.527)
        for i in range(-8,9):
            h = (.338**2-(i*.038)**2)**.5
            f.rect('ac',u-h,u+h,z+.371+.038*i,z+.384+.038*i,.526,.537)
        f.rect('plaque',x+.296,x+.517,z+.53,z+.62,.497,.512)
    f.finish('service',p)


def hedge_faces(p):
    # Folded small leaf sprays on the trimmed faces at the entrance.
    rng = Random(831)
    for s in (-1,1):
        f = Plane(13.48,2.94*s,0,-s)
        for _ in range(3257):
            u = rng.uniform(-2.494,2.635)
            z = rng.uniform(.056,1.117)
            d = rng.uniform(.01,.078)
            size = rng.uniform(.019,.059)
            i = len(f.verts)
            f.verts.extend((f.point(u-size,z,d),f.point(u+.007,z-size*.6,d+.018),
                            f.point(u+size,z+size*.44,d+.027),f.point(u-.014,z+size*.77,d+.012)))
            f.faces.extend(((i,i+1,i+2),(i+2,i+3,i)))
            f.slots.extend(['bush%d'%rng.randint(0,5)]*2)
        f.finish('hedge_'+str(s),p)


def grounds(p):
    import garden
    rng = Random(1925)
    f = Plane(0,0,0,-1)
    f.prism('grass',[(-160,-2.15),(162,-2.15),(162,-.034),(8,-.034),(-10,BASE-.046),
                     (-160,BASE-.046)],-154,154)
    f.rect('granite',-20,-12.87,BASE-.05,BASE,-31.15,31.15)
    f.finish('grade',p)
    f = Plane(0,0,1,0)
    f.rect('granite',-2.768,2.768,-.074,-.011,10.123,15.327)
    f.rect('paver',-42,42,-.062,-.012,16.896,20.41)
    f.rect('granite',-1.96,1.96,-.051,-.016,20.408,68.5)
    for j in range(6):
        for k in range(4):
            y = (k-2)*1.276
            x = 11.88+j*.836
            f.rect('stone',y+.004,y+1.272,-.015,.003,x,x+.829)
    for s in (-1,1):
        y = 29.5*s
        f.rect('paver',y-1.,y+1.,-.046,-.005,8,17.028)
        f.rect('hedge',min(3.081*s,28.94*s),max(3.081*s,28.94*s),-.04,1.065,15.72,16.289)
        f.rect('hedge',3.24*s-.294,3.24*s+.294,-.044,1.068,10.94,16.268)
    f.finish('court',p)
    hedge_faces(p)
    foliage(p,rng)
    equipment(p)
    col = bpy.context.collection
    saved = set(col.objects)
    garden.avenue(rng)
    trees = [bpy.data.meshes['Garden_'+tag] for tag in ('Crown_1','Crown_3','Crown_5','Conifer_1')]
    shrub = bpy.data.meshes['Garden_LowShrub']
    for o in set(col.objects)-saved:
        bpy.data.objects.remove(o,do_unlink=True)
    for s in (-1,1):
        for i in range(26):
            h = rng.uniform(.855,1.025)
            garden.place('West_Hedge',shrub,(16.11,s*(3.62+i*.976),.372),rng.uniform(-.16,.16),h)
        for i in range(5):
            garden.place('West_Return',shrub,(11.526+i*.925,s*3.207,.403),0,.878)
        for i in range(11):
            garden.place('West_Shrubs',shrub,(14.133+rng.random()*.39,s*(4.31+i*2.281),-.047),
                         rng.uniform(-.36,.36),rng.uniform(1.66,2.627))
        for i in range(9):
            x,y = -24+i*5.1,s*rng.uniform(33.5,38.)
            if x>9 and s>0:
                continue
            garden.place('West_Row',rng.choice(trees[:3]),(x,y,min(-.035,max(BASE,(x-8)*.089))),
                         rng.uniform(0,tau),rng.uniform(1.29,2.195))
    for i in range(42):
        x,y = -48+10*cos(tau*i/14),i*4.22-81.
        garden.place('West_Screen',rng.choice(trees[:3]),(x,y,BASE-.061),
                     rng.uniform(0,tau),rng.uniform(1.975,2.628))
    for i in range(19):
        garden.place('West_Back',rng.choice(trees[:3]),(-28+rng.uniform(-4,4),i*4.17-39,BASE-.045),
                     rng.uniform(0,tau),rng.uniform(1.575,2.319))
    for i,(x,y,scale,tree) in enumerate(((13.85,-5.835,1.31,3),(13.39,-11.96,1.98,1),
                                          (13.91,-24.58,1.92,0),(13.51,15.13,.875,2),
                                          (12.76,20.23,.68,1),(11.881,27.746,.73,3))):
        garden.place('West_Entry',trees[tree],(x,y,-.043),rng.uniform(0,tau),scale)


def create():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.cycles.seed = 1925
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.resolution_x,scene.render.resolution_y = 1200,750
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    group('01 West masonry')
    p = finishes()
    walls(p,Random(1911))
    group('02 West roof')
    west_roof.roofs(p)
    group('03 West entrance')
    entrance(p)
    vestibule(p)
    group(SITE)
    grounds(p)
    group('05 West rig')
    illuminate(scene)
    for name,(eye,aim,lens) in VIEWS.items():
        data = bpy.data.cameras.new(name)
        data.sensor_fit = 'HORIZONTAL'
        data.clip_start,data.clip_end = .035,600.
        if name in ORTHO:
            data.type,data.ortho_scale = 'ORTHO',lens
        else:
            data.lens = lens
        ob = bpy.data.objects.new(name,data)
        bpy.context.collection.objects.link(ob)
        ob.location = eye
        ob.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    scene.camera = scene.objects['west_hero']
    scene['study'] = 'west'
    scene['views'] = ','.join(VIEWS)
    scene['footprint_m'] = [X*2,Y*2,RETURN-X,BAY*2]
    scene['reference'] = 'NJU Archives 10651, plan and elevations. Gross area inferred scale'
    for ob in scene.objects:
        if ob.type=='MESH':
            ob.name = ob.name.replace('gulou_bld_chapel_','gulou_bld_west_')
            ob.data.name = ob.data.name.replace('gulou_bld_chapel_','gulou_bld_west_')
    for mat in bpy.data.materials:
        mat.name = mat.name.replace('gulou_mat_chapel_','gulou_mat_west_')
    for m in {ob.data for ob in scene.objects if ob.type=='MESH'}:
        if not m.uv_layers:
            uv0(m)
    bpy.context.view_layer.update()
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(exist_ok=True,parents=True)
    dest = out/'west.blend'
    if dest.exists():
        raise FileExistsError(dest)
    scene = create()
    print('Envelope m',list(scene['footprint_m']),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)


if __name__=='__main__':
    main()

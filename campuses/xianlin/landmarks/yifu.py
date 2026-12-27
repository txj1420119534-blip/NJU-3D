"""South-axis courts, measured facade study for the detailed edition only.

Yifu setting-out is along the external footprint, +Y inward. The first rim
of w187964910 runs west to east. Its second rim runs south to north along
the gate. The source map, shortened local runs and the original edition
remain separate. See the observation notes near the end of this file.
"""
from math import cos, sin, radians, ceil, pi
from kit import SWATCHES, pigment, plates, CUBE
from facade import entrance, glazing, plant_unit, light_room
from courts import fronts


# 2021 aerial intersections plus the 2026 two-camera check on the name wall.
# All five-storey wings retain a clear, consistent set of internal levels.
H = 3.73
PITCH = 4.46
SHAW = '邵逸夫楼'
TILE = 'shaw_tile'
RED = 'shaw_clay'
DRIP = 'shaw_copper'
WINDOW = ('glass_shaw_sky', 'glass_shaw', 'glass_shaw_blue', 'glass_shaw_cloud')
COLOURS = {
    TILE: '544f53', RED: '8a4a46', DRIP: '733627', 'shaw_post': '55494c',
    'shaw_edge': '514b4c', 'shaw_stone': '96918c', 'shaw_seam': '3b3737',
    'glass_shaw_sky': '89a2ad', 'glass_shaw': '749099', 'glass_shaw_blue': '6e8b98',
    'glass_shaw_cloud': '9eacaf', 'glass_shaw_open': 'a8bdc5',
    'pan_shutter': '923746', 'pan_ash': '838184', 'pan_screen': 'dfded6',
}


def finishes(kit):
    """Independent paint and fired tile. Leave all previously used materials alone."""
    if TILE in kit.materials:
        return
    SWATCHES.update(COLOURS)
    for tag, code in COLOURS.items():
        mat = kit.surface(tag)
        nt = mat.node_tree
        nodes = nt.nodes
        wire = nt.links.new
        bs = nodes['Principled BSDF']
        if tag.startswith('glass_'):
            bs.inputs['Metallic'].default_value = .135
            bs.inputs['Roughness'].default_value = .071
            bs.inputs['Coat Weight'].default_value = .37
            continue
        if tag not in (RED, TILE, 'pan_ash'):
            bs.inputs['Metallic'].default_value = .45 if tag != 'pan_screen' else .12
            bs.inputs['Roughness'].default_value = .38
            continue
        space = nodes.new('ShaderNodeTexCoord')
        space.location = (-1230, 120)
        noise = nodes.new('ShaderNodeTexNoise')
        noise.location = (-987, -196)
        noise.inputs['Scale'].default_value = .67
        noise.inputs['Detail'].default_value = 4.7
        wire(space.outputs['Object'], noise.inputs[0])
        colour = pigment(code)
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.location = (-680, -211)
        for pt, t, val in zip(ramp.color_ramp.elements, (.24, .79), (.76, 1.11)):
            pt.position = t
            pt.color = (val, val, val, 1.)
        wire(noise.outputs['Fac'], ramp.inputs[0])
        unit = nodes.new('ShaderNodeTexBrick')
        unit.location = (-979, 340)
        # Kit UV0 repeats at 2 m. Fine horizontal terracotta tile courses.
        wire(space.outputs['UV'], unit.inputs['Vector'])
        unit.offset = 0.
        unit.squash = 1.
        unit.inputs['Scale'].default_value = 2.
        unit.inputs['Mortar Size'].default_value = .0021 if tag != 'pan_ash' else .005
        unit.inputs['Mortar Smooth'].default_value = .7
        unit.inputs['Brick Width'].default_value = .206 if tag != 'pan_ash' else 1.07
        unit.inputs['Row Height'].default_value = .056 if tag != 'pan_ash' else .617
        for name, strength in (('Color1', .91), ('Color2', 1.12), ('Mortar', .61)):
            unit.inputs[name].default_value = (*[v*strength for v in colour[:3]], 1.)
        mix = nodes.new('ShaderNodeMixRGB')
        mix.location = (-360, 300)
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = .87
        wire(unit.outputs['Color'], mix.inputs[1])
        wire(ramp.outputs[0], mix.inputs[2])
        wire(mix.outputs[0], bs.inputs['Base Color'])
        relief = nodes.new('ShaderNodeBump')
        relief.location = (-337, -75)
        relief.invert = True
        relief.inputs['Distance'].default_value = .0028
        relief.inputs['Strength'].default_value = .26
        wire(unit.outputs['Fac'], relief.inputs['Height'])
        wire(relief.outputs[0], bs.inputs['Normal'])
        bs.inputs['Roughness'].default_value = .57


def leaf(g, x, y, z, w, h, angle):
    """Top-hung opening light. No sealed pane left behind the moving sash."""
    a = radians(angle)
    def box(tag, dx, depth, drop, width, thick, height):
        c, s = cos(a), sin(a)
        v = []
        for u in (drop+height*.5, drop-height*.5):
            for side, rear in ((-1,-1), (1,-1), (1,1), (-1,1)):
                d = depth + rear*thick*.5
                v.append((x+dx+side*width*.5, y+c*d-s*u, z-s*d-c*u))
        g.add(tag, v, CUBE)
    box('glass_shaw_open', 0, 0, h*.5, w-.058, .019, h-.058)
    for sign in (-1,1):
        box('brushed', sign*(w-.036)*.5, -.007, h*.5, .036, .044, h)
        box('shaw_edge', 0, -.008, h*.5+sign*(h-.04)*.5, w-.072, .047, .04)
        side = x+sign*(w*.5-.045)
        g.rod('brushed', (side,y+.034,z-h*.73),
              (side,y-h*.83*sin(a),z-h*.83*cos(a)), .017)


def curtain(g, x, z, w, h, key):
    # Alternating fabric depths and side gathers within the reveal.
    for sign in (-1, 1):
        if (key%5 == 0 and sign == -1) or abs(x+sign*w/2)<.11 or abs(x+sign*w/2-PITCH)<.11:
            continue
        n = 2 + (3*key+sign*2)%5
        size = min(.119, w*.45/n)
        for j in range(n):
            g.box('blind' if j%2 else 'curtain', x+sign*(w/2-(j+.5)*size),
                  .32+(j%2)*.047, z, size*1.008, .042, h)
    g.box('darkroom' if key%4 else 'coolroom', x, 1.24, z-.025,
          w+.086, .085, h+.09)
    if key%5 == 3:
        g.box('lamp_white', x, .79, z+h-.058, 1.06, .122, .039)


def window(g, x, z, w, h, hand, key, opened):
    # Main light with the upper vent and one narrow operable sash.
    y = .098
    a = x-w/2
    mid = x+hand*.028
    b = x+w/2
    lo, hi = z+h*.367, z+h*.745
    for u in (a, mid, b):
        g.box('shaw_edge', u, y, z, .064, .107, h)
    for v in (z, lo, z+h):
        g.box('shaw_edge', x, y, v-.029, w-.062, .102, .058)
    for i,(u,v) in enumerate(((a,mid),(mid,b))):
        opening = i == (0 if hand>0 else 1)
        if opening:
            g.box('shaw_edge', (u+v)/2, y, hi-.025, v-u-.061, .096, .05)
        tag = WINDOW[key%len(WINDOW)]
        lights = (z,lo,hi,z+h) if opening else (z,lo,z+h)
        for j, (base,top) in enumerate(zip(lights,lights[1:])):
            if opened and opening and j==1:
                leaf(g, (u+v)*.5, y-.042, top-.027, v-u-.044, top-base-.051, 26.)
            else:
                g.box(tag, (u+v)*.5, y+.023, base+.019, v-u-.042, .016, top-base-.038)
    curtain(g, x, z, w, h, key)


def cell(g, hand, key, opened, first, last, upper, backward):
    """Alternating projecting hoods interlock with the uprights above.

    A local bay on the name wall is 66.85/15 m wide. The B course is
    offset by half a bay. Its main light crosses a module boundary, so
    only cut the wrap at a physical corner or change of material.
    """
    p = PITCH
    f = g.turn(-p/2,0.)
    z = .096
    top = 2.44
    height = top-z
    if backward:
        first,last = last,first
    g.box(TILE, 0., .201, -.252, p, .61, z+.252)
    g.box(TILE, 0., .106, top, p, .415, H-.252-top)
    if hand < 0:
        a,b = (0. if first else -.25),2.273
        narrow=2.732
        piers = [(b,2.523),(2.941,p-.25)]
        if last:
            piers[-1]=(2.941,p)
    else:
        a,b = 2.474,(p if last else p+.533)
        narrow=1.99
        piers = [(.533,1.781),(2.199,a)]
        if first:
            glazing(f,.2665,.092,z,.528,height,WINDOW[(key+1)%4],1,True,'shaw_edge')
            f.box('curtain',.371,.243,z,.264,.029,height)
    window(f,(a+b)*.5,z,b-a,height,hand,key,opened)
    glazing(f,narrow,.108,z,.418,height,WINDOW[(key+2)%4],1,False,'shaw_edge')
    for y in (.33, .67):
        f.box('shaw_edge',narrow,.061,z+height*y,.392,.077,.044)
    f.box('curtain',narrow,.289,z,.45,.025,height)
    for left,right in piers:
        f.box(TILE, (left+right)/2, .077, z, right-left, .33, height)
    # 2014 paired views 2/8 support ~0.18 m deep relief and an upright
    # width close to 0.95 m, instead of a metal window frame drawn flat.
    crown=.754
    pier=crown+p/2
    if hand>0:
        crown,pier=pier,crown
    stop=min(crown+1.736,p) if last else crown+1.736
    post_top=H-.061 if upper else top+.009
    f.box(TILE,pier+.479,-.184,-.052,.958,.197,post_top+.052)
    f.box(DRIP,pier+.479,-.177,post_top-.012,.982,.241,.022)
    x=(crown+stop)*.5
    f.box(TILE,x,-.184,top+.012,stop-crown,.203,H-top-.075)
    f.box(DRIP,x,-.195,top-.009,stop-crown+.015,.235,.029)
    if upper:
        f.box(DRIP,x,-.186,H-.071,stop-crown+.016,.231,.021)
    f.box(DRIP,(a+b)/2,-.027,z-.021,b-a,.168,.025)
    if backward:
        # This is a new prototype in kit.repeat. Reflect in local space
        # and reverse face order, preserving all positive object scales.
        verts,faces,_=g.geometry
        verts[:]=[(-x,y,z) for x,y,z in verts]
        faces[:]=[tuple(reversed(face)) for face in faces]


def stack(f,x,w,level,hand,seed,opened,first,last,upper,backward):
    params=(hand,seed%6,opened,first,last,upper,backward)
    name='shaw_'+'_'.join(str(int(v)) for v in params)
    f.repeat(name,lambda g:cell(g,*params),x,0.,level*H,w/PITCH)


def grille(f,start,end,z,depth,height,pitch=.192,bar=.059):
    n=max(2,round((end-start)/pitch))
    for j in range(n):
        f.box('shaw_edge',start+(j+.5)*(end-start)/n,depth,z,bar,.182,height)


def band(f,x,w,z,bottom,high,count):
    """Horizontal ribbon behind narrow ceramic-colored screens."""
    f.box(RED,x,.151,z,w,.401,bottom)
    f.box(RED,x,.141,z+bottom+high,w,.389,H-bottom-high)
    glazing(f,x,.277,z+bottom,w-.052,high,'glass_shaw',max(2,round(w/1.15)),False,'shaw_post')
    for k in range(count):
        hh=z+bottom+high*(k+.5)/count
        f.box(DRIP,x,-.104,hh-.039,w,.152,.078)
    m=ceil(w/2.02)
    for j in range(m+1):
        f.box('shaw_post',x+((j/m)-.5)*(w-.078),-.092,z+bottom,.044,.168,high)


def red_base(f,a,b):
    if b-a < .12:
        return
    run=f.turn(a,0)
    w=b-a
    inset=run.turn(0,.51)
    band(inset,w/2,w,0,1.15,1.88,7)
    inset.box(RED,w/2,.155,H,w,.406,1.47)
    inset.box(DRIP,w/2,.081,H+1.43,w,.318,.048)
    grille(inset,.026,w-.026,H+1.47,.18,H-1.71)
    glazing(inset,w/2,.482,H+1.47,w-.04,H-1.71,'glass_shadow',max(1,round(w/1.61)),False)
    run.box('shaw_post',w/2,.263,H*2-.317,w,.694,.071)
    # Wrap the recessed podium and cover the exposed intervening deck edge.
    run.box(RED,w/2,.252,H-.293,w,.599,.392)
    run.box(DRIP,w/2,.269,H+.082,w,.684,.036)
    for side in (.037,w-.037):
        run.box(RED,side,.383,0,.074,.655,H+1.47)
        run.box('shaw_edge',side,.409,H+1.47,.074,.689,H-1.71)


def name(f,pitch):
    for j,ch in enumerate(SHAW):
        x=(j+1+1.622/PITCH)*pitch
        ob=f.letters(ch,x,-.331,5*H-.681,.812,'porcelain')
        ob.name=f'xl_shaw{j+1}_sign'
        ob.data.name='xl_hero_shaw_letter_'+str(j+1)


def door(f, a, b, start):
    """Retain the original ground-level entrance centre and glass door family."""
    span = b-a
    if span < .1:
        return
    if start is None:
        glazing(f,(a+b)*.5,.186,.086,span-.018,3.35,'glass_shaw',2)
        f.box(TILE,(a+b)*.5,.066,3.436,span,.287,.294)
        return
    entrance(f.turn(0,start),(a+b)*.5,0,span,H,'shaw_post',False)


def outer(f, w, id_, rank, count, floors, red=None, covered=None):
    # Preserve an entrance at the old ground bay centre, even where the upper
    # floor pitch has changed. No repeat crosses a shared wall between wings.
    pitch = w/count
    previous = max(1,round(w/4))
    x_door = (previous//2+.5)*w/previous if w > 14 else None
    if covered and x_door and covered[0] < x_door < covered[1]:
        x_door = None
    reveal = (x_door-1.7,x_door+1.7) if x_door else None
    # Main eastern run faces the gate. Pair the solar opening with its
    # observed location on the top and third storeys in the winter frames.
    shaw = id_ == 910 and rank == 1
    for k in range(floors):
        active={}
        for j in range(count):
            x = pitch*(j+.5)
            if covered and covered[0] < x < covered[1] and k<3:
                continue
            if red and red[0]<=j<red[1] and k<2:
                continue
            left,right=x-pitch/2,x+pitch/2
            if k==0 and reveal and left<reveal[1] and right>reveal[0]:
                if reveal[0]>left+.1:
                    door(f,left,reveal[0],None)
                if right>reveal[1]+.1:
                    door(f,reveal[1],right,None)
                continue
            active[j]=x
        for j,x in active.items():
            hand = (-1 if (rank+k)%2 else 1)
            if id_==920 and rank==1:
                hand = -hand
            seed = 3*rank+5*j+7*k+id_
            opened = ((j,k) in {(6,4),(6,2)}) if shaw else (seed+3*k*j)%19 == 3
            stack(f,x,pitch,k,hand,seed,opened,j-1 not in active,j+1 not in active,
                  k==floors-1,rank%2==0)
    if red:
        a,b = red[0]*pitch,red[1]*pitch
        if reveal and a < x_door < b:
            red_base(f,a,reveal[0])
            red_base(f,reveal[1],b)
            f.box(RED,x_door,.65,H,3.4,.38,1.47)
            f.box(RED,x_door,.252,H-.293,3.4,.599,.392)
            f.box(DRIP,x_door,.269,H+.082,3.4,.684,.036)
            f.box('shaw_post',x_door,.263,H*2-.317,3.4,.694,.071)
            grille(f,*reveal,H+1.47,.706,H-1.71)
            glazing(f,x_door,.966,H+1.47,3.39,H-1.71,'glass_shadow',3)
        else:
            red_base(f,a,b)
    if reveal:
        depth = .64 if red and red[0]*pitch<x_door<red[1]*pitch else .102
        door(f,*reveal,depth)
    if shaw:
        name(f,pitch)


def roof(g,row,run,id_,z):
    cap = .60 if id_!=919 else .285
    for f, w, _ in run:
        material=RED if id_==913 else TILE
        f.box(material,w/2,.047,z-.034,w,.32,cap+.005)
        f.box('brushed',w/2,.046,z+cap-.029,w+.026,.372,.029)
        # Thin red lining, with a low parapet shielding the air-handling plant.
        f.box('shaw_edge',w/2,.2,z+cap-.069,w,.036,.041)
    if id_==920:
        # West half of the low wing has the broad glass lantern seen on XL_01.
        f=run[1][0].turn(1.87,1.95)
        f.box('shaw_stone',4.16,4.32,z,8.57,8.94,.37)
        for j in range(8):
            for k in range(8):
                f.slope('glass_shaw_cloud',.52+1.04*j,.54+1.08*k,
                        z+.81+.095*min(k,7-k),1.008,1.048,.095 if k<4 else -.095,.062)
        for j in range(9):
            f.box('brushed',4.16,j*1.08,z+.794+.095*min(j,8-j),8.37,.047,.081)
            f.slope('brushed',1.04*j,2.16,z+.79,.047,4.32,.38,.078)
            f.slope('brushed',1.04*j,6.48,z+1.17,.047,4.32,-.38,.078)
        for side in (0.,8.32):
            glazing(f.turn(side,0,pi/2),4.32,0,z+.35,8.64,.448,'glass_shadow',8,False)
            for k in range(8):
                f.box('shaw_stone',side,(k+.5)*1.08,z+.768,.12,1.08,.119+.095*min(k,7-k))
        for y in (0.,8.64):
            glazing(f,4.16,y,z+.35,8.32,.448,'glass_shadow',8,False)
        service = [(1,15.3,3,1.56)]
    elif id_==913:
        service=[(2,8.7,3,2.44),(2,20.,2,2.44),(2,36.2,4,2.44),
                 (2,50.1,3,2.44),(0,3.2,2,1.98)]
    elif id_ in (910,911):
        service=[(1,4.1,2,3.44),(1,13.7,2,3.44),(1,27.8,5,3.44),
                 (1,46.2,3,3.44),(2,10.7,3,2.45),(2,26.3,3,2.45),(2,50.2,3,2.45)]
    else:
        return
    for rank,x,n,y in service:
        f,w,_=run[rank]
        for i in range(n):
            f.repeat('shaw_condenser',plant_unit,x+1.47*i,y,z).scale=(.81,.72,.608)
        f.box('steel',x+.72*(n-1),y+1.02,z+.043,n*1.51,.195,.086)
    for rank in ([1,2] if id_ in (910,911) else [2] if id_==913 else [1]):
        f,w,_=run[rank]
        for j in range(2):
            f.box('zinc',w/2,7.13+j*.36,z+.13,w-4.72,.26,.16)
            f.box('shaw_post',w*.66,7.10+.36*j,z+.273,.098,.29,.041)
        for j in range(1,round(w/2.3)):
            f.box('shaw_post',j*2.29,7.3,z,.11,.92,.16)
        for j in range(round(w/4.5)):
            f.box('shaw_seam',j*4.48+.61,6.,z-.006,.043,11.16,.016)


def lobby(g):
    # Registration based on VR note 69 and panorama 3-07 b. The nameplate
    # looks north from a setback BETWEEN the red wing and Yifu's west end.
    row = g.kit.data['buildings']['w187964910']
    f = g.turn(*row['anchor'], row['yaw']).turn(-38.745,23.41,pi)
    w = 12.34
    height = 8.097
    f.box('shaw_post',0.,3.945,height-.36,w,8.124,.36)
    f.box('shaw_post',0.,-.103,6.66,w,.58,height-6.66)
    f.box('brushed',0.,-.081,height,w,.718,.065)
    name_plate=f.letters('左 涤 江 楼',0.,-.432,7.4,.86,'white',1.48)
    name_plate.name='xl_south_sign'
    name_plate.data.name='xl_hero_letters_south'
    for side in (-1,1):
        f.box('shaw_post',side*(w*.5-.234),4.,0,.47,8.26,7.91)
        f.box('shaw_post',side*(w*.5-.504),-.081,0,.31,.342,6.67)
    f.box('shaw_post',0.,-.078,.16,.386,.32,6.51)
    for j in range(2):
        face=f.turn((-1 if j==0 else 1)*w*.241,0)
        grille(face,-2.766,2.766,3.79,.072,2.87,.412,.129)
        glazing(face,0.,.43,3.77,5.517,2.94,'glass_shaw',5)
        for side in (-1,1):
            if side*(-1 if j==0 else 1) > 0:
                grille(face,.08 if side>0 else -2.711,2.711 if side>0 else -.08,.36,.091,3.42,.412,.129)
        glazing(face,0.,.43,.36,5.515,3.43,'glass_shop',5)
        f.box('darkroom',(-1 if j==0 else 1)*2.908,5.54,.18,5.796,.16,7.14)
        pivot = 1.28 if j==0 else -1.28
        for h in (.384,1.1,2.85):
            face.box('steel',pivot,.349,h,2.31,.064,.061)
        for sign in (-1,1):
            face.box('steel',pivot+sign*.516,.333,.39,.054,.076,2.47)
            x=pivot+sign*.113
            face.rod('brushed',(x,.225,1.17),(x,.225,1.98),.041,9)
            for h in (1.214,1.937):
                face.box('brushed',x,.349,h,.026,.247,.031)
        face.box('sill',pivot,.458,.356,2.31,.94,.037)
        face.box('lamp_white',pivot,1.248,3.001,.727,.266,.039)
    f.box('shadow',0.,.015,3.557,w,.74,.235)
    f.box('steel',0.,-1.236,3.545,5.94,2.74,.154)
    f.box('glass_shaw_cloud',0.,-1.236,3.699,5.92,2.71,.037)
    for j in range(4):
        f.box('lamp',1.46*(j-1.5),-1.41,3.528,1.16,.124,.03)
    # Shallow entry stair and a flush paving return at the portal only.
    f.box('shaw_stone',0.,-.03,-.48,w,2.37,.84)
    for i in range(3):
        f.box('pewter',0.,-1.387-i*.368,-.32,7.87,.37,.68-.12*i)
        f.box('brushed',0.,-1.561-i*.368,.326-i*.12,7.86,.034,.026)


def red_wing(g, run):
    for rank,(f,w,_) in enumerate(run):
        for z in range(5):
            roofline=H*z
            cut = {1:(0.,9.87),2:(24.91,38.41),4:(38.59,w)}.get(rank)
            if cut and z < (2 if rank==4 else 3):
                for a,b in ((0.,cut[0]),(cut[1],w)):
                    if b-a > .3:
                        band(f,(a+b)*.5,b-a,roofline,1.047,1.81,7)
            else:
                band(f,w*.5,w,roofline,1.047,1.81,7)
    lobby(g)


def build(g, row):
    """Replace only the detailed southern court skin, never the survey table."""
    finishes(g.kit)
    id_ = int(row['id'][-3:])
    floors = 3 if id_==920 else int(row['tags']['building:levels'])
    rise=3.49 if id_==919 else H
    heights = [k*rise for k in range(floors+1)]
    plates(g,row,heights,roof='deck')
    run=list(fronts(g,row))
    roof(g,row,run,id_,heights[-1])
    if id_==913:
        red_wing(g,run)
        return
    if id_==919:
        # The western three-storey link has a plain entrance without a plaque.
        for idx in (1,3):
            f,w,_=run[idx]
            entrance(f,w/2,0,w,rise,'shaw_post',False)
            for j in (1,2):
                glazing(f,w/2,.343,j*rise,w,rise-.25,'glass_shadow',10)
                grille(f,0.,w,j*rise,.038,rise-.25)
                f.box('shaw_post',w/2,.023,j*rise-.24,w,.43,.26)
        return
    pitches = {910:(3,15,15,3,12,12),911:(3,15,15,3,12,12),
               920:(3,6,0,6),921:(5,0,5,0)}[id_]
    podium = {(910,1):(5,15), (910,2):(0,9), (911,1):(5,15),
              (911,2):(0,11), (910,5):(0,7), (911,5):(0,7)}
    joins = {(910,5):(40.2,54.), (911,4):(0.,13.49), (911,5):(43.92,54.)}
    for rank,(f,w,_) in enumerate(run):
        count=pitches[rank]
        if count:
            outer(f,w,id_,rank,count,floors,podium.get((id_,rank)),joins.get((id_,rank)))


def screen(g, x, y, z, w, h, tag):
    """Through-cut condenser cover. Bars meet at edges instead of overlapping."""
    nx,nz=14,5
    step=w/nx
    rise=h/nz
    a,b=.068,.086
    for k in range(nz+1):
        g.box(tag,x,y,z+k*rise-b*.5,w+a,.046,b)
    for j in range(nx+1):
        for k in range(nz):
            g.box(tag,x-w*.5+j*step,y,z+k*rise+b*.5,a,.046,rise-b)
    g.box('brushed',x,y+.036,z+h+.025,w+.081,.14,.035)


def pan_bay(g,code,corner,portal):
    """The apparent red panels in the gate view are fins, not red glazing."""
    for j in range(3):
        h=4.16
        z=h*j
        k=code+3*j+j*j
        left=-.693 if corner else -1.593
        right=1.583
        lo,hi=.374,3.656
        depth=1.296
        for l,r in [(-2.,left),(right,2.)]:
            g.box('pan_ash',(l+r)/2,depth*.5,z,r-l,depth,h)
        for base,stop in [(0.,lo),(hi,h)]:
            g.box('pan_ash',(left+right)/2,depth*.5,z+base,
                  right-left,depth,stop-base)
        centre=.466
        if not corner:
            glazing(g,-1.254,.108,z+lo,.652,hi-lo,'glass_shaw_sky',1,True,'steel')
            g.box('steel',-1.26,.076,z+lo+.736,.694,.147,.047)
            g.box('pan_shutter',-.771,.593,z+lo,.298,1.428,hi-lo)
            g.box('pan_shutter',-.775,-.126,z+lo,.302,.043,hi-lo)
            for m in (1,2,3):
                g.box('shaw_edge',-.777,-.15,z+lo+m*.81,.28,.016,.016)
        glazing(g,centre,depth-.083,z+lo,2.178,hi-lo,WINDOW[k%4],2,True,'steel')
        g.box('brushed',1.163,depth-.158,z+.64,.035,.067,2.296)
        if k%7==0:
            for m in range(10):
                g.box('blind',centre,depth+.094,z+hi-.15*(m+1),2.149,.036,.123)
        # Five rows of apertures are visible in panorama 2-04 left.
        if j or not portal:
            screen(g,centre,-.161,z+lo+.045,2.094,.848,'pan_screen')
            if k%4==1:
                g.box('pewter',.763,.428,z+lo+.057,1.142,.416,.995)
                for m in range(10):
                    g.box('brushed',.763,.208,z+lo+.116+.087*m,1.032,.047,.021)
        g.box('shaw_seam',0.,-.003,z+h-.021,4.,.019,.024)
        light_room(g, 0, depth+.139, z, 3.916, h-.265, k, 2.52, j==1 and code%3==1)


def pan_lobby(g, doors, front, reveal, rise, head):
    """Fittings against the measured four-bay portal, all inside its footprint."""
    g.box('coolroom', 0, 4.47, rise, doors, .12, head-rise)
    g.box('ivory', 0, reveal+.165, rise, .474, .157, head-rise)
    g.box('steel', 0, reveal-.024, 5.08, doors, .168, .076)
    g.box('steel', 0, reveal-.04, 6.84, doors, .182, .102)
    for j in range(-4,5):
        x=j*doors/10
        g.box('steel', x, reveal-.055, rise+.018, .058, .076, 2.773)
        g.box('brushed', x, reveal+.087, 4.12, .093, .042, 2.72)
    for sign in (-1,1):
        x=sign*(doors/2+.641)
        g.box('brushed', x, front-.056, rise+.847, .89, .088, .629)
        g.box('glass_sage', x, front-.107, rise+.883, .822, .027, .563)
        for i in range(5):
            g.box('nickel', x-.132, front-.127, rise+.701+i*.061, .419, .017, .018)
        g.box('brushed', sign*doors*.248, 3.49, rise, .208, .334, head-rise)
    for i in range(5):
        x=(i-2)*doors*.2
        g.box('blind', x, 4.387, rise+3.176, doors*.194, .017, 1.461)
        g.box('lamp', x, 3.264, head-.382, .572, .096, .059)


def pan(f,side,w,n,j,code,x,span,base,portal):
    """Detailed edition of the two elevations next to the south approach."""
    finishes(f.kit)
    corner=(side==0 and w>60 and j==0)
    if corner:
        # South-west corner reads downwards in the 2026 university footage.
        # This second inscription is typed. The west entrance plaque is the
        # original object, still eligible for the separate six-sign overlay.
        for i,char in enumerate('电子科学与工程学院'):
            ob=f.letters(char,1.332,-.143,20.683-1.058*i,.769,'white')
            ob.name=f'xl_pan_vertical_{i+1}'
            ob.data.name=f'xl_hero_pan_vertical_{i+1}'
    key=f'pan_upper_{code}_{int(corner)}_{int(portal)}'
    f.repeat(key,lambda g:pan_bay(g,code,corner,portal),x,-.018,base,span/4)
    if side==3 and not portal and j<.77*n:
        for sign in (-1,1):
            for level in (.741,5.293):
                f.repeat('pan_lower',lambda g:screen(g,0.,0.,0.,1.626,.779,'nickel'),
                         x+sign*.25*span,-.214,level,span/4)


# Observation record (all dimensions other than mapped rims are estimates).
# - NJU Architectural Design Institute, http://www.adinju.com/projectpost.php?id=84
#   Site area and gross floor area are different measures. The six projected
#   rings times storey count give ~23,768 m², 5.8% above the 22,462 m² gross
#   reference. They include voids, links and entries. No uniform rescaling.
# - https://commons.wikimedia.org/wiki/File:南大邵逸夫楼2.jpg and ...楼8.jpg,
#   Ralfno7 (2014-02-02), CC BY-SA 3.0. The tall Yifu wing is five storeys.
#   Paired close views support 15 bays over ~66.85 m, 0.95 m uprights,
#   ~0.18 m relief and a half-bay shift. A different opening state is visible
#   in 2026. The typed lettering may be replaced privately via inscription/shaw.py.
# - 2021 university aerials (南大仙林校区航拍20211219, 01/02/08) and the
#   university film at https://www.nju.edu.cn/info/3401/490641.htm constrain
#   relative roof heights. The low wing w187964920 has a skylight and three
#   storeys (also 南大邵逸夫楼3.jpg). Do not silently replace the raw OSM tags.
# - https://vr.nju.edu.cn/ scenes xl-3-07 back and xl-2-04 left and note 69
#   locate the recessed north entrance between Yifu and the red wing, and
#   distinguish Pan's west inscription from the vertical one on the south.
#   The old western link keeps plain entrances. Rear fenestration, equipment,
#   air conditioning screens, room treatments and finishes remain estimates.

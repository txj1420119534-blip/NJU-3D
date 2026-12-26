"""North Building entrance study. Metres in the study-03 hall coordinate frame.

The pair of turning flights and the transverse corridor follow the published
plans. Riser counts, floor build-up, wood profiles, colours and lamps are
working hypotheses. This cutaway replaces the blind glazing of the exterior
study and must not be superimposed on its stairwell without removing it.
"""
from math import sin, cos, pi, tau
from random import Random

import bpy
from mathutils import Vector

F1 = 1.065
F2 = 4.565
TOP = 9.675
RISE = (F2-F1)/20
W = 4.35
HS = -11.2
XEND = 14.0
CUBE = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]


def pigment(rgb):
    return tuple((v/255)**2.2 for v in bytes.fromhex(rgb))+(1.,)


def finishes():
    palette = {}

    def surface(label, color, rough, second=None, size=4., grain=None, metal=0., glow=0.):
        mat = bpy.data.materials.new('gulou_mat_north_'+label+'_01')
        palette[label] = mat
        mat.diffuse_color = pigment(color)
        mat.use_nodes = True
        nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
        shader = nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = mat.diffuse_color
        shader.inputs['Roughness'].default_value = rough
        shader.inputs['Metallic'].default_value = metal
        if glow:
            shader.inputs['Emission Color'].default_value = pigment(color)
            shader.inputs['Emission Strength'].default_value = glow
        if not second:
            return
        coord = nodes.new('ShaderNodeTexCoord')
        coord.location = (-1160,200)
        vector = coord.outputs['Object']
        if grain is not None:
            stretch = nodes.new('ShaderNodeVectorMath')
            stretch.operation = 'MULTIPLY'
            stretch.location = (-970,200)
            stretch.inputs[1].default_value = grain
            link(vector,stretch.inputs[0])
            vector = stretch.outputs[0]
        noise = nodes.new('ShaderNodeTexNoise')
        noise.location = (-780,200)
        noise.inputs['Scale'].default_value = size
        noise.inputs['Detail'].default_value = 6.
        noise.inputs['Roughness'].default_value = .68
        noise.inputs['Distortion'].default_value = .23
        link(vector,noise.inputs['Vector'])
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.location = (-520,230)
        a,b = ramp.color_ramp.elements
        a.position,b.position = .21,.79
        a.color,b.color = pigment(color),pigment(second)
        link(noise.outputs[0],ramp.inputs[0])
        link(ramp.outputs[0],shader.inputs['Base Color'])
        speckle = nodes.new('ShaderNodeTexNoise')
        speckle.location = (-720,-220)
        speckle.inputs['Scale'].default_value = 107.
        speckle.inputs['Detail'].default_value = 4.
        link(vector,speckle.inputs[0])
        bump = nodes.new('ShaderNodeBump')
        bump.location = (-310,-200)
        bump.inputs['Distance'].default_value = .0011
        bump.inputs['Strength'].default_value = .54 if grain else .78
        link(speckle.outputs[0],bump.inputs['Height'])
        link(bump.outputs['Normal'],shader.inputs['Normal'])

    surface('lime','cebfa0',.83,'fff9ea',1.6)
    surface('ceiling','e9e1cf',.78)
    surface('dado','555f51',.61,'83917e',2.7)
    surface('oak','321b15',.34,'814424',3.4,(1.5,7,25))
    surface('oak_post','281913',.32,'815035',3.5,(19,19,1.2))
    surface('veneer','4f2b20',.39,'a65d36',3.3,(18,16,1.3))
    surface('stone','968978',.49,'dfd6c1',6)
    surface('joint','625d54',.75)
    surface('cream','bfad93',.28,'e0d3bf',12)
    surface('ivory','cebea5',.31,'efdecc',8)
    surface('jade','222e2e',.26,'566660',7)
    surface('rust','76463a',.33,'ad7557',15)
    surface('bronze','865020',.26,'edbc64',8,metal=.73)
    surface('iron','2c2520',.33,metal=.58)
    surface('opal','ffe2ad',.28,glow=5)
    surface('skylight','d9edff',.56,glow=2.6)
    surface('leaf','153523',.55,'627738',3.)
    surface('clay','4d2d22',.56,'a9573c',8.)
    glass = bpy.data.materials.new('gulou_mat_north_window_01')
    glass.use_nodes = True
    bs = glass.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (.62,.77,.73,1.)
    bs.inputs['Alpha'].default_value = .115
    bs.inputs['Roughness'].default_value = .14
    glass.surface_render_method = 'DITHERED'
    palette['glass'] = glass
    return palette


class Assembly:
    """Group solids by joinery and finish for local editing."""
    def __init__(self, parent, group):
        self.data = {}
        self.group = group
        self.parent = parent

    def add(self, mat, vertices, polygons):
        vs, fs = self.data.setdefault(mat,([],[]))
        base = len(vs)
        vs.extend(vertices)
        fs.extend(tuple(base+k for k in poly) for poly in polygons)

    def box(self,mat,x,y,z,w,d,h,angle=0):
        assert min(w,d,h)>0
        c,s = cos(angle),sin(angle)
        self.add(mat,[(x+(u*w*c-v*d*s)*.5,y+(u*w*s+v*d*c)*.5,z+k*h*.5)
                      for k in (-1,1) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))],CUBE)

    def section(self,mat,a,b,profile,n=12):
        a,b = Vector(a),Vector(b)
        axis = (b-a).normalized()
        ref = Vector((0,0,1)) if abs(axis.z)<.999 else Vector((1,0,0))
        side = axis.cross(ref).normalized()
        up = axis.cross(side)
        vertices = [a.lerp(b,t)+r*(cos(tau*i/n)*side+sin(tau*i/n)*up)
                    for t,r in profile for i in range(n)]
        faces = [(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i)
                 for k in range(len(profile)-1) for i in range(n)]
        faces.extend([tuple(reversed(range(n))),tuple(range(len(vertices)-n,len(vertices)))])
        self.add(mat,vertices,faces)

    def rod(self,mat,a,b,r,n=12):
        self.section(mat,a,b,[(0,r),(1,r)],n)

    def finish(self, palette):
        for key,(vertices,faces) in self.data.items():
            name = 'gulou_bld_north_lobby_'+self.group+'_'+key
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(vertices,[],faces)
            mesh.materials.append(palette[key])
            mesh.update()
            obj = bpy.data.objects.new(name,mesh)
            self.parent.users_collection[0].objects.link(obj)
            obj.parent = self.parent
            if key in ('leaf','glass','skylight'):
                continue
            if key=='opal':
                for p in mesh.polygons:
                    p.use_smooth = len(p.vertices)==4
                continue
            bevel = obj.modifiers.new('Milled arris','BEVEL')
            bevel.width = .0014 if key in ('cream','ivory','jade','rust') else .004
            bevel.segments = 2
            bevel.harden_normals = True
            bevel.angle_limit = .7


def lamp(name,p,energy,radius,kind='POINT',axis=None):
    data = bpy.data.lights.new(name,kind)
    data.energy = energy
    light = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(light)
    light.location = p
    if kind=='POINT':
        data.shadow_soft_size = radius
        data.color = (1.,.665,.383)
    else:
        data.size = radius
        data.color = (.86,.91,1.)
        light.rotation_euler = Vector(axis).to_track_quat('-Z','Y').to_euler()


def pendant(g,x,y,z,drop):
    bottom = z-drop
    for off,r,h,mat in [(0,.248,.047,'ceiling'),(.036,.164,.046,'ceiling'),
                        (.072,.099,.055,'bronze'),(drop-.18,.138,.06,'bronze'),
                        (drop-.12,.186,.055,'iron'),(drop+.04,.175,.024,'bronze')]:
        g.rod(mat,(x,y,z-off),(x,y,z-off-h),r,24)
    g.rod('iron',(x,y,z-.095),(x,y,bottom+.17),.018)
    g.section('opal',(x,y,bottom+.134),(x,y,bottom-.22),
              [(0,.129),(.09,.179),(.20,.193),(.33,.191),(.67,.151),(.86,.091),(1,.046)],24)
    g.rod('bronze',(x,y,bottom-.24),(x,y,bottom-.191),.049,16)
    lamp('Pendant', (x,y,bottom-.285),76,.22)


def chandelier(g,x,z):
    y = -11.02
    g.rod('bronze',(x,y-.16,z),(x,y+.067,z),.037)
    g.rod('iron',(x,y-.155,z),(x,y-.098,z),.158,24)
    g.rod('bronze',(x,y-.105,z),(x,y-.078,z),.114,24)
    g.section('opal',(x,y+.074,z),(x,y+.074,z+.39),
              [(0,.05),(.18,.084),(.76,.105),(.94,.073),(1,.037)],16)
    lamp('Bracket',(x,y+.215,z+.19),29,.13)


def pavement(g,z):
    # The spare edge courses abut the stair walls.
    g.box('joint',0,-6.81,z-.039,8.7,8.79,.068)
    for ix in range(-10,10):
        for iy in range(20):
            x,y = (ix+.5)*.435,HS+(iy+.5)*.44
            edge = min(ix+10,9-ix,iy,19-iy)
            mat = ('jade' if edge==1 else 'ivory' if (ix+iy)%3 else 'cream')
            if abs(x)>2.74 and iy>5:
                mat = 'cream'
            g.box(mat,x,y,z-.014,.432,.437,.028)
            if edge>1 and (ix+iy)%2==0:
                g.box('jade',x,y,z+.0002,.113,.113,.0011,pi/4)
            if edge==1:
                g.box('rust',x,y,z+.0003,.182,.182,.0012,pi/4)
                g.box('ivory',x,y,z+.001,.078,.078,.002,pi/4)
    for side in (-1,1):
        for pos,thick,key in [(3.54,.043,'jade'),(3.583,.033,'rust'),(3.635,.028,'jade')]:
            g.box(key,side*pos,-6.8,z+.001,thick,7.35,.0025)
    g.box('joint',0,-.39,z-.079,2*XEND,4.02,.148)
    for i in range(-32,32):
        for j in range(-4,5):
            g.box('jade' if abs(j)==3 else 'ivory' if (i+j)%2 else 'cream',
                  (i+.5)*.4375,-.42+j*.44,z-.009,.434,.437,.018)


def opening(g,x,y,z,main):
    # Facing south from the inside of the entrance, or north from the corridor.
    s = 1 if main else -1
    a = 1.01
    height = 2.18 if main else 2.31
    total = 3.125 if main else 2.96
    for d in (-1,1):
        g.box('oak_post',x+d*a,y,z+height/2,.128,.18,height)
        cx = x+d*.494
        g.box('oak_post',cx,y-.056*s,z+height/2,.971,.082,height-.018)
        for k,h in ((.42,.44),(1.43,1.16)):
            g.box('veneer',cx,y+.004*s,z+k,.72,.051,h)
            for e in (-1,1):
                for off,r in ((.373,.039),(.401,.018)):
                    g.box('oak_post',cx+e*off,y+.02*s,z+k,r,.058,h+.062)
                    g.box('oak',cx,y+.019*s,z+k+e*(h*.5+off-.36),2*off,.058,r)
        g.box('bronze',cx,y+.024*s,z+.093,.868,.016,.119)
        px = x+d*.109
        g.box('bronze',px,y+.03*s,z+1.05,.107,.048,.426)
        g.rod('bronze',(px,y+.111*s,z+.894),(px,y+.111*s,z+1.206),.021)
        for k in (.912,1.177):
            g.rod('bronze',(px,y+.032*s,z+k),(px,y+.111*s,z+k),.017)
    g.box('oak',x,y,z+height,2.112,.184,.117)
    if main:
        g.box('glass',x,y-.06,z+(total+height)/2,2.022,.018,total-height)
        for r in (.484,.965):
            pts = [(x+r*sin(k*pi/36),y+.018,z+height+.945*r*cos(k*pi/36)) for k in range(-18,19)]
            for p,q in zip(pts,pts[1:]):
                g.rod('oak',p,q,.032,8)
        for i in range(-3,4):
            g.rod('oak',(x,y+.018,z+height),(x+.964*sin(i*pi/8),y+.018,z+height+.914*cos(i*pi/8)),.02,8)
        g.rod('bronze',(x,y-.069,z+height),(x,y+.092,z+height),.123,24)
        for d in (-1,1):
            arc = [(x+d*.993*sin(i*pi/36),z+height+.933*cos(i*pi/36)) for i in range(19)]
            for (a0,b0),(a1,b1) in zip(arc,arc[1:]):
                g.box('oak_post',(a0+a1)/2,y-.024,z+total-(z+total-b1)/2,
                      abs(a0-a1)+.002,.088,z+total-b1+.013)
    else:
        g.box('skylight',x,y,z+(height+total)/2,1.997,.03,total-height)
        for i in range(-3,4):
            g.box('oak_post',x+.33*i,y-.034,z+(height+total)/2,.048,.084,total-height)
    for k,t,w in [(total,.095,.164),(total+.079,.076,.199),(total+.131,.029,.221)]:
        g.box('oak',x,y,z+k,2.144,w,t)


def glazing(g,x,y,bottom,width,high,divisions):
    g.box('glass',x,y,bottom+high/2,width,.024,high)
    for i in range(divisions+1):
        if x>-.1 and bottom>F2 and i==0:
            continue  # adjacent upper sashes share the corner post
        border = i in (0,divisions)
        g.box('oak_post',x+width*(i/divisions-.5),y+.031,bottom+high/2,
              .119 if border else .035,.133 if border else .061,high)
    for j in range(7):
        g.box('oak',x,y+.031,bottom+high*j/6,width,.123 if j%3==0 else .062,.096 if j%3==0 else .039)


def front(g):
    y = HS-.25
    for z,top,low,high,clearance in [(F1,F2,F1,4.19,2.73),(F2,TOP,6.66,9.144,2.745)]:
        half = W-clearance
        for s in (-1,1):
            g.box('lime',s*(clearance+half*.5),y,(z+top)/2,half,.50,top-z)
        if low>z:
            g.box('lime',0,y,(low+z)/2,2*clearance,.49,low-z)
        g.box('lime',0,y,(high+top)/2,2*clearance,.49,top-high)
        if z==F1:
            opening(g,0,y+.134,F1,True)
            for s in (-1,1):
                glazing(g,s*1.87,y+.13,F1,1.674,3.125,3)
                chandelier(g,s*3.51,F1+1.93)
                g.box('dado',s*3.556,HS+.01,F1+.529,1.608,.031,1.05)
        else:
            for i in (-1,0,1):
                glazing(g,i*1.83,y+.13,6.66,1.83,2.484,3)
            g.box('stone',0,HS,6.627,5.78,.35,.10)
            g.box('dado',0,HS+.017,F2+.512,2*W,.046,1.024)
            for k,w,m in [(.095,.19,'jade'),(1.014,.074,'oak'),(1.081,.038,'stone')]:
                g.box(m,0,HS+.057,F2+k,2*W,.067,w)
            for sign in (-1,1):
                chandelier(g,3.548*sign,F2+2.437)
    # Luminous exterior environment behind the transparent glazing, still admitting sun.
    lamp('Morning through the fanlight',(0,HS+.046,3.19),268,4.87,'AREA',(0,1,-.36))
    lamp('Landing light',(0,HS+.046,7.571),780,4.73,'AREA',(0,1,-.54))


def newel(g,x,y,z):
    g.box('oak_post',x,y,z+.495,.146,.146,1.03)
    for h,w,t,m in [(.072,.194,.162,'oak_post'),(.164,.215,.055,'oak'),
                     (.218,.167,.062,'bronze'),(.932,.181,.061,'oak'),
                     (.981,.172,.043,'bronze'),(1.023,.221,.063,'oak')]:
        g.box(m,x,y,z+h,w,w,t)
    g.section('oak_post',(x,y,z+1.044),(x,y,z+1.201),
              [(0,.064),(.15,.069),(.33,.053),(.61,.073),(.88,.043),(1,.019)],16)


def rail(g,p,q,count):
    a,b = Vector(p),Vector(q)
    g.rod('oak',a+Vector((0,0,.931)),b+Vector((0,0,.931)),.052)
    g.rod('bronze',a+Vector((0,0,.879)),b+Vector((0,0,.879)),.014)
    g.rod('oak',a+Vector((0,0,.055)),b+Vector((0,0,.055)),.055,8)
    for k in range(1,count):
        u = a.lerp(b,k/count)
        g.section('oak_post',u+Vector((0,0,.04)),u+Vector((0,0,.90)),
                  [(0,.026),(.11,.028),(.134,.042),(.17,.042),(.21,.028),
                   (.28,.036),(.48,.017),(.61,.028),(.65,.034),(.76,.018),
                   (.836,.025),(.853,.035),(.881,.035),(.92,.024),(1,.024)],10)


def stair(g,d):
    # Four risers from the centre to the corner landing, then sixteen southwards.
    inner = 2.614
    half = (W-inner)*.5
    centre = d*(inner+half)
    low = -2.54
    turn = -4.188
    stair_width = low-turn
    step = .286
    x0 = inner-4*step
    z1 = F1+4*RISE
    far = turn-step*16
    cap = .051
    for i in range(4):
        u = d*(x0+(i+.5)*step)
        h = (i+1)*RISE
        g.box('oak_post',u,(low+turn)/2,F1+(h-cap)/2,step,stair_width,h-cap)
        g.box('oak',u-d*.012,(low+turn)/2,F1+h-cap/2,step+.024,stair_width+.018,cap)
        g.box('bronze',u-d*(step/2-.02),(low+turn)/2,F1+h, .018,stair_width,.003)
    g.box('oak_post',centre,(low+turn)/2,F1+.332,2*half,stair_width,.664)
    g.box('oak',centre,(low+turn)/2,z1-.018,2*half,stair_width,.036)
    for i in range(16):
        y = turn-step*(i+.5)
        h = (i+5)*RISE
        g.box('oak_post',centre,y,F1+(h-cap)/2,2*half,step,h-cap)
        g.box('oak',centre-d*.014,y+.012,F1+h-cap/2,2*half+.028,step+.024,cap)
        g.box('bronze',centre,y+.122,F1+h,2*half,.018,.003)
        # Recessed fields under each flight.
        if i>1:
            g.box('veneer',d*(inner-.013),y,F1+.098+(h-.546)*.5,.035,step-.065,h-.546)
            g.box('oak',d*(inner-.04),y,F1+.149,.052,step,.046)
    p = (d*(x0+.045),turn+.066,F1+RISE)
    q = (d*(inner+.065),turn+.066,z1)
    r = (d*(inner+.065),far-.013,F2)
    for x,y,z in (p,q,r):
        newel(g,x,y,z)
    rail(g,p,q,9)
    rail(g,q,r,32)
    g.rod('oak',(d*(W-.107),turn,z1+.96),(d*(W-.107),far,F2+.96),.048)
    for k in range(5):
        v = k/4
        y,z = turn+v*(far-turn),z1+.925+v*(F2-z1)
        g.rod('bronze',(d*(W-.134),y,z),(d*W,y,z),.024)
    # Balustrade at the rear edge of the second-floor stair opening.
    head = (d*(inner+.065),low,F2)
    rail(g,r,head,38)
    newel(g,*head)
    rail(g,head,(d*(W-.038),low,F2),11)
    for k in range(2):
        newel(g,d*(inner+.065),far+(low-far)*(k+1)/3,F2)


def corridor(g):
    for k,(z,roof) in enumerate(((F1,F2-.212),(F2,TOP))):
        h = roof-z
        # Long walls meet the side returns. A pair of doors opposite the lobby.
        for sign,edge in [(1,1.53),(-1,-2.37)]:
            left = 1.047 if not k and sign>0 else (2.22 if sign<0 else 0.)
            if left:
                head = 2.959 if sign>0 else 2.764
                g.box('lime',0,edge,z+(head+h)*.5,2*left,.204,h-head)
                if sign>0:
                    opening(g,0,edge,z,False)
                else:
                    g.box('oak',0,edge,z+head,2*left+.342,.336,.135)
                    for v in (-1,1):
                        g.box('oak_post',v*left,edge,z+head*.5,.181,.293,head)
            for s in (-1,1):
                length = XEND-left
                cx = (left+XEND)*s*.5
                g.box('lime',cx,edge,z+h/2,length,.209,h)
                g.box('dado',cx,edge-sign*.114,z+.566,length,.034,1.132)
                for t,d,m,w in [(1.145,.145,'oak',.054),(1.08,.139,'stone',.043),
                                (.099,.144,'jade',.188),(.199,.133,'stone',.023)]:
                    g.box(m,cx,edge-sign*d,z+t,length,.041,w)
                for x in (5.91,9.345,12.625):
                    opening(g,x*s,edge-.181*sign,z,False)
        for d in (-1,1):
            g.box('skylight',d*XEND,-.42,z+1.81,.042,3.73,2.88)
            for j in range(-4,5):
                g.box('oak_post',d*(XEND-.047),-.42+j*.452,z+1.823,.07,.043,2.88)
            for j in range(7):
                g.box('oak',d*(XEND-.043),-.42,z+.39+j*.48,.067,3.68,.044)
            for base,end in [(z,z+.37),(z+3.25,roof)]:
                if end>base:
                    g.box('lime',d*XEND,-.42,(base+end)/2,.23,3.92,end-base)
            lamp('Corridor daylight',(d*(XEND-.129),-.42,z+1.985),168,2.54,'AREA',(-d,0,-.12))
        g.box('ceiling',0,-.42,roof+.095,2*XEND,4.14,.19)
        if k:
            g.box('stone',0,-.42,z-.04,2*XEND,4.14,.08)
        for x in (-11.42,-7.86,-4.33,0,4.33,7.86,11.42):
            g.box('lime',x,-.42,roof-.102,.233,3.74,.208)
            for sign in (-1,1):
                g.box('stone',x,-.42+1.715*sign,roof-.233,.27,.34,.121)
        for x in (-9.7,-6.4,-2.531,2.531,6.4,9.7):
            pendant(g,x,-.42,roof,.428)


def shell(g):
    for s in (-1,1):
        g.box('lime',s*(W+.18),-6.82,(TOP+F1)/2,.36,8.795,TOP-F1)
        g.box('dado',s*(W-.018),-6.82,F1+.552,.042,8.794,1.104)
        g.box('dado',s*(W-.018),-6.82,F2+.498,.042,8.794,.996)
        for z,size,mat in [(F1+.097,.183,'jade'),(F1+1.134,.074,'oak'),
                           (F2+.087,.165,'oak'),(F2+.987,.061,'oak')]:
            g.box(mat,s*(W-.034),-6.82,z,.076,8.789,size)
        g.box('lime',s*3.287,-2.415,(TOP+F1)/2,2.14,.241,TOP-F1)
        # Framed square piers on entering and leaving the stair hall.
        for y in (-8.944,-4.397):
            x = 2.39*s
            g.box('dado',x,y,F1+.622,.352,.352,1.244)
            g.box('lime',x,y,F1+2.216,.318,.318,2.094)
            for z,span,t,m in [(F1+.076,.482,.152,'jade'),(F1+.18,.414,.089,'stone'),
                               (F1+1.154,.397,.085,'oak'),(F1+1.241,.37,.062,'stone'),
                               (F2-.50,.389,.118,'stone'),(F2-.405,.438,.091,'lime'),
                               (F2-.343,.49,.055,'ceiling')]:
                g.box(m,x,y,z,span,span,t)
    for y in (-8.944,-4.397):
        g.box('lime',0,y,F2-.253,5.228,.298,.18)
        g.box('ceiling',0,y,F2-.334,5.181,.333,.052)
    # The centre of the upper landing is level with the second corridor.
    for w,y0,y1 in [(8.7,HS,-8.764),(5.228,-8.764,-2.42)]:
        g.box('ceiling',0,(y0+y1)/2,F2-.142,w,y1-y0,.14)
        g.box('stone',0,(y0+y1)/2,F2-.036,w,y1-y0,.072)
    g.box('ceiling',0,-6.81,TOP+.094,8.7,8.79,.188)
    for s in (-1,1):
        for x,w,m in [(1.93,.085,'jade'),(2.017,.048,'rust')]:
            g.box(m,s*x,-6.783,F2+.001,w,7.795,.003)
        for x in [1.722,1.937,2.152]:
            g.box('bronze',s*x,-10.694,F2+.001,.076,.076,.003,pi/4)
    for y in (-10.162,-7.77,-5.33,-2.772):
        g.box('lime',0,y,TOP-.124,8.7,.21,.249)
    for d in (-1,1):
        g.box('lime',d*2.533,-6.809,F2-.258,.162,8.754,.22)
    pendant(g,0,-6.653,F2-.212,.50)
    # Narrow raised trim around the central ceiling field.
    for s in (-1,1):
        for off,w,h in ((0,.077,.044),(.081,.03,.038)):
            g.box('ceiling',s*(2.115-off),-6.68,F2-.231,w,3.826-2*off,h)
            g.box('ceiling',0,-6.68+s*(1.913-off),F2-.231,4.23-2*off,w,h)
        lamp('Stair light',(s*3.48,-4.07,5.686),55,.37)
        g.box('bronze',s*2.219,-2.217,F1+.153,.202,.042,.263)
    pendant(g,0,-6.41,TOP,1.49)


def plants(g):
    """Asymmetric potted broadleafs, hypotheses for lobby set dressing."""
    rng = Random(1919)
    for sign in (-1,1):
        x,y = sign*2.568,-10.312
        g.section('clay',(x,y,F1),(x,y,F1+.54),
                  [(0,.19),(.04,.191),(.06,.17),(.13,.17),(.77,.26),
                   (.81,.292),(.92,.291),(.98,.277),(1,.264)],28)
        g.rod('jade',(x,y,F1+.54),(x,y,F1+.55),.253,28)
        for k in range(43):
            theta = k*2.398+rng.uniform(-.28,.28)
            u,v = Vector((cos(theta),sin(theta),0)),Vector((-sin(theta),cos(theta),0))
            height = rng.uniform(.69,1.65)
            spread = max(.14,.72-.48*(height-.7))*rng.uniform(.61,1.11)
            breadth = rng.uniform(.048,.102)
            root = Vector((x,y,F1+.526))+rng.uniform(.022,.184)*u
            def point(t):
                return root+u*(spread*t**1.54)+Vector((0,0,height*(t+.23*t*t-.55*t**4)))
            g.rod('leaf',root,point(.33),.006,6)
            blade = []
            for j in range(11):
                t = .33+.067*j
                r = .002+breadth*sin(pi*j/10)**.66
                p = point(t)
                blade.extend((p-r*v,p+.18*r*u,p+r*v))
            g.add('leaf',blade,[(i,i+1,i+4,i+3) for j in range(10) for i in (3*j,3*j+1)])


def build():
    palette = finishes()
    root = bpy.data.objects.new('gulou_bld_north_lobby_01',None)
    bpy.context.collection.objects.link(root)
    root['floor_levels_m'] = [F1,F2]
    root['rise_m'] = RISE
    root['status'] = 'Plan-based study, finishes inferred'
    for name,fn in [('hall',shell),('entry',front),('plants',plants),('corridor',corridor),
                    ('floor',lambda g:pavement(g,F1)),('west',lambda g:stair(g,-1)),
                    ('east',lambda g:stair(g,1))]:
        g = Assembly(root,name)
        fn(g)
        g.finish(palette)
    return {
        'lobby': ((0,1.035,2.385),(0,-9.93,2.452),21.4),
        'stairs': ((-.754,-2.621,2.501),(2.913,-5.961,2.978),21.4),
        'gallery': ((-1.218,-1.88,6.175),(.571,-10.03,6.324),22.7),
    }

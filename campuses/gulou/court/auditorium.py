"""Gulou Day Chapel auditorium. Local metres, audience faces west (-X).

Plan and section datum from NJU Archives, article 10691. The 2021 photograph
guides the stage palette, lighting bars and upholstery. Rake, seating,
woodwork, acoustic finish and lighting are design approximations.
"""
from math import cos, sin, pi, tau

import bpy
from mathutils import Vector

PREFIX = 'gulou_hall_'
SURFACES = {
    # sRGB swatch, roughness, metallic
    'chair': ('526476', .82, 0), 'piping': ('758898', .65, 0),
    'shell': ('293948', .52, 0), 'steel': ('27252a', .38, .42),
    'walnut': ('482920', .36, 0), 'edge': ('81492c', .32, 0),
    'oak': ('a56843', .43, 0), 'bronze': ('c2894b', .31, .74),
    'blackout': ('1d171b', .90, 0), 'velvet': ('7b121d', .84, 0),
    'valance': ('961f25', .77, 0), 'gold': ('c08a40', .79, 0),
    'plaster': ('e6decd', .86, 0), 'carpet': ('643036', .91, 0),
    'console': ('232026', .44, 0), 'lamp': ('fff1d8', .31, 0)
}


def finishes():
    result = {}
    for key, (rgb, rough, metal) in SURFACES.items():
        mat = bpy.data.materials.new('gulou_mat_hall_'+key+'_01')
        mat.use_nodes = True
        mat.diffuse_color = tuple((c/255)**2.2 for c in bytes.fromhex(rgb))+(1.,)
        shader = mat.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = mat.diffuse_color
        shader.inputs['Roughness'].default_value = rough
        shader.inputs['Metallic'].default_value = metal
        if key in ('velvet', 'gold', 'valance', 'chair'):
            shader.inputs['Sheen Weight'].default_value = .19
        if key == 'lamp':
            shader.inputs['Emission Color'].default_value = (1., .83, .63, 1.)
            shader.inputs['Emission Strength'].default_value = 6
        result[key] = mat
    return result


class Batch:
    """Join by element. Repeated chairs share a single mesh."""
    def __init__(self, palette):
        self.palette = palette
        self.verts, self.faces, self.indices, self.smooth, self.slots = [], [], [], [], {}

    def loft(self, mat, rings, smooth=False):
        n, offset = len(rings[0]), len(self.verts)
        for ring in rings:
            self.verts.extend(ring)
        faces = []
        for j in range(len(rings)-1):
            base = offset+j*n
            for i in range(n):
                a, b = base+i, base+(i+1)%n
                faces.append((a, b, b+n, a+n))
        k = len(self.verts)-n
        self.faces.extend(faces+[tuple(reversed(range(offset, offset+n))), tuple(range(k, k+n))])
        self.indices.extend([self.slots.setdefault(mat, len(self.slots))]*(len(faces)+2))
        self.smooth.extend([smooth]*len(faces)+[False, False])

    def box(self, mat, x, y, z, w, d, h):
        self.loft(mat, [[(x+i*w*.5, y+j*d*.5, z+k*h*.5)
                         for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for k in (-1,1)])

    def rod(self, mat, a, b, radius, sides=12):
        delta = (Vector(b)-Vector(a)).normalized()
        u = delta.orthogonal().normalized()
        v = delta.cross(u)
        rim = [(u*cos(i*tau/sides)+v*sin(i*tau/sides))*radius for i in range(sides)]
        self.loft(mat, [[tuple(Vector(p)+r) for r in rim] for p in (a,b)], True)

    def mesh(self, name):
        m = bpy.data.meshes.new(PREFIX+name)
        m.from_pydata(self.verts, [], self.faces)
        for key in self.slots:
            m.materials.append(self.palette[key])
        m.polygons.foreach_set('material_index', self.indices)
        m.polygons.foreach_set('use_smooth', self.smooth)
        m.update()
        # Local box projection, 1 m repeat. Keep all seams per face.
        uv = m.uv_layers.new(name='UV0', do_init=False)
        for face in m.polygons:
            axis = max(range(3), key=lambda i: abs(face.normal[i]))
            for loop in face.loop_indices:
                p = self.verts[m.loops[loop].vertex_index]
                uv.data[loop].uv = p[(axis+1)%3], p[(axis+2)%3]
        return m

    def finish(self, name):
        return place(name, self.mesh(name))


def place(name, mesh, location=(0,0,0), rotation=0):
    obj = bpy.data.objects.new(PREFIX+name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler.z = rotation
    return obj


def area(name, eye, aim, watts, size, rgb=(1.,.79,.57)):
    source = bpy.data.lights.new(PREFIX+name, 'AREA')
    source.energy = watts
    source.color = rgb
    source.shape = 'DISK'
    source.size = size
    obj = bpy.data.objects.new(source.name, source)
    bpy.context.collection.objects.link(obj)
    obj.location = eye
    obj.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()


def chair(palette):
    b = Batch(palette)

    def bolster(mat, origin, w, d, h, radius, slope=0, crown=0):
        # Filleted cushion with a slight rake and curved horizontal section.
        x, y, z = origin
        rings = []
        for level, inset in ((0,.013),(.012,0),(h-.012,0),(h,.013)):
            ring = []
            for j, (sx, sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for i in range(3):
                    t = pi*.5*(j+i*.5)
                    dx = sx*(w/2-radius)+(radius-inset)*cos(t)
                    dy = sy*(d/2-radius)+(radius-inset)*sin(t)
                    ring.append((x+dx+slope*level-crown*(dy/d)**2, y+dy, z+level))
            rings.append(ring)
        b.loft(mat, rings, True)

    b.box('steel',.04,0,.024,.32,.117,.048)
    b.box('steel',.04,0,.212,.085,.096,.371)
    b.box('steel',.055,0,.366,.138,.467,.088)
    bolster('chair',(-.046,0,.39),.443,.473,.102,.052)
    bolster('shell',(.173,0,.37),.085,.489,.604,.031,.144,.065)
    bolster('chair',(.135,0,.465),.113,.482,.519,.046,.144,.076)
    # Rear tablet edge and inlaid back pad.
    bolster('piping',(.220,0,.529),.047,.440,.36,.019,.144,.065)
    bolster('chair',(.226,0,.538),.047,.417,.343,.019,.144,.065)
    b.box('bronze',.294,0,.928,.012,.087,.027)
    for s in (-1,1):
        b.box('steel',.086,s*.264,.514,.085,.035,.274)
        bolster('edge',(-.042,s*.264,.635),.414,.046,.043,.019)
    return b.mesh('seat')


def seating(palette):
    mesh = chair(palette)
    rows = 20
    # Per side: central block, side aisle, inward-canted perimeter block.
    for row in range(rows):
        x = -6.78+row*.858
        for sign in (-1,1):
            for i in range(10 if row<17 else 9):
                y = sign*(1.13+i*.588)
                place('stalls', mesh, (x,y,0))
            for i in range(5):
                y = sign*(8.02+i*.624)
                place('flank', mesh, (x-.151*i,y,0), sign*.238)
    for row in range(4):
        for sign in (-1,1):
            for i in range(9):
                place('gallery_seat', mesh, (7.87+row*.891,sign*(1.05+i*.606),3.4+.25*row))


def stage(palette):
    b = Batch(palette)
    # Bowed apron, with a separate timber nosing and field panels.
    def curve(y):
        return -9.20-.94*(y/6.23)**2

    def apron(mat, z, h, off):
        for i in range(52):
            a, c = (6.23*(j/26-1) for j in (i,i+1))
            b.loft(mat, [[(x,y,z+v) for x,y in
                          ((-16.395,a),(curve(a)+off,a),(curve(c)+off,c),(-16.395,c))]
                         for v in (0,h)])
    apron('walnut', .003, .74, 0)
    apron('oak', .743, .055, .055)
    apron('edge', .682, .061, .021)
    for i in range(27):
        y = 6.23*(i/13-1)
        b.box('edge',curve(y)+.004,y,.36,.042,.036,.61)
    for sign in (-1,1):
        for i in range(5):
            h = (i+1)*.1596
            b.box('oak', -9.86, sign*(7.58-.301*i), h/2,1.15,.30,h)
        # Deep pilasters and fluting in front of the proscenium.
        b.box('walnut',-10.69,sign*6.47,3.785,.47,1.32,7.57)
        for i in range(13):
            y = sign*(5.904+i*.096)
            b.rod('edge',(-10.46,y,.31),(-10.46,y,7.054),.033)
        for h,w in ((.192,.382),(.455,.118),(6.719,.106),(7.10,.46)):
            b.box('walnut',-10.648,sign*6.47,h,.716,1.394,w)
        b.box('blackout',-13.47,sign*6.61,3.55,5.83,.29,7.085)
    b.box('walnut',-10.677,0,7.277,.71,13.67,.646)
    for i in range(4):
        b.box('edge',-10.29,0,6.91+.107*i,.084,13.59,.037)
    b.box('blackout',-13.54,0,7.40,5.68,13.90,.155)
    b.box('blackout',-16.30,0,3.702,.136,13.78,7.39)
    # Floor monitors, brass-trimmed lectern and gooseneck microphone.
    for y in (-4.,4.):
        b.box('console',-10.46,y,.973,.464,1.02,.35)
        for i in range(11):
            b.box('steel',-10.215,y,.832+.028*i,.032,.876,.012)
    y = 2.68
    b.box('walnut',-10.91,y,.847,.65,.924,.098)
    b.box('edge',-10.91,y,1.334,.474,.837,.876)
    b.box('walnut',-10.67,y,1.334,.035,.742,.79)
    for dy in (-.314,.314):
        b.box('bronze',-10.646,y+dy,1.334,.018,.012,.741)
    b.box('edge',-10.91,y,1.808,.632,.909,.101)
    for s in (-1,1):
        a, c = (-10.78,y+.25*s,1.85),(-10.804,y+.25*s,2.068)
        b.rod('steel',a,c,.011)
        b.rod('steel',c,(-10.946,y+.16*s,2.167),.012)
    b.finish('stage')

    drape = Batch(palette)
    def curtain(mat,x,y0,y1,z0,z1,count,depth,phase):
        # Each fold has a changing pitch and a loosely gathered lower hem.
        strips = []
        for i in range(12*count+1):
            f = i/(12*count)
            a = f*tau*count + phase + .24*sin(f*17+phase)
            def point(v, seam):
                t = a + .27*(1-v)*sin(a*.17+phase)
                u = depth*(sin(t)+.23*sin(2*t)+.18*cos(t*.39))
                return (x+u+seam, y0+f*(y1-y0),z0+(z1-z0)*v+.023*cos(t)*(1-v))
            strips.append([point(0,0),point(1,0),point(1,.024),point(0,.024)])
        drape.loft(mat, strips, True)
    curtain('gold',-15.79,-6.56,6.56,.836,7.15,46,.096,1.24)
    for i, s in enumerate((-1,1)):
        for j in range(3):
            lo,hi = sorted((s*(4.67+.248*j),s*6.48))
            curtain('velvet',-10.96-1.31*j,lo,hi,.831,7.05,7,.111,2*i+j)
    curtain('valance',-10.42,-5.884,5.884,6.183,7.012,47,.087,.45)
    curtain('gold',-10.41,-5.884,5.884,6.128,6.208,47,.087,.45)
    drape.finish('curtains')
    for side in (-1,1):
        area('gold_wash', (-13.14,side*2.77,6.72),(-15.83,side*2.24,2.98),490,2.72)
        area('front_light', (-7.28,side*3.25,6.93),(-11.78,side*3.9,2.63),670,2.21)


def colonnade(palette):
    b = Batch(palette)
    # The runner stops before the entry threshold and front cross-aisle.
    b.box('carpet',1.994,0,.005,18.96,1.535,.010)
    for side in (-1,1):
        for offset, width in ((.68,.016),(.717,.006)):
            b.box('gold',1.994,side*offset,.01,18.94,width,.002)
        y = 7.18*side
        for x in (-8.82,-2.90,2.90,8.82):
            b.rod('walnut',(x,y,.034),(x,y,5.85),.221,20)
            for z,r,h,m in [(.117,.285,.234,'walnut'),(.263,.258,.075,'edge'),
                            (.349,.247,.025,'bronze'),(3.408,.279,.092,'edge'),
                            (3.546,.312,.167,'walnut')]:
                b.rod(m,(x,y,z-h*.5),(x,y,z+h*.5),r,20)
        b.box('plaster',0,y,4.685,23.23,.27,2.25)
        for h,d,t,m in ((3.552,.55,.16,'walnut'),(3.726,.38,.068,'edge'),
                        (5.715,.48,.182,'walnut'),(5.86,.405,.11,'edge')):
            b.box(m,0,y,h,23.22,d,t)
        for i in range(6):
            x = -8.70+i*3.088
            b.box('walnut',x,y,4.7,.133,.41,2.012)
            for z in (4.195,4.878):
                b.box('steel',x,y-side*.395,z,.086,.49,.056)
                b.rod('console',(x,y-side*.57,z),(x-.33,y-side*.737,z-.152),.109)
                b.rod('steel',(x-.32,y-side*.73,z-.148),(x-.384,y-side*.76,z-.178),.135)
        for x in (-8.78,-2.91,2.91,8.78):
            b.box('console',x,y-side*.41,5.142,.546,.39,.875)
            b.box('steel',x,y-side*.61,5.142,.497,.035,.825)
            for z in (4.992,5.324):
                b.rod('console',(x,y-side*.62,z),(x,y-side*.66,z),.139,18)
        # The side exits in the 2021 view are non-operable elevation studies.
        y = side*9.25
        b.box('plaster',-11.57,y,.5*3.28,.084,4.946,3.28)
        for k in (-1,1):
            yc = y+k*.435
            b.box('edge',-11.49,yc,1.19,.127,.866,2.38)
            for z,h in ((.516,.765),(1.634,1.208)):
                b.box('walnut',-11.418,yc,z,.039,.715,h)
                b.box('edge',-11.395,yc,z,.019,.626,h-.084)
            b.box('walnut',-11.454,y+k*.945,1.259,.218,.144,2.518)
            b.rod('bronze',(-11.35,y+k*.092,1.08),(-11.35,y+k*.092,1.368),.019)
            for z in (1.098,1.348):
                b.rod('bronze',(-11.409,y+k*.092,z),(-11.35,y+k*.092,z),.016)
        b.box('walnut',-11.45,y,2.469,.199,1.91,.174)
        b.box('bronze',-11.478,y,2.811,.177,.631,.193)
        b.box('lamp',-11.376,y,2.807,.055,.576,.133)
        for x in (-9.,-2.9,2.9,9.):
            area('aisle',(x,y,3.212),(x,y,.127),135,2.18,(1.,.898,.73))
    b.finish('arcade')


def ceiling(palette):
    b = Batch(palette)
    b.box('plaster',0,0,7.648,24.3,14.36,.096)
    for y in (-6.94,-4.3,-1.434,1.434,4.3,6.94):
        b.box('walnut',0,y,7.477,23.3,.18,.242)
        b.box('edge',0,y,7.366,23.3,.27,.065)
    for i in range(10):
        x = -8.82+2.265*i
        b.box('walnut',x,0,7.408,.256,14.35,.383)
        b.box('edge',x,0,7.269,.335,14.31,.052)
        b.box('walnut',x,0,7.212,.38,14.32,.062)
        for y in (-6.81,6.81):
            b.box('walnut',x,y,7.117,.463,.61,.247)
        if i==9:
            continue
        for y in (-5.625,-2.862,0,2.862,5.625):
            x0 = x+1.135
            b.box('edge',x0,y,7.566,1.837,2.069,.095)
            b.box('walnut',x0,y,7.527,1.764,1.959,.072)
            b.box('plaster',x0,y,7.496,1.703,1.901,.05)
            if abs(y)<4.4:
                b.box('bronze',x0,y,7.433,.57,1.292,.088)
                b.box('lamp',x0,y,7.38,.478,1.205,.038)
                for sign in (-1,1):
                    b.box('steel',x0+sign*.213,y,7.353,.019,1.225,.016)
    b.finish('ceiling')
    for x in (-6.55,-1.22,4.04,9.25):
        for y in (-3.21,3.21):
            area('house', (x,y,7.095),(x,y,0),390,3.85,(1.,.917,.78))


def gallery(palette):
    b = Batch(palette)
    b.box('plaster',9.265,0,3.254,4.63,14.32,.238)
    for i in range(4):
        b.box('walnut',7.875+i*.891,0,3.381+i*.125,.891,14.21,.038+i*.25)
    # Raised and recessed panelling on the front of the gallery.
    b.box('walnut',6.96,0,3.787,.184,14.31,1.289)
    for i in range(17):
        y = (i-8)*.83
        b.box('edge',6.842,y,3.787,.083,.763,.817)
        b.box('walnut',6.79,y,3.787,.042,.676,.725)
    for z,m,h in ((3.161,'edge',.068),(3.255,'bronze',.024),(4.316,'edge',.11)):
        b.box(m,6.855,0,z,.124,14.262,h)
    b.box('edge',6.921,0,4.473,.332,14.386,.121)
    for y in (-5.6,-2.913,0,2.913,5.6):
        b.box('bronze',9.216,y,3.108,.665,.51,.055)
        b.box('lamp',9.216,y,3.072,.591,.45,.036)
    b.finish('gallery')
    for y in (-4.2,0,4.2):
        area('gallery', (9.1,y,3.038),(9.1,y,.35),111,1.41)


def build():
    """Insert the auditorium into the current collection and return suggested cameras."""
    palette = finishes()
    stage(palette)
    colonnade(palette)
    ceiling(palette)
    gallery(palette)
    seating(palette)
    return {
        'stalls': ((5.97,0,1.54),(-10.84,0,3.01),28),
        'balcony': ((7.40,4.37,5.27),(-3.99,-1.19,1.92),21.7),
        'lectern': ((-9.58,-4.12,2.17),(4.8,1.84,2.33),23),
    }

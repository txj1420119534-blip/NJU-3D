"""Local facade coordinates (right, projection towards viewer, height), metres."""
from math import pi, sin, cos, hypot, atan2
import bpy

SPAN, DEPTH, TOWER, CY = 64.565, 19.20, 10.485, -6.60
BAYS = (6.68, 9.06, 11.44, 13.82, 16.20, 18.58, 20.96, 23.34, 26.24, 28.24, 30.24)
WINGS = sorted(x*s for x in BAYS for s in (-1, 1))
FRAMES = {}
CUBE = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
        (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


class Face:
    def __init__(self, name, x, y, quarter):
        self.name, self.base, self.angle = name, (x, y), quarter*pi/2
        self.c, self.s = round(cos(self.angle)), round(sin(self.angle))
        self.meshes = {}

    def point(self, u, v, z):
        return self.base[0]+u*self.c+v*self.s, self.base[1]+u*self.s-v*self.c, z

    def add(self, mat, verts, faces):
        vs, fs = self.meshes.setdefault(mat, ([], []))
        n = len(vs)
        vs.extend(verts)
        fs.extend(tuple(n+i for i in f) for f in faces)

    def box(self, mat, x, y, z, w, d, h, angle=0):
        assert min(w, h, d) > 0
        c, s = cos(angle), sin(angle)
        self.add(mat, [(x+a*w*c/2-b*h*s/2, -y+j*d/2, z+b*h*c/2+a*w*s/2)
                       for b in (-1, 1) for a, j in ((-1,-1),(1,-1),(1,1),(-1,1))], CUBE)

    def lathe(self, mat, x, y, z, profile, n=10):
        pts = [(x+r*cos(i*2*pi/n), -y+r*sin(i*2*pi/n), z+h)
               for h, r in profile for i in range(n)]
        fs = [(j*n+i, j*n+(i+1)%n, (j+1)*n+(i+1)%n, (j+1)*n+i)
              for j in range(len(profile)-1) for i in range(n)]
        self.add(mat, pts, fs + [tuple(reversed(range(n))), tuple(range(len(pts)-n,len(pts)))])

    def flush(self):
        for mat, (vs, fs) in self.meshes.items():
            mesh = bpy.data.meshes.new(self.name+'_'+mat)
            mesh.from_pydata(vs, [], fs)
            mesh.materials.append(bpy.data.materials[mat])
            mesh.update()
            self.place(self.name+'_'+mat, mesh, 0, 0, 0)

    def place(self, name, mesh, x, y, z):
        o = bpy.data.objects.new(name, mesh)
        o.location = self.point(x,y,z)
        o.rotation_euler.z = self.angle
        bpy.context.collection.objects.link(o)
        return o

    def opening(self, x, low, high, w=1.24, columns=3, rows=6, trim=True):
        """A recessed shared double-hung sash. Rough opening is removed separately."""
        h = round(high-low, 4)
        key = w, h, columns, rows, trim
        if key not in FRAMES:
            f = Face('sash',0,0,0)
            for sign in (-1,1):
                f.box('wood', sign*(w-.088)/2, -.092, h/2, .088,.144,h)
                f.box('wood', 0, -.090, h/2+sign*(h-.09)/2, w-.176,.14,.09)
            # Recessed dark glazing with two interlocking stepped timber sashes.
            for panel in range(2):
                y = -.116+.042*panel
                z = h/4 + panel*h/2
                f.box('glass',0,y-.033,z,w-.16,.025,h/2-.04)
                for sign in (-1,1):
                    f.box('wood',sign*(w-.219)/2,y,z,.046,.049,h/2-.08)
                    f.box('wood',0,y,z+sign*(h/4-.07),w-.175,.064,.058)
                for i in range(1,columns):
                    f.box('wood',(w-.2)*(i/columns-.5),y,z,.024,.042,h/2-.14)
                for j in range(1,rows//2):
                    f.box('wood',0,y,z+(h/2-.12)*(2*j/rows-.5),w-.22,.038,.025)
            f.box('wood',0,-.038,h/2,w-.16,.083,.104)
            if trim:
                f.box('sill',0,.025,-.064,w+.22,.37,.128)
                f.box('stone',0,.010,-.154,w+.12,.25,.052)
                f.box('stone',0,.034,h+.104,w+.29,.265,.208)
                f.box('sill',0,.071,h+.219,w+.37,.245,.041)
                f.box('sill',0,.089,h+.094,.212,.184,.229)
            mesh = bpy.data.meshes.new('sash_%02d' % len(FRAMES))
            vs, fs, indices = [], [], []
            for i, (mat, (v,fcs)) in enumerate(f.meshes.items()):
                mesh.materials.append(bpy.data.materials[mat])
                fs.extend(tuple(p+len(vs) for p in face) for face in fcs)
                indices.extend([i]*len(fcs))
                vs.extend(v)
            mesh.from_pydata(vs, [], fs)
            mesh.polygons.foreach_set('material_index', indices)
            mesh.update()
            FRAMES[key] = mesh
        self.place(self.name+'_sash', FRAMES[key], x, 0, low)

    def wall(self, half, bottom, top, holes, thickness=.50):
        """Masonry between rectangular rough openings, including jamb and soffit returns."""
        levels = sorted({bottom,top} | {z for _,_,a,b in holes for z in (a,b)})
        assert levels[0] == bottom and levels[-1] == top
        for lo, hi in zip(levels,levels[1:]):
            gaps = sorted((x-w/2,x+w/2) for x,w,a,b in holes if a<hi and b>lo)
            left = -half
            for right, following in gaps+[(half,half)]:
                assert right >= left-1e-6
                if right-left > 1e-6:
                    self.box('brick',(left+right)/2,-thickness/2,(lo+hi)/2,
                             right-left,thickness,hi-lo)
                left = following

    def cornice(self, half, height):
        for off, depth, thick, mat in [
            (-.68,.095,.105,'stone'),(-.44,.16,.33,'stone'),(-.27,.255,.084,'sill'),
            (-.19,.31,.09,'plinth'),(-.07,.395,.15,'sill'),(.06,.46,.12,'stone')]:
            self.box(mat,0,depth/2-.05,height+off,2*(half+depth),depth+.10,thick)
        count = round(2*half/.365)
        for i in range(count):
            self.box('stone',2*half*((i+.5)/count-.5),.192,height-.455,.166,.166,.232)


def entrance(f, main):
    width, h = (5.46, 4.19) if main else (2.12, 3.45)
    step = 1.05
    # Door stile, timber panels, sidelights, and brass handles.
    for s in (-1,1):
        x = s*.502
        f.box('wood',x, -.19,(step+h)/2,.998,.124,h-step)
        for z,t in ((1.66,.90),(2.71,.99)):
            f.box('panel',x,-.116,z,.73,.052,t)
            for a in (-1,1):
                f.box('wood',x+a*.36,-.081,z,.043,.058,t)
                f.box('wood',x,-.081,z+a*t/2,.76,.058,.05)
        f.box('brass',s*.104,-.05,2.23,.065,.105,.41)
        f.box('wood',s*1.033,-.092,(h+step)/2,.095,.182,h-step)
        if main:
            f.opening(s*1.856,step,h,1.56,3,6,False)
            for col in (1.234,2.483):
                for z,w,d,t in [(1.31,.53,.54,.52),(1.63,.46,.45,.14),(2.71,.326,.37,2.1),
                                (3.84,.431,.506,.17),(4.051,.509,.54,.25)]:
                    f.box('stone',s*col,.227,z,w,d,t)
    if main:
        f.box('glass',0,-.097,3.69,1.996,.04,.78)
        for k in range(-3,4):
            f.box('wood',k*.29,-.047,3.69,.041,.069,.83)
        f.box('wood',0,-.078,3.26,2.04,.146,.14)
    f.box('wood',0,-.048,h-.052,width,.19,.117)
    for z,extra,d,t in [(h+.079,.21,.65,.16),(h+.24,.30,.82,.174),(h+.383,.43,.98,.112)]:
        f.box('sill',0,d/2-.13,z,width+extra,d,t)
    sw = 6.32 if main else 3.65
    run = 2.955 if main else 2.26
    landing = run-7*.265
    f.box('plinth',0,landing/2,step/2,sw,landing,step)
    for j in range(7):
        z = (j+1)*step/7
        y = run-(j+.5)*.265
        f.box('plinth',0,y,z/2,sw,.265,z)
        f.box('stone',0,y+.012,z-.021,sw+.008,.289,.044)
        for s in (-1,1):
            f.box('stone',s*(sw/2-.117),y,z+.109,.238,.266,.223)


def hall():
    # A recessed footing closes the contact with the slightly lower render turf.
    base = Face('footing',0,0,0)
    base.box('plinth',0,0,.013,SPAN-.024,DEPTH-.024,.078)
    base.box('plinth',0,-CY,.013,TOWER-.024,TOWER-.024,.078)
    base.flush()
    for face, sign in ((0, -1),(2, 1)):
        f = Face(('south' if not face else 'north'),0,sign*DEPTH/2,face)
        bays = WINGS if not face else sorted(WINGS+[-4.72,-2.36,0,2.36,4.72])
        holes = [(x,1.24,a,b) for x in bays for a,b in [(1.78,4.45),(6.15,8.92)]]
        if not face:
            holes.append((0,TOWER,0,10.45))
        f.wall(SPAN/2,0,10.45,holes)
        for x in bays:
            f.opening(x,1.78,4.45)
            f.opening(x,6.15,8.92)
        inside = TOWER/2 if not face else 0
        for sign in (-1,1):
            for z,d,h,mat in [(.28,.186,.56,'plinth'),(.80,.14,.49,'stone'),(1.09,.22,.106,'sill'),
                              (1.195,.156,.105,'stone'),(4.579,.108,.13,'stone'),(5.954,.162,.138,'stone')]:
                f.box(mat,sign*(SPAN/2+inside)/2,d/2-.028,z,SPAN/2-inside,d+.056,h)
        f.cornice(SPAN/2,10.45)
        if not face:
            cornerstone(f)
        f.flush()
    for quarter, s in ((1,1),(3,-1)):
        f = Face('east' if s==1 else 'west',s*SPAN/2,0,quarter)
        f.wall(DEPTH/2-.5,0,10.45,[(0,2.12,1.05,3.45),(0,1.94,4.73,9.03)])
        entrance(f,False)
        for a in (-1,1):
            f.opening(a*.485,4.73,9.03,.97,2,10,False)
            f.box('stone',a*1.064,.082,6.88,.188,.29,4.38)
            f.box('stone',a*1.239,.109,2.84,.421,.28,3.54)
            for z,d,h in [(.29,.21,.58),(1.03,.15,.15),(1.69,.057,.133),(8.08,.078,.137),(9.04,.075,.1)]:
                f.box('stone',a*(DEPTH/2+1.455)/2,d/2-.012,z,DEPTH/2-1.455,d+.024,h)
        for z in (4.571,9.167):
            f.box('sill',0,.16,z,3.26,.47,.203)
        f.cornice(DEPTH/2,10.45)
        f.flush()


def cornerstone(f):
    """Southwest date stone. Hand-drawn strokes independent of installed fonts."""
    x0,z0 = -SPAN/2+.606, .809
    f.box('sill', x0,.173,z0,1.195,.088,.432)
    for i in range(16):
        f.box('stone', x0+.1+i*.03,.219,z0,.017,.017,.269)
    for s in (-1,1):
        f.box('stone', x0-.241,.223,z0+s*.142,.611,.023,.014)
        f.box('stone', x0-.241+s*.303,.224,z0,.014,.023,.298)
    for i, digit in enumerate('1919'):
        x=x0-.451+i*.141
        if digit=='1':
            parts = [[(-.044,.062),(.006,.098),(.006,-.098)],[(-.037,-.098),(.043,-.098)]]
        else:
            parts = [[(.048*cos(t*pi/10),.046+.054*sin(t*pi/10)) for t in range(21)],
                     [(.048,.045),(.044,-.046),(.019,-.089),(-.016,-.1),(-.042,-.077)]]
        for line in parts:
            for (a,b),(c,d) in zip(line,line[1:]):
                f.box('slate',x+(a+c)/2,.218,z0+(b+d)/2,hypot(c-a,d-b)+.003,.01,.014,atan2(d-b,c-a))


def balcony(f, base, ornate=True):
    for off,w,d,h in [(-.25,5.52,.57,.17),(-.116,5.823,.79,.11),(-.018,5.943,.854,.092),
                      (.157,5.662,.15,.172),(.793,5.763,.152,.137),(.914,5.832,.214,.109)]:
        f.box('sill' if off<0 or off>.8 else 'stone',0,d/2-.046 if off<0 else .61,base+off,w,d,h)
    for i in (-3,-1,1,3):
        x=i*.915
        f.box('stone',x,.597,base+.565,.166,.233,1.158)
        f.box('sill',x,.595,base+1.124,.206,.246,.113)
        if ornate:
            f.box('stone',x,.164,base+1.815,.28,.42,3.582)
            for z,w,h in [(.34,.37,.62),(.79,.351,.095),(3.16,.356,.106),(3.381,.433,.204)]:
                f.box('sill',x,.221,base+z,w,.466,h)
    for section in (-1,0,1):
        for i in range(-4,5):
            f.lathe('stone',section*1.83+i*.178,.609,base+.226,
                    [(0,.059),(.068,.059),(.151,.039),(.235,.062),(.323,.065),(.424,.039),(.508,.063)])
    for sign in (-1,1):
        f.box('stone',sign*2.765,.29,base+.91,.17,.607,.13)


def tower():
    for side, (dx,dy) in enumerate([(0,-1),(1,0),(0,1),(-1,0)]):
        half = TOWER/2
        f = Face('tower_'+'senw'[side], dx*half,CY+dy*half,side)
        bottom = (0,0,10.45,0)[side]
        holes = [(0,1.222,12.00,14.39),(0,1.222,17.61,19.97),(0,5.49,21.15,24.48)]
        if side==0:
            holes += [(0,5.46,1.05,4.19),(0,5.49,6.66,9.144)]
        f.wall(half-(.5 if dx else 0),bottom,24.9,holes)
        for s in (-1,1):
            f.box('brick',s*(half-.71),.059,(24.65+bottom)/2,1.42,.122,24.65-bottom)
            f.box('stone',s*(half-1.42),.067,(24.65+bottom)/2,.076,.128,24.65-bottom)
            f.box('sill',s*1.726,.039,20.09,.337,.156,.337)
            f.box('plinth',s*1.726,.137,20.09,.179,.059,.179)
            if bottom==0:
                for z,w,h in [(.269,1.728,.538),(.797,1.621,.518),(1.137,1.656,.16)]:
                    f.box('stone',s*(half-.748),.143,z,w,.306,h)
        for _,w,a,b in holes[:2]:
            f.opening(0,a,b,w)
        for i in (-1,0,1):
            f.opening(i*1.83,21.15,24.48,1.83,4,6,False)
        balcony(f,21.226)
        f.cornice(half,24.9)
        if side==0:
            entrance(f,True)
            for i in (-1,0,1):
                f.opening(i*1.83,6.66,9.144,1.83,3,6,False)
            for s in (-1,1):
                f.box('stone',s*2.731,.071,7.918,.199,.208,2.558)
            f.box('stone',0,.092,9.271,5.79,.316,.255)
            balcony(f,6.268,False)
            f.box('brick',0,.04,5.386,5.263,.155,1.496)
        f.flush()

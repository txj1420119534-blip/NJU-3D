"""Local facade coordinates (right, projection towards viewer, height), metres."""
from math import pi, sin, cos, hypot, atan2
import bpy
from mathutils import Vector, geometry

from dimensions import SPAN, DEPTH, TOWER, CY, ENTRY_RUN, THRESHOLD, BALCONY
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

    def relief(self, mat, outline, y, depth, holes=()):
        """Extrude a CCW x/z profile with clockwise holes, local front toward −Y."""
        loops = [outline, *holes]
        pts = [(u, z) for ring in loops for u,z in ring]
        caps = geometry.tessellate_polygon([[Vector((u,z,0)) for u,z in ring] for ring in loops])
        n = len(pts)
        fs = []
        for a,b,c in caps:
            fs.extend(((a,b,c),(c+n,b+n,a+n)))
        start = 0
        for ring in loops:
            for k in range(len(ring)):
                i, j = start+k, start+(k+1)%len(ring)
                fs.append((j,i,i+n,j+n))
            start += len(ring)
        self.add(mat, [(x,d,z) for d in (-y, depth-y) for x,z in pts], fs)

    def bead(self, mat, x, y, z, width, profile):
        """Extrude a stone moulding along the facade. Profile is (projection, height)."""
        vs = [(u,-y-offset,z+h) for u in (x-width/2,x+width/2) for offset,h in profile]
        n = len(profile)
        fs = [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
        fs.extend((tuple(reversed(range(n))),tuple(range(n,2*n))))
        self.add(mat,vs,fs)

    def band(self, mat, a, b, y, depth, thickness):
        x,z = a
        u,v = b
        self.box(mat,(x+u)/2,y,(z+v)/2,hypot(u-x,v-z),depth,thickness,atan2(v-z,u-x))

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

    def interior(self, w, h, variant):
        """Shallow unlit room behind the glass. Interior fit-out is illustrative."""
        depth = 1.31 if variant in (0,3) else 1.04
        self.box('interior',0,-depth,h/2,w-.008,.042,h)
        for s in (-1,1):
            # Close all returns, including openings in the paired stair windows.
            self.box('interior',s*(w-.036)/2,-(depth+.209)/2,h/2,.024,depth-.209,h)
            self.box('interior',0,-(depth+.209)/2,h/2+s*(h-.024)/2,w-.054,depth-.209,.024)
        if not variant:
            return
        self.box('wood',0,-.406,h-.094,w-.045,.054,.042)
        # Unequal gathers, with a mild twist from pelmet to hem. Extrude the
        # pleated cross section as closed strips to preserve thin folds in FBX.
        left,right = ((.14,.22),(.27,.37),(.37,.12),(.48,.46),(.21,.14))[variant-1]
        for sign, fraction in ((-1,left),(1,right)):
            folds = max(2,round(w*fraction/.092))
            n = 4*folds+1
            verts, faces = [], []
            for i in range(n):
                t = i/(n-1)
                x = sign*(w/2-.044-t*fraction*(w-.089))
                phase = i*pi/2 + .32*sin(i*.7+variant)
                for z, drift in ((.102+.012*cos(phase),1),(h-.10,0)):
                    y = .411+(.027+drift*.006)*sin(phase+.37*drift)
                    u = x-sign*.023*t*(1-t)*drift
                    verts.extend(((u,y,z),(u,y+.008,z)))
            for i in range(n-1):
                j = i*4
                for k,l in ((0,1),(1,3),(3,2),(2,0)):
                    faces.append((j+k,j+l,j+4+l,j+4+k))
            j = (n-1)*4
            faces.extend(((0,2,3,1),(j,j+1,j+3,j+2)))
            if sign>0:
                faces = [face[::-1] for face in faces]
            self.add('curtain',verts,faces)

    def opening(self, x, low, high, w=1.24, columns=3, rows=6, trim=True):
        """A recessed shared double-hung sash. Rough opening is removed separately."""
        h = round(high-low, 4)
        # Fixed bay IDs keep the same interior state for every view and season.
        # No curtains in staircases, foyer or upper tower.
        variant = 0
        if self.name in ('north','south'):
            seed = round(100*x)+round(low*100)*7+int(self.name=='north')*37
            variant = ((seed*7919) % 997) % 6
        key = w, h, columns, rows, trim, variant
        if key not in FRAMES:
            f = Face('sash',0,0,0)
            for sign in (-1,1):
                # Interior jamb, parting bead and external stop.
                f.box('wood', sign*(w-.067)/2, -.139, h/2, .067,.170,h)
                f.box('wood', 0, -.139, h/2+sign*(h-.071)/2, w-.134,.17,.071)
                f.box('panel',sign*(w-.051)/2,-.056,h/2,.031,.045,h-.021)
                f.box('wood',sign*(w-.143)/2,-.084,h/2,.019,.085,h-.132)
            for panel in range(2):
                y = -.166+.057*panel
                z = h*(.25 + panel*.5)
                glass = (('glass_tree','glass_cloud'), ('glass','glass_tree'),
                         ('glass_tree','glass_tree'), ('glass','glass'),
                         ('glass','glass_tree'), ('glass_tree','glass_cloud'))[variant][panel]
                f.box(glass,0,y-.027,z,w-.164,.018,h/2-.068)
                for sign in (-1,1):
                    f.box('wood',sign*(w-.201)/2,y,z,.039,.052,h/2-.078)
                    f.box('wood',0,y,z+sign*(h/4-.068),w-.238,.057,.062)
                for i in range(1,columns):
                    u=(w-.24)*(i/columns-.5)
                    f.box('wood',u,y,z,.018,.046,h/2-.152)
                for j in range(1,rows//2):
                    v=z+(h/2-.16)*(2*j/rows-.5)
                    f.box('wood',0,y-.004,v,w-.22,.04,.021)
            f.interior(w,h,variant)
            f.box('wood',0,-.102,h/2,w-.152,.112,.099)
            f.box('panel',0,-.050,h/2+.039,w-.154,.027,.024)
            f.box('wood',0,-.087,.053,w-.128,.131,.076)
            if trim:
                # Brass catches, a thin drip cap on the meeting rail, and a
                # separate projecting stone nosing with a recessed drip line.
                for s in (-1,1):
                    f.box('bronze',s*(w*.5-.182),-.028,h/2-.010,.058,.026,.077)
                f.box('wood',0,-.037,h/2+.066,w-.156,.055,.017)
                f.box('stone',0,.166,-.028,w+.245,.066,.066)
                # Shallow jack arch with tapered voussoirs. The exposed stone
                # profile is inferred from the elevation, not individually surveyed.
                f.box('sill',0,-.035,-.051,w+.203,.404,.102)
                f.box('stone',0,.003,-.134,w+.139,.295,.065)
                f.box('plinth',0,.065,-.104,w+.158,.19,.025)
                for edge in (-1,1):
                    f.box('stone',edge*(w+.055)/2,.012,h-.114,.055,.13,.228)
                for k in range(-3,4):
                    x1,x2=(k-.5)*(w+.157)/7,(k+.5)*(w+.157)/7
                    bottom,top = (h-.012,h+.208) if k==0 else (h,h+.179)
                    loop = [(x1+.003,bottom),(x2-.003,bottom),
                            (x2*1.091-.003,top),(x1*1.091+.003,top)]
                    f.relief('stone' if k else 'sill',loop,.103 if k else .129,.22)
                f.box('sill',0,.020,h+.203,w+.339,.242,.049)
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
            # Mitre the horizontal courses. Overlapping end caps at the outer
            # corner otherwise shadow the exposed faces of both returns.
            self.add(mat, [(a*(half+v),-v,height+off+b*thick/2)
                           for b in (-1,1) for a,v in
                           ((-1,depth),(1,depth),(1,-.10),(-1,-.10))], CUBE)
        count = round(2*half/.365)
        for i in range(count):
            self.box('stone',2*half*((i+.5)/count-.5),.192,height-.455,.166,.166,.232)


def entrance(f, main):
    width, h = (5.46, 4.19) if main else (2.12, 3.45)
    step = THRESHOLD
    top = 3.245 if main else h-.092
    for s in (-1,1):
        x = s*.501
        # Timber double door. Each recessed field has stepped raised mouldings.
        f.box('wood',x,-.236,(top+step)/2,.996,.099,top-step)
        for z,t in ((1.475,.49),(2.466,1.158)):
            f.box('panel',x,-.178,z,.720,.044,t)
            for a in (-1,1):
                for u,edge,d in ((.358,.042,-.149),(.316,.018,-.159)):
                    f.box('wood',x+a*u,d,z,edge,.044,t+2*u-.68)
                    f.box('wood',x,d-.002,z+a*(t/2+u-.36),2*u, .044,edge)
        f.box('panel',x,-.148,1.812,.898,.059,.091)
        f.box('bronze',x,-.174,1.125,.953,.028,.100)
        f.box('wood',s*.995,-.095,(top+step)/2,.135,.240,top-step)
        for z in (1.348,2.145,2.970):
            f.box('bronze',s*.915,-.116,z,.092,.041,.133)
        # Grip and two spacers on a patinated backplate.
        x=s*.094
        f.box('bronze',x,-.158,2.116,.099,.071,.476)
        for h1 in (1.951,2.281):
            f.box('brass',x,-.092,h1,.063,.116,.054)
        f.lathe('brass',x,-.039,1.914,[(0,.029),(.043,.032),(.073,.018),
                                     (.330,.018),(.372,.032),(.404,.026)],12)
        if main:
            f.opening(s*1.856,step,h,1.56,3,6,False)
            for col in (1.235,2.488):
                for z,w,d,t in [(1.13,.564,.61,.159),(1.346,.487,.537,.273),
                                (1.56,.505,.569,.161),(1.686,.448,.482,.093),
                                (2.747,.338,.391,2.033),(3.76,.375,.421,.085),
                                (3.867,.438,.507,.137),(3.967,.491,.54,.071),
                                (4.089,.527,.574,.184)]:
                    f.box('stone',s*col,.211,z,w,d,t)
                for dx in (-.107,0,.107):
                    f.box('sill',s*col+dx,.408,2.739,.034,.026,1.924)
    if main:
        # Segmental fanlight, as visible in the south elevation. Radiating
        # muntin count and moulding sections are reconstructed details.
        f.box('interior',0,-.92,3.694,2.075,.046,1.01)
        f.box('glass_tree',0,-.216,3.694,2.003,.031,.968)
        def crown(t,r):
            return r*sin(t),3.246+r*.944*cos(t)
        arc = [crown(t*pi/40,.990) for t in range(-20,21)]
        for k in range(0,40,5):
            f.band('wood',crown((k-20)*pi/40,.168),arc[k],-.159,.078,.036)
        for r in (.949,.488):
            rim = [crown(t*pi/40,r+.024) for t in range(20,-21,-1)]
            rim.extend(crown(t*pi/40,r-.024) for t in range(-20,21))
            f.relief('wood',rim,-.084,.104)
        hub = [crown(t*pi/40,.191) for t in range(20,-21,-1)]
        f.relief('wood',hub,-.069,.138)
        for sign in (-1,1):
            # Opaque spandrel outside the arch.
            outline=[(sign*x,z) for x,z in [(1.004,3.246),(1.004,h),(.0,h)]+arc[20:]]
            f.relief('wood',outline if sign>0 else outline[::-1],-.115,.104)
        f.box('wood',0,-.072,3.247,2.093,.193,.137)
    f.box('wood',0,-.072,h-.048,width,.172,.111)
    for z,extra,d,t in [(h+.079,.21,.65,.16),(h+.24,.30,.82,.174),(h+.383,.43,.98,.112)]:
        f.box('sill',0,d/2-.13,z,width+extra,d,t)
    sw = 6.32 if main else 3.65
    run = ENTRY_RUN if main else 2.20
    landing = run-7*.265
    f.box('plinth',0,landing/2,step/2,sw,landing,step)
    for j in range(7):
        z = (j+1)*step/7
        y = run-(j+.5)*.265
        f.box('plinth',0,y,z/2,sw,.265,z)
        f.box('stone',0,y-.005,z-.021,sw+.008,.275,.044)
        for s in (-1,1):
            f.box('stone',s*(sw/2-.117),y,z+.109,.238,.265,.223)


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
        f.wall(DEPTH/2-.5,0,10.45,[(0,2.12,THRESHOLD,3.45),(0,1.94,4.73,9.03)])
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


def date_outlines():
    """Continuous, hand-drawn serif numerals for the southwest date stone."""
    one = [(-.042,.071),(-.008,.083),(.016,.099),(.013,.070),(.010,-.076),
           (.040,-.088),(.042,-.093),(.000,-.090),(-.039,-.096),
           (-.037,-.091),(-.010,-.079),(-.008,.066),(-.042,.066)]
    nine = []
    start = (.056,.038)
    for u,v,end in [
            ((.054,.119),(-.060,.113),(-.060,.040)),
            ((-.060,-.007),(-.011,-.029),(.034,.008)),
            ((.034,-.050),(.017,-.088),(-.017,-.088)),
            ((-.038,-.086),(-.046,-.068),(-.029,-.064)),
            ((.002,-.056),(-.016,-.021),(-.039,-.030)),
            ((-.079,-.045),(-.052,-.094),(-.018,-.095)),
            ((.039,-.098),(.059,-.059),(.056,.038))]:
        for i in range(12):
            t = i/12
            nine.append(tuple((1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d
                              for a,b,c,d in zip(start,u,v,end)))
        start = end
    counter = [(-.002+.038*cos(i*pi/20),.042+.044*sin(i*pi/20)) for i in range(40)]
    return one,nine[::-1],counter


def cornerstone(f):
    """Inset granite inscription with four actual cutouts and two stone counters."""
    x0,z0 = -SPAN/2+.608, .809
    x = x0-.274
    f.box('stone',x0,.159,z0,1.206,.079,.421)
    f.box('slate',x,.199,z0,.614,.006,.244)
    # A narrow dressed border and a recessed face cast real shadows in grazing light.
    for s in (-1,1):
        f.box('sill',x0,.211,z0+s*.171,1.197,.041,.080)
        f.box('sill',x+s*.326,.211,z0,.048,.041,.262)
    f.box('stone',x0+.331,.207,z0,.525,.024,.262)
    for i in range(17):
        u=x0+.0815+.0306*i
        h=.122+.003*cos(1.65*i)
        # Chisel flutes along the second field; the asymmetry is intentional.
        section=[(-.014,.215),(.014,.215),(.014,.221),(.006,.228),(-.004,.224),(-.014,.219)]
        vs=[(u+du,-(v+.002*sin(i)),z0+t*h) for t in (-1,1) for du,v in section]
        n=len(section)
        fs=[((i+1)%n,i,i+n,(i+1)%n+n) for i in range(n)]
        f.add('stone',vs,fs+[tuple(range(n)),tuple(reversed(range(n,2*n)))])
    outer=[(x+a,z0+b) for a,b in [(-.303,-.134),(.303,-.134),(.303,.134),(-.303,.134)]]
    one,nine,counter=date_outlines()
    def at(index,shape):
        return [(x+(index-1.5)*.145+u,z0+v) for u,v in shape]
    holes=[at(i,one if i%2==0 else nine) for i in range(4)]
    f.relief('stone',outer,.222,.019,holes)
    for i in (1,3):
        f.relief('stone',at(i,counter),.222,.025)
    # Half-round torus at the junction between the ashlar base and upper masonry.
    profile=[(.136,-.069),(.136,.070)]
    profile.extend((.208+.063*cos(a*pi/16),.069*sin(a*pi/16)) for a in range(8,-9,-1))
    f.bead('stone',x0,.025,1.088,1.207,profile)


def pierced_panel(f, x, base):
    """Two through-cut crests per upper parapet bay, approximated from winter views."""
    outer = [(x+u,base+z) for u,z in
             [(-.818,.176),(.818,.176),(.818,.830),(-.818,.830)]]
    profile = [(-.290,.448),(-.290,.509),(-.252,.533),(-.194,.524),
               (-.139,.541),(-.077,.596),(-.040,.684),(0,.733)]
    profile += [(-u,z) for u,z in reversed(profile[:-1])]
    holes = [[(x+s*.318+u,base+z) for u,z in profile] for s in (-1,1)]
    f.relief('sill',outer,.684,.147,holes)
    f.box('stone',x,.687,base+.393,1.311,.033,.044)
    f.box('sill',x,.674,base+.296,1.451,.057,.136)


def balcony(f, base, ornate=True):
    for off,w,d,h in [(-.25,5.52,.57,.17),(-.116,5.823,.79,.11),(-.018,5.943,.854,.092),
                      (.157,5.662,.15,.172),(.793,5.763,.152,.137),(.914,5.832,.214,.109)]:
        f.box('sill' if off<0 or off>.8 else 'stone',0,d/2-.046 if off<0 else .61,base+off,w,d,h)
    for i in (-3,-1,1,3):
        x=i*.915
        f.box('stone',x,.597,base+.565,.166,.233,1.158)
        f.box('sill',x,.595,base+1.124,.206,.246,.113)
        if ornate:
            f.bead('stone',x,.0,base,.192,
                   [(-.03,-.427),(-.03,-.208),(.536,-.208),(.492,-.315),
                    (.271,-.349),(.191,-.427)])
            f.box('stone',x,.164,base+1.815,.28,.42,3.582)
            for z,w,h in [(.34,.37,.62),(.79,.351,.095),(3.16,.356,.106),(3.381,.433,.204)]:
                f.box('sill',x,.221,base+z,w,.466,h)
    for section in (-1,0,1):
        if ornate:
            pierced_panel(f, section*1.83, base)
            continue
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
            holes += [(0,5.46,THRESHOLD,4.19),(0,5.49,6.66,9.144)]
        f.wall(half-(.5 if dx else 0),bottom,24.9,holes)
        for s in (-1,1):
            f.box('brick',s*(half-.71),.012,(24.65+bottom)/2,1.42,.146,24.65-bottom)
            f.box('stone',s*(half-1.42),.011,(24.65+bottom)/2,.061,.15,24.65-bottom)
            f.box('sill',s*1.726,.039,20.09,.337,.156,.337)
            f.box('plinth',s*1.726,.137,20.09,.179,.059,.179)
            if bottom==0:
                for z,w,h in [(.269,1.728,.538),(.797,1.621,.518),(1.137,1.656,.16)]:
                    f.box('stone',s*(half-.748),.143,z,w,.306,h)
        for _,w,a,b in holes[:2]:
            f.opening(0,a,b,w)
        for i in (-1,0,1):
            f.opening(i*1.83,21.15,24.48,1.83,3,6,False)
        balcony(f,21.226)
        f.cornice(half,24.9)
        if side==0:
            entrance(f,True)
            for i in (-1,0,1):
                f.opening(i*1.83,6.66,9.144,1.83,3,6,False)
            for s in (-1,1):
                f.box('stone',s*2.731,.071,7.918,.199,.208,2.558)
            f.box('stone',0,.092,9.271,5.79,.316,.255)
            # Recess the lower balustrade to the plan's outer projection.
            # All profile depths here are relative to the south tower face.
            start = {m:len(v) for m,(v,_) in f.meshes.items()}
            balcony(f,6.268,False)
            for mat,(verts,_) in f.meshes.items():
                for k in range(start.get(mat,0),len(verts)):
                    x,y,z = verts[k]
                    verts[k] = (x,y*BALCONY/(.854-.046),z)
            f.box('brick',0,.04,5.386,5.263,.155,1.496)
        f.flush()

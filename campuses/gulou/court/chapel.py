"""Gulou Day Chapel, shell and east stair. Origin at the nave floor centre.

X east, Y north, Z up. Plan module 4.8/15/4.8 m. The restored exterior
guides the openings. The former cross and the 1981 portico are absent.
"""
import random
from math import cos, sin, tau, hypot, pi
from pathlib import Path

import bpy
from mathutils import Matrix


def pigment(rgb):
    return tuple((c/255)**2.2 for c in bytes.fromhex(rgb))+(1.,)


def materials():
    palette = {}

    def coat(key, swatch, rough=.7, variation=0., scale=4., metal=0., alpha=1.):
        mat = bpy.data.materials.new('gulou_mat_chapel_'+key+'_01')
        palette[key] = mat
        mat.use_nodes = True
        mat.diffuse_color = pigment(swatch)
        n, link = mat.node_tree.nodes, mat.node_tree.links.new
        shader = n.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = mat.diffuse_color
        shader.inputs['Roughness'].default_value = rough
        shader.inputs['Metallic'].default_value = metal
        shader.inputs['Alpha'].default_value = alpha
        if not variation:
            return
        uv = n.new('ShaderNodeTexCoord')
        uv.location = -1000, 0
        noise = n.new('ShaderNodeTexNoise')
        noise.location = -760, 0
        link(uv.outputs['Object'], noise.inputs['Vector'])
        noise.inputs['Scale'].default_value = scale
        noise.inputs['Detail'].default_value = 6.
        noise.inputs['Roughness'].default_value = .74
        ramp = n.new('ShaderNodeValToRGB')
        ramp.location = -480, 0
        for i, sign in enumerate((-1,1)):
            e = ramp.color_ramp.elements[i]
            e.position = .50+.24*sign
            e.color = tuple(x*(1+sign*variation) for x in mat.diffuse_color[:3])+(1.,)
        link(noise.outputs[0], ramp.inputs[0])
        link(ramp.outputs[0], shader.inputs['Base Color'])
        bump = n.new('ShaderNodeBump')
        bump.location = -420, -240
        bump.inputs['Distance'].default_value = .012
        bump.inputs['Strength'].default_value = .43*variation
        link(noise.outputs[0], bump.inputs['Height'])
        link(bump.outputs[0], shader.inputs['Normal'])

    for i, rgb in enumerate('35373a 404143 515154 626063 786f69 817b71 8f8170 a2998e'.split()):
        coat('brick%d'%i, rgb, .86, .83, 5.)
    coat('grout','999188', .94, .35)
    coat('lime','dfd7c7', .86, .12)
    coat('stone','b8b2a8', .74, .46, 8)
    coat('carve','d4cabb', .68, .37, 6)
    coat('granite','918e87', .75, .52, 10)

    coat('red','541f23', .38, .29)
    coat('rail','713132', .36, .18)
    coat('panel','431e21', .48, .32)
    coat('bronze','da9f4f', .29, metal=.65)
    coat('pane','657780', .13, metal=.29, alpha=.31)
    coat('floor','847361', .44, .21, 9)
    coat('schist','70685e', .5, .39, 11)
    coat('paver','bfb7a6', .84, .52, 1.7)
    coat('grass','72803b', .96, .8, .53)
    gilt = palette['bronze'].node_tree.nodes.get('Principled BSDF')
    gilt.inputs['Emission Color'].default_value = (.65,.33,.068,1.)
    gilt.inputs['Emission Strength'].default_value = .29
    return palette


class Plane:
    """Local u right, z up, d out. Batch a family of solids per facade."""

    def __init__(self, x, y, nx, ny):
        self.origin = (x,y)
        self.normal = (nx,ny)
        self.verts, self.faces, self.slots = [], [], []

    def point(self,u,z,d):
        x,y = self.origin
        a,b = self.normal
        return (x+a*d-b*u, y+b*d+a*u, z)

    def prism(self,mat,polygon,d0,d1):
        i = len(self.verts)
        n = len(polygon)
        self.verts.extend(self.point(u,z,d) for d in (d0,d1) for u,z in polygon)
        self.faces.extend([tuple(range(i+n-1,i-1,-1)),tuple(range(i+n,i+2*n))])
        for j in range(n):
            a,b = i+j,i+(j+1)%n
            self.faces.append((a,b,b+n,a+n))
        self.slots.extend([mat]*(n+2))

    def rect(self,mat,u,v,z,t,d0,d1):
        if v>u and t>z:
            self.prism(mat,((u,z),(v,z),(v,t),(u,t)),d0,d1)

    def strip(self,mat,p,q,width,d0,d1):
        x,y = p
        u,v = q
        k = width/(2*hypot(u-x,v-y))
        a,b = k*(y-v),k*(u-x)
        self.prism(mat,((x-a,y-b),(u-a,v-b),(u+a,v+b),(x+a,y+b)),d0,d1)

    def finish(self, key, palette):
        name = 'gulou_bld_chapel_'+key
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.verts,[],self.faces)
        mats = dict.fromkeys(self.slots)
        for i,k in enumerate(mats):
            data.materials.append(palette[k])
            mats[k] = i
        data.polygons.foreach_set('material_index',[mats[k] for k in self.slots])
        data.update()
        obj = bpy.data.objects.new(name,data)
        bpy.context.collection.objects.link(obj)
        return obj


def wall(f,rng,left,right,z0,z1,openings=(),thick=.54):
    """Lay lime backing, deep reveals and staggered brick courses around voids."""
    def sections(h):
        start = left
        for l,r,b,t in sorted(openings):
            if b <= h < t:
                yield start,l
                start = r
        yield start,right

    heights = sorted({z0,z1} | {h for op in openings for h in op[2:] if z0<h<z1})
    for low,high in zip(heights,heights[1:]):
        for a,b in sections((low+high)*.5):
            l = a+.045 if a==left else a
            r = b-.045 if b==right else b
            f.rect('lime',l,r,low,high,-thick,-.062)
            f.rect('brick3',a,l,low,high,-thick,-.062)
            f.rect('brick3',r,b,low,high,-thick,-.062)
            f.rect('grout',a,b,low,high,-.062,-.026)
    pitch = .126
    for row in range(int(z0//pitch),int(z1//pitch)+1):
        h = pitch*row
        # Clip at every sill and lintel, including part courses.
        for a,b in zip(heights,heights[1:]):
            base,top = max(a,h+.005),min(b,h+pitch-.005)
            if top-base < .002:
                continue
            for start,end in sections((base+top)*.5):
                u = start-(.23 if row%2 else 0)
                while u < end:
                    v = u+rng.choice((.45,.45,.45,.225,.48))
                    tint = int(rng.gauss(3.75+1.18*sin(.8*u+.7*h)-.85*(h<1),1.24))
                    col = 'brick%d'%max(0,min(7,tint))
                    f.rect(col,max(start,u+.005),min(end,v-.005),base,top,-.027,rng.uniform(-.009,.002))
                    u = v
    if z0 < 0:
        for a,b in sections(.015):
            for z,t,d in [(-.85,-.67,.085),(-.67,-.59,.047),(-.092,.027,.038)]:
                f.rect('granite',a,b,z,t,-.04,d)


def sash(f,l,r,b,t,count):
    f.rect('stone',l-.09,r+.09,b-.128,b,-.56,.068)
    f.rect('pane',l,r,b,t,-.189,-.176)
    for i in range(count+1):
        u = l+(r-l)*i/count
        f.rect('red',u-.037,u+.037,b,t,-.249,-.108)
        if i==count:
            continue
        v = l+(r-l)*(i+1)/count
        for h in (b+.025,b+.30*(t-b),b+.72*(t-b),t-.025):
            f.rect('red',u,v,h-.032,h+.032,-.229,-.116)
        for x in (u+.21*(v-u),u+.79*(v-u)):
            f.rect('rail',x-.012,x+.012,b,t,-.205,-.14)
        for h in (.16,.47,.84):
            z = b+h*(t-b)
            f.rect('rail',u,v,z-.013,z+.013,-.21,-.139)


def doors(f,center):
    """Framed pair with lattice transom. Centre leaves return against reveals."""
    u = center
    for x in (u-.898,u+.898):
        f.rect('panel',x-.035,x+.035,0,3.2,-.37,-.12)
    f.rect('red',u-.89,u+.89,2.31,3.2,-.3,-.22)
    for i in range(2):
        x = u-.85+.86*i
        f.rect('panel',x,x+.83,2.47,3.09,-.23,-.207)
        for s in (-1,1):
            for k in range(-3,4):
                a,b = max(-.39,-.28+k*.163),min(.39,.28+k*.163)
                f.strip('rail',(x+.415+a,2.78+s*(a-k*.163)),(x+.415+b,2.78+s*(b-k*.163)),
                        .023,-.21,-.169)
    for sign in (-1,1):
        if u==0:
            # Open leaves face the central aisle.
            x,y,_ = f.point(.845*sign,0,-.224)
            leaf = Plane(x,y,0,-sign)
            rev = sign
        else:
            leaf = f
            rev = 1
        mid = u+.432*sign if u else -.424*rev
        d = -.24 if u else 0
        leaf.rect('red',mid-.43,mid+.43,.009,2.317,d-.05,d+.05)
        for a,b in ((.145,.475),(.574,.812),(.93,2.158)):
            leaf.rect('panel',mid-.335,mid+.335,a,b,d+.048,d+.057)
            for side in (-1,1):
                x = mid+side*.334
                leaf.rect('rail',x-.023,x+.023,a,b,d+.052,d+.085)
            for z in (a,b):
                leaf.rect('rail',mid-.36,mid+.36,z-.025,z+.025,d+.052,d+.085)
        for s in (-1,1):
            for k in range(-5,6):
                a,b = max(-.313,-.58+k*.165), min(.313,.58+k*.165)
                leaf.strip('rail',(mid+a,1.54+s*(a-k*.165)),(mid+b,1.54+s*(b-k*.165)),
                           .026,d+.053,d+.083)
        x = mid-.375*sign if u else mid+.34*sign
        leaf.rect('bronze',x-.018,x+.018,1.02,1.29,d+.046,d+.125)
        if not u:
            # Keep batched vertices in world space.
            off = len(f.verts)
            f.verts.extend(leaf.verts)
            f.faces.extend(tuple(v+off for v in face) for face in leaf.faces)
            f.slots.extend(leaf.slots)


def pediment(f,w):
    """Stone panel, mouldings, scroll consoles and pierced knot in low relief."""
    f.prism('stone',[(-w,6.19),(w,6.19),(0,7.61)],-.56,.022)
    f.rect('stone',-w,w,5.32,6.205,-.55,.024)
    for a,b,d in [(5.28,5.42,.095),(5.89,5.95,.073),(6.04,6.10,.098),(6.16,6.22,.083)]:
        f.rect('carve',-w-.055,w+.055,a,b,-.035,d)
    for s in (-1,1):
        def line(x,z,u,t,width=.044,d=.085):
            f.strip('carve',(x*s,z),(u*s,t),width,.019,d)
        line(0,7.44,w-.045,6.108,.094,.115)
        line(.51,6.163,.51,6.915)
        line(.51,6.915,1.254,6.276)
        line(1.254,6.276,1.254,6.163)
        line(.51,6.163,1.254,6.163)
        for h in (5.55,5.81):
            line(.19,h,1.10,h,.052)
        line(.19,5.55,.19,5.81)
        line(1.10,5.55,1.10,5.81)
        line(.06,5.69,.16,5.49)
        line(.16,5.49,.49,5.49)
        for i in range(5):
            a = w-.32+.025*i
            f.rect('stone',min(s*a,s*w),max(s*a,s*w),5.67+i*.097,5.77+i*.097,.02,.09+i*.047)
    for rad,width in ((.434,.039),(.386,.016)):
        for k in range(48):
            a,b = tau*k/48,tau*(k+1)/48
            f.strip('carve',(rad*cos(a),6.568+rad*sin(a)),(rad*cos(b),6.568+rad*sin(b)),width,.02,.09)
    # Four rotational returns around a central knot.
    for i in range(4):
        a = pi*i/2
        def rot(x,y):
            return x*cos(a)-y*sin(a),6.568+x*sin(a)+y*cos(a)
        pts = [(0,0),(0,.188),(-.165,.188),(-.165,.095),(.091,.095),(.091,.283),(-.155,.283)]
        for p,q in zip(pts,pts[1:]):
            f.strip('carve',rot(*p),rot(*q),.043,.02,.111)


def inscription(palette):
    font = Path('/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc')
    if not font.is_file():
        print('Optional CJK outline unavailable, inscription omitted')
        return
    family = bpy.data.fonts.load(str(font))
    for i,(y,char) in enumerate([(-1.32,'禮'),(1.32,'堂')]):
        curve = bpy.data.curves.new('outline','FONT')
        curve.font,curve.body,curve.size = family,char,1.00
        curve.align_x = curve.align_y = 'CENTER'
        curve.extrude = .025
        curve.bevel_depth = .003
        obj = bpy.data.objects.new('gulou_bld_chapel_script_%d'%i,curve)
        bpy.context.collection.objects.link(obj)
        obj.location = (14.72,y,6.85)
        obj.rotation_euler = Matrix(((0,0,1),(1,0,0),(0,1,0))).to_euler()
        curve.materials.append(palette['bronze'])
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.convert(target='MESH')
        obj.select_set(False)


def assembly():
    palette = materials()
    rng = random.Random(1917)

    # Ground slabs, porch and front steps. The plastered vestibule behind
    # the east doors runs all the way to the openings at the rear of the hall.
    f = Plane(0,0,1,0)
    f.rect('floor',-12.29,12.29,-.85,0,-12.14,12.14)
    for left,right in ((-16.94,-12.14),(12.14,16.94)):
        f.rect('floor',-7.49,7.49,-.85,0,left,right)
    for i in range(6):
        edge = 16.95+(6-i)*2.225/6
        z = -.85+(i+1)*.85/6
        # Continuous bed under the eight stone slabs. The centre seam
        # must not open onto the paving below when sampled at y=0.
        f.rect('grout',-4.436,4.436,-.85,z-.0015,edge-2.225/6,edge-.002)
        for j in range(8):
            y = (j-4)*1.11
            f.rect('granite',y+.003,y+1.108,z-.85/6,z,edge-2.225/6,edge)
            f.rect('stone',y+.003,y+1.108,z-.045,z,edge,edge+.024)
    for s in (-1,1):
        y = 4.605*s
        for i in range(6):
            edge = 16.95+(6-i)*2.225/6
            z = -.67+(i+1)*.85/6
            f.rect('stone',y-.163,y+.163,-.85,z,edge-2.225/6,edge)
        f.rect('granite',y-.28,y+.28,-.85,.25,18.86,19.32)
        f.rect('stone',y-.32,y+.32,.25,.336,18.82,19.36)
    f.rect('lime',-4.5,4.5,3.31,3.53,12.09,16.94)
    f.rect('lime',-7.33,7.33,7.59,7.77,-16.88,14.68)
    for i in range(8):
        for j in range(14):
            x,y = 12.12+i*.602, (j-7)*.628
            f.rect('schist',y+.003,y+.625,0,.009,x,x+.597)
    for s in (-1,1):
        for y in (s*4.22,s*3.86):
            f.rect('red',y-.047,y+.047,3.13,3.32,12.,16.46)
    for x in [12.35,13.81,15.27,16.44]:
        f.rect('red',-4.4,4.4,3.18,3.32,x-.066,x+.066)
    f.finish('floor',palette)

    entries = [(-.925+u,.925+u,0,3.2) for u in (-2.64,0,2.64)]
    f = Plane(16.95,0,1,0)
    wall(f,rng,-4.45,4.45,-.85,3.53,entries)
    f.rect('stone',-4.45,4.45,3.2,3.46,-.545,.047)
    for u in (-2.64,0,2.64):
        doors(f,u)
    f.finish('entrance',palette)
    f = Plane(14.7,0,1,0)
    upper = [(u-.87,u+.87,5.985,7.555) for u in (-2.64,0,2.64)]
    wall(f,rng,-7.50,7.50,5.73,7.99,upper)
    wall(f,rng,-4.45,4.45,3.37,5.73)
    for op in upper:
        sash(f,*op,2)
    f.rect('stone',-4.52,4.52,7.555,7.765,-.13,.058)
    f.rect('stone',-4.52,4.52,5.79,5.98,-.13,.054)
    f.finish('east_glazing',palette)
    inscription(palette)

    for s in (-1,1):
        key = 'S' if s<0 else 'N'
        f = Plane(0,s*12.30,0,s)
        low = [(u-2.28,u+2.28,1.34,3.095) for u in (-5.9,0,5.9)]
        wall(f,rng,-8.85,8.85,-.85,3.37,low)
        for op in low:
            sash(f,*op,6)
        f.rect('stone',-8.86,8.86,1.18,1.34,-.08,.061)
        f.finish(key+'_aisle',palette)
        f = Plane(0,s*7.5,0,s)
        lo,hi = sorted((s*16.95,s*12.15))
        wall(f,rng,lo,hi,-.85,5.77)
        lo,hi = sorted((-s*12.15,-s*16.95))
        wall(f,rng,lo,hi,-.85,6.2,[(s*-14.55-.69,s*-14.55+.69,1.22,3.05)])
        sash(f,s*-14.55-.69,s*-14.55+.69,1.22,3.05,2)
        high = [(u-2.25,u+2.25,5.985,7.545) for u in (-5.9,0,5.9)]
        upper_left,upper_right = sorted((s*16.95,-s*14.70))
        wall(f,rng,upper_left,upper_right,5.77,7.99,high,thick=.33)
        for op in high:
            sash(f,*op,6)
        f.rect('stone',upper_left,upper_right,7.55,7.73,-.18,.051)
        f.finish(key+'_upper',palette)

        # Splayed aisle soffits and the upper part of each return gable.
        f = Plane(0,0,1,0)
        f.strip('lime',(7.17*s,5.826),(12.25*s,3.217),.197,-12.07,12.07)
        for x in (-8.82,-5.9,-2.95,0,2.95,5.9,8.82):
            f.strip('red',(7.14*s,5.675),(11.84*s,3.246),.168,x-.071,x+.071)
        f.finish(key+'_soffit',palette)
        for sx in (-1,1):
            face = Plane(sx*10.50,s*12.30,0,s)
            wall(face,rng,-1.65,1.65,-.85,5.33)
            pediment(face,1.65)
            face.finish(key+'_gable_'+str(sx),palette)
            face = Plane(sx*8.85,s*9.9,-sx,0)
            wall(face,rng,-2.4,2.4,3.305,6.22)
            face.finish(key+'_return_'+str(sx),palette)
        face = Plane(16.95,5.975*s,1,0)
        wall(face,rng,-1.525,1.525,-.85,5.33)
        pediment(face,1.525)
        face.finish(key+'_relief',palette)
        face = Plane(14.55,4.45*s,0,-s)
        lo,hi = sorted((-2.32*s,-1.43*s))
        wall(face,rng,-2.4,2.4,0,6.22,[(lo,hi,0,2.54)],thick=.35)
        face.finish(key+'_vestibule',palette)

    f = Plane(-16.95,0,-1,0)
    wall(f,rng,-7.5,7.5,-.85,7.99)
    f.rect('stone',-7.55,7.55,7.55,7.75,-.18,.046)
    f.finish('west',palette)
    for s in (-1,1):
        face = Plane(12.15*s,0,s,0)
        for u in (-9.9,9.9):
            openings = [(u-.86,u+.86,1.18,3.10)] if s==1 else []
            wall(face,rng,u-2.4,u+2.4,-.85,6.22,openings)
            if openings:
                sash(face,*openings[0],2)
        gallery_doors = [(-6.89,-5.91,4.15,6.19),(5.91,6.89,4.15,6.19)]
        doors_inner = entries+gallery_doors if s==1 else [(-6.96,6.96,0,7.60)]
        wall(face,rng,-7.5,7.5,0,7.72,doors_inner)
        if s==1:
            for u in (-2.64,0,2.64):
                for side in (-.93,.93):
                    face.rect('red',u+side-.055,u+side+.055,0,3.16,-.582,.041)
                face.rect('red',u-1,u+1,3.09,3.20,-.582,.042)
        face.finish('transept_'+str(s),palette)
    staircases(palette)
    for y in (-2.64,0,2.64):
        data = bpy.data.lights.new('Lantern','POINT')
        data.energy, data.shadow_soft_size, data.color = 47,.33,(1.,.77,.49)
        lamp = bpy.data.objects.new('Vestibule light',data)
        bpy.context.collection.objects.link(lamp)
        lamp.location = (14.57,y,2.99)
    return palette


def staircases(palette):
    # A folded flight in each of the two small entrance towers. The total
    # rise follows the reconstructed rear balcony, not an as-built survey.
    for s in (-1,1):
        f = Plane(0,0,0,-1)
        def box(mat,x1,x2,y1,y2,z1,z2):
            lo,hi = sorted((-s*y1,-s*y2))
            f.rect(mat,x1,x2,z1,z2,lo,hi)
        rise = 4.15/24
        box('panel',10.988,12.27,.0,7.1,3.364,4.15)
        box('red',15.45,16.42,4.795,6.96,0,11*rise)
        box('rail',15.45,16.42,4.795,6.96,11*rise-.03,11*rise+.001)
        for i in range(24):
            z = (i+1)*rise
            if i<11:
                a,b = 13.14+i*.21,13.14+(i+1)*.21
                y0,y1 = 4.8,5.844
                edge = a
            else:
                a,b = 15.45-(i-10)*.245,15.45-(i-11)*.245
                y0,y1 = 5.89,6.96
                edge = b-.019
            box('panel',a,b,y0,y1,0,z-.034)
            box('red',a,b,y0,y1,z-.034,z)
            box('bronze',edge,edge+.018,y0,y1,z,z+.002)
            box('red',(a+b)/2-.019,(a+b)/2+.019,5.84,5.89,z-.03,z+.894)
        lo,hi = sorted((-s*5.82,-s*5.91))
        f.strip('rail',(12.239,5.063),(15.46,2.811),.081,lo,hi)
        f.strip('rail',(13.12,1.04),(15.46,2.811),.074,lo,hi)
        box('rail',10.98,11.64,0,7.02,4.148,4.155)
        f.finish('stair_'+str(s),palette)


def grounds(palette):
    import garden
    f = Plane(0,0,1,0)
    f.rect('grass',-150,150,-1.08,-.922,-160,160)
    f.rect('schist',-16.4,16.4,-.921,-.863,-20.6,25.1)
    for i in range(8):
        for j in range(28):
            x,y = 16.95+i*1.014,(j-14)*1.16
            f.rect('paver',y+.004,y+1.156,-.861,-.85,x,x+1.006)
    for s in (-1,1):
        for i in range(33):
            y = s*13.
            x = -16.95+i*1.026
            f.rect('granite',y-.704,y+.704,-.871,-.85,x,x+1.02)
        y = s*15.4
        f.rect('granite',y-.08,y+.08,-.88,-.78,-25,25)
    # Continuous stone kerb and side paths meet the front apron.
    for i in range(28):
        y = (i-14)*1.16
        f.rect('stone',y+.005,y+1.155,-.921,-.855,25.08,25.31)
    for s in (-1,1):
        y = s*15.9
        f.rect('schist',y-.55,y+.55,-.912,-.866,-34.1,25.09)
        for i in range(11):
            x = 12.2+i*.416
            f.rect('granite',min(s*7.53,s*12.27),max(s*7.53,s*12.27),-.867,-.852,x,x+.411)
    f.finish('paving',palette)

    # Reuse the crown library of the North study, with a different layout.
    rng = random.Random(931)
    col = bpy.context.collection
    previous = set(col.objects)
    garden.avenue(rng)
    types = ['Crown_1','Crown_3','Crown_5']
    crowns = [bpy.data.meshes['Garden_'+x] for x in types]
    shrub = bpy.data.meshes['Garden_LowShrub']
    for ob in set(col.objects)-previous:
        bpy.data.objects.remove(ob,do_unlink=True)
    for sign in (-1,1):
        for i in range(12):
            x,y = -28+i*5.6, sign*rng.uniform(17.8,21.)
            if x>9:
                continue
            garden.place('Chapel_border',rng.choice(crowns),(x,y,-.92),rng.random()*tau,rng.uniform(1.18,1.8))
        for i in range(20):
            x,y = -28+i*3.35, sign*rng.uniform(26,32)
            if (sign<0 and x>7) or (sign>0 and x>15):
                continue
            garden.place('Chapel_grove',rng.choice(crowns),(x,y,-.92),rng.random()*tau,rng.uniform(1.3,2.15))
        for i in range(22):
            x = -18.3+i*2.05
            garden.place('Chapel_bank',shrub,(x,sign*rng.uniform(17,18),-.92),rng.random()*tau,rng.uniform(1.3,2.45))
    for sign in (-1,1):
        for i in range(9):
            x = -6.5+6*i
            y = sign*rng.uniform(42.,48.)
            garden.place('Chapel_screen',rng.choice(crowns),(x,y,-.92),rng.random()*tau,rng.uniform(1.83,2.81))
    for i in range(15):
        garden.place('Chapel_rear',rng.choice(crowns),(-25-rng.uniform(0,7),i*3.7-27,-.92),
                     rng.random()*tau,rng.uniform(1.3,2.26))


def creeper(palette):
    """Autumn runners on the north return and west end, following photos 3/4/6."""
    rng = random.Random(1952)
    for i,color in enumerate('514333 626131 717535 904623 965829 45552b'.split()):
        mat = bpy.data.materials.new('gulou_mat_chapel_vine_%d'%i)
        palette['vine%d'%i] = mat
        mat.use_nodes = True
        mat.diffuse_color = pigment(color)
        mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = pigment(color)

    for k,(f,positions) in enumerate([
        (Plane(0,12.30,0,1),[-11.77,-11.45,-10.27,9.0,9.7,11.25]),
        (Plane(-16.95,0,-1,0),[-7.05,-5.85,-4.35,-1.15,3.65,5.97,6.88]),
        (Plane(12.15,0,1,0),[8.06,8.42,11.52,11.8,-11.76,-8.01]),
    ]):
        height = (5.21,7.36,6.07)[k]
        for base in positions:
            def vine(u,z,angle,n,size):
                for i in range(n):
                    angle = .887*angle+rng.uniform(-.27,.27)
                    a,b = u+.136*sin(angle),z+.134*cos(angle)
                    if abs(a)>(7.44 if k==1 else 12.24) or b>height or (k!=1 and abs(a)<7.62):
                        return
                    f.strip('vine0',(u,z),(a,b),size,.008,.008+size)
                    if size>.012 and i%6==0:
                        vine(u,z,angle+rng.choice((-1.29,1.29)),rng.randint(4,17),.009)
                    if z>1.18 and (k!=1 or abs(a)>5.3) and rng.random()<.65:
                        for s in (-1,1):
                            leaf = rng.uniform(.062,.139)
                            x = a+leaf*.58*s
                            tint = rng.choice((1,1,2,3,4,5))
                            face = [(x,b-leaf),(x+leaf*.64,b-.27*leaf),(x+.61*leaf,b+.4*leaf),
                                    (x,b+.17*leaf),(x-.61*leaf,b+.4*leaf),(x-.64*leaf,b-.27*leaf)]
                            d = rng.uniform(.016,.053)
                            f.prism('vine%d'%tint,face,d,d+.0027)
                    u,z = a,b
            vine(base,-.81,0,68,.021)
        f.finish('runner_'+str(k),palette)

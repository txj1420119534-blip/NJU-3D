"""Great Hall roof in local metres. Profiles estimated from photographs and the historic section."""
import math
import bpy
from mathutils import Vector


def span(a, b, n):
    return [a + (b-a)*i/n for i in range(n+1)]


def material(name, rgb, rough):
    m = bpy.data.materials.new("gulou_mat_chapel_" + name + "_01")
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs['Base Color'].default_value = m.diffuse_color
    bsdf.inputs['Roughness'].default_value = rough
    uv = nodes.new('ShaderNodeTexCoord')
    noise = nodes.new('ShaderNodeTexNoise')
    uv.location = -1390, 80
    noise.location = -1130, 80
    noise.inputs['Scale'].default_value = 3
    noise.inputs['Detail'].default_value = 5
    link(uv.outputs['Object'], noise.inputs['Vector'])
    tint = nodes.new('ShaderNodeValToRGB')
    tint.location = -825, 80
    for elem, k in zip(tint.color_ramp.elements, [.4, 1.6]):
        elem.color = (*(c*k for c in rgb), 1)
    link(noise.outputs[0], tint.inputs[0])
    albedo = tint.outputs[0]
    if name in {'pan', 'roll', 'ridge'}:
        # One field in building metres across pans, rolls and crests. Sparse
        # lichen patches follow the appearance, not the positions, in photos.
        lo, hi = tint.color_ramp.elements
        lo.position, hi.position = .265, .735
        growth = nodes.new('ShaderNodeTexNoise')
        growth.location = -1130, 575
        growth.inputs['Scale'].default_value = .78
        growth.inputs['Detail'].default_value = 5.5
        growth.inputs['Roughness'].default_value = .63
        link(uv.outputs['Object'], growth.inputs['Vector'])
        mask = nodes.new('ShaderNodeValToRGB')
        mask.location = -825, 580
        lo, hi = mask.color_ramp.elements
        lo.position, hi.position = .64, .742
        link(growth.outputs[0], mask.inputs[0])
        stain = nodes.new('ShaderNodeValToRGB')
        stain.location = -826, 333
        lo, hi = stain.color_ramp.elements
        lo.position, hi.position = .365, .62
        lo.color, hi.color = (.022,.03,.009,1), (.165,.175,.052,1)
        link(noise.outputs[0], stain.inputs[0])
        mix = nodes.new('ShaderNodeMixRGB')
        mix.location = -424, 144
        link(mask.outputs[0], mix.inputs[0])
        link(albedo, mix.inputs[1])
        link(stain.outputs[0], mix.inputs[2])
        albedo = mix.outputs[0]
    link(albedo, bsdf.inputs['Base Color'])
    bump = nodes.new('ShaderNodeBump')
    bump.location = -495, -235
    bump.inputs['Distance'].default_value = .009
    bump.inputs['Strength'].default_value = .45
    link(noise.outputs[0], bump.inputs['Height'])
    link(bump.outputs[0], bsdf.inputs['Normal'])
    return m


UP = Vector((0, 0, 1))


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []

    def loft(self, rings):
        """Closed sections in order, wound in direction of travel."""
        start = len(self.vertices)
        n = len(rings[0])
        self.faces.append(tuple(reversed(range(start, start+n))))
        for j, ring in enumerate(rings):
            k = len(self.vertices)
            self.vertices.extend(ring)
            if j:
                for i in range(n):
                    a, b = k+i, k+(i+1)%n
                    self.faces.append((a-n, b-n, b, a))
        self.faces.append(tuple(range(k, k+n)))

    def beam(self, points, w, h=None, sides=4):
        rings = []
        for i, p in enumerate(points):
            axis = (points[min(len(points)-1, i+1)] - points[max(0, i-1)]).normalized()
            u = UP.cross(axis).normalized()
            v = axis.cross(u)
            if h is not None:
                rings.append([p + u*(a*w/2) + v*(b*h/2) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))])
            else:
                rings.append([p + w*(u*math.cos(t) + v*math.sin(t)) for t in span(0, math.tau, sides)[:-1]])
        self.loft(rings)

    def emit(self, name, mat):
        if not self.vertices:
            return
        data = bpy.data.meshes.new("gulou_bld_chapel_01_roof_" + name)
        data.from_pydata(self.vertices, [], self.faces)
        data.materials.append(mat)
        data.update()
        obj = bpy.data.objects.new(data.name, data)
        bpy.context.collection.objects.link(obj)


def build():
    clay, cover, lead, wood, red = [Mesh() for _ in range(5)]

    def slope(pos, width, lower, upper, steps, thickness, lip=True, hip=False):
        """u follows the eave, v increases downhill. Clip rolls to hips."""
        n = round(2*width/.245)
        us = span(-width, width, n)
        if hip:
            # Keep an exact section at the change of slope, where the side
            # and end faces meet the upper gable.
            side_n = round((width-cheek)/.245)
            us = (span(-width, -cheek, side_n)[:-1] +
                  span(-cheek, cheek, round(2*cheek/.245)) +
                  span(cheek, width, side_n)[1:])
        sections = []
        for u in us:
            top = [pos(u,v) for v in span(lower(u), upper(u), steps)]
            ring = top + [p-UP*thickness for p in reversed(top)]
            if (top[-1]-top[0]).cross(-UP).dot(pos(u+.001,upper(u))-top[-1]) < 0:
                ring.reverse()
            sections.append(ring)
        clay.loft(sections)
        if not lip:
            return
        for i,(a,b) in enumerate(zip(us, us[1:])):
            u = (a+b)/2
            path = [pos(u,v) for v in span(lower(u), upper(u), steps)]
            if hip and abs(u) < cheek:
                # Carry the same roll over both panels to avoid a false seam.
                path[:0] = [pos(u,v) for v in span(0,cut,9)[:-1]]
            cover.beam(path, .077, sides=8)
            for a0, b0 in zip(path[:-1], path[1:]):
                if (b0-a0).length > .21:
                    cover.beam([a0.lerp(b0,.83),a0.lerp(b0,.94)], .085, sides=8)
            e = path[-1]
            along = (e-path[-2]).normalized()
            cover.beam([e-along*.045,e+along*.099], .087, sides=10)
            lead.beam([e+along*.095,e+along*.112], .069, sides=10)
            cover.beam([e+along*.11,e+along*.12], .033, sides=8)
            if i%2 == 0:
                wood.beam([path[-2].lerp(e, -.15)-UP*thickness, e-UP*thickness], .105, .135)
        wood.beam([pos(u,upper(u))-UP*(thickness-.025) for u in us], .115, .145)

    def ridge(path, size):
        lead.beam([p+UP*size*.48 for p in path], size*.82, size)
        cover.beam([p+UP*size for p in path], size*.53, size*.22)
        lead.beam([p+UP*size*1.12 for p in path], size*.28, sides=8)

    # Hip and gable. The side and end surfaces share the curved hip exactly.
    end, edge, cut = 18.10, 8.65, 3.30
    cheek = end-edge+cut
    def height(v, u):
        rise = max(0, (u-cheek)/(edge-cut))**2
        return 13.125 - 1.02*v + .047*v*v + .54*rise*max(0,(v-cut)/(edge-cut))**3

    def drop(u):
        return max(0, abs(u)-cheek)

    for sign in (-1,1):
        def side(u, v):
            return Vector((u, sign*v, height(v, abs(u))))

        def face(u, v):
            return Vector((sign*(cheek+v-cut), u, height(v, cheek+abs(u)-cut)))

        # Omit the ridge's upper triangle on the far side of each bargeboard.
        # Use a separate rectangular panel above the knee.
        slope(side, cheek, lambda u: 0, lambda u: cut, 9, .23, False)
        slope(side, end-.035, lambda u: cut+drop(u), lambda u: edge, 13, .29, hip=True)
        slope(face, edge-.035, lambda u: max(abs(u),cut), lambda u: edge, 13, .29)
        # Raised corner support beneath the curved soffit.
        for panel, reach, depth in ((side,16.95,7.50), (face,7.50,7.50)):
            sections = []
            for u in span(-reach, reach, 52):
                a, b = panel(u,depth-.15), panel(u,depth+.02)
                ring = [Vector((a.x,a.y,7.78)), Vector((b.x,b.y,7.78)), b-UP*.25, a-UP*.25]
                if (b-a).cross(UP).dot(panel(u+.01,depth)-a) < 0:
                    ring.reverse()
                sections.append(ring)
            wood.loft(sections)
        for s in (-1, 1):
            ridge([side(s*cheek, v) for v in span(0,cut,10)], .27)
            ridge([side(s*(cheek+v-cut), v) for v in span(cut,edge,16)], .28)
            for v in span(.14,cut-.1,14):
                p = side(s*cheek,v)-UP*.195
                # Rafter tails on the exposed gable fascia.
                wood.beam([p, p+Vector((s*.11,0,0))], .077, sides=8)
            red.beam([face(s*v, cut)-UP*(height(cut,cheek)-height(v,cheek)+.31)
                      for v in span(0,cut,10)], .25, .24)
        # Tightly boarded gable, with shallow battens over continuous backing.
        sill = height(cut,cheek)-.05
        red.beam([Vector((sign*(cheek-.11), y, sill)) for y in (-cut, cut)], .45, .20)
        cross = []
        for y in span(-cut+.05,cut-.05,58):
            p = Vector((sign*(cheek-.27), y, sill-.08))
            q = Vector((p.x, y, height(abs(y),cheek)-.025))
            dx = Vector((.09,0,0))
            cross.append([p+dx,p-dx,q-dx,q+dx])
        red.loft(cross)
        for y in span(-cut+.10,cut-.10,58):
            z1 = height(cut,cheek)-.15
            z2 = height(abs(y),cheek)-.13
            x = sign*(cheek-.22)
            red.beam([Vector((x-.075,y,(z1+z2)/2)), Vector((x+.075,y,(z1+z2)/2))],
                     .097, z2-z1)
        red.beam([Vector((sign*x, 0, 12.92)) for x in (cheek-.34, cheek+.14)], .21, .30)
        cover.beam([Vector((sign*x, 0, 13.30)) for x in (cheek-.11,cheek+.13)], .245, sides=12)
    ridge([Vector((x,0,13.125)) for x in (-cheek,cheek)], .43)

    # Deep east soffit above the recessed clerestory.
    wood.beam([Vector((x,0,7.826)) for x in (14.54,16.92)], 14.52, .092)
    for y in span(-4.25,4.25,18):
        wood.beam([Vector((x,y,7.768)) for x in (14.68,16.92)], .104, .106)

    # Four north/south side gables and two entrance gables.
    def gable(east, sign, center, half, back, front):
        def point(u,v,z):
            return Vector((v, center+u, z)) if east else Vector((center+u,sign*v,z))

        def top(t):
            return 7.64 - 1.21*t/half
        for s in (-1,1):
            def panel(u,v):
                return point(s*v,(front+back)/2+u,top(v))
            slope(panel, (front-back)/2, lambda u: 0, lambda u: half+.26, 4, .22)
            for depth in (back, front-.04):
                ridge([point(0,depth,top(0)), point(s*(half+.26),depth,top(half+.26))], .145)
            for u in span(.1,half+.2,10):
                lead.beam([point(s*u, v, top(u)-.135) for v in (front-.13,front+.1)], .073, sides=8)
        ridge([point(0,v,top(0)) for v in (back,front+.09)], .18)

    for s in (-1,1):
        for x in (-10.50,10.50):
            gable(False, s, x, 1.65, 7.51, 12.48)
        gable(True, 1, s*5.975, 1.525, 12.15, 17.13)

        def wing(u,v):
            return Vector((u, s*(7.49+v), 6.00-.615*v+.017*v*v))

        slope(wing, 8.87, lambda u: 0, lambda u: 5.25, 8, .205)
    slope(lambda u,v: Vector((14.69+v, u, 5.96-1.15*v+.077*v*v)),
          4.47, lambda u: 0, lambda u: 2.60, 6, .18)

    for part, name, color, rough in [
        (clay, 'pan', (.038,.044,.052), .55),
        (cover, 'roll', (.051,.060,.073), .41),
        (lead, 'ridge', (.069,.076,.083), .58),
        (red, 'board', (.31,.051,.033), .64),
        (wood, 'rafter', (.126,.027,.016), .67),
    ]:
        part.emit(name, material(name,color,rough))

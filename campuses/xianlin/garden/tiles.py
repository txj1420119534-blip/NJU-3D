"""Profiled Jiangnan roof surfaces. All coordinates in metres, eave to ridge."""
from math import ceil, cos, sin, tau
import numpy as np

ROOF = 'grit_282933'
CAP = 'grit_393940'
EDGE = 'grit_55545a'
LIME = 'grit_cfc7b7'
WOOD = 'tint_452629'


def path(g, mat, nodes, radius, n=6, taper=1.):
    """Adjacent round mouldings. The last node can be a pointed finial."""
    nseg = len(nodes) - 1
    sizes = np.linspace(radius, radius*taper, nseg+1)
    for j, (a, b) in enumerate(zip(nodes, nodes[1:])):
        g.tube(mat, a, b, sizes[j], sizes[j+1], n=n)


def grid(g, mat, nodes, smooth=True, *, invert=False):
    """Connect adjacent samples with positive XY orientation, no zero-area apex."""
    h, w = nodes.shape[:2]
    i = np.arange(h*w).reshape(h, w)[:-1, :-1].ravel()
    triangles = np.stack((np.stack([i, i+1, i+w], axis=-1),
                          np.stack([i+1, i+1+w, i+w], axis=-1)), axis=1).reshape(-1, 3)
    verts = nodes.reshape(-1, 3)
    a, b, c = np.moveaxis(verts[triangles], 1, 0)
    cross = np.cross(b-a, c-a)
    if (np.sum(cross[:, 2]) < 0)!=invert:
        triangles = triangles[:, ::-1]
    keep = np.einsum('ij,ij->i', cross, cross) > 6.e-12
    g.batch(mat, verts, triangles[keep], smooth)


def panel(g, surf, width, run, pitch=.193, fancy=False):
    """A swept backing, rounded overlapping covers and a lobed drip edge.

    'surf(u,v)' maps vectors in [0,1]^2 to world or local xyz. Along the
    edge u indexes tile bays. v=0 is the gutter, v=1 the crest. This keeps
    the caps over skewed gallery bays and hips even at changes of direction.
    """
    n = max(3, round(width / pitch))
    m = max(5, ceil(run/.34))
    u = np.linspace(0., 1., n+1)
    v = np.linspace(0., 1., m+1)
    v[np.argmin(abs(v-.455))] = .455
    backing = surf(u[None, :], v[:, None])
    grid(g, ROOF, backing)
    grid(g, WOOD, backing - (0., 0., .125), False, invert=True)
    # Curved tile caps. Fold a semicircle into each tile joint and adapt its
    # width towards a hip ridge. At a pointed roof keep the apex under the cap.
    k = 6 if fancy else 4
    t = np.linspace(0, np.pi, k+1)
    s = .215*np.cos(t)/n
    ucap = (u[1:-1, None]+s).ravel()[None, :]
    vcap = v[:, None]
    tops = surf(ucap, vcap).reshape(m+1, n-1, k+1, 3)
    tops[:, :, :, 2] += .002+.039*np.sin(t)
    j, i, a = np.indices((m, n-1, k))
    start = ((j*(n-1)+i)*(k+1)+a).ravel()
    jump = (n-1)*(k+1)
    f = np.stack([start, start+1, start+jump], axis=-1)
    ff = np.stack([start+1, start+jump+1, start+jump], axis=-1)
    f = np.concatenate((f, ff))
    verts = tops.reshape(-1, 3)
    a, b, c = np.moveaxis(verts[f], 1, 0)
    cross = np.cross(b-a, c-a)
    g.batch(CAP, verts, f[:, ::-1] if np.sum(cross[:, 2]) < 0 else f, True)
    # Front course. End cuts, pale mortar fillets and shadowed timber beam.
    edge = backing[0]
    e = surf(u, .034)
    for i in range(n):
        a, b = edge[i], edge[i+1]
        p, q = e[i], e[i+1]
        g.bar(WOOD, p-(0, 0, .118), q-(0, 0, .118), .14, .16)
        normal = np.array(p)-np.array(a)
        normal[2] = 0.
        normal /= max(np.linalg.norm(normal), 1.e-6)
        if not fancy:
            g.bar(EDGE, a-(0, 0, .052), b-(0, 0, .052), .072, .099)
            g.bar(LIME, a-(0, 0, .088), b-(0, 0, .088), .079, .016)
            continue
        # Every tile on the main facade has a deep scallop, as in raw014.
        top = surf((i+np.linspace(0, 1, 7))/n, 0.)
        pale = top-.079*normal
        pale[:, 2] -= .024+.111*np.sin(np.linspace(0, np.pi, 7))**.54
        grid(g, ROOF, np.stack((pale+.003*normal, top-.073*normal, top+.013*normal)), False)
        path(g, LIME, pale, .0167, n=6)
        g.tube(EDGE, a-.087*normal, a+.048*normal, .045, n=9)
        g.tube('grit_8f8777', a-.088*normal, a-.086*normal, .022, n=7)
    # Overlapping horizontal courses read at bird's eye distance.
    s = np.linspace(0, 1, max(4, ceil(width/.37))+1)
    for j in range(1, m):
        row = surf(s, j/m)
        for a, b in zip(row, row[1:]):
            g.bar('grit_202127', a+(0, 0, .007), b+(0, 0, .007), .019, .008)


def stack(x, y, z):
    return np.stack(np.broadcast_arrays(x, y, z), axis=-1)


def crest(g, nodes, thick=.1, circles=False):
    nodes = np.array(nodes)
    path(g, ROOF, nodes, thick, n=8)
    path(g, LIME, nodes+(0, 0, thick*.84), thick*.29)
    path(g, EDGE, nodes+(0, 0, thick*1.2), thick*.34)
    if not circles:
        return
    # White plaster rings on both sides of the dark ridge.
    for i in range(1, len(nodes)-1, 2):
        dx, dy, _ = nodes[i+1]-nodes[i-1]
        v = np.array([dx, dy, 0.])/max(np.hypot(dx, dy), 1.e-6)
        centre = nodes[i]+(0., 0., .015)
        t = np.linspace(0, tau, 9)
        for side in [-1., 1.]:
            base = centre+side*thick*np.array([-v[1], v[0], 0])
            path(g, LIME, [base+.066*v*cos(a)+(0., 0., .047*sin(a)) for a in t], .012, 5)


def ridge_end(g, p, dx, dy):
    """Small split hook at the top of a plastered gable."""
    x, y, z = p
    def pt(d, h):
        return x+dx*d, y+dy*d, z+h
    path(g, CAP, [pt(-.17, .04), pt(-.01, .145), pt(.044, .31), pt(.036, .39)],
         .079, 9, .42)
    path(g, LIME, [pt(-.21, .06), pt(-.08, .19), pt(.015, .39)], .02)
    g.sphere(EDGE, pt(.035, .32), (.07, .07, .08), 9, 5)


def hipped(g, eave, a, b, height, lift, upper, *, fancy=False):
    """歇山. A half gable above the hip; raised diagonals sweep to lifted tips.

    a,b denote half widths, upper is half of the short primary ridge.
    """
    split = .455
    def main(u, v, side):
        d = (1-v)**1.28
        w = upper+(a-upper)*np.maximum(0., 1-v/split)
        x = (2*u-1)*w
        curve = (np.abs(x)/a)**3.8*d
        return stack(x, side*b*(1-v)*(1+.042*curve), eave+height*v**1.68+lift*curve)
    def hip(u, v, sign):
        d = v*split
        return main_hip(sign*(a-(a-upper)*v), 2*u-1, d)
    def main_hip(x, u, d):
        curve = (np.abs(x)/a)**3.8*(1-d)**1.28
        bend = curve*(.37+.63*np.abs(u)**2.8)
        return stack(x, u*b*(1-d)*(1+.042*curve), eave+height*d**1.68+lift*bend)
    for s in (-1, 1):
        panel(g, lambda u, v: main(u, v, s), 2*a, b, .188, fancy)
        panel(g, lambda u, v: hip(u, v, s), 2*b, a-upper, .185, fancy)
        # Inset gable panel and twin edged barges.
        P = main(1 if s>0 else 0, split, -1)
        R = main(1 if s>0 else 0, split, 1)
        Q = np.array([s*upper, 0., eave+height])
        bottom = np.array([0., 0., -.31])
        g.poly('ivory', [P+bottom, R+bottom, Q])
        g.bar(WOOD, P+bottom, R+bottom, .16, .14)
        for t in (-1, 1):
            nodes = main(1 if s>0 else 0, np.linspace(1., split, 9), t)
            crest(g, nodes+(0, 0, .055), .073)
            # White plaster line along a curved black ornamental hip.
            wing = main(1 if s>0 else 0, np.linspace(split, 0., 13), t)
            wing[-3:, 2] += (.015, .084, .205)
            wing[-1, :2] += (s*.081, t*.081)
            crest(g, wing+(0, 0, .075), .092, fancy)
            if fancy:
                ridge_end(g, wing[1]+(0, 0, .068), s, t*.31)
        ridge_end(g, Q+(0., 0., .14), s, 0.)
    spine = np.linspace(-upper, upper, max(8, round(upper*10))+1)
    crest(g, stack(spine, 0., eave+height+.097+.058*(spine/upper)**4), .111, fancy)


def finial(g, x, y, z, h, crane):
    """Octagonal lantern finial. A single standing crane at the eastern point."""
    steps = [(.0, .218), (.057, .217), (.131, .137), (.204, .119), (.259, .183),
             (.472, .183), (.512, .167), (.578, .091)]
    for i, ((a, u), (b, v)) in enumerate(zip(steps, steps[1:])):
        g.tube('brass_old' if i in (0, 2, 5) else EDGE,
               (x, y, z+a), (x, y, z+b), u, v, 6)
    if not crane:
        g.tube('bronze', (x, y, z+.55), (x, y, z+h), .016, .01)
        return
    # This ornament is clearly visible at 303 s in 357501. The splayed
    # tail, lifted head and both slender legs stand clear of the ridge.
    for k in range(6):
        t = (k+.5)*tau/6
        u, v = x+.158*cos(t), y+.158*sin(t)
        g.sphere('brass_old', (u, v, z+.369), (.041, .042, .078), 8, 5)
    for sign in (-1, 1):
        yy = y+.037*sign
        path(g, 'brass_old', [(x+.011*sign, yy, z+.522), (x+.052, yy, z+.76),
                              (x+.019*sign, yy, z+.897)], .0116, 7)
        g.sphere('bronze', (x+.047, yy, z+.756), (.02, .017, .018), 8, 4)
        g.bar('bronze', (x-.049, yy, z+.54), (x+.044, yy, z+.54), .021)
    g.sphere('brass_old', (x+.023, y, z+.926), (.153, .069, .091), 14, 8)
    for sign in (-1, 1):
        g.sphere('brass_old', (x+.065, y+.05*sign, z+.931), (.132, .027, .061), 14, 8)
        for i in range(5):
            start = x+.024, y+.073*sign, z+.962-i*.014
            end = x+.247-i*.009, y+.018*sign, z+.938-i*.022
            g.tube('bronze', start, end, .018, .006, 6)
    neck = [(x-.053, y, z+.977), (x-.112, y, z+1.014),
            (x-.113, y, z+1.067), (x-.079, y, z+1.113),
            (x-.074, y, z+1.167), (x-.104, y, z+1.206)]
    path(g, 'brass_old', neck, .041, 9, .524)
    g.sphere('gilt', neck[-1], (.042, .034, .037), 9, 5)
    g.tube('bronze', (x-.114, y, z+1.219), (x-.228, y, z+1.257), .017, .003, n=7)


def pointed(g, corners, radius, eave, rise, lift, theta, *, fancy=False, crane=False):
    """攒尖. Corners rise individually above curved eaves. Curvature grows to apex."""
    def edge(i):
        return theta+tau*i/corners
    for i in range(corners):
        a, b = edge(i), edge(i+1)
        def surface(u, v):
            f = (1-v)**1.13
            # A short flat at the centre is hidden by the finial.
            size = radius*(.018+.982*f)*(1+.026*np.sin(np.pi*u))
            x = size*((1-u)*cos(a)+u*cos(b))
            y = size*((1-u)*sin(a)+u*sin(b))
            return stack(x, y, eave+rise*v**2.13+lift*abs(2*u-1)**2.64*f**2.65)
        panel(g, surface, 2*radius*sin(np.pi/corners), radius, .196, fancy)
        wing = surface(0, np.linspace(1, 0, 17))
        wing[-3:, 2] += (.02, .06, .18)
        crest(g, wing+(0., 0., .059), .079)
    finial(g, 0., 0., eave+rise+.045, .802, crane)


def saddle(g, a, b, left, right, eave, h=.68, *, fancy=False):
    """Mitred gallery bay. 'left' and 'right' are tangent offsets per metre of y."""
    def top(u, v, sign):
        y = sign*b*(1-v)
        x = (1-u)*(-a+y*left)+u*(a+y*right)
        return stack(x, y, eave+h*v**1.7)
    for s in (-1, 1):
        panel(g, lambda u, v: top(u, v, s), a*2., b, pitch=.215, fancy=fancy)
    g.tube(CAP, (-a, 0, eave+h+.025), (a, 0, eave+h+.025), .108, n=10)

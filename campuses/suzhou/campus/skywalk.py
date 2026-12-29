"""Nanyong links and the facades they pierce. Local X crosses the ridge.

See E1/E2 and completion photographs A13/A15/A19/A20, V around 200 s.
Calibrated transverse bays and the independently located east crossing.
Keep the opening schedule shared by the envelope and decks.
"""
from math import hypot
from facade import glazed, local, red_bays
from link_frame import LINKS, LEFT, RIGHT, HALF, SOFFIT, PARAPET, REVEAL, PITCH
from ridge_ends import recesses

EAST_CROSSING = 49.247


def portal(m, p, q, z, high):
    """A real opening with return reveals, two jambs and a recessed header."""
    length = hypot(q[0] - p[0], q[1] - p[1])
    clear = min(3.17, high - z - .21)
    for a, b in ((0, .125), (length - .125, length)):
        m.wall('anodized', local(p, q, a), local(p, q, b), z, z + clear, .36)
    m.wall('steel', p, q, z + clear, z + clear + .105, .384)
    m.wall('graphite', p, q, z + clear + .105, high, .203)
    m.wall('light', local(p, q, .28, .091), local(p, q, length - .28, .091),
           z + clear - .026, z + clear, .07)
    m.wall('alum', p, q, z + .001, z + .012, .32)


def envelope(m, a, b, levels, stories, doors, seed=0, glass_second=False, core=False):
    """Build bays up to each jamb and stop the sill there, including at roof."""
    length = hypot(b[0] - a[0], b[1] - a[1])
    for j in range(1, stories + 1):
        z = levels[j]
        intervals = []
        for level, cx, cy, width in doors:
            if j != level:
                continue
            r = hypot(cx - a[0], cy - a[1])
            intervals.append((max(.0, r - width / 2), min(length, r + width / 2)))
        pos = 0.
        end=length
        if a==(-13.25,-130.2) and b==(-13.25,-4.2) and j>=2:
            # north_front spans from the corner to the first link jamb.
            end=length-34.94
        for left, right in sorted(intervals) + [(end, end)]:
            if left - pos > .001:
                p = local(a, b, pos)
                q = local(a, b, left)
                if j == stories:
                    cap(m, p, q, z)
                elif left - pos < 1.3:
                    m.wall('bluebrick', p, q, z, levels[j + 1], .46)
                elif core and j >= 3:
                    glazed(m,p,q,z,levels[j+1]-.29,1.62,'clear','steel',cross=0)
                elif glass_second and j == 1:
                    glazed(m, p, q, z, levels[j + 1] - .35, 1.68, ('vision', 'jade', 'sky'),
                           'iron', cross=1)
                    m.wall('iron', p, q, levels[j + 1] - .35, levels[j + 1], .385)
                elif a[0]==b[0]==-13.25:
                    recesses(m,p,q,z,j-2,seed,True)
                else:
                    red_bays(m, p, q, z, 1, 2.76, levels[j + 1] - z, .69,
                             seed=seed + j * 7, cap=False, storey=j - 1, top_storey=stories - 2)
            if j < stories and right > left:
                p,q=local(a,b,left),local(a,b,right)
                if j==3 and ((core and length-right<.001) or right-left>6.):
                    # Meeting the return wall. Keep the corner under a
                    # shared header without a free-standing jamb on axis.
                    m.wall('charcoal',p,q,z+3.239,levels[j+1],.265)
                    m.wall('light',p,q,z+3.207,z+3.243,.057)
                else:
                    portal(m,p,q,z,levels[j+1])
            pos = right


def transversal(x, y, X, Y, side, levels, stories, m, seed):
    """Short ends opening onto the east gallery and the overpass."""
    if x==42 and Y==-22 and side==1:
        # The three courses turn the northeast corner. See north_front.
        return True
    if x<0 and y==-130.2 and side==0:
        # Continuous facade across the seam between the two west bars.
        return True
    if x<0 and Y==-4.2 and side==2:
        return True
    if x>0 and ((side==0 and y==-148) or (side==2 and Y==-22)):
        # The two broad gables span the seam between the teaching bars.
        if x<42:
            from ridge_ends import broad
            broad(m,side==2)
    elif x==18.2 and side==0 and y in (-40.,-112.):
        envelope(m,(x,y),(X,y),levels,stories,[(3,22.013,y,7.626)],seed,True)
    elif side == 0 and x == 42 and y == -76:
        envelope(m, (x, y), (X, y), levels, stories, [(2, EAST_CROSSING, y, 3.35)], seed, True)
    elif side == 2 and x == 42 and Y == -94:
        envelope(m, (X, Y), (x, Y), levels, stories, [(2, EAST_CROSSING, Y, 3.35)], seed, True)
    else:
        return False
    return True


def ridge_sides(s, f, g, levels):
    toward_west = [(j, -13.25, y, 3.6) for y, j in LINKS]
    toward_west += [(1, -13.25, -49.66, 3.3), (2, -13.25, -68.86, 3.15)]
    envelope(f, (-13.25, -130.2), (-13.25, -4.2), levels, 5, toward_west, glass_second=True)
    for i in range(4):
        start = -22. - 36 * i
        doors = [(3,18.2,start-9.,3.37),(4,18.2,start-9.,3.37)]
        if i==1:
            doors += [(1, 18.2, -73.98, 2.95), (2, 18.2, -60.17, 3.55),
                      (2, 18.2, -73.98, 2.95)]
        if i==2:
            doors += [(1, 18.2, -96.58, 2.86), (2, 18.2, -96.58, 2.86)]
        if i==3:
            doors += [(1,18.2,-132.51,3.34)]
        if i in (0,2):
            doors.append((3,18.2,start-17.09,1.82))
        envelope(f,(18.2,start),(18.2,start-18),levels,5,doors,i,True,True)
        glazed(g,(18.2,start),(18.2,start-18),.03,5.14,1.5,'vision','iron')
    # Entrance to the outer east wing from each planted court.
    for station in (-49., -121.):
        for a, b in ((station + 9, station + 1.61), (station - 1.61, station - 9)):
            glazed(g, (42, a), (42, b), .03, 5.08, 1.51, 'jade', 'charcoal')
        portal(g, (42, station + 1.61), (42, station - 1.61), .0, 5.11)


def glass_corridor(m, a, b, z, width=4.25):
    """Exterior mullions, inner fall guard, light trough and visible soffit."""
    L = hypot(b[0] - a[0], b[1] - a[1])
    def point(u, v, h):
        return (*local(a, b, u, v), z + h)
    def strip(mat, lo, hi, d, offset=0):
        m.wall(mat, local(a, b, 0, offset), local(a, b, L, offset), z + lo, z + hi, d)
    strip('iron', -.46, -.086, width + .19)
    strip('walk', -.089, .022, width)
    strip('roof', 3.56, 3.924, width + .18)
    strip('pearl', 3.427, 3.56, width)
    for side in (-1, 1):
        edge = side * width / 2
        p, q = local(a, b, 0, edge), local(a, b, L, edge)
        glazed(m, p, q, .026 + z, 3.52 + z, 1.51, 'clear', 'iron', cross=0, mull=.085)
        strip('graphite', -.017, .409, .06, edge + side * .048)
        strip('vision', 2.916, 3.54, .061, edge + side * .048)
        for h in (.44, 2.93):
            strip('iron', h, h + .048, .112, edge)
        m.rail(point(.14, edge * .89, .027), point(L - .14, edge * .89, .027),
               1.07, 1.58, mat='steel')
        strip('light', 3.395, 3.431, .093, edge * .79)
        strip('grey_tile', .022, .028, .228, edge * .87)
    for i in range(1, round(L / 2)):
        r = i * L / round(L / 2)
        for h in (-.462, 3.42):
            m.beam('steel', point(r, -width / 2, h), point(r, width / 2, h), .024, .012)
    for i in range(1, round(L / 3.0)):
        r = i * L / round(L / 3.0)
        m.cylinder('light', *local(a, b, r), z + 3.38, z + 3.43, .116, 12)


def cap(m,p,q,z):
    """Two stone courses and a projecting silver coping."""
    m.wall('bluebrick',p,q,z,z+1.474,.482)
    m.wall('iron',p,q,z+1.474,z+1.538,.494)
    m.wall('alum',p,q,z+1.538,z+1.61,.563)


def two_low(m,a,b,levels,seed):
    lab=((a[1]==b[1] and a[1] in (-76.,-94.,-130.) and min(a[0],b[0])>0) or
         (a[0]==b[0]==59.7 and max(a[1],b[1])<=-94.))
    glazed(m,a,b,5.25,9.14,1.53,'clear' if lab else ('graphite','vision','jade'),'iron')
    m.wall('coalbrick',a,b,9.14,9.52,.532)
    for j in range(3):
        recesses(m,a,b,levels[j+2],j,seed)
    cap(m,a,b,levels[-1])


def crossing(m,y,z):
    """The exposed part of a level-four bridge, measured in A19.

    Keep the two coping lines, mullion positions and soffit on the actual
    exterior coordinates used for the independent in-frame check.
    """
    L,R,D=LEFT,RIGHT,HALF
    top,bottom=z+PARAPET,z-SOFFIT
    m.slab('charcoal',L,y-D,R,y+D,bottom,z-.078)
    m.slab('walk',L,y-D+.031,R,y+D-.031,z-.078,z+.019)
    m.slab('roof',L,y-D,R,y+D,top-.242,top-.055)
    m.slab('iron',L,y-D,R,y+D,top-.055,top)
    m.slab('cloud',L,y-D+.072,R,y+D-.072,z+3.143,z+3.276)
    for side in (-1,1):
        def band(mat,lo,hi,d=.036,t=0):
            a=y+side*(D-t)
            m.slab(mat,L,a,R,a-side*d,z+lo,z+hi)
        band('steel',-.069,.063,.085,.018)
        band('graphite',.063,.546,.034,.013)
        band('vision',3.247,PARAPET-.06,.039,.009)
        band('clear',.544,3.251,.023,.045)
        for h in (.512,.864,1.632,3.219,PARAPET-.108):
            band('iron',h,h+.052,.143,.02)
        for x in (L+.012,R-.36):
            m.slab('anodized',x,y+side*(D-.2),x+.348,y+D*side,z-.184,top-.018)
        # Fifteen regular bays. The two smaller end panes meet the reveals.
        for k in range(16):
            x=L+REVEAL+k*PITCH
            m.slab('charcoal',x,y+side*(D-.15),x+.048,y+side*D,bottom+.093,top-.015)
            m.slab('alum',x+.027,y+side*(D-.16),x+.064,y+side*(D-.13),z+.116,z+3.171)
            if k%3==1 and k<15:
                # Tilt-out vent above the internal guard.
                m.beam('iron',(x,y+side*D,z+1.575),(x+PITCH,y+side*D,z+1.575),.057,.056)
        q=y+side*1.526
        m.rail((L+.272,q,z+.018),(R-.245,q,z+.018),1.17,1.651,glass=True)
        m.box('light',(L+R)*.5,q,z+3.116,R-L-.127,.057,.057)
        m.box('grey_tile',(L+R)*.5,y+side*1.24,z+.022,R-L,.201,.007)
    for i in range(16):
        x=L+(R-L)*(i+.5)/16
        m.beam('steel',(x,y-D+.051,bottom-.004),(x,y+D-.051,bottom-.004),.014,.012)
        m.box('steel',x,y,z+3.139,.013,3.01,.012)
        if i%2==0:m.cylinder('light',x,y,z+3.082,z+3.171,.132,16)


def links(s, levels):
    m=s.east('nanyong_bridges','南雍楼 | 东院三层过街廊')
    glass_corridor(m,(EAST_CROSSING,-94),(EAST_CROSSING,-76),9.52,3.86)
    m=s.east('ridge_links','南雍楼 | 四层南北跨脊玻璃桥')
    for y,level in LINKS:
        crossing(m,y,levels[level])
    s.meta['links']=[[y,levels[j]] for y,j in LINKS]
    from ridge_ends import gallery
    gallery(s,levels)

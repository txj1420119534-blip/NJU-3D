"""Cross-campus bridges and the two mapped lake walks, in the same height field."""
from math import atan2, ceil, cos, degrees, pi, sin
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cartography import SKY_ASSETS, width, load
from shoreline import BOARD_Z, WALL_X, WALL_Y, RETURN_X, timber_z
import promenade
from ground import Site, parser, PAVED, GULF, RIVER, water_z, write
from mesh import Mesh, vector, xy, lines, polygons


def sample(row, distances):
    """Piecewise-linear chord position plus a mitred normal at every vertex."""
    v = np.asarray(row.coords)
    directions = np.diff(v,axis=0)
    lengths = np.linalg.norm(directions,axis=1)
    axis = directions/lengths[:,None]
    stations = np.r_[0.,lengths.cumsum()]
    d = np.asarray(distances)
    i = np.clip(np.searchsorted(stations,d,'right')-1,0,len(axis)-1)
    pts = v[i]+(d-stations[i])[:,None]*axis[i]
    normals = axis[:,::-1]*[-1.,1.]
    tangent = np.repeat(normals[-1][None],len(d),axis=0)
    tangent[:] = normals[i]
    mask = (abs(stations[i]-d)<1.e-6) & (i>0)
    k = i[mask]
    avg = normals[k]+normals[k-1]
    tangent[mask] = avg/np.maximum(.8,np.sum(normals[k]*avg,axis=1)[:,None])
    return pts,tangent


def spaced(g, pitch):
    lengths = np.linalg.norm(np.diff(np.asarray(g.coords),axis=0),axis=1)
    out = [0.]
    for length in lengths:
        n = max(1,round(length/pitch))
        out.extend(np.linspace(out[-1],out[-1]+length,n+1)[1:].tolist())
    return np.array(out)


def ribbon(m, verts, d0, depth, mat):
    for i,(l,r) in enumerate(zip(verts[:-1],verts[1:])):
        top = np.array([l[0],r[0],r[1],l[1]])
        top[:,2] += d0
        bottom = top-[0.,0.,depth]
        m.poly(mat,np.vstack([bottom,top]),[(0,3,2,1),(4,5,6,7),(0,1,5,4),
                                           (1,2,6,5),(2,3,7,6),(3,0,4,7)])


def bridge(site, key, dst):
    m = Mesh()
    g = site.geo[key]
    span,w = g.length,width(site,key)
    foot = site.tags[key].get('highway')=='footway'
    library = key in ('w187478937','w187478938')
    jw = key in ('w164252642','w164252644','w164252647')
    # Grade each bank off the sampled approaches. A low crown drains the top.
    a,b = np.array(g.coords)[[0,-1]]
    h0,h1 = site.point(*a)+.10,site.point(*b)+.10
    rise = .078 if library else (.217 if foot else .154)

    def curve(dist):
        t = dist/span
        return (1.-t)*h0+t*h1+np.sin(pi*t)*rise

    st = spaced(g,.94)
    pts,n = sample(g,st)
    z = curve(st)
    verts = np.stack([np.column_stack([pts+sgn*w*.5*n,z]) for sgn in (-1,1)],axis=1)
    ribbon(m,verts,-.074,.438 if not foot else .312,'concrete')
    ribbon(m,verts,0.,.076,'paving_dark' if (library or jw or foot) else 'asphalt')
    p0,p1 = site.geo[key].coords[0],site.geo[key].coords[-1]
    span_pts = []
    for offset in [-1,1]:
        stations = spaced(g,1.42 if foot else 1.68)
        p,t = sample(g,stations)
        base = np.column_stack([p+t*(w/2-.113)*offset,curve(stations)])
        rail = .982 if foot else .866
        gates = []  # One junction: keep the continuous deck clear at the T.
        if key == 'w187478937' and offset == 1:
            for j in range(len(stations)-1):
                if stations[j] < 21.11 and stations[j+1]>16.77:
                    gates.append(j)
        for i,(l,r) in enumerate(zip(base[:-1],base[1:])):
            if i in gates:
                continue
            m.bar('lip',l+[0.,0.,.075],r+[0.,0.,.075],.251,.156)
            if not foot:
                m.bar('granite',l+[0.,0.,.153],r+[0.,0.,.153],.254,.041)
            if library:
                # The white library bridges have two broad rails between
                # square posts (421661 #10). Do not use the open steel bay.
                for dz in (.416,.805):
                    m.bar('ivory',l+[0.,0.,dz],r+[0.,0.,dz],.113,.106)
                m.box('stone',*l,.164,.169,.981)
                m.box('ivory',l[0],l[1],l[2]+.944,.181,.19,.061,taper=(.73,.73))
                continue
            for j in range(4):
                dz = [0.,0.,rail-j*.18]
                m.bar('alum' if j==0 else 'steel',l+dz,r+dz,.063 if j==0 else .022)
            if library or jw:
                for part in [.08,.22,.36,.5,.64,.78,.92]:
                    tap = l+(r-l)*part
                    m.bar('steel',tap+[0.,0.,.15],tap+[0.,0.,rail],.014,.019)
        for i,l in enumerate(base):
            if i in gates and (i-1 in gates or i==0):
                continue
            if i==len(base)-1 and i-1 in gates:
                continue
            x,y,z = l
            if library and i not in (0,len(base)-1):
                continue
            mat = 'post' if i%3==0 else 'alum'
            m.box(mat,x,y,z,.104,.114,rail)
            if i in (0,len(base)-1):
                m.box('granite',x,y,z-.22,.458,.464,.939)
                m.box('stone',x,y,z+.718,.51,.49,.085)
        span_pts += [base[0],base[-1]]
    for dpos in [span*.172,span*.828]:
        p,t = sample(g,[dpos])
        for f in (-.327,.327):
            u,v = p[0]+t[0]*w*f
            h = float(curve(dpos))-.278
            m.tube('concrete',(u,v,h-2.72),(u,v,h),.32,n=10)
        m.bar('concrete',(*(p[0]-t[0]*w*.438),h-.371),(*(p[0]+t[0]*w*.438),h-.371),.72,.39)
    # Approach slabs and gently feathered lips, including the last few
    # centimetres where the base way had a kerb.
    for sign,pt,u,h in [(-1,a,0.,h0),(1,b,g.length,h1)]:
        p,n = sample(g,[u])
        forward = n[0,::-1]*[1.,-1.]
        tip = pt+1.23*sign*forward
        end = site.point(*tip)+PAVED+.014
        verts = []
        for v,z in [(pt,h),(tip,end)]:
            verts.append([[*(v+l*n[0]*w*.497),z] for l in (-1,1)])
        ribbon(m,verts[::sign],.002,.234,'granite')
    inf = m.save(dst,'Span_'+key,'Bridges',note='water crossing · measured or class width')
    return dict(id=key,type='bridge',length_m=round(span,3),width_m=w,
                deck_z=[round(h0,3),round(h1,3)],rise_m=rise,triangles=inf['triangles'])


def walk(site, key, dst):
    """Timber boardwalk along the 2021–22 reworked lake. Keep the side link open."""
    g = site.geo[key]
    w,span = width(site,key),g.length
    secondary = key.endswith('71')
    join = sh.Point(site.geo['w1518652371'].coords[-1])
    join_s = g.project(join)
    m = Mesh()
    # Deck piles, caps and joists. The main walk also follows a section of land
    # on the southern edge of the basin.
    top = BOARD_Z
    support = spaced(g,2.84)
    pts,n = sample(g,support)
    for i,(p,normal) in enumerate(zip(pts,n)):
        for f in (-.351,.351):
            x,y = p+f*w*normal
            m.tube('steel',(x,y,-3.512),(x,y,top-.247),.112,.112,n=10)
            m.tube('concrete',(x,y,-3.57),(x,y,top-.524),.189,n=9)
        m.bar('steel',(*(p-w*.469*normal),top-.33),(*(p+w*.469*normal),top-.33),.23,.17)
        if i:
            for f in (-.39,0.,.39):
                m.bar('teak_old',(*(p+f*w*normal),top-.147),
                      (*(pts[i-1]+f*w*n[i-1]),top-.147),.16,.176)
    # Narrow joints, variable timber tones, fixings. Make a clean intersection
    # using the distance to the main centreline in the last metre of the spur.
    rng = np.random.default_rng(int(key[1:]))
    main = site.geo['w1518652372']
    st = spaced(g,.157)
    ctr,n = sample(g,st)
    edge = np.stack([ctr+s*n*w*.5 for s in [-1.,1.]],axis=1)
    # A single mitred vertex is not enough on a .15 m board. Interpolate
    # the two edge curves between turns so narrow bays never fold over.
    turns = np.r_[0.,np.linalg.norm(np.diff(np.array(g.coords),axis=0),axis=1).cumsum()]
    p,t = sample(g,turns)
    for j,f in enumerate((-.5,.5)):
        for k in range(2):
            edge[:,j,k] = np.interp(st,turns,(p+f*w*t)[:,k])
    for j,(l,r) in enumerate(zip(edge[:-1],edge[1:])):
        if secondary and st[j]>span-2.3 and main.distance(sh.Point(ctr[j]))<1.398:
            continue
        strip = np.stack([l*.986+r*.014,l*.014+r*.986])
        v = np.concatenate([strip,np.full((2,2,1),top)],axis=2)
        mat = rng.choice(('teak','teak_cool','teak_old','teak_cool','teak_old','teak_cool'))
        ribbon(m,v,.002 if secondary else 0.,.065,mat)
        if j%3==1:
            for sign in [-.39,.39]:
                x,y = (ctr[j+1]+ctr[j])*.5+n[j]*sign*w
                m.tube('steel',(x,y,top),(x,y,top+.004),.011,n=6)
    posts = spaced(g,1.48)
    p,n = sample(g,posts)
    fork = sh.Point(xy((0.,0.,9.88),*promenade.NORTH[0]))
    balcony = sh.Point(xy((0.,0.,9.88),*promenade.LOOKOUT[1]))
    branch = g.project(fork if secondary else balcony)
    for sign in (-1,1):
        line = p+sign*(w/2-.081)*n
        for j,(l,r) in enumerate(zip(line[:-1],line[1:])):
            if secondary and (posts[j+1]>span-1.29 or posts[j]<1.682):
                continue
            if sign<0 and posts[j+1]>branch-1.3 and posts[j]<branch+1.3:
                continue
            if not secondary:
                if posts[j]<join_s+1.31 and posts[j+1]>join_s-1.53 and sign<0:
                    continue
                if posts[j+1]>span-3.35:
                    continue
            # The high southern approach is a different build. No vertical
            # pickets in 486971 #23. A low stone ledge frames its dry edge.
            if not secondary and posts[j]>span-127.:
                tangent = vector(r-l)
                if sign<0:
                    if posts[j+1]>span-15. or posts[j+1]<span-105.:
                        continue
                    m.bar('paint_713f35',(*l,top-.126),(*r,top-.126),.084,.251)
                    promenade.rail(m,l,r,top,top,1,omit_last=True)
                else:
                    if posts[j+1]>span-11.:
                        continue
                    m.bar('granite',(*l,top-.032),(*r,top-.032),.442,.379)
                    m.bar('lip',(*(l+.01*tangent),top+.154),(*(r-.01*tangent),top+.154),.451,.052)
                continue
            # A face beam of stained timber, galvanised fascia and dark
            # metal balusters. Paired small rings appear just below the
            # handrail and over the low rail in the 2026 winter film.
            tangent = vector(r-l)
            side = sign * np.array([-tangent[1], tangent[0]])
            beam = side*.061
            m.bar('paint_713f35',(*(l+beam),top-.157),(*(r+beam),top-.157),.092,.274)
            m.bar('steel',(*(l+beam),top-.032),(*(r+beam),top-.032),.118,.034)
            for mat,h,wid,deep in [('steel',1.024,.091,.062),('frame',.927,.023,.032),
                                  ('frame',.171,.024,.031),('alum',.061,.069,.041)]:
                m.bar(mat,(*l,top+h),(*r,top+h),wid,deep)
            for f in np.arange(1,10)*.1:
                u = l+(r-l)*f
                m.bar('frame',(*u,top+.175),(*u,top+.943),.013)
                if int(round(10*f))%2:
                    for z0 in [.116,.965]:
                        # Annular steel scrolls, modelled as short hexagonal tubes.
                        centre = np.array([*u,top+z0])
                        points = [centre + np.array([*(tangent*.036*cos(t)),.039*sin(t)])
                                  for t in np.linspace(0,2*pi,9)]
                        for v0,v1 in zip(points,points[1:]):
                            m.bar('dark',v0,v1,.009)
            for u in (l,r) if j+2==len(line) else (l,):
                m.box('frame',*u,top-.212,.061,.074,1.249)
                m.box('steel',*u,top,.097,.116,.038)
                m.box('dark',*u,top+.905,.075,.087,.034)
                m.box('alum',*u,top+1.046,.093,.099,.018)
    if secondary:
        # The spur to the west runs into the lower walk, sideways.
        p = np.asarray(m.verts)
        keep = np.asarray(sh.get_coordinates(g))[:2]
        r = (p[:,:2]-keep[0])@vector(keep[1]-keep[0])
        p[r<1.695,2] -= .012
        m.verts = p.tolist()
        profile = [top]
    else:
        # Bend the structural geometry to the same graded profile as the
        # terrain. Cap heights, bolts and fixings retain their offsets.
        p = np.asarray(m.verts)
        stations = sh.line_locate_point(g,sh.points(p[:,:2]))
        p[:,2] += np.where(p[:,2]>-3.,timber_z(g,stations)-top,0.)
        m.verts = p.tolist()
        profile = [top,float(timber_z(g,g.length))]
    info = m.save(dst,'Shore_'+key,'LakeWalk',note='mapped centreline · timber structure and metal guardrail inferred from 2026 film')
    return dict(id=key,type='boardwalk',length_m=round(span,3),width_m=w,deck_z_range=profile,
                planks=len(st)-1,triangles=info['triangles'])


def raised(site,key,dst):
    # The northern crossing is already included in the teaching collection.
    # For the shorter connector join the east podium using two stair flights.
    p,q = np.asarray(site.geo[key].coords)[[0,-1]]
    yaw = degrees(atan2(*(q-p)[::-1]))
    w = float(np.linalg.norm(q-p))
    z = site.level['r2531861']
    m = Mesh((*p,yaw),z)
    m.box('concrete',w*.5,0.,3.711,w+.8,3.99,.489)
    for s in (-1,1):
        m.box('ivory',w*.5,s*1.96,4.162,w+.13,.123,.372)
        for x in np.linspace(.06,w,10):
            m.box('steel',x,1.922*s,4.2,.057,.061,1.097)
        for h in [4.64,4.87,5.08,5.3]:
            m.box('alum',w*.5,1.922*s,h,w,.065,.059)
        m.box('panel',w*.91,s*1.5,-.26,.52,.58,4.)
    for i in range(26):
        x = w+.171+.339*i
        h = (26-i)*4.2/26
        m.box('treads',x,0.,-.38,.347,3.91,h+.38)
    for y in (-1.872,0.,1.872):
        m.bar('steel',(w,y,5.21),(w+8.9,y,1.18),.074)
        for i in range(9):
            m.box('steel',w+i*1.05,y,4.14-.48*i,.05,.05,1.12)
    m.save(dst,'Span_'+key,'Bridges',note='teaching podium · approach inferred')
    return dict(id=key,type='teaching bridge',length_m=round(w,3),width_m=3.99,deck_z=round(z+4.2,4))


def quay(site,dst):
    # The canal uses a sloping water profile. Keep the masonry wet line
    # parallel to that profile. Do not wall in the entire natural lake bank.
    m = Mesh()
    water = sh.orient_polygons(site.geo[GULF].union(site.geo[RIVER]))
    total = 0.
    for poly in polygons(water):
        edge = poly.exterior
        for l,r in zip(edge.coords,edge.coords[1:]):
            d = np.subtract(r,l)
            length = np.linalg.norm(d)
            if length<.08:
                continue
            outward = np.array([d[1],-d[0]])/length
            count = ceil(length/1.493)
            p = np.linspace(l,r,count+1)
            toe = water_z(site.grid,*p.T)
            top = site.height(*p.T)+.064
            for i,(a,b) in enumerate(zip(p[:-1],p[1:])):
                x,y = xy((0.,0.,-9.88),*((a+b)*.5))
                if (y>52.1 or (x>72.72 and y>-48.) or
                        (RETURN_X-.05<x<WALL_X+.05 and WALL_Y-.04<y<69.1) or
                        (abs(x-RETURN_X)<.05 and -51.16<y<WALL_Y)):
                    continue
                aa,bb = a-outward*.022,b-outward*.022
                u,v = top[i],top[i+1]
                m.poly('quay',[(*aa,toe[i]-.48),(*aa,u),(*bb,v),(*bb,toe[i+1]-.48)])
                # Place the cap on the bank, with the arris extending over the face.
                a0 = a+outward*.114+vector(b-a)*.011
                b0 = b+outward*.114-vector(b-a)*.011
                m.bar('granite',(*a0,u-.049),(*b0,v-.049),.312,.148)
                total += length/count
                if (x<52 and x>-280) and (i%4 == 1):
                    p0 = (aa+bb)*.5-outward*.036
                    m.tube('dark',(*p0,u-.338),(*(p0-outward*.137),u-.351),.054,n=8)
    m.save(dst,'Quay_Coping','Banks',note='masonry under library and canal')
    return round(total,2)


if __name__ == '__main__':
    p = parser(__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--classroom',action='store_true',help='Use the detailed western ramp from the teaching group')
    args = p.parse_args()
    site = Site(args.vectors,args.library,args.landmarks,args.base)
    out = []
    for key in site.keys('bridge'):
        if key in SKY_ASSETS or (args.classroom and key=='w1518303612'):
            out.append(dict(id=key,type='linked teaching bridge',length_m=round(site.geo[key].length,3)))
            continue
        method = {'skywalk':raised,'deck':bridge,'boardwalk':walk}[site.items[key]['role']]
        out.append(method(site,key,args.output))
    promenade.build(site,args.output)
    data = dict(crossings=out,quay_m=quay(site,args.output))
    print('Spans',len(out),'quay',data['quay_m'])
    write(args.base/'crossings.json',data)

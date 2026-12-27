"""Keep the existing high-detail canopy. Fit limewash to its irregular bark."""
from collections import Counter
from math import sin, cos, tau
import json

import numpy as np
from scipy.spatial import cKDTree
import shapely as sh

from mesh import Mesh
from traffic import world, local, centre
from walk import column, HALF


def records(folder, name):
    with np.load(folder/(name+'.points.npz'),allow_pickle=False) as fh:
        return {k:fh[k] for k in sorted(fh.files)}


def vicinity(grove, street):
    trees = []
    for f in sorted(grove.glob('Grove_*.points.npz')):
        for k, q in records(grove,f.name.split('.')[0]).items():
            if not k.startswith('tree_'):
                continue
            u,v = local(q[:,:2]).T
            keep = (abs(u)<58.) & (v>-35.) & (v<404.)
            if np.any(keep):
                trees.append(q[keep,:2])
    props = [q[:,:2] for q in records(street,'Furniture').values()]
    return np.concatenate(trees),np.concatenate(props)


def bark_patch(nursery,name):
    # Work in the prototype frame. Use identical per-axis scales and Euler
    # rotations for the coating. A cylindrical sleeve would hide the flare.
    tags = json.loads((nursery/(name+'.json')).read_text())['materials']
    with np.load(nursery/(name+'.npz'),allow_pickle=False) as data:
        mask = np.asarray([tag in ('bark','trunk') for tag in tags])[data['mids']]
        # The first four tube spans in botany.wood are the low trunk.
        # Its separate rootlets stay dark at the soil line.
        faces = data['f'][mask]
        n = int(faces[0,2]-faces[0,0]-1)
        if n not in (8,14):
            raise ValueError('Unexpected tree strand topology')
        tri = data['v'][faces[:8*n]].astype(float)
    q = tri[(tri[:,:,2].min(1)<1.078) & (tri[:,:,2].max(1)>.033)]
    m = Mesh()
    for face in q:
        pts = face.copy()
        pts[:,:2] *= 1.023
        pts = list(pts)
        for sign,plane in ((1,.03),(-1,1.041)):
            out = []
            for a,b in zip(pts,pts[1:]+pts[:1]):
                da,db = sign*(a[2]-plane),sign*(b[2]-plane)
                if da>=0.:
                    out.append(a)
                if da*db < 0.:
                    out.append(a+(b-a)*da/(da-db))
            pts = out
        if len(pts)>2:
            m.poly('grit_bfbfae' if face[:,2].mean()<.245 else 'grit_d5d4c5',pts,smooth=True)
    if not m.faces:
        raise ValueError('Tree has no bark in limewash band '+name)
    return m


def limewash(groves, nursery, dst):
    m = Mesh()
    count = Counter()
    for k, pts in records(groves,'Grove_Avenue').items():
        p = local(pts[:,:2])
        chosen = (p[:,1] > 29.) & (p[:,1] < 322.) & (np.abs(p[:,0])<39.76)
        if not np.any(chosen):
            continue
        name = 'wash_'+k
        bark_patch(nursery,k).save(dst,name,'AvenueWalk',prototype=True)
        for row in pts[chosen]:
            m.instances[name].append(tuple(row))
        count[k] = int(chosen.sum())
    m.save(dst,'TrunkWash','AvenueWalk',note='Optional chalk residue on matched trunks; observed in winter')
    return dict(count)


def litter(dst, rng):
    # Low-density dry leaf remnants. No animated canopy cards on the road.
    for index in range(4):
        m = Mesh()
        for j in range(index+2):
            a = rng.uniform(0.,tau)
            x,y = rng.normal([0.,0.],[.087,.111])
            radial = np.array([cos(a),sin(a),0.])
            lateral = np.array([-sin(a),cos(a),0.])
            scale = rng.uniform(.045,.084)
            origin = np.array([x,y,.008+.0012*j])
            ring = [(.0,.0),(.13,-.52),(.27,-.33),(.56,-.58),(.59,-.19),
                    (1.02,.02),(.61,.21),(.78,.48),(.31,.37),(.09,.49)]
            vertices = [origin+scale*(u*radial+v*lateral+[0.,0.,.106*abs(v)]) for u,v in ring]
            vertices.append(origin+radial*.48*scale+[0.,0.,.004])
            tag = rng.choice(['grit_7d663d','grit_9a7f56','grit_878452','grit_827352'])
            m.poly(str(tag),vertices,[(i,(i+1)%10,10) for i in range(10)])
            m.bar('grit_74603d',origin-.24*scale*radial,origin+.65*scale*radial,.002)
        m.save(dst,'plane_litter_'+str(index),'AvenueWalk',prototype=True)


def plant(site,ground,asphalt,grass,trees,props,exclusion,dst):
    rng = np.random.default_rng(411)
    m = Mesh()
    nearest = cKDTree(np.vstack([trees,props]))
    protected = sh.union_all(exclusion).buffer(.351)
    turf = ground['lawns']
    sh.prepare(turf)
    sh.prepare(protected)
    litter(dst,rng)
    for side in (-1,1):
        f = centre(site,side)
        # Leave clear the actual transverse footways, isolated balls and
        # pockets at junctions. Low foliage is interrupted around the trunks.
        rows = np.arange(30.28,318.,.485)
        u,v = np.meshgrid(np.arange(.0,8.),rows)
        x = f(v) + side*(6.251 + u*.536 + rng.normal(0.,.066,u.shape))
        y = v+rng.uniform(-.209,.209,v.shape)
        other = u>5.
        x[other] = column(side,y[other])+side*(HALF+2.08+(u[other]-6)*.592)
        distance = np.min(abs(y[...,None] - [50.,71.45,128.03,139.6,149.68,202.51,
                                            256.51,264.77,286.11]),axis=2)
        potential = .47+.198*np.sin(.31*y+.57*side)+.171*np.sin(.103*y)
        potential += .16*(y<105.) - .144*other
        keep = (distance>3.46) & (rng.random(x.shape)<potential)
        pts = world(np.column_stack((x[keep],y[keep])))
        ok = sh.contains_xy(turf,*pts.T) & ~sh.contains_xy(protected,*pts.T)
        ok &= nearest.query(pts)[0]>.551
        pts = pts[ok]
        h = grass.height(*pts.T)
        for (xw,yw),(u,v),z in zip(pts,local(pts),h):
            if not np.isfinite(z):
                continue
            t = rng.uniform(0.,1.)
            shade = np.sin(v*.145+side)+np.sin(v*.412+u*.29)
            if t<.29:
                name = 'tufts_green' if t<.21 else 'grass_shade'
                dims = (.82,.87,rng.uniform(.66,.993))
            else:
                name = 'low_ruby' if shade>1.34 else 'low_green'
                if t>.964:
                    name = 'shrub_gloss'
                dims = (rng.uniform(.78,1.09),rng.uniform(.77,1.04),rng.uniform(.42,.781))
            m.instance(name,xw,yw,z-.021,rng.uniform(0.,tau),dims)
        # Small accumulations on the outer edges, away from the moving wheels.
        for y0 in np.arange(37.,323.,3.46):
            y = y0+rng.uniform(-1.24,1.24)
            n = rng.integers(2,8)
            v = rng.normal(y,.562,n)
            p = world(np.column_stack([f(v)+side*rng.uniform(3.19,3.721,n),v]))
            h = asphalt.height(*p.T)
            for (a,b),z in zip(p,h):
                if np.isfinite(z):
                    m.instance('plane_litter_'+str(rng.integers(4)),a,b,z-.001,
                               rng.uniform(0.,tau),rng.uniform(.793,1.35))
    m.save(dst,'AvenueUnderplanting','AvenueWalk')
    return {k:len(v) for k,v in m.instances.items()}

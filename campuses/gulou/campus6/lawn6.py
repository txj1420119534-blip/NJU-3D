"""Restitution of the grass court in the calibrated local North frame.

Subdivide the *same* triangles. Do not smooth existing grade or move a
library. The camera reads refer to rectilinear cube faces, not equirectangular
azimuths. They are independent of the original map and height fit.
"""
from pathlib import Path
import sys,json,math,hashlib
import numpy as np
import shapely as sh
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from contour import Ground
from crest6 import cast

A=.15872
T=np.array([[math.cos(A),-math.sin(A)],[math.sin(A),math.cos(A)]])
# VR59 f panel. Native uncropped edges of paving, not lawn shadows.
PAIRS=[(6240,4192,4408),(6740,4152,4428),(7048,4136,4440),
       (7676,4100,4460),(8204,4056,4472)]
# Independent comparison on the down face, coordinates / 448.
DOWN=[(27,216,241),(88,218,237),(143,214,235)]
# Heights are hypotheses for aiming, except for the two camera fits.
# First crossing vanishing line near y=7355 in f. Second in d.
CROSSES=[(4280,7356),(227,49)]


def read(f):
    return json.loads(f.read_text())


def solve(cam,x,y,ground,down=False):
    (cx,cy,cz,a,b,c,f),(w,h)=cam
    eye=np.array([cx,cy,cz])
    right=np.array([math.cos(a),-math.sin(a),0.])
    view=np.array([math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b)])
    up=np.cross(right,view)
    if down:
        # d top touches f bottom, including residual roll. Use the common
        # orientation at the optical centre of the cube, not a second PnP.
        p,q=x/224-1,1-y/224
        dr=p*math.cos(c)-math.sin(c)
        dh=-p*math.sin(c)-math.cos(c)
        direction=dr*right+dh*up+q*view
    else:
        p=(x-.5*w)/(w*f/36)
        q=(.5*h-y)/(w*f/36)
        direction=(p*math.cos(c)+q*math.sin(c))*right+(q*math.cos(c)-p*math.sin(c))*up+view
    pos=eye-direction*cz/direction[2]
    for i in range(9):
        z=ground.sample([T@pos[:2]])[0]
        pos=eye+direction*(z-cz)/direction[2]
    if abs(ground.sample([T@pos[:2]])[0]-pos[2])>.0006:
        raise ValueError('Bad inverse projection')
    if not down and np.linalg.norm(cast(*cam,[pos])[0]-[x,y])>.0001:
        raise ValueError('Ray mismatch')
    return pos


def readings(g,cam):
    rows=[]
    for panel,pairs in [('f',PAIRS),('d',DOWN)]:
        for y,u,v in pairs:
            pts=np.stack([solve(cam,x,y,g,panel=='d') for x in (u,v)])
            rows.append(dict(panel=panel,pixels=[u,v,y],points=np.round(pts,5).tolist(),
                       centre=np.round(pts.mean(0)[:2],4).tolist(),width=round(float(np.diff(pts[:,0])[0]),4)))
    for x,y in [(4054,6236),(4542,6240),*CROSSES]:
        down=y<448
        rows.append(dict(panel='d' if down else 'f',pixels=[x,y],
                 centre=np.round(solve(cam,x,y,g,down),4).tolist()))
    return rows


def drawing():
    extent=sh.box(-34.089,-76.876,30.377,-23.797)
    # Keep the inferred 05 masonry and foundation. Join the same first
    # tread with a short, eased flare under the canopy.
    left=[];right=[]
    for v in np.linspace(-23.72,-27.66,18):
        u=np.clip((-v-23.817)/3.74,0.,1.)
        u=u*u*(3-2*u)
        centre=-1.4+1.13*u
        width=1.9-.397*u
        left.append((centre-width,v))
        right.append((centre+width,v))
    for v,x in [(-42.,-.449),(-57.,-.643),(-71.,-.699),(-79.,-.797)]:
        left.append((x-1.501,v));right.append((x+1.501,v))
    pieces=[sh.Polygon(left+right[::-1]),sh.box(-37,-80,-33.12,-19),sh.box(29.353,-80,33,-19),
            sh.box(-37,-80,34,-75.435)]
    for x in [-46.09,-60.43]:
        pieces.append(sh.box(-37,x-1.454,34,x+1.454))
    # Quarter-rounds at the two crossings and side junctions in VR59.
    path=sh.union_all(pieces).buffer(.857,quad_segs=7).buffer(-.857,quad_segs=7)
    tiles=path.intersection(extent)
    rim=path.buffer(.142,quad_segs=3).difference(path).intersection(extent)
    field=extent.difference(sh.union(tiles,rim))
    # Keep all curb intercepts on the edge of the patch. The outside
    # triangles must contain those vertices too, even on a straight edge.
    boundary=sh.union_all([tiles,rim,field])
    if sh.symmetric_difference(boundary,extent).area>1.e-9:raise ValueError('Court border')
    return boundary,dict(walk=tiles,rim=rim,lawn=field)


def test_edges(f,rim):
    ab=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    ix=np.minimum(*ab.T)*1000000+np.maximum(*ab.T)
    a,n=np.unique(ix,return_counts=True)
    b=np.asarray(rim,dtype='int64')
    outer=np.sort(np.minimum(*b.T)*1000000+np.maximum(*b.T))
    if max(n)>2 or np.any(n<1) or not np.array_equal(a[n==1],outer):
        extra=np.setdiff1d(a[n==1],outer)
        raise ValueError(('New open edges',np.sum(n==1),len(outer),n.max(),extra[:4]))
    return int(len(outer))


def pieces(p):
    if p.is_empty:return
    if p.geom_type=='Polygon':
        if p.area>1.e-13:yield p
    elif hasattr(p,'geoms'):
        for q in p.geoms:yield from pieces(q)


def inlay(s,extent,paint):
    """Node the new curb lines and the original TIN in plan, then lift the
    constrained triangles on the original planes. Keep untouched vertices.
    """
    v=np.array(s['vertices'])
    f=np.array(s['faces'])
    indices=np.array(s['index'])
    uv=v[:,:2]@T
    hulls=sh.polygons(uv[f])
    areas=sh.area(hulls)
    hit=sh.intersects(hulls,extent)
    lut={tuple(x):i for i,x in enumerate(np.round(uv,7))}
    if len(lut)!=len(uv):raise ValueError('Coincident survey marks')
    labels=s['materials']
    new=[];colours=[];added=[]
    before={k:0. for k in labels}
    for j in np.flatnonzero(hit):
        tri=f[j]
        p=hulls[j]
        before[labels[indices[j]]]+=p.intersection(extent).area
        splits=[(labels[indices[j]],p.difference(extent))]
        splits.extend((key,p.intersection(what)) for key,what in paint.items())
        a,b,c=uv[tri]
        za,zb,zc=v[tri,2]
        dz=np.linalg.solve(np.array([b-a,c-a]),[zb-za,zc-za])
        def reg(pair):
            u=tuple(np.round(pair,7))
            if u not in lut:
                lut[u]=len(v)+len(added)
                added.append([*(T@pair),za+dz@(np.asarray(pair)-a)])
            return lut[u]
        for material,region in splits:
            for face in pieces(region):
                for part in sh.constrained_delaunay_triangles(face).geoms:
                    ids=[reg(pt) for pt in list(part.exterior.coords)[:3]]
                    if len(set(ids))<3:continue
                    new.append(ids)
                    colours.append(labels.index(material))
    start=(~hit).sum()
    vertices=np.vstack((v,added))
    faces=np.vstack((f[~hit],new))
    tags=np.r_[indices[~hit],colours].astype(int)
    def ar(coords):
        a,b,c=coords[faces,:2].transpose(1,0,2)
        return .5*((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]))
    sign=ar(vertices)
    faces[sign<0]=faces[sign<0,::-1]
    area=ar(vertices)
    approx=ar(vertices.astype('f').astype(float))
    if np.any(approx<=0) or np.any(area<=1.e-11):
        raise ValueError(('Precision',float(approx.min()),np.flatnonzero(approx<=0)[:7]))
    diff=abs(float(area.sum()-areas.sum()))
    if diff>.00001:raise ValueError(('Coverage',diff))
    if not np.array_equal(vertices[:len(v)],v):raise ValueError('Moved original vertices')
    rim=test_edges(faces,s['rim'])
    changes=dict(previous=len(f),after=len(faces),kept=int(start),new_vertices=len(added),
                 vertices=len(vertices),rim=rim,area_difference_m2=diff,min_area_m2=float(approx[start:].min()),
                 before_m2={k:round(x,4) for k,x in before.items() if x>0},
                 materials_m2={k:round(x.area,4) for k,x in paint.items()})
    s.update(vertices=vertices.tolist(),faces=faces.tolist(),index=tags.tolist())
    return changes


def prepare(metric,calibration,out):
    out.mkdir(exist_ok=False,parents=True)
    raw=read(metric)
    # inlay replaces the material list and the face list on the dictionary.
    # Keep the original indices paired with the original search tree.
    g=Ground({'surface':raw['surface'].copy()})
    cam=read(calibration)['cameras']['vr59']
    rays=readings(g,cam)
    region,layers=drawing()
    stats=inlay(raw['surface'],region,layers)
    print(stats,flush=True)
    ng=Ground(raw)
    a=np.random.default_rng(596).uniform([-33,-76],[30,-20],(25000,2))@T.T
    delta=float(np.max(np.abs(ng.sample(a)-g.sample(a))))
    if delta>.000005:raise ValueError(('Grade',delta))
    stats.update(grade_probes=len(a),max_grade_error_m=delta)
    report0=check_plan(g,ng,rays)
    report=dict(reference='VR59',measurements=rays,mesh=stats,
                paving_width=report0,basis_sha256=hashlib.sha256(metric.read_bytes()).hexdigest())
    raw['report']['court06']=stats
    for tag,obj in [('metric',raw),('court',report)]:
        with (out/f'{tag}.json').open('x') as f:
            json.dump(obj,f,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    print('Readings',[(r['centre'][:2],r.get('width')) for r in rays],flush=True)


def check_plan(old,new,marks):
    """Width residuals include the two rounded corners in the down panel."""
    data=[]
    for m in marks[:8]:
        x,y=m['centre']
        sample=np.linspace(-5,4,3601)
        p=np.c_[sample,np.full(len(sample),y)]@T.T
        row=dict(panel=m['panel'],station=y,reference=x,estimate=m['width'])
        for code,g in [('old',old),('new',new)]:
            w,ids=g.sample(p,True)
            s=g.surface
            line=sample[np.array(s['index'])[ids]==s['materials'].index('walk')]
            if len(line) and min(line)>-5 and max(line)<4 and max(line)-min(line)<5:
                if np.any(np.diff(line)>.003):raise ValueError(('Disjoint paths',y))
                c=round(float(.5*(min(line)+max(line))),4)
                row[code]=dict(centre=c,width=round(float(max(line)-min(line)),4),
                               offset=round(abs(c-x),4))
        data.append(row)
    if sum('old' in r for r in data)<6 or not all('new' in r for r in data):
        raise ValueError(('Incomplete court section',data))
    return data


if __name__=='__main__':prepare(*map(Path,sys.argv[1:]))

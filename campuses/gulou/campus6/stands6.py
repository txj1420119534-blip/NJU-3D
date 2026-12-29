"""Reconstruct small assemblies along Zhongda Road from campus VR25 and VR35.
Layouts indicate typical use, not fixed vehicle positions. The 2022 city grid
and the surveyed 06 road are authoritative for siting and grade.
"""
import json,math,sys
from pathlib import Path
from random import Random
import numpy as np
import shapely as sh
sys.path.insert(0,str(Path(__file__).resolve().parent))
from avenues import BOULEVARD,Ground,paved_mesh,frame,surface,foot
from travelling6 import digest


def read(f):return json.loads(f.read_text())
def box(o,a,hx,hy):
    x,w=frame([*o,a])
    return sh.Polygon(x([(u*hx,v*hy) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]))


def prepare(src,stock,out):
    out.mkdir(exist_ok=False)
    raw=read(src/'metric.json')
    terrain=Ground(raw)
    street=read(src/'garden.json')
    X,V=frame(BOULEVARD)
    tree=[]
    for k,rec in read(stock/'plants.json').items():
        planted=street['transplant'].get(k,{}).get('xyz',rec['at'])
        tree.append(planted[:2])
    tree.extend([v['xyz'][:2] for v in read(src/'beds.json')['trees']])
    lamps=street['lamps']['after']
    green=sh.MultiPoint(tree)
    lights=sh.MultiPoint(lamps)
    building=sh.union_all([foot(b) for b in raw['buildings']])
    curb=sh.multilinestrings(np.asarray([line for k in street['kerbs'].values()
                    for line in k]).reshape(-1,2,3)[:,:,:2])
    path=surface(terrain,'walk')
    roads=surface(terrain,'asphalt')
    def poly(k):
        pts=np.array(street['surfaces'][k]['points']).reshape(-1,3,3)[:,:,:2]
        return sh.union_all(sh.polygons(pts))
    lane=poly('service')
    carriage=roads.union(poly('asphalt'))
    inventory=[]
    # The library front platform is 14.02 m clear in the portal register.
    # VR35R shows darker grey stripes running parallel with the facade.
    library=next(o for o in street['inventory'] if o['way']==88778617)
    if abs(library['width']-14.021)>.002:raise ValueError('Library entrance')
    court=box(X([16.573,57.156]),BOULEVARD[2],4.87,6.77)
    court=court.difference(green.buffer(.774)).difference(lights.buffer(.24))
    if court.intersection(building).area>.001:raise ValueError('Facade clearance')
    court=court.difference(lane)
    stripes=sh.union_all([box(X([12.253+i*1.326,57.156]),BOULEVARD[2],.131,7.1) for i in range(8)])
    parts={'pad_rib':court.intersection(stripes),'pad_main':court.difference(stripes)}
    geom={k:paved_mesh(terrain,p,.0248) for k,p in parts.items()}
    if sum(abs(g['area']-g['planned']) for g in geom.values())>.12:raise ValueError('Plaza clipping')
    anchors=[]
    distances=[]
    rng=Random(193605)
    # Radius includes handlebar tips and a small allowance for brake cables.
    def add(name,p,a,where):
        angle=BOULEVARD[2]+a
        x=X(p)
        cycle=name.startswith('cycle')
        r,d=(.887,.305) if cycle else (.877,.327) if name=='seat' else (.251,.252)
        footprint=box(x,angle,r,d)
        # Footings are allowed in soil, tyres only on a hard path.
        if cycle:
            route=lane if where.startswith('VR25') else path
            if not route.buffer(.012).contains(footprint):return 'pavement'
        if footprint.distance(green)<.396:return 'plant'
        if footprint.distance(lights)<.419:return 'lamp'
        if footprint.distance(curb)<.063:return 'edge'
        if footprint.distance(building)<.302:return 'facade'
        if footprint.distance(carriage)<.631:return 'traffic'
        if any(footprint.distance(q)<.084 for q in anchors):return 'prior'
        anchors.append(footprint)
        distances.append([footprint.distance(t) for t in (green,lights,curb,building,carriage)])
        along=np.array([math.cos(angle),math.sin(angle)])
        across=along[::-1]*[-1.,1.]
        loc=np.array([x,x-.535*along,x+.535*along,x-.173*across,x+.173*across])
        inventory.append(dict(type=name,source=where,uv=np.round(p,5).tolist(),rotation=angle,supports=loc.tolist()))
        return ''
    # Front wheels face away from the travel lane. Several groups instead
    # of a continuous wall. The front edge of VR25R extends to the east.
    parked=[
        ('VR25R',1,[151.34,152.22,153.07,154.,155.01,156.03,158.97,159.98,161.,162.03,163.48]),
        ('VR25L',-1,[152.76,153.91,158.21,159.36,177.1,178.27]),
        ('VR35R',1,[41.82,42.78,43.73,44.725,45.993,46.951,47.935,66.789,67.854,68.817,70.071,71.4,72.7]),
    ]
    skipped=[]
    for source,sign,values in parked:
        for j,y in enumerate(values):
            centre=float(np.interp(y,[0.,11.,62.4,84.7,143.,192.3],[0.,0.,-.8,-.8,-.8,-.6]))
            u=centre+sign*11.322 if source[:4]=='VR25' else 21.05
            bike=rng.choices(range(8),[2,3,4,2,1,2,1,1])[0]
            for k in range(7):
                e=add(f'cycle{bike}',[u+rng.uniform(-.057,.057),y+rng.uniform(-.088,.088)],
                     (math.pi if sign<0 else 0.)+rng.uniform(-.165,.131),source)
                if not e:break
            if e:skipped.append((source,y,e))
    for u,v in [(15.4,49.64),(13.59,64.91),(8.952,164.38),(-10.587,172.465),
                (11.39,88.53),(-12.899,59.757)]:
        e=add('bin',[u,v],math.pi*.5,'VR35R' if abs(v-57)<15 else 'VR25R · use study')
        if e:skipped.append(('bin',v,e))
    for u,v in [(-14.221,47.166),(-14.21,88.95),(-14.363,134.394),
                (12.965,95.74),(12.862,118.35),(12.998,152.1)]:
        e=add('seat',[u,v],math.pi*(.5 if u<0 else -.5),'VR50B · use study')
        if e:skipped.append(('seat',v,e))
    print('omitted',skipped,flush=True)
    if sum(i['type'].startswith('cycle') for i in inventory)<12:raise ValueError('Not enough clear paving')
    points=np.array([r.pop('supports') for r in inventory]).reshape(-1,2)
    h=terrain.sample(points)
    dz=np.zeros(len(h))
    for shape,offset in ((lane,.016),(court,.0248),(poly('apron'),.018)):
        mask=sh.intersects_xy(shape,*points.T)
        dz[mask]=np.maximum(offset,dz[mask])
    sw=(h+dz).reshape(-1,5)
    contacts=[]
    for i,(r,zs) in enumerate(zip(inventory,sw)):
        p=points[i*5]
        if r['type'].startswith('cycle'):
            grade=(zs[2]-zs[1])/1.07
            tilt=-math.atan(grade)
            height=(zs[2]+zs[1])*.5-.00049
            rotation=[0.,tilt,r['rotation']]
            contacts.extend(np.array([*xy,h0]).tolist() for xy,h0 in zip(points[i*5+1:i*5+3],zs[1:3]))
        else:
            rotation=[0.,0.,r['rotation']]
            height=zs[0]
        r['at']=[*p,height]
        r['euler']=rotation
        r['differences']=np.round(zs-zs[0],5).tolist()
    gaps=np.array([[a.distance(b) for b in anchors] for a in anchors])
    np.fill_diagonal(gaps,np.inf)
    stats=dict(clearance=dict(zip(['green','lamps','curb','footprint','carriage'],
                                   np.round(np.min(distances,axis=0),4).tolist())),
               item_gap_m=round(float(gaps.min()),4),bikes=len(contacts)//2,
               seats=sum(i['type']=='seat' for i in inventory),bins=sum(i['type']=='bin' for i in inventory),
               library_m2=round(court.area,3),missed=skipped)
    print(stats,flush=True)
    with (out/'stands.json').open('x') as f:
        json.dump(dict(metres=True,source=digest(src/'metric.json'),garden=digest(src/'garden.json'),
            objects=inventory,contacts=contacts,surfaces=geom,report=stats),f,ensure_ascii=False,allow_nan=False)
    # Audit tyre contacts against complete pre-placement geometry. 15 cm
    # above the running surface keeps probes below overhanging branches.
    with (out/'support.txt').open('x') as fd:
        for j,(x,y,z) in enumerate(contacts):print(x,y,z+.15,0.,-90.,25.,2,3,0,.14,.96,0,1,1,1,j,file=fd)


if __name__=='__main__':prepare(*map(Path,sys.argv[1:]))

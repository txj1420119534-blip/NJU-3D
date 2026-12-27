"""Produce a single triangulated surface, relative grades and placement controls.

All XY are metres in the original campus-01 UTM frame. The Z hypothesis uses
a coarse DSM trend plus entrance, basement and playing-field constraints.
"""
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import least_squares
import shapely as sh
from shapely import affinity, box

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
import survey
import atlas

BUILDINGS = {**survey.CONTROL,88778615:'east',88778616:'museum',88778618:'se',88779170:'sw',
             88778546:'jia',88778548:'bing',88778543:'wu',88778542:'xin'}
LABELS = dict(north='北大楼',west='西大楼',hall='大礼堂',east='东大楼',museum='校史博物馆',
              sw='西南楼',se='东南楼',jia='甲乙楼',bing='丙丁楼',wu='戊己庚楼',xin='辛壬楼')
# Control coordinates in the local asset axes. The yard is paved through the
# outermost test point, while actual steps are supplied by the linked models.
DOORS = dict(north=[(0,y) for y in (-19,-16,-15)],hall=[(x,0) for x in (23,21,19.5)],
             west=[(x,0) for x in (15,14,13)],east=[(-15,0)],museum=[(0,14)],
             jia=[(-7.2,y) for y in (-7.89,7.89)],bing=[(x,-7.2) for x in (-7.89,7.89)],
             wu=[(7.45,y) for y in (-15,0,15)],xin=[(7.45,y) for y in (-11.25,11.25)])
for code,k in [('sw',1),('se',-1)]:
    DOORS[code]=[(23.6*k,0),(-5.3*k,0)]+[(x,y) for y in (-31,31) for x in (-25.2,25.2)]


def plan(key):
    shapes = dict(north=box(-32.285,-11.62,32.285,10.3),
                  hall=sh.union_all([box(-16.95,-7.5,16.95,7.5),box(-8.85,-12.3,8.85,12.3)]),
                  west=box(-9.079,-25.5,9.079,25.5).union(box(-11.461,-7.727,0,7.727)),
                  east=box(-12.1775,-24.715,5.4775,24.715).union(box(0,-7.495,12.1775,7.495)),
                  museum=box(-26.5175,-8.355,26.5175,7.11).union(box(-8.63,-10.695,8.63,10.695)),
                  jia=box(-5.98,-15.78,5.98,15.78),bing=box(-15.78,-5.98,15.78,5.98))
    if key in ('se','sw'):
        k = 1 if key=='sw' else -1
        return sh.union_all([box(-24,-40,24,-22),box(-24,22,24,40),box(5*k-9,-22,5*k+9,22)])
    if key in ('wu','xin'):
        return box(-6.24,-22.5,6.24,22.5)
    return shapes[key]


def move(p,f):
    x,y,a=f[:3]
    return affinity.translate(affinity.rotate(p,a,origin=(0,0),use_radians=True),x,y)


def yard(key):
    if key=='hall':
        return box(16,-10,23.5,10)
    if key=='west':
        return box(8,-9,15.5,9)
    if key=='north':
        return box(-7,-22,7,-11)
    if key=='museum':
        return box(-7,9,7,16)
    if key=='east':
        return box(-17,-8,-11,8)
    strips = []
    for x,y in DOORS[key]:
        if key=='bing':
            strips.append(box(x-1.8,-10,x+1.8,-5.8))
        elif abs(x)==23.6:
            strips.append(box(min(x,0)-3,-6,max(x,0)+3,6))
        else:
            strips.append(box(x-3,y-1.68,x+3,y+1.68))
    return sh.union_all(strips)


class Ground:
    def __init__(self,levels):
        self.info=levels
        self.z,self.masks,self.slopes=[],[],{}
        self.constraints=[]

    def trend(self,pts):
        a=self.info
        rc=(np.array(pts)-[a['x0'],a['y0']])/a['step']
        return map_coordinates(np.array(a['heights_m']),rc.T[::-1],order=1,mode='nearest')

    def add(self,mask,point):
        self.z.append(self.trend([point])[0])
        self.masks.append(mask)
        return len(self.z)-1

    def drop(self,index,xy):
        if index not in self.slopes:
            return 0.
        (x,y,a),lo,hi,height=self.slopes[index]
        u=(xy[...,0]-x)*math.cos(a)+(xy[...,1]-y)*math.sin(a)
        return height*np.clip((hi-u)/(hi-lo),0.,1.)

    def smooth(self,north):
        # Penalise steep transitions between nearby hard pads. North stays fixed.
        self.index=sh.STRtree(self.masks)
        left,right=self.index.query(self.masks,predicate='dwithin',distance=24)
        i,j=left[left<right],right[left<right]
        lines=sh.shortest_line(np.take(self.masks,i),np.take(self.masks,j))
        eps=sh.length(lines)*.095
        xy=sh.get_coordinates(lines).reshape(-1,2,2)
        bias=np.array([self.drop(k,p)-self.drop(l,q) for k,l,(p,q) in zip(i,j,xy)])
        def residual(z):
            diff=z[i]-z[j]+bias
            return np.r_[z-self.z,5*(diff-np.clip(diff,-eps,eps)),100*z[north]]
        self.z=least_squares(residual,self.z,ftol=1e-7).x
        self.z=np.round(self.z-self.z[north],4)

    def elevation(self,pts):
        p=sh.points(pts)
        ix,idn=self.index.query(p,predicate='dwithin',distance=20)
        dist=sh.distance(p[ix],np.take(self.masks,idn))
        w=((20-dist)/np.maximum(.001,dist))**2
        h=self.z[idn].copy()
        for k in self.slopes:
            mask=idn==k
            h[mask]+=self.drop(k,pts[ix[mask]])
        def total(v):
            return np.bincount(ix,weights=v,minlength=len(pts))
        return (self.trend(pts)+total(w*h))/(1+total(w))-.006


def mesh(field,border,paint,void):
    # Node every break once. All surfaces share vertices, even at material edges.
    x0,y0,x1,y1=border.bounds
    lines=[sh.LineString([(x,y0),(x,y1)]) for x in np.arange(x0,x1,8)]
    lines.extend(sh.LineString([(x0,y),(x1,y)]) for y in np.arange(y0,y1,8))
    lines.extend([p.boundary for p in [border,void,*field.masks,*paint.values(),*field.constraints]])
    graph=sh.union_all(sh.set_precision(lines,.001),grid_size=.001)
    polys=sh.get_parts(sh.polygonize(sh.get_parts(graph)))
    surface=sh.set_precision(border,.001).difference(sh.set_precision(void,.001))
    polys=polys[sh.contains(surface,sh.point_on_surface(polys))]
    centres=sh.point_on_surface(polys)
    keys=['green',*paint]
    kind=np.zeros(len(polys),dtype=int)
    for j,(k,p) in enumerate(paint.items(),1):
        sh.prepare(p)
        kind[sh.contains(p,centres)]=j
    triangles,sub=sh.get_parts(sh.constrained_delaunay_triangles(polys),return_index=True)
    xy=sh.get_coordinates(sh.orient_polygons(triangles)).reshape(-1,4,2)[:,:3,:]
    pts,face=np.unique(xy.reshape(-1,2),axis=0,return_inverse=True)
    faces=face.reshape(-1,3)
    z=field.elevation(pts)
    # Topology check for cracks, false outlines and non-manifold junctions.
    edges=np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]])
    edges,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    rim=edges[count==1]
    gaps=sh.distance(sh.points(pts[rim].mean(axis=1)),surface.boundary)
    area=float(sh.area(triangles).sum())
    if np.max(gaps)>.003 or max(count)>2 or abs(area-surface.area)>.1:
        raise ValueError(('mesh boundary',max(gaps),max(count),area-surface.area))
    lengths=np.linalg.norm(pts[edges[:,0]]-pts[edges[:,1]],axis=1)
    grades=abs(z[edges[:,0]]-z[edges[:,1]])/lengths
    stats=dict(area_m2=round(area,2),triangles=len(faces),vertices=len(pts),z_min_m=round(z.min(),3),
               z_max_m=round(z.max(),3),boundary_offset_max_m=round(float(max(gaps)),5),
               p95_edge_grade=round(float(np.percentile(grades[lengths>1],95)),4),
               max_edge_grade=round(float(np.max(grades[lengths>1])),4))
    print('mesh',stats,flush=True)
    return dict(vertices=np.column_stack((pts,z.round(5))).tolist(),faces=faces.tolist(),
                materials=keys,index=kind[sub].tolist(),rim=rim.tolist()),stats


def atlas_page(raw):
    atlas.NAMES.update(LABELS)
    page=atlas.compose(raw).replace('GULOU CAMPUS　 /　 01','GULOU CAMPUS　 /　 02')
    levels={str(o['id']):o['grade'] for o in raw['buildings']}
    page=page.replace("['north','west','hall'].indexOf(b.key):10+i",json.dumps(list(LABELS))+".indexOf(b.key):20+i")
    page=page.replace("const facts=[","const grades="+json.dumps(levels)+"; const facts=['推定门坪 '+grades[b.osm].toFixed(1)+' m（北大楼为零）',")
    page=page.replace('外接框 ','OSM 外接框 ').replace('西大楼首稿','西大楼尺寸复核稿')
    return page.replace("||'概化体量 · 建筑高度和外观有待实测'", "||(b.key?'室内外研究稿 · 局部空间推定':'概化体量 · 建筑高度和外观有待实测')")


def create(dest):
    raw=survey.generate(survey.SNAPSHOT)
    report=raw['report']
    levels=json.loads((HERE/'levels.json').read_text())
    assert np.allclose(report['origin'],levels['origin_utm50n'],rtol=0,atol=.001)
    border=sh.Polygon(raw['border'])
    field=Ground(levels)
    footprints,aprons,holes=[],[],[]
    for o in raw['buildings']:
        key=o['asset']=BUILDINGS.get(o['id'])
        x,y,a=o['frame'][:3]
        if key=='west':
            x+=1.190836*math.cos(a)
            y+=1.190836*math.sin(a)
        o['pose']=f=[x,y,a]
        body=move(plan(key),f) if key else sh.Polygon(o['ring'])
        footprints.append(body)
        pad=body
        if key:
            o['label']=LABELS[key]
            o['checks']=DOORS[key]
            apron=move(yard(key),f)
            aprons.append(apron)
            pad=body.union(apron).buffer(.075,join_style='mitre')
        n=field.add(pad,(x,y))
        if key=='north':
            north=n
        if key in ('wu','xin','west'):
            lo,hi,dz=(-8.95365,7.16292,-1.423631) if key=='west' else (-6.12,6.12,-3.45)
            field.slopes[n]=(f,lo,hi,dz)
            for u in (lo,hi):
                field.constraints.append(move(box(u,-26,u+.025,26),f))
        if key in ('east','wu','xin'):
            # Terminate under the perimeter walls to clear the basement stairs.
            holes.append(body.buffer(-.20,join_style='mitre'))
    hits=[(o['id'],raw['buildings'][j]['id'],round(p.intersection(q).area,3))
          for i,(o,p) in enumerate(zip(raw['buildings'],footprints))
          for j,q in enumerate(footprints[:i]) if p.intersection(q).area>.01]
    print('plan overlaps',hits,flush=True)
    sports={}
    for idx,kind,f,ring in raw['sports']:
        if kind=='athletics':
            continue
        key=0 if f[0]<-100 and f[0]>-350 and f[1]>-150 else idx
        sports.setdefault(key,[]).append((idx,survey.rect(f,*f[3:])))
    fields={}
    for group in sports.values():
        shape=sh.union_all([p for _,p in group])
        num=field.add(shape,shape.centroid.coords[0])
        fields.update({i:num for i,p in group})
    pond=field.add(sh.Point(*raw['pond'][:2]).buffer(11),raw['pond'][:2])
    gates=[field.add(sh.Point(x,y).buffer(10),(x,y)) for name,x,y in report['gates'] if name]
    field.smooth(north)
    staging=[]
    for o,z in zip(raw['buildings'],field.z):
        o['grade']=z
        if o['asset']:
            staging.append((o['asset'],z))
    print('support levels',dict(staging),flush=True)
    raw['field_z']={str(i):field.z[num] for i,num in fields.items()}
    raw['fountain_z']=field.z[pond]
    raw['gate_z']=field.z[gates].tolist()
    bases=sh.union_all(footprints)
    paving=sh.union_all(aprons).difference(bases)
    keep=bases.buffer(2.5).union(paving.buffer(.8))
    raw['trees']=[p for p in raw['trees'] if not sh.contains_xy(keep,*p[:2])]
    raw['lamps']=[p for p in raw['lamps'] if not sh.contains_xy(keep,*p)]
    paint={}
    for k in ['lawn','parking','rim','asphalt','walk','pond']:
        region=sh.union_all(sh.polygons(raw['ground'][k]),grid_size=.001)
        if k=='walk':
            region=region.union(paving)
        paint[k]=region.difference(bases)
    for k in ('rim','asphalt','walk','parking'):
        paint[k]=paint[k].difference(paint['pond'])
    report.update(trees=len(raw['trees']),lamps=len(raw['lamps']),overlap_m2=hits,
                  alignments={o['asset']:o['pose'] for o in raw['buildings'] if o['asset']},
                  paved_building_overlap_m2=round(sh.union_all(list(paint.values())[1:5]).intersection(bases).area,4),
                  water_paving_overlap_m2=round(sh.union_all(list(paint.values())[1:5]).intersection(paint['pond']).area,4))
    raw['surface'],report['terrain']=mesh(field,border,paint,sh.union_all(holes))
    report['terrain'].update(levels=staging,source=levels['credit'],crosscheck=levels['comparison'])
    dest.mkdir(exist_ok=True,parents=True)
    with (dest/'atlas.html').open('x') as file:
        file.write(atlas_page(raw))
    del raw['ground'],raw['west_grade']
    with (dest/'metric.json').open('x') as f:
        json.dump(raw,f,separators=(',',':'),ensure_ascii=False)


if __name__=='__main__':
    create(Path(sys.argv[1]))

"""Exact vertical clearance of the paint over the Hankou gate apron.

For two piecewise linear surfaces it suffices to evaluate the plane
difference at every vertex of every intersecting pair of triangles.
"""
from pathlib import Path
import argparse,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from develop6 import store,digest

SHIFT=-.030
LABEL='gulou_way_surface_crossing'


def mesh(stage,name,paint):
    i,=[k for k,(_,x,_) in enumerate(stage.objects) if x==name]
    m=stage.ids[i]
    matrix=stage.instances[i]
    p,t,ids=stage.geo[m]
    slot,=[k for k,x in enumerate(stage.palette) if x['label']==paint]
    v=p@matrix[:,:3].T+matrix[:,3]
    if name==LABEL and (len(p)!=252 or len(t)!=84 or len(stage.users[m])!=1 or not np.all(ids==slot)
        or np.max(abs(matrix-np.eye(3,4)))>1.e-8):
        raise ValueError('Marker topology or transform')
    triangles=v[t[ids==slot]]
    return triangles,dict(name=name,instance=i,mesh=int(m),slot=slot,faces=len(triangles))


def spans(tris):
    import shapely as sh
    polygons=sh.polygons(tris[:,:,:2])
    keep=sh.area(polygons)>1.e-12
    planes=np.array([np.linalg.solve(np.column_stack((v[:,:2],np.ones(3))),v[:,2]) for v in tris[keep]])
    return polygons[keep],planes


def bounds(marks,pavement,stripes,shift):
    import shapely as sh
    top,coat=spans(marks)
    if len(top)!=len(marks):raise ValueError('Flat-projected stripe')
    bottom,road=spans(pavement)
    grid=sh.STRtree(bottom)
    distances=[]
    covered=[]
    counts=[]
    groups=sh.get_parts(sh.union_all(top))
    strips=len(groups)
    for poly,k in zip(top,coat):
        idx=grid.query(poly,predicate='intersects')
        pieces=sh.intersection(poly,bottom[idx])
        area=sh.area(pieces)
        counts.append(int(np.sum(area>1.e-12)))
        delta=abs(sum(area)-poly.area)
        miss=sh.area(sh.difference(poly,sh.union_all(pieces)))
        if (delta>1.e-8 or miss>1.e-8 or not idx.size):
            raise ValueError(('Uncertain support',delta,miss))
        covered.append(float(poly.area))
        for shape,m in zip(pieces,idx):
            coords=sh.get_coordinates(shape)
            gap=coords@(k-road[m])[:2]+(k-road[m])[2]
            distances.extend(gap.tolist())
    if not np.isfinite(distances).all():raise ValueError('Projection')
    low,high=float(min(distances)),float(max(distances))
    limits=[round(1000*(v+shift),6) for v in (low,high)]
    if (limits[0]<.73 or limits[1]>4.5 or strips!=stripes or abs(sum(covered)-sum(sh.area(groups)))>1.e-7):
        raise ValueError(('Check relief and support',limits,strips,sum(covered),sum(sh.area(groups))))
    return dict(stripes=strips,translation_m=[0.,0.,shift],
                metres2=sum(covered),positive_pieces=sum(counts),corner_tests=len(distances),
                original_mm=[round(1000*low,6),round(1000*high,6)],revised_mm=limits)


def measure(stage):
    import shapely as sh
    pavement,base=mesh(stage,'gulou_gate_hankou_03','gulou_mat_apron_wet_04')
    marks,obj=mesh(stage,LABEL,'gulou_way06_chalk_cross')
    result=bounds(marks,pavement,13,SHIFT)
    # Slot 939 includes the reflective bands on bollards too. Test both
    # the paint vertex positions and disjointness from the other parts.
    p,t,k=stage.geo[base['mesh']]
    xf=stage.instances[base['instance']]
    keep=(k==939)&(abs(abs(p[t][:,:,0])-4)<.061).all(1)
    ids=np.unique(t[keep])
    if (len(ids)!=144 or int(keep.sum())!=72 or np.intersect1d(ids,t[~keep]).size
        or np.max(abs(xf[:,-2]-[0,0,1]))>1.e-6):
        raise ValueError('Separate the yellow lines from the other metalwork')
    lines=(p@xf[:,:3].T+xf[:,3])[t[keep]]
    distance=float(sh.union_all(sh.polygons(lines[:,:,:2])).distance(sh.union_all(sh.polygons(marks[:,:,:2]))))
    if distance<.070:raise ValueError('Paint meshes touch')
    yellow=bounds(lines,pavement,2,-.013)
    yellow.update(slot=939,vertices=len(ids),faces=72,separation_m=distance)
    return dict(base=base,target=obj,**result,yellow=yellow)


def build(o):
    proof=measure(Stage(o.stage))
    proof.update(geometry=digest(o.stage/'survey.geo'),parts=digest(o.stage/'survey.parts.json'))
    store(o.out,proof)
    print(json.dumps(proof,ensure_ascii=False,indent=2))


def setup(path,stage,env,exe,source,geometry):
    """The separate compiled renderer accepts only the measured decal."""
    env.pop('NJU_PAINT6',None)
    if path is None:return
    proof=json.loads(path.read_text(encoding='utf8'))
    tag='NJU-GULOU-PAINT-06-WY'
    extra=measure(Stage(stage))
    if (proof!=dict(**extra,geometry=geometry,parts=digest(stage/'survey.parts.json'))
        or tag.encode() not in exe.read_bytes()
        or proof['target']!={'name':LABEL,'instance':9721,'mesh':890,'slot':1106,'faces':84}
        or proof['base']['instance']!=3526 or proof['base']['slot']!=943):
        raise ValueError('Measure the actual apron and compile with NJU_STRIPE6')
    env['NJU_PAINT6']=tag
    source['paint']=dict(tag=tag,plan=digest(path),translation_m=proof['translation_m'],
                         target=proof['target'],bounds_mm=proof['revised_mm'],yellow=proof['yellow'])


def checklog(path,paint):
    """Cross-check the changes actually accepted by the rendering process."""
    lines=path.read_text().splitlines()
    head=paint['tag']+' instance 9721 Z -30mm faces 84 centroid gaps '
    rows=[r[len(head):].split() for r in lines if r.startswith(head)]
    if (lines.count('Yellow paint 144 vertices, 72 faces, local Z -13mm')!=1
        or len(rows)!=1 or len(rows[0])!=3 or rows[0][-1]!='mm'):
        raise ValueError('The renderer did not confirm both markings')
    low,high=map(float,rows[0][:2])
    a,b=paint['bounds_mm']
    if not a-.003<=low<high<=b+.003:
        raise ValueError(('Ground distance outside the measured interval',low,high))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',type=Path)
    p.add_argument('out',type=Path)
    build(p.parse_args())

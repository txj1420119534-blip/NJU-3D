"""Fit on actual OSM rings. Select a provisional front by sight of a campus path.

Requires GIS Python, not bpy. Archaeological positions are never inferred from
door candidates. Inner roof centres are for placing services only.
"""
from pathlib import Path
import sys
import math
import json
import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inventory import entries
from contour import foot, adjust, Ground, historic


def plan_revisions(raw):
    """Trace the principal house, not only the small porch feature. T17 crop.

    Retain the previous alignment and OSM geometry for reversibility. The
    measured region contains only lawn and does not require a terrain re-cut.
    """
    xy,_=historic.register(raw)
    b=next(q for q in raw['buildings'] if q['id']==101178673)
    if 'previous_geometry' in b:raise ValueError('Start with an unmodified 05 plan')
    b['previous_geometry']={k:b[k] for k in ('ring','frame')}
    # Crop of PDF p.8, upper left (2003,1896) on the full original raster.
    pts=[(32,37),(34.1,59.3),(40.7,58.7),(41.1,63.3),
         (76.4,59.3),(73,26.6),(37.4,30.7),(37.8,36.1)]
    p=np.array([xy(453+u,1176+v) for u,v in pts])
    angle=math.atan2(*(p[4]-p[3])[::-1])
    R=np.array([[math.cos(angle),math.sin(angle)],[-math.sin(angle),math.cos(angle)]])
    local=p@R.T
    box=np.ptp(local,axis=0)
    centre=(local.min(axis=0)+.5*box)@R
    b['frame']=[*centre.tolist(),angle,*box.tolist()]
    b['ring']=p.tolist()
    b['plan_source']='T17, sheet 8, approximate line centres. Porch excluded.'
    if any(foot(b).intersects(foot(o)) for o in raw['buildings'] if o is not b):
        raise ValueError('Recheck Zhongshan location')


def prep(raw):
    G=Ground(raw)
    s=G.surface
    ground_type=np.array(s['materials'])[s['index']]
    route=np.isin(ground_type,['asphalt','walk','parking'])
    path=G.mesh[route]
    rt=sh.STRtree(path)
    footprint=[foot(q,True).buffer(.063) for q in raw['buildings']]
    blocks=sh.STRtree(footprint)
    data={o['id']:o for o in raw['buildings']}
    for b in entries(raw):
        body=sh.Polygon(b['ring'])
        x,y,a,w,d=b['frame']
        c,k=math.cos(a),math.sin(a)
        centre=np.array([x,y])
        def here(p):
            return ((np.array(p)-centre)@np.array([[c,-k],[k,c]])).round(6).tolist()
        ic=sh.maximum_inscribed_circle(body,tolerance=.04)
        source=ic.coords[0]
        radius=ic.length
        p=np.array(b['ring'])
        vec=np.roll(p,-1,axis=0)-p
        lengths=np.linalg.norm(vec,axis=1)
        axis=vec/lengths[:,None]
        normals=axis[:,[1,0]]*[1,-1]
        picks=[]
        for i,(u,e,m,L) in enumerate(zip(p,axis,normals,lengths)):
            if L<3.31:continue
            fixed={99978657:(6,1.045/L),156229064:(1,.354),
                   101178673:(3,.504),156229061:(1,.128)}
            position=fixed.get(b['id'])
            if position and i!=position[0]:continue
            for frac in ([position[1]] if position else [.5,.341,.659]):
                if L<9 and frac!=.5:continue
                if b['id']==99978657 and (m[1]>-.92 or abs(u[0]+e[0]*L*frac-x)>20):continue
                if b['id']==156229064 and m[1]>-.94:continue
                v=u+e*frac*L
                start=v+m*.22
                q=sh.Point(start)
                track=path[rt.nearest(q)]
                approach=sh.shortest_line(q,track)
                drive=sh.LineString([start,v+m*7.])
                span=min(5.,L*.45)
                bay=sh.Polygon([v+m*f+e*j*span for f,j in ((.214,1),(3.271,1),(3.271,-1),(.214,-1))])
                hits=blocks.query(bay,predicate='intersects')
                on_path=len(rt.query(drive,predicate='intersects'))>0
                # Prefer long straight facade, accessible from street, with no blocked porch.
                score=.5*min(25,L)+min(L,80)*.09-abs(frac-.5)*8-min(approach.length,33)*.59
                score+=6.5*on_path-71*len(hits)
                if b['family'] in ('dorm','terracotta','taoyuan') and abs(m[1])>.7:score+=4
                target=np.array(approach.coords[-1])
                if np.dot(target-v,m)<-.1:score-=14
                picks.append((score,dict(edge=i,frac=frac,anchor=v.tolist(),normal=m.tolist(),
                      road=target.tolist(),clear=not len(hits),visible=on_path)))
        if not picks:raise ValueError(('No entrance',b['name']))
        front=max(picks,key=lambda item:item[0])[1]
        step=np.array(front['anchor'])+np.array(front['normal'])*3.4
        interp,ids=G.sample([step],True)
        front['ground']=float((interp@G.z)[0]-b['grade'])
        front['paving']=str(ground_type[ids[0]])
        line=sh.segmentize(body.exterior,2.8)
        z=G.sample(np.asarray(line.coords)[:-1])-b['grade']
        data[b['id']]['fit06']=dict(front=front,core=here(source),radius=round(radius,5),
                 floor_edges=[round(float(z.min()),5),round(float(z.max()),5)])
    return raw


def write(path,data,indent=None):
    with path.open('x') as f:
        json.dump(data,f,ensure_ascii=False,allow_nan=False,indent=indent)
        f.write('\n')


def main(previous,dest):
    raw=json.loads((previous/'metric.json').read_text())
    dest.mkdir(parents=True,exist_ok=False)
    changes=adjust(raw)
    plan_revisions(raw)
    prep(raw)
    write(dest/'metric.json',raw)
    write(dest/'contour.json',changes,2)
    bb=list(entries(raw))
    write(dest/'siting.json',{str(b['id']):dict(label=b['name'],family=b['family'],**b['fit06']) for b in bb},2)
    print('Triangulated',len(raw['surface']['faces']),'faces. Graded',len(bb),'shells.')
    print('Blocked candidates',[b['name'] for b in bb if not b['fit06']['front']['clear']])
    print('Large relief',[(b['name'],b['fit06']['floor_edges']) for b in bb if max(np.abs(b['fit06']['floor_edges']))>.68])


if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))

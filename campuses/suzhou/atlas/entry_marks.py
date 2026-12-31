"""Recast the six two-coordinate east entrance studies on the delivered mesh.

WaterShift supplies the old G14 *readings* and vertex identities only.
PondG14 has a different eye and principal point. Its sightlines, residuals
and predictions must be recomputed. One-coordinate profiles, reflected
positions and symmetric construction lines never become 2-D corner tests.
"""
from pathlib import Path
import math
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus'),str(HERE.parent/'survey')]
from records import read, digest, require
from check import apply
from geometry import read_model, wing
from visibility import hits


FLIGHT='https://njusz.nju.edu.cn/c5/39/c67331a640313/page.htm'
POOL='https://njusz.nju.edu.cn/_t2379/ff/15/c68185a851733/page.htm'
# Camera, source, study, total count, number held out at initial camera fit.
STUDIES=(
    ('Approach78','F78.0','沿草坪接近',44,0),
    ('Passage786','F78.6','柱列与折板',66,45),
    ('Approach792','F79.2','跨过檐角',32,0),
    ('PorchF818','F81.8','砖墙与檐下',19,4),
    ('HallA17','A17','檐廊与折窗',12,0),
    ('PondG14','G14','折窗与柱列',14,0),
)
PAD=.09

# Check identifiable returns as an alternative to the nearest old hint.
# Both ends of the lower steel trim on the setback, not the front eaves.
# The red cap on the west pier has two depth edges. Report both even when
# the residual gets worse. These are repeated projections of the same mark.
DETAILS={
    'PondG14':{
        'centre_beam0':(('内退檐口下沿',3289,(-22.2815,44.51,9.58698),40),),
        'centre_beam1':(('内退檐口下沿',3290,(-22.2815,69.23,9.58698),40),),
    },
    'HallA17':{
        'pier_inner0':(('柱头前角',10848,(-53.4345,70.5795,4.3735),30),
                       ('柱头后角',10849,(-52.1045,70.5795,4.3735),30)),
        'pier_inner1':(('柱头前角',10531,(-53.4345,43.4205,4.3735),30),
                       ('柱头后角',10530,(-52.1045,43.4205,4.3735),30)),
    }
}


def stats(rows):
    def rms(r):
        return round(math.sqrt(sum(p['error_px']**2 for p in r)/len(r)),5) if r else None
    clear=[p for p in rows if not p['sight']['blocked']]
    return dict(count=len(rows),blocked=len(rows)-len(clear),
                rms_px=rms(rows),visible_rms_px=rms(clear))


def target(row,part,streams):
    # Approach uses two endpoints for pier centres, not just the first.
    vertices,_,_,poses=streams(part)
    i=row['instance']
    idx=row.get('midpoint_vertices',[row['vertex']])
    require(0<=i<len(poses) and len(idx) in (1,2) and len(idx)==len(set(idx))
            and idx[0]==row['vertex'] and all(0<=j<len(vertices) for j in idx),'source indices')
    actual=apply(vertices[idx].astype(float),poses[i]).mean(axis=0)
    x,y,z=row['local_m']
    position=[*wing(x,y),z]
    gap=math.dist(position,actual)
    require(gap<.000009,('wrong landmark',row['source'],row['label'],gap))
    return position,dict(instance=i,vertices=idx,vertex_gap_m=round(gap,9),
                         distance_to_hint_m=row['distance_to_hint_m'])


def corners(key,p,part,streams,cast):
    specs=DETAILS.get(key,{}).get(p['feature'],())
    if not specs:return []
    vertices,faces,materials,poses=streams(part)
    choices=[]
    for label,i,local,material in specs:
        require(len(poses)==1 and math.dist(local,vertices[i])<.000009 and
                set(materials[(faces==i).any(axis=1)])=={material},('detail changed',key,i))
        point=apply(vertices[[i]].astype(float),poses[0])[0].tolist()
        px=[round(float(v),5) for v in cast(point)]
        choices.append(dict(label=label,vertex=i,world_m=point,px=px,
                            error_px=round(math.dist(px,p['mark']),5)))
    return choices


def recast(root,source,frames=None):
    from calibration import SOURCES, project, verify_summary
    model=root/'site'
    d,streams=read_model(model)
    doc=read(source)
    require('horizon' in d['meta'] and doc['install']['mesh']==digest(model/'mesh.bin')
            and doc['install']['catalogue']==digest(model/'campus.json'),'wrong entrance model')
    parts={p['key']:p for p in d['parts']}
    views={}
    for key,code,title,count,held in STUDIES:
        reread=key=='PondG14'
        original='WaterShift' if reread else key
        study=doc['views'][original]
        dims=d['meta']['photo_gates'][key]
        require(study['summary']['gate']==dims and study['summary']['dimension']==2
                and len(study['rows'])==count and len({r['label'] for r in study['rows']})==count,key)
        if frames is not None:
            entry=frames['frames'][key]
            require([entry['width'],entry['height']]==dims,key)
        w,h=dims
        camera=d['cameras'][key]
        cast=project(camera,w,h)
        rows=[]
        for sample in study['rows']:
            mark=sample['observed_px']
            require(sample['components']==[0,1] and len(mark)==2 and
                    0<=mark[0]<w and 0<=mark[1]<h,('not an image corner',key,sample['label']))
            part=parts[sample['source']]
            point,identity=target(sample,part,streams)
            projected=cast(point)
            px=[round(float(v),5) for v in projected]
            delta=math.dist(px,mark)
            if not reread:
                require(math.dist(px,sample['pixel'])<.004 and
                        abs(delta-sample['error_px'])<.004,(key,sample['label'],'changed pose'))
            rows.append(dict(feature=sample['label'],part=part['key'],label=part['label'],
                             fit=sample['fitted'],mesh_local=sample['local_m'],world_m=point,
                             px=px,mark=mark,pose_gap_px=round(math.dist(projected,px),7),
                             error_px=round(delta,5),identity=identity))
            tests=corners(key,rows[-1],part,streams,cast)
            if tests:rows[-1]['alternatives']=tests
        details=[v for p in rows for v in p.get('alternatives',())]
        require(len(details)==sum(len(v) for v in DETAILS.get(key,{}).values()),key)
        rays=hits(d,streams,camera['eye'],[p['world_m'] for p in rows+details],pad=PAD)
        for alt,ray in zip(details,rays[count:],strict=True):
            if ray['blocked']:ray['label']=parts[ray['part']]['label']
            alt['sight']=ray
        for p,measurement,ray in zip(rows,study['rows'],rays[:count],strict=True):
            if not reread:require(ray==measurement['sight'],('sightline changed',key,p['feature']))
            if ray['blocked']:ray['label']=parts[ray['part']]['label']
            p['sight']=ray
        base=[p for p in rows if p['fit']]
        other=[p for p in rows if not p['fit']]
        require(len(other)==held,key)
        group=dict(id='porch',name=title,reference=original,pad_m=PAD,fit=stats(base),
                   other=stats(other),rows=rows,role='reread' if reread else 'fit')
        verify_summary(base,group['fit'])
        verify_summary(other,group['other'])
        if code.startswith('F'):ref,url='校方穿越机 · 约 '+code[1:]+' 秒',FLIGHT
        elif code=='G14':ref,url='校方图集 · 羲和广场',POOL
        else:ref,url=SOURCES['A']
        views[key]=dict(code=code,source=ref,url=url,width=w,height=h,
                        focal_mm=camera['lens'],roll_rad=camera.get('roll',0.),
                        offset=camera.get('offset',[0.,0.]),studies=[group])
        print(key,group['role'],group['fit'],group['other'],flush=True)
    return views


if __name__=='__main__':
    import argparse
    import json
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    views=recast(args.root,args.root/'qa/survey.json')
    with args.out.open('x',encoding='utf-8') as f:
        json.dump(views,f,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    print(digest(args.out))

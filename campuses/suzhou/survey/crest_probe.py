"""Early and later solves share F72. Use each video measurement just once.

Cast to the actual light prisms on both sides of the last placard change.
The frame control at 72.8 s tests triangle coverage through clipping,
not just the position of the glyph vertices or a projected bounding box.
"""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import crest_site as crest
from crest_site import board,bed,digest,read,require,write
from garden_proof import lights,samples,apply,finite
from stair_measure import proj


def frame(c,vertices):
    a,b,r=np.deg2rad(c[[3,4,6]])
    direction=np.array([np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)])
    right=np.array([np.sin(a),-np.cos(a),0.])
    up=np.cross(right,direction)
    fp=c[5]
    axes=np.stack([fp*(right*np.cos(r)+up*np.sin(r)),fp*(right*np.sin(r)-up*np.cos(r)),direction])
    x,y,z=(vertices-c[:3]).dot(axes.T).T
    return np.column_stack((x+480*z,480*z-x,y+270*z,270*z-y,z-.006))


def present(c,row,active):
    v,f,m,t=row
    signs=frame(c,v)
    valid=np.all(active[f],axis=1)
    # Include every face of the plate, clamps, supports and type.
    # Each quad splits on the SJ01 diagonal.
    faces=f[valid]
    ids=np.vstack((faces[:,:3],faces[faces[:,2]!=faces[:,3]][:,[0,2,3]]))
    all_pts=signs[ids]
    maybe=np.all(all_pts.max(1)>=0,axis=1)
    hits=0
    for tri in all_pts[maybe]:
        loop=list(tri)
        for k in range(5):
            if not loop:break
            cut=[]
            for p,q in zip(loop,[*loop[1:],loop[0]]):
                if p[k]>=0:cut.append(p)
                if (p[k]<0)!=(q[k]<0):cut.append(p+(q-p)*(p[k]/(p[k]-q[k])))
            loop=cut
        if len(loop)>=3:hits+=1
    return dict(tested=len(ids),frustum=hits)


def shoot(data,get):
    pose,index=lights(get('stand_tiles'))
    def world(p):return apply(np.atleast_2d(p),pose)[0]
    tasks=[]
    for cam,obs,time,group in samples():
        if time==72. and group=='early':continue
        for j,side,uv in obs:
            p,ids=index[j,side]
            projected=proj(cam[None],p[None])[0,0]
            tasks.append((world(cam[:3]),j,side,p,ids,dict(t=float(time),j=j,side=side,
                     xy_px=list(map(float,uv)),residual_px=(projected-uv).tolist())))
    require(len(tasks)==185,'deduplicated measurements')
    endpoints=np.vstack([[a,world(b)] for a,_,_,b,_,_ in tasks])
    tree=finite.SegmentTree(data,get,np.vstack((endpoints,endpoints+[.049,.049,.025],
                                                    endpoints-[.049,.049,.025])))
    rows=[]
    for eye,j,side,p,ids,row in tasks:
        records=[]
        for u,v in ((0.,0.),(-.029,-.011),(.029,-.011),(.029,.011),(-.029,.011)):
            hit=tree.cast(eye,world(p+[u,0.,v]))
            require(hit is not None,'missing actual light')
            ok=hit['key']=='stand_tiles' and hit['face'] in ids and abs(hit['ahead_m'])<.0001
            records.append(None if ok else hit)
        row.update(centre=records[0],probes_clear=records.count(None))
        rows.append(row)
    summary=dict(samples=len(rows),segments=5*len(rows),
                 clear=sum(q['centre'] is None for q in rows),
                 partly_visible=sum(q['probes_clear']>0 for q in rows),
                 corners_and_centre=sum(q['probes_clear'] for q in rows),
                 foreground=dict(Counter(q['centre']['key'] for q in rows if q['centre'])))
    return summary,rows


def review(site,work,out):
    data,get=crest.source(site,work)
    _,manifest=crest.stream(site,work)
    require(manifest==read(work/'assembly.json'),'campus definition')
    wing=read(work/'campus.json')
    # Compare exactly the previous letter mesh, without depending on a
    # previous full scene. Re-build it from the unpatched N8 component.
    base,base_read=crest.read_model(site)
    p=next(p for p in base['parts'] if p['key']==board.KEY)
    from stair_frame import placards
    v,f,m,t=base_read(p)
    old=(placards(v),f,m,t)
    new=get(board.KEY)
    calc,_=board.rebuild(old)
    require(all(np.array_equal(a,b) for a,b in zip(new,calc,strict=True)),'placard mesh')
    def before(k):return old if k==board.KEY else get(k)
    mask=board.partition(old)[0]
    view=np.array(board.fit()['views'][4]['pose'])
    info={};details={}
    for key,fn in (('prior',before),('revision',get)):
        stats,group=shoot(data,fn)
        stats['exit_view']=present(view,fn(board.KEY),mask)
        print(key,stats,flush=True)
        info[key]=stats
        details[key]=group
    require(info['prior']['foreground'].get('stand_letters')==8 and
            info['prior']['exit_view']['frustum']>0 and
            info['revision']['foreground'].get('stand_letters',0)==0 and
            not info['revision']['exit_view']['frustum'],'optical checks')
    require(all(q['xy_px']==p['xy_px'] and q['residual_px']==p['residual_px']
                for q,p in zip(details['prior'],details['revision'],strict=True)),'changed lamp')
    doc=dict(model=manifest['mesh'],work=wing['mesh'],details=details,result=info,
             code={p.name:digest(p) for p in map(Path,[__file__,finite.__file__,
                                    bed.__file__,board.__file__,crest.__file__])})
    write(out,doc)
    require(read(out)==doc,'proof readback')
    print(digest(out))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','work','out'):cli.add_argument(k,type=Path)
    review(**vars(cli.parse_args()))

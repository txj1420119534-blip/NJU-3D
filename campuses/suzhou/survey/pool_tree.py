"""One linked specimen and the local stone and turf palette at bed 3.

Keep the five planters, braces and all other plant world transforms.
Do not copy a canopy mesh or mutate a campus-wide material definition.
"""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import revision as rev
import hill_canopy as study
from hill_canopy import AXIS,FROM,TO,SIZE,ANGLE,INDEX
from revision import digest,read,require

PARENT='8ca7012ed4f4499632904adba228bda8d6ba707b0f948e62458a38f565f607d9'
LABEL='suzhou grove'
COLOUR=[['hill_sand','edcea6',.662,'stone'],['hill_fescue','4e602c',.88,'lawn']]


def move(data,get,attrs):
    a,b=get(FROM),get(TO)
    x,y=a[3],b[3]
    require(len(x)==23 and len(y)==11 and abs(x[INDEX,4]-.65)<1.e-6,'tree inventory')
    survey=study.Survey()
    old=survey.stats(study.rooted(a[0],x[INDEX]))
    seed=np.asarray([*x[INDEX,:3],AXIS+ANGLE,SIZE],'<f4')
    new=survey.stats(study.rooted(b[0],seed))
    for key in ('train','motion','A19'):
        require(new[key]['mae']<old[key]['mae']*.16,'silhouette '+key)
    # Use a single backfill to preserve all other instance indices.
    A=x[:-1].copy()
    A[INDEX]=x[-1]
    B=np.vstack((y,seed))
    require(np.array_equal(np.delete(A,INDEX,0),np.delete(x[:-1],INDEX,0))
            and np.array_equal(B[:-1],y) and np.array_equal(A[INDEX],x[-1])
            and np.array_equal(B[-1,:3],x[INDEX,:3]),'unrelated placement')
    roots=attrs['hill']['trees']
    edits=[r for r in roots if r['key']==FROM]
    require(len(edits)==1 and edits[0]['index']==INDEX and edits[0]['bed']==3 and
            np.linalg.norm(np.asarray(edits[0]['position'])-study.BASE)<1.e-6,'bed provenance')
    edits[0].update(key=TO,index=len(y))
    log=dict(bed=3,from_instance=[FROM,INDEX],to_instance=[TO,len(y)],
             backfill=[FROM,len(x)-1,INDEX],world=seed.tolist(),yaw=ANGLE,
             measurements=study.SHA,before=old,after=new)
    attrs['hill']['specimen']=log
    require(attrs['assets_count']['tree']==3494 and len(data['parts'])==1137,'total')
    return {FROM:(*a[:3],A),TO:(*b[:3],B)},log


def colours(data,get):
    keys=[k[0] for k in data['materials']]
    require(len(keys)==285 and not set(keys)&{a[0] for a in COLOUR},'palette')
    change={}
    totals={}
    for k in ('ridge_garden','ridge_eaves'):
        v,f,m,t=get(k)
        tags=m.copy()
        totals[k]={}
        for j,original in enumerate(('ivory','lawn')):
            ids=m==keys.index(original)
            if original=='ivory' and k!='ridge_garden':continue
            tags[ids]=len(keys)+j
            totals[k][original]=int(ids.sum())
        change[k]=(v,f,tags,t)
    require(totals['ridge_garden']=={'ivory':558,'lawn':1176}
            and totals['ridge_eaves']['lawn']>=32,'roof surface')
    return change,totals


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'parent')
    parent=read(prior/'campus.json')
    data,get=rev.model(site,prior)
    attrs=deepcopy(parent['attributes'])
    new,counts=colours(data,get)
    moves,log=move(data,get,attrs)
    new.update(moves)
    attrs.update(workset=LABEL)
    attrs['hill']['surfaces']=counts
    rows={}
    for k,tag in rev.parts(parent).items():
        row=new[k] if k in new else get(k)
        rows[k]=(dict(tag,instances=len(row[3])),row)
    require(len(rows)==38 and new.keys()<=rows.keys(),'workset')
    sources=[__file__,study.__file__,study.OBS]
    extra=dict(tree=log,colours=counts)
    rev.publish(site,prior,folder,rows,attrs,extra,parent['append']+COLOUR,sources,check)
    print('change',extra,flush=True)
    verify(site,folder)


def verify(site,folder):
    data,get=rev.model(site,folder)
    proof=read(folder/'assembly.json')
    require(len(data['materials'])==287 and data['materials'][-2:]==COLOUR and
            data['summary']==proof['summary'] and data['meta']['workset']==LABEL and
            proof['exchange']==digest(folder/'campus.json') and
            data['summary']['instances']==48706,'grove')
    record=data['meta']['hill']['specimen']
    name,index=record['to_instance']
    v,_,_,t=get(name)
    require(name==TO and index==11 and len(t)==12 and
            study.Survey().stats(study.rooted(v,t[index]))==record['after'],'new plant')
    return data,get


def render(site,folder,tool,out,spp):
    import eave_render,hill_views
    verify(site,folder)
    stamp=eave_render.tool(tool)
    with TemporaryDirectory(dir=out.parent,prefix='grove-') as tmp:
        model=Path(tmp)/'model'
        rev.expand(site,folder,model)
        hill_views.capture(model,None,stamp,out,spp,tool)


def probes(site,folder,mode,out):
    import silver_checks
    with patch.object(silver_checks,'source',verify):silver_checks.run(mode,site,folder,out)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='job',required=True)
    for k in ('stage','check','views','test'):
        p=sub.add_parser(k)
        if k=='views':
            p.add_argument('--spp',type=int,choices=[4,9,16],default=4)
            keys='site folder tool out'
        elif k=='test':
            p.add_argument('mode',choices=['photo','garden','middle','walk','lift'])
            keys='site folder out'
        else:keys='site prior folder'
        for name in keys.split():p.add_argument(name,type=Path)
    args=vars(cli.parse_args())
    job=args.pop('job')
    if job in ('stage','check'):stage(check=job=='check',**args)
    elif job=='views':render(**args)
    else:probes(**args)

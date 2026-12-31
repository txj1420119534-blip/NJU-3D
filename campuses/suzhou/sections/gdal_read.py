"""Read both 3D and 2D DXF documents with GDAL's independent DXF driver.

This reader uses only GDAL, NumPy and the small project modules. It has no
dependency on the CAD writer. A 2D line may be returned with implicit Z=0.
"""
import argparse
from collections import Counter
import json
from math import cos,sin
from pathlib import Path
import sys

import numpy as np
from osgeo import ogr,gdal

sys.path.insert(0,str(Path(__file__).resolve().parent))
from cuts import check,put,sha
from schedule import valid


def expected(source,book,spec,metric):
    path=source/(spec['code']+'.npz')
    check(sha(path)==spec['sha256'],path)
    with np.load(path,allow_pickle=False) as data:
        p=data['segments']
    u,v=p[...,0],p[...,1]
    if not metric:return np.stack([u,v,np.zeros_like(u)],-1)
    # Write out the station convention independently of schedule.unproject.
    fixed=np.full_like(u,spec['value'])
    if spec['axis']=='x':x,y,z=fixed,-u,v
    elif spec['axis']=='y':x,y,z=u,fixed,v
    else:
        check(spec['axis']=='z',spec['code'])
        x,y,z=u,v,fixed
    a,b,c,r=book['assets'][spec['asset']]['anchor']
    r+=spec.get('yaw',0.)
    return np.stack((a+x*cos(r)-y*sin(r),b+x*sin(r)+y*cos(r),c+z),-1)


def inspect(source,cad,sample=False):
    ogr.UseExceptions()
    gdal.UseExceptions()
    audit=json.loads((cad/'audit.json').read_text())
    book=json.loads((source/'index.json').read_text())
    check(valid(book),'cut schedule')
    check(audit['source_index']==sha(source/'index.json') and sample==audit['sample'],'audit mismatch')
    found={}
    lines=0
    per=Counter()
    for row in audit['drawings']:
        name=row['name']
        path=cad/name
        metric=path.parent.name=='xyz'
        check(name not in found and sha(path)==row['sha256'],name)
        specs=[s for s in book['slices'] if (s['asset'] if metric else s['code'])==path.stem]
        check(len(specs)>=1 and (metric or len(specs)==1),name)
        d=ogr.Open(str(path),0)
        check(d.GetDriver().GetName()=='DXF' and d.GetLayerCount()==1,name)
        stream=iter(d.GetLayerByIndex(0))
        counts=Counter()
        error=0.
        for spec in specs:
            want=expected(source,book,spec,metric)
            got=np.empty_like(want)
            for i in range(len(want)):
                f=next(stream)
                geom=f.GetGeometryRef()
                layer=f.GetField('Layer')
                check(geom.GetGeometryName()=='LINESTRING' and geom.GetPointCount()==2 and
                      layer.startswith(spec['code']+'_'),(name,i))
                check(not metric or geom.GetCoordinateDimension()==3,('missing Z',name,i))
                got[i,0]=geom.GetPoint(0)
                got[i,1]=geom.GetPoint(1)
                counts[layer]+=1
            check(np.isfinite(got).all(),name)
            error=max(error,float(np.linalg.norm(got-want,axis=-1).max()))
            per[spec['code']]+=1
        check(next(stream,None) is None and counts==row['layers'] and error<1.e-7,name)
        found[name]=dict(error_m=error,count=counts.total(),space='XYZ' if metric else 'UV')
        lines+=counts.total()
        print(name,counts.total(),'error m',error,flush=True)
        d=None
    if not sample:
        check(len(found)==len(book['slices'])+len(book['assets']) and
              per=={s['code']:2 for s in book['slices']},'incomplete schedule')
    return dict(version='SZ01-ogr/1',gdal=gdal.VersionInfo('RELEASE_NAME'),audit=sha(cad/'audit.json'),
                sample=sample,files=found,total=lines,max_error_m=max(r['error_m'] for r in found.values()))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('cad',type=Path)
    cli.add_argument('report',type=Path)
    cli.add_argument('--sample',action='store_true')
    opt=cli.parse_args()
    put(opt.report,inspect(opt.source,opt.cad,opt.sample))

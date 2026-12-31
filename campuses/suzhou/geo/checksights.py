"""Exercise the released GeoPackage and corrupt in-memory copies only."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
from osgeo import ogr

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from export import require,read,write,sha
from cutcheck import decode
from sightcheck import trace


def check(root,path,report):
    state=read(path/'layers.json')
    gpkg=path/'Suzhou.gpkg'
    version=state['version']
    require(sha(gpkg)==state['package'],'wrong gpkg')
    require(sha(root/'site/campus.json')==state['scene'] and
            sha(root/'qa/calibration.json')==state['sources']['survey'],'source hash')
    scene=read(root/'site/campus.json')
    data=read(root/'qa/calibration.json')
    origin=[scene['frame']['E0'],scene['frame']['N0'],0.]
    db=ogr.Open(str(gpkg),0)
    layer=db.GetLayerByName('observations')
    require(layer.GetSpatialRef().GetAuthorityCode(None)=='32651','crs')
    raw=[(dict(f.items()),decode(bytes(f.GetGeometryRef().ExportToWkb()),False)) for f in layer]
    layer=db=None
    def run(rows):
        return trace(scene,data,version,rows,origin)
    result=run(list(reversed(raw)))
    failures=[]
    def bad(name,rows):
        try:run(rows)
        except (ValueError,KeyError,TypeError):
            failures.append(name)
            return
        raise ValueError(('unexpected acceptance',name))
    bad('drop',raw[:-1])
    bad('copy',raw+[raw[0]])
    bad('double',raw[:1]+raw[:-1])
    values,p=raw[0]
    for key,value in [('swap',p[::-1]),('xy',p[:,[1,0,2]]),('nan',p+np.nan),
                      ('z',p+[0.,0.,.00001]),('missing',p[:1]),('deform',p+[[.000025,0,0],[0,0,0]])]:
        bad(key,[(values,value)]+raw[1:])
    for key,x in values.items():
        corrupt='?' if isinstance(x,str) or x is None else x+1
        bad(key,[(dict(values,**{key:corrupt}),p)]+raw[1:])
    for flag in (0,1):
        j=next(i for i,(f,_) in enumerate(raw) if f['blocked']==flag)
        wrong=dict(raw[j][0],in_front='unexpected' if not flag else None)
        bad('front_'+str(flag),raw[:j]+[(wrong,raw[j][1])]+raw[j+1:])
    if version=='SZ01-geo/2':
        j=next(i for i,(f,_) in enumerate(raw) if f['role']=='reread')
        wrong=dict(raw[j][0],role='fit',fit=1)
        bad('G14',raw[:j]+[(wrong,raw[j][1])]+raw[j+1:])
    require(sha(gpkg)==state['package'],'modified source')
    write(report,dict(version=version,file=state['package'],result=result,rejected=failures))
    print(version,result,len(failures),'rejected',flush=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for k in ('root','path','report'):
        p.add_argument(k,type=Path)
    check(**vars(p.parse_args()))

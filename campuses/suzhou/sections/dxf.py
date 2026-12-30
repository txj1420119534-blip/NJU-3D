"""Metric section drawings with original part/instance/face IDs on each LINE.

Run from a separate Python environment with numpy and ezdxf. No Blender
installation, fonts, external links or proprietary CAD runtime required.
"""
import argparse
from collections import Counter
import gc
import json
from pathlib import Path
import sys

import numpy as np
import ezdxf

sys.path.insert(0,str(Path(__file__).resolve().parent))
from cuts import check,sha,put,layers
from schedule import BUILDINGS,building,to_world

APP='NJU_SZ01'
# Conventional ACI colours and printed lineweights (hundredths of a mm).
PENS={'solid':(7,18),'detail':(8,9),'plants':(94,13),'glass':(151,13),'lift':(34,25),
      'access':(24,25),'links':(12,25),'water':(4,13),'car':(9,9)}


def load(path):
    book=json.loads((path/'index.json').read_text(encoding='utf8'))
    specs=book['slices']
    check(book['version']=='SZ01-cuts/1' and book['unit']=='m','cut version')
    check(len({s['code'] for s in specs})==len(specs)==35,'cut codes')
    return book


def read(path,book,spec):
    src=path/(spec['code']+'.npz')
    check(sha(src)==spec['sha256'],src)
    with np.load(src,allow_pickle=False) as data:
        uv,idx=data['segments'],data['addresses']
    n=spec['segments']
    check(uv.shape==(n,2,2) and idx.shape==(n,5) and np.isfinite(uv).all(),'source shape')
    check(np.all(idx[:,3]<2) and np.all(idx[:,4]<len(book['materials'])),'source material')
    category=np.empty(n,dtype='<U8')
    for j in np.unique(idx[:,0]):
        part=book['parts'][str(j)]
        chosen=idx[:,0]==j
        ref=idx[chosen]
        check(ref[:,1].max()<part['instances'] and ref[:,2].max()<part['faces'],'source ref')
        names=np.array(layers(part['key'],book['materials']))
        category[chosen]=names[ref[:,4]]
    check(set(np.unique(category))<=set(PENS),'missing pen')
    return uv,idx,category


def space(book,spec,uv,world):
    if world:
        local=building(uv,spec)
        return to_world(local,book['assets'][spec['asset']]['anchor'])
    return np.pad(uv,((0,0),(0,0),(0,1)))


def location(out,name,world):
    return out/('xyz' if world else 'uv')/(name+'.dxf')


def draw(path,book,specs,world,target):
    # Keep GUIDs, timestamps and the EZDXF application stamp stable.
    ezdxf.options.write_fixed_meta_data_for_testing=True
    doc=ezdxf.new('R2010',units=ezdxf.units.M)
    doc.header['$MEASUREMENT']=1
    doc.header['$LUNITS']=2
    doc.header['$LUPREC']=5
    doc.appids.add(APP)
    msp=doc.modelspace()
    bounds=[]
    for spec in specs:
        code=spec['code']
        uv,idx,category=read(path,book,spec)
        points=space(book,spec,uv,world)
        bounds.extend([points.min((0,1)),points.max((0,1))])
        tags={}
        for label in np.unique(category):
            tag=code+'_'+label.upper()
            color,width=PENS[label]
            doc.layers.add(tag,color=color,lineweight=width)
            tags[label]=dict(layer=tag)
        for n,(p,row,label) in enumerate(zip(points,idx,category,strict=True)):
            entity=msp.add_line(p[0],p[1],dxfattribs=tags[label])
            # Row plus zero-based part, placement, face, triangle side, material.
            entity.set_xdata(APP,[(1000,code),(1071,n),*((1071,int(v)) for v in row)])
    lo=np.min(bounds,axis=0)
    hi=np.max(bounds,axis=0)
    doc.set_modelspace_vport(1.12*max((hi-lo)[:2]),(lo[:2]+hi[:2])*.5)
    msp.dxf.extmin=lo
    msp.dxf.extmax=hi
    with target.open('x',encoding='utf8') as stream:doc.write(stream)


def verify(path,book,specs,world,target):
    doc=ezdxf.readfile(target)
    audit=doc.audit()
    check(not audit.errors and not audit.fixes,('DXF audit',target,len(audit.errors),len(audit.fixes)))
    check(doc.units==ezdxf.units.M and doc.dxfversion=='AC1024',('DXF units',target))
    items=iter(doc.modelspace())
    error=0.
    counts=Counter()
    for spec in specs:
        code=spec['code']
        uv,idx,category=read(path,book,spec)
        expected=space(book,spec,uv,world)
        got=np.empty_like(expected)
        addr=np.empty_like(idx)
        actual=[]
        for n in range(len(idx)):
            line=next(items)
            check(line.dxftype()=='LINE',('entity',target,n))
            fields=line.get_xdata(APP)
            check(len(fields)==7 and fields[0].value==code and fields[1].value==n,
                  ('ordered XDATA',target,n))
            addr[n]=[tag.value for tag in fields[2:]]
            tag=line.dxf.layer
            check(tag.startswith(code+'_') and tag in doc.layers,('layer',target,n))
            actual.append(tag[len(code)+1:].lower())
            got[n]=line.dxf.start,line.dxf.end
            counts[tag]+=1
        check(np.array_equal(idx,addr) and np.array_equal(category,actual),('identity',target))
        check(np.isfinite(got).all(),('nonfinite',target))
        error=max(error,float(np.max(np.linalg.norm(got-expected,axis=-1))))
    check(error<=1.e-8 and next(items,None) is None,('coordinates',target,error))
    return dict(name=target.parent.name+'/'+target.name,sha256=sha(target),
                bytes=target.stat().st_size,lines=counts.total(),layers=dict(sorted(counts.items())),
                max_error_m=error)


def export(src,out,only=None):
    book=load(src)
    out.mkdir(parents=True)
    (out/'uv').mkdir()
    (out/'xyz').mkdir()
    result=dict(version='SZ01-dxf/1',mesh=book['mesh'],scene=book['scene'],
                units='m',source_index=sha(src/'index.json'),ezdxf=ezdxf.__version__,
                drawings=[],sample=bool(only))
    by_code={s['code']:s for s in book['slices']}
    for world in (False,True):
        names=BUILDINGS if world else list(by_code)
        for name in names:
            if only and name not in only:continue
            target=location(out,name,world)
            specs=([s for s in book['slices'] if s['asset']==name] if world else [by_code[name]])
            check(len(specs)>0,name)
            draw(src,book,specs,world,target)
            gc.collect()
            item=verify(src,book,specs,world,target)
            gc.collect()
            result['drawings'].append(item)
            print(item['name'],item['lines'],'lines',item['max_error_m'],'m',flush=True)
    if only:check(len(only)==len(result['drawings']),'missing sample')
    else:
        expected=sum(s['segments'] for s in book['slices'])
        for prefix in ('xyz/','uv/'):
            check(sum(p['lines'] for p in result['drawings'] if p['name'].startswith(prefix))==expected,prefix)
    put(out/'audit.json',result)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--only',nargs='+',help='For inspection only, not accepted as a release.')
    args=cli.parse_args()
    export(args.source,args.out,args.only)

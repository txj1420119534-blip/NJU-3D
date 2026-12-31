"""Verify matching CAD, raw cuts, A3 proofs and make a portable set."""
import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path[:0]=[str(HERE),str(BASE/'atlas')]
from cuts import put
from schedule import valid
from records import read,digest,require
from package import archive,safe


def bundle(root,source,cad,ogr,pdf,check,study=None,inspect=False):
    index=source/'index.json'
    sheets=pdf/'plates.json'
    doc=pdf/'Suzhou-Sections.pdf'
    audit=cad/'audit.json'
    src=read(index)
    papers=read(sheets)
    verify=read(check)
    dxf=read(audit)
    gdal=read(ogr)
    model=digest(root/'site/mesh.bin')
    scene=digest(root/'site/campus.json')
    require(all(m['mesh']==model and m['scene']==scene for m in (src,papers,dxf)),
            'unrelated projects')
    require(valid(src) and src['catalog']==digest(root/'blend/catalog.json'),'source')
    extra=src['version']=='SZ01-cuts/2'
    require(papers['version']==('SZ01-A3/2' if extra else 'SZ01-A3/1'),'edition')
    require(extra==bool(read(root/'site/campus.json')['meta'].get('porch',{}).get(
        'garden',{}).get('connection')),'cut set differs from the campus edition')
    require(digest(index)==dxf['source_index']==papers['cuts'] and
            digest(audit)==gdal['audit'] and not (gdal['sample'] or dxf['sample']),
            'partial exchange')
    require(verify['document']==digest(doc)==papers['sha256'] and
            doc.stat().st_size==papers['bytes'],'PDF signature')
    if extra:
        from entry_pages import photos as gallery
        require(study is None,'do not combine editions')
        photos=gallery(root,src)
    else:
        photos={k:root/'cycles/air'/(k+'.png') for k in ('SouthAir','RidgeAbove','MealSky')}
        photos['Both']=root/'ortho/Both.jpg'
    if study:
        from trimcheck import checked
        checked(root,study)
        photos['SouthAir']=study/'air/SouthAir.png'
    require(papers['photos']=={k:digest(file) for k,file in photos.items()} and
            papers['study']==(digest(study/'capture.json') if study else None),'photographs')
    require(papers['paper_mm']==[420,297] and
            len(papers['pages'])==verify['count']==verify['reachable']==(44 if extra else 33) and
            list(papers['pages'])==[r['code'] for r in verify['pages']] and
            all(r['ratio']<.14 and r['dark']>0 and r['links']==papers['pages'][r['code']]['links']
                for r in verify['pages']),'A3 proof')
    files={'Suzhou-Sections.pdf':doc,'cuts/index.json':index,
           'proof/print.json':check,'proof/plates.json':sheets,
           'proof/ezdxf.json':audit,'proof/gdal.json':ogr,
           'NOTICE.txt':BASE/'survey/NOTICE.txt','README.txt':HERE/'readme.txt'}
    if study:files['proof/re-render.json']=study/'capture.json'
    if extra:
        files['proof/section-views.json']=root/'sections/images/run.json'
        files['proof/back-views.json']=root/'sections/back/run.json'
        files['proof/orthographic.json']=root/'ortho/run.json'
    lines={s['code']:s['segments'] for s in src['slices']}
    plans=sum(s['axis']=='z' for s in src['slices'])
    require(len(src['slices'])==len(lines)==(48 if extra else 35)
            and plans==(24 if extra else 19) and min(lines.values())>0,'schedule')
    pages={v for k in papers['pages'] if k not in ('01','00','99') and not k.startswith('K')
           for v in k.split('-')}
    require(pages==set(lines) and {k for k in papers['pages'] if k.startswith('K')}==
            {'K'+str(i+1) for i in range(len(src['assets']))},'cut code on paper')
    for s in src['slices']:
        file=source/safe(s['code']+'.npz')
        require(file.parent==source and digest(file)==s['sha256'],file)
        files['cuts/'+file.name]=file
    want={'uv/'+k+'.dxf':n for k,n in lines.items()}
    for asset in src['assets']:
        want['xyz/'+asset+'.dxf']=sum(s['segments'] for s in src['slices'] if s['asset']==asset)
    require(set(want)==set(gdal['files'])=={row['name'] for row in dxf['drawings']} and
            len(want)==len(dxf['drawings'])==(53 if extra else 38)
            and gdal['total']==sum(want.values())==2*sum(lines.values()) and
            dxf['units']==src['unit']=='m','CAD inventory')
    for row in dxf['drawings']:
        name=safe(row['name'])
        file=cad/name
        alt=gdal['files'][name]
        require(want[name]==row['lines']==alt['count'] and row['max_error_m']<=1.e-8 and
                alt['error_m']<1.e-7 and row['sha256']==digest(file)
                and file.stat().st_size==row['bytes'],name)
        files['cad/'+name]=file
    require(not any(f.is_symlink() for f in files.values()),'linked file')
    if inspect:
        print(src['version'],len(papers['pages']),'pages',len(want),'drawings',
              gdal['total'],'CAD lines',len(files),'inputs')
        return
    output=root/'Suzhou-Sections.zip'
    archive(files,output)
    receipt=read(output.with_suffix('.zip.json'))
    result=dict(model=model,scene=scene,source=digest(index),audit=digest(audit),
                plans=plans,sections=len(lines)-plans,segments=sum(lines.values()),
                drawings=len(want),lines=gdal['total'],ezdxf=dxf['ezdxf'],gdal=gdal['gdal'],
                cad_max_m=max(t['max_error_m'] for t in dxf['drawings']),
                ogr_max_m=max(t['error_m'] for t in gdal['files'].values()),
                pdf=digest(doc),pages=len(papers['pages']),links=verify['links'],
                internal=verify['internal'],resolved=verify['reachable'],
                renderer=[verify['renderer'],verify['poppler']],dpi=verify['dpi'],
                photos=papers['photos'],study=papers['study'],archive=receipt)
    put(root/'qa/final-sections.json',result)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ['root','source','cad','ogr','pdf','check']:p.add_argument(arg,type=Path)
    p.add_argument('--study',type=Path)
    p.add_argument('--inspect',action='store_true',help='Run the input checks without packaging')
    bundle(**vars(p.parse_args()))

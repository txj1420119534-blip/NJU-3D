"""Authenticate same-pose re-renders and build pixel comparison sheets.

The reader only needs the Python standard library. The command-line check
also uses the approved GDAL environment with Pillow, NumPy and OpenCV.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

AIR=('PuAir','SouthAir')
COURT='BambooShade'
CAMERAS={**{k:'air' for k in AIR},COURT:'courts'}
STUDY='Suzhou-Cycles.blend'
MATCH=('view','width','height','samples','denoise','solar','solar_diameter','exposure')
# Actual rectangular pixel windows, origin in the upper left at native size.
REGIONS={
    COURT:[(437,186,132,72,'西二院左端石柱底'),(1100,220,132,72,'右端石柱底'),
           (674,194,264,144,'中间廊板与上部窗框')],
    'PuAir':[(1014,413,264,144,'朴园东侧铺地'),(682,3,264,144,'朴园外侧路口'),
             (361,607,264,144,'朴园门厅与女儿墙')],
    'SouthAir':[(757,532,132,72,'17 号平台入口'),(434,532,132,72,'19 号平台入口'),
                (1080,14,264,144,'远处农田交界')]}


def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def require(test,why):
    if not test:raise ValueError(why)


def captures(folder,names):
    rows=[]
    for group in sorted({CAMERAS[k] for k in names}):
        rows.extend(json.loads(t) for t in (folder/group/'renders.jsonl').read_text().splitlines())
    lookup={r['view']:r for r in rows}
    require(len(rows)==len(lookup) and set(names)<=set(lookup),folder)
    return lookup


def source(root,study,patch,strict=True):
    data=read(study/'study.json')
    require(data['source']==digest(root/'blend/Suzhou.blend') and
            data['model']==digest(root/'site/mesh.bin') and data['scene']==digest(root/'site/campus.json')
            and data['patch']==digest(patch) and data['project']==digest(study/STUDY)
            and data['blender'].startswith('4.5.16'),'source signature')
    layers=read(patch)
    stats=data['stats']
    parts=data['objects']
    require(all(layers[k]==data[k] for k in ('model','scene','stats')) and
            layers['project']==data['source'] and layers['version']=='SZ01-Cycles-caps/1'
            and parts.keys()==layers['edits'].keys(),'patch identity')
    require(stats['objects']==len(parts)==data['reopened'] and
            sum(v['added'] for v in parts.values())==stats['new_triangles'] and
            sum(v['trimmed'] for v in parts.values())==stats['source_faces'] and
            max(v['spill_m'] for v in parts.values())<.00018 and
            stats['sum_symmetric_difference_m2']<stats['redundant_m2']*.001 and
            stats['max_edge_shift_m']<.00018,'geometry')
    if strict:
        require(set(stats['finish_pairs'])=={'fields','public_17','public_18','public_19',
                'public_20'},'material finish corrections required')
        names=set(CAMERAS) if 'underside' in layers else set(AIR)
        require(set(data['cameras'])==set(data['readback'])==names,'missing pose checks')
        if 'underside' in layers:
            foot=layers['underside']
            require(foot['materials']=={'cloud':2,'pearl':9,'alum':6} and
                    foot['soffit_m']==5.074 and .90<foot['trimmed_m2']<.91,
                    'bamboo slab edits')
        source_cams=read(root/'site/campus.json')['cameras']
        for k,gate in data['cameras'].items():
            after=data['readback'][k]
            require(all(after[f]==v for f,v in gate.items() if f!='matrix')
                    and max(abs(a-b) for v,w in zip(gate['matrix'],after['matrix'],strict=True)
                             for a,b in zip(v,w,strict=True))<2.e-6,('camera gate changed',k))
            c=source_cams[k]
            require(abs(gate['focal']-c['lens'])<.00001 and
                    max(abs(gate['matrix'][i][3]-v) for i,v in enumerate(c['eye']))<.00018,
                    ('changed pose',k))
    return data


def checked(root,study,strict=True):
    info=read(study/'capture.json')
    require(info['version']=='SZ01-air/1' and (not strict or info['complete']) and
            set(info['images']) in (set(AIR),set(CAMERAS)) and
            re.fullmatch('[a-zA-Z0-9_-]+[.]json',info['patch_file']),'review version')
    patch=root/'qa'/info['patch_file']
    record=source(root,study,patch,strict)
    require(all(record[k]==info[k] for k in ('source','model','scene','project','patch'))
            and info['checks']==digest(study/'study.json'),'unverified copy')
    for name,im in info['images'].items():
        group=CAMERAS[name]
        require(digest(study/group/(name+'.png'))==im['after'] and
                digest(root/'cycles'/group/(name+'.png'))==im['before'] and
                digest(study/(name+'.jpg'))==im['board'],name)
    if strict:require(set(info['images'])==set(record['cameras']),'missing re-render')
    for r,k in [(study,'new_run'),(root/'cycles','old_run')]:
        require(info[k]==digest(r/'air/renders.jsonl'),'capture settings changed')
        if COURT in info['images']:
            require(info[k+'_court']==digest(r/'courts/renders.jsonl'),'courtyard log changed')
    return info


def assess(before,after):
    import cv2
    import numpy as np
    a,b=[im.max(axis=2) for im in (before,after)]
    def summary(q):
        _,_,stats,_=cv2.connectedComponentsWithStats((q<5).astype('u1'))
        return dict(under_3=int((q<3).sum()),under_5=int((q<5).sum()),
                    largest_under_5=int(stats[1:,4].max(initial=0)),under_51=int((q<51).sum()))
    return dict(old=summary(a),new=summary(b),recovered=int(((a<3)&(b>=16)).sum()),
                introduced=int(((b<3)&(a>=16)).sum()),
                mean_abs_rgb=float(np.abs(before.astype('f4')-after).mean()))


def comparisons(study,name,images):
    from PIL import Image,ImageDraw
    import numpy as np
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'film'))
    from stops import face,DARK,MUTED,WINE,PAGE
    sheet=Image.new('RGB',(1180,1240),PAGE)
    label=face('Noto Sans CJK SC:style=Medium',22)
    head=face('Noto Serif CJK SC:style=Bold',34)
    small=face('Noto Sans CJK SC',18)
    pen=ImageDraw.Draw(sheet)
    width,height=images[0].size
    title={'PuAir':'朴园','SouthAir':'西区科研组团',COURT:'竹院廊板'}[name]
    pen.text((48,28),title+'　/　同机位复渲',fill=DARK,font=head)
    pen.text((1132,43),f'{name}   ·   {width} × {height}   ·   Cycles  10 spp',
             anchor='ra',fill=MUTED,font=small)
    pen.line((48,91,1132,91),fill=WINE,width=2)
    for x,tag in [(48,'原整校'),(604,'修订副本')]:pen.text((x,103),tag,font=label,fill=WINE)
    result=[]
    for j,(x,y,w,h,tag) in enumerate(REGIONS[name]):
        top=188+350*j
        box=(x,y,x+w,y+h)
        crops=[im.crop(box) for im in images]
        zoom=528//w
        require(w*zoom==528 and h*zoom==288,'wrong aspect')
        for crop,x0 in zip(crops,[48,604],strict=True):
            sheet.paste(crop.resize((528,288),Image.Resampling.NEAREST),(x0,top))
        pen.text((48,top-39),tag,fill=DARK,font=label)
        pen.text((1132,top-34),f'左上角 ({x}, {y})    ·    {w} × {h} px    ·    {zoom} 倍',
                 fill=MUTED,font=small,anchor='ra')
        result.append(dict(box=box,title=tag,**assess(*map(np.asarray,crops))))
    pen.text((48,1195),'同一门幅、光照、曝光与采样。局部采用整倍最近邻放大，定量比较读取原始 PNG。',
             font=small,fill=MUTED)
    board=study/(name+'.jpg')
    with board.open('xb') as stream:sheet.save(stream,'JPEG',quality=94,subsampling=0,optimize=True)
    return result,digest(board)


def check(root,patch,study,trial):
    import numpy as np
    from PIL import Image
    before=root/'cycles'
    data=source(root,study,patch,not trial)
    require(patch.resolve().parent==(root/'qa').resolve(),'patch directory')
    meta={k:data[k] for k in ('source','project','model','scene','patch','blender','reopened')}
    meta.update(version='SZ01-air/1',complete=not trial,patch_file=patch.name,
                checks=digest(study/'study.json'),old_run=digest(before/'air/renders.jsonl'),
                new_run=digest(study/'air/renders.jsonl'),images={})
    names=list(AIR)
    if COURT in data.get('cameras',{}):
        names.append(COURT)
        meta.update(old_run_court=digest(before/'courts/renders.jsonl'),
                    new_run_court=digest(study/'courts/renders.jsonl'))
    old,new=captures(before,names),captures(study,names)
    for name in names:
        o,n=old[name],new[name]
        size=(1280,720) if name==COURT else (1344,756)
        require(all(n[k]==o[k] for k in MATCH) and
                (o['width'],o['height'],o['samples'],o['denoise'])==(*size,10,True),
                'changed settings')
        images=[]
        sig=[]
        for folder,capture in [(before,o),(study,n)]:
            file=folder/CAMERAS[name]/(name+'.png')
            require(file.stat().st_size==capture['bytes'] and not file.is_symlink(),file)
            with Image.open(file) as png:
                require(png.format=='PNG' and png.size==size,file)
                images.append(png.convert('RGB'))
            sig.append(digest(file))
        stats=assess(*map(np.asarray,images))
        details,board=comparisons(study,name,images)
        print(name,stats,flush=True)
        # In the bamboo court the shaded foliage is naturally dark. Test
        # the two exact corners separately from the rest of the scene.
        require(stats['mean_abs_rgb']<5. and stats['introduced']<(64 if name==COURT else 10) and
                stats['new']['under_3']<stats['old']['under_3'],'check new damage')
        if not trial:
            if name==COURT:
                require(all(row['recovered']>.92*row['old']['under_3'] and
                            row['old']['under_3']>160 and row['new']['under_5']<15
                            for row in details[:2]),'soffit corners')
            elif name=='PuAir':
                require(stats['recovered']>6000 and stats['new']['largest_under_5']<70,name)
            else:
                require(stats['new']['under_3']<50 and
                        details[2]['new']['under_51']<details[2]['old']['under_51']*.33,
                        (name,'lab paving or overlapping fields remain',details))
        meta['images'][name]=dict(before=sig[0],after=sig[1],metrics=stats,
                                  windows=details,board=board,original=o,capture=n)
    with (study/'capture.json').open('x',encoding='utf8') as out:
        print(json.dumps(meta,ensure_ascii=False,indent=1,allow_nan=False),file=out)
    checked(root,study,not trial)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ['root','patch','study']:p.add_argument(arg,type=Path)
    p.add_argument('--trial',action='store_true',help='Inspect an early study. Not for publication.')
    check(**vars(p.parse_args()))

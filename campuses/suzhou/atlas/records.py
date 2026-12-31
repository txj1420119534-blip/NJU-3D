"""Build the atlas index from source data and measured delivery artefacts."""
from pathlib import Path
from collections import Counter
import csv
import hashlib
import json
import math
import re
import sys
import zipfile

from PIL import Image

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path[:0]=[str(BASE/'campus'),str(BASE/'film'),str(HERE)]
from ridge import PROFILE
from stops import entries
from plan import layout

ANGLES={'Asset_View':'斜视','Asset_Plan':'俯视','Asset_Front':'正面',
        'Asset_Right':'右面','Asset_Back':'背面','Asset_Left':'左面',
        'Asset_Court':'庭院','Asset_River':'临水','Asset_Return':'回廊'}


def require(ok,reason):
    if not ok:raise ValueError(reason)


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def encoded_hash(data):
    return hashlib.sha256(json.dumps(data,ensure_ascii=False,separators=(',',':'),
                                     allow_nan=False).encode('utf8')).hexdigest()


def courts(web,tour):
    """Project seven control centres to the measured first-floor polyline.

    A route running around a bamboo bed need not pass through its centre.
    Retain the lateral offset and the first of equal outbound/return matches.
    """
    keys={
        'west_north':('西北院','Brook','从石带和树下望向砖廊。'),
        'west_mid':('西中院','BambooShade','沿种植池外绕行，查看竹林、玻璃转角和上层开间。'),
        'west_south':('西南院','WestThree','穿过庭院进入山侧南厅，沿池边折返。'),
        'east_north':('东北院','CourtEast','从架空层向东，观察两翼之间的庭院。'),
        'east_south':('东南院','CourtSouth','从院内回望教学翼，继续到南侧电梯。'),
        'ridge_light':('中央光廊','Light','沿中部采光带看悬梯、木平台和跨层联系。'),
        'east_mid':('东中院','EastMiddle','东西向穿过桥下走廊。南端室外大阶梯在另一处。')
    }
    require(set(keys)=={p['name'] for p in web['shafts']},'court controls')
    stations=[]
    for p in web['shafts']:
        name,camera,note=keys[p['name']]
        require(camera in web['cameras'],camera)
        center=p['center'][:2]
        length=0.
        candidates=[]
        for a,b in zip(tour['dots'],tour['dots'][1:]):
            if length>=tour['events'][0]['at']-.0001:break
            span=math.dist(a,b)
            dx,dy=b[0]-a[0],b[1]-a[1]
            f=min(1.,max(0.,((center[0]-a[0])*dx+(center[1]-a[1])*dy)/(span**2)))
            delta=math.dist(center,[a[0]+f*dx,a[1]+f*dy])
            candidates.append((round(delta,5),length+f*span))
            length+=span
        lateral,at=min(candidates)
        require(lateral<5. and at<tour['events'][0]['at'],name)
        stations.append(dict(label=name,camera=camera,key=p['name'],center=center,
                             at=round(at,5),gap=lateral,note=note))
    require(len(stations)==7,'court count')
    return sorted(stations,key=lambda k:k['at'])


def indoor_info(root,web,source,files,north=False):
    """Demand proof from the same collision stream as the released walks."""
    qa=root/('qa/inside1' if north else 'qa')
    doc=read(qa/'final-indoor.json')
    tours=web['indoor']
    plans=web['cutmap']
    require(doc['model']==web['model'] and doc['scene']==source,'indoor model')
    require(doc['itineraries']==encoded_hash(tours[:8]),'different indoor route')
    levels=dict(nanyong=9,library=8,canteen_17=2)
    if north:levels.update(tianshu=3,wenzheng=2)
    require(plans['cm'] and plans['cut']==1.21 and
            {k:len(v) for k,v in plans['buildings'].items()}==
            levels,'floor inventory')
    require(len(doc['paths'])==8 and len(tours)==(15 if north else 8) and
            len({t['key'] for t in tours})==len(tours) and len(doc['results'])==16,'indoor coverage')
    for rate in (1,8):
        runs=[r for r in doc['results'] if r['rate']==rate]
        require(sum(t['rides'] for t in runs)==34,rate)
        for t,r in zip(tours[:8],runs,strict=True):
            p=doc['paths'][t['key']]
            require(t['key']==r['name'] and len(t['events'])==len(p['stops'])==r['rides'] and
                    abs(t['metres']-r['walk'])<.01 and r['drift']<.004 and
                    p['trace'][0][0]==0 and abs(p['trace'][-1][0]-r['walk'])<.001,t['key'])
    stats=doc['stats']
    require(stats['movers']==100 and stats['rays']==62*stats['poses'] and
            all(stats[k]['side_min_m']>=.385 for k in ('ground','passenger','call')) and
            stats['figures']['nearest'][0]['m']>=.385,'indoor clearance')
    people=read(qa/'final-figures.json')
    graph=root/'qa/links/direct1/pathways.json' if north else BASE/'guide/pathways.json'
    require(people['model']==web['model'] and people['graph']==digest(graph) and
            people['segments']==(426180 if north else 425798) and
            people['nearest'][0]['m']>=.18,'street figures')
    if north:
        from entry_trace import entrance
        doc['paths'].update(entrance(root,web,source,files))
    elif not files.preview:
        require(read(BASE/'evidence/indoor.json')['proof']==digest(qa/'final-indoor.json') and
                digest(BASE/'evidence/street-figures.json')==digest(qa/'final-figures.json'),
                'proof and publication differ')
    for name in ('final-indoor','final-figures'):
        files.add(qa/(name+'.json'),'proof/'+name+'.json')
    files.write('source/indoor.json',json.dumps(tours,ensure_ascii=False,separators=(',',':')))
    stations=courts(web,next(t for t in tours if t['key']=='courts'))
    files.write('source/courts.json',json.dumps(stations,ensure_ascii=False,indent=2)+'\n')
    return dict(indoor=tours,paths=doc['paths'],cutmap=plans,courts=stations)


def site_info(root,html):
    # Do not decode or re-encode the mesh. Compare its embedded identity to
    # the same SJ01 file consumed by Blender, the GLBs and the camera paths.
    scene=root/'site'/'campus.json'
    campus=read(scene)
    with html.open('rb') as f:header=f.read(16*1024*1024)
    data=json.loads(header.split(b'<script id="data" type="application/json">',1)[1]
                    .split(b'</script>',1)[0])
    require(data['model']==digest(root/'site'/'mesh.bin'),'walk and campus meshes differ')
    north='horizon' in campus['meta']
    require(len(campus['cameras'])==len(data['cameras'])==(1436 if north else 1406) and
            data['cameras'].keys()==campus['cameras'].keys(),'camera catalogue')
    require(len(data['route'])==len(campus['route'])==6330 and data['fps']==24,'frame count')
    chapters=campus['meta']['chapters']
    require(len(chapters)==len(data['chapters'])==59,'chapter count')
    frame=1
    for original,web in zip(chapters,data['chapters'],strict=True):
        require(original['first']==frame and original['last']>=frame and
                all(web[k]==original[k] for k in ('first','last','title','kind')),original)
        frame=1+original['last']
    require(frame-1==len(data['route']),'last film frame')
    require(read(root/'qa/site.json')['summary']==campus['summary'],'different geometry report')
    return campus,data,digest(scene)


def get_plan(root,site,web,scene_hash,files):
    rows=list(entries(site))
    require(len(rows)==len(web['marks'])==59,'map control count')
    require(len({r['camera'] for r in rows})==59,'duplicate arrival camera')
    ortho=root/'ortho'
    record=read(ortho/'run.json')
    require(record['source_sha256']==scene_hash and record['frames']==['Both'],'plan render')
    with Image.open(ortho/'Both.jpg') as image:
        require(image.size==(record['width'],record['height']),'orthophoto size')
        plan=layout(site['cameras']['Both'],rows,*image.size)
    plan['src']=files.add(ortho/'Both.jpg','ortho/Both.jpg')
    files.add(ortho/'run.json','proof/ortho.json')
    if not files.preview:
        rec=read(root/'stills/run.json')
        require(rec['source_sha256']==scene_hash and rec['frames']==[p['camera'] for p in rows] and
                (rec['width'],rec['height'],rec['spp'])==(1280,720,9),'arrival renders')
        files.add(root/'stills/run.json','proof/stills.json')
        csvfile=root/'starts/positions.csv'
        with csvfile.open() as stream:table=list(csv.DictReader(stream))
        require(len(table)==len(rows) and all(all(str(v)==b[k] for k,v in a.items()
            if k not in ('standing','point','tag')) for a,b in zip(rows,table,strict=True)),'CSV positions')
        files.add(csvfile,'starts/positions.csv')
        for i in range(1,5):
            name=f'starts/starts-{i}.jpg'
            files.add(root/name,name)
    for i,(p,m) in enumerate(zip(rows,web['marks'],strict=True),1):
        require(int(p['id'])==i==m['id'] and p['camera']==m['walk'] and p['name']==m['name'] and
                p['view']==m['stop'] and p['map_confidence']==m['grade'] and
                math.dist([p['map_x_m'],p['map_y_m']],m['xy'])<.002,p['camera'])
        for k in ('kind','study','relation'):p[k]=m[k]
        name=f"stills/{p['camera']}.jpg"
        p['photo']=None
        if not files.preview or (root/name).is_file():
            with Image.open(root/name) as image:
                require(image.size==(1280,720),name)
                image.verify()
            p['photo']=files.add(root/name,name)
    require(Counter(m['relation'] for m in rows)==dict(primary=52,host=4,nearby=3),
            'site/building links')
    return rows,plan


def packed_glbs(root,files,manifest):
    """Support N8 builds whose verified GLB masters live only in the ZIP."""
    report=read(root/'qa/final-exchange.json')
    ref=report['editions']['glb']
    path=root/'Suzhou-GLB.zip'
    require(not path.is_symlink() and ref['main'].get('member_of')==path.name and
            ref['package']==dict(file=path.name,bytes=path.stat().st_size,sha256=digest(path)),
            'GLB source archive changed')
    require(report['model']==digest(root/'site/mesh.bin') and
            report['scene']==digest(root/'site/campus.json'),'GLB source model')
    with zipfile.ZipFile(path) as pack:
        entries=pack.namelist()
        require(len(entries)==len(set(entries)) and
                {k for k in entries if k.lower().endswith('.glb')}==manifest.keys(),'GLB inventory')
        for key in ['NOTICE.txt','catalog.json','manifest.json']:
            require(hashlib.sha256(pack.read(key)).hexdigest()==digest(root/'glb'/key),key)
        for key,row in manifest.items():
            receipt=report['files'][key]
            require(receipt['sha256']==row['sha256'] and not (root/'glb'/key).is_symlink() and
                    not (root/'glb'/key).exists(),('mixed GLB inputs',key))
            files.glb_member(pack,key,receipt)


def verify_exports(root,files,group,site):
    """Require a real readback for every member. No files selected by glob."""
    names={'Suzhou'}|{v['id'] for v in group.values()}
    qa=root/'qa'
    for ext,directory in [('blend','Blender'),('glb','GLB')]:
        checks=[]
        for suffix in ('','_site'):
            fp=qa/(ext+suffix)/'checks.json'
            report=read(fp)
            require(report['blender'].startswith('4.5.16'),fp)
            checks.extend(report['items'])
            files.add(fp,'proof/'+ext+suffix+'.json')
        require({row['filename'] for row in checks}=={n+'.'+ext for n in names} and
                len(checks)==len(names)==77,ext)
        manifest={row['filename']:row for row in checks}
        packed=files.full and ext=='glb' and not (root/'glb/Suzhou.glb').exists()
        for name,row in manifest.items():
            require(row['max_world_error_bound']<.001 and not row['missing'],name)
            # A visitor pack carries the reports but not the editable binaries.
            if files.full and not packed:files.add(root/ext/name,directory+'/'+name,row['sha256'])
        if packed:packed_glbs(root,files,manifest)
        main=manifest['Suzhou.'+ext]
        require(main['instances']==site['summary']['instances'] and
                main['meshes']==site['summary']['parts'] and
                main['triangles']==site['summary']['triangles'],ext)
        if ext=='blend':
            require(main['framing']['count']==len(site['cameras']) and
                    main['motion']['frames']==len(site['route']),'Blender cameras')
        else:
            names_seen=[]
            for suffix in ('','_site'):
                fp=qa/('khronos'+suffix)/'summary.json'
                validation=read(fp)
                require(validation['validator']=='2.0.0-dev.3.10' and
                        not any(validation[k] for k in ('errors','warnings','truncated')),fp)
                for item in validation['assets']:
                    name=item['name']
                    require(manifest[name]['sha256']==item['sha256'],name)
                    names_seen.append(name)
                files.add(fp,'proof/khronos'+suffix+'.json')
            require(sorted(names_seen)==sorted(manifest),'validator coverage')
    if files.full:
        for src,dst in [('blend','Blender'),('glb','GLB')]:
            files.add(root/src/'catalog.json',dst+'/catalog.json')
            files.add(BASE/'survey/NOTICE.txt',dst+'/NOTICE.txt')
        files.add(root/'glb/manifest.json','GLB/manifest.json')


def asset_info(root,site,web,scene_hash,files):
    catalog=read(root/'blend/catalog.json')['bundles']
    study={a['key']:a for a in web['studies']}
    require(len(catalog)==len(study)==76 and catalog.keys()==study.keys(),'incomplete assets')
    ids={v['id'] for v in catalog.values()}
    require(len(ids)==76 and all(re.fullmatch(r'suzhou_[a-z0-9_]+',s) for s in ids),'asset ID')
    plates={}
    pairs={}
    north='horizon' in site['meta']
    if not files.preview:
        verify_exports(root,files,catalog,site)
        for k in ['plates','details']:
            files.add(root/k/'index.json','proof/'+k+'.json')
        plate_doc=read(root/'plates/index.json')
        plates=plate_doc['items']
        require(plate_doc['studio'] and plate_doc['width']==1280 and plate_doc['spp']==9
                and plates.keys()==catalog.keys(),'elevations')
        require(sum(len(p['views']) for p in plates.values())==459,'elevation count')
        detail_doc=read(root/'details/index.json')
        pairs=detail_doc['items']
        required={k for k,a in catalog.items() if a.get('details')}
        require(len(pairs)==(15 if north else 13) and detail_doc['total_pairs']==
                sum(len(r['cameras']) for r in pairs.values())==(57 if north else 41) and
                (detail_doc['width'],detail_doc['height'],detail_doc['spp'])==(1280,720,9) and
                detail_doc['source']==scene_hash and pairs.keys()==required,'detail views')
        for key,row in pairs.items():
            spec=catalog[key]
            require(row['anchor']==spec['anchor'] and
                    row['cameras'].keys()==spec['details'].keys(),key)
            for name,view in row['cameras'].items():
                cam=spec['details'][name]
                require(view['camera']==cam and view['frustum_vertices']>=25 and
                        0<=view['max_px']<=1.e-5 and 0<=view['max_placement32_px']<=.25 and
                        view['local']==key+'/'+name+'.jpg' and
                        view['campus']=='campus/'+cam['source_camera']+'.jpg',(key,name))
    result=[]
    for key,a in catalog.items():
        w=study[key]
        require(w['title']==a['title'] and w['triangles']==a['triangles'] and
                w['id']==a['map_id'] and len(a['pieces'])==w['instances'] and
                max(abs(i-j) for i,j in zip(w['anchor'],a['anchor'],strict=True))<.0002,key)
        row={k:a[k] for k in ('title','id','map_id','forward','anchor','bounds_m','triangles')}
        parent=a.get('alternate_of',[])
        require(set(parent)<=ids and bool(parent)==w['unit'],key)
        children=[q['id'] for q in catalog.values() if a['id'] in q.get('alternate_of',[])]
        labels=[label for label,z in w.get('below',[])]
        labels.extend(str(i+1)+'F' for i in range(len(w.get('levels',[]))))
        row.update(key=key,instances=len(a['pieces']),levels=labels,alternate_of=parent,contains=children)
        if files.full and not files.preview:
            row.update(blend='Blender/'+a['id']+'.blend',glb='GLB/'+a['id']+'.glb')
        row['images']=asset_images(root,key,a,plates.get(key),pairs.get(key),files)
        if north and key=='west_garden':
            row['images'].extend(garden_images(root,a,files))
        result.append(row)
    require(sum(bool(a['alternate_of']) for a in result)==22,'standalone units')
    return result


def asset_images(root,key,a,plate,pairs,files):
    images=[]
    def record(family,label,path,sha=None):
        if files.preview and not (root/path).is_file():return
        src=files.add(root/path,path,sha)
        images.append(dict(group=family,label=label,src=src))
    if plate:
        require(plate['id']==a['id'] and set(plate['views'])<=ANGLES.keys(),key)
        require(set(list(ANGLES)[:6])<=plate['views'].keys(),key)
    record('整栋图版','整栋图版','plates/'+key+'/plate.jpg',plate and plate['plate_sha256'])
    for name,label in ANGLES.items():
        if plate and name not in plate['views']:continue
        spec=plate and plate['views'][name]
        if spec:require(spec['file']==name+'.jpg',name)
        record('逐面',label,'plates/'+key+'/'+name+'.jpg',spec and spec['sha256'])
    if pairs:
        require(pairs['asset']==a['id'],key)
        record('局部对照','分栋与整校','details/'+key+'/pair.jpg',pairs['pair_sha256'])
        for number,c in enumerate(pairs['cameras'].values(),1):
            record('局部对照',f'{number} 分栋','details/'+c['local'],c['local_sha256'])
            record('局部对照',f'{number} 整校','details/'+c['campus'],c['campus_sha256'])
    return images


def garden_images(root,asset,files):
    """Keep the catalogued cameras and add six independent, tighter framings."""
    folder=root/'qa/gardenfocus2'
    if files.preview and not (folder/'index.json').is_file():return []
    sys.path.insert(0,str(BASE/'porch'))
    from garden_focus import inspect_frames
    meta=inspect_frames(root,folder)
    require(meta['id']==asset['id'] and meta['all_m']==asset['bounds_m'] and
            meta['triangles']==asset['triangles'],'different west garden')
    files.add(folder/'index.json','proof/garden.json')
    result=[]
    for name in ['plate',*meta['views']]:
        label='六视图' if name=='plate' else ANGLES[name]
        sha=meta['plate_sha256'] if name=='plate' else meta['views'][name]['sha256']
        file=name+'.jpg'
        path=files.add(folder/file,'focus/west_garden/'+file,sha)
        result.append(dict(group='水榭近景',label=label,src=path))
    return result


def index_data(root,html,files):
    site,web,source=site_info(root,html)
    north='horizon' in site['meta']
    places,plan=get_plan(root,site,web,source,files)
    assets=asset_info(root,site,web,source,files)
    require({p['study'] for p in places}<={a['key'] for a in assets},'broken location target')
    frame={k:site['frame'][k] for k in ('epsg','E0','N0')}
    result=dict(places=places,plan=plan,assets=assets,summary=site['summary'],profile=PROFILE,
                chapters=site['meta']['chapters'],frame=frame,model=web['model'],scene=source,
                full=files.full,preview=files.preview,north=north)
    if 'guide' in web:
        require(web['guide']['model']==web['model'] and web['guide']['scene']==source,'wrong walks')
        result['guide']=web['guide']
        qa=root/('qa/links/direct1/final-guide.json' if north else 'qa/final-guide.json')
        graph=qa.parent/'pathways.json' if north else BASE/'guide/pathways.json'
        require(read(graph)==web['guide'],'guide release')
        if not files.preview or qa.is_file():
            proof=read(qa)
            require(proof['graph']==digest(graph),'walk evidence')
            require(proof['routes']==3422 and proof['model']==web['model'] and
                    all(r['ok'] for r in proof['results']) and
                    len(proof['profiles'])==len(web['guide']['edges'])*2,'walk coverage')
            result['sections']=proof['profiles']
            files.add(qa,'proof/final-guide.json')
            files.add(graph,'source/pathways.json')
    elif not files.preview:
        raise ValueError('No ground routes in final HTML')
    if 'indoor' in web:
        result.update(indoor_info(root,web,source,files,north))
    elif not files.preview:
        raise ValueError('No indoor routes in final HTML')
    return result,site

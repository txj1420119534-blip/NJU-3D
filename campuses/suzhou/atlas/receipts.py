"""Bind the N8 exchange evidence to actual GLB and Blender members."""
from records import digest,require


def texture_maps(r,table,mode):
    """Validate the UV coverage ledger against the Khronos and import reports."""
    main=mode=='campus'
    suffix='_site' if main else ''
    folder='khronos'+suffix
    summary=r.read(folder+'/summary')
    doc=r.read('uv'+suffix)
    require(summary['mode']==doc['mode']==mode and
            doc['validator']==summary['validator']=='2.0.0-dev.3.10','validator release')
    selected={k for k in table if k.endswith('.glb') and (k=='Suzhou.glb')==main}
    rows={v['name']:v for v in summary['assets']}
    found={v['name']:v for v in doc['assets']}
    require(selected==rows.keys()==found.keys() and
            len(selected)==len(doc['assets'])==len(summary['assets'])==(1 if main else 76),
            ('GLB names',mode))
    keys=set(doc['totals'])
    require({'uv_untextured','uv_textured','primitives','maps','nodes','instances',
             'materials','meshes','triangles'}<=keys,'UV counts')
    for key,v in found.items():
        row=rows[key]
        report=r.root/'qa'/folder/(key+'.json')
        r.add(report,report.name)
        require(v['sha256']==row['sha256']==table[key]['sha256'] and
                v['report_sha256']==digest(report) and
                all(v[k]==table[key][k] for k in ['meshes','instances','triangles']),key)
        require(all(type(v[k]) is int and v[k]>=0 for k in keys) and
                not any(row[t] for t in ('errors','warnings','hints','truncated')) and
                v['primitives']==v['uv_textured']+v['uv_untextured'] and
                v['uv_untextured']==row['infos'],('UV',key))
    total={k:sum(v[k] for v in found.values()) for k in keys}
    require(total==doc['totals'] and total['uv_untextured']==summary['infos'] and
            not any(summary[t] for t in ('errors','warnings','hints','truncated')),
            ('UV aggregate',mode))
    return doc['totals']


def lighting(r,table,group,mode):
    """Check strip identifiers, corner errors and local camera registration."""
    main=mode=='campus'
    model=digest(r.root/'site/mesh.bin')
    scene=digest(r.root/'site/campus.json')
    source=r.read('lamps3')
    mount=r.read('lampcheck3')
    doc=r.read('lights_site' if main else 'lights')
    require(source['model']==mount['mesh']==doc['model']==model and
            source['scene']==mount['scene']==doc['catalogue']==scene and
            source['estimated'] and doc['blender'].startswith('4.5.16'),'lamp sources')
    lamps=source['lights']
    require({k:len(v) for k,v in lamps.items()}==dict(tianshu=86,wenzheng=33) and
            len(mount['checks'])==119 and mount['strips']==104 and mount['points']==595 and
            not mount['failures'] and all(a['ok'] for a in mount['checks']),'lamp layout')
    census={(k,t['name'],t['kind']) for k,v in lamps.items() for t in v}
    require(len(census)==119 and census==
            {(t['owner'],t['key'],t['kind']) for t in mount['checks']},'mount IDs')
    expected={'Suzhou.blend':set(lamps)} if main else {
        group[k]['id']+'.blend':{k} for k in lamps}
    require(len(doc['scenes'])==len(expected) and
            {a['file'] for a in doc['scenes']}==expected.keys(),'lighting scenes')
    result={}
    for item in doc['scenes']:
        name=item['file']
        require(item['sha256']==table[name]['sha256'] and
                item['rigs'].keys()==expected[name],name)
        for key,test in item['rigs'].items():
            types={t['name']:t['kind'] for t in lamps[key]}
            rows=test['checks']
            corners=[]
            require(not result.get(key) and {t['fixture'] for t in rows}==types.keys() and
                    len(rows)==len(types)==test['count'],(name,key))
            for row in rows:
                errs=row['corner_errors_m']
                require(0<=row['error_m']<.00005 and 0<=row['basis_max']<.000002 and
                        0<=row['size_error_m']<.000005 and
                        len(errs)==(4 if types[row['fixture']]=='strip' else 0) and
                        all(0<=x<.0001 for x in errs),row['fixture'])
                corners.extend(errs)
            poses=test['poses']
            cameras=source['details'][key].split()
            require(poses['count']==len(cameras)==(10 if key=='tianshu' else 6) and
                    {q['source_camera'] for q in group[key]['details'].values()}==set(cameras)
                    and 0<=poses['max_eye_m']<.0001 and 0<=poses['max_basis_component']<.00001,
                    (key,'camera locations'))
            require(len(corners)==test['corners'] and max(corners)==test['max_corner_m'] and
                    max(t['error_m'] for t in rows)==test['max_error_m'],'lamp aggregates')
            result[key]={k:v for k,v in test.items() if k!='checks'}
    require(sum(v['corners'] for v in result.values())==416,'fixture corners')
    return result

"""Combine executed acceptance reports. Refuse partial runs and mixed versions."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from records import read,require,digest,verify_exports


def file(path):
    return dict(file=path.name,bytes=path.stat().st_size,sha256=digest(path))


class Reports:
    def __init__(self,root):
        self.root=root
        self.known={}

    def read(self,name):
        p=self.root/'qa'/(name+'.json')
        self.known[name]=digest(p)
        return read(p)

    def add(self,path,name):
        self.known[str(path.relative_to(self.root/'qa')).removesuffix('.json')]=digest(path)


def survey(r,site,args):
    controls=r.read('survey/controls/check')
    data=r.read('survey/sections')
    s=r.read('site')
    require(controls['places']==59 and s['summary']==site['summary'],'control points or version')
    require(len(s['courts'])==7 and len(data['roof'])==31 and data['rms_m']<.14,'court/profile')
    require(data['plan']['test_rms_m']<.9 and controls['validation']['count']==9,'plan checks')
    places=r.read('survey/room')
    room={}
    for name,a in places.items():
        require(a['seats']==a['places_supported'] and not a['errors'],name)
        require(a['minimum_headroom_xy_m'][0]>=2.1 and len(a['sight'])==5,name)
        require(all(z['clear']==a['seats'] and z['blocked']==0 for z in a['sight'].values()),name)
        room[name]=dict(seats=a['seats'],sightlines=5*a['seats'],min_headroom_m=a['minimum_headroom_xy_m'][0])
    require(sum(a['seats'] for a in room.values())==1058 and len(room)==4,'rooms')
    lifts=r.read('survey/shaft')
    require(len(lifts)==8 and not any(a['hits'] for a in lifts),'shafts')
    stair=r.read('survey/stair')
    field=r.read('survey/stand')
    slabs=r.read('survey/slab/report')
    require(not stair['failures'] and not stair['unmatched_edges'] and stair['checks']==1044,'stairs')
    require(not field['failures'] and field['rises']==36,'west stand')
    require(slabs['count']==27 and not slabs['failed'],'slab checks')
    green=r.read('survey/tree')
    require(not green['overlap'] and not green['drive']['conflicts'] and
            all(not green[k]['intrusions'] for k in ('bridges','ridge')),'tree intrusions')
    props=r.read('bearing')
    require(not props['failures'] and not props['close_pairs'],'furniture footprint')
    branch=r.read('survey/branch')
    heights={}
    for loc,a in branch['routes'].items():
        lowest=a['minimum']['gap_m']
        require(not a['conflicts'] and lowest>=branch['limit_m'],loc)
        heights[loc]=lowest
    bank=r.read('survey/rim/report')
    walk=r.read('survey/trail/report')
    require(walk['steps']==74 and not any(walk[k]['hits'] for k in ['clearance','understorey']),'trail')
    for k in ('s_lake','crest'):
        a=bank[k]
        require(not (a['gap'] or a['terrain'] or a['trees']['hits'] or a['shrubs']['hits']),k)
    water=r.read('survey/garden')
    for k,row in water.items():
        require(abs(row['double_m2'])<.001 and row['terrain_inside_m2']==0 and row['uncovered_m2']<.001,k)
    bay=r.read('survey/bay')
    # Fixed image columns intersect the measured shoreline more than once.
    # Count all water intervals >100 m, then apply the same metric bounds
    # as survey/baycheck.py to the nearest and farthest endpoints.
    intervals={int(c['col']):c['segments'] for c in bay['columns']}
    require(len(bay['columns'])==9 and intervals=={
        118:1,471:1,1007:1,1528:1,1920:1,2357:2,2826:1,3294:1,3775:2},'lake sections')
    require(bay['plane_max_m']<1e-5 and bay['shore_delta_m2']/bay['area_m2']<1e-6
            and bay['overlap_ground_m2']<25 and bay['overlap_canal_m2']<1
            and all(2950<c['near_m']<3900 and 12700<c['far_m']<15600 for c in bay['columns']),
            'lake projection')
    return dict(controls=controls,independent_plan_rms_m=data['plan']['test_rms_m'],courts=s['courts'],
                profile=dict(count=len(data['roof']),fit_rms_m=data['rms_m'],max_m=data['max_abs_m']),
                rooms=room,shaft_travel_m={v['car']:v['travel_m'] for v in lifts},
                stairs=dict(risers=stair['risers'],probes=stair['checks'],unmatched=stair['unmatched_edges']),
                stand_section_rms_m=field['section_rms_m'],slab_checks=slabs['count'],
                trees=green['trees'],min_leaf_m=heights,
                trail=dict(treads=walk['steps'],rise_m=walk['height_m'],xy_rms_m=walk['rms_xy']),
                south_bank=dict(stations=bank['s_lake']['stations'],treads=bank['s_lake']['treads']),
                east_west_water_m2=[water[k]['water_m2'] for k in ['east','west']],
                taihu_intervals=intervals,furniture={k:props[k] for k in
                    ['samples','instances','envelopes','failures']})


def exchange(r,site,args):
    root=r.root
    group=read(root/'blend/catalog.json')['bundles']
    r.full=False
    verify_exports(root,r,group,site)
    table={}
    packs={}
    for folder,label in [('blend','Blender'),('glb','GLB')]:
        bundle=root/('Suzhou-'+label+'.zip')
        main=root/folder/('Suzhou.'+folder)
        sections={}
        with zipfile.ZipFile(bundle) as pack:
            require(pack.testzip() is None,bundle)
            require(len(pack.namelist())==len(set(pack.namelist())),bundle)
            for suffix in ('','_site'):
                obs=r.read(folder+suffix+'/checks')
                entries=obs['items']
                for entry in entries:
                    key=entry['filename']
                    p=root/folder/key
                    with pack.open(key) as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
                    require(digest(p)==sha==entry['sha256'],key)
                    if key in table:raise ValueError(key)
                    table[key]=dict(bytes=p.stat().st_size,sha256=sha,meshes=entry['meshes'],
                                    instances=entry['instances'],triangles=entry['triangles'],
                                    bound_m=entry['max_world_error_bound'],packed=entry['packed_images'])
                sections['campus' if suffix else 'individual']=dict(count=len(entries),
                      max_bound_mm=1000*max(a['max_world_error_bound'] for a in entries),
                      peak_mib=obs['peak_mib'],blender=obs['blender'])
        packs[folder]=dict(package=file(bundle),main=file(main),readback=sections)
    for name,a in table.items():
        if not name.endswith('.glb'):continue
        b=table[name[:-4]+'.blend']
        require(all(a[k]==b[k] for k in ('meshes','instances','triangles')),name)
    khronos={}
    for key in ('khronos','khronos_site'):
        v=r.read(key+'/summary')
        khronos[v['mode']]={k:v[k] for k in ('validator','errors','warnings','infos','hints','truncated')}
    repeats=r.read('repeats')
    require(len(repeats)==4,'repeat sample')
    return dict(assets=len(group),alternates=sum('alternate_of' in v for v in group.values()),
                files=table,editions=packs,khronos=khronos,repeat_test=repeats,
                engines_tested=['Blender 4.5.16 LTS','Khronos glTF Validator 2.0.0-dev.3.10'])


def walking_ui(report,model):
    """Keep real input, controller replay and simulated layouts distinct."""
    part=report['part']
    kind=part.removesuffix('-touch')
    if kind in ('lift','library','report','meal17'):
        manual=report['manual']
        riders=[False,True,True] if kind=='report' else [True,False]
        require([j['passenger'] for j in manual['rides']]==riders and
                manual['walking']>0 and 0<manual['stepMs']<=540.001,part)
        for j in manual['rides']:
            d=j['to']-j['from']
            require(d and (1 if d>0 else -1) in j['direction'] and j['frames']>=3 and
                    0<=j['retained']<j['frames'] and (not j['passenger'] or not j['retained']) and
                    j['stages']==['关门','上行' if d>0 else '下行','开门'] and
                    abs(j['heights'][2]-j['heights'][0]-(d if j['passenger'] else 0.))<.001,part)
        return dict(manual=manual)
    if part in ('guide','guide-touch'):
        info=report['control']
        require(info['id']==model and info['links']==102 and info['count']==3422 and
                not report['gl']['error'],part)
        j=report['journey']
        require(j['initial']['ids']==[8,44] and j['paused']['active'] and
                not j['paused']['running'] and not j['release']['active'] and
                j['arrival']['ids']==[24,43] and j['arrival']['selected']==43 and
                not j['arrival']['active'] and j['deck']['ids']==[14,39],part)
        return dict(control=info,journey=j)
    if part in ('indoor','indoor-touch'):
        info=report['sections']
        floors=info['floors']
        require(info['rides']==34 and len(floors)==19 and all(p[3]>0 for p in floors) and
                len({(p[0],p[2]) for p in floors})==19,part)
        j=report['indoor']
        pause,end,manual=j['cabin'],j['arrived'],j['manual']
        require(j['begin']['stepFree'] and pause['passenger'] and pause['job']=='上行' and
                pause['car']=='west' and not pause['running'] and not end['stepFree'] and
                not end['active'] and end['rides']==1 and end['at']==3 and
                abs(end['eye'][2]-15.42)<.002 and abs(end['walk']-15.29)<.01 and
                not manual['active'] and not manual['stepFree'] and manual['key']=='courts' and
                not any(x['gl'] for x in j.values()),part)
        return dict(sections=info,indoor=j)
    return {}


def handover(r,model,bundle,source):
    doc=r.read(source)
    require(doc['model']==model and doc['sha256']==bundle,'transfer model')
    rows=doc['results']
    expect={(speed,passenger,phase) for speed in (1,2,4,8) for passenger in (True,False)
            for phase in ['关门','上行' if passenger else '下行','开门']}
    require(len(rows)==len(expect) and {(p['pace'],p['riding'],p['phase']) for p in rows}==expect,
            'incomplete controller handover')
    for p in rows:
        origin,end=p['from'],p['to']
        require(p['frames']>0 and 0<=p['error_m']<.001 and origin[:2]==end[:2] and
                ((p['riding'] and p['at']=='4' and origin[2]<=end[2]) or
                 (not p['riding'] and p['at']=='1' and origin==end)),p)
    return dict(cases=len(rows),max_error_m=max(p['error_m'] for p in rows))


def recalls(r,model,bundle,folders):
    """Only unchanged empty-car frames may reuse the previous drawing."""
    station={'LiftLobby','LibraryLift','ReportStation','MealCab'}
    evidence={}
    for name in folders:
        doc=r.read(name+'/result')
        mode=doc['mode']
        require(mode in ('desktop','touch') and mode not in evidence and
                doc['html']==bundle and doc['model']==model and doc['ok'] and doc['software']
                and not doc['outside'] and not doc['errors'] and len(doc['rows'])==4 and
                {v['name'] for v in doc['rows']}==station,('recall',name))
        retained=pixels=0
        for row in doc['rows']:
            frames=row['log']
            times=[f['ms'] for f in frames]
            require(len(frames)==9 and times[0]==0 and times==sorted(set(times)) and
                    not frames[0]['retained'] and not frames[-1]['retained'] and
                    frames[-1]['phase']=='停站' and
                    any(f['phase']=='开门' and f['moved'] and not f['retained'] for f in frames),
                    (mode,row['name'],'empty call'))
            if row['name'] in ('LiftLobby','LibraryLift'):
                require(any(f['retained'] for f in frames),('empty call never retained',row['name']))
            for f in frames:
                require(not f['different'] and min(f['w'],f['h'])>0,(mode,row['name']))
                if f['retained']:
                    require(not f['moved'],(mode,row['name'],'changed on reuse'))
                    pixels+=f['w']*f['h']
                    retained+=1
        require(pixels==doc['pixels']>0 and retained==doc['retained'] and
                doc['changed']==0,('missing readback',name))
        evidence[mode]=dict(browser=doc['browser'],calls=len(station),moments=len(station)*9,
                            retained=retained,pixels=pixels,changed=0)
    require(len(evidence)==2,'empty calls require both viewports')
    return evidence


def stopping(r,site,model,bundle,args):
    """Separate deterministic input replay, draw inventory and framebuffer reads."""
    test=r.read(args.live)
    require(test['ok'] and test['model']==model and test['sha256']==bundle,'manual lift source')
    modes={'fluent','uneven','short','pauses','background'}
    trips={v['key']:len(v['levels'])*(len(v['levels'])-1) for v in site['meta']['lifts']}
    pairs=sum(trips.values())
    require(len(trips)==8 and test['checks']==pairs==182 and set(test['strides'])==modes
            and max(test['strides']['background'])>=135000,'lift programs')
    require(len(test['sets'])==len(modes)*len(trips) and
            {(v['key'],v['kind']) for v in test['sets']}=={(k,m) for k in trips for m in modes},
            'missing timing case')
    require(all(v['calls']==v['rides']==trips[v['key']] and v['moving_min']>0 for v in test['sets'])
            and test['calls']==test['rides']==pairs*len(modes)
            and test['ticks']==sum(v['ticks'] for v in test['sets'])
            and 0<=test['peak_error_m']<.001 and 0<test['peak_step_ms']<=540.00001,'ride contact')
    entries={'ReportStation','MealCab','LiftLobby','LibraryLift'}
    require(len(test['board'])==12 and {(t['key'],t['stride']) for t in test['board']}==
            {(k,dt) for k in entries for dt in [.12,.067,.016]} and
            all(len(t['positions'])==1+t['inside']+t['outside'] for t in test['board']),
            'threshold coverage')
    checks={k:test[k] for k in ('checks','calls','rides','ticks','peak_error_m','peak_step_ms')}
    checks.update(shafts=len(trips),profiles=len(modes),boarding=len(test['board']))
    draws=r.read(args.draws)
    require(draws['model']==model and draws['html']==bundle and
            draws['stream']==test['payload'] and draws['js']==test['scripts'],'draw stream')
    require(len(draws['scenes'])==4 and {(v['cw'],v['ch'],v['moving']) for v in draws['scenes']}==
            {(w,h,m) for w,h in ((1152,720),(390,813)) for m in (True,False)},'viewports')
    names={f'At{i:02d}' for i in range(1,60)}
    for batch in draws['scenes']:
        require(names.issubset({v['key'] for v in batch['frames']}) and
                len(set(v['key'] for v in batch['frames']))==len(batch['frames']),'station list')
        for stat in ('before','after'):
            require(batch[stat]==sum(v['main'][stat]+v.get('mirror',{}).get(stat,0)
                                     for v in batch['frames']),stat)
    require(draws['triangles']==sum(v['before'] for v in draws['scenes']) and
            draws['kept']==sum(v['after'] for v in draws['scenes']) and
            draws['triangles']>draws['kept']>0 and draws['calls']>=draws['retained']>0,
            'ordered draw sets')
    stats={k:draws[k] for k in ('triangles','kept','calls','retained','instances','mirrors','reflected')}
    stats['frames']=sum(len(v['frames']) for v in draws['scenes'])
    pixels=0
    checked=[]
    required={'ReportStation/open','ReportStation/car','MealCab/car','WaterShift','LinkA19'}
    for folder in args.masks:
        data=r.read(folder+'/result')
        require(data['html']==bundle and data['model']==model and data['software'] and data['ok']
                and not data['outside'] and
                not data['errors'] and data['mismatch']==0,folder)
        touch='touch' in data['mode']
        for row in data['frames']:
            name=row['name']
            first,second=row['before'],row['after']
            require(row['changes']==row['absolute']==row['peak']==0 and row['first'] is None
                    and first['total']>=second['total']>0 and
                    first['w']==second['w'] and first['h']==second['h'],name)
            tag=name.replace('/','-')+('-moving' if row['low'] else '-still')
            for side in ('before','after'):
                src=r.root/'qa'/folder/(tag+'-'+side+'.png')
                require(digest(src)==row[side]['png'],src)
            checked.append((name,touch,row['low']))
            pixels+=first['w']*first['h']
    require(len(checked)==len(set(checked)) and
            {(k,t,m) for k in required for t in (True,False) for m in (True,False)}<=set(checked),
            'incomplete pixel pairs')
    return dict(manual=checks,draws=stats,webgl=dict(pairs=len(checked),pixels=pixels,changed=0),
                recall=recalls(r,model,bundle,args.recall))


def browser(r,site,args):
    from PIL import Image
    html=args.html or r.root/'Suzhou.html'
    bundle=digest(html)
    model=digest(r.root/'site/mesh.bin')
    suite={}
    tests=['desktop','mobile','detail','optics','film']
    for v in ('arrival','floor','lift','library','report','meal17','ridge','westroom',
              'bamboo','stonepool','labs','sport','bay','study','links','guide','indoor'):
        tests.extend([v,v+'-touch'])
    retries={}
    for key in dict.fromkeys(tests+args.add):
        folder=args.links if key in ('links','links-touch','film') else args.browser
        report=r.read(folder+'/'+key+'/proof')
        for candidate in args.retry:
            if report.get('ok'):break
            # Keep the original interruption in the audit trail. Only a
            # complete repeat of exactly the same interaction can replace it.
            require(report['part']==key and report['sha256']==bundle,key)
            retries.setdefault(key,[]).append(dict(directory=folder,
                screens=[s['name'] for s in report['screens']],manual=report.get('manual'),
                issues=report['issues'],network=report['network']))
            previous=report
            folder=candidate
            report=r.read(folder+'/'+key+'/proof')
            require(all(report[f]==previous[f] for f in ('part','sha256','browser','open')),key)
        require(report['ok'] and report['part']==key and report['sha256']==bundle,key)
        require(not report['issues'] and not report['network'] and report['screens'],key)
        if key.startswith('links'):
            counts=report['parsed']
            require(counts['asset']==380 and counts['map']==counts['walk']==counts['shot']==59 and
                    counts['view']==len(site['cameras']) and counts['frame']==len(site['route']),key)
        captures={}
        for row in report['screens']:
            p=r.root/'qa'/folder/key/(row['name']+'.png')
            require(not row['error'] and row['name'] not in captures and p.is_file(),p)
            with Image.open(p) as im:
                require(im.format=='PNG' and im.width>300 and im.height>300,p)
                im.verify()
            captures[row['name']]=digest(p)
        suite[key]=dict(browser=report['browser'],mode=report['open'],
                        screens=list(captures),images=captures,**walking_ui(report,model))
        if key.startswith('links'):suite[key]['parsed']=counts
    require(suite['indoor']['sections']==suite['indoor-touch']['sections'],'different floor plans')
    sizes=r.read(args.links+'/sizing/screens')
    require(len(sizes)==38 and len({(s['width'],s['height']) for s in sizes})==19 and
            all(not s['problems'] and s['width']==s['viewport'][0] for s in sizes),'layout')
    return dict(sha256=bundle,bytes=html.stat().st_size,tests=suite,layout_cases=len(sizes),
                interrupted=retries,retry_directories=args.retry,
                transfer=handover(r,model,bundle,args.transfer),
                motion=stopping(r,site,model,bundle,args),
                captures=sum(len(q['screens']) for q in suite.values()))


def film(r,site,args):
    src=r.root/'film'/args.cut/'Suzhou.mp4'
    check=read(src.with_name('verified.json'))
    shots=read(src.with_name('shots.json'))
    report=r.read('decoded/decoded')
    probe=r.read('probe/summary')
    require(check['sha256']==digest(src) and report['assembled'] and
            report['total']==len(site['route'])==int(check['nb_frames'])==6330,'final decode')
    stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_chapters',
                '-show_streams','-of','json',src],text=True))
    video=[a for a in stream['streams'] if a['codec_type']=='video']
    require(len(video)==1 and video[0]['codec_name']=='h264' and video[0]['r_frame_rate']=='24/1','codec')
    require(len(shots)==len(report['shots'])==len(probe)==len(stream['chapters'])==59,'chapters')
    table=[]
    for p,shot,view,scan,meta in zip(site['meta']['chapters'],shots,report['shots'],probe,
                                     stream['chapters'],strict=True):
        require(p['key']==shot['key']==view['shot']==scan['key'] and
                view['first']==p['first'] and view['last']==p['last'],p)
        require(abs(float(meta['start_time'])*24-p['first']+1)<.03 and
                abs(float(meta['end_time'])*24-p['last'])<.03 and meta['tags']['title']==p['title'],p)
        require(digest(r.root/'film'/shot['file'])==shot['sha256'],p)
        table.append(dict(key=p['key'],frames=view['frames'],first=p['first'],last=p['last'],
                          title=p['title'],repeated=view['exact_repeats'],inspect=view['flagged'],
                          pair=view['inspect_pair'],delta_max=view['delta_max']))
    return dict(movie=check,chapters=table,flagged=[c['key'] for c in table if c['inspect']])


if __name__=='__main__':
    jobs=dict(survey=survey,exchange=exchange,browser=browser,film=film)
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('task',choices=jobs)
    ap.add_argument('root',type=Path)
    ap.add_argument('--out',type=Path)
    ap.add_argument('--html',type=Path)
    ap.add_argument('--links',default='routes')
    ap.add_argument('--browser',default='browser')
    ap.add_argument('--retry',action='append',default=[],
                    help='Directory with complete repeats of interrupted interactions, in order')
    ap.add_argument('--transfer',default='transfer')
    ap.add_argument('--live',default='live')
    ap.add_argument('--draws',default='draws')
    ap.add_argument('--masks',nargs='+',default=['mask','mask-touch'])
    ap.add_argument('--recall',nargs=2,default=['recall-desktop','recall-touch'])
    ap.add_argument('--add',nargs='+',default=[])
    ap.add_argument('--cut',default='cut_01')
    a=ap.parse_args()
    reports=Reports(a.root)
    output=a.out or a.root/'qa'/('final-'+a.task+'.json')
    scene=a.root/'site/campus.json'
    result=jobs[a.task](reports,read(scene),a)
    result.update(scene=digest(scene),model=digest(a.root/'site/mesh.bin'),inputs=reports.known)
    with output.open('x') as f:json.dump(result,f,ensure_ascii=False,indent=1,allow_nan=False)
    print(output,output.stat().st_size,digest(output))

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


def handover(r,model,bundle):
    doc=r.read('transfer')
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
    for key in dict.fromkeys(tests+args.add):
        folder=args.links if key in ('links','links-touch','film') else args.browser
        report=r.read(folder+'/'+key+'/proof')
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
                transfer=handover(r,model,bundle),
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

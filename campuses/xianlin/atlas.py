"""Assemble the offline, searchable campus atlas in GIS Python.

Map data © OpenStreetMap contributors, ODbL 1.0. A plan footprint and
its model may differ, in particular at the library. Listed coordinates
refer to source polygons. Preserve the attribution file next to this page.
"""
import argparse
import base64
from hashlib import sha256
import json
import math
import re
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
import shapely as sh
from shapely.geometry import shape

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE/'campus')]
from ground import Site, rect, SOUTH
import tablets

EXTENT=(-993.,-638.,623.,1418.)
NAMES={
    'library':'杜厦图书馆','teach1':'公共教学楼一区','teach2':'公共教学楼二区',
    'office':'行政南楼','gym':'方肇周体育馆','jingwen':'敬文学生活动中心',
    'conference':'星云楼与国际会议中心','observatory':'天文台','yifu':'逸夫楼',
    'science_environment':'环境学院','chemistry':'化学化工学院',
}
# The index combines building names, curated assembly groups and OSM tags.
HIGHLIGHTS={
    'library':'图书馆南门至借阅大厅可以连续穿行。二层平面来自楼层示意图。总装平移后，深青色轮廓为二层外墙和内院，橙色为原底图。',
    'teach1':'公共教学楼一区，依据校园图与航片校核双组团关系。名称采用编号，保留不同时期楼宇命名差异。',
    'teach2':'北侧台阶、连廊和开放楼层与教室连通。屋顶高程仍有两组互相矛盾的估计。',
    'conference':'东门一带的星云楼与会议中心分期开用。外立面参照校方资料，局部高程仍需现场复核。',
    'gym':'体育馆的入口与体块经过独立实景复核。内部和场地细节含推断。',
    'jingwen':'连廊、剧场与塔楼在三张校方全景上分别校核。',
}


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def points(a):
    return np.round(np.asarray(a)[:,:2],2).tolist()


def landcolour(z):
    dy,dx=np.gradient(z.astype('f'),2.,2.)
    lit=np.clip((.44*dx+.58*dy+.66)/np.sqrt(1+dx*dx+dy*dy),-.5,1.)
    frac=np.clip((z+4.)/94.,0,1)[...,None]
    pigment=(1.-frac)*np.array([231.,237.,222.])+frac*np.array([160.,190.,148.])
    paper=(pigment*(.926+.116*lit[...,None])).clip(0,255).astype('u1')
    ok,b=cv.imencode('.png',paper[:,:,::-1])
    if not ok:
        raise ValueError('Relief image encoding failed')
    return 'data:image/png;base64,'+base64.b64encode(b).decode('ascii')


def polygon(item):
    """Preserve islands, courtyard holes and disjoint areas in plan view."""
    parts=[]
    for p in sh.get_parts(item):
        if p.geom_type!='Polygon':
            raise ValueError('Expected polygon in campus footprint layer')
        parts.append(points(p.exterior.coords))
        parts.extend(points(r.coords) for r in p.interiors)
    return parts


def relief(site):
    x0,y0,x1,y1=EXTENT
    sx=(x1-x0)/2.
    sy=(y1-y0)/2.
    yy,xx=np.mgrid[0:int(sy)+1,0:int(sx)+1]
    field=site.height(x0+2*xx,y1-2*yy)
    if not np.isfinite(field).all():
        raise ValueError('Nonfinite atlas elevations')
    lines=[]
    for level in np.arange(-10,141,5):
        rings,_=cv.findContours((field>=level).astype('u1'),cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE)
        for r in rings:
            if cv.arcLength(r,True)<20:
                continue
            xy=cv.approxPolyDP(r,.73,True).reshape(-1,2)
            if len(xy)>2:
                # Segments along the edge of the sample domain would be
                # artificial, connecting unrelated contours across the map.
                last=None
                segment=[]
                for point in np.vstack([xy,xy[0]]):
                    x,y=point
                    cut=last is not None and ((x==last[0] and x in (0,sx))
                                               or (y==last[1] and y in (0,sy)))
                    if cut:
                        if len(segment)>1:
                            lines.append(segment)
                        segment=[]
                    last=point
                    segment.append([int(x*2+x0),int(y1-y*2)])
                if len(segment)>1:
                    lines.append(segment)
    # One terrain sample every four metres, through the far edges as well.
    # This is a rendering grid, not the resolution of the source DEM.
    # Quantise in decimetres in a fixed byte order for file://.
    sample=np.rint(field[::2,::2]*10.)
    if np.abs(sample).max()>32767:
        raise ValueError('Terrain values outside the supported atlas range')
    s=dict(step=4,rows=sample.shape[0],cols=sample.shape[1],
           data=base64.b64encode(sample.astype('<i2').tobytes()).decode('ascii'))
    return landcolour(field),lines,s


def locate(x,y):
    if y>773:
        return '北部山地'
    if y>153:
        return '北部生活区' if x<50 else '东北组团'
    if x<-421:
        return '西区运动场'
    if x<-126:
        return '西区教学与活动'
    if x>119:
        return '东区院系'
    if y<-216:
        return '南门与中轴'
    return '图书馆与湖区'


def osm(k):
    k=k.split('.')[0]
    if not re.fullmatch('[wrn][0-9]+',k):
        raise ValueError('Invalid source identifier')
    return dict(w='way',n='node',r='relation')[k[0]]+'/'+k[1:]


def safe(root,rel):
    candidate=(root/rel).resolve(strict=True)
    if not candidate.is_file() or not candidate.is_relative_to(root.resolve()):
        raise ValueError('Missing or nonportable atlas link '+str(rel))
    return candidate.relative_to(root.resolve()).as_posix()


def pictures(root,photos):
    out=[]
    ids=set()
    for item in photos:
        photo=safe(root,item['file'])
        meta=read((root/photo).with_suffix('.json'))
        key=Path(photo).stem
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,95}',key) or key.casefold() in ids:
            raise ValueError('Use unique camera keys for view links')
        ids.add(key.casefold())
        for field in ('eye','aim'):
            p=meta[field]
            if len(p)!=3 or not all(math.isfinite(q) for q in p):
                raise ValueError('Check camera coordinates for '+key)
        if math.dist(meta['eye'],meta['aim'])<1e-5:
            raise ValueError('A camera needs a direction')
        lens=meta.get('lens')
        if lens is not None and not (0 < lens < 100000):
            raise ValueError('Check the focal length for '+key)
        image=dict(key=key,file=photo,title=item['title'],eye=meta['eye'],aim=meta['aim'],lens=lens,
                   note=item.get('note','')+f" · {meta['width']} × {meta['height']} · Cycles · {meta['view']}",
                   pin=item.get('pin',True))
        if 'observation' in item:
            image['observation']=item['observation']
        if item.get('album'):
            if not isinstance(item['album'],str) or len(item['album'])>24:
                raise ValueError('Choose a short album name')
            image['album']=item['album']
        if 'thumb' in item:
            image['thumb']=safe(root,item['thumb'])
        out.append(image)
    if not out:
        raise ValueError('Include one or more stills')
    return out


def embed(root,info,internal=False):
    """Build one offline reading copy from a deliberately curated gallery."""
    from io import BytesIO
    from PIL import Image
    for shot in info['images']:
        if 'observation' in shot:
            raise ValueError('Use a separate local edition for photo comparisons')
        for key in ('file','thumb'):
            if key not in shot:
                continue
            path=root/shot[key]
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError('Gallery image outside of archive')
            with Image.open(path) as im:
                if im.format not in ('WEBP','PNG') or im.is_animated or max(im.size)>8192:
                    raise ValueError('Expected a static render')
                data=BytesIO()
                im.convert('RGB').save(data,format='WEBP',method=4,quality=92 if key=='file' else 85)
                shot[key]=base64.b64encode(data.getvalue()).decode('ascii')
    info['notice']=(root/'NOTICE.txt').read_text(encoding='utf-8')
    info['caption']='从地图选取建筑，查阅渲染图和定位依据。可以沿步道画出剖面，比较山地、生活区与湖岸的模型高度。'
    info['more']='图集由独立场景渲染，部分题字和标志留白或采用通用字体。楼高、杆件和植被按资料推演。'
    if internal:
        info['title']='从南门到藜照湖'
        info['caption']='在相册中选一张画面，点“在地图看机位”查看拍摄方向。试试从校名石旁抬头，沿着中轴走到杜厦，再从栈道回望馆名。'
        info['more']='内部版包含校名与建筑题字的重建稿，仅供个人建模复核。保留署名和使用说明。建筑、绿化与季节取自不同年代，地图高程为模型相对值。'


def closest(spot,photos):
    scores=[]
    for i,item in enumerate(photos):
        a,b=np.asarray(item['eye']),np.asarray(item['aim'])
        d=b[:2]-a[:2]
        ratio=np.clip(np.dot(spot-a[:2],d)/(d@d+1e-6),.08,1.15)
        error=np.linalg.norm(spot-a[:2]-d*ratio)
        scores.append(error+.34*np.linalg.norm(spot-b[:2])+.31*max(0,a[2]-65))
    return np.argsort(scores)[:5].tolist()


LABELS={
    'w99814426':('museum','校史馆 · 沈小平楼'),
    'w99814435':('jingwen','敬文学生活动中心'),
    'w1584012239':('jingwen','敬文附属轮廓'),
    'w187494656':('weather','气象观测站'),
    'w188142630':('observatory','左涤江天文台'),
    'w194504452':('gate','仙林南门 · 西侧门区'),
    'w194504460':('gate','仙林南门 · 东侧门区'),
    'w448907852':('observatory','天文台附属建筑'),
    'w448907853':('observatory','天文台附属建筑'),
    'w881594555':('parcel','菜根谭'),
    'w914244288':('chunpu','淳朴亭'),
    'r14737621':('library','杜厦图书馆'),
    'w388029846':('conference','星云楼 · 南京大学美术馆'),
}
FEATURES={
    'r14737621','w99814425','w194504452','w99814435','r2531861','r2531860',
    'w99814426','w388029846','w350502475','w187478946','w187964910','w188142630',
    'w187494656','r14736891','w187956616','w448907847','r2534398','r2531870',
    'w99814434','w99814405','w187958206','w914244288','w99814407',
    'w99814421','w99814411','w187956613','r2531767','r9602132','r9602129'
}

def names_by_id(site,source):
    defaults={}
    for row in site.groups:
        for j,key in enumerate(row['ids']):
            if key in defaults:
                raise ValueError('Duplicate atlas polygon assignment')
            name=site.tags[key].get('name') or row['name']
            if row['key']=='dorm28':
                name='28 至 30 幢 · '+('底图地块 A' if j==0 else '底图地块 B')
            elif row['key']=='res26_27':
                name='26、27 幢学生公寓'
            elif j and not site.tags[key].get('name'):
                name+=' · 附属轮廓'
            defaults[key]=dict(name=name.rstrip('、'),key=row['key'])
    for k,(group,name) in LABELS.items():
        defaults[k]=dict(key=group,name=name)
    for key in site.keys('building'):
        row=defaults.setdefault(key,{})
        if key in FEATURES:
            row['feature']=True
            row['label']=row.get('name',site.tags[key].get('name','')).split(' · ')[0].split('（')[0]
        if key in source:
            row.update(source[key])
    if set(source)-set(site.keys('building')):
        raise ValueError('Unrecognised source id in atlas')
    return defaults


def status(key):
    if key in ('library','gym','conference','gate','jingwen'):
        return '图像配准'
    if key in ('teach1','teach2','weather','museum','observatory'):
        return '立面校核'
    if key in ('res26_27','dorm28'):
        return '校方资料'
    return '底图推演'

def revision(site,group,key):
    """Separate source polygons from registered design contours."""
    if key=='w1584012239':
        sys.path.insert(0,str(HERE/'east'))
        from terrace import footprint
        return polygon(footprint()),'扇形外阶范围'
    if group=='library':
        shell,*holes=site.library['2f_all_rings']
        return polygon(sh.Polygon(shell,holes)),'二层外墙与天井'
    if group=='gate':
        slabs=[rect(SOUTH,(i-1.5)*tablets.PITCH,
                    (tablets.FRONT+tablets.REAR)/2.,tablets.WIDTH,
                    tablets.REAR-tablets.FRONT) for i in range(4)]
        return polygon(sh.union_all(slabs)),'四座校名石基底'
    if group=='dorm28':
        plan=next(row for row in site.groups if row['key']==group)
        areas=[sh.Polygon(v) for v in plan['pad_rings']]
        return polygon(sh.union_all(areas)),'三处推定基底'
    return None


def district(group,x,y):
    if not group:
        return locate(x,y)
    if group.startswith('res') or group.startswith('dining') or group in ('dorm28','annex25','parcel'):
        return ('北部' if y>730 else '西部' if x<-260 else '东北')+'生活区'
    if group in ('gate','south','pan','zhu','changzhou','kunshan'):
        return '南门与中轴'
    if group in ('teach1','teach2','experiment'):
        return '公共教学区'
    if group in ('museum','jingwen','gym','weihua','pool','sports2','track2'):
        return '文体活动区'
    if group in ('chemistry','environment','life','atmosphere','medicine','engineering'):
        return '理学与工学组团'
    if group in ('letters','history','philosophy','government','foreign','journalism','society'):
        return '人文与社会科学组团'
    if group in ('conference','office','admin'):
        return '东门与行政区'
    if group=='library':
        return '图书馆与湖区'
    return locate(x,y)


def scene_data(site,catalogue,photos):
    # Coordinates belong to the ODbL source layer. No individual building
    # is promoted to the documented list by proximity to a camera alone.
    names=names_by_id(site,catalogue.get('buildings',{}))
    curated=catalogue['groups']
    shapes=[]
    for k in site.keys('building'):
        g=shape(site.items[k]['geometry'])
        row=names.get(k,{})
        group=row.get('key')
        entry=curated.get(group,{})
        title=row.get('name') or site.tags[k].get('name') or entry.get('name') or NAMES.get(group)
        name=title or '未定名建筑 '+k[1:]
        p=max(sh.get_parts(g),key=lambda q:q.area)
        centre=np.asarray(p.representative_point().coords[0])
        zone=row.get('zone',entry.get('zone',district(group,*centre)))
        details=row.get('level',entry.get('level',status(group)))
        note=row.get('note') or entry.get('note') or HIGHLIGHTS.get(group)
        if k=='w1584012239':
            note=('底图沿用主楼的十层标签。2021 年斜航片可见塔前向河岸展开的台阶。'
                  '此处按室外台阶建模，梯口高差仍需现场测量。')
            name='敬文学生活动中心 · 塔前台阶范围'
        src=site.items[k].get('date','')
        if not note:
            note='按校园底图构建空间关系，部分体量、用途与内部布局有待实景核查。'
        if 'shots' in row or 'shots' in entry:
            shots=row.get('shots',entry.get('shots'))
        else:
            shots=closest(centre,photos)
        item=dict(id=k,group=group,osm=osm(k),center=centre.round(3).tolist(),
                  poly=polygon(g),area=round(g.area,2),zone=zone,name=name,
                  feature=row.get('feature',False),level=details,
                  label=row.get('label',title or ''),note=note,shots=shots,
                  more='坐标为底图面内代表点。来源记录日期 '+src+'。片区镜头可能包含邻近建筑。')
        layer=revision(site,group,k)
        if layer:
            item['revision'],title=layer
            item['more']+=' 深青线为模型的'+title+'。'
            if group=='gate':
                item['focus']=list(SOUTH[:2])
        cue=row.get('reel',entry.get('reel'))
        if cue:
            item['cue']=cue
        if 'station' in row or 'station' in entry:
            item['station']=row.get('station',entry.get('station'))
        shapes.append(item)
    out=sorted(shapes,key=lambda a:(not a['feature'],a['zone'],a['name'],a['id']))
    return out


def paths(site):
    water=[]
    streets=[]
    paths=[]
    for key in site.keys('water'):
        water.append(polygon(site.geo[key]))
    for key in list(site.keys('road'))+list(site.keys('bridge')):
        slim=site.tags[key].get('highway') in ('path','footway','pedestrian','steps','cycleway')
        bucket=paths if slim else streets
        for g in sh.get_parts(site.geo[key]):
            if g.geom_type=='LineString':
                bucket.append(points(g.coords))
    return water,streets,paths


def tour_index(edit,chapters):
    # Sample the verified final camera from the cut list, without
    # interpolating across editorial transitions or through walls.
    from math import atan,atan2,degrees
    playback=read(edit)
    names=read(chapters)
    frames=playback['frames']
    rows=[]
    count=0
    fps=playback['fps']
    for shot in playback['cuts']:
        index=shot['start']-1
        if index!=count:
            raise ValueError('Unexpected gap or overlap at '+str(shot['name']))
        block=frames[index:shot['end']]
        trace=[]
        for frame in block:
            a,b=np.asarray(frame['eye']),np.asarray(frame['aim'])
            horizontal=degrees(2*atan(18./frame['lens']))
            yaw=degrees(atan2(b[1]-a[1],b[0]-a[0]))
            trace.append([round(float(t),3) for t in (*a,yaw,horizontal)])
        h=float(np.percentile(np.abs(np.asarray(trace)[:,2]),75))
        rows.append(dict(name=shot['name'],first=index,height=round(h,3),path=trace))
        count+=len(trace)
    if count!=len(frames) or not names or names[0]['frame']!=1:
        raise ValueError('Expected contiguous camera path, first chapter at frame one')
    if any(abs((ch['frame']-1)/fps-ch['seconds'])>1e-3 or not 1<=ch['frame']<=count
           for ch in names):
        raise ValueError('Chapter time outside video')
    return dict(count=count,fps=fps,chapters=names,paths=rows)


def editing(root,info):
    """Show only local mounts checked against the portable 01 edition."""
    import csv

    def table(name):
        path=root/safe(root,name)
        with path.open('r',encoding='utf-8-sig',newline='') as stream:
            return list(csv.DictReader(stream))

    targets={}
    places=table('Places.csv')
    views=table('Views.csv')
    if not places or not views or len({v['key'] for v in views})!=len(views):
        raise ValueError('Incomplete editing tables')
    for p in places:
        keys=p['map_refs'].split()
        if p['ref'] not in keys or not p['mount'] or not p['source']:
            raise ValueError('Missing scene object')
        record=dict(source=safe(root,p['source']),mount=p['mount'],refs=keys)
        for ref in keys:
            if ref in targets:
                raise ValueError('Duplicate Blender mount '+ref)
            targets[ref]=record
    if set(targets)!={b['id'] for b in info['buildings']}:
        raise ValueError('Working outlines do not match the map')
    info['editing']=dict(objects=targets,count=len(places),views=len(views))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ('vectors','library','groups','grid','catalogue','dest'):
        cli.add_argument(k,type=Path)
    cli.add_argument('--cut',type=Path,nargs=2,metavar=('EDIT','CHAPTERS'))
    cli.add_argument('--single',action='store_true',help='Embed the map, credits and stills only')
    cli.add_argument('--internal',action='store_true',help='Label a standalone private lettering study')
    opt=cli.parse_args()
    cfg=read(opt.catalogue)
    root=opt.dest
    if opt.internal and not opt.single:
        cli.error('--internal is for the standalone atlas')
    if opt.single:
        separate=('walk','study','guide','stone','drawing','miniature','solar','reliefs','gates','visits')
        if opt.cut or any(cfg.get(key) for key in separate) or (root/'Nadir').exists():
            cli.error('--single requires an independent stills directory')
        model=film=None
        companion=False
    else:
        model=safe(root,cfg['model'])
        companion=cfg.get('companion',False)
        if companion:
            if cfg['film']!='Xianlin.mp4' or not opt.cut:
                raise ValueError('A companion movie requires Xianlin.mp4 and --cut')
            film=cfg['film']
        else:
            film=safe(root,cfg['film'])
    safe(root,'NOTICE.txt')
    site=Site(opt.vectors,opt.library,opt.groups,opt.grid)
    shots=pictures(root,cfg['images'])
    buildings=scene_data(site,cfg,shots)
    water,roads,walks=paths(site)
    hill,contours,grid=relief(site)
    info=dict(title='沿中轴，走进校园',caption='从地铁站走向南门，穿过中轴庭园和二源广场，进入杜厦图书馆。选择一处建筑查看实景依据，或跟随镜头前往公教楼、生活区、山地与藜照湖。',extent=EXTENT,model=model,film=film,
              stats=[[len(buildings),'建筑底图'],[len(shots),'实渲画面'],[len(water),'水面']],
              places=cfg['places'],picks=cfg['picks'],shortcuts=cfg['shortcuts'],
              buildings=buildings,images=shots,border=points(site.geo['w89910837'].exterior.coords),
              hill=hill,grid=grid,contours=contours,water=water,roads=roads,paths=walks,
              more='图集为本项目的离线复核资料。建筑模型按照片与底图推断，精度因片区而异。')
    info['companion']=bool(companion)
    for indices in [info['picks'],*(item['shots'] for item in buildings)]:
        if any(type(i) is not int or i<0 or i>=len(shots) for i in indices):
            raise ValueError('Unknown picture index')
    if not set(info['shortcuts']).issubset({b['id'] for b in buildings}):
        raise ValueError('Unresolved landmark shortcut')
    if len({s['id'] for s in buildings})!=len(buildings):
        raise ValueError('Duplicate building')
    if (root/'Nadir').exists():
        sys.path.insert(0,str(HERE/'survey'/'overhead'))
        import tiles
        info['nadir']=tiles.verify(root,read(opt.vectors)['origin'])
        if 'profiles' in info['nadir'] and set(info['nadir']['profiles'])!={b['id'] for b in buildings}:
            raise ValueError('Roof profiles refer to a different map')
    if cfg.get('walk'):
        info['walk']=safe(root,cfg['walk'])
        stations=read(root/safe(root,cfg['stations']))
        info['stops']=[dict(number=k['number'],name=k['name'],eye=k['eye']) for k in stations]
        labels={k['number']:k['name'] for k in stations}
        if len(labels)!=len(stations) or not stations:
            raise ValueError('Empty or ambiguous station index')
        for item in buildings:
            if 'station' in item:
                n=item['station']
                if n not in labels:
                    raise ValueError('Missing panorama for '+item['id'])
                item['stationName']=labels[n]
    if cfg.get('miniature'):
        info['miniature']=safe(root,cfg['miniature'])
        links=read(root/safe(root,cfg['locations']))
        targets={entry['id'] for entry in links}
        if len(targets)!=len(links) or not all(re.fullmatch(r'[a-zA-Z0-9_-]+',a) for a in targets):
            raise ValueError('Invalid 3D locations')
        # Check the locations of this particular edition. A public GLB and
        # earlier signed models can both have the ordinary 96 stops only.
        lettering=sorted(a[4:] for a in targets if a.startswith('ink-'))
        if lettering:
            info['ink']=lettering
            details={
                'stone1':'GateDec SouthVR Inscription Inscription_cool','stone4':'Gold2',
                'outside':'West2013 CubeGround CubeGate','inside':'West2011',
                'du':'L5 L25 L10 L10_diffuse du_front du_fins','gym':'Gym2025 GymSW2025',
                'hall':'Sishan SishanWalk Teach_S3','teaching':'Teach_P27',
                'archive':'HuaianEntry','eaves':'HuaianWalk',
                'environment_end':'EnvGlass','environment_roof':'EnvName',
                'chemistry_west':'ChemistryWest ChemistrySign CubeChem',
            }
            focus={key:tag for tag,keys in details.items() if tag in lettering for key in keys.split()}
            for shot in shots:
                key=Path(shot['file']).stem
                if key in focus:
                    shot['ink']=focus[key]
        fixed=dict(gate='name',library='du',jingwen='jw',museum='museum',observatory='look',
                   weather='weather',chunpu='chunpu',parcel='parcel')
        for b in buildings:
            group=b['group']
            if not group:
                continue
            tag=fixed.get(group,'g-'+group)
            if tag not in targets:
                raise ValueError('Unknown 3D location '+tag)
            b['miniature']=tag
    for edition in ('drawing','study','stone','guide','solar','reliefs','gates','visits'):
        if cfg.get(edition):
            info[edition]=safe(root,cfg[edition])
    if info.get('visits'):
        if len(info.get('ink',[]))!=21:
            raise ValueError('Ink.html requires the corresponding 21 miniature camera stops')
        digest=sha256((root/safe(root,cfg['locations'])).read_bytes()).hexdigest()
        with (root/info['visits']).open('rb') as book:
            if ('data-locations="'+digest+'"').encode() not in book.read(512):
                raise ValueError('Rebuild Ink.html with the locations for this edition')
    if any('observation' in shot for shot in shots):
        if not info.get('study'):
            raise ValueError('Gallery observations need a private comparison book')
        with (root/info['study']).open('rb') as book:
            tag=re.search(rb'data-observations="([0-9]+)"',book.read(512))
        if not tag or not all(type(n) is int and 1<=n<=int(tag[1])
                              for n in (s['observation'] for s in shots if 'observation' in s)):
            raise ValueError('Expected an existing, one-based comparison number')
    if opt.cut:
        info['tour']=tour_index(*opt.cut)
        tracks=info['tour']['paths']
        for item in buildings:
            if 'cue' in item:
                key,offset=item.pop('cue')
                found=[s for s in tracks if s['name']==key]
                if len(found)!=1 or not 0<=offset<len(found[0]['path']):
                    raise ValueError('Unresolved shot or offset '+key)
                item['frame']=found[0]['first']+offset
    if (root/'Places.csv').exists() or (root/'Views.csv').exists():
        if opt.single:
            raise ValueError('Keep the Blender index in the editable edition')
        editing(root,info)
    if opt.single:
        embed(root,info,opt.internal)
    data=json.dumps(info,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')
    page=(HERE/'atlas.html').read_text().replace('/*ATLAS*/null',data)
    with (root/'index.html').open('x',encoding='utf-8') as stream:
        stream.write(page)
    print(info['stats'],len(roads),len(walks),len(contours))


if __name__=='__main__':
    main()

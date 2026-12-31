"""Publish model-derived coordinates in a GeoPackage and lossless GeoTIFF.

Use the system GDAL Python bindings. Z values remain model heights relative
to the threshold, never orthometric or ellipsoidal heights.
"""
from pathlib import Path
from hashlib import file_digest
import argparse
import csv
import json
import math
import sqlite3
import struct
import sys

import numpy as np
from osgeo import ogr,osr,gdal

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'sections'))
from schedule import building,to_world
sys.path.append(str(HERE))
from cutcheck import EDITION,routes

gdal.UseExceptions()
ogr.UseExceptions()
osr.UseExceptions()
EYE=1.63


def require(cond,why):
    if not cond:raise ValueError(why)


def sha(src):
    with src.open('rb') as stream:return file_digest(stream,'sha256').hexdigest()


def read(file):
    return json.loads(file.read_text(encoding='utf8'))


def write(file,data):
    with file.open('x',encoding='utf8') as fp:
        json.dump(data,fp,ensure_ascii=False,indent=1,allow_nan=False)
        fp.write('\n')


def project():
    crs=osr.SpatialReference()
    crs.ImportFromEPSG(32651)
    crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    return crs


def raster(home,out,site,scene,offset):
    raw=home/'ortho/Both.jpg'
    record=read(home/'ortho/run.json')
    photo=site['cameras']['Both']
    d=gdal.Open(str(raw),gdal.GA_ReadOnly)
    w,h=d.RasterXSize,d.RasterYSize
    require(record['source_sha256']==scene and record['frames']==['Both'] and
            [record['width'],record['height']]==[w,h] and d.RasterCount==3,'wrong orthographic render')
    x,y,z=photo['eye']
    require(photo['target'][:2]==[x,y] and z>photo['target'][2] and photo['ortho']>0 and
            not (any(photo.get('offset',[])) or photo.get('roll')),'not a grid-north nadir')
    pitch=photo['ortho']/w
    e,n=offset
    west=e+x-pitch*w*.5
    north=n+y+pitch*h*.5
    t=(west,pitch,0.,north,0.,-pitch)
    path=out/'Suzhou.tif'
    with gdal.GetDriverByName('GTiff').CreateCopy(str(path),d,strict=1,options=[
              'TILED=YES','COMPRESS=DEFLATE','PREDICTOR=2','ZLEVEL=5','INTERLEAVE=PIXEL']) as dst:
        dst.SetSpatialRef(project())
        dst.SetGeoTransform(t)
        dst.SetMetadataItem('AREA_OR_POINT','Area')
        dst.SetMetadataItem('TIFFTAG_IMAGEDESCRIPTION',
            'NJU-3D Suzhou 01 model render, not surveyed imagery. Relative Z. See NOTICE.txt.')
        dst.SetMetadataItem('TIFFTAG_COPYRIGHT',
            'Map data (c) OpenStreetMap contributors. Relative terrain Copernicus WorldDEM-30. See NOTICE.txt.')
        dst.SetMetadataItem('MODEL_SCENE_SHA256',scene)
        dst.SetMetadataItem('REFERENCE','EPSG:32651. Validation on 9 independent road marks RMS 18.831 m.')
    with gdal.Open(str(path),gdal.GA_ReadOnly) as fresh:
        require(fresh.GetSpatialRef().IsSame(project()) and
                fresh.GetGeoTransform()==t and fresh.GetMetadataItem('MODEL_SCENE_SHA256')==scene,
                'GeoTIFF metadata')
        require(fresh.ReadRaster()==d.ReadRaster(),'raster changed on transfer')
    return dict(sha256=sha(path),source=sha(raw),geotransform=t,pixel_m=pitch,dimensions=[w,h],
                matching_rgb=w*h)


FIELDS={'i':ogr.OFTInteger,'r':ogr.OFTReal,'s':ogr.OFTString}
GEOM={'P':ogr.wkbPoint,'Z':ogr.wkbPoint25D,'L':ogr.wkbLineString25D,
      'A':ogr.wkbPolygon25D,'T':ogr.wkbNone}


class Table:
    def __init__(self,db,name,kind,info,columns):
        self.kind=kind
        self.name=name
        self.fields=[s.split('/') for s in columns.split()]
        self.count=0
        self.points=0
        self.info=info
        self.writer=db.CreateLayer(name,project() if kind!='T' else None,
                    geom_type=GEOM[kind],options=['DESCRIPTION='+info])
        for k,y in self.fields:
            self.writer.CreateField(ogr.FieldDefn(k,FIELDS[y]))

    def put(self,geom,*values):
        f=ogr.Feature(self.writer.GetLayerDefn())
        for (key,t),v in zip(self.fields,values,strict=True):
            if v is not None:
                value={'r':float,'s':str,'i':int}[t](v)
                if t=='r':require(math.isfinite(value),key)
                f.SetField(key,value)
        if geom is not None:
            p=np.array(geom,dtype='<f8',order='C',copy=True).reshape(-1,2 if self.kind=='P' else 3)
            p[:,:2]+=self.offset
            require(np.isfinite(p).all(),self.name)
            if self.kind in ('P','Z'):
                require(len(p)==1,'point shape')
                header=struct.pack('<BI',1,1 if self.kind=='P' else 1001)
            elif self.kind=='L':
                require(len(p)>1,'short line')
                header=struct.pack('<BII',1,1002,len(p))
            else:
                require(self.kind=='A' and len(p)>=4 and np.array_equal(p[0],p[-1]),'closed polygon')
                header=struct.pack('<BIII',1,1003,1,len(p))
            obj=ogr.CreateGeometryFromWkb(header+p.tobytes())
            require(not obj.IsEmpty(),self.name)
            f.SetGeometryDirectly(obj)
            self.points+=len(p)
        else:require(self.kind=='T',self.name)
        self.writer.CreateFeature(f)
        self.count+=1

    def close(self):
        self.writer=None
        return dict(kind=self.kind,count=self.count,vertices=self.points,
                    columns=dict(self.fields),description=self.info)


def landmarks(layer,site,starts,positions):
    marks=layer('map_marks','P','校图编号位置，未作避让移动，不赋高程',
        'no/i label/s name_zh/s x_m/r y_m/r source/s confidence/s')
    cameras=layer('cameras','Z','59 个观察站，相机光心',
        'no/i name_zh/s camera/s view_zh/s bearing/r floor_m/r support/s start_gap/r')
    feet=layer('walk_starts','Z','地面导览起点，几何 Z 在脚下，站姿视高 1.63 米',
        'no/i name_zh/s x_m/r y_m/r z_m/r eye_m/r')
    errors={}
    with positions.open(encoding='utf8') as fp:
        for row in csv.DictReader(fp):
            i=int(row['id'])
            name=row['name']
            key=row['camera']
            x,y=[float(row[c]) for c in ('map_x_m','map_y_m')]
            marks.put([x,y],i,f'{i:02}',name,x,y,row['map_source'],row['map_confidence'])
            c=site['cameras'][key]
            pos=[float(row[k]) for k in ('x_m','y_m','eye_z_m')]
            require(key==f'At{i:02}' and math.dist(c['eye'],pos)<.0001,(i,pos))
            start=starts[str(i)]
            gap=math.dist(start[:2],c['eye'][:2])
            require(i not in errors,'duplicate mark')
            errors[i]=gap
            cameras.put(c['eye'],i,name,key,row['view'],row['bearing_deg'],
                        row['ground_z_m'],row['support'],gap)
            x,y,z=start
            feet.put([x,y,z-EYE],i,name,x,y,z-EYE,z)
    require(set(errors)==set(range(1,60)),'landmark coverage')
    other=[dict(no=i,distance_m=v) for i,v in errors.items() if v>.005]
    return other


def paths(layer,graph,guide,samples):
    edges=layer('walk_segments','L','204 段有向步行轨迹，逐步回放后的地面高度，包含出发点',
      'src/i dst/i steps/i length_m/r climb_m/r fall_m/r step_up/r step_down/r')
    trips=layer('journeys','T','所有编号对的导览顺序，按 src 和 dst 连接有向线段',
      'src/i dst/i stops/s steps/i length_m/r')
    origin=graph['stops']
    per={}
    replay=np.loadtxt(samples)
    require(replay.shape==(guide['clearance']['steps'],6),'step count')
    j=0
    peak=0.
    for row in guide['results']:
        a,b,n=row['a'],row['b'],row['count']
        data=replay[j:j+n]
        require((a,b) not in per and row['ok'] and np.all(data[:,:2]==[a,b]) and
                np.array_equal(data[:,2],np.arange(1,n+1)),('sampling order',a,b))
        xyz=np.vstack([origin[str(a)],data[:,3:]])
        j+=n
        error=math.dist(xyz[-1],origin[str(b)])
        peak=max(peak,error)
        xyz[:,2]-=EYE
        d=np.diff(xyz,axis=0)
        summary=[np.linalg.norm(d[:,:2],axis=1).sum(),d[:,2].clip(0).sum(),
                 -d[:,2].clip(None,0).sum(),d[:,2].max(initial=0),-d[:,2].min(initial=0)]
        want=[row[k] for k in ('metres','climb','descent','up','down')]
        require(error<.001 and np.max(np.abs(np.asarray(summary)-want))<.00001,('geometry',a,b))
        edges.put(xyz,a,b,n,*want)
        per[a,b]=(n,want[0])
    require(j==len(replay) and len(per)==204 and all((b,a) in per for a,b in per),'missing segment')
    done=set()
    for key,rows in guide['trips'].items():
        for row in rows:
            ids=row['ids']
            a,b=int(key),row['b']
            require((a,b) not in done and ids[0]==a and ids[-1]==b and a!=b,(a,b))
            done.add((a,b))
            n,m=zip(*(per[x,y] for x,y in zip(ids,ids[1:])),strict=True)
            require(sum(n)==row['count'] and abs(sum(m)-row['metres'])<.00001,('journey',a,b))
            trips.put(None,a,b,' '.join(map(str,ids)),row['count'],row['metres'])
    require(len(done)==guide['routes']==59*58,'journeys')
    return dict(steps=j,peak_m=peak,journeys=len(done),links=len(per)//2)


def drawings(layer,book):
    cuts=layer('sections','L','竖向剖切位置，Z 为图内最低截点，线从图左指向图右',
      'no/i code/s title/s asset/s axis/s value_m/r yaw_deg/r z_min/r z_max/r')
    plans=layer('floor_windows','A','每张平面截线的外接矩形，Z 是切面标高。不可用来量建筑面积',
      'no/i code/s title/s asset/s level_m/r plane_m/r')
    for row in book['slices']:
        asset=book['assets'][row['asset']]
        ref=(asset['map_id'],row['code'],row['title'],row['asset'])
        (u,v),(U,V)=row['bounds']
        def world(uv):return to_world(building(np.asarray(uv),row),asset['anchor'])
        if row['axis']=='z':
            box=world([[u,v],[U,v],[U,V],[u,V],[u,v]])
            plans.put(box,*ref,row['base']+asset['anchor'][2],box[0,2])
        else:
            line=world([[u,v],[U,v]])
            cuts.put(line,*ref,row['axis'],row['value'],math.degrees(row.get('yaw',0.)),
                     v+asset['anchor'][2],V+asset['anchor'][2])


def facilities(layer,site):
    courts=layer('courts','Z','七院的模型中心，按步行导览顺序排列',
                 'seq/i court_id/s name_zh/s')
    obj={c['name']:c for c in site['meta']['courts']}
    names=['west_north','west_mid','west_south','ridge_light','east_north','east_mid','east_south']
    labels=['西北院','西中院','西南院','中央光廊','东北院','东中院','东南院']
    for i,(k,t) in enumerate(zip(names,labels,strict=True),1):
        courts.put(obj[k]['center'],i,k,t)
    shafts=layer('lift_stops','Z','8 部模型电梯的停站中心，按落脚面写入相对 Z',
                 'lift_id/s name_zh/s station/s z_m/r opening_m/r')
    for item in site['meta']['lifts']:
        for name,z in zip(item['labels'],item['levels'],strict=True):
            shafts.put([*item['xy'],z],item['key'],item['label'],name,z,item['clear_width'])


def survey(layer,site,study,version):
    extended=version=='SZ01-geo/2'
    extra=' role/s width_px/i height_px/i u_mark/r v_mark/r u_model/r v_model/r' if extended else ''
    marks=layer('observations','L','摄影机至重建目标的模型视线，含被挡点。误差单位为原门幅像素',
      'camera/s study/s photo/s feature/s part/s fit/i blocked/i px_error/r front_m/r in_front/s'+extra)
    require(study['stats']['observations']==EDITION[version]['observations'],'survey edition')
    for key,cam in study['cameras'].items():
        eye=site['cameras'][key]['eye']
        for group in cam['studies']:
            for r in group['rows']:
                sight=r['sight']
                role=group.get('role','fit') if r['fit'] else 'held'
                require(role in ('fit','reread','held'),'unknown survey role')
                args=(role,cam['width'],cam['height'],*r['mark'],*r['px']) if extended else ()
                marks.put([eye,r['world_m']],key,group['id'],cam['code'],r['feature'],
                          r['part'],role=='fit',sight['blocked'],r['error_px'],sight['foreground_m'],
                          sight['part'] if sight['blocked'] else None,*args)


def film(layer,site):
    takes=layer('film_tracks','L','重建影片 59 段摄影机轨迹，章节之间分开',
                'chapter/i clip/s title/s method/s start_f/i end_f/i start_s/r')
    cams=layer('film_frames','Z','摄影机光心，按 24 fps 编号，目标使用局部 X Y Z',
               'frame_no/i chapter/i clip/s seconds/r aim_x/r aim_y/r aim_z/r lens_mm/r')
    counter=0
    for j,shot in enumerate(site['meta']['chapters'],1):
        a,b=shot['first'],shot['last']
        require(counter+1==a and b>a,'film range')
        route=site['route'][a-1:b]
        takes.put([p['eye'] for p in route],j,shot['key'],shot['title'],shot['kind'],a,b,(a-1)/24)
        for i,row in enumerate(route,a):
            cams.put(row['eye'],i,j,shot['key'],(i-1)/24,*row['target'],row['lens'])
            counter+=1
    require(counter==6330,'film frames')


def export(home,cuts,target,route_dir=None):
    sources={'index':cuts/'index.json','scene':home/'site/campus.json',
             'mesh':home/'site/mesh.bin','positions':home/'starts/positions.csv',
             **routes(home,route_dir),'survey':home/'qa/calibration.json'}
    signatures={k:sha(p) for k,p in sources.items()}
    site,book,graph,guide,study=[read(sources[key]) for key in ('scene','index','graph','guide','survey')]
    version='SZ01-geo/2' if 'town' in site['meta'].get('horizon',{}) else 'SZ01-geo/1'
    require(book['version']==EDITION[version]['drawing'] and
            guide['clearance']['steps']==EDITION[version]['steps'],'wrong geometry edition')
    require(all(item['scene']==signatures['scene'] for item in (book,graph,guide,study)) and
            book['mesh']==study['model']==graph['model']==guide['model']==signatures['mesh'] and
            guide['graph']==signatures['graph'] and guide['samples']==signatures['samples'],
            'incompatible inputs')
    ref=site['frame']
    offset=[ref['E0'],ref['N0']]
    require(ref['epsg']==32651 and abs(offset[0]-250848.295)<.001 and
            abs(offset[1]-3471915.293)<.001,'wrong origin')
    target.mkdir(parents=True)
    path=target/'Suzhou.gpkg'
    db=ogr.GetDriverByName('GPKG').CreateDataSource(str(path))
    db.SetMetadataItem('MODEL_ID',signatures['mesh'])
    db.SetMetadataItem('DISCLAIMER','Model estimates. Relative Z only. Not for navigation. See NOTICE.txt.')
    layers={}
    def layer(name,*args):
        require(name not in layers,name)
        table=layers[name]=Table(db,name,*args)
        table.offset=offset
        return table
    db.StartTransaction()
    origins=layer('origin','Z','模型原点，北入口门槛上表面。相对 Z，绝对高程未知',
                  'e0_m/r n0_m/r epsg/i rms_m/r checks/i units/s')
    checks=ref['grid']['validation']
    origins.put([0.,0.,0.],*offset,32651,checks['rms_m'],checks['count'],'m')
    shifts=landmarks(layer,site,graph['stops'],sources['positions'])
    walk=paths(layer,graph,guide,sources['samples'])
    drawings(layer,book)
    facilities(layer,site)
    survey(layer,site,study,version)
    film(layer,site)
    db.CommitTransaction()
    info={k:v.close() for k,v in layers.items()}
    db=None
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as conn:
        require(conn.execute('pragma integrity_check').fetchone()==('ok',) and
                not conn.execute('pragma foreign_key_check').fetchall(),'GeoPackage integrity')
    conn.close()
    summary=dict(version=version,scene=signatures['scene'],model=signatures['mesh'],
        gdal=gdal.VersionInfo('RELEASE_NAME'),sources=signatures,offset=offset,
        crs=32651,relative_z=True,validation=checks,shifted=shifts,walk=walk,
        layers=info,package=sha(path))
    print('vectors',path,sum(r['count'] for r in info.values()),summary['package'],flush=True)
    summary['raster']=raster(home,target,site,signatures['scene'],offset)
    write(target/'layers.json',summary)
    print('raster',summary['raster'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('home','cuts','target'):parser.add_argument(name,type=Path)
    parser.add_argument('--route-dir',type=Path)
    export(**vars(parser.parse_args()))

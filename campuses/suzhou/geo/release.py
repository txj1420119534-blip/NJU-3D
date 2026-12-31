"""Build a portable QGIS handoff from a relocated and rendered project."""
import argparse
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from PIL import Image

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path.insert(0,str(BASE/'atlas'))
sys.path.append(str(HERE))
from cutcheck import EDITION,routes
from records import read,digest,require
from package import archive

COUNTS={'origin':1,'map_marks':59,'cameras':59,'walk_starts':59,'walk_segments':204,
        'journeys':3422,'sections':16,'floor_windows':19,'courts':7,'lift_stops':38,
        'observations':311,'film_tracks':59,'film_frames':6330}


def bundle(home,project,route_dir=None,cuts=None):
    folder=project/'relocated'
    state=read(project/'project.json')
    src=read(folder/'layers.json')
    model=digest(home/'site/mesh.bin')
    scene=digest(home/'site/campus.json')
    version=src['version']
    entrance=version=='SZ01-geo/2'
    edition=EDITION[version]
    require(src['scene']==scene and src['model']==model and
            entrance==('town' in read(home/'site/campus.json')['meta'].get('horizon',{})),
            'source state')
    require(src['crs']==32651 and src['relative_z'] and src['validation']['count']==9 and
            src['raster']['pixel_m']==.5 and src['raster']['matching_rgb']==11798080,
            'geometry or metadata')
    sources=dict(routes(home,route_dir),survey=home/'qa/calibration.json',
                 positions=home/'starts/positions.csv')
    if entrance:require(cuts is not None,'provide --cuts for the entrance edition')
    if cuts is not None:sources['index']=cuts/'index.json'
    for k,path in sources.items():require(src['sources'][k]==digest(path),k)
    checks={**state['source'],'Suzhou.qgs':state['sha256'],
            'Suzhou_attachments.zip':state['attachment']}
    require(set(checks)=={'Suzhou.qgs','Suzhou.gpkg','Suzhou.tif','layers.json',
                          'Suzhou_attachments.zip'} and state['relocated'] and
            checks['Suzhou.gpkg']==src['package'] and checks['Suzhou.tif']==src['raster']['sha256'],
            'inventory')
    files={k:folder/k for k in checks}
    for k,path in files.items():require(digest(path)==checks[k],k)
    with ZipFile(files['Suzhou_attachments.zip']) as archivefile:
        require(len(archivefile.namelist())==1 and archivefile.testzip() is None,'project styles')
    require(set(COUNTS)==set(state['layers'])==set(src['layers']),'layer set')
    counts=dict(COUNTS,sections=edition['sections'],floor_windows=edition['plans'],
                observations=edition['observations'])
    for k,n in counts.items():
        expected=src['layers'][k]
        actual=state['layers'][k]
        require(actual['count']==expected['count']==n and
                actual['vertices']==expected['vertices'] and
                actual['z']==(expected['kind'] in ('Z','A','L')),k)
    tests=dict(walk_segments=edition['steps']+204,walk_starts=59,film_frames=6330)
    if entrance or 'observations' in state['comparisons']:
        tests['observations']=2*edition['observations']
        rays=state['comparisons']['observations']
        require(rays['roles']=={k:edition[k] for k in ('fit','held','reread','blocked','clear_held')}
                and state['layers']['observations']['vertices']==tests['observations'],'photo rays')
        if entrance:
            require(0<=rays['rounded_px_delta']<.008,'reprojected pixels')
    if cuts is not None:
        tests.update(sections=edition['sections']*2,floor_windows=edition['plans']*5)
        records=read(sources['index'])
        for k,plan in [('sections',False),('floor_windows',True)]:
            sheets=state['comparisons'][k]['sheets']
            require(set(sheets)=={r['code'] for r in records['slices'] if (r['axis']=='z')==plan}
                    and max(sheets.values())==state['comparisons'][k]['max_m'],k)
    for k,n in tests.items():
        result=state['comparisons'][k]
        require(result['vertices']==n and 0<=result['max_m']<1.e-8,k)
    renders=dict(main='Campus.png',detail='Nanyong.png')
    if entrance:
        renders['entrance']='Entrance.png'
        require(state['entrance']['labels']['sections']==8 and
                state['detail']['labels']['sections']==12,'section labels')
    for k,name in renders.items():
        render=project/name
        require(digest(render)==state[k]['sha256'],name)
        with Image.open(render) as image:
            image.load()
            require(image.format=='PNG' and list(image.size)==state[k]['size'],name)
        files[name]=render
    require(state['main']['labels']['map_marks']==59 and state['detail']['labels']['courts']==7
            and state['detail']['labels']['lift_stops']==5,'labels')
    files.update({'project.json':project/'project.json','NOTICE.txt':BASE/'survey/NOTICE.txt',
                  'README.txt':HERE/'readme.txt'})
    require(not any(p.is_symlink() for p in files.values()),'linked file')
    output=home/'Suzhou-GIS.zip'
    archive(files,output)
    result=dict(model=model,scene=scene,crs=src['crs'],relative_z=True,offset=src['offset'],
                layers=counts,gdal=src['gdal'],qgis=state['version'],checks=checks,
                validation=src['validation'],shifted=src['shifted'],raster=src['raster'],
                comparisons=state['comparisons'],main=state['main'],detail=state['detail'],
                archive=read(output.with_suffix('.zip.json')))
    if entrance:result['entrance']=state['entrance']
    with (home/'qa/final-geo.json').open('x',encoding='utf8') as out:
        print(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=1),file=out)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ['home','project']:parser.add_argument(arg,type=Path)
    parser.add_argument('--route-dir',type=Path)
    parser.add_argument('--cuts',type=Path)
    bundle(**vars(parser.parse_args()))

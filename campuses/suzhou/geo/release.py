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
from records import read,digest,require
from package import archive

COUNTS={'origin':1,'map_marks':59,'cameras':59,'walk_starts':59,'walk_segments':204,
        'journeys':3422,'sections':16,'floor_windows':19,'courts':7,'lift_stops':38,
        'observations':311,'film_tracks':59,'film_frames':6330}


def bundle(home,project):
    folder=project/'relocated'
    state=read(project/'project.json')
    src=read(folder/'layers.json')
    model=digest(home/'site/mesh.bin')
    scene=digest(home/'site/campus.json')
    require(src['version']=='SZ01-geo/1' and src['scene']==scene and src['model']==model,
            'source state')
    require(src['crs']==32651 and src['relative_z'] and src['validation']['count']==9 and
            src['raster']['pixel_m']==.5 and src['raster']['matching_rgb']==11798080,
            'geometry or metadata')
    sources={'guide':home/'qa/final-guide.json','survey':home/'qa/calibration.json',
             'positions':home/'starts/positions.csv'}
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
    for k,n in COUNTS.items():
        expected=src['layers'][k]
        actual=state['layers'][k]
        require(actual['count']==expected['count']==n and
                actual['vertices']==expected['vertices'] and
                actual['z']==(expected['kind'] in ('Z','A','L')),k)
    for k,n in [('walk_segments',426002),('walk_starts',59),('film_frames',6330)]:
        result=state['comparisons'][k]
        require(result['vertices']==n and 0<=result['max_m']<1.e-8,k)
    for k,name in [('main','Campus.png'),('detail','Nanyong.png')]:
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
                layers=COUNTS,gdal=src['gdal'],qgis=state['version'],checks=checks,
                validation=src['validation'],shifted=src['shifted'],raster=src['raster'],
                comparisons=state['comparisons'],main=state['main'],detail=state['detail'],
                archive=read(output.with_suffix('.zip.json')))
    with (home/'qa/final-geo.json').open('x',encoding='utf8') as out:
        print(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=1),file=out)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ['home','project']:parser.add_argument(arg,type=Path)
    bundle(**vars(parser.parse_args()))

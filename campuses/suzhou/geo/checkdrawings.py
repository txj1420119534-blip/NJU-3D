"""Write a small GeoPackage of cuts and check its actual WKB independently."""
from pathlib import Path
import argparse
from copy import deepcopy
import sys

from osgeo import ogr

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from export import Table,drawings,require,read,write,sha
from cutcheck import EDITION,compare


def run(index,site,out):
    book=read(index)
    scene=read(site/'campus.json')
    frame=scene['frame']
    origin=[frame['E0'],frame['N0'],0.]
    require(book['mesh']==sha(site/'mesh.bin') and book['scene']==sha(site/'campus.json')
            and frame['epsg']==32651,'wrong scene')
    version,=[v for v,c in EDITION.items() if c['drawing']==book['version']]
    out.mkdir(parents=True)
    path=out/'Cutcheck.gpkg'
    db=ogr.GetDriverByName('GPKG').CreateDataSource(str(path))
    tables={}
    def layer(key,*args):
        result=Table(db,key,*args)
        result.offset=origin[:2]
        tables[key]=result
        return result
    drawings(layer,book)
    for table in tables.values():table.close()
    db=None

    db=ogr.Open(str(path),0)
    require(db.GetLayerCount()==2,'layer count')
    cached={}
    for key in tables:
        source=db.GetLayerByName(key)
        require(source.GetSpatialRef().GetAuthorityCode(None)=='32651','CRS')
        cached[key]=[(feature.items(),bytes(feature.GetGeometryRef().ExportToIsoWkb(ogr.wkbNDR)))
                     for feature in source]
    source=db=None
    result=compare(book,version,cached.__getitem__,origin)
    rejected=[]
    def reject(data,label):
        try:compare(data,version,cached.__getitem__,origin)
        except (KeyError,ValueError):rejected.append(label)
        else:raise ValueError(('accepted a damaged record',label))
    for label in ['azimuth','floor','anchor','offset','sheet','bounds','station']:
        test=deepcopy(book)
        section=next(row for row in test['slices'] if row['code']=='F1')
        plan=next(row for row in test['slices'] if row['axis']=='z')
        if label=='azimuth':section['yaw']+=.002
        elif label=='floor':plan['base']+=.005
        elif label=='anchor':test['assets']['nanyong']['anchor'][1]+=.02
        elif label=='offset':section['value']+=.02
        elif label=='sheet':plan['code']='XX'
        elif label=='bounds':plan['bounds'][0][1]-=.01
        elif label=='station':test['assets']['library']['map_id']+=1
        reject(test,label)
    # Reverse endpoints without changing the undirected segment or extent.
    key='sections'
    attrs,raw=cached[key][0]
    cached[key][0]=(attrs,raw[:9]+raw[33:]+raw[9:33])
    reject(book,'reversed cut')
    cached[key][0]=(attrs,raw)
    key='floor_windows'
    attrs,raw=cached[key][0]
    cached[key][0]=(attrs,raw[:-8])
    reject(book,'lost height')
    write(out/'check.json',dict(scene=book['scene'],mesh=book['mesh'],source=sha(index),
          edition=version,package=sha(path),checks=result,rejected=rejected))
    print(version,{k:(len(r['sheets']),r['vertices'],r['max_m']) for k,r in result.items()},
          len(rejected),'negative tests')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ['index','site','out']:parser.add_argument(k,type=Path)
    run(**vars(parser.parse_args()))

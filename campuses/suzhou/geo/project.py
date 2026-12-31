"""Build and relocate a QGIS project using only local files.

Invoke with the QGIS Python API in an isolated profile and no desktop.
The final readback is performed in a different QgsProject after copying
to another directory. Never edit the original GeoPackage.
"""
from pathlib import Path
import argparse
import json
import math
import os
import re
import shutil
import struct
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import numpy as np

os.environ['QT_QPA_PLATFORM']='offscreen'

from qgis.PyQt.QtCore import QSize
from qgis.PyQt.QtGui import QColor,QFont
from qgis.core import (Qgis,QgsApplication,QgsCoordinateReferenceSystem,QgsProject,
    QgsVectorLayer,QgsRasterLayer,QgsSettings,QgsMarkerSymbol,QgsLineSymbol,
    QgsFillSymbol,QgsSingleSymbolRenderer,QgsPalLayerSettings,QgsTextBufferSettings,
    QgsTextFormat,QgsVectorLayerSimpleLabeling,QgsRectangle,QgsMapSettings,
    QgsReferencedRectangle,QgsMapRendererSequentialJob,QgsWkbTypes)

sys.path.insert(0,str(Path(__file__).resolve().parent))
from export import read,write,sha,require
import cutcheck

NAMES={
    'map_marks':'01　校图编号',
    'walk_starts':'02　实际步行起点',
    'walk_segments':'03　已回放的步行线',
    'cameras':'04　编号观察机位',
    'origin':'05　北入口原点',
    'courts':'06　南雍楼七院',
    'lift_stops':'07　模型电梯各停站',
    'sections':'08　竖向剖切位置',
    'floor_windows':'09　平面截线范围',
    'observations':'10　实景机位至复核点',
    'film_tracks':'11　影片分章轨迹',
    'film_frames':'12　影片逐帧机位',
    'journeys':'13　任意两站导览索引',
    'ortho':'14　校区模型正射  ·  0.50 m'
}
STYLES={
    'map_marks':('circle','#a63325','2.15','label'),
    'walk_starts':('triangle','#0a6159','2.45',None),
    'cameras':('square','#bf5126','2.4','camera'),
    'origin':('star','#cf3127','5.2',None),
    'courts':('circle','#006b61','3.05','name_zh'),
    'lift_stops':('square','#b96413','2.75','name_zh'),
    'sections':('line','#b42a1a','0.60','code'),
    'walk_segments':('line','#006c64','0.53',None),
    'film_tracks':('line','#d16313','0.64','chapter'),
    'film_frames':('circle','#833514','1.4',None),
    'observations':('line','#8f4082','0.30',None),
    'floor_windows':('window','#2f6894','0.52',None)
}
DEFAULT=['map_marks','walk_starts','walk_segments','ortho']
FILES=['Suzhou.tif','Suzhou.gpkg','layers.json']
SUPPORT='Suzhou_attachments.zip'


def label(layer,key,name,ink):
    conf=QgsPalLayerSettings()
    conf.fieldName=name
    if key=='lift_stops':
        # Keep every platform at its own Z. Draw the label only once per XY.
        conf.isExpression=True
        conf.fieldName='CASE WHEN "fid" = minimum("fid", group_by:="lift_id") THEN "name_zh" END'
    conf.priority=10 if key=='map_marks' else 5
    is_line=layer.geometryType()==Qgis.GeometryType.Line
    conf.placement=Qgis.LabelPlacement.Line if is_line else Qgis.LabelPlacement.AroundPoint
    conf.dist=1.45 if not is_line else 1.0
    txt=QgsTextFormat()
    txt.setColor(QColor(ink))
    font=QFont('Noto Sans CJK SC')
    font.setBold(True)
    txt.setFont(font)
    txt.setSize({'map_marks':10.2,'sections':13.2}.get(key,9.8))
    buf=QgsTextBufferSettings()
    buf.setEnabled(True)
    buf.setSize(.69)
    buf.setColor(QColor('#fffdf6'))
    txt.setBuffer(buf)
    conf.setFormat(txt)
    layer.setLabelsEnabled(True)
    layer.setLabeling(QgsVectorLayerSimpleLabeling(conf))


def style(layer,key):
    shape,ink,size,text=STYLES[key]
    if shape=='line':
        symbol=QgsLineSymbol.createSimple(dict(line_color=ink,line_width=size))
        if key=='walk_segments':
            under=QgsLineSymbol.createSimple(dict(line_color='#fffaf0',line_width='1.02'))
            under.appendSymbolLayer(symbol.symbolLayer(0).clone())
            symbol=under
    elif shape=='window':
        symbol=QgsFillSymbol.createSimple(dict(style='no',outline_color=ink,outline_width=size))
    else:
        symbol=QgsMarkerSymbol.createSimple(dict(name=shape,color=ink,size=size,
             outline_color='#fffdf6',outline_width='0.32'))
    layer.setRenderer(QgsSingleSymbolRenderer(symbol))
    if text:label(layer,key,text,'#6b2119' if key=='map_marks' else ink)


def create(folder,summary):
    project=QgsProject()
    crs=QgsCoordinateReferenceSystem('EPSG:32651')
    project.setCrs(crs)
    project.setTitle('NJU-3D　南京大学苏州校区　01')
    project.setFilePathStorage(Qgis.FilePathType.Relative)
    root=project.layerTreeRoot()
    for key,title in NAMES.items():
        if key=='ortho':
            layer=QgsRasterLayer(str((folder/'Suzhou.tif').resolve()),title,'gdal')
            require(layer.isValid(),key)
            layer.renderer().setOpacity(.78)
        else:
            uri=str((folder/'Suzhou.gpkg').resolve())+'|layername='+key
            layer=QgsVectorLayer(uri,title,'ogr')
            require(layer.isValid(),key)
            layer.setReadOnly(True)
            if key!='journeys':style(layer,key)
            if key=='map_marks':layer.setDisplayExpression('"label" || \'  \' || "name_zh"')
            layer.setMapTipTemplate(summary['layers'][key]['description'])
        layer.setCustomProperty('suzhou/key',key)
        project.addMapLayer(layer,False)
        node=root.addLayer(layer)
        node.setItemVisibilityChecked(key in DEFAULT)
        node.setExpanded(False)
    e,n=summary['offset']
    area=QgsRectangle(e-953,n-812,e+560,n+358)
    project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(area,crs))
    path=(folder/'Suzhou.qgs').resolve()
    require(not path.exists() and project.write(str(path)),project.error())
    project.clear()
    # QGIS may populate author and save-user fields from the OS. Retain the
    # native schema, removing only auto-entered user and host provenance.
    doc=path.read_text(encoding='utf8')
    doc=re.sub(r'\s+(?:saveUser|saveUserFull|saveUserFullName)="[^"]*"','',doc)
    doc=re.sub(r'<author[^>]*>[^<]*</author>','<author>NJU-3D / Suzhou</author>',doc)
    require(str(folder.resolve()) not in doc and '/workspace/' not in doc and
            '/home/' not in doc and 'file:///' not in doc,'non-portable reference')
    parsed=ET.fromstring(doc)
    for tag in parsed.findall('.//projectlayers/maplayer/datasource'):
        require(tag.text.startswith(('./Suzhou.gpkg|layername=','./Suzhou.tif')),tag.text)
    sid=parsed.find('.//ProjectStyleSettings').get('projectStyleId')
    require(re.fullmatch('attachment:///[a-zA-Z0-9]+_styles.db',sid),sid)
    with ZipFile(folder/SUPPORT) as archive:
        require(archive.namelist()==[sid.split('/')[-1]] and archive.testzip() is None,
                'unexpected project attachments')
    path.write_text(doc,encoding='utf8')
    return path


def load_copy(path,summary):
    project=QgsProject()
    require(project.read(str(path.resolve())),project.error())
    require(project.crs().authid()=='EPSG:32651','project CRS')
    layers={layer.customProperty('suzhou/key'):layer for layer in project.mapLayers().values()}
    require(len(layers)==len(project.mapLayers()) and layers.keys()==NAMES.keys(),'project inventory')
    inventory={}
    for key,layer in layers.items():
        src=Path(layer.source().split('|')[0])
        require(layer.isValid() and src.parent.resolve()==path.resolve().parent,
                ('failed relocation',key,src))
        if key!='journeys':require(layer.crs()==project.crs(),('crs',key))
        if key=='ortho':
            require([layer.width(),layer.height()]==summary['raster']['dimensions'],'raster size')
            continue
        expected=summary['layers'][key]
        require(layer.featureCount()==expected['count'] and
                set(layer.fields().names())==set(expected['columns'])|{'fid'},('fields',key))
        z=QgsWkbTypes.hasZ(layer.wkbType())
        require(z==(expected['kind'] in 'ZLA'),('Z presence',key))
        count=size=0
        for feature in layer.getFeatures():
            geom=feature.geometry()
            if key=='journeys':
                require(geom.isNull(),key)
            else:
                require(not geom.isNull() and not geom.isEmpty(),key)
                size+=geom.constGet().nCoordinates()
            count+=1
        require(count==expected['count'] and size==expected['vertices'],('quantity',key,count,size))
        inventory[key]=dict(count=count,vertices=size,z=z)
    return project,layers,inventory


def coords(feature):
    raw=bytes(feature.geometry().asWkb())
    endian,kind=struct.unpack_from('<BI',raw)
    require(endian==1 and kind in (1001,1002,0x80000001,0x80000002),'PointZ or LineStringZ')
    line=kind in (1002,0x80000002)
    n=struct.unpack_from('<I',raw,5)[0] if line else 1
    return np.frombuffer(raw,dtype='<f8',offset=9 if line else 5).reshape(n,3)


def compare(layers,summary,home,route_dir=None,cuts=None):
    from sightcheck import trace
    files=dict(cutcheck.routes(home,route_dir),scene=home/'site/campus.json',
               survey=home/'qa/calibration.json')
    if cuts is not None:files['index']=cuts/'index.json'
    for k,file in files.items():require(sha(file)==summary['sources'][k],('source changed',k))
    scene=read(files['scene'])
    origin=np.array([scene['frame']['E0'],scene['frame']['N0'],0.])
    stops=read(files['graph'])['stops']
    samples=np.loadtxt(files['samples'])
    edges={}
    i=0
    for r in read(files['guide'])['results']:
        a,b,n=r['a'],r['b'],r['count']
        sample=samples[i:i+n]
        require(np.all(sample[:,:2]==[a,b]),('wrong segment',a,b))
        edges[a,b]=np.vstack((stops[str(a)],sample[:,3:]))
        i+=n
    require(len(samples)==i==cutcheck.EDITION[summary['version']]['steps'],'incomplete walk')
    poses={j:row['eye'] for j,row in enumerate(scene['route'],1)}
    stats={}
    for key,ref in [('walk_segments',edges),('walk_starts',dict(stops)),('film_frames',poses)]:
        count=0
        peak=0.
        for feat in layers[key].getFeatures():
            if key=='walk_segments':index=(feat['src'],feat['dst'])
            elif key=='walk_starts':index=str(feat['no'])
            else:index=feat['frame_no']
            expected=np.array(ref.pop(index)).reshape(-1,3)
            actual=coords(feat)-origin
            if key.startswith('walk_'):actual[:,2]+=1.63
            require(actual.shape==expected.shape and np.isfinite(actual).all(),(key,index))
            count+=len(actual)
            peak=max(peak,float(np.linalg.norm(actual-expected,axis=1).max()))
        require(not ref and peak<1e-8,(key,peak))
        stats[key]=dict(vertices=count,max_m=peak)
    rays=((f.attributeMap(),coords(f)) for f in layers['observations'].getFeatures())
    stats['observations']=trace(scene,read(files['survey']),summary['version'],rays,origin)
    if cuts is not None:
        def features(key):
            for feature in layers[key].getFeatures():
                yield feature.attributeMap(),bytes(feature.geometry().asWkb())
        stats.update(cutcheck.compare(read(files['index']),summary['version'],features,origin))
    return stats


def render(project,layers,extent,size,keys,path):
    settings=QgsMapSettings()
    settings.setDestinationCrs(project.crs())
    settings.setOutputSize(QSize(*size))
    settings.setOutputDpi(108)
    settings.setBackgroundColor(QColor('#fffdf8'))
    settings.setExtent(extent)
    settings.setLayers([layers[k] for k in keys])
    job=QgsMapRendererSequentialJob(settings)
    job.start()
    job.waitForFinished()
    require(not job.errors(),str(job.errors()))
    image=job.renderedImage()
    require(not image.isNull() and image.save(str(path)),'map render')
    labels=job.takeLabelingResults()
    counts={}
    if labels:
        for entry in labels.allLabels():
            counts[entry.layerID]=counts.get(entry.layerID,0)+1
    return dict(sha256=sha(path),size=size,labels={k:counts.get(layers[k].id(),0) for k in keys})


def section_frame(layer,ratio,margin=14.):
    """Fit the selected lines, leaving space beyond all printed endpoints."""
    r=layer.extent()
    require(r.isFinite() and not r.isEmpty(),'no visible section lines')
    w=max(r.width()+2*margin,(r.height()+2*margin)*ratio)
    h=w/ratio
    x,y=r.center().x(),r.center().y()
    view=QgsRectangle(x-w/2,y-h/2,x+w/2,y+h/2)
    for feat in layer.getFeatures():
        vertices=coords(feat)
        gap=min(vertices[:,0].min()-view.xMinimum(),view.xMaximum()-vertices[:,0].max(),
                vertices[:,1].min()-view.yMinimum(),view.yMaximum()-vertices[:,1].max())
        require(gap>=margin-1e-6,('cut endpoint outside viewport',feat['code'],gap))
    return view


def main(data,temp,home,route_dir=None,cuts=None):
    data=data.resolve()
    temp=temp.resolve()
    temp.mkdir(parents=True)
    env=temp/'settings'
    env.mkdir()
    os.environ['QGIS_CUSTOM_CONFIG_PATH']=str(env)
    os.environ['XDG_CACHE_HOME']=str(env/'cache')
    os.environ['XDG_CONFIG_HOME']=str(env/'config')
    os.environ['XDG_DATA_HOME']=str(env/'share')
    QgsApplication.setPrefixPath('/usr',True)
    app=QgsApplication([],False,str(env))
    app.initQgis()
    QgsSettings().setValue('qgis/walForSqlite3',False)
    summary=read(data/'layers.json')
    entrance=summary['version']=='SZ01-geo/2'
    require(not entrance or cuts is not None,'provide --cuts for the entrance edition')
    before={k:sha(data/k) for k in FILES}
    require(before['Suzhou.tif']==summary['raster']['sha256'] and
            before['Suzhou.gpkg']==summary['package'],'wrong source')
    def copy(where):
        where.mkdir()
        for name in FILES:shutil.copyfile(data/name,where/name)
    draft=temp/'draft'
    copy(draft)
    project_file=create(draft,summary)
    print('created',Qgis.QGIS_VERSION,project_file,flush=True)
    moved=temp/'relocated'
    copy(moved)
    path=moved/project_file.name
    shutil.copyfile(project_file,path)
    shutil.copyfile(draft/SUPPORT,moved/SUPPORT)
    project,layers,inventory=load_copy(path,summary)
    native=project.viewSettings().defaultViewExtent()
    require(native.width()>1300 and not native.isEmpty(),'default view')
    selected=[k for k in NAMES if project.layerTreeRoot().findLayer(layers[k]).isVisible()]
    require(selected==DEFAULT,('unexpected visibility',selected))
    print('read',len(inventory),'layers plus raster',flush=True)
    samples=compare(layers,summary,home,route_dir,cuts)
    print('verified',samples,flush=True)
    mainmap=render(project,layers,QgsRectangle(native),(2112,1584),selected,temp/'Campus.png')
    e,n=summary['offset']
    extra={}
    sections=layers['sections']
    if entrance:
        require(sections.setSubsetString("asset='nanyong'") and sections.featureCount()==12,
                'central ridge sections')
    central=section_frame(sections,1576/1280) if entrance else QgsRectangle(e-94,n-181,e+158,n+20)
    detail=render(project,layers,central,
        (1576,1280),['courts','lift_stops','sections','ortho'],temp/'Nanyong.png')
    print('main',mainmap,'detail',detail,flush=True)
    require(mainmap['labels']['map_marks']==59 and detail['labels']['courts']==7 and
            detail['labels']['lift_stops']==5,'missing or duplicated labels')
    if entrance:
        require(sections.setSubsetString("asset IN ('tianshu','wenzheng')") and
                sections.featureCount()==8,'entrance sections')
        require(detail['labels']['sections']==12,'ridge label coverage')
        extra['entrance']=render(project,layers,section_frame(sections,1392/1628),
            (1392,1628),['sections','ortho'],temp/'Entrance.png')
        print('entrance',extra['entrance'],flush=True)
        require(extra['entrance']['labels']['sections']==8,'label coverage')
        require(sections.setSubsetString('') and sections.featureCount()==24,'restore sections')
    layers.clear()
    project.clear()
    del project
    app.exitQgis()
    require(all(sha(moved/k)==before[k]==sha(data/k) for k in FILES),'QGIS modified the dataset')
    require(sha(project_file)==sha(path) and sha(draft/SUPPORT)==sha(moved/SUPPORT),'project changed')
    write(temp/'project.json',dict(version=Qgis.QGIS_VERSION,source=before,
          sha256=sha(project_file),attachment=sha(moved/SUPPORT),relocated=True,
          layers=inventory,comparisons=samples,main=mainmap,detail=detail,**extra))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data',type=Path)
    parser.add_argument('temp',type=Path)
    parser.add_argument('home',type=Path)
    parser.add_argument('--route-dir',type=Path)
    parser.add_argument('--cuts',type=Path)
    args=parser.parse_args()
    main(**vars(args))

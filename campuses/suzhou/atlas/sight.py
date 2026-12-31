"""Link each camera of each encoded shot to the full-resolution obstruction survey."""
import csv
from io import StringIO
import math
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'film')]
from records import BASE,read,require,digest
from frame import SURF
from probe import movement
from windows import keys


def rows(data):
    """Rebuild the Embree instance layout and motion camera file without rendering."""
    layout=StringIO()
    print('SJ01',len(data['materials']),len(data['parts']),file=layout)
    for n,c,r,k in data['materials']:print(n,int(c,16),r,SURF.index(k),file=layout)
    for p in data['parts']:
        print(*(p[k] for k in ['key','offset','vertices','faces','instances','lod']),file=layout)
    cameras=[]
    for a in data['route']:
        require(not any(a.get(k) for k in ['offset','roll','ortho']),'unexpected motion gate')
        cameras.append(' '.join(map(str,[*a['eye'],*a['target'],a['lens'],0]))+'\n')
    return layout.getvalue(),cameras


def inspect(data,table,raw):
    """Repeat the reductions on unrounded distances. Check motion and coverage."""
    stats=movement(data)
    require(len(raw)==len(data['route'])==6330 and len(table)==len(stats)==59,'frame count')
    for i,v in enumerate(raw,1):
        require(v['frame']==i and all(math.isfinite(x) for x in v.values())
                and v['front']>=2.25 and v['front_min']>=.59 and v['near']>=.29 and
                0<=v['leaves']<=.5 and 0<=v['focus_leaves']<=.33334 and
                0<=v['down'] and 0<=v['up'] and -1<=v['closest_material']<len(data['materials'])
                and v['closest_material'].is_integer(),('obstruction',i))
    limits={}
    for record,chapter in zip(table,data['meta']['chapters'],strict=True):
        key=chapter['key']
        require(all(chapter[k]==record[k] for k in ('key','first','last')),'chapter order')
        part=raw[record['first']-1:record['last']]
        nearest=min(part,key=lambda r:r['near'])
        mat=int(nearest['closest_material'])
        actual=dict(material=data['materials'][mat][0] if mat>=0 else None,where=int(nearest['frame']))
        for k in ('front','front_min','near','up','down'):actual[k]=round(min(v[k] for v in part),3)
        for k in ('leaves','focus_leaves'):
            peak=max(part,key=lambda r:r[k])
            actual[k]=round(peak[k],4)
            actual[k+'_at']=int(peak['frame'])
        require(actual==record['results'] and stats[key].keys()==record['motion'].keys() and
                all(abs(v-record['motion'][k])<1.e-7 for k,v in stats[key].items()),('camera survey',key))
    for k in ('front','front_min','near','leaves','focus_leaves'):
        row=(max if 'leaves' in k else min)(raw,key=lambda r:r[k])
        limits[k]=dict(value=row[k],frame=int(row['frame']))
    return dict(frames=len(raw),chapters=len(table),limits=limits,
            length_m=sum(v['length_m'] for v in stats.values()),
            turn_deg_s=max(v['turn_deg_s'] for v in stats.values()))


def windows(r,scene,source,layout,cameras):
    """Inspect the independent render at two in-between positions per take plus the opener."""
    folder=r.root/'qa/windows1'
    sample=r.read('windows1/inspection')
    steps=keys(scene)
    track=''.join(cameras[i-1] for _,i,_ in steps)
    run=r.read('windows1/run')
    expected=[str(i) for _,i,_ in steps]
    require(sample['mesh']==source['mesh'] and sample['scene']==source['scene']==run['source_sha256']
            and sample['renderer']==source['renderer'] and sample['sequence']==digest(folder/'camera.txt')
            and (folder/'camera.txt').read_text()==track and (folder/'layout.txt').read_text()==layout,
            'window pose files')
    require(run['motion'] and run['frames']==expected and set(expected)==run['rgb24_sha256'].keys()
            and (run['width'],run['height'],run['spp'],run['stills'])==(448,252,4,'jpg'),
            'windows timeline')
    seen={}
    for v,(j,n,key) in zip(sample['frames'],steps,strict=True):
        image=folder/(str(n)+'.jpg')
        require([v[k] for k in ['chapter','number','key','sha256']]==[j,n,key,digest(image)] and
                image.stat().st_size>1500,('window',n))
        seen.setdefault(key,[]).append(n)
    return seen


def verify(r,scene,shots):
    north='horizon' in scene['meta']
    rel='poses' if north else 'probe'
    base=r.root/'qa'/rel
    ref=r.read(rel+'/summary')
    for item in ['cam.txt','layout.txt','probe.csv']:r.add(base/item,item)
    layout,cameras=rows(scene)
    require((base/'layout.txt').read_text()==layout and
            (base/'cam.txt').read_text()==''.join(cameras),'unrelated camera track')
    with (base/'probe.csv').open() as f:
        raw=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
    result=inspect(scene,ref,raw)
    src=read(r.root/'film/source.json')
    require(src['script']==digest(BASE/'film/frame.py') and src['job']==digest(BASE/'film/movie.py')
            and src['mesh']==digest(r.root/'site/mesh.bin') and src['scene']==digest(r.root/'site/campus.json')
            and not src['checkpoint'] and src['preview_jpeg'] and src['crf']==17 and
            [src[k] for k in ['frames','width','height','samples','fps']]==
            [6330,1920,1080,4 if north else 9,24],'film source')
    if north:result['low_resolution']=windows(r,scene,src,layout,cameras)
    result['scene']=src['scene']
    result['model']=src['mesh']
    result['sources']={'render':digest(r.root/'film/source.json')}
    recorded=0
    for idx,shot in enumerate(shots):
        ch=scene['meta']['chapters'][idx]
        file=Path(shot['file'])
        key=ch['key']
        require(len(file.parts)==2 and file.name=='shot.mp4' and
                file.parts[0].startswith(f'{idx+1:02d}_{key}_') and file.parent.name.split('_')[-1].isdigit()
                and all(shot[k]==v for k,v in ch.items()),key)
        d=r.root/'film'/file.parent
        meta=read(d/'verified.json')
        require(all(shot[k]==v for k,v in meta.items()) and meta['sha256']==digest(d/file.name)
                and meta['bytes']==(d/file.name).stat().st_size,key)
        first,last=ch['first'],ch['last']
        if (d/'blocks.json').is_file():
            # A verified continuation retains its own source and individual
            # camera files. Re-decode both sides of each local edit.
            from blocks import check_take
            result['sources'][key]=check_take(r.root,idx+1,ch,layout,cameras,d)
            recorded+=last-first+1
            continue
        run=read(d/'run.json')
        require(len(run['frames'])==int(meta['nb_frames'])==last-first+1 and
                run['frames']==list(map(str,range(first,last+1))) and
                run['source_sha256']==src['scene'] and run['threads']==src['threads'] and
                [run[k] for k in ['width','height','spp','crf','motion','stills','sun','ambient','exposure']]==
                [1920,1080,src['samples'],src['crf'],True,'jpg',1.,1.,1.] and
                (d/'camera.txt').read_text()==''.join(cameras[first-1:last]) and
                (d/'layout.txt').read_text()==layout,('different camera',key))
        result['sources'][key]={k:digest(d/k) for k in ['camera.txt','run.json','verified.json']}
        recorded+=last-first+1
    result['covered']=recorded
    return result

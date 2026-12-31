"""Tie all 57 detailed plates to N8 and add two matched north-wing views."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

from PIL import Image,ImageDraw

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/p) for p in ('porch','guide','exchange','campus')]
from back_views import audit,digest,need,read,poses,MOVES,W,H,S
from details import read_model,registration,render,DETAILS as BASE_VIEWS
from fixtures import DETAILS as PORCH_VIEWS
from catalog import local_point
from paired import PAGE,WINE,TEAL,MUTED,LINE,DARK,text,plate

# Same two additions as the N8 batch schedule, without patching the base catalog.
DETAILS=BASE_VIEWS|PORCH_VIEWS


def figures(rows):
    return dict(poses=len(rows),in_frame=sum(x['frustum_vertices'] for x in rows),
                px=max(x['max_px'] for x in rows),
                px_32=max(x['max_placement32_px'] for x in rows))


def verify(root,data,load,catalog):
    folder=root/'details'
    index=read(folder/'index.json')
    need(index['source']==digest(root/'site/campus.json') and
         (index['width'],index['height'],index['spp'])==(1280,720,9),'release')
    need(set(index['items'])==set(DETAILS) and
         len(DETAILS)==15 and index['total_pairs']==57,'coverage')
    result={}
    all_images=set()
    rows=[]
    for k,series in index['items'].items():
        asset=catalog[k]
        need((series['title'],series['asset'],series['anchor'])==
             (asset['title'],asset['id'],asset['anchor']),'asset')
        need(digest(folder/k/'pair.jpg')==series['pair_sha256'],'plate')
        rr=registration(data,load,asset,W)
        need(set(rr)==set(series['cameras'])=={'Detail_'+n for n in DETAILS[k].split()},k)
        for name,c in series['cameras'].items():
            need(c['camera']==asset['details'][name] and
                 all(c[field]==v for field,v in rr[name].items()),name)
            for key,path in [('campus','campus/'+c['camera']['source_camera']+'.jpg'),
                             ('local',k+'/'+name+'.jpg')]:
                need(c[key]==path and path not in all_images and
                     digest(folder/path)==c[key+'_sha256'],path)
                with Image.open(folder/path) as im:
                    need(im.size==(W,H) and im.mode=='RGB',path)
                    im.verify()
                all_images.add(path)
        rows.extend(rr.values())
        result[k]=dict(figures(list(rr.values())),sheet=series['pair_sha256'])
        print(k,result[k]['poses'],flush=True)
    need(len(all_images)==114 and len(rows)==57,'paired images')
    return dict(index=digest(folder/'index.json'),summary=figures(rows),assets=result)


def displaced(data,load,src):
    views=poses(data)
    views={k:views[k] for k in MOVES}
    combined={'parts':data['parts'],'materials':data['materials'],'cameras':views}
    cameras={}
    for k,cam in views.items():
        old=MOVES[k][0]
        same=data['cameras'][old]
        need(cam['target']==same['target'] and cam['lens']==same['lens'],'refocused')
        c=dict(cam,source_camera=k)
        for key in ('eye','target'):
            c[key]=list(local_point(cam[key],src['anchor']))
        cameras['Detail_'+k]=c
    asset=dict(src,details=cameras)
    return combined,asset,registration(combined,load,asset,W)


def proof(root,tool,out,rerun):
    scene=root/'site'
    details=root/'details'
    rear=root/'sections/back'
    data,load=read_model(scene)
    points=audit(root,rear)
    back=read(rear/'run.json')
    need(digest(tool)==back['renderer'],'renderer')
    manifest=root/'blend/catalog.json'
    original=read(manifest)['bundles']
    first=verify(root,data,load,original)
    changed,asset,checks=displaced(data,load,original['wenzheng'])
    record=dict(source=back['source_sha256'],mesh=back['mesh'],renderer=back['renderer'],
                original=first,anchor=asset['anchor'],catalog=digest(manifest),
                readings=back['measurements'],images={},projection=checks,
                cameras=asset['details'],summary=figures(list(checks.values())))
    images=render(tool,changed,load,asset,W,S,1,order=list(asset['details']))
    if not rerun:
        out.mkdir()
    for key,pic in images.items():
        target=out/(key+'.png')
        if not rerun:
            with target.open('xb') as stream:
                pic.save(stream,format='PNG')
        with Image.open(target) as restored:
            need(restored.size==pic.size==(W,H) and restored.mode=='RGB'
                 and restored.tobytes()==pic.tobytes(),'studio pixels')
        record['images'][key]=digest(target)
    pages=[]
    for k in MOVES:
        page=compare(details,points,images,k,record)
        path=out/(k+'.jpg')
        if rerun:
            previous=read(out/'rear.json')['pages'][len(pages)]
            need(digest(path)==previous['sha256'],'comparison page')
            pages.append(previous)
        else:
            pages.append(plate(page,path))
    record['pages']=pages
    record['script']=digest(Path(__file__))
    if not rerun:
        with (out/'rear.json').open('x') as f:
            json.dump(record,f,ensure_ascii=False,allow_nan=False,indent=1)
            f.write('\n')
    need(json.loads(json.dumps(record,allow_nan=False))==read(out/'rear.json'),'readback')
    print('detailed',record['original']['summary'],'additional',record['summary'])


def compare(details,points,images,key,record):
    old,prev,now,label=MOVES[key]
    measures=record['readings']
    im=Image.new('RGB',(2176,1616),PAGE)
    g=ImageDraw.Draw(im)
    text(g,64,51,'南京大学苏州校区     /     文正楼     /     北翼视线',24,WINE,True)
    text(g,2112,51,old+'     /     '+key,22,MUTED,False,720,'rm')
    g.line((64,95,2112,95),fill=LINE,width=2)
    text(g,64,159,label.split(' · ')[1],46,DARK,True,1200)
    text(g,64,221,'左列为单独陈列，右列为整校。上下两排的目标点和焦距一致，建筑与树木未移动。',25,MUTED,False,1800)
    pairs=[(Image.open(details/'wenzheng'/('Detail_'+old+'.jpg')),Image.open(details/'campus'/(old+'.jpg'))),
           (images['Detail_'+key],Image.open(points[key]))]
    for i,(cam,where,row) in enumerate(zip((old,key),(prev,now),pairs,strict=True)):
        y=302+i*657
        note='原机位' if not i else '补充机位'
        colour=WINE if not i else TEAL
        text(g,64,y,f'{note}     /     局部 Y {where[1]:.2f} m     Z {where[2]:.2f} m',
             25,colour,True,899)
        a=measures[cam]
        msg=f"最短前向采样  {a['front_min']:.2f} m      树叶首命中  {100*a['leaves']:.2f}%"
        text(g,1104,y,msg,25,colour,True,960)
        for j,photo in enumerate(row):
            im.paste(photo.resize((1008,567),Image.Resampling.LANCZOS),(64+1040*j,y+39))
    text(g,64,1590,'树叶比例按抽样射线计，不能换算成画面遮挡面积。画面为研究模型实渲。',18,MUTED,False,1540)
    return im


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('root','tool','out'):
        cli.add_argument(k,type=Path)
    cli.add_argument('--verify',action='store_true')
    a=cli.parse_args()
    proof(a.root,a.tool,a.out,a.verify)

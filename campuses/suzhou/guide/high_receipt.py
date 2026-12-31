"""Bind 36 original WebGL captures to two walks, two displays and one pane."""
from argparse import ArgumentParser
from pathlib import Path
import json
import math
import sys

from PIL import Image,ImageDraw
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE))
from paired import read,digest,require,text,plate,PAGE,WINE,TEAL,MUTED
from high_pack import NAME,write

STEPS={'twin':[763,991,1483,1925,2345],'topwalk':[441,976,1374,2669]}
WINDOWS={'twin':991,'topwalk':441}
SIZES={'desktop':(1152,720),'touch':(390,813)}


def poses(test):
    proof=read(test/'test1.json')
    for k,sha in proof['results'].items():
        require(digest(test/k)==sha,'contacts '+k)
    positions={}
    keys=list(STEPS)
    for row in (test/'samples.txt').read_text().splitlines():
        route,_,step,*p=row.split()
        name=keys[int(route)-1]
        require(len(p)==3 and (name,step) not in positions,'duplicate')
        positions[name,step]=list(map(float,p))
    return proof,positions


def panel(parent,name,key,step,doc):
    path=parent/name/(key+step+'.png')
    require(digest(path)==doc['sha256'],'screenshot')
    with Image.open(path) as im:
        require(im.size==SIZES[name] and im.format=='PNG','display')
        return np.asarray(im.convert('RGB'))


def walk(out,batch,run,device,eyes,journeys):
    log=batch/device/'proof.json'
    page=read(log)
    require(page['source']==out['viewer'] and page['device']==device
            and page['positions']==digest(run/'samples.txt') and
            page['errors']==page['network']==[] and set(page['cases'])==set(STEPS),
            'incomplete run')
    for j,(key,stops) in enumerate(STEPS.items()):
        route=journeys[j]
        case=page['cases'][key]
        end=case['end']
        require(key==route['name'] and route['rate']==1 and
                set(case)==set(map(str,stops))|{'end'} and end['closed'] is True and
                abs(end['walk']-route['walk'])<.0001 and
                all(end[k]==route[k] for k in ('contacts','rides','calls')),'termination')
        for step in stops:
            x=case[str(step)]
            require(step==x['step'] and x['gl']==0 and x['triangles']>1000 and
                    math.dist(x['eye'],eyes[key,str(step)])<.00001 and
                    x['rate']==1 and x['software'] is True,'camera')
    return page,digest(log)


def compare(run,parents,batches):
    require(len(set(map(Path.resolve,parents+batches)))==4,'separate tests')
    proof,eyes=poses(run)
    packages=[]
    for folder in parents:
        stamp=read(folder/'checked.json')
        path=folder/NAME
        require(stamp['viewer']==digest(path) and stamp['proof']==digest(run/'test1.json')
                and stamp['bytes']==path.stat().st_size and stamp['model']==proof['model']
                and stamp['indoor']==17 and stamp['outdoor']==360,'edition')
        packages.append(stamp)
    src,dst=packages
    glass=dst['glass']
    require(glass['previous']==src['viewer'] and glass['viewer']==dst['viewer'] and
            glass['script']==digest(HERE/'high_glass.py') and glass['changed_vertices']==8 and
            glass['solid']==69 and glass['component']=='ridge_high','glass')
    images={}
    samples={}
    devices={}
    for device in SIZES:
        runs=[walk(p,b,run,device,eyes,proof['rates']) for p,b in zip(packages,batches,strict=True)]
        (old,a),(new,b)=runs
        require(old['browser']==new['browser'],'browser change')
        scores={}
        for key,stops in STEPS.items():
            for i in stops:
                name=key+str(i)
                d,e=[log['cases'][key][str(i)] for log in (old,new)]
                require(dict(d,sha256=e['sha256'],triangles=e['triangles'])==e,'motion change '+name)
                known={k:v for k,v in d.items() if k not in ('sha256','triangles')}
                require(samples.setdefault(name,known)==known,'device-dependent camera')
                x,y=[panel(p,device,key,str(i),z) for p,z in zip(batches,(d,e),strict=True)]
                diff=np.abs(x.astype('i2')-y)
                changed=int((diff!=0).any(axis=2).sum())
                count=x.shape[0]*x.shape[1]
                edge=[]
                if WINDOWS[key]==i:
                    # The software occluder can no longer reject the campus
                    # behind the newly translucent surface (web/cover.js).
                    require(changed>.1*count and e['triangles']>d['triangles'],'pane not visible')
                    images[device,key]=[Image.fromarray(v) for v in (x,y)]
                else:
                    require(d['triangles']==e['triangles'],'draw count drift '+name)
                    if changed:
                        # Three captures in Chromium 156 had four faint
                        # differences just above the two rounded corners.
                        # Record every value, define no general ignored area.
                        yy,xx=np.where(diff.max(axis=2)>0)
                        require(device=='desktop' and key=='topwalk' and
                                set(zip(yy,xx))<={(22,u) for u in (849,850,1115,1116)}
                                and diff.max()<=4,'unrelated pixels '+name)
                        edge=[dict(x=int(u),y=int(v),a=x[v,u].tolist(),b=y[v,u].tolist())
                              for v,u in zip(yy,xx,strict=True)]
                scores[name]=dict(before=d['sha256'],after=e['sha256'],
                                  triangles=[d['triangles'],e['triangles']],
                                  pixels=count,changed=changed,edge=edge,
                                  peak=int(diff.max()),mean=round(float(diff.mean()),6))
        devices[device]=dict(before=a,after=b,browser=new['browser'],scores=scores)
    result=dict(model=src['model'],proof=src['proof'],previous=src['viewer'],viewer=dst['viewer'],
                bytes=dst['bytes'],glass=glass,cameras=samples,devices=devices,
                scripts={p.name:digest(p) for p in [HERE/'high_receipt.py',HERE.parent/'web/high_browser.js']})
    return result,images


def sheet(images,out):
    im=Image.new('RGB',(1576,1238),PAGE)
    g=ImageDraw.Draw(im)
    text(g,44,54,'苏州校区     /     南雍楼     /     东侧长廊',25,WINE,True)
    text(g,44,121,'走到北端，在同一扇窗前回望校园',43,bold=True)
    text(g,44,192,'原显示    ·    深灰面遮住室外',24,WINE,True)
    text(g,614,192,'修订显示    ·    沿用南端透光材质',24,TEAL,True)
    text(g,1180,192,'窄屏复拍    /    原版与修订',22,TEAL,True)
    for row,key in enumerate(STEPS):
        y=226+row*450
        for i,frame in enumerate(images['desktop',key]):
            im.paste(frame.resize((552,345),Image.Resampling.LANCZOS),(44+570*i,y))
        for i,frame in enumerate(images['touch',key]):
            im.paste(frame.resize((166,345),Image.Resampling.LANCZOS),(1184+182*i,y))
        label='四层     /     西梯上楼，经北桥至第 991 步     /     眼位 +15.420 米' if not row else (
              '五层     /     北梯上楼，至第 441 步     /     眼位 +19.690 米')
        text(g,44,y+387,label,23,bold=True)
    g.line((44,1120,1532,1120),fill='#c8cdc6',width=2)
    text(g,44,1156,'同一套 N8 三维数据与步点。整片窗的位置、厚度和实体碰撞保持原值，只改显示用的八个顶点材质。',21,MUTED)
    text(g,44,1196,'本机 Chromium 软件 WebGL，左侧桌面视口 1152 × 720，右侧模拟视口 390 × 813。北窗分格和透光率待核。',21,MUTED)
    return plate(im,out/'North-Window.jpg')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('test','previous','current','before','after','out'):
        cli.add_argument(key,type=Path)
    args=cli.parse_args()
    record,figures=compare(args.test,[args.previous,args.current],[args.before,args.after])
    args.out.mkdir()
    record['plate']=sheet(figures,args.out)
    path=args.out/'windows.json'
    write(path,record)
    require(read(path)==json.loads(json.dumps(record)),'receipt')
    print(digest(path),record['plate'])
    for k,d in record['devices'].items():
        print(k,{name:v['changed'] for name,v in d['scores'].items()})

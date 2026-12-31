"""Reproject the two gallery walks and the south return in the complete site."""
from argparse import ArgumentParser
from math import sin,cos,dist
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import crown_site
from stair_frame import MODEL,SCENE,require
from stair_replay import digest,write,render
from crown_render import gates,LIT

TRIAL='bb3c56a7401ee4b59f7953d2f0bea7cea168c7dd8cd5a6837407cfeb8b1c3941'
STOPS={'twin':[991,1925,763,1483,2345],'topwalk':[441,1374,976,2669]}
OUTSIDE='A15 F6900 F6936 F6972 F7000 F7036 F7100 F7200 Eye Over A13 V127'.split()


def views(browser,test):
    doc=json.loads((browser/'desktop/proof.json').read_bytes())
    mark=test/'samples.txt'
    require(doc['device']=='desktop' and not doc['errors'] and not doc['network'] and
            doc['positions']==digest(mark) and len(doc['cases'])==2,'capture binding')
    anchors={}
    for ln in mark.read_text().splitlines():
        key,_,step,*eye=ln.split()
        anchors[int(key),int(step)]=list(map(float,eye))
    poses={}
    for j,(name,stops) in enumerate(STOPS.items(),1):
        for i in stops:
            d=doc['cases'][name][str(i)]
            a,t,p=d['yaw'],d['pitch'],d['eye']
            require(dist(anchors[j,i],p)<1.e-5 and abs(t+.078)<1.e-10 and d['step']==i,
                    'pose drift')
            # web/app.js vectors and sync, levelui.js IndoorGuide,
            # draw.js portrait scale = 1 at the 1152:720 desktop aspect.
            direction=sin(a)*cos(t),cos(a)*cos(t),sin(t)
            target=[x+14*u for x,u in zip(p,direction,strict=True)]
            poses[name+str(i)]=dict(eye=p,target=target,lens=21.5)
    return poses


def render_set(model,tool,folder,poses,size,spp):
    w,h=size
    render(model,tool,folder,poses,w,h,spp,LIT)
    d=json.loads((folder/'run.json').read_bytes())
    require(d['frames']==list(poses) and (w,h)==(d['width'],d['height']) and d['spp']==spp
            and len(set(d['rgb24_sha256'].values()))==len(poses) and
            d['source_sha256']==digest(model/'campus.json'),'frame coverage')
    return {k:digest(folder/k) for k in ['camera.txt','layout.txt','run.json']+
            [key+'.jpg' for key in poses]}


def study(site,stage,tool,out,run,browser,mode,spp):
    require(digest(site/'mesh.bin')==MODEL and digest(site/'campus.json')==SCENE,'N8')
    local=crown_site.verify(site,stage)
    require(local['trial']==TRIAL,'window finish')
    stamp=json.loads((tool.parent/'build.json').read_bytes())
    require(digest(tool)==stamp['renderer'] and stamp['script']==digest(HERE/'reflectance.py'),
            'renderer')
    sizes={}
    if mode=='walk':
        shots=views(browser,run)
        sizes[960,600]=list(shots)
        tags=['base','band']
    else:
        gateset,dims=gates()
        shots={k:gateset[k] for k in OUTSIDE}
        for k in shots:
            sizes.setdefault(dims[k],[]).append(k)
        tags=['band'] if mode=='facade' else ['base']
    out.mkdir()
    record=dict(source=MODEL,trial=TRIAL,tool=stamp,light=LIT,poses=shots,spp=spp,
                script=digest(Path(__file__)),views={})
    write(out/'cameras.json',shots)
    with TemporaryDirectory(dir=out,prefix='band-') as work:
        for tag in tags:
            model=Path(work)/tag
            model.mkdir()
            if tag=='base':
                data=json.loads((site/'campus.json').read_bytes())
                mesh=site/'mesh.bin'
            else:
                full=Path(work)/'full'
                data=crown_site.expand(site,stage,full)
                mesh=full/'mesh.bin'
            (model/'mesh.bin').symlink_to(mesh.resolve())
            data['cameras']=shots
            write(model/'campus.json',data)
            result={}
            for size,keys in sizes.items():
                folder=out/tag/keys[0]
                result[keys[0]]=render_set(model,tool,folder,{k:shots[k] for k in keys},size,spp)
                print(tag,size,len(keys),result[keys[0]]['camera.txt'],flush=True)
            require(digest(mesh)==(MODEL if tag=='base' else TRIAL),'source drift')
            record['views'][tag]=result
    if mode=='walk':
        base,band=[record['views'][k]['twin991'] for k in tags]
        require(base['camera.txt']==band['camera.txt'] and
                all(base[k+'.jpg']!=band[k+'.jpg'] for k in ('twin991','topwalk441')),
                'matched windows')
    write(out/'proof.json',record)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for key in ('site','stage','tool','out'):parser.add_argument(key,type=Path)
    parser.add_argument('--run',type=Path)
    parser.add_argument('--browser',type=Path)
    parser.add_argument('--mode',choices=('walk','facade','original'),default='walk')
    parser.add_argument('--spp',type=int,default=4)
    study(**vars(parser.parse_args()))

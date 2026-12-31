"""Render the complete N8 atlas with the film renderer at static camera gates.

Measure the exact original crop of each calibrated view. Check the raw pixels
again before encoding the visitor derivatives after the Blender readback.
"""
import argparse
from collections import defaultdict
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from PIL import Image,ImageStat

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'film')]
from records import BASE,read,require,digest
from gallery import SETS,Batch,save,verify_source
import frame


ENGINE='Embree 4.3.3 · SJ01 daylight'
FLIGHT=('approach','passage','crossing')
ENTRY={
    'approach':Batch('东门摄影复核',(
        ('Approach78','F78.0　沿草坪接近','从草坪上方观察两翼折线、连廊和天枢楼高厅。保留航拍画幅，树冠和前景建筑会遮挡低处。'),
    ),1920,1080),
    'passage':Batch('东门摄影复核',(
        ('Passage786','F78.6　飞临柱廊','用柱列和墙角定位这一帧，再把高厅折板投回画面。勾选「只看初次留出」可单看未参加这帧定位的读点。'),
    ),1300,731),
    'crossing':Batch('东门摄影复核',(
        ('Approach792','F79.2　跨过檐角','短短一秒多，檐角已移至近景。与前两帧对照，观察折面遮挡的变化。'),
    ),1920,1080),
    'folds':Batch('东门摄影复核',(
        ('PorchF818','F81.8　檐下的三组砖墙','以航拍约 81.8 秒的视角检查砖墙错位、柱头和入口铺地。保留镜头倾斜和滚转。'),
    ),1440,810),
    'front':Batch('东门摄影复核',(
        ('HallA17','A17　从西侧看天枢楼','从檐廊和折面尖端估计取景。原竣工照片的裁切、镜头校正和焦距尚不能唯一确定。'),
    ),1080,598),
    'poolfront':Batch('东门摄影复核',(
        ('PondG14','G14　羲和广场','从镜池正面看校训、折窗和两侧柱廊。取点落在水面或构件表面，水面倒影不提供实体点。'),
    ),1160,652),
    'reading':Batch('天枢楼与文正楼',(
        ('GardenHole','天枢楼 · 树池上方','由西雨篷下仰看树池开口和折板。树木是根据实景放置的概化实例。'),
        ('TianshuPass','天枢楼 · 穿堂望山','从校训背后望向山侧。对照近侧红墙和穿堂的净宽。'),
        ('TianshuRead','天枢楼 · 共享阅览空间','查看树池与桌列之间的通道。室内使用和家具为模型假设。'),
        ('GardenDoor','天枢楼 · 阅览室门口','从南侧阅览室走向连桥，检查玻璃门洞和红墙之间的视线。'),
        ('GardenBridge','天枢楼 · 连桥尽端','沿连桥走进北侧阅览室。行程选择「阅览连桥」可走过这一段。'),
        ('TianshuStair','天枢楼 · 回旋梯','从下方看栏杆、踏面与楼板开口。行程「折窗与回旋梯」在两端上下楼。'),
        ('TianshuHall','天枢楼 · 折窗高厅','从桌旁沿外廊方向看桁架与两排吊灯。桌椅和灯位为推定。'),
        ('PorchDoor','文正楼 · 南侧入口','沿草坪走近入口和砖墙，查看檐下阴影和通廊折角。'),
        ('Wenzheng','文正楼 · 廊下','从柱列一侧看入口与折廊的尺度。'),
        ('WenzhengCorner','文正楼 · 北翼转角','从侧面观察窗格、柱身和屋面收边。'),
        ('WenzhengHall','文正楼 · 内廊','进入内廊，沿两侧房间观察跨间开合，室内分隔为推定。'),
        ('PorchOffice','文正楼 · 二层梯厅','二层平台接内廊，行程「两端楼梯」可往返首层。'),
        ('WenzhengNorth','文正楼 · 北侧立面','从北向南看檐口与翼部。屋面和近侧树木仍有估算。')
    ))
}
NOTES={
    'RoadA12':'斜向观察低翼椭圆厅端墙、折面和遮阳屏。保留照片的取景与主点偏移，采用模拟日光。',
    'FieldA13':'广角移轴模型。以两侧山墙和看台入口校验比例。此处以日光查看原暮景机位。',
    'CourtA14':'从较低机位看北门砖柱、廊下与铺地。沿用照片构图，天光与灯光有差异。',
    'ArchTop':'从弧桥一侧看水面、岸线和对岸建筑。水面反射由日间渲染器计算。'
}
# Keep the entire original raw run reproducible, including the foreground
# problems. The replacement views are saved cameras in the Blender master.
RETAKES={
    'WenzhengCorner':('PorchReturn','文正楼 · 从南廊回望天枢楼',
                      '砖柱列与外墙之间留有通道。观察两楼之间的草坪与对面檐口。'),
    'WenzhengNorth':('PorchAbove','文正楼 · 北翼上空',
                     '从元和楼与文正楼之间看屋顶、连廊和天枢楼。下到檐口高度的视角见文正楼的北面补拍。'),
}


def groups(raw=False):
    require(not SETS.keys()&ENTRY.keys(),'duplicate batch')
    out={}
    for k,b in {**SETS,**ENTRY}.items():
        content=tuple((RETAKES[key] if not raw and key in RETAKES else
                       (key,title,NOTES.get(key,note))) for key,title,note in b.frames)
        out[k]=replace(b,frames=content,samples=25 if k in FLIGHT or b.width*b.height<400000 else 16,
                       light='daylight',exposure=1.)
    return out


def batches(data):
    require('horizon' in data['meta'],'need the complete N8 model')
    gates=data['meta']['photo_gates']
    table=defaultdict(list)
    names=set()
    for batch in groups(raw=True).values():
        for name in batch.names():
            view=data['cameras'][name]
            require(name not in names and not view.get('ortho'),name)
            names.add(name)
            if name in gates:require([batch.width,batch.height]==gates[name],('gate',name))
            table[(batch.width,batch.height,batch.samples)].append(name)
    require(len(names)==75,'daylight camera count')
    final=[name for b in groups().values() for name in b.names()]
    require(len(final)==len(set(final))==75 and set(final)<=data['cameras'].keys()
            and set(final)==names-RETAKES.keys()|{v[0] for v in RETAKES.values()},
            'published camera list')
    return table


def gate(dims):
    return 'gate-'+'x'.join(map(str,dims))


def shoot(root,tool,out,jobs,only):
    scene=root/'site/campus.json'
    model=root/'site/mesh.bin'
    data=read(scene)
    runs=batches(data)
    source=read(root/'film/source.json')
    require(source['mesh']==digest(model) and source['scene']==digest(scene)
            and source['renderer']==digest(tool),'film and stills must share model and renderer')
    if only:
        require(set(only)<={gate(d) for d in runs} and len(set(only))==len(only),'camera batches')
        out.mkdir(exist_ok=True)
    else:out.mkdir()
    for dims,names in runs.items():
        w,h,samples=dims
        key=gate(dims)
        if only and key not in only:continue
        folder=out/key
        print(key,*names,flush=True)
        frame.run(SimpleNamespace(tool=tool,model=root/'site',out=folder,cameras=names,
                  width=w,height=h,samples=samples,threads=jobs,sun=1.,ambient=1.,exposure=1.,
                  motion=False,movie=False,preview_jpeg=False))
        require(digest(tool)==source['renderer'] and digest(scene)==source['scene'],'source changed')
        receipt=dict(renderer=source['renderer'],model=source['mesh'],scene=source['scene'],
                     camera=digest(folder/'camera.txt'),layout=digest(folder/'layout.txt'),
                     run=digest(folder/'run.json'),frame=digest(BASE/'film/frame.py'))
        with (folder/'source.json').open('x') as f:json.dump(receipt,f,indent=1)
    require(digest(model)==source['mesh'],'mesh changed')


def inspect(root,folder,data,meta):
    """Cross-check the submitted camera matrices, output names and raw hashes."""
    src=read(root/'film/source.json')
    shots={}
    for dims,names in batches(data).items():
        w,h,spp=dims
        key=gate(dims)
        d=folder/key
        ref=read(d/'source.json')
        require(ref==dict(renderer=src['renderer'],model=meta['model'],scene=meta['scene'],
                          camera=digest(d/'camera.txt'),layout=digest(d/'layout.txt'),
                          run=digest(d/'run.json'),frame=digest(BASE/'film/frame.py')),key)
        run=read(d/'run.json')
        require((run['width'],run['height'],run['spp'])==dims and run['frames']==names and
                run['source_sha256']==meta['scene'] and not run['motion'] and
                [run[k] for k in ('sun','ambient','exposure')]==[1.]*3 and
                run['stills']=='png' and set(names)==run['rgb24_sha256'].keys(),key)
        lines=(d/'camera.txt').read_text().splitlines()
        for name,line in zip(names,lines,strict=True):
            camera=data['cameras'][name]
            expected=[*camera['eye'],*camera['target'],camera['lens'],camera.get('ortho',0)]
            if camera.get('roll') or 'offset' in camera:
                expected.extend(camera.get('offset',(0.,0.)))
            if camera.get('roll'):expected.append(camera['roll'])
            require([float(x) for x in line.split()]==expected,(name,'lens shift or pose'))
            path=d/(name+'.png')
            require(path.is_file() and not path.is_symlink() and path.stat().st_size>10000,name)
            with Image.open(path) as im:
                require(im.size==(w,h) and im.mode=='RGB' and im.format=='PNG',name)
                rgb=hashlib.sha256(im.tobytes()).hexdigest()
                require(rgb==run['rgb24_sha256'][name],('decoded frame',name))
                light=ImageStat.Stat(im.convert('L'))
                require(7<light.mean[0]<246 and light.stddev[0]>9,('lighting',name))
            shots[name]=dict(pose=camera,capture=dict(width=w,height=h,samples=spp,gate=key,
                             rgb24_sha256=rgb,source=digest(d/'source.json')),
                             luminance=round(light.mean[0],2),stddev=round(light.stddev[0],2),
                             png_sha256=digest(path))
    return shots


def corrected(root,shots,data):
    sys.path.insert(0,str(HERE.parent/'porch'))
    from back_views import audit
    folder=root/'sections/back'
    results=audit(root,folder)
    doc=read(folder/'run.json')
    raw={}
    for old,(key,_,_) in RETAKES.items():
        original=shots.pop(old)
        raw[old]=dict(replacement=key,**original)
        require(key not in shots and doc['cameras'][key]==data['cameras'][key],key)
        v=original['capture']
        require((v['width'],v['height'],v['samples'])==
                (doc['width'],doc['height'],doc['spp']),'changed render parameters')
        with Image.open(results[key]) as image:
            light=ImageStat.Stat(image.convert('L'))
            require(7<light.mean[0]<246 and light.stddev[0]>9,('lighting',key))
        capture=dict(width=v['width'],height=v['height'],samples=v['samples'],gate='back',
                     rgb24_sha256=doc['rgb24_sha256'][key],source=digest(folder/'run.json'))
        shots[key]=dict(pose=data['cameras'][key],capture=capture,
                        luminance=round(light.mean[0],2),stddev=round(light.stddev[0],2),
                        png_sha256=digest(results[key]))
    return raw


def assemble(root,folder,out):
    data,meta=verify_source(root)
    shots=inspect(root,folder,data,meta)
    meta['retakes']=corrected(root,shots,data)
    out.mkdir()
    (out/'thumb').mkdir()
    frames=[]
    for name,group in groups().items():
        for camera,title,note in group.frames:
            spec=shots.pop(camera)
            g=spec['capture']['gate']
            path=(root/'sections/back' if g=='back' else folder/g)/(camera+'.png')
            require(digest(path)==spec['png_sha256'],camera)
            with Image.open(path) as image:im=image.copy()
            file=camera+'.jpg'
            thumb='thumb/'+file
            record=dict(camera=camera,title=title,category=group.subject,batch=name,
                        lighting='daylight',note=note,file=file,thumb=thumb,**spec)
            record['sha256']=save(im,out/file,96)
            im.thumbnail((384,256),Image.Resampling.LANCZOS)
            record['thumb_sha256']=save(im,out/thumb,88)
            frames.append(record)
    require(not shots and len(frames)==75,'daylight coverage')
    meta.update(items=frames,engine=ENGINE,preview=False,
                renderer=read(root/'film/source.json')['renderer'],
                render_source=digest(BASE/'film/preview.cpp'),frame_source=digest(BASE/'film/frame.py'))
    dst=out/'index.json'
    with dst.open('x') as f:json.dump(meta,f,ensure_ascii=False,indent=1,allow_nan=False)
    print('frames',len(frames),'gallery SHA-256',digest(dst))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('folder',type=Path)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--shoot',type=Path,metavar='RENDERER')
    group.add_argument('--assemble',type=Path,metavar='OUT')
    parser.add_argument('--only',nargs='+')
    parser.add_argument('-j',type=int,choices=[1,2,3,4],default=1)
    opt=parser.parse_args()
    if opt.shoot:shoot(opt.root,opt.shoot,opt.folder,opt.j,opt.only)
    else:
        if opt.only:parser.error('assembly needs the full set')
        assemble(opt.root,opt.folder,opt.assemble)

"""Presentation of the two entrance buildings and their camera views."""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
from cuts import sha,check

# Left and right views for each floor. Each view is from the intact assembly.
VIEWS={
    'T01':(('TianshuRead','南翼阅览空间'),('GardenHole','西侧树池上空')),
    'T02':(('GardenBridge','向北过连桥'),('GardenDoor','南阅览室的桥口')),
    'T03':(('TianshuHall','三层折窗高厅'),('TianshuStair','回旋梯下仰视')),
    'W01':(('WenzhengHall','首层内廊'),('PorchDoor','广场边的柱廊')),
    'W02':(('PorchOffice','二层梯厅'),('WenzhengGap','北面两层窗带')),
}
HERO=('RidgeAbove','SouthAir','MealSky','Passage786','Wenzheng')
# Retain the first framing with Yuanhe visible. The plate uses the second
# composition, verified separately with the same assembly and viewpoint target.
GALLERY=HERO+tuple('WenzhengNorth' if name=='WenzhengGap' else name
                   for pair in VIEWS.values() for name,_ in pair)
PIN={
    'T01':[(1,-17.79,-22.6,'阅览空间'),(2,-12.57,31.86,'北回旋梯'),(3,-12.57,-31.86,'南回旋梯')],
    'T02':[(1,-27.42,.1,'西侧连桥'),(2,-27.42,16.5,'北翼入口'),(3,-27.42,-16.5,'南翼入口')],
    'T03':[(1,-13.16,0.,'折窗高厅'),(2,-12.57,31.86,'北侧梯井'),(3,-12.57,-31.86,'南侧梯井')],
    'W01':[(1,-17.36,3.24,'西梯'),(2,13.34,3.24,'东梯'),(3,.01,-2.55,'内廊')],
    'W02':[(1,-17.36,3.24,'西梯'),(2,13.34,3.24,'东梯'),(3,.01,-2.55,'内廊')],
}
NOTE={
    'T01':('南北两翼在首层由中间的通廊分开。','西侧雨篷的树池开口在切面上方，见右下图。'),
    'T02':('从南侧阅览室出发，沿西侧连桥步行至北阅览室。','桥下是东西向通道。G2 纵剖可同时查看两层。'),
    'T03':('高厅跨过下方通道，南北两端连接回旋梯。','折窗和百叶的分格参考斜视摄影，室内用具按尺度估设。'),
    'W01':('沿内廊向东西两端步行，可以分别进入两座楼梯间。','南侧开敞柱廊的铺地接入广场，详见 H1、H2。'),
    'W02':('沿 H4 横切两个梯井，可见两个高度的梯段。','内廊的设置与踏步数量采用通行模型的推定值。'),
}


def photos(root,book):
    """Require exact sources, camera values, pixel buffers and a north-up ortho."""
    home=root/'sections/images'
    data=json.loads((root/'site/campus.json').read_text())
    doc=json.loads((home/'run.json').read_text())
    ortho=json.loads((root/'ortho/run.json').read_text())
    check(doc['source_sha256']==ortho['source_sha256']==book['scene']==sha(root/'site/campus.json')
          and book['mesh']==sha(root/'site/mesh.bin'),'section image assembly')
    check(tuple(doc['frames'])==GALLERY and doc['stills']=='png' and not doc['motion'] and
          doc['width']>=1280 and doc['width']*9==doc['height']*16 and doc['spp']>=9,
          'section references')
    check(ortho['frames']==['Both'] and ortho['stills']=='jpg' and ortho['width']==4580 and
          ortho['height']==2576 and ortho['spp']>=9 and not ortho['motion'],'plan')
    results={}
    for folder,log in [(home,doc),(root/'ortho',ortho)]:
        cameras=(folder/'camera.txt').read_text().splitlines()
        for key,line in zip(log['frames'],cameras,strict=True):
            view=data['cameras'][key]
            params=[*view['eye'],*view['target'],view['lens'],view.get('ortho',0)]
            params.extend(view.get('offset',(0.,0.) if view.get('roll') else ()))
            if view.get('roll'):params.append(view['roll'])
            check(params==list(map(float,line.split())),('lens or position',key))
            image=folder/(key+'.'+log['stills'])
            with Image.open(image) as im:
                check(im.size==(log['width'],log['height']) and im.mode=='RGB',key)
                if log['stills']=='png':
                    check(hashlib.sha256(im.tobytes()).hexdigest()==log['rgb24_sha256'][key],key)
                else:im.verify()
            results[key]=image
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'porch'))
    from back_views import audit
    extra=audit(root,root/'sections/back')
    results['WenzhengGap']=extra['WenzhengGap']
    return results


def tint(book,spec,drawing):
    # The CAD files retain part-based layers. On paper identify tread,
    # handrail and bridge meshes by both original part AND material.
    if spec['code'][0] not in 'TWGH':return drawing
    uv,idx,category=drawing
    category=category.copy()
    labels=np.array([m[0] for m in book['materials']])
    rules={'tianshu_return':['alabaster','teak'],
           'wenzheng_study':['step'],
           'gate_garden':['walk']}
    for j in np.unique(idx[:,0]):
        key=book['parts'][str(j)]['key']
        if key not in rules:continue
        mask=(idx[:,0]==j)&np.isin(labels[idx[:,4]],rules[key])
        if key=='gate_garden':
            if spec['axis']=='z':continue
            mask&=np.all((uv[:,:,1]>5.)&(uv[:,:,1]<5.3),axis=1)
        category[mask]='access'
    return uv,idx,category

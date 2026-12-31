"""Optional same-level and stair journeys for the installed east entrance."""
from math import dist
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
sys.path.append(str(Path(__file__).resolve().parent.parent/'campus'))
from geometry import wing
import forum
import gateway


def inventory(data):
    porch=data['meta'].get('porch',{})
    if not porch.get('garden',{}).get('connection'):
        return {}
    return dict(tianshu=(.031,porch['garden']['connection']['level_m'],10.89),
                wenzheng=tuple(porch['levels_m'][:-1]))


def itineraries(data):
    floors=inventory(data)
    if not floors:return []
    def save(key,chain,stop=False,*args):
        return dict(key=key,path=chain,stop=stop)
    source=forum.cases(save,data['meta']['porch'])+gateway.cases(save)
    refs={p['key']:p['path'] for p in source if not p['stop']}
    items=[]

    def add(key,asset,title,note,labels,*names):
        stairs=len(labels)>1
        path=[]
        for k in names:
            chain=refs[k]
            if k=='wenzheng_stair_0':
                # Walk round the reader on the lower floor. The contact
                # accelerator alone cannot see every posed figure.
                z0=chain[0][2]
                chain=[chain[0],(-5.38,121.46,z0),(-6.42,122.4,z0),
                       (-7.94,122.4,z0),(-8.98,121.46,z0),*chain[1:]]
            if path and dist(path[-1],chain[0])>.006:
                raise ValueError((k,'endpoint',path[-1],chain[0]))
            for p in chain:
                if path and dist(path[-1][:2],p[:2])<1.e-7:
                    if abs(path[-1][2]-p[2])>.006:
                        raise ValueError((k,'floor change'))
                    continue
                path.append(p)
        if key=='folds':
            path[0]=(*path[0][:2],.018)
            path[-1]=(*path[-1][:2],.018)
        if key=='return':
            # The 14-riser runs otherwise divide into exactly 35 strides,
            # landing every fifth sample on a sharp nosing. Move the
            # collinear guide marks 26 mm towards the lower landing, so
            # each step has a determinate support in both ray engines.
            def towards_start(x):
                return -.026 if x<min(forum.CORES,key=lambda u:abs(x-u)) else .026
            path=[(x,y+towards_start(x),z)
                  if y in (125.,129.65) else (x,y,z) for x,y,z in path]
        raw=[wing(*p[:2]) for p in path]
        z=[p[2] for p in path]
        if not stairs and max(z)-min(z)>.092:
            raise ValueError((key,'height'))
        levels=floors[asset]
        nearest=[min(range(1,len(levels)+1),key=lambda i:abs(t-levels[i-1])) for t in z]
        ordered=[v for i,v in enumerate(nearest) if i==0 or v!=nearest[i-1]]
        if ordered!=labels:
            raise ValueError((key,ordered,labels))
        name='天枢楼' if asset=='tianshu' else '文正楼'
        items.append(dict(key=key,title=name+' · '+title,description=note,building=asset,
                          stairs=stairs,levels=labels,profile=z,route=raw,dots=raw,events=[],
                          start=z[0],end=z[-1],metres=sum(dist(a,b) for a,b in zip(raw,raw[1:]))))

    add('bridge','tianshu','阅览连桥',
        '从二层南阅览室出发，穿过玻璃连廊，走进北阅览室。',[2],
        'garden_upper')
    add('highhall','tianshu','折窗下的阅览厅',
        '从三层南端向北，沿东西两面折窗之间的高厅直行。',[3],'tianshu_hall')
    add('canopy','tianshu','西侧树池',
        '从沿山路向东，经花坛、树池和连桥下方进入穿堂。',[1],'garden_lane_0')
    add('upper','wenzheng','二层长廊',
        '从二层西侧出发，沿通窗向东走到走廊尽头。',[2],'porch_upper')
    add('spiral','tianshu','双梯与连桥',
        '由首层穿堂上南回旋梯，穿过二层连桥，从北回旋梯下楼。',[1,2,1],
        'garden_circuit')
    add('folds','tianshu','折窗与回旋梯',
        '从首层南侧连上两层，横穿三层高厅，再经北侧两段回旋梯返回。',[1,2,3,2,1],
        'tianshu_south','tianshu_north_back')
    add('return','wenzheng','两端楼梯',
        '从一层内廊上楼，走过二层，经另一座楼梯返回出发处。',[1,2,1],
        'wenzheng_stair_0','wenzheng_stair_1_back')
    return items

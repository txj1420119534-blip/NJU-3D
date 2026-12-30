"""Cut schedule. Coordinates refer to each detached building in metres.

A horizontal plane cuts the entire assembly at a single height. The measured
levels in different shafts do not define a single continuous basement slab.
"""
from math import atan,sin,cos
import numpy as np

BUILDINGS=('nanyong','library','canteen_17')
HEIGHT=1.21
HORIZONTAL=('N','L','C')
# For a longitudinal section, positive u is towards building south.
# For a transverse section, positive u is towards building east.
VERTICAL={
    'nanyong':[
        ('A1','x',1.357,'中央山脊与地下报告厅','穿过屋面花园、坡顶教室与南端踏步。'),
        ('A2','x',9.144,'采光缝与悬梯','折梯在竖向平面两侧弯转，线条断开处可对照首层平面。'),
        ('A3','x',-40.123,'西侧三院','从北向南依次切过西北院、西中院、西南院。'),
        ('A4','x',28.107,'东侧教学翼','从北向南横过条形教室、东北院和东南院。'),
        ('B1','y',-40.94,'北桥','沿四层北桥横穿屋面花园。'),
        ('B2','y',-112.10,'南桥','与北桥在同一层，桥下坡面已经下降。'),
        ('B3','y',-67.127,'西中院与中央光廊','横过竹院和采光带，西侧教学翼与东翼相望。'),
        ('B4','y',-85.132,'下沉庭院与东中院','横切中庭、采光缝与下沉空间，向东至过街廊。'),
        ('B5','y',-122.492,'报告厅电梯','横穿报告厅梯井和车库坡道。沿 D1 纵向查看座席高度。'),
        ('B6','y',-46.121,'西廊电梯','由西廊穿过坡顶教室至东北院。'),
        ('D1','x',-10.079,'报告厅前后排','经过电梯与座席区域，注意车库和下沉层的相对高度。'),
        ('D2','x',12.451,'下沉庭院电梯','从下沉庭院梯井、悬梯边缘至南端架空层。'),
    ],
    'library':[
        ('E1','x',-20.773,'南北两座电梯','两个梯厅共用八个标高，北厅在图左，南厅在图右。'),
        ('E2','y',-7.612,'图书馆南厅','对照首层、户外平台、阅览层及屋面。'),
    ],
    'canteen_17':[
        ('F1','x',5.86,'沿河两厅','斜切北厅和南厅，观察首层通道上方的共用二层平台。'),
        ('F2','y',45.839,'北厅电梯','从西向东过电梯、餐厅和室外楼梯。'),
    ]
}

# Each tuple is (plane normal, horizontal direction, vertical direction).
DIRECTIONS={'x':(0,-2,3),'y':(1,1,3),'z':(2,1,2)}


def planes(key,meta):
    lifts={s['key']:s for s in meta['lifts']}
    index=BUILDINGS.index(key)
    if key=='nanyong':
        b2,b1,_=lifts['report']['levels']
        basement=[('B2',b2,'报告厅前区'),('G',meta['garage']['level'],'车库'),
                  ('W',lifts['well']['levels'][0],'下沉庭院'),('B1',b1,'报告厅后区')]
        floors=meta['nanyong_floor_m'][:-1]
    else:
        basement=[]
        floors=lifts['library' if key=='library' else 'seventeen']['levels']
    for i,(label,z,title) in enumerate(basement+[(str(i)+'F',f,str(i)+' 层') for i,f in enumerate(floors,1)]):
        yield dict(code=HORIZONTAL[index]+f'{i+1:02}',asset=key,axis='z',
                   value=z+HEIGHT,base=z,label=label,title=title)
    for code,axis,value,title,note in VERTICAL[key]:
        row=dict(code=code,asset=key,axis=axis,value=value,title=title,note=note)
        if code=='F1':
            # The two trapezoids are staggered. A constant building X can
            # hit one or the other, but never both. One continuous plane.
            row.update(yaw=atan(.60))
        yield row


def to_world(p,anchor):
    x,y,z,a=anchor
    return np.asarray(p) @ np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])+[x,y,z]


def to_local(q,anchor):
    x,y,z,a=anchor
    return to_world(np.asarray(q)-[x,y,z],(0.,0.,0.,-a))


def aligned(p,spec):
    """Building XYZ to the optionally rotated cutting frame."""
    if 'yaw' not in spec:return p
    return to_world(p,[0.,0.,0.,-spec['yaw']])


def building(uv,spec):
    p=unproject(uv,spec['axis'],spec['value'])
    if 'yaw' not in spec:return p
    return to_world(p,[0.,0.,0.,spec['yaw']])


def project(p,axis):
    _,u,v=DIRECTIONS[axis]
    return p[...,[abs(u)-1,abs(v)-1]]*np.sign([u,v])


def unproject(p,axis,value):
    i,u,v=DIRECTIONS[axis]
    out=np.empty((*p.shape[:-1],3))
    out[...,i]=value
    out[...,abs(u)-1]=np.sign(u)*p[...,0]
    out[...,abs(v)-1]=np.sign(v)*p[...,1]
    return out

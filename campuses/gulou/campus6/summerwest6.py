"""A reversible tree west of the W47 camera's field of view.

Only the area of broken shade is visible in the photograph. The tree is an
artistic solution, with no claim about the real position, species or size.
"""
import math
import numpy as np
from summerforms6 import Mesh,unit
from summerneedles6 import UP,basis


def shade_tree(data,grade):
    x,y=-12.58,-58.70
    root=np.array([x,y,grade.point(x,y)-.083])
    rng=np.random.default_rng(65010)
    bark='594733/17'
    g=Mesh(data,'summer_western_boughs')
    sprays=[i for i,(name,*_) in enumerate(data.meshes) if name.startswith('shrub_tips_')]
    if len(sprays)!=4:raise ValueError('Foliage prototypes missing')
    n=0
    def bole(u):
        return root+np.array([.092*math.sin(u*1.9)+u*.061,-.091*math.sin(.85*u),u])
    t=np.linspace(0,7.95,37)
    g.tube([bole(k) for k in t],.034+.186*(1.-t/8)**.73,bark,11)
    # Two long southern branches and a thinner intervening bough divide the
    # sunlight across the paving. Keep the trunk out of the travelled space.
    targets=[(-12.21,-62.36,2.288),(-11.48,-60.64,2.21),(-13.94,-61.91,3.080),
             (-12.02,-58.82,1.937),(-11.61,-57.59,2.34),(-13.28,-59.52,2.681),
             (-13.18,-56.70,2.119),(-11.12,-56.11,2.618),(-11.07,-58.15,3.54),
             (-11.51,-60.29,3.43),(-12.93,-57.64,4.096),(-13.24,-55.21,2.808)]
    for k in range(19):
        a=k*2.39996323
        r=rng.uniform(1.667,3.754)*(1.-.029*k)
        targets.append((x+math.cos(a)*r,y+math.sin(a)*r,rng.uniform(3.75,5.26)+k*.107))
    for j,target in enumerate(targets):
        end=np.array(target)
        start=bole(end[2]-root[2]-rng.uniform(1.01,2.422))
        d=unit(end-start)
        side=unit(np.cross(d,UP))
        drift=rng.uniform(-.313,.316)*side
        def line(t):
            return start*(1.-t)+end*t+(drift-UP*.27)*math.sin(t*math.pi)
        a=np.linspace(0.,1.,12)
        g.tube([line(k) for k in a],.011+rng.uniform(.045,.081)*(1.-a),bark,8)
        for l in range(3 if j<12 else 2):
            u=.58+l*.132
            v=line(u)
            w=(line(min(u+.22,1.))+side*(.57*(-1)**l)+UP*rng.uniform(-.279,.27))
            g.tube([v,(v+w)*.5-UP*.08,w],[.019,.013,.004],bark,6)
            # Curved branch and individual leaves have independent scales.
            # Foliage shells are open, avoiding an opaque occluder.
            rot=basis(w-v,rng.uniform(0,math.tau))
            dims=rng.uniform([.565,.469,.916],[.962,.806,1.304])
            center=w-.176*unit(w-v)
            data.place('west_crown_%03d'%n,int(rng.choice(sprays)),rot*dims[None,:],center)
            n+=1
    g.finish()
    return dict(root=root.tolist(),shoots=n,scope='Hypothetical off-axis summer shade, W47 only')

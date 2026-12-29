"""Reproducible inspection points. Native ground height plus eye or step datum."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from avenues import frame,BOULEVARD,load,Ground
from sight import transform,angle,viewpoints
from math import pi
import numpy as np


def cameras(base,folder):
    G=Ground(load(base/'metric.json'))
    marks=load(folder/'public.json')
    buildings=load(base/'district.json')['buildings']
    data={}
    def add(key,start,target,lens=29,offset=1.645):
        coords=np.asarray([start[:2],target[:2]])
        z=G.sample(coords)
        data[key]=angle([*coords[0],z[0]+offset],[*coords[1],z[1]+target[2]],lens)
    X,_=frame(BOULEVARD)
    for k,x,y,u,v,z,l in (
        ('crossing',-.9,-17.,.269,2.044,3.562,24),
        ('arch',-.822,-3.547,-.643,52.,5.,23),
        ('canopy',.591,16.08,-1.227,119.7,7.188,25),
        ('fork',1.117,29.36,7.156,36.,3.55,22),
        ('library',-3.,59.611,29.163,63.924,4.221,26),
        ('median',-.741,62.423,-.628,173.,7.847,29),
        ('lawn',9.842,96.835,9.465,132.,2.954,26),
        ('side',-11.515,54.,-11.441,103.,2.337,30),
        ('south',-1.027,58.545,0,0,4.,42),
        ('turn',-1.431,108.951,-.881,213.,9.716,31),
        ('lecture',-.327,155.,-.768,224.4,6.878,33),
        ('begin',-.6,188.6,-.38,218.,5.43,21)):
        add(k,X([x,y]),[*X([u,v]),z],l)
    for k,eye,target,l,offset in (
        ('memorial',(0,-18.148),(0,0,3.421),36,1.63),
        ('memorial',(-2.111,-10.024),(0,-.453,3.669),29,1.63),
        ('memorial',(3.439,-14.248),(1.517,-36.333,3.753),22,1.63),
        ('memorial',(6.531,-10.866),(-.312,-7.787,1.126),26,1.63),
        ('lineage',(-1.412,-8.644),(.041,0,1.61),31,1.64),
        ('lineage',(2.615,7.331),(0,0,1.514),29,1.64),
        ('lineage',(-3.673,-12.718),(-.043,-.311,1.451),34,1.64),
        ('ding',(.345,-12.992),(.034,-.312,2.361),32,1.635),
        ('ding',(5.267,-9.434),(.171,-.16,1.844),30,1.635),
        ('ding',(-7.331,4.048),(.375,.051,1.973),25,1.636),
        ('ding',(9.754,-11.487),(0,0,.834),28,7.685),
        ('memorial',(-9.76,-30.635),(0,0,1.64),25,14.978)):
        apply=transform(marks[k]['pose'])
        a=apply([*eye,0])
        z=G.sample([a[:2]])[0]
        data[k+str(len(data)+1)]=angle([*a[:2],z+offset],apply(target),l)
    lecture=next(b for b in buildings if b['family']=='lecture')
    loc=transform(lecture['pose'])
    for label,start,stop,l in (
        ('through',(0.,-23.433,-.113),(0,-3.114,2.567),30),
        ('well',(0.,13.,4.111),(0,35.667,4.312),21),
        ('landing',(-.171,32.,4.143),(1.551,55.161,4.628),29),
        ('stairs',(5.854,38.999,2.551),(.171,29.828,5.38),24)):
        data[label]=angle(loc(start),loc(stop),l)
    register=viewpoints(base)
    for label in ('street','avenue','museum1','cross','steps','porch','zheng','zhengArc',
                  'physics','dome','lane','room8','swimGate','eightLeft','plaza','turn'):
        data['frame-'+label]=register[label]
    # Alternate unobstructed observers. Retain the original registrations,
    # including two peering directly into tree crowns, for regression tests.
    loc=transform(marks['ding']['pose'])
    for i,(x,y,z) in enumerate([(4.,-8.5,6.),(-4.5,-7.,5.6),(6.,-6.,7.5)]):
        data['tripod%d'%i]=angle(loc((x,y,z)),loc((0,0,1.63)),22+i*2)
    loc=transform(next(b for b in buildings if b['family']=='physics')['pose'])
    for i,(x,y) in enumerate([(61.,9.),(59.,0.),(60.,-7.),(57.,-14.),(49.,20.),(49.,10.)]):
        add('physics%d'%i,loc((x,y,0)),(*loc((28.59,3.,0))[:2],8.156),27 if i<4 else 21)
    for i,(x,y) in enumerate([(11.,-85.),(-23.,-68.),(-6.3,-42.2)]):
        add('quad%d'%i,(x,y),(0,-8.,12.515),33 if not i else 26 if i==1 else 19)
    return data


if __name__=='__main__':
    base,folder,dest=map(Path,sys.argv[1:4])
    shots=cameras(base,folder)
    use=sys.argv[4:] or shots
    with dest.open('x') as txt,dest.with_suffix('.index').open('x') as key:
        for k in use:
            print(*(f'{v:.7f}' for v in shots[k]),file=txt)
            print(k,file=key)

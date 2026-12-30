"""Off-frame film lights for the museum and the auditorium.

Fixtures are part of the photographic interpretation only. Positions and
aims in campus metres. Reuse the indexed openings of the original stage.
"""
from pathlib import Path
import argparse,sys,math,shutil
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from develop6 import digest,store
from edit6 import rd
from geometry6 import Stage

# position, aim point, RGB, range and outer half-cone (degrees)
PLOTS={
    'museum':[
       ((62.5,-242.3,14.2),(39.8,-253.7,6.4),(211.,139.,76.),39.,40.),
       ((26.6,-255.6,23.9),(30.,-253.6,4.6),(59.,89.,149.),38.,54.),
       ((41.2,-230.7,5.5),(39.4,-245.6,-.6),(49.,32.,16.),23.,42.)],
    'hall':[
       ((-7.3,-89.5,10.6),(-20.4,-104.2,6.2),(115.,53.,22.),32.,33.),
       ((-14.8,-115.5,17.9),(-21.,-105.,4.),(47.,66.,111.),28.,38.),
       ((-13.54,-105.4,.23),(-18.5,-102.5,-1.5),(4.1,2.38,1.18),10.5,47.)]
}


def prepare(o):
    root=o.look
    src=root/'source.json'
    record=rd(src)
    lamps=root/'lamps.txt'
    panes=root/'panes.bin'
    if (record['source']!=digest(o.stage/'survey.geo') or
            record['materials']!=digest(o.stage/'survey.parts.json') or
            record['fixtures']!=digest(lamps) or record['panes']!=digest(panes)
            or 'bounce' in record or not 0.<o.power<6):
        raise ValueError('Need the unmodified blue hour plot and the same campus')
    geometry=Stage(o.stage)
    lights=lamps.read_text(encoding='ascii').splitlines()
    if len(lights)!=record['lights']:raise ValueError('Lamp count')
    count=len(lights)
    info=[]
    for key,plan in PLOTS.items():
        if key=='museum' and o.feather:
            plan=[((61.2,-238.3,18.2),(44.2,-254.2,5.3),(226.,159.,97.),43.,62.),
                  ((26.6,-255.6,23.9),(30.,-253.6,4.6),(51.,73.,109.),38.,54.),
                  ((41.2,-230.7,5.5),(39.4,-245.6,-.6),(49.,32.,16.),23.,42.),
                  ((44.1,-221.6,5.7),(35.3,-246.7,-.4),(74.,37.,16.),29.,31.)]
            if o.flag:
                # Keep spill off the background building and the lawn.
                plan[0]=((60.7,-240.6,14.1),(42.2,-255.3,6.7),(143.,98.,59.),31.5,55.)
                plan[3]=((44.1,-221.6,5.7),(35.3,-246.7,-.4),(42.,23.,9.),29.,24.)
        points=[]
        for k,(name,_,m) in enumerate(geometry.objects):
            if name!='gulou_bld_'+key+'_02':continue
            xf=geometry.instances[k]
            points.append(geometry.geo[m][0]@xf[:,:3].T+xf[:,3])
        a=np.concatenate(points)
        lower,upper=a.min(0),a.max(0)
        for p,aim,rgb,radius,degrees in plan:
            delta=np.array(aim)-p
            distance=np.linalg.norm(delta)
            if (np.any(lower>aim) or np.any(upper<aim) or distance>=radius or radius>45
                    or not 0<degrees<90):
                raise ValueError(('Check target and throw',key,aim,distance))
            axis=delta/distance
            row=[*p,*(np.array(rgb)*o.power),radius,*axis,math.cos(math.radians(degrees))]
            lights.append(' '.join(f'{x:.7f}' for x in row))
            info.append(dict(subject=key,position=p,aim=aim,distance=float(distance),
                             half_cone=degrees,source_line=len(lights)))
    o.out.mkdir(parents=True)
    with (o.out/'lamps.txt').open('x',encoding='ascii') as fd:fd.write('\n'.join(lights)+'\n')
    with panes.open('rb') as f,(o.out/'panes.bin').open('xb') as g:shutil.copyfileobj(f,g)
    if digest(o.out/'panes.bin')!=record['panes']:raise ValueError('Windows')
    record.update(lights=len(lights),fixtures=digest(o.out/'lamps.txt'),base=digest(src),
        bounce=dict(power=o.power,feather=o.feather,flag=o.flag,first=count+1,lights=info,
                    assumption='Photographic lights only'))
    store(o.out/'source.json',record)
    print('Stage lights',record['lights'],record['fixtures'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('stage','look','out'):p.add_argument(k,type=Path)
    p.add_argument('--power',type=float,default=1.)
    p.add_argument('--feather',action='store_true')
    p.add_argument('--flag',action='store_true')
    args=p.parse_args()
    if args.flag and not args.feather:p.error('--flag requires --feather')
    prepare(args)

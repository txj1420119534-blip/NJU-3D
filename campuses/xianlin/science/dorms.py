"""Estimate the replacement dormitory parcel without tracing any unlicensed map."""
import math
import numpy as np
from shapely.geometry import Polygon, shape
from shapely.affinity import rotate, translate
import prepare

SOURCES = {
    'guide': 'https://zcc.nju.edu.cn/dzdt/xlxqdt/index.html',
    'url': 'https://zcc.nju.edu.cn/DFS//file/2025/10/31/20251031135649554qnxxha.jpg',
    'sha256': '66f47299adb684bf752c92148c92259a776db245fc6c38380a5b98008fdd8871',
    'pixels': [3312,3253],
    'levels': 'https://jjc.nju.edu.cn/fd/4a/c18142a851274/page.htm'
}
# Diagram centres only. Coordinates in the original image from the top left.
TIES = [('w187956613',2356,1916),('r19169870',2437,2038),('r19169869',2584,2030),
        ('w188132828',2709,2034),('w99814411',2280,2098),('w99814429',2276,2044),
        ('w188130723',2667,2140),('r2534286',2519,2167)]
OLD = ['w552943475','r2534287']
TRIAL = [(157.,260.),(231.,264.5),(305.,269.)]


def locate(records):
    geoms = {k:shape(v['geometry']) for k,v in records.items()}
    xy = np.array([complex(*geoms[k].centroid.coords[0]) for k,*_ in TIES])
    uv = np.array([complex(u,-v) for k,u,v in TIES])
    def fit(keep):
        a,b = np.linalg.lstsq(np.column_stack((uv[keep],np.ones(len(keep)))),xy[keep],rcond=None)[0]
        return lambda u:a*u+b
    image = fit(np.arange(len(uv)))
    loo = [abs(fit(np.delete(np.arange(len(uv)),i))(u)-xy[i]) for i,u in enumerate(uv)]
    errors = np.abs(image(uv)-xy)
    controls = dict(sources=SOURCES, ties=TIES, fit_m=errors.round(2).tolist(),
                    leave_one_out_m=np.round(loo,2).tolist(),
                    rms_m=round(float(np.sqrt(np.mean(errors**2))),2),
                    holdout_rms_m=round(float(np.sqrt(np.mean(np.square(loo)))),2))
    # Estimate a common footprint budget from 71,408 sq m gross incl. B1, 3 towers
    # and 19 above-ground floors. Reserve area for cores, plant and ancillary rooms.
    shell = Polygon([(-15.5,-20),(15.5,-20),(15.5,20),(5,20),(5,12),
                     (-5,12),(-5,20),(-15.5,20)])
    rows, pads, estimates = [],[],[]
    for i,(uv,xy) in enumerate(zip([(2492,1919),(2612,1912),(2728,1909)],TRIAL,strict=True),28):
        approx = image(complex(uv[0],-uv[1]))
        x,y = xy
        poly = translate(rotate(shell,3.6,(0.,0.)),x,y)
        if not geoms['w89910837'].covers(poly):
            raise ValueError('Check campus boundary')
        conflicts = [k for k,geom in geoms.items() if records[k]['kind']=='building' and geom.intersects(poly)]
        if not set(conflicts)<=set(OLD):
            raise ValueError(conflicts)
        estimates.append(dict(block=i,pixel=uv,fit_xy=[round(approx.real,2),round(approx.imag,2)],
            trial_xy=xy,adjustment_m=round(abs(approx-complex(*xy)),2), overlaps=conflicts,
            road_axis_m=round(poly.distance(geoms['w608727906']),2),
            boundary_m=round(poly.distance(geoms['w89910837'].boundary),2)))
        rows.append(prepare.plate(dict(id=f'study{i}',geometry=poly,tags={})))
        pads.append(list(poly.exterior.coords)[:-1])
    info = dict(key='dorm28',name='学生公寓28至30幢（估计）',collection='xl_science_dorm28',
                ids=OLD,level_ids=OLD,anchor=list(TRIAL[1]),yaw=math.radians(3.6),
                pad_rings=pads,controls=dict(**controls,outputs=estimates))
    return rows,info

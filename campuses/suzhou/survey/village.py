"""Map-to-map fit, G13 perspective check and footprint checks.

M1 is the map JPEG in survey/README.md. M2 is the page of the 260825 PDF
rasterized to 2100x1183. Both are school diagrams, not independent surveys.
No image bytes are needed. Coordinates are hand readings, see docs for crops.
"""
from math import sin,cos,hypot,atan2
from pathlib import Path
import argparse
import json
import sys
import numpy as np
from scipy.optimize import least_squares
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'campus'))
from geometry import SCALE,mapxy,uv,read_model
from residence import PIXEL,GABLES,CENTER,FRONT,VILLAGE,TARGET,LENS
from dorm_frame import BLOCKS,ORIGIN

# M2 crop x674 y236 scaled to 3x, M1 crop x813 y599 native pixels.
MATCHES=[
    ('road-north',52,20,126,33),
    ('qin-b',321,246,300,185),
    ('pu-b',321,464,300,326),
    ('pu-a',319,681,299,463),
    ('qin-a',538,351,437,252),
    ('pu-c',628,584,498,403),
    ('cheng-b',721,772,559,524),
    ('cheng-a',511,879,423,592),
    ('water',153,524,194,361),
    ('village-lane',301,716,289,484),
    ('canteen',190,836,217,555),
    ('road-south',49,900,123,626),
]


def map_fit():
    data=np.array([a[1:] for a in MATCHES])
    x=data[:,0]+1j*data[:,1]
    y=data[:,2]+1j*data[:,3]
    matrix=np.column_stack([x,np.ones(len(x))])
    a,b=np.linalg.lstsq(matrix[:6],y[:6],rcond=None)[0]
    z=(a*x+b-y)*PIXEL*SCALE
    def project(u,v):
        m=(a*(u+1j*v)+b+(813+599j))*PIXEL
        return [round(m.real,2),round(m.imag,2)]
    def rms(q):return round(float((np.abs(q)**2).mean()**.5),3)
    p=np.array([project(*q) for q in [(478,683),(507,755)]])
    return dict(m_per_input_px=round(abs(a)*PIXEL*SCALE,6),
                fitted_m=rms(z[:6]),held_dorm_m=rms(z[6:8]),held_streets_m=rms(z[8:]),
                errors_m={m[0]:round(float(abs(d)),3) for m,d in zip(MATCHES,z)},
                gable_axis_uv=p.tolist(),courtyard_uv=project(493,721),
                model_cross_axis_m=(SCALE*(np.array(GABLES)[:,1]-p[:,1])).round(3).tolist())


def photo_controls():
    # 900x600 copy. Two ridge peaks, wall feet in shadow, west corners of the
    # short elevation of Cheng B and the student centre curtain wall centre.
    a,b=GABLES
    _,x,_,y,_,north,_,h,_=BLOCKS['25a']
    u=ORIGIN[0]+x/SCALE
    return np.array([(*a,12.54,185,161),(*b,12.54,716,164),
                     (*a,.0,186,435),(*b,.0,716,436),
                     (u,ORIGIN[1]-north/SCALE,h,374,51),
                     (u,ORIGIN[1]-y/SCALE,h,635,52),
                     (FRONT,CENTER[1],8.60,449,254),(FRONT,CENTER[1],.0,449,433)])


def camera_fit():
    obs=photo_controls()
    def project(p):
        u,v,pitch,yaw,f=p
        a,b=cos(pitch),sin(pitch)
        c,d=cos(yaw),sin(yaw)
        basis=np.array([[-d,c,0],[-b*c,-b*d,a],[a*c,a*d,b]])
        X=(obs[:,:3]-np.array([u,v,VILLAGE[2]]))@np.diag([SCALE,SCALE,1])@basis.T
        assert X[:,2].min()>2
        return X[:,:2]/X[:,2,None]*[25*f,-25*f]+[450,300]
    def err(p):return (project(p)-obs[:,3:]).ravel()
    fit=least_squares(err,[519.,493.,.14,.03,21.],
                      bounds=([504,487,.01,-.15,13],[534,501,.6,.15,50]))
    dx,dy,dz=np.subtract(TARGET,VILLAGE)
    use=(*VILLAGE[:2],atan2(dz,SCALE*hypot(dx,dy)),atan2(dy,dx),LENS)
    delta=err(use).reshape(-1,2)
    return dict(optimal_uv_pitch_yaw_lens=fit.x.round(5).tolist(),
                actual_uv_pitch_yaw_lens=np.round(use,5).tolist(),
                rms_xy_px=round(float((delta**2).sum(axis=1).mean()**.5),3),
                max_xy_px=round(float(np.linalg.norm(delta,axis=1).max()),3),
                projected=project(use).round(1).tolist())


def check(data):
    report=dict(campus_maps=map_fit(),photo=camera_fit())
    if report['photo']['rms_xy_px']>11:raise ValueError(report)
    if data:
        meta,_=read_model(data)
        buildings=meta['meta']['residences']
        body={}
        for b in buildings:
            u,v=b['u'],b['v']
            body[b['key']]=sh.Polygon([(x+u*SCALE,y-v*SCALE) for x,y in b['plan']])
        additions=dict(meta['meta']['student_envelopes'])
        additions.update(meta['meta'].get('pu_annex',{}))
        additions.update(meta['meta'].get('qin_annex',{}))
        if 'food_body' in meta['meta']:
            additions['canteen_18']=meta['meta']['food_body']
        for key,pts in additions.items():
            body[key]=sh.Polygon([(u*SCALE,-v*SCALE) for u,v in pts])
        gaps=[]
        for key,v in body.items():
            if not v.is_valid:raise ValueError((key,sh.is_valid_reason(v)))
            for k2,w in body.items():
                if key>=k2:continue
                if key.startswith('student') and k2.startswith('student'):continue
                gap=v.distance(w)
                if gap<.3:raise ValueError((key,k2,gap,v.intersection(w).area))
                gaps.append((round(gap,3),key,k2))
        report['model']=dict(components=len(body),tested=len(gaps),nearest=sorted(gaps)[:6])
        routes=meta['meta'].get('routes_xy',[])
        if routes:
            road_gaps=[]
            for road in routes:
                trace=np.array([uv(x,y) for x,y,z in road['points']])*[SCALE,-SCALE]
                if not sh.LineString(trace).intersects(
                        sh.box(406*SCALE,-580*SCALE,636*SCALE,-190*SCALE)):continue
                strip=sh.LineString(trace).buffer(road['width']/2,quad_segs=4)
                for key,building in body.items():
                    gap=building.distance(strip)
                    if gap<.07:
                        raise ValueError(('road crosses block',key,road['key'],
                                          building.intersection(strip).area))
                    road_gaps.append((round(gap,3),road['key'],key))
            report['roads']=dict(tested=len(road_gaps),nearest=sorted(road_gaps)[:5])
        for name,eye in [('Village',VILLAGE)]:
            expected=(*mapxy(*eye[:2]),eye[2])
            if np.linalg.norm(np.array(meta['cameras'][name]['eye'])-expected)>.001:
                raise ValueError(name)
    return report


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--model',type=Path)
    ap.add_argument('--report',type=Path)
    args=ap.parse_args()
    text=json.dumps(check(args.model),indent=2,ensure_ascii=False)
    print(text)
    if args.report:
        with args.report.open('x') as f:f.write(text+'\n')

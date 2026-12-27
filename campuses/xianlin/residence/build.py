"""Build the Xianlin student-life forecourts without altering the architecture library."""
from pathlib import Path
import math
import sys

import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'campus')]
from ground import Site, parser, read, write
from drape import Skin
from mesh import xy
from clearance import RES02, RES03, FOURTH, HUB, SHOPS, SQUARE, CHUANG, exclude
from entrances import dormitory, dining
from commons import makers, shops, chuang


def views(site):
    cameras = {}

    def add(code, zone, label, frame, u, v, height, angle, tip=0., focal=18., ratio=1.):
        x, y = xy(frame,u,v)
        z = site.height(x,y)+height
        a = math.radians(frame[2]+angle)
        aim = (x-16*math.sin(a), y+16*math.cos(a), z+16*math.tan(math.radians(tip)))
        cameras['Life_'+code] = dict(eye=[x,y,z],aim=aim,lens=focal,aspect=ratio,
                                     label=label,zone=zone)
    # Shared viewpoints on opposite faces of the same cube. The original
    # angular labels are retained in the caption, not treated as measured yaw.
    for code, heading in (('02',-26.337), ('03',153.663)):
        add('B'+code,'Dorm','xl-4-02 · 诚园 '+code+' 幢 B 区',
            RES02,-.327,-18.014,1.455,heading,-.324)
    add('Cheng','Dorm','宏育路 · 02 幢门厅',RES02,-1.29,-16.34,1.6,-6.,5.,31.,1.6)
    add('Fourth','Fourth','xl-4-04 · 第四、五餐厅',FOURTH,2.303,-19.952,1.58,-24.605,-.1)
    add('Canteen','Fourth','学生第四餐厅 · 东侧入口',FOURTH,-4.78,-21.73,1.7,-15.,10.,24.,1.6)
    add('Corner03','Dorm','xl-4-01 · 诚园 03 幢',RES03,-104.6,-22.22,19.8,-31.,-16.,27.2,1.73)
    add('Atrium','Fourth','xl-4 · 学生第四至第六餐厅',FOURTH,6.32,-63.,19.68,-9.9,-10.,34.,1.85)
    add('North24','Hub','xl-6-02 · 24 幢西院（避开路灯）',HUB,5.771,-25.491,1.585,177.6,1.)
    for code,label,delta in (('Hub','众创空间',0.),
                             ('Maker','大学生众创空间铭牌',-90.)):
        add(code,'Hub','xl-6-02 · '+label,HUB,2.957,-22.615,1.461,-7.175+delta,-.507)
    add('Chuang','Door','xl-4-03 · 闯',SQUARE,-1.013,.053,1.306,-77.302,-.084)
    return cameras


def alignment(site):
    alignment_checks = {}
    for code, frame in (('w194504449',RES02),('w187958207',RES03),
                        ('w99814434',FOURTH),('w350505117',HUB),('r5229065',SHOPS)):
        edge = site.geo[code].exterior
        drift = max(edge.distance(sh.Point(*xy(frame,i,0.))) for i in (-4.,0.,4.))
        if drift > .01:
            raise ValueError('Facade changed, re-register '+code)
        alignment_checks[code] = round(drift,6)
    return alignment_checks


def build(opt):
    site = Site(opt.vectors,opt.library,opt.landmarks,opt.base)
    root = opt.output
    dst = root/'ready'
    if dst.exists() or (root/'cameras.json').exists() or (root/'residence.json').exists():
        raise FileExistsError('Choose a fresh residence output path')
    aligned = alignment(site)
    meta = read(opt.vectors)
    if meta['origin_id']!='n1985941955' or meta['crs']!='EPSG:32650':
        raise ValueError('Requires the Du Xia reference and metric survey')
    skin = Skin(opt.surface,{'grass','woods','lawn','rural'})
    records = {}
    for tag, make, args in [
        ('Cheng02',dormitory,('02',)),
        ('Cheng03',dormitory,('03',)),
        ('Canteen',dining,()),
        ('MakerCourt',makers,()),
        ('North24',shops,()),
        ('Chuang',chuang,()),
    ]:
        mesh = make(skin,site,*args)
        data = mesh.save(dst,'Life_'+tag,'Residence')
        v, f, _, _ = mesh.arrays()
        a,b,c = v[f].astype('d').transpose(1,0,2)
        area = np.linalg.norm(np.cross(b-a,c-a),axis=1)/2
        n = sum(data.get('points',{}).values())
        finite = np.isfinite(v).all() and all(np.isfinite(pts).all() for pts in mesh.instances.values())
        if not finite or np.any(area<=0):
            raise ValueError('Invalid mesh or missing ground in '+tag)
        records[tag] = dict(triangles=len(f),instances=n,minimum_area_m2=float(area.min()),
                            lo=v.min(0).tolist(),hi=v.max(0).tolist())
        print(tag,len(f),n,flush=True)
    report = dict(origin_id=meta['origin_id'],crs=meta['crs'],origin=meta['origin'],
                  attribution=meta['attribution'],license=meta['license'],
                  anchors={'02B':RES02,'03B':RES03,'Fourth':FOURTH,'Hub':HUB,
                           'Shops':SHOPS,'Chuang':CHUANG},
                  facade_check_m=aligned,planting_exclusion_m2=exclude().area,batches=records)
    write(root/'residence.json',report)
    write(root/'cameras.json',views(site))


if __name__=='__main__':
    cli = parser(__doc__)
    cli.add_argument('surface',type=Path)
    cli.add_argument('output',type=Path)
    build(cli.parse_args())

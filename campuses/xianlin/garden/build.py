"""Assemble the Suzhou-style water garden, working from campus levels and camera ties."""
from math import radians
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent/'campus'))
from ground import Site, parser, read, write, CREDIT
from mesh import Mesh, xy, pose

import architecture as arch
import garden_fit
from banks import Garden, ORIGIN, PLUM, HUT, RED, GREEN, WATER
import planting
import ornament


def cameras(solve, water, shift):
    def shot(cam, w, h, label):
        v = np.array(cam)
        return {'eye': v[:3].tolist(),
                'aim': (v[:3]+72.*garden_fit.axes(v, 'F')[2]).tolist(),
                'roll_rad': -radians(v[5]), 'lens': 36.*v[6]/w, 'aspect': w/h,
                'size': [w, h], 'label': label}
    def detail(a, b, lens, label):
        return {'eye': [*xy(ORIGIN, *a[:2]), water+a[2]],
                'aim': [*xy(ORIGIN, *b[:2]), water+b[2]],
                'aspect': 16/9, 'size': [1920, 1080], 'lens': lens, 'label': label}
    def reframe(key, title, w=3840, h=2160):
        cam = np.array(solve[key]['local_camera'])
        cam[:2] = xy(ORIGIN, cam[0]+arch.HALL[0], cam[1]+arch.HALL[1])
        cam[2] += water+1.502
        cam[3] -= ORIGIN[2]
        return shot(cam, w, h, title)
    _, _, aerial, winter = solve['C5_C6_A_N']
    orchard = [*xy(ORIGIN, .893,-114.342),water+26.853,-33.73-ORIGIN[2],-44.504,6.452,1434.18]
    return {
        'XXH_Orchard': shot(orchard,1920,1080,'香雪海园 · 梅林近似机位'),
        'XXH_Air': shot(aerial, 3840, 2160, '香雪海园 · 复配官方 490641 航拍'),
        'XXH_Plan': shot(winter, 400, 286, '香雪海园 · 复配 VR 注记 43'),
        'XXH_Hall': detail((5.299, -3.884, 4.016), (.365, 11.74, 3.746), 53.8, '香雪海园 · 松风水月榭'),
        'XXH_Entry': reframe('raw014', '香雪海园 · 松风水月'),
        'XXH_Lacquer': reframe('raw013', '香雪海园 · 隔岸复配'),
        'XXH_Quay': detail((5.188, -6.621, 5.482), (.47, 10.72, 3.21), 42.4, '松风水月 · 曲廊'),
        'XXH_Pane': detail((10.866+shift, -57.126, 2.542), (16.237, -11.02, 2.684), 39.2, '香舟 · 借景'),
        'XXH_Reed': detail((10.423+shift, -62.823, 2.686), (11.261+shift, -54.892, 2.731), 26.45, '香舟 · 近览'),
        'XXH_Rainbow': detail((-7.666, 2.018, 3.832), (-14.83, 11.805, 3.618), 41.7, '香雪海园 · 小飞虹'),
        'XXH_Crane': detail((23.817, 14.65, 9.851), (22.582, 11.223, 9.122), 42.2, '香雪海园 · 鹤'),
        'XXH_April': reframe('spring', '松风水月 · 独立侧影复核', 996, 560),
        'XXH_Books': detail((-15.323, -75.171, 2.711), (-11.08,-68.245, 4.154), 25.81, '香雪海园 · 万卷楼'),
        'XXH_Court': detail((27.304, -85.177, 15.14), (-2.131,-60.975, 7.334), 28.6, '化学楼南庭 · 香舟'),
        'XXH_Clay': detail((-10.766,-69.434,2.517), (-10.477,-75.91,2.819), 16.452, '香雪海园 · 照壁'),
        'XXH_Stone': detail((-14.793,11.748,3.609), (-19.561,15.58,3.499), 40.82, '香雪海园 · 石刻'),
        'XXH_Walk': detail((9.87, -12.211, 2.948), (13.15, 7.941, 3.56), 28.66, '香雪海园 · 东岸'),
        'XXH_Bridge': detail((5.674, -2.46, 2.478), (16.411, -8.878, 3.29), 31.5, '香雪海园 · 小桥'),
        'XXH_Plums': detail((-10.47, -90.911, 3.219), (*PLUM, 4.264), 21.49, '苏州古梅保护实验园'),
        'XXH_Channel': detail((21.66, -44.975, 4.18), (11.131+shift, -55.74, 3.115), 43.91, '香雪海园 · 香舟')
    }


def build(opt):
    dst = opt.dst
    out = dst.parent
    reports = ('garden.json','cameras.json','resection.json','exclusion.geojson')
    if dst.exists() or any((out/name).exists() for name in reports):
        raise FileExistsError(f'Please use a new destination in a new parent folder: {dst}')
    dst.mkdir(parents=True)
    site = Site(opt.vectors, opt.library, opt.landmarks, opt.base)
    garden = Garden(site, opt.surface)
    ink = read(opt.contours) if opt.contours else None
    bits = []

    def item(name, fn, ref, z, note, *args, **kwargs):
        a = (*ref, 0.) if len(ref)==2 else ref
        frame = pose(ORIGIN, *a)
        g = Mesh(frame, garden.water+z)
        fn(g, *args, **kwargs)
        batch = 'Xiangxuehai_'+name
        row = g.save(dst, batch, 'Garden', note=note)
        row['xyz_yaw'] = [*frame[:2], garden.water+z, frame[2]]
        bits.append(row)

    item('lake_room', arch.hall, arch.HALL, 1.502, 'Lake room and balustraded terrace.', ink, close_up=opt.joinery)
    item('ribbon', arch.gallery, (0., 0.), 1.508, 'Twelve linked spans. Open bridge over the north-west shore.', ink)
    item('west', arch.pavilion, arch.WEST, 1.522, 'Square turn in the gallery.', 4, 3.155, np.pi/4, 3.094, 1.111)
    item('east', arch.pavilion, arch.EAST, 1.817, 'Pentagonal estimate from the visible eave tips.',
         5, 3.152, .445, 4.16, 1.347, crane=True)
    item('link', arch.bridge, arch.BRIDGE, 1.311, 'Covered garden bridge and granite arms.')
    item('annex', arch.hut, HUT, garden.z(*HUT)+.376, 'White service building north of the gallery.')
    item('red_hall', arch.auditorium, (0., 0.), garden.entry+.071, '2026 wrap, east flank and portal around w609088088.')
    item('books', arch.lecture_entry, (-10.848,-66.621,-.228), garden.entry+.023,
         'South courtyard entrance, attached to the chemistry lecture hall.', ink)
    item('channel', arch.south_house, garden.boat, .946, 'Water-edge gallery south-east of the chemistry lecture hall.', ink, 3.941+garden.shift)
    item('reliefs', ornament.garden_walls, (.0,.0), .0, 'Screen walls, inscription stone, southern roof.', garden, ink)
    item('plum', arch.pavilion, PLUM, garden.z(*PLUM)+.142, 'Six-corner plum shelter. Approximation from 5-03 L and 357521.',
         6, 3.876, .637, 3.189, 1.014)
    bits.append(garden.build(dst))
    bits.append(planting.scatter(garden, dst))
    fit = garden_fit.solve()
    fit.update(raw013=garden_fit.door_fit(True), raw014=garden_fit.door_fit(False))
    fit['skiff'] = garden_fit.skiff(fit, garden.water)
    fit['orchard'] = garden_fit.orchard(fit, garden.water)
    fit['spring'] = garden_fit.historic()
    fit['registration'] = garden_fit.register(fit, garden.water)
    views = cameras(fit, garden.water, garden.shift)
    write(out/'resection.json', fit)
    write(out/'cameras.json', views)
    write(out/'exclusion.geojson', {'type': 'Feature', 'geometry': sh.geometry.mapping(site.geo[GREEN]),
                                   'properties': {'datum': 'LOCAL metres', 'source': GREEN, 'garden_frame_xy_deg': ORIGIN,
                                                  'credit': CREDIT}})
    report = {'credit': CREDIT, 'water': WATER, 'pool_area_m2': garden.pool.intersection(
              sh.box(-31., -20., 34., 29.)).area, 'infill_area_m2': garden.fill.area,
              'offset': list(ORIGIN), 'z_water': garden.water, 'z_lab': site.level[RED], 'boat_setout_offset_m': garden.shift,
              'contours': bool(ink), 'batches': bits}
    if opt.joinery:
        report['joinery'] = True
    write(out/'garden.json', report)
    print(f"{len(bits)} Garden batches, {sum(b.get('triangles',0) for b in bits):,} direct triangles, "
          f"{sum(sum(b.get('points',dict()).values()) for b in bits):,} plants / rocks", flush=True)


if __name__ == '__main__':
    p = parser(__doc__)
    p.add_argument('surface', type=Path)
    p.add_argument('dst', type=Path)
    p.add_argument('--contours', type=Path, help='Private, licensed local contour sidecar, omitted by default.')
    p.add_argument('--joinery', action='store_true', help='Detailed woodwork and eaves for the lake room')
    build(p.parse_args())

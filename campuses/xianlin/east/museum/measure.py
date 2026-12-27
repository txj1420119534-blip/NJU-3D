"""Fit the eastern complex against oblique views. No image files are read.

Photo credits, offsets and controls are described in README.md. 2021 mark
readings © 西安兵马俑 (CC BY-SA 4.0, Wikimedia Commons). Local plan constraints
© OpenStreetMap contributors, ODbL 1.0. All distances in metres.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'registration')]
import mass
from bundle import solve
from lake import rotation, rms, write


# Oblique order 01 (fit), 02 (not used in point triangulation), 08 (fit).
# Relative coordinates in 4000 x 3000 originals minus these crop origins.
ORIGINS = np.array([[2730, 1010], [2620, 1870], [720, 220]])
TIES = {
    'screen_N': [[141.8,168], [64,145], [119,405.7]],
    'screen_S': [[217.5,215.8], [118,173], [351,395]],
    'screen_Nfoot': [[133,247], [61,208], [136,497]],
    'inner_S': [[215.9,219], [117.5,177], [344,402]],
    'starSE': [[573.5,205.6], [404.1,170], [392,286]],
    'annex_SW': [[256,321], [145,263], [485,476]],
    'hotelNW': [[526.,83.], [368,77], [181.2,207.5]],
    'hotelSW': [[701.8,149.4], [493,121.5], [503,195.8]],
    'hotelNE': [[750,79.8], [541,77], [223,157.6]],
    'hotelSE': [[942,142], [676.5,117], [515.4,145.]],
    'courtNW': [[585,104.3], [405,92], [291,202.4]],
    'courtSW': [[628.3,122.2], [436,103], [375.8,200.2]],
    'court_N': [[755.3,100.3], [540.3,90.3], [316,164.2]],
    'court_S': [[797,117.4], [565,101], [396,161.9]],
    'hotel_sill': [[919,282], [674,231], [537,279]],
}
# Preserve early mistakes and ambiguity. The wrong southern corner on 08
# was an unrelated roof. The deep court had to be reread on image 02.
REJECTED = {
    'annex_SW': [[257,321], [145,263], [491,355]],
    'court_N': [[755.3,100.3], [574,90], [316,165]],
    'court_S': [[787,120], [601,104], [396,161]],
    'screen_Sfoot': [[211,279], [118,226], [358,488]],
}
CS, SN = np.cos(mass.YAW), np.sin(mass.YAW)
BASIS = np.array([[CS,SN,0.], [-SN,CS,0.], [0.,0.,1.]])
ORIGIN = np.array([*mass.ANCHOR,mass.PAD])


def world(local):
    return np.asarray(local) @ BASIS + ORIGIN


def intersect(block, ties):
    uv = np.asarray(ties)+ORIGINS
    xyz, err = block.free_point({i: .3*p for i, p in zip((0, 7), uv[[0, 2]])})
    rays = block.rays(np.array([0, 7]), uv[[0, 2]]*.3)
    return dict(xyz_m=xyz, local_m=(xyz-ORIGIN) @ BASIS.T, fit_rms_px=rms(err/.3),
                residual_02_px=block.project(1, xyz)/.3-uv[1],
                ray_angle_deg=np.degrees(np.arccos(rays[0] @ rays[1])))


def aerial(block):
    rows = {k:intersect(block, p) for k, p in TIES.items()}
    bad = {k:intersect(block, p) for k, p in REJECTED.items()}
    xyz = np.array([p['local_m'] for p in rows.values()])
    uv = ORIGINS[1]+np.array([p[1] for p in TIES.values()])
    roof_z = np.array([r['local_m'][2] for k, r in rows.items()
                       if k.startswith(('hotel', 'court')) and k != 'hotel_sill'])
    # Comparison diagnostic only. Never change a camera or pad for this test.
    datum = float(mass.HOTEL-np.median(roof_z))
    result = {}
    for version, design in [('film',mass.previous()), ('survey',mass.marks())]:
        m = np.array([design[k] for k in rows])
        raw = block.project(1,world(m))/.3-uv
        rel = block.project(1,world(m-[0,0,datum]))/.3-uv
        result[version] = dict(
            delta_m=m-xyz, xy_rms_m=rms((m-xyz)[:,:2]),
            xy_max_m=np.max(np.linalg.norm((m-xyz)[:,:2],axis=1)),
            z_rms_m=np.sqrt(np.mean((m[:,2]-xyz[:,2])**2)),
            z_after_common_offset_rms_m=np.sqrt(np.mean((m[:,2]-xyz[:,2]-datum)**2)),
            residual_02_px=raw, rms_02_px=rms(raw), relative_rms_02_px=rms(rel))
    return dict(observations=rows, original_trials=bad, models=result, order=list(TIES),
                rms_02_intersection_px=rms(np.array([r['residual_02_px'] for r in rows.values()])),
                aerial_z_difference_m=datum, apparent_roof_height_m=np.median(roof_z),
                apparent_cladding_height_m=rows['hotelSE']['local_m'][2]-rows['hotel_sill']['local_m'][2])


def project(q, pts):
    v = (np.asarray(pts)-q[:3]) @ rotation(q[:7]).T
    return v[...,:2]/np.maximum(v[...,2:], .1)*q[3]+q[7:9]


def fit(initial, sigma, pixels, error=3.):
    def objective(q):
        return np.r_[(project(q,pixels[:,:3])-pixels[:,3:]).ravel()/error, (q-initial)/sigma]
    result = least_squares(objective, initial, x_scale='jac', loss='soft_l1', f_scale=1.5)
    if not result.success:
        raise ArithmeticError(result.message)
    return result.x


def hotel_height():
    # Independent of the aerial datum. Differences between the glazing and
    # pavement in the cube face warrant an additional range on ground picks.
    east = np.asarray(VIEWS['HotelEast']['ties'])
    initial = np.r_[VIEWS['HotelEast']['seed'],37.,8.]
    prior = np.r_[VIEWS['HotelEast']['sigma'],10.,10.]

    def estimate(bias):
        def residual(v):
            xyz = east[:,:3].copy()
            xyz[:3,2] = v[9]
            xyz[3:6,2] = v[10]
            xyz[6:,2] = bias
            return np.r_[(project(v[:9],xyz)-east[:,3:]).ravel()/2., (v-initial)/prior]
        result = least_squares(residual, initial, x_scale='jac')
        if not result.success:
            raise ArithmeticError(result.message)
        return result.x[9:]

    return {f'paving_bias_{b:+.1f}m': estimate(b) for b in (-.6,0.,.6)}


def photo(key, rec):
    all_pts = np.asarray(rec['ties'], float)
    width,height = rec['size']
    n = rec['fit']
    q = fit(rec['seed'],rec['sigma'],all_pts[:n],rec.get('pixel_sigma',3.))
    p = all_pts[:,:3]
    uv = project(q,p)
    error = uv-all_pts[:,3:]
    camera = dict(eye=world(q[:3]), aim=world(q[:3]+100.*rotation(q[:7])[2]),
                  aspect=width/height, roll_rad=q[6], lens=q[3]*36./width,
                  shift=[.5-q[7]/width,(q[8]-height*.5)/width], mood='day', label=key)
    fit_result = dict(size=rec['size'], fit=n, local_camera=q, delta_px=error,
                      fit_rms_px=rms(error[:n]), check_rms_px=rms(error[n:]))
    if key in ('WestStep','Xingyun2025'):
        fit_result['step_trial'] = stair_trial(rec, all_pts, 10 if key == 'WestStep' else 9)
    return camera, fit_result, list(zip(world(p),uv))


def stair_trial(rec, data, count):
    # Estimate the western toe from the observed rail plane. Report the
    # vertical inconsistency instead of solving for two unknown horizontal
    # coordinates on a nearly grazing hypothetical ground plane.
    q = fit(rec['seed'],rec['sigma'],data[:count],rec.get('pixel_sigma',3.))
    toe = data[np.argmin(data[:,0])]
    xy = (toe[3:]-q[7:9])/q[3]
    direction = np.r_[xy,1.] @ rotation(q[:7])
    variant = []
    for rail in (-17.5,-16.5,-15.5):
        pt = q[:3]+direction*((rail-q[1])/direction[1])
        variant.append(pt)
    return dict(side_intersections_m=variant,
                toe_minus_first_trial_m=variant[1][0]-(-95.5),
                initial_projection_error_px=project(q,[[-95.5,-16.5,0.]])[0]-toe[3:])


# WestStep is the campus static photograph. The other two non-panoramic
# photographs are evaluated at width 1280, with their original aspect ratios.
# HotelEast is a left-cube crop downsampled by 9/32 (f=1188 px).
VIEWS = {
    'WestStep': dict(
        size=[716,512], fit=11,
        seed=[-113,-22,1.58,431,1.12,.02,0.,358,256],
        sigma=[30,30,.3,200,.68,.08,.023,54,84],
        ties=[
            [-76.5,-7,22.24,328,145],[-76.5,36.6,22.24,40,214],
            [-76.5,36.6,5.42,39,339],[-76.5,35.12,21.07,47,219],
            [-76.5,-5.52,21.07,314,159],[-71.15,35.12,20.93,82,236],
            [-71.15,35.12,5.42,82,339],[3.45,-7,22.24,452,293],
            [-76.5,-30,5.42,642,312],[-76.5,-16.5,5.42,435,318],
            [mass.TOE,-16.5,0,310,409],
            [-76.5,-7,5.42,326,330],[-74.61,-7,19.84,336,180],
            [-74.61,-7,16.88,336,206],[-71.15,-17,0,439,389],
            [-71.15,-29.5,0,619,391],[-76.5,-30,6.65,641,285],
        ]),
    'Xingyun2025': dict(
        size=[1280,854], fit=9, pixel_sigma=4.,
        seed=[-100,-29,1.58,650,1.,0.,0.,640,530],
        sigma=[35,40,.26,310,.72,.093,.02,98,159],
        ties=[
            [-76.5,-7,22.24,636,281],[-76.5,36.6,22.24,285,441],
            [-76.5,36.6,5.42,287,618],[-76.5,35.12,21.07,293,450],
            [-76.5,-5.52,21.07,617,309],[-71.15,35.12,20.93,353,477],
            [-71.15,35.12,5.42,353,614],[3.45,-7,22.24,922,509],
            [-76.5,-30,5.42,1197,502],
            [-74.61,-7,19.84,657,336],[-74.61,-7,16.88,658,389],
            [-76.5,-16.5,5.42,737,566],[mass.TOE,-16.5,0,202,728],
        ]),
    'HotelEast': dict(
        size=[1152,576], fit=6, pixel_sigma=1.5,
        seed=[180,-60,46,1188,-1.28,0.,0.,324,36],
        sigma=[55,80,18,.001,.58,.08,.01,.01,.01],
        ties=[
            [70,-30,39.25,405,148],[70,36.6,39.25,970,134],[15,-30,39.25,301,110],
            [70,-30,9.25,405,443],[70,36.6,9.25,971,398],[15,-30,9.25,300,316],
            [70,-30,0,403,535],[70,36.6,0,968,479],
        ]),
    'HotelSouth': dict(
        size=[1280,941], fit=8,
        seed=[-62,-129,30,1750,.65,-.03,0.,640,470.5],
        sigma=[70,60,15,700,.8,.065,.025,100,100],
        ties=[
            [15,-30,39.25,628,149],[70,-30,39.25,1134,176],[15,-4,39.25,420,163],
            [15,36.6,39.25,195,181],[15,14,39.25,313,169],
            [15,-30,9.25,624,590],[70,-30,9.25,1128,530],[15,-30,5.42,624,643],
            [15,-4,5.42,423,599],[3.45,-7,22.24,319,386],
            [3.45,-7,5.42,316,615],[15,-30,0,625,739],
        ]),
}


def main(folder):
    block = solve()
    stats, photos, probes = {}, {}, {}
    for k, spec in VIEWS.items():
        photos[k],stats[k],probes[k] = photo(k, spec)
        d = stats[k]
        print(k, 'fit / reserve RMS (px)', round(d['fit_rms_px'],2), round(d['check_rms_px'],2))
    # Unadjusted 02 crop. The original block camera participates in the
    # regional fit. Only these specific points were withheld from triangulation.
    k = 'EastAir02'
    cam = block.cameras()['XL_02']
    x, y = ORIGINS[1]
    w, h = 780, 400
    _,u,v = block.K/.3
    cam.update(aspect=w/h, lens=cam['lens']*4000/w, shift=[.5-(u-x)/w,(v-y-h*.5)/w])
    photos[k] = cam
    points = world(list(mass.marks().values()))
    probes[k] = list(zip(points,block.project(1,points)/.3-ORIGINS[1]))
    air = aerial(block)
    for version, result in air['models'].items():
        print(version, 'XY RMS (m) / Z RMS (m) / 02 raw RMS (px)',
              *(round(result[t],2) for t in ('xy_rms_m','z_rms_m','rms_02_px')))
    print('VR heights', hotel_height())
    output = dict(aerial=air, fixed_views=stats, gallery_heights_m=hotel_height(),
                  pad_z_m=mass.PAD, air_crop_size=[w,h],
                  source='2021-12-19 西安兵马俑 CC BY-SA 4.0, source URLs in east/museum/README.md. '
                         'Map constraints © OpenStreetMap contributors, ODbL 1.0.')
    folder.mkdir(parents=True, exist_ok=False)
    write(folder/'report.json', output)
    write(folder/'cameras.json', photos)
    write(folder/'probes.json', probes)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('destination',type=Path)
    main(p.parse_args().destination)

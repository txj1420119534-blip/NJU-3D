"""杜厦图书馆的临湖台基、银杏、栈桥与南雍大道九图联合复核。

从项目根目录运行
    .venv/bin/python -I campuses/xianlin/registration/lake.py build/lake-check

--offset DX DY 为随馆平移的局部米数，仅作用于导出的相机及投影验证坐标。
原点和角度沿用 library/plan.py。相机中的坐标为校区世界坐标。
九图的建筑名义轮廓一致，题字、入口及台阶等保留点不参与相机优化。
场地控制参照 ../survey 下的 © OpenStreetMap contributors，ODbL 1.0
https://www.openstreetmap.org/copyright 。照片读数的来源见 lake_obs.py。

建筑和道路之间可能存在数米系统偏移。这里独立于总装拟合，不修改任何模型。
控制点由相同一批照片辅助建模，有相关性。道路、桥位、石碑只作校核。
水面在不同年份与季节并不恒定。报告给出共同水面的表观解及敏感性，
不应作为工程高程。学校实景仅供观察，源码和输出不复制画面。
"""
from pathlib import Path
import argparse
import json
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lake_obs import START, SCALE, VIEWS, JETS, CROWNS, AERIAL_JETS, STRUCTURE, PROFILE

ANGLE = np.deg2rad(9.88)
CS, SN = np.cos(ANGLE), np.sin(ANGLE)
BASIS = np.array([[CS, SN, 0.], [-SN, CS, 0.], [0., 0., 1.]])
PARAMETERS = (
    'bridge_west_x', 'bridge_east_x', 'bridge_width', 'bridge_north_y', 'bridge_south_y',
    'flag_x', 'flag_y', 'flag_tip_z', 'avenue_north_y', 'avenue_south_y', 'stones_y',
    'quay_west_x', 'quay_south_y', 'quay_east_x', 'coping_apparent_z', 'water_apparent_z',
    'quay_north_y', 'lower_stairs_recess',
)
KEYS = tuple(VIEWS)


def targets(p):
    """Shared template, library axes. Bridge ends are stone railing starts.
    Moving ornaments, temporary hoardings and people are not survey points.
    """
    west,east,w,yn,ys,x,y,h,r,s,t,l,u,g,k,z,m,e = p
    return dict(
        bw0=[west-w/2,yn,0.], bw1=[west+w/2,yn,0.],
        be0=[east-w/2,yn,0.], be1=[east+w/2,yn,0.],
        sw0=[west-w/2,ys,0.], sw1=[west+w/2,ys,0.],
        se0=[east-w/2,ys,0.], se1=[east+w/2,ys,0.],
        gradeW=[west,r,0.], gradeE=[east,r,0.], grade=[x,r,0.], gradeS=[x,s,0.],
        stoneW=[x-9.96,t,.04], stoneE=[x+9.96,t,.04],
        flag=[x,y,.28], top=[x,y,h], bridgeEnd=[l,yn,0.],
        out=[g,u,k], toe=[g,u,z], land=[l,u,k],
        # The bottom of the library steps is not the apron staircase. The
        # small descent to water is visible before the new lower walk was laid.
        step=[l+.33,u-e,k-.38], down=[l+3.98,u-e,z+.05],
        oldRefl=[62.8,-18.9,2*z-23.95], end=[g,m,k], northToe=[g,m,z],
    )


def rotation(q):
    a,b,c = q[4:]
    right = np.array([np.cos(a), -np.sin(a), 0.])
    fwd = np.array([np.sin(a)*np.cos(b), np.cos(a)*np.cos(b), np.sin(b)])
    up = np.cross(right, fwd)
    return np.array([np.cos(c)*right - np.sin(c)*up, -np.cos(c)*up - np.sin(c)*right, fwd])


def project(q, key, xyz):
    local = (np.asarray(xyz, float) - q[:3]) @ rotation(q).T
    return local[..., :2] * q[3] / local[..., 2:] + VIEWS[key]['principal']


def intersect(q, key, uv, level, axis=2):
    uv = np.atleast_2d(uv)
    uv = (uv - VIEWS[key]['principal']) / q[3]
    direction = np.column_stack([uv, np.ones(len(uv))]) @ rotation(q)
    depth = (level-q[axis]) / direction[:, axis]
    if np.any(depth <= 0):
        raise ValueError('Plane is behind ' + key)
    return q[:3] + direction*depth[:, None]


def rms(err):
    return np.sqrt(np.mean(np.sum(np.square(err), axis=1)))


def building(key, eye=None):
    v = VIEWS[key]
    a = np.array(v['points'])[:v['n']]
    q0 = np.array(v['seed'], float)
    sigma = np.array(v['sigma'], float)

    def residual(raw):
        q = raw if eye is None else np.insert(raw, 2, eye)
        return np.r_[((project(q, key, a[:, :3])-a[:, 3:])/v['pixel_sigma']).ravel(),
                     (q-q0)/sigma]

    x = q0 if eye is None else np.delete(q0, 2)
    fit = least_squares(residual, x, loss='soft_l1', f_scale=2., x_scale='jac')
    if not fit.success:
        raise RuntimeError('Building resection failed for '+key)
    return fit.x if eye is None else np.insert(fit.x, 2, eye)


def solve(bases, skip=(), seed=None):
    """Leave an image's site ties out, but always allow its own roof resection."""
    n = len(START)
    init = np.r_[START, np.concatenate([VIEWS[k]['seed'] for k in KEYS])]
    scale = np.r_[SCALE, np.concatenate([VIEWS[k]['sigma'] for k in KEYS])]
    rows = []
    for k in KEYS:
        v = VIEWS[k]
        a = np.array(v['points'])[:v['n']]
        use = [] if k in skip else list(v['ties'])
        weights = np.full((len(a), 2), 1./v['pixel_sigma'])
        observed = a[:, 3:]
        if use:
            uv = [v['ties'][i] for i in use]
            sigma = np.array([p[2] if len(p) == 3 else 6. for p in uv])
            wt = np.array([[u is not None, True] for u, *_ in uv]) / sigma[:, None]
            observed = np.vstack([observed, [[u or 0., v] for u, v, *_ in uv]])
            weights = np.vstack([weights, wt])
        rows.append((k, a[:, :3], use, observed, weights))

    def residual(vec):
        marks = targets(vec[:n])
        terms = [(vec-init)/scale]
        for q, (k, xyz, ids, uv, wt) in zip(vec[n:].reshape(-1, 7), rows):
            if ids:
                xyz = np.vstack([xyz, [marks[i] for i in ids]])
            terms.append(((project(q, k, xyz)-uv)*wt).ravel())
        return np.concatenate(terms)

    if seed is None:
        seed = np.r_[START, np.concatenate([bases[k] for k in KEYS])]
    fit = least_squares(residual, seed, x_scale=scale, loss='soft_l1',
                        f_scale=1.6, max_nfev=120, ftol=1.e-10, xtol=1.e-10)
    if not fit.success:
        raise RuntimeError('Joint resection did not converge')
    return fit.x[:n], dict(zip(KEYS, fit.x[n:].reshape(-1, 7))), fit.x


def diagnostics(p, views):
    marks = targets(p)
    out = {}
    for k, q in views.items():
        spec = VIEWS[k]
        a = np.array(spec['points'])
        n = spec['n']
        err = project(q, k, a[:, :3])-a[:, 3:]
        tests = {}
        for tag, (u,v,*_) in spec['ties'].items():
            x, y = project(q, k, marks[tag])
            tests[tag] = [x-u if u is not None else None, y-v]
        out[k] = dict(local_camera=q, size=spec['size'], control_count=n,
                      check_count=len(err)-n, control_rms_px=rms(err[:n]),
                      check_rms_px=rms(err[n:]), control_xy_px=err[:n],
                      check_xy_px=err[n:], site_ties_px=tests)
    return out


def alignment(p, cameras):
    # © OpenStreetMap contributors, ODbL 1.0. The two bridge centre lines
    # cross the same nominal quay. These three translations have correlated
    # errors. The next seven observations are reserved only for this fit.
    west, east, _, bank, _, x, y, _, north, south, stones = p[:11]
    local = targets(p)

    def lip(u):
        return -50.84+(u-52.07)*1.66/203.07

    fit = dict(
        w187478938=[[-36.68,lip(-36.68)],[west,bank]],
        w187478937=[[27.45,lip(27.45)],[east,bank]],
        avenue_centre=[[-4.61,-86.54],[x,(north+south)/2]],
    )
    shift = np.mean([np.subtract(old, new) for old, new in fit.values()], axis=0)
    plaza = np.array([18.31,-132.54]) @ BASIS[:2, :2].T
    edges = intersect(cameras['L21'], 'L21', [[1597.,2695.], [2200.,2695.]], 0.)
    checks = dict(
        plaza_stones=[plaza + [0.,26.44],[x,stones]],
        flag=[[-4.68,-72.14],[x,y]],
        pool_corner=[[71.10,-39.92],local['out'][:2]],
        pool_stairs=[[52.39,-42.24],local['land'][:2]],
        pool_inlet=[[52.07,-50.84],local['bridgeEnd'][:2]],
        plaza_nw=[[-23.15,-99.01],edges[0,:2]],
        plaza_ne=[[13.61,-99.09],edges[1,:2]],
    )

    def details(pairs):
        return {key: dict(plan=a, image=b, delta_xy=b+shift-a, error_m=np.linalg.norm(b+shift-a))
                for key, (a,b) in pairs.items()}

    return dict(local_translation_m=shift, world_translation_m=shift @ BASIS[:2, :2],
                anchors=details(fit), checks=details(checks))


def plant_marks(p, views):
    # A regularized row on the planter. Weak baseline and season differences
    # make the depth of each crown independently indeterminate.
    result = []
    for i, (u,v) in enumerate(CROWNS):
        axis = 1 if i == 0 else 0
        level = -44.7 if i == 0 else 71.1
        a = intersect(views['L9'], 'L9', u, level, axis)[0]
        b = intersect(views['L23'], 'L23', v, level, axis)[0]
        ah,bh = a[2]-p[14], b[2]-p[14]
        result.append(dict(xy=(a[:2]+b[:2])/2, along_row_delta_m=a[1-axis]-b[1-axis],
                           h_L9=ah, h_L23=bh, canopy_m=.4*ah+.6*bh))

    jets = {}
    for name,z in [('water', p[15]), ('heads', p[15]+.28)]:
        pts = {k: intersect(views[k], k, marks, z)[:, :2] for k, marks in JETS.items()}
        joined = np.concatenate(list(pts.values()))
        residual = joined[:,0] - np.median(joined[:,0])
        held = intersect(views['L5'], 'L5', AERIAL_JETS, z)[:, :2]
        check = held[:, 0] - np.median(joined[:, 0])
        jets[name] = dict(apparent_z_m=z, local_xy_m=pts, reserved_L5_m=held,
                          reserved_L5_axis_rms_m=np.sqrt(np.mean(check**2)),
                          axis_x_m=np.median(joined[:,0]),
                          along_y_m=[joined[:,1].min(), joined[:,1].max()],
                          transverse_rms_m=np.sqrt(np.mean(residual**2)))
    return dict(crowns=result, jet_row=jets)


def boardwalk(views):
    # The lamp ratio checks scale without assuming a millimetre-accurate pose
    # or known focal length for the snowy long-lens view. There are too few
    # independent anchors to solve a metric camera for this particular frame.
    (_, top), (_, foot), (_, rail), (_, deck) = PROFILE
    ratio = (foot-top)/(deck-rail)
    world = {}
    for z in (-1.85, -.05):
        xyz = {k: intersect(views['L21'], 'L21', uv, z) for k, uv in STRUCTURE.items()}
        elbow = xyz['elbow'][6,:2]
        world[str(z)] = dict(local_xyz_m=xyz,
                             distance_to_L18_xy_m=np.linalg.norm(elbow-views['L18'][:2]))
    return dict(lamp_to_guard_ratio=ratio, lamp_height_if_guard_1_05_m=ratio*1.05,
                structure_by_assumed_z=world, film_L18_local_eye=views['L18'][:3],
                note='冬季 21.6 秒栈桥侧视仅有局部比例，24 秒用于桥上视角。2021 裸露构件仅约束走向。')


def camera_record(key, q, offset):
    pos = q[:3] + [*offset, 0.]
    target = pos + 100.*rotation(q)[2]
    width,height = VIEWS[key]['size']
    u,v = VIEWS[key]['principal']
    return dict(eye=pos @ BASIS, aim=target @ BASIS, aspect=width/height,
                roll_rad=q[6], lens=q[3]*36./width,
                shift=[.5-u/width, (v-height*.5)/width], mood='day')


def write(path, obj):
    def pack(value):
        if isinstance(value, np.ndarray):
            return value.tolist()
        if isinstance(value, np.number):
            return value.item()
        raise TypeError(type(value))

    with path.open('x', encoding='utf8') as stream:
        json.dump(obj, stream, ensure_ascii=False, allow_nan=False, indent=1, default=pack)


def run(dst, offset=(0.,0.), eye=1.56):
    bases = {k: building(k) for k in KEYS}
    p, views, seed = solve(bases)
    if np.any(~np.isfinite(seed)) or not 5. < p[2] < 8. or not 13. < p[7] < 25.:
        raise RuntimeError('Unphysical joint solution')
    # Empty space in the image is not evidence of a clear sightline in the scene.
    lifted = {k: (building(k, eye) if q[2] < 1. else q) for k,q in views.items()}
    records = {k: camera_record(k, q, offset) for k,q in views.items()}
    raised = {k: camera_record(k, q, offset) for k,q in lifted.items()}
    projection = {}
    for k,q in views.items():
        points = np.array(VIEWS[k]['points'])[:, :3]
        vertices = (points + [*offset, 0.]) @ BASIS
        projection[k] = list(zip(vertices, project(q, k, points)))

    checks = {}
    for k in ('L21', 'L5', 'L9', 'L23'):
        trial, cameras, _ = solve(bases, skip=[k], seed=seed)
        hold = diagnostics(trial, cameras)[k]
        checks[k] = dict(parameters=dict(zip(PARAMETERS, trial)),
                         local_translation_m=alignment(trial, cameras)['local_translation_m'],
                         predicted_minus_omitted_px=hold['site_ties_px'])

    report = dict(
        sources={k:v['source'] for k,v in VIEWS.items()},
        credit='Geodata © OpenStreetMap contributors · ODbL 1.0 · '
               'L21 西安兵马俑 / Wikimedia Commons · CC BY-SA 4.0',
        offset_local_m=offset, relative_to_library=True,
        parameters=dict(zip(PARAMETERS, p)), local_landmarks=targets(p),
        photo_fit=diagnostics(p, views), building_only=diagnostics(p, bases),
        lifted_eye_m=eye, lifted=diagnostics(p, lifted), omitted_site_checks=checks,
        plan_check=alignment(p, views), plant_marks=plant_marks(p, views), boardwalk=boardwalk(views),
        limitations=[
            '局部轴米值，逆时针旋转9.88度后为原馆中心对应的校区轴向。',
            '平移只用于导出相机和投影验证，不会在本脚本中改动建筑、地图、轨迹。',
            'L21拍到湖床施工，不能直接用于现状水位或栈道检核。',
            '细部标高、栏杆、桥宽、喷头与树位为比例候选。严禁将相机眼高当作实测高程。',
            '低位摄影机可能落到模型的地面以下。raised.json 只在建筑控制下另拟眼高，不对应原始精度。',
            '留出集沿用楼体与相同来源影像，非独立实测。'],
    )
    dst.mkdir(parents=True, exist_ok=False)
    for key,data in [('report',report),('cameras',records),('raised',raised),('projection',projection)]:
        write(dst/(key+'.json'), data)

    print('Local translation (m)', report['plan_check']['local_translation_m'].round(3))
    for k,v in report['photo_fit'].items():
        print(k, 'control %.2f / check %.2f px' % (v['control_rms_px'],v['check_rms_px']))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dst', type=Path)
    parser.add_argument('--offset', nargs=2, type=float, default=(0.,0.), metavar=('DX','DY'))
    parser.add_argument('--eye', type=float, default=1.56)
    args = parser.parse_args()
    run(args.dst, args.offset, args.eye)

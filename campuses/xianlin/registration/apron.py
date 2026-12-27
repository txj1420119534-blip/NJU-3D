"""仙林南门外场放样及保留点检查。只读底图，不修改相机、主墙或模型。

.venv/bin/python -I campuses/xianlin/registration/apron.py build/apron-new

资料及授权见同目录 README.md。2021-12-19 航拍 XL_01、02、08 为西安兵马俑
作品，Wikimedia Commons，CC BY-SA 4.0。以下从原图人工选点、三角交会并
相对校门配准，坐标表同许可。地图 © OpenStreetMap contributors，ODbL 1.0。
2026-12-21 南京大学《仙林初雪，岁暮清欢》视频 0.0、2.4 秒，另以北坡三景
的 28–30 幢北檐为远景先验。https://www.nju.edu.cn/info/3401/490641.htm
仅需数值观测。报告中所有 local 坐标采用 campus/ground.py 的 SOUTH 局部米制，
z=0 为校门地面。楼高需再扣各楼地坪。位数用于复算，不能当作测绘精度。

2021 三张照片的石顶跨期配准单分量 RMS 约 0.67 原像素。西侧楼群相对校门
有约 2.5 m 向西、5 m 向北的共同差异，不能单独挪动某幢。w187964920
低翼三角点距暂定地坪约 11.5–11.9 m，支持三层体量。候选机位改善了逸夫楼
和宿舍，但两幅主墙误差稍增，潘楼西南角偏差仍约 65 px。闸机、斑马线和
路缘的单目 Y 对坡度很敏感，建议同时看原机位和候选机位的范围。
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
SURVEY = HERE.parent/'survey'
sys.path[:0] = [str(HERE), str(SURVEY)]
import bundle
import entry
import vectors

ORIGIN = np.array([71.03, -429.55, -4.43])
OLD = (0, 1, 7)
SIZE = (3840, 2160)
# 原始 4000 × 3000 像素。每幅先四石前缘八角，再四石后缘八角。
STONES = [
    [(1816,2664.4),(1844,2664.8),(1890,2665.5),(1919,2665.7),
     (1964,2666),(1993,2666.4),(2039,2667.6),(2067,2667.9),
     (1816,2653.4),(1844,2653.6),(1890,2654),(1919,2654.6),
     (1964,2655),(1993,2655.5),(2039,2656.2),(2067,2656.7)],
    [(1903,2837),(1922,2837),(1952,2837.7),(1971,2837.7),
     (2002,2838),(2021,2838),(2050,2838.7),(2070,2838.7),
     (1903,2832.4),(1922,2832.4),(1952,2833),(1971,2833),
     (2002,2833.4),(2021,2833.4),(2050,2834.4),(2070,2834.4)],
    [(3707,1216),(3698,1208.4),(3685,1195),(3677,1187),
     (3663,1174),(3655,1166),(3642,1154),(3633,1146),
     (3697,1216),(3688,1208.5),(3674,1195),(3666,1187),
     (3652,1174),(3644,1166),(3631,1154),(3622,1146)]]

# 2021 新增读点，先列 OSM way 后三位及外环索引，再按 XL_01、02、08 排列。
# 雨棚和门卫后窗受遮挡。只量东翼玻璃的上缘两端，西翼近端部分被树挡。
ROOFS = {
    'Yifu_SW': (910,0,[(1340,2149),(1562,2548),(3519,1274)]),
    'Yifu_SE': (910,1,[(1466,2151),(1650,2549),(3470,1225)]),
    'Yifu_NE': (910,3,[(1563,1856),(1693,2404),(2919,1226)]),
    'Yifu_court': (910,6,[(1443,1906),(1611,2428),(3055,1276)]),
    'International_NE': (911,5,[(1006,2080),(1323,2513),(3542,1443)]),
    'International_north': (911,0,[(730,1853),(1090,2400),(3206,1725)]),
    'Low_SW': (920,1,[(1085,2214),(1383,2598),(3591,1444)]),
    'Low_NW': (920,0,[(1123,2143),(1401,2563),(3482,1444)]),
    'Low_SE': (920,2,[(1340,2215),(1562,2599),(3504,1333)]),
    'Zuo_NW': (913,1,[(830,1853),(1163,2400),(3160,1650)]),
    'Zuo_SW': (913,3,[(724,1978),(1109,2462),(3494,1648)]),
    'Zuo_SE': (913,6,[(1296,1982),(1515,2467),(3254,1327)]),
    'Zuo_NE': (913,7,[(1324,1923),(1527,2438),(3133,1327)]),
    'Glass_inner_E': (None,None,[(2289,2631),(2217,2810),(3579,1067)]),
    'Glass_end_E': (None,None,[(2450,2632),(2323,2812),(3539,1029)]),
    'Glass_inner_W': (None,None,[(1593,2624),(1757,2806),(3778,1257)])}

# 4K 机位补充控制。每条为 (名称，像点，近似权重尺度 px，是否用于候选拟合)。
# 原 entry.joint() 的两个机位不使用这些点。保留 GateDec 的逸夫楼和东侧近景
# 楼角，只用中远景改善透视。不能用 Inscription 的同一角点再宣称独立核准楼高。
TARGETS = [
    [('Yifu_SW',(1479,574),22,True), ('Yifu_SE',(1886,491),22,True),
     ('Yifu_NE',(3389,795),17,True), ('International_NE',(1015,801),30,False)],
    [('Yifu_SE',(264,467),20,False), ('Yifu_NE',(925,401),14,False),
     ('panNW',(2916,385),20,False), ('panSW',(3626,438),20,False),
     ('teach1SE',(1119,363),20,True), ('eastSW',(2721,318),24,True),
     ('libSW',(1444,282),12,True), ('libSE',(2378,279),12,True),
     ('Room28NW',(2784,106),15,True), ('Room29NW',(3116,105),15,True),
     ('Room30NW',(3453,103),15,True)]]
# north/check.py --target-pad 74 的北檐解，仍受楼座及场坪先验影响。
TOWERS = [(142.20,281.02,64.18),(215.10,282.33,63.64),(285.05,288.62,63.33)]

# 在两个 4K 机位均可辨的留出点。杆纹周期性强，另检验向东错一个周期。
STEREO = {
    'wash_2': ((654,1564),(1765,2053)),
    'wash_3': ((1518,1589),(2198,2053)),
    'wash_4': ((2964,1614),(2630,2053)),
    'pole_W_upper': ((1037,803),(269,1041)),
    'pole_W_tip': ((1043,725),(267,1005)),
    'boom_1': ((46,1442),(458,1809.7)), 'boom_2': ((71,1442),(490,1809.7)),
    'boom_3': ((97,1441),(522,1809.7)), 'boom_4': ((122,1441),(554,1809.7))}

# 单幅 GateDec 落点。第三个数字为假定的局部 Z，包含道路缓坡或物件自身高，
# 取 grid10–12 南门近似地形。单目落点不证明地面高度。围栏按脚座，截断端为
# 画面边界。两侧斑马线依次北排两端、南排两端，其间另有五排横纹。
MONO = {
    'turnstiles_W_front': [(131,1894,0),(205,1894,0),(299,1894,0),(391,1894,0)],
    'turnstiles_E_front': [(3518,1880,0),(3625,1880,0),(3719,1880,0),(3784,1880,0)],
    'splitter_W': [(431,1894,0),(483,1820,0)],
    'splitter_E': [(3485,1880,0),(3424,1810,0)],
    'boom_W': [(427,1809,.91),(921,1809,.91)],
    'boom_E': [(2988,1752,.91),(3445,1751,.91)],
    'bumps_W': [(264,2077,.035),(746,2077,.035),(552,1783,.035),
                (931,1783,.035),(627,1703,.035),(972,1703,.035)],
    'bump_E': [(2908,1664,.035),(3303,1664,.035)],
    'bumps_pedestrian_WE': [(120,1950,.04),(341,1950,.04),(3632,1939,.04),(3837,1939,.04)],
    'rails_W': [(151,1774,.02),(451,1543,.08),(477,1804,.02),
                (682,1598,.05),(715,1806,.02),(878,1597,.05)],
    'rails_E_clipped': [(3100,1933,.035),(3260,2160,.035),(3287,1896,.035),
                        (3515,2160,.035),(3525,1896,.035),(3812,2160,.035)],
    'rail_E': [(3455,1807,.035),(3224,1558,.035)],
    'divider_W': [(1029,1289,.55),(1255,1032,1.22)],
    'zebra_W': [(199,1384,.395),(486,1384,.395),(246,1467,.18),(557,1467,.18)],
    'zebra_E': [(3427,1361,.419),(3708,1361,.419),(3351,1448,.219),(3655,1448,.219)],
    'entry_lawn': [(1002,1690,.16),(1190,1475,.16),(1800,1455,.16)],
    'central_lawn': [(1368,1130,.91),(2502,1130,.95)],
    'display': [(1715,1016,1.10),(2144,1016,1.10),(1715,980,2.25),(2144,980,2.25)]}
# GateDec 两侧路缘亮线。原图 831 ≤ v < 1354 行，最大化沿线截断去色亮度均值
# clip(gray−0.9*(maxRGB−minRGB),0,180)，在交叉口 ±40 px、斜率绝对值
# 0.89–1.09 内搜寻。采样同一行，避免两侧的纵向位置差混入路宽。
EDGE_ROWS = [(1356,.53),(1230,.83),(1120,1.14),(1030,1.26),(927,1.36),(873,1.54)]
for side, x, slope in [('W',859,-.98875),('E',3039,1.07625)]:
    MONO['edge_'+side] = [(x+slope*(v-1356),v,z) for v,z in EDGE_ROWS]
POLES = {
    'street_W': ((326,1485,.26),(269,1041)), 'street_E': ((3581,1468,.30),(3635,1023)),
    'mall_W': ((1407,1111,1.05),(1405,968)), 'mall_E': ((2467,1113,1.1),(2472,967))}


def basis(angle):
    c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
    return np.array([[c,s,0],[-s,c,0],[0,0,1]])


def xyz(local):
    return np.asarray(local)@basis(9.88)+ORIGIN


def south(p):
    return (np.asarray(p)-ORIGIN)@basis(9.88).T


def rounded(p):
    return np.round(np.asarray(p), 4).tolist()


def frame_tie(block, q):
    stones = entry.model(q)
    pts = np.vstack([stones['ft'],stones['back']])
    def residual(p):
        pos = xyz(pts@basis(p[3])*p[4]+p[:3])
        return np.concatenate([(block.project(i,pos)/.3-uv).ravel()
                               for i,uv in zip(OLD, STONES, strict=True)])
    init = [0.,0.,0.,0.,1.]
    fit = least_squares(residual, init, loss='soft_l1')
    shift = least_squares(lambda x: residual(np.r_[x,0.,1.]), init[:3], loss='soft_l1')
    return fit.x, np.r_[shift.x,0.,1.], np.sqrt(np.mean(fit.fun**2))


def old_local(p, tie):
    return (south(p)-tie[:3])@basis(tie[3]).T/tie[4]


def buildings(block, tie, shift):
    data = vectors.project(json.loads((SURVEY/'xianlin.geojson').read_text(encoding='utf8')))
    plans = {row['id']:row for row in data['items']}
    report, pts = {}, {}
    for label, (way, idx, uv) in ROOFS.items():
        p, err = block.free_point(dict(zip(OLD,np.array(uv)*.3,strict=True)))
        point = pts[label] = old_local(p,tie)
        row = report[label] = dict(local=rounded(point), local_shift_only=rounded(old_local(p,shift)),
                                    closure_px=rounded(err/.3), max_px=float(np.max(np.linalg.norm(err/.3,axis=1))))
        if way:
            code = 'w187964'+str(way)
            plan = plans[code]
            corner = plan['geometry']['coordinates'][0][idx]
            # 五层和四层的初版统一层高仅作对照，不能代表实测。
            top = -3.18+3.96*int(plan['tags']['building:levels'])+.51
            approx = south([*corner,top])
            row.update(osm=code, corner=idx, local_plan=rounded(approx),
                       delta=rounded(point-approx), above_pad_m=round(float(xyz(point)[2]+3.18),3))
    manual, _ = bundle.read_marks()
    for label in ['panNW','panSW','teach1SE','eastSW','libSW','libSE']:
        pts[label] = old_local(block.free_point(manual[label])[0],tie)
    for i,p in enumerate(TOWERS,28):
        pts[f'Room{i}NW'] = south(p)
    # w187964919 西连体楼面隐于阴影。固定 OSM 轮廓相对校门的经验平移，
    # 用 XL_01、02 中仅可辨认的南北水平边反求屋顶局部高，第三景受前楼遮挡。
    link = np.array(plans['w187964919']['geometry']['coordinates'][0][:4])
    base = south(np.column_stack((link,np.zeros(len(link)))))
    def line_fit(dy):
        def residual(height):
            trial = base+[-2.4,4.8+dy,0.]
            trial[:,2] = height[0]
            p = xyz(trial@basis(tie[3])*tie[4]+tie[:3])
            lines = np.array([p[[0,3]].mean(axis=0),p[[1,2]].mean(axis=0)])
            return np.concatenate([block.project(i,lines)[:,1]/.3-vv
                                   for i,vv in enumerate([(1917.,1956.),(2450.,2469.)])])
        return least_squares(residual,[12.])
    result = line_fit(0.)
    report['west_link_lines'] = dict(osm='w187964919', local_z=rounded(result.x[0]),
        residual_px=rounded(result.fun), local_z_if_y_minus_plus_1m=rounded([line_fit(d).x[0] for d in (-1.,1.)]))
    return pts, report


def alternative(q, pts, index):
    us = np.array([pts[name] for name, *_ in TARGETS[index]])
    uv = np.array([u for _,u,_,_ in TARGETS[index]])
    weights = np.array([1./sig if use else 0. for _,_,sig,use in TARGETS[index]])
    fixed = q[:23].copy()
    first = 9+7*index
    n = 2*sum(len(v) for v in entry.survey[0].values())
    def wall(view, norm=True):
        fixed[first:first+7] = view
        errors = entry.residual(fixed,norm=norm,prior=False)
        return errors[:n] if index == 0 else errors[n:]
    def residual(view):
        return np.r_[wall(view), ((entry.project(view,us)-uv)*weights[:,None]).ravel()]
    base = q[first:first+7]
    alt = least_squares(residual,base,x_scale='jac').x
    def checks(view):
        diff = entry.project(view,us)-uv
        return dict(view=rounded(view), wall_component_rms_px=float(np.mean(wall(view,False)**2)**.5),
                    errors_px={row[0]:rounded(d) for row,d in zip(TARGETS[index],diff,strict=True)})
    return alt, dict(entry=checks(base), candidate=checks(alt),
                     control_names=[row[0] for row in TARGETS[index] if row[-1]],
                     holdout_names=[row[0] for row in TARGETS[index] if not row[-1]])


def rays(view, uv):
    _, f, rot = entry.camera(view)
    xy = (np.atleast_2d(uv)-np.array(SIZE)*.5)/f
    return np.column_stack((xy,np.ones(len(xy))))@rot


def on_plane(view, uv, z):
    d = rays(view,uv)
    depth = (z-view[2])/d[:,2]
    if np.any(depth <= 0):
        raise ValueError('Intersection behind camera')
    return view[:3]+d*depth[:,None]


def stereo(views, pairs):
    obs = np.array(list(pairs.values())).swapaxes(0,1)
    directions = np.stack([rays(view,uv) for view,uv in zip(views,obs,strict=True)])
    directions /= np.linalg.norm(directions,axis=2,keepdims=True)
    m = np.eye(3)-directions[...,None]*directions[...,None,:]
    rhs = np.einsum('snij,sj->ni',m,np.stack([v[:3] for v in views]))
    p = np.linalg.solve(m.sum(axis=0),rhs[...,None])[...,0]
    err = np.stack([entry.project(v,p) for v in views])-obs
    return {name:dict(local=rounded(pt), error_001_003_px=rounded(diff))
            for name,pt,diff in zip(pairs,p,err.swapaxes(0,1),strict=True)}


def apron(view):
    samples = {}
    for label,obs in MONO.items():
        uv = np.array(obs)[:,:2]
        z = np.array(obs)[:,2]
        local = on_plane(view,uv,z)
        raised = on_plane(view,uv,z+.20)
        samples[label] = dict(local=rounded(local), xy_shift_if_z_plus_20cm=rounded((raised-local)[:,:2]))
    for label,(base,tip) in POLES.items():
        foot = on_plane(view,base[:2],base[2])[0]
        def err(h):
            return entry.project(view,[foot+[0,0,h[0]]])[0]-tip
        fit = least_squares(err,[6.])
        samples[label] = dict(local_base=rounded(foot), above_base_m=rounded(fit.x[0]),
                              vertical_fit_px=rounded(fit.fun))
    def span(flat):
        def line(side):
            obs = np.array(MONO['edge_'+side])
            return on_plane(view,obs[:,:2],.53 if flat else obs[:,2])
        w,e = line('W'),line('E')
        return rounded(np.column_stack(((e[:,1]+w[:,1])*.5,e[:,0]-w[:,0])))
    samples['street_y_outer_span_m'] = dict(grade=span(False),flat_z_0_53=span(True))
    return samples


def camera(view, local):
    centre, f, rot = entry.camera(view)
    pose = dict(eye=xyz(centre).tolist(), aim=xyz(centre+rot[2]*np.linalg.norm(centre)).tolist(),
                lens=f*36./SIZE[0], aspect=16/9, roll_rad=view[6], mood='day')
    expected = list(zip(xyz(local).tolist(),entry.project(view,local).tolist(),strict=True))
    return pose, expected


def run(dst):
    dst.mkdir(parents=True,exist_ok=False)
    q = entry.joint()
    block = bundle.solve()
    tie,shift,rms = frame_tie(block,q)
    pts,roofs = buildings(block,tie,shift)
    original = [q[9:16],q[16:23]]
    views,checks,cameras,tests = [],{},{},{}
    for i,key in enumerate(('InscriptionCheck','GateDecCheck')):
        alt,checks[key] = alternative(q,pts,i)
        views.append(alt)
        targets = np.array([pts[name] for name,*_ in TARGETS[i]])
        controls = np.vstack([entry.model(q)['ft'],targets])
        cameras[key],tests[key] = camera(alt,controls)

    # 交叉检验周期性误配。西闸若错配一条红纹会改变杆高并放大投影差。
    shifted = {k:(u,(v[0]+32,v[1])) for k,(u,v) in STEREO.items() if k.startswith('boom')}
    evidence = {}
    for name, cams in [('entry',original),('candidate',views)]:
        evidence[name] = dict(stereo=stereo(cams,STEREO), wrong_period=stereo(cams,shifted),
                              monocular=apron(cams[1]))
    report = dict(credit='2021 航拍读数 © 西安兵马俑 · CC BY-SA 4.0；底图 © OpenStreetMap contributors · ODbL 1.0，见 README.md。2026 南京大学仙林初雪视频，只含数值观察。',
                  datum='SOUTH 米制。地面假定 Z 有误差，2021 建筑相对 gate_south 平台。候选机位仅用于复核。',
                  source_2021_frames=[1,2,8], frame_tie_xyz_yaw_scale=rounded(tie),
                  frame_tie_rms_raw_px=rms, roofs=roofs, checks=checks,
                  surface=evidence, source_2026_size=SIZE)
    if rms>2. or abs(tie[4]-1.)>.05:
        raise ArithmeticError('Gate alignment no longer agrees with observations')
    for filename,obj in [('report',report),('cameras',cameras),('projection',tests)]:
        with (dst/(filename+'.json')).open('x',encoding='utf8') as f:
            json.dump(obj,f,ensure_ascii=False,allow_nan=False,indent=1)
            f.write('\n')
    print('2021 stone alignment: %.3f raw px per component'%rms)
    print('Local heights (m):', {k:v['local'][2] for k,v in roofs.items() if 'local' in v})
    print('Gate holdouts:',evidence['candidate']['stereo']['boom_1'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dst',type=Path)
    run(parser.parse_args().dst)

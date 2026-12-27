"""Small multi-view resection for the Xiangxuehai water garden.

Pixels are our measurements, not satellite ground truth. C5 is a single cube
camera with three active faces. Captures C3/C5/C6 are referenced to 1024px,
the snow note to 400x286 and the December aerial to 3840x2160. OSM control
© OpenStreetMap contributors, ODbL. See the adjacent README for provenance.
"""
from math import cos, radians, sin
import numpy as np
from scipy.optimize import least_squares, linear_sum_assignment


def axes(cam, side):
    # Local camera basis, +U right, +V down, +W forward.
    a, b, c = map(radians, cam[3:6])
    x = np.array([cos(a), -sin(a), 0.])
    y = np.array([-sin(a)*sin(b), -cos(a)*sin(b), cos(b)])
    z = np.array([sin(a)*cos(b), cos(a)*cos(b), sin(b)])
    u, v = x*cos(c)+y*sin(c), x*sin(c)-y*cos(c)
    if side=='L':
        return np.array([z, v, -u])
    if side=='D':
        return np.array([u, -z, v])
    return np.array([u, v, z])


def project(p, cam, side):
    cx, cy = {'A': (1920, 1080), 'N': (200, 143)}.get(side, (512, 512))
    rays = (np.array(p)-cam[:3]) @ axes(cam, side).T
    return rays[..., :2]*cam[6]/rays[..., 2:3]+(cx, cy)


init = np.array([[-601,553,21,-17.5,0,0,512],
               [-609,653,23,167,0,0,512],
               [-600,528,45,-43,-34,0,2970],
               [-645,576,65,-14,-90,0,430]],float)
sigma = np.array([[10,10,5,.5,.16,.08,.1],[15,15,7,4,.22,.12,.1],[30,30,15,15,15,.6,500],[15,15,24,6,1.,.1,100]],float)
# Mean position, XYZ scale (metres) and (u,v,scale) per capture.
pts = {
# Control: survey outline of chemistry, southern edge of its northern block and lab.
'cNE':  ([-631.3,547.5,13.15],[1.,1.,1.2],dict(L=(447,655,2.5),B=(678.3,600.9,2.0),A=(445,759,53))),
'cBase':([-631.3,547.5,-2.84],[1.,1.,.45],dict(L=(447,920,16),B=(678.3,690,3),A=(660,1442,49))),
'cSE': ([-624.84,527.1,13.15],[1.6,1.6,1.2],dict(L=(93,655,3),B=(640.5,585,1.8))),
'cNW': ([-655,540,13.15],[2.5,2.5,1.2],dict(L=(475,594,3),B=(786,599,2))),
'cSW': ([-648.54,519.6,13.15],[3.2,3.2,1.2],dict(L=(270,594,3),B=(728,583,2.6))),
'labNE':([-693.5,580.9,21.9],[1.6,1.6,1.9],dict(L=(776,513,4))),
# green chevron / median start tip
'median':([-597.95,615,-.2],[1.85,2.2,1.1],dict(F=(675,743,5))),
'medS': ([-594,576,.0],[2.,6.,1.1],dict(D=(806,160,12),B=(430,725,6))),
# note image geometry and estimated z
'terrSW':([-644,580,-2.4],[18,18,.38],dict(N=(174,91,2),L=(950,874,7),A=(1850,792,9))),
'terrSE':([-634,580,-2.4],[18,18,.38],dict(N=(232,91,2),F=(78,919,7),A=(2094,928,10),B=(791,822,4))),
'hallW':([-641,584,2.5],[18,18,.43],dict(N=(191,55,2),A=(2063,611,6),B=(911,808,9))),
'hallE':([-636,585,2.5],[18,18,.43],dict(N=(214,55,2),A=(2154,661,6),F=(89,800,4))),
'tip':([-619,583,3.12],[18,18,.98],dict(N=(348,65,3),A=(2757,918,5),F=(366,757,3),B=(642,757,4))),
'west':([-665,565,2.7],[18,18,.98],dict(N=(69,146,4),A=(1241,482,7),L=(735,701,3),B=(928.5,718,3))),
'ridgeS':([-622,553,1.9],[18,18,.64],dict(N=(304,207,2),A=(1820,1350,10),D=(146.8,181.1,2),B=(630.5,717.5,2))),
'ridgeN':([-626,551,1.9],[18,18,.64],dict(N=(295,192,2),A=(1852,1291,7),D=(121,141.6,2),B=(641.3,722,2))),
'porch':([-659,547,1.66],[18,18,.7],dict(N=(39,244,3),A=(620,617,19),L=(572,692,8),B=(862,679,5))),
'kinkW':([-665,578,1.0],[18,18,.4],dict(N=(78,106,3),L=(798,732,5),A=(1445,501,8),B=(978,769,5))),
'kinkE':([-630,584,1.0],[18,18,.4],dict(N=(254,57,2),F=(184,817,5),A=(2340,801,7))),
'eDoor':([-629,595,1.56],[18,18,.5],dict(N=(273,35,4),F=(250,790,6),A=(2524,801,9))),
'shut':([-662,599,1.8],[18,18,.77],dict(F=(43,715,7),A=(2109,329,49))),
}
pts['jettyE']=([-650,554,-2.5],[12,12,.4],dict(N=(164,197,2),B=(786,744,3)))
pts['jettyW']=([-656,551,-2.5],[12,12,.4],dict(N=(130,197,2),B=(825,743,3)))
pts['peak2']=([-659,586,1.1],[15,15,.48],dict(N=(96,79,3),L=(849,737,5),A=(1576,493,9)))
pts['southB']=([-623,557,-2.4],[12,12,.42],dict(D=(106,295,3),A=(1618,1479,9),N=(277,217,2)))
pts['endB']=([-618,565,-2.4],[12,12,.42],dict(D=(284,136,4),A=(2143,1486,20),N=(322,172,4)))


INDEX = {'F':0, 'L':0, 'D':0, 'B':1, 'A':2, 'N':3}


def views():
    for tag, index in INDEX.items():
        names = [k for k, (_, _, marks) in pts.items() if tag in marks]
        obs = np.array([pts[k][2][tag] for k in names])
        yield tag, index, names, obs


def solve():
    start = np.r_[init.ravel(), np.array([q[0] for q in pts.values()]).ravel()]
    scale = np.r_[sigma.ravel(), np.array([q[1] for q in pts.values()]).ravel()]
    groups = list(views())

    def unpack(v):
        return v[:28].reshape(4, 7), dict(zip(pts, v[28:].reshape(-1, 3)))

    def errors(v):
        cams, points = unpack(v)
        e = list((v-start)/scale)
        for k, j, names, obs in groups:
            predicted = project([points[name] for name in names], cams[j], k)
            e.extend(((predicted-obs[:, :2])/obs[:, 2:]).ravel())
        # Soft priors: the red box is rectangular and the eaves are level.
        c = points['cNE']
        d, w = c-points['cSE'], points['cNW']-c
        e.extend((c-points['cBase'])[:2]/.06)
        e.extend((points['cSW']-points['cSE']-w)/.12)
        e.extend([d[2]/.1, w[2]/.1, (d@w)/1.6, (d[0]/d[1]+.317)/.012])
        for a, b in [('terrSE', 'terrSW'), ('hallW', 'hallE'), ('ridgeN', 'ridgeS'),
                     ('kinkW', 'kinkE')]:
            e.append((points[a][2]-points[b][2])/.06)
        return np.array(e)

    result = least_squares(errors, start, loss='soft_l1', f_scale=1.8, x_scale='jac', max_nfev=105)
    if not result.success:
        raise RuntimeError(result.message)
    cams, points = unpack(result.x)
    metrics = {}
    for k, j, names, obs in groups:
        predicted = project([points[name] for name in names], cams[j], k)
        delta = np.linalg.norm(predicted-obs[:, :2], axis=1)
        metrics[k] = {'n': len(delta), 'rms_px': float(np.sqrt(np.mean(delta**2))),
                      'median_px': float(np.median(delta)), 'max_px': float(delta.max()),
                      'worst': names[int(delta.argmax())]}
    rows = [('cSE',242,546), ('cNE',300,536), ('cSW',58,546), ('tip',443,568),
            ('ridgeN',408,601), ('hallE',358,582), ('shut',322,570)]
    def residual3(v):
        c = np.r_[v, 0., 0., 512.]
        d = project([points[k] for k, _, _ in rows], c, 'F')-[[u, w] for _, u, w in rows]
        return np.r_[(v-[-576.5,471.,17.,-16.5])/[2.8,3.5,2.5,1.2], d.flatten()/3.2]
    third = least_squares(residual3, [-576, 471, 17, -16.5])
    scores = match_eaves(cams, points['tip'])
    return {'C5_C6_A_N': cams.tolist(), 'C3': third.x.tolist(), 'residuals': metrics,
            'points': {k: v.tolist() for k, v in points.items()}, 'east_finial': scores}


def match_eaves(cams, centre):
    """Same visible tips and priors for each number of sides. Missing tips are free."""
    clicks = {'A': np.array([(2640,921),(2813,923),(2870,1031),(2748,1120),(2603,1008)]),
              'F': np.array([(1333,445),(1687,415),(1383,544),(1594,536)])/4.125+[0.,685.],
              'N': np.array([(345,48),(329,65),(340,86),(367,84),(367,55)])}
    # Map the approximate point of the finial to the same physical axes as the eaves.
    scores = {}
    for n in (5, 6):
        def loss(v):
            x, y, z, r, a = v
            theta = a+np.arange(n)*2*np.pi/n
            corners = np.column_stack([x+r*np.cos(theta), y+r*np.sin(theta), np.full(n, z)])
            out = [(x-centre[0])/.42, (y-centre[1])/.42, (r-3.)/.45, z-2.7]
            for k, true in clicks.items():
                pred = project(corners, cams[INDEX[k]], k)
                _, idx = linear_sum_assignment(np.linalg.norm(pred[None]-true[:, None], axis=2))
                out.extend(((pred[idx]-true)/{'A':7., 'F':3., 'N':4.}[k]).ravel())
            return np.array(out)
        fits = [least_squares(loss, [*centre[:2], 3., 3.5, a]) for a in np.arange(0., 1.31, .15)]
        best = min(fits, key=lambda v: v.cost)
        scores[str(n)] = {'cost': float(best.cost), 'xyz_radius_angle_rad': best.x.tolist()}
    return scores


# Resection of raw013/014 against the lake room only. The solution on this
# nearly planar register is especially weak in focal length and camera range.
# Markers are plaque corners, two strips of seal script and the sill line.
DOOR = [
    ((-1.815,-2.146,.826), (1433,1851), (498,1794)),
    ((1.815,-2.146,.826), (2474,1839), (3174,1758)),
    ((-1.815,-2.146,2.603), (1431,1101), (504,519)),
    ((1.815,-2.146,2.603), (2464,1022), (3171,524)),
    ((-1.0085,-2.302,2.523), (1642,1096), (1146,549)),
    ((1.0085,-2.302,2.523), (2196,1056), (2576,545)),
    ((-1.566,-2.016,.971), (1505,1796), (616,1687)),
    ((1.566,-2.016,.971), (2390,1781), (3032,1677)),
    ((-2.78,-2.058,.707), (1089,1901), None),
    ((2.78,-2.058,.707), (2855,1876), None),
    ((-2.78,-2.029,2.686), (1084,1150), None),
    ((2.78,-2.029,2.686), (2834,952), None),
]


def door_fit(oblique=True):
    j = 1 if oblique else 2
    picks = [p for p in DOOR if p[j]]
    p = np.array([k[0] for k in picks])
    image = np.array([k[j] for k in picks])
    initial = np.array([21.73,-22.918,1.089,-47.,2.,0.,11700.] if oblique else
                       [-.18,-13.,2.,0.,-1.,0.,7440.])
    # The low oblique view is from the east bank. A free XYZ solution
    # places the optic behind the upper bridge rail. Keep height plausible.
    widths = [1.8,1.8,.183,6.,4.,.16,2900.] if oblique else [5.,5.,.7,6.,4.,.16,2900.]
    def error(v):
        delta = project(p, v, 'A')-image
        return np.r_[delta.ravel()/32., (v-initial)/widths]
    opt = least_squares(error, initial, loss='soft_l1', x_scale='jac')
    delta = np.linalg.norm(project(p, opt.x, 'A')-image, axis=1)
    return {'local_camera': opt.x.tolist(), 'n': len(p),
            'rms_px': float(np.mean(delta**2)**.5), 'median_px': float(np.median(delta))}


def skiff(fit, datum):
    """Reproject the boat's end walls and roof to two different cube views.

    The 'F' and 'B' crop centres below are origins inside the 4,224 px tiles.
    3F sees the south end, 5B the north end. The height of the water is
    inherited from the terrain; it is not common between photo and survey.
    """
    from mesh import xy, pose
    first = np.r_[fit['C3'], 0., 0., 512.]
    other = np.array(fit['C5_C6_A_N'][0])
    other[3] += 180.
    other[4:6] *= -1.
    views = [
        ('3F', first, (185., 553.), dict(sw=(309,759), se=(413,759), ne=(557,657),
         wSW=(327,518), wSE=(509,522), wNW=(422,454), wNE=(613,455),
         step=(534,616), sl=(319,645), sr=(439,647))),
        ('5B', other, (744.,710.), dict(nw=(619,1070), ne=(408,1058), se=(188,683),
         wSW=(531,542), wSE=(185,528), wNW=(772,798), wNE=(364,779),
         step=(347,873), jamb=(511,964), sl=(407,572), sr=(205,562)))]
    prior = np.array([12.984,-57.64,-4.31,1.12,2.753,9.719,3.688,2.234,2.39,3.30,1.37,2.64,1.405])
    sigma = np.array([1.9,2.2,5.,.172,.25,1.25,.46,.36,.37,.62,.26,.34,.264])

    def model(v):
        x,y,a,z,w,d,h,ex,ey,c,wall,porch,pw = v
        profile = {
            'sw':(-w/2,-d/2,0.),'se':(w/2,-d/2,0.),'nw':(-w/2,d/2,0.),'ne':(w/2,d/2,0.),
            'step':(w/2,c,wall),'jamb':(0.,d/2,wall),
            'wSW':(-ex,c-ey,h),'wSE':(ex,c-ey,h),'wNW':(-ex,c+ey,h),'wNE':(ex,c+ey,h),
            'sl':(-pw,1.-d/2,porch),'sr':(pw,1.-d/2,porch)}
        frame = pose((-641.,573.,17.7), x, y, a)
        return {k: np.array([*xy(frame, u, v),datum+z+t]) for k,(u,v,t) in profile.items()}

    def residuals(v):
        pred = model(v)
        for name, cam, crop, measurements in views:
            for k,q in measurements.items():
                delta = (project(pred[k], cam, 'F')-crop)*4.125-q
                yield name, delta, (24. if name=='3F' or k in ('step','sl','sr') else 13.)

    def loss(v):
        out = list((v-prior)/sigma)
        for name, delta, spread in residuals(v):
            out.extend(delta/spread)
        return np.array(out)

    result = least_squares(loss, prior, loss='soft_l1')
    if not result.success:
        raise RuntimeError(result.message)
    def errors(p):
        return {key: float(np.sqrt(np.mean([d@d for name,d,_ in residuals(p) if name==key])))
                for key in ('3F','5B')}
    return {
        'datum':datum,
        'profile_order':'x,y,yaw_deg,deck_z,width,length,wing_above_deck,roof_w_half,roof_d_half,roof_y,window_z,porch_z,porch_half',
        'measured':result.x.tolist(), 'rms_px_4224':errors(result.x),
        'control_count': {name:len(points) for name,_,_,points in views}}


def register(fit, water):
    """Compare the *chosen design stations* with the latent bundle points.

    A point can lie on a notional roof intersection rather than a vertex of
    a moulding. Neither these distances nor the fit residuals are a survey.
    """
    from mesh import xy
    from banks import ORIGIN
    from architecture import BRIDGE, WEST, EAST, HALL, CHAIN
    from math import hypot

    hx, hy = HALL
    # Plan control elevations in metres relative to the still water.
    landmarks = {
        'terrSW':(hx+.03-9.61/2, hy-.74-8.75/2, 1.502-.16),
        'terrSE':(hx+.03+9.61/2, hy-.74-8.75/2, 1.502-.16),
        'hallW':(hx-1.841, hy, 1.502+3.058+1.509),
        'hallE':(hx+1.841, hy, 1.502+3.058+1.509),
        'west':(*WEST, 1.522+3.094+1.934+.045+.802),
        'tip':(*EAST, 1.817+4.16+2.45+.045+1.257),
        'ridgeN':(*xy(BRIDGE, -1.001, .0), 1.311+2.74+1.141+.097+.058),
        'ridgeS':(*xy(BRIDGE,  1.001, .0), 1.311+2.74+1.141+.097+.058),
        'endB':(*xy(BRIDGE, -.772, 6.19), 1.311),
        'kinkW':(*CHAIN[3], 1.508+2.899+.68),
        'kinkE':(*CHAIN[9], 1.508+2.899+.68),
        'eDoor':(*CHAIN[10], 1.508+2.899+.68),
        'jettyE':(-9.11+5.883/2, -10.84+3.419/2, 1.114),
        'jettyW':(-9.11-5.883/2, -10.84+3.419/2, 1.114)}
    records = {}
    for name, (x,y,z) in landmarks.items():
        site = np.array([*xy(ORIGIN,x,y), water+z])
        delta = site-fit['points'][name]
        record = {'xyz_m':site.tolist(), 'dxy_m':float(hypot(*delta[:2])), 'dz_m':float(delta[2])}
        for tag, index in INDEX.items():
            if tag not in pts[name][2]:
                continue
            mark = pts[name][2][tag]
            cam = np.array(fit['C5_C6_A_N'][index])
            d = project(site, cam, tag)-mark[:2]
            record[tag+'_delta_px'] = float(hypot(*d))
        records[name] = record
    def rms(key):
        values = [row[key] for row in records.values() if key in row]
        return {'count':len(values), 'rms':float(np.mean(np.square(values))**.5),
                'max_abs':float(np.max(np.abs(values)))}
    return {'stations':records, 'dxy_m':rms('dxy_m'), 'dz_m':rms('dz_m'),
            'aerial_pixels':rms('A_delta_px'), 'plan_pixels':rms('N_delta_px')}


def historic():
    """Reframe an independent April broadcast at 996 x 560.

    Establish a perspective on the low terrace and doorway; reserve the
    raised roof ends for a separate check of the silhouette.
    """
    observations = [
        ((-4.69,-5.03,-.16),(55,375),6.),
        ((4.75,-5.03,-.16),(676,453),6.),
        ((-4.69,-5.03,.792),(62,297),6.),
        ((4.75,-5.03,.792),(674,373),6.),
        ((-2.934,-2.05,.0),(267,313),9.),
        ((2.934,-2.05,.0),(590,352),9.),
        ((-1.815,-2.146,.826),(332,263),5.),
        ((1.815,-2.146,.826),(513,278),5.),
        ((-1.815,-2.146,2.603),(332,181),5.),
        ((1.815,-2.146,2.603),(513,190),5.)]
    # The opposite tip is cropped by the station graphic. Both right
    # tips are in the clear. Compare to the raised end of each ridge.
    unseen = [
        ((4.115,-3.482,4.393),(668,44)),
        ((4.115,3.482,4.393),(705,85))]
    def projected(cam, xyz):
        q = (np.array(xyz)-cam[:3]) @ axes(cam,'F').T
        return q[..., :2]*cam[6]/q[..., 2:3]+(498.,280.)
    def differences(cam, rows):
        return projected(cam,[row[0] for row in rows])-[row[1] for row in rows]
    prior = np.array([6.1,-18.6,5.57,-17.1,-11.41,0.,1006.])
    scale = np.array([3.,5.,1.2,8.,7.,1.5,440.])
    def loss(cam):
        w = np.array([row[2] for row in observations])
        return np.r_[(cam-prior)/scale,(differences(cam,observations)/w[:,None]).ravel()]
    result = least_squares(loss,prior,loss='soft_l1',x_scale='jac')
    if not result.success:
        raise RuntimeError(result.message)
    p = result.x
    return {'local_camera':p.tolist(), 'n':len(observations),
            'rms_px':float(np.mean(np.sum(differences(p,observations)**2,axis=1))**.5),
            'roof_unfitted_px':np.linalg.norm(differences(p,unseen),axis=1).tolist()}


def orchard(fit, datum):
    """Southern plum bower in 5-03 L, with six tips evident at 71.8 s in 357521."""
    from mesh import xy
    from banks import ORIGIN
    clicks = np.array([[709,268], [711,315], [866,357], [1023,351], [1004,297]])
    centre = np.array([859.,211.])
    camera = np.r_[fit['C3'],.0,.0,512.]

    def observed(seq):
        xyz = [(*xy(ORIGIN,u,v),datum+h) for u,v,h in seq]
        return (project(xyz,camera,'L')-[529.,610.])*4.125

    def pixels(v):
        x,y,z,a,r,h = v
        theta = a+np.arange(6)*np.pi/3
        predicted = observed([(x+r*cos(t),y+r*sin(t),z) for t in theta])
        cap = observed([(x,y,h)])[0]
        _,idx = linear_sum_assignment(np.linalg.norm(clicks[:,None]-predicted[None],axis=2))
        return np.vstack([predicted[idx]-clicks,cap-centre])

    def loss(v):
        x,y,z,a,r,h = v
        delta = pixels(v)
        return np.r_[delta[:5].ravel()/6.,delta[-1]/5.,(z-5.607)/.53,
                     (r-3.45)/.8,(h-7.15)/.6,((h-z)-1.773)/.34]

    fits = [least_squares(loss,[-19.,-86.,5.5,a,3.45,7.122]) for a in np.arange(0,1.21,.132)]
    best = min(fits,key=lambda result:result.cost)
    return {'xy_z_angle_rad_radius_peak':best.x.tolist(), 'n':6,
            'rms_px_4224':float(np.mean(np.sum(pixels(best.x)**2,axis=1))**.5)}

"""Three base camera estimates plus an optional shifted dusk view. Coordinates below are measurements on photo derivatives.
Fit on the roofline and stone massing, reserve door / plaque / stair edges for review.
"""
from math import cos,sin,radians,tan
from plan import HOLD

SOURCES = {
    'lake': dict(size=[1201,800],url='https://lib.nju.edu.cn/images/xianlin/DSCF0817.JPG',
                 guess=[109.,-72.,1.42,-.73,-.046,-.008,29.],
                 controls=[(62.8,-18.9,0,609,375),(62.8,-18.9,23.95,609,41),
                           (62.8,10,23.95,811,112),(62.8,34,23.95,918,154),
                           (62.8,10,13.8,811,215),(62.8,34,13.8,918,242),
                           (62.8,78.8,0,1052,367),(62.8,78.8,23.95,1049,203),
                           (62.8,-18.9,18.3,609,119),(62.8,-18.9,13.8,609,179),
                           (62.8,-18.9,9.3,609,239),(62.8,-18.9,4.8,609,303)],
                 check=dict(plaque=(*HOLD,517,136),door_east_n=(62.8,46.8,8.54,965,294),
                            door_east_s=(62.8,8.,4.05,801,318))),
    'front': dict(size=[960,720],url='https://commons.wikimedia.org/wiki/File:杜厦图书馆_-_panoramio.jpg',
                  guess=[-2.,-160.,1.62,-.006,.097,-.01,29.4],
                  controls=[(-69,-18.9,23.95,87,292),(-69,-18.9,0,83,444),
                            (-34.4,-18.9,23.95,293,294),(-25.55,-18.9,0,346,441),
                            (62.8,-18.9,23.95,873,304),(62.8,-18.9,0,876,446),
                            (-69,-18.9,18.3,84,325),(-69,-18.9,9.3,84,382)],
                  check=dict(plaque=(*HOLD,807,330),entry=(-4.75,-10.48,4.8,461,414),
                             canopy_w=(-18.6,-10.69,16.4,384,348),canopy_e=(8.6,-10.69,16.4,542,350))),
    'air': dict(size=[960,720],url='https://commons.wikimedia.org/wiki/File:南大仙林校区航拍20211219_09.jpg',
                guess=[-3.,-239.,130.,.035,-.387,-.011,26.5],
                controls=[(-69,-18.9,23.95,267,405),(-34.4,-18.9,23.95,367,403),
                          (62.8,-18.9,23.95,646,402),(-69,78.8,23.95,317,314),
                          (62.8,78.8,23.95,593,312),(62.8,10.,23.95,628,371),
                          (62.8,34.,23.95,615,349),(-69,34.85,23.95,296,347),
                          (62.8,-18.9,0,642,463),(-69,-18.9,0,273,464)],
                check=dict(step_sw=(-18.9,-37.25,0,410,492),step_se=(32.5,-37.25,0,563,492),
                           canopy_w=(-18.6,-10.69,16.4,409,415),canopy_e=(8.6,-10.69,16.4,488,414)))
}


SOURCES['dusk'] = dict(
    size=[1500,999],url='http://www.adinju.com/projectpost.php?id=90',
    guess=[109.,-61.15,1.1,-.90,0.,0.,24.,0.,.11],
    controls=[(62.8,-18.9,23.95,1061,213),(62.8,10,23.95,1236,348),
              (62.8,34,23.95,1315,411),(62.8,78.8,23.95,1411,486),
              (62.8,-18.9,18.3,1061,322),(62.8,-18.9,13.8,1061,407),
              (62.8,-18.9,9.3,1061,490),(62.8,-18.9,4.8,1061,577),
              (-69,-18.9,23.95,171,486),(-34.4,-18.9,23.95,278,452),
              (-18.6,-10.69,16.4,401,515),(8.6,-10.69,16.4,551,489)],
    check=dict(plaque=(*HOLD,894,349),entry=(-4.75,-10.48,4.8,472,601)))


from observation import INTERIORS
from visitor_control import VISITORS
SOURCES.update(INTERIORS)
SOURCES.update(VISITORS)


def fit(dense=False,film=False,visitors=False):
    import numpy as np
    from scipy.optimize import least_squares
    result = {}
    for key,ref in SOURCES.items():
        if key in VISITORS and not visitors:
            continue
        if key in INTERIORS and not film:
            continue
        if key=='dusk' and not dense:
            continue
        width,height = ref['size']
        pts = np.array(ref['controls']+list(ref['check'].values()))
        n = len(ref['controls'])
        def pixels(q):
            x,y,z,yaw,pitch,roll,lens=q[:7]
            sx,sy=q[7:] if key=='dusk' else (0.,0.)
            right = np.array([cos(yaw),-sin(yaw),0.])
            forward = np.array([sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)])
            up = np.cross(right,forward)
            offset = pts[:,:3]-[x,y,z]
            uv=offset@np.stack([right,up]).T/(offset@forward)[:,None]*lens*width/36
            return uv@np.array([[cos(roll),-sin(roll)],[-sin(roll),-cos(roll)]])+[width/2-sx*width,height/2+sy*width]
        def res(q):
            if key in INTERIORS or key in VISITORS:
                return np.r_[(pixels(q)[:n]-pts[:n,3:]).ravel(),
                             (q-ref['guess'])*ref['weights']]
            if key=='dusk':
                # Constrain local northing to the water side of the present map.
                # With free translation the foreground contains several metres of land.
                weights=[0,120.,9.,0,220.,230.,.32,48.,0]
                errors=pixels(q)-pts[:,3:]
                return np.r_[errors[:10].ravel(),errors[10:12].ravel()*.68,(q-ref['guess'])*weights]
            h = 0 if key=='air' else 9
            return np.r_[(pixels(q)[:n]-pts[:n,3:]).ravel(),(q[2]-ref['guess'][2])*h,
                         (q[6]-ref['guess'][6])*1.3]
        model = least_squares(res,ref['guess'],loss='soft_l1',f_scale=8. if key in INTERIORS or key in VISITORS else 2.)
        if not model.success:
            raise RuntimeError('Photo fit '+key)
        x,y,z,yaw,pitch,roll,lens=model.x[:7]
        uv=pixels(model.x)
        errors=uv-pts[:,3:]
        result[key]=dict(eye=[x,y,z],aim=[x+100*sin(yaw),y+100*cos(yaw),z+100*tan(pitch)],
                         roll=roll,lens=lens,size=ref['size'],url=ref['url'],
                         predicted=uv.round(4).tolist(),control_rms_px=float(np.sqrt((errors[:n]**2).sum()/n)),
                         reserved_px=dict(zip(ref['check'],errors[n:].round(3).tolist())))
        if key=='dusk':
            result[key].update(shift_x=float(model.x[7]),shift_y=float(model.x[8]))
    return result

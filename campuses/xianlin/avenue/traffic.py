"""Two staged, low-speed traversals of the avenues in the library shot."""
from pathlib import Path
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation
import shapely as sh

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent/'campus')]
import actions
from drape import Skin
from ground import Site, SOUTH, parser, write
from mesh import Mesh
from transit.build import car, bus, tyre

FPS = 24
KEYS = np.arange(1, 4513)
# East road, west road. U grows to the right, V towards Du Xia Library.
ANGLE = np.deg2rad(SOUTH[2])
BASIS = np.array([[np.cos(ANGLE), np.sin(ANGLE)], [-np.sin(ANGLE), np.cos(ANGLE)]])
LANES = {1: 'w99661844', -1: 'w448870015'}


def local(points):
    return (np.asarray(points)-SOUTH[:2]) @ BASIS.T


def world(uv):
    return np.asarray(uv) @ BASIS + SOUTH[:2]


def centre(site, side):
    p = local(sh.get_coordinates(site.geo[LANES[side]]))
    p = p[np.argsort(p[:,1])]
    return PchipInterpolator(p[:,1], p[:,0], extrapolate=False)


def split(side, folder):
    """Reproduce the library tyres and identify their exact vertices, no proximity cut."""
    shell, axle, template = Mesh(), Mesh(), Mesh()
    east = side > 0
    if east:
        bus(template, True)
        x = np.array([-1.861,1.142])
        track, radius, width = .908-.155*.57, .237, .155
    else:
        car(template, 1)
        x = np.array([-1.383,1.383])
        track, radius, width = .906-.163, .329, .202
    tire = Mesh()
    for k in (-1,1):
        tyre(axle, 0., k, track, radius, width, east)
        for a in x:
            tyre(tire, a, k, track, radius, width, east)
    axle.z0 = -radius
    xyz, f, mids, smooth = template.arrays()
    tv, tf, _, _ = tire.arrays()
    ids = {tuple(q) for q in tv}
    chosen = np.array([tuple(q) in ids for q in xyz])[f]
    mask = chosen.all(1)
    if len(tf) != mask.sum() or np.any(mask != chosen.any(1)):
        raise ValueError('The static vehicle wheel geometry has changed')
    used, new = np.unique(f[~mask], return_inverse=True)
    materials = np.asarray(list(template.mats))[mids[~mask]]
    remap = np.array([shell.id(k) for k in np.unique(materials)])
    shell.batch(remap[np.searchsorted(np.unique(materials),materials)], xyz[used],
                new.reshape(-1,3), smooth[~mask])
    name = 'ShuttleRun' if east else 'SaloonRun'
    shell.save(folder, name, 'Avenue', prototype=True)
    axle.save(folder, name+'_Axle', 'Avenue', prototype=True)
    return name, x, track, radius, xyz


def route(site, side):
    # Smooth launch, ease through pedestrian crossings, stop before the
    # transverse roads. These are shot timings, not observed campus traffic.
    f = centre(site, side)
    lo, hi = 38.62, 322.41
    distances = np.linspace(lo, hi, 1601)[::side]
    x = f(distances) + side*1.72
    path = world(np.column_stack((x, distances)))
    arc = np.r_[0., np.linalg.norm(np.diff(path,axis=0),axis=1).cumsum()]
    delay = np.ones_like(arc)
    for v in (71.45,128.03,149.68,202.51,264.77,286.11):
        delay += .355*np.exp(-.5*((distances-v)/4.18)**2)
    phase = np.r_[0., np.cumsum(np.diff(arc)*.5*(delay[1:]+delay[:-1]))]
    first, last = (654,2286) if side > 0 else (829,2515)
    t = np.clip((KEYS-first)/(last-first),0.,1.)
    # Trapezoidal speed with a half-cosine ramp at each end.
    r = .080
    ramp = lambda a: .5*(a-r*np.sin(np.pi*a/r)/np.pi)
    progress = np.where(t<r, ramp(t), np.where(t>1-r, 1-r-ramp(1-t), t-.5*r))/(1-r)
    q = np.interp(progress*phase[-1], phase, arc)
    spline = PchipInterpolator(arc,path)
    where = spline(q)
    ahead = actions.normalize(spline(q,1))
    return where, ahead


def trajectory(site, road, skin, side, folder):
    model, axles, track, radius, bounds = split(side, folder)
    name = 'AxisCar_E' if side>0 else 'AxisCar_W'
    p, d = route(site, side)
    left = np.column_stack([-d[:,1], d[:,0]])
    # Project four independent contact points into actual pavement triangles.
    feet = p[:,None,None] + d[:,None,None]*axles[None,:,None,None] + (
        left[:,None,None] * np.array([-track,track])[None,None,:,None])
    z = skin.height(feet[...,0],feet[...,1])
    if not np.isfinite(z).all():
        raise ValueError('A wheel left the modelled asphalt')
    centre_z = z.mean(axis=2)
    rise = (centre_z[:,1]-centre_z[:,0]) / np.diff(axles)[0]
    grade = (z[:,:,1]-z[:,:,0])/(2*track)
    fwd = actions.normalize(np.column_stack([d,rise]))
    up = actions.normalize(np.cross(fwd, np.column_stack([left,grade.mean(axis=1)])))
    rotation = np.stack([fwd,np.cross(up,fwd),up],axis=2)
    origin = np.column_stack([p,centre_z[:,0]-axles[0]*rise])
    pos = np.concatenate([rotation,origin[:,:,None]],axis=2)
    names = [name]
    templates = [model]
    part = [pos]
    offset = []
    for j, suffix in enumerate(('_Back','_Front')):
        axle_z = actions.normalize(np.cross(fwd, np.column_stack([left,grade[:,j]])))
        basis = np.stack([fwd,np.cross(axle_z,fwd),axle_z],axis=2)
        center = np.column_stack([feet[:,j].mean(1),centre_z[:,j]]) + radius*axle_z
        dist = np.r_[0., np.linalg.norm(np.diff(center,axis=0),axis=1).cumsum()]
        spin = Rotation.from_euler('y',dist[:,None]/radius).as_matrix()
        part.append(np.concatenate([basis@spin,center[:,:,None]],axis=2))
        names.append(name+suffix)
        templates.append(model+'_Axle')
        offset.append(abs(center-origin-axles[j]*fwd-radius*up).max())
    # The swept rectangle includes mirrors, with 5 cm of additional margin.
    edges = []
    for x in (bounds[:,0].min()-.05,bounds[:,0].max()+.05):
        for y in (bounds[:,1].min()-.05,bounds[:,1].max()+.05):
            edges.append(p+d*x+left*y)
    if not np.all(sh.contains_xy(road,*np.concatenate(edges).T)):
        raise ValueError('Vehicle envelope leaves road')
    speed = FPS*np.linalg.norm(np.diff(origin,axis=0),axis=1)
    if speed.max()>20./3.6 or max(offset)>.09:
        raise ValueError('Check speed and axle suspension')
    report = dict(road=LANES[side], template=model, max_kmh=float(speed.max()*3.6),
                  model_min=bounds.min(0).tolist(),model_max=bounds.max(0).tolist(),
                  max_axle_shift_mm=float(max(offset)*1000),
                  shots={str(k):np.round(local(p[k-1]),3).tolist() for k in (913,1420,1650,1820,2150)})
    return names, templates, part, report


def build(site, road, skin, folder):
    report = {}
    names, models, motions = [], [], []
    sh.prepare(road)
    for side in (1,-1):
        ids, tags, matrix, stats = trajectory(site,road,skin,side,folder/'models')
        names.extend(ids)
        models.extend(tags)
        motions.extend(matrix)
        report[ids[0]] = stats
    file = folder/'cars.npz'
    original = np.stack(motions,axis=1)
    actions.save(file,names,models,KEYS,original)
    _, stored = actions.matrices(file, KEYS)
    error = np.linalg.norm(stored[:,:,:,3]-original[:,:,:,3],axis=2).max()
    if error>.00006:
        raise ValueError('Failed vehicle pose replay')
    report['max_stored_error_mm'] = float(1000*error)
    return report


if __name__ == '__main__':
    from cartography import load
    cli = parser(__doc__)
    cli.add_argument('surface',type=Path)
    cli.add_argument('dst',type=Path)
    opt = cli.parse_args()
    site = Site(opt.vectors,opt.library,opt.landmarks,opt.base)
    opt.dst.mkdir(parents=True,exist_ok=False)
    info = build(site,load(opt.base)['main'],Skin(opt.surface,{'avenue','asphalt'}),opt.dst)
    write(opt.dst/'traffic.json',info)
    print(info)

"""Check the detailed train meshes on the actual animation, or prepare an optional private study."""
import argparse
from hashlib import sha256
import json
from math import cos, sin
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'campus')]
import actions
from transit import moving


def trace(photo, out):
    """No bundled pixels. Use only for authorised study of this exact oblique view."""
    import cv2
    from epigraphy import encode, mask_geometry

    digest = sha256(photo.read_bytes()).hexdigest()
    if digest != '141a471fec5de129b1a23cb2662ed8e9ae90b41485059bf9009510b7bd6a95ab':
        raise ValueError('Expected NJ02_111-112_leaving_Youfangqiao_(20240613080801).jpg')
    cv2.setNumThreads(1)
    src = cv2.imread(str(photo))[1248:1490, 2590:2669]
    x, y = np.meshgrid(np.arange(320), np.arange(320))
    patch = cv2.remap(src, np.float32(36.6-(y-150)*.010+(x-160)*.144),
                     np.float32(117.9+(y-160)*.675+(x-160)*.012), cv2.INTER_CUBIC)
    b, g, r = cv2.split(patch.astype(float))
    red = (r-g>45) & (r-b>56) & (r>90)
    white = (b>139) & (g>142) & (r>152) & (abs(g-b)<26)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5,5))

    def contour(mask):
        a = cv2.morphologyEx(np.uint8(mask), cv2.MORPH_CLOSE, kernel)
        a = cv2.morphologyEx(a, cv2.MORPH_OPEN, kernel)
        curves, _ = cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(a, [max(curves, key=cv2.contourArea)], -1, 1, -1)
        return mask_geometry(a, 110., 1.8)

    glyphs = encode([contour(red | white), contour(white)])
    out.mkdir(parents=True, exist_ok=False)
    info = dict(flank=glyphs, source=photo.name, source_sha256=digest,
                use='Private study only. Clear source and trademark rights before release.')
    (out/'flank.json').write_text(json.dumps(info, separators=(',',':')))


def require(test, message):
    if not test:
        raise ValueError(message)


def geometry(folder, key):
    path = folder/'models'/('EMU_'+key)
    note = json.loads(path.with_suffix('.json').read_text())
    with np.load(path.with_suffix('.npz'), allow_pickle=False) as src:
        pts, faces, mids = src['v'].astype(float), src['f'], src['mids']
    require(len(pts) == note['verts'] and len(faces) == note['triangles'], key+' counts')
    require(np.isfinite(pts).all() and faces.min() >= 0 and faces.max() < len(pts), key+' vertices')
    require(len(faces) == len(mids) and max(mids)<len(note['materials']), key+' materials')
    a, b, c = pts[faces.T]
    area = np.linalg.norm(np.cross(b-a,c-a), axis=1)*.5
    require(area.min()>0. and not note.get('collapsed_at_storage'), key+' collapsed faces')
    require(note['prototype'] == (key!='station_signs'), 'Prototype flag '+key)
    return pts, note, dict(vertices=len(pts), triangles=len(faces), min_area_m2=float(area.min()),
                           low=pts.min(0).tolist(), high=pts.max(0).tolist())


def signs(stage, pts):
    yaw = stage['yaw']
    local = (pts[:,:2]-stage['anchor']) @ np.array([[cos(yaw),-sin(yaw)],[sin(yaw),cos(yaw)]])
    z = pts[:,2]-stage['station_z']-1.11
    require(z.min()>=2.209 and z.max()<=3.121, 'Hanging sign height')
    count = 0
    for s in (-1,1):
        for u in (-44,-11,14,41):
            dst = abs(local[:,0]-u)<=4.25
            side = local[dst,1]*s-5.49
            positive = side[abs(side)<.21]
            require(positive.min()<-.12 and positive.max()>.172, 'Missing bilingual sign face')
            count += len(positive)
    require(count == len(pts), 'Unexpected geometry beyond the eight supports')


def clearances(folder, hulls):
    """Exact support along the inter-car chord. This includes the bellows and couplers."""
    names, templates, frames, poses = actions.load(folder/'rail.npz')
    require(len(names)==36 and len(set(names))==36, 'Expected two 6-car trains, four axles per car')
    require(np.array_equal(frames, np.arange(1,105*moving.FPS+2)), 'Expected full 105 s motion')
    _, m = actions.matrices(folder/'rail.npz', frames)
    cuts = []
    for line in range(2):
        for j in range(5):
            k = line*18+j*3
            d = m[:,k+3,:,3].astype(float)-m[:,k,:,3]
            length = np.linalg.norm(d, axis=1)
            axis = d/length[:,None]
            separation = length.copy()
            for index, normal in ((k,axis),(k+3,-axis)):
                require(templates[index+1:index+3]==['EMU_bogie']*2, 'Missing truck node')
                local = np.einsum('fi,fij->fj',normal,m[:,index,:,:3])
                separation -= (local @ hulls[templates[index]].T).max(axis=1)
            cuts.append(separation)
    minimum = float(np.min(cuts))
    require(minimum>0, f'Inter-car envelopes overlap by {-minimum:.5f} m')
    return dict(frames=len(frames), tracks=len(names), min_chord_clearance_mm=minimum*1000)


def check(stage, folder, baseline=None, private=False):
    report = {'private_flank': private, 'geometry': {}}
    hulls = {}
    for key in ('end','car','power','bogie','station_signs'):
        v, note, stats = geometry(folder, key)
        report['geometry'][key] = stats
        if key == 'station_signs':
            signs(stage, v)
            continue
        require(abs(v[:,1]).max()<=1.531 and abs(v[:,0]).max()<=11.395, key+' swept dimensions')
        if key == 'bogie':
            contact = v[v[:,2]<.00001]
            expected = np.array([[s*moving.WHEELBASE,k*.7525] for s in (-1,1) for k in (-1,1)])
            require(len(contact)==8, 'Four wheels require eight tread edge contacts')
            for x,y in expected:
                ab = contact[(abs(contact[:,0]-x)<1e-5) & (abs(contact[:,1]-y)<.075)]
                require(len(ab)==2 and abs(ab[:,1].mean()-y)<1e-5, 'Check wheel gauge')
        else:
            require('crystal' in note['materials'], key+' missing glazing')
            require(('paint_dc271b' in note['materials']) == (key=='end' and private), 'Check mark mode')
            require(v[:,2].min()>.28, key+' underframe clearance')
            top = v[:,2].max()
            if key == 'power':
                require(abs(top-5.12)<1e-5, 'Pantograph height')
            else:
                require(top<4.2, 'Roof equipment height')
            hulls['EMU_'+key] = v[ConvexHull(v).vertices]
    report.update(clearances(folder,hulls))
    if baseline:
        with np.load(folder/'rail.npz') as a, np.load(baseline/'rail.npz') as b:
            for key in ('names','templates','frames','pose'):
                require(np.array_equal(a[key], b[key]), 'Changed animation '+key)
        report['identical_animation'] = True
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_subparsers(dest='mode',required=True)
    lookup = mode.add_parser('trace')
    lookup.add_argument('photo',type=Path)
    lookup.add_argument('dest',type=Path)
    test = mode.add_parser('verify')
    test.add_argument('stage',type=Path)
    test.add_argument('run',type=Path)
    test.add_argument('--private',action='store_true')
    test.add_argument('--baseline',type=Path)
    test.add_argument('--report',type=Path)
    args = cli.parse_args()
    if args.mode == 'trace':
        trace(args.photo,args.dest)
        return
    stage = json.loads(args.stage.read_text())['rail']
    data = json.dumps(check(stage,args.run,args.baseline,args.private), indent=2)
    if args.report:
        with args.report.open('x') as dst:
            dst.write(data+'\n')
    print(data)


if __name__ == '__main__':
    main()

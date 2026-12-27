"""Optional, private four-character Yifu overlay for the detailed landmark library.

    .venv/bin/python -I campuses/xianlin/inscription/shaw.py prepare REFS TRACE --fetch
    .venv-bpy/bin/python -I campuses/xianlin/inscription/shaw.py apply TRACE INPUT/landmarks.blend OUT
    .venv/bin/python -I campuses/xianlin/inscription/review.py TRACE OUT REVIEW

Run after stamp.py when using the six other inscriptions. Link OUT/landmarks.blend
and the first pass's humanities.blend. Without verified photos leave the typed
model intact. Do not publish the photographs, masks, signs or proofs to Git.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
WORD = '邵逸夫楼'
SOURCE = 'Ralfno7, 南大邵逸夫楼2 and 南大邵逸夫楼8, 2014-02-02'
CREDITS = f"""{SOURCE}
https://commons.wikimedia.org/wiki/File:南大邵逸夫楼2.jpg
https://commons.wikimedia.org/wiki/File:南大邵逸夫楼8.jpg
Photographs and their adaptations under CC BY-SA 3.0 Unported.
https://creativecommons.org/licenses/by-sa/3.0/
Local rectification, contrast adjustment, two-view registration, blended masks,
triangulated metal lettering and proof images. For private study.
The photo licence does not imply separate clearance for the lettering.
"""
FILES = {
    2: ('3/36', '79075847b14ca93518e00fc5ef2c21da5e3e57b7263dab4cb1e5a59c2338b159'),
    8: ('5/5e', 'b94213de099fd4a43f9f3326a916ce589628877a1ad29687cc607dd026db1c10'),
}
# Local image basis in the original 1500 x 1000 photographs. Parameters are
# centre, dY/dX of a level, pixel width, dX/dY of a plumb, height, black/white.
# Native glyphs are only ~16-34 px wide. The 256 grid is interpolation support.
OBLIQUE = (
    ((639.6,350.9),.973,38.76,-.017,65.72,(64,133)),
    ((776.,496.6),.98,34.2,.021,62.,(72,136)),
    ((887.8,611.2),.968,29.64,.033,57.04,(55,129)),
    ((981.,707.6),.953,26.22,.069,57.04,(63,134)),
)
FRONT = (
    ((411.5,280.4),.26,28.65,-.066,30,(59,126)),
    ((525.4,310.9),.259,27.06,-.05,30,(69,122)),
    ((627.2,337.6),.259,24.795,-.035,29,(61,140)),
    ((719.2,361.),.259,22.736,-.022,28,(67,124)),
)
THRESHOLDS = (.61, .68, .585, .69)


def read_photos(folder, fetch):
    import cv2
    import numpy as np
    from epigraphy import check

    folder.mkdir(parents=True, exist_ok=True)
    for n, (directory, digest) in FILES.items():
        path = folder / f'original{n}.jpg'
        url = ('https://upload.wikimedia.org/wikipedia/commons/' + directory + '/'
               + quote(f'南大邵逸夫楼{n}.jpg'))
        if not path.exists() and fetch:
            data = subprocess.check_output([
                'curl', '--fail', '--silent', '--show-error', '--location', '--proto', '=https',
                '--retry', '2', '--max-time', '80', '--max-filesize', '600000',
                '-A', 'NJU-3D campus architecture documentation (https://github.com/txj1420119534-blip/NJU-3D)',
                url])
            check(data, digest, path.name)
            with path.open('xb') as stream:
                stream.write(data)
        data = check(path.read_bytes(), digest, path.name)
        image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_GRAYSCALE)
        if image.shape != (1000,1500):
            raise ValueError(('Unexpected image size', path))
        yield image


def sample(image, profile):
    import cv2
    import numpy as np

    centre, slope, width, tilt, height, (lo, hi) = profile
    c = np.array(centre) + .49
    u = np.array([width, width*slope])*.5
    v = np.array([tilt*height, height])*.5
    src = np.float32([c-u-v, c+u-v, c+u+v, c-u+v])
    dst = np.float32([(0,0), (255,0), (255,255), (0,255)])
    a = cv2.warpPerspective(image, cv2.getPerspectiveTransform(src,dst), (256,256),
                            flags=cv2.INTER_CUBIC)
    a = np.float32(np.clip((a.astype(float)-lo)/(hi-lo), 0., 1.))
    a = cv2.GaussianBlur(a, (9,9), 2)
    low, high = np.percentile(a, [12,98])
    return np.float32(np.clip((a-low)/(high-low), 0, 1))


def prepare(refs, out, fetch):
    sys.path.insert(0, str(HERE.parent / 'campus'))
    import cv2
    import numpy as np
    from epigraphy import encode, mask_geometry

    cv2.setNumThreads(1)
    near, far = read_photos(refs, fetch)
    out.mkdir(parents=True, exist_ok=False)
    rows, evidence = {}, []
    for index, char in enumerate(WORD):
        key = f'shaw{index+1}'
        p, q = sample(near, OBLIQUE[index]), sample(far, FRONT[index])
        # Align each rectified oblique glyph with its less foreshortened
        # counterpart. A shared transform would wrongly assume a flat wall.
        cc, matrix = cv2.findTransformECC(
            q, p, np.eye(2,3,dtype='f'), cv2.MOTION_AFFINE,
            (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 100, 1e-6), None, 13)
        if not cc > .95 or not .77 < np.linalg.det(matrix[:,:2]) < 1.15:
            raise ValueError(('Check alignment', key, cc, matrix))
        p = cv2.warpAffine(p, matrix, (256,256), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR)
        blend = .59*p + .41*q
        signal = blend + .42*(blend - cv2.GaussianBlur(blend, (51,51), 8))
        mask = np.uint8(signal > THRESHOLDS[index])
        geometry = encode([mask_geometry(mask, 32, 1.12)])[0]
        if len(geometry['faces']) != (3,3,1,3)[index]:
            raise ValueError(('Review detached strokes', char))
        rows[key] = dict(label=char, library='landmarks', source=SOURCE,
                         view_correlation=cc, alignment=matrix.tolist(), geometry=geometry)
        cv2.imwrite(str(out / (key+'.png')), np.uint8(blend*255))
        cv2.imwrite(str(out / (key+'_mask.png')), mask*255)
        evidence.append(np.vstack([p,q,mask]))
        print(char, round(cc,4), 'view correlation')
    cv2.imwrite(str(out/'registration.png'), np.uint8(np.hstack(evidence)*255))
    with (out/'outlines.json').open('x') as stream:
        json.dump(rows, stream, ensure_ascii=False)
    (out/'credits.txt').write_text(CREDITS)


def apply(trace, src, out):
    sys.path.insert(0, str(HERE))
    from stamp import update

    rows = json.loads((trace/'outlines.json').read_text())
    labels = {k:r['label'] for k,r in rows.items()}
    if src.name != 'landmarks.blend' or labels != {f'shaw{i+1}':ch for i,ch in enumerate(WORD)}:
        raise ValueError('Expected four labelled Yifu letters in the detailed landmark library')
    out.mkdir(parents=True, exist_ok=False)
    report, proof = update(src.resolve(), out.resolve(), rows, False)
    previous = src.parent/'credits.txt'
    credits = previous.read_text().rstrip()+'\n\n' if previous.is_file() else ''
    (out/'credits.txt').write_text(credits+CREDITS)
    with (out/'audit.json').open('x') as stream:
        json.dump({'landmarks':report}, stream, ensure_ascii=False, indent=2)
    with (out/'caps.json').open('x') as stream:
        json.dump(proof, stream, separators=(',', ':'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    p = modes.add_parser('prepare')
    p.add_argument('refs', type=Path)
    p.add_argument('trace', type=Path)
    p.add_argument('--fetch', action='store_true')
    a = modes.add_parser('apply')
    a.add_argument('trace', type=Path)
    a.add_argument('source', type=Path)
    a.add_argument('out', type=Path)
    args = parser.parse_args()
    if args.mode == 'prepare':
        prepare(args.refs, args.trace, args.fetch)
    else:
        apply(args.trace, args.source, args.out)


if __name__ == '__main__':
    main()

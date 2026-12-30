"""Export the last colour step only. Input must already be AgX display RGB.

The two .cube files do not include exposure, the AgX view or lens effects.
Use full-range sRGB values, not a linear EXR, Log or YCbCr code values.
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess as sp

import numpy as np


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def patches(engine, rgb, day):
    if rgb.shape[-1] != 3 or not 0 <= day <= 3:
        raise ValueError('Expected RGB and a lighting time in 0–3')
    patch = np.empty((*rgb.shape[:-1], 4), '<f4')
    patch[..., :3] = rgb
    patch[..., 3] = day
    data = sp.check_output([engine.resolve(), '--chart'], input=patch.tobytes())
    result = np.frombuffer(data, '<f4').reshape(rgb.shape)
    if not np.isfinite(result).all():
        raise ValueError('Nonfinite print values')
    return result.clip(0, 1)


def cube(engine, path, size, day):
    v = np.linspace(0, 1, size, dtype='f')
    # .cube cycles through red first, then green, then blue.
    b, g, r = np.meshgrid(v, v, v, indexing='ij')
    colours = patches(engine, np.stack((r, g, b), axis=-1), day)
    with path.open('x', encoding='ascii', newline='\n') as f:
        f.write(f'TITLE "Xianlin / {path.stem} / after AgX"\n')
        f.write('# Input sRGB, AgX Medium High Contrast. Output sRGB. Full range.\n')
        f.write(f'LUT_3D_SIZE {size}\nDOMAIN_MIN 0.0 0.0 0.0\nDOMAIN_MAX 1.0 1.0 1.0\n')
        np.savetxt(f, colours.reshape(-1, 3), fmt='%.8f')


def measure(engine, path, day):
    # The smooth grey axis can miss swapped R/B channels and interpolation errors.
    rgb = np.random.default_rng(1309).random((128, 512, 3), dtype='f')
    rgb[0] = np.linspace(0, 1, 512)[:, None]
    primary = np.eye(3)
    rgb[1, :6] = np.vstack((primary, 1 - primary))
    ref = patches(engine, rgb, day)
    fmt = ['-f', 'rawvideo', '-pix_fmt', 'gbrpf32le']
    cmd = [
        'ffmpeg',
        '-v',
        'error',
        '-nostdin',
        '-xerror',
        '-threads',
        '1',
        '-filter_threads',
        '1',
        *fmt,
        '-s',
        '512x128',
        '-i',
        '-',
        '-vf',
        f'lut3d=file={path.name}:interp=tetrahedral',
        '-frames:v',
        '1',
        '-threads',
        '1',
        *fmt,
        '-',
    ]
    data = sp.check_output(
        cmd, cwd=path.parent, input=rgb.transpose(2, 0, 1)[[1, 2, 0]].astype('<f4').tobytes()
    )
    result = np.frombuffer(data, '<f4').reshape(3, 128, 512)[[2, 0, 1]].transpose(1, 2, 0)
    errors = 1023 * np.abs(ref.astype('d') - result)
    return dict(
        pixels=ref.size // 3,
        mean=round(float(errors.mean()), 5),
        p99=round(float(np.percentile(errors, 99)), 5),
        maximum=round(float(errors.max()), 5),
        ramp=round(float(errors[0].max()), 5),
    )


def export(engine, folder, size):
    if size not in {17, 33, 65}:
        raise ValueError('Use 17, 33 or 65')
    meta = dict(engine=digest(engine), size=size, scale='0-1023', interpolation='tetrahedral', tables={})
    folder.mkdir(parents=True, exist_ok=False)
    for key, day in (('Day', 2), ('Night', 3)):
        path = folder / (key + '.cube')
        cube(engine, path, size, day)
        probe = measure(engine, path, day)
        print(key, probe)
        if not probe['maximum'] < 24 or not probe['mean'] < 2:
            raise RuntimeError('Check table order and interpolation')
        meta['tables'][key] = dict(sha256=digest(path), day=day, error=probe)
    with (folder / 'stock.json').open('x', encoding='utf8') as stream:
        json.dump(meta, stream, allow_nan=False, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('engine', type=Path, help='print or silver binary')
    p.add_argument('output', type=Path, help='New directory')
    p.add_argument('--size', choices=(17, 33, 65), type=int, default=65)
    a = p.parse_args()
    export(a.engine, a.output, a.size)

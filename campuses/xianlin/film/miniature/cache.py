"""Reader for trusted local XLstage2 projection caches, including a snapshot of animated actors."""

import hashlib
import json
import struct
import numpy as np


def digest(file):
    with file.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def stage(movie, frame):
    folder = movie / 'scene/cache'
    header = json.loads((folder / 'stage.json').read_text())
    data = np.memmap(folder / 'stage.xl', dtype='u1', mode='r')
    seq = 0

    def take(t, rows, cols=1):
        nonlocal seq
        out = np.frombuffer(data, dtype=t, count=rows * cols, offset=seq)
        seq += out.nbytes
        if cols == 1:
            return out
        return out.reshape(rows, cols)

    def u32():
        return int(take('<u4', 1)[0])

    require(take('u1', 8).tobytes() == b'XLstage2' and data.size == header['bytes'], 'Inconsistent scene')
    count, used = u32(), u32()
    require(count == header['prototypes'] and used == header['static'], 'Unexpected number of prototypes')
    records = []
    for k in range(count):
        n, t, tag = u32(), u32(), u32()
        v = take('<f4', n, 3)
        f = take('<u4', t, 3)
        colours = take('<u4', t)
        if tag & 512:
            take('<i2', n, 3)
        if tag & 256:
            take('<f4', t * 3, 2)
        records.append(dict(name=header['prototype_names'][k], index=k, v=v, f=f, ids=colours & 0x7FFFFFFF))
    uses = take('<u4', used)
    tx = take('<f4', used, 12).reshape(used, 3, 4)
    slots = u32()
    require(slots == len(header['materials']), 'Missing palettes')
    take('u1', slots, 40)
    take('<f4', u32(), 14)
    require(len(data) == seq, 'Unexpected trailer')
    with (movie / 'edit/cut.xl').open('rb') as file:
        key, n, m = struct.unpack('<8sII', file.read(16))
        require(key == b'XLreel01' and 1 <= frame <= n and m == len(header['actors']), 'Cut file mismatch')
        file.seek(n * 96, 1)
        ids = np.fromfile(file, '<u4', m)
        require(sorted(map(int, ids)) == sorted(header['actors'].values()), 'Different animation bindings')
        file.seek((frame - 1) * m * 48, 1)
        poses = np.fromfile(file, '<f4', 12 * m).reshape(m, 3, 4)
    transforms = np.concatenate([tx, poses])
    uses = np.concatenate([uses, ids])
    require(uses.max() < count and np.isfinite(transforms).all(), 'Invalid instances')
    order = np.argsort(uses, kind='stable')
    bounds = np.searchsorted(uses, np.arange(count + 1), sorter=order)
    for i, r in enumerate(records):
        indices = order[bounds[i] : bounds[i + 1]]
        r['tx'] = transforms[indices]
        r['moving'] = bool((indices >= used).any())
    return header, records


def mipmeans(file):
    """The smallest mip already averages the albedo in linear space."""
    with file.open('rb') as f:
        key, n = struct.unpack('<8sI', f.read(12))
        require(key == b'XLmaps01', 'Unexpected texture cache')
        for _ in range(n):
            (size,) = struct.unpack('<I', f.read(4))
            require(1 <= size <= 4096 and size & (size - 1) == 0, 'Texture size')
            while size > 1:
                f.seek(size * size * 8, 1)
                size //= 2
            yield (np.array(struct.unpack('<8B', f.read(8))[:3]) / 255.0) ** 2.2
        require(f.tell() + 3 * (8 + 1024 * 2048 * 12) == file.stat().st_size, 'Missing three sky maps')


def colours(movie, header):
    mips = list(mipmeans(movie / 'resources/layers.xl'))
    rows = header['materials']
    palette = np.array([r['values'] for r in rows], dtype='f')
    for i, row in enumerate(rows):
        kind, tex = row['values'][-2:]
        c = palette[i, :3]
        if tex >= 0 and kind != 11:
            c *= mips[tex]
        if kind in (2, 3):
            c[:] = np.clip(0.64 * c + [0.029, 0.062, 0.094], 0.0, (0.32, 0.42, 0.49))
        if kind == 4:
            c[:] = (0.063, 0.265, 0.313) if 'canal' not in row['name'] else (0.084, 0.208, 0.224)
        if kind == 5:
            c[:] = (0.9, 0.463, 0.049)
        if kind == 11:
            c[:] = (0.132, 0.204, 0.099)
        if kind == 17:
            c[:] = c * 0.78 + (0.056, 0.096, 0.026)
        if kind == 12:
            c[:] = (0.978, 0.867, 0.623)
    require(np.isfinite(palette).all(), 'Bad material properties')
    return np.clip(palette[:, :3], 0.002, 1.0), palette[:, 8].astype('i')

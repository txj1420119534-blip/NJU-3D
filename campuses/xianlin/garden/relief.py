"""Rebuild only the inscribed lake room and check it against the original blend.

Optional local two-stage workflow. No images, typefaces or inscriptions bundled.
The unlettered public build continues to use garden/build.py without contours.
"""

from pathlib import Path
import argparse
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'campus')]
import edition

NAME = 'Xiangxuehai_lake_room'
FIELDS = ('v', 'f', 'mids', 'smooth')


def check_solid(tris):
    edges = np.concatenate([tris[:, [i, (i + 1) % 3]] for i in range(3)])
    pairs, counts = np.unique(edges, axis=0, return_counts=True)
    if counts.max() != 1 or set(map(tuple, pairs)) != set(map(tuple, pairs[:, ::-1])):
        raise ValueError('Unmatched or repeated edges in lettering')


def prepare(site, previous, new, dest, *, joinery=False):
    import architecture
    from mesh import Mesh, pose

    def generate(letters, detail=False):
        mesh = Mesh(pose(doc['offset'], *architecture.HALL, 0.0), doc['z_water'] + 1.502)
        architecture.hall(mesh, letters, close_up=detail)
        values = dict(zip(FIELDS, mesh.arrays()))
        if list(mesh.mats) != meta['materials'] or mesh.collapsed_at_storage:
            raise ValueError('Unexpected material or degenerate face')
        return mesh, values

    doc = json.loads((site / 'garden.json').read_bytes())
    meta = next(item for item in doc['batches'] if item['name'] == NAME)
    original, revised = (json.loads(path.read_bytes()) for path in (previous, new))
    for k in ('left', 'right', 'plaque'):
        if len(revised[k]) != 1 or len(revised[k][0]['faces']) != 1:
            raise ValueError('One merged field per tablet')
    if (
        dict(original, **{k: revised[k] for k in ('left', 'right', 'plaque')}) != revised
        or revised == original
    ):
        raise ValueError('Revise the three boards only')
    base, old = generate(original)
    if joinery:
        base, _ = generate(original, True)
    next_mesh, after = generate(revised, joinery)
    with np.load(site / 'ready' / (NAME + '.npz')) as expected:
        if not all(np.array_equal(old[k], expected[k]) for k in FIELDS):
            raise ValueError('Original letters do not match the site')
    # Keep all static work, including the timber frames. These are the three
    # script() batches between the granite support piers and the door hardware.
    pieces = []
    for i, (a, b) in enumerate(zip(base.batches, next_mesh.batches, strict=True)):
        if i in (4, 5, 6):
            check_solid(b[1])
            pieces.append(len(b[1]))
        elif not all(np.array_equal(u, v) for u, v in zip(a, b)):
            raise ValueError(f'Extra geometry changes at batch {i}')
    for attr in ('verts', 'faces', 'mids', 'soft'):
        if not np.array_equal(getattr(base, attr), getattr(next_mesh, attr)):
            raise ValueError('Unexpected changes to static carpentry')
    dest.mkdir(parents=True)
    paths = {}
    for key, geom in [('old', old), ('new', after)]:
        path = dest / (key + '.npz')
        with path.open('xb') as f:
            np.savez_compressed(f, **geom)
        paths[key] = edition.digest(path)
    proof = dict(
        letters=edition.digest(new),
        prior=edition.digest(previous),
        joinery=joinery,
        solids=pieces,
        materials=meta['materials'],
        geometry=paths,
    )
    edition.write(dest / 'checks.json', proof)
    return proof


def verify_mesh(mesh, values, tags):
    if [m.name for m in mesh.materials] != ['xl_mat_' + k for k in tags]:
        raise ValueError('Different material assignment')
    fields = [
        (mesh.vertices, 'co', 'f', 3),
        (mesh.loops, 'vertex_index', 'i', 1),
        (mesh.polygons, 'material_index', 'i', 1),
        (mesh.polygons, 'use_smooth', '?', 1),
    ]
    for k, (group, key, dtype, width) in zip(FIELDS, fields):
        dst = np.empty(len(group) * width, dtype)
        group.foreach_get(key, dst)
        if not np.array_equal(dst, values[k].ravel()):
            raise ValueError('Mesh differs from input ' + k)
    if list(mesh.uv_layers.keys()) != ['Surface']:
        raise ValueError('Extra or missing UV layer')
    uv = np.empty(2 * len(mesh.loops), 'f')
    mesh.uv_layers['Surface'].data.foreach_get('uv', uv)
    if not np.isfinite(uv).all():
        raise ValueError('Nonfinite UV')
    return uv


def attach(stage, receipt):
    import bpy
    import studio

    obj = bpy.data.objects['xl_' + NAME]
    base = obj.data
    tags = receipt['materials']
    if (
        obj.library
        or base.library
        or base.users != 1
        or base.shape_keys
        or obj.modifiers
        or obj.animation_data
    ):
        raise ValueError('Needs original local geometry without edits')
    uv = None
    for key in ('old', 'new'):
        path = stage / (key + '.npz')
        if edition.digest(path) != receipt['geometry'][key]:
            raise ValueError('Stage changed')
        with np.load(path) as z:
            values = {k: z[k] for k in FIELDS}
        if key == 'old':
            uv = verify_mesh(base, values, tags)
        # Regenerate the original UV as well to catch manual edits.
        duplicate = studio.new_mesh(
            'candidate', values, lambda m: base.materials[tags.index(m)], dict(materials=tags)
        )
        mesh = duplicate.data
        current = verify_mesh(mesh, values, tags)
        if key == 'old':
            if not np.array_equal(uv, current):
                raise ValueError('Original UV changed')
        else:
            obj.data = mesh
        bpy.data.objects.remove(duplicate, do_unlink=True)
        if key == 'old':
            bpy.data.meshes.remove(mesh)
    label = base.name
    bpy.data.meshes.remove(base)
    obj.data.name = label
    return current


def install(package, stage, dest, review):
    import bpy

    proof = json.loads((stage / 'checks.json').read_bytes())

    def load(path):
        bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False, use_scripts=False)

    def update(source, out):
        original = edition.digest(source)
        load(source)
        uv = attach(stage, proof)
        bpy.ops.wm.save_as_mainfile(filepath=str(out.resolve()), compress=True, relative_remap=True)
        load(out)
        mesh = bpy.data.objects['xl_' + NAME].data
        with np.load(stage / 'new.npz') as values:
            if not np.array_equal(uv, verify_mesh(mesh, values, proof['materials'])):
                raise ValueError('UV did not survive round-trip')
        return dict(
            source_sha256=original,
            sha256=edition.digest(out),
            vertices=len(mesh.vertices),
            faces=len(mesh.polygons),
            solids=proof['solids'],
        )

    return edition.fork(
        package,
        dest,
        review,
        flag='relief_' + proof['letters'][:12],
        replace={'Xianlin.blend'},
        update=update,
        info=proof,
    )


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    opts = p.add_subparsers(dest='mode', required=True)
    for key, fields in [('prepare', 'site previous new stage'), ('install', 'package stage dest review')]:
        opt = opts.add_parser(key)
        if key == 'prepare':
            opt.add_argument('--joinery', action='store_true')
        for k in fields.split():
            opt.add_argument(k, type=Path)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1 :] if '--' in sys.argv else None)
    if args.mode == 'prepare':
        print(prepare(args.site, args.previous, args.new, args.stage, joinery=args.joinery))
    else:
        import bpy

        try:
            print(install(args.package, args.stage, args.dest, args.review))
        finally:
            bpy.ops.wm.read_factory_settings(use_empty=True)

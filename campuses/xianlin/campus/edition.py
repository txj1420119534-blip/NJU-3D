"""Start a fresh, checked edition of a portable campus without stale previews.

Keep the main timeline and all linked paths. A modeller supplies a callback for
each affected library. Never replace an existing release, its links or a review.
"""

from pathlib import Path
import json
import hashlib
import shutil


def digest(path):
    with path.open('rb') as data:
        return hashlib.file_digest(data, 'sha256').hexdigest()


def write(path, data):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, allow_nan=False, indent=2)


def inspect(root):
    if (root / 'libraries.json').is_symlink():
        raise ValueError('Unexpected manifest link')
    doc = json.loads((root / 'libraries.json').read_text(encoding='utf-8'))
    if not doc.get('timeline') or doc['main']['file'] != 'Xianlin.blend':
        raise ValueError('Expected a portable timeline')
    tracked = {'Xianlin.blend': doc['main']}
    for name, item in doc['links'].items():
        if (
            Path(name).name != name
            or '\\' in name
            or Path(name).suffix != '.blend'
            or ':' in name
            or name == 'Xianlin.blend'
        ):
            raise ValueError('Unexpected library path')
        tracked['Libraries/' + name] = item
    for key, row in tracked.items():
        path = root / key
        if (
            not path.is_file()
            or path.resolve() != path
            or path.stat().st_size != row['bytes']
            or digest(path) != row['sha256']
        ):
            raise ValueError('Missing or changed file ' + key)
    return doc, tracked


def fork(source, target, review, *, flag, replace, update, info, copy=shutil.copy2):
    """Update operates on the passed source and an unused path only."""
    source = source.resolve(strict=True)
    if target.is_symlink() or review.is_symlink():
        raise ValueError('Choose new, independent output directories')
    target = target.resolve()
    review = review.resolve()
    roots = (source, target, review)
    if any(a.is_relative_to(b) for i, a in enumerate(roots) for j, b in enumerate(roots) if i != j):
        raise ValueError('Keep the source, new edition and review results separate')
    if review.exists() or target.exists():
        raise FileExistsError('Use an unused destination and review directory')
    prior = digest(source / 'libraries.json')
    doc, tracked = inspect(source)
    if not replace or flag in doc or not set(replace) <= (doc['links'].keys() | {'Xianlin.blend'}):
        raise ValueError('Check the requested edit and source edition')
    target.mkdir(parents=True)
    review.mkdir(parents=True)
    (target / 'Libraries').mkdir()
    report = {}
    # Reopen the main file only after all of its links are present.
    for key in sorted(tracked, key=lambda path: path == 'Xianlin.blend'):
        row = tracked[key]
        src = source / key
        dest = target / key
        if src.name not in replace:
            copy(src, dest)
        else:
            state = update(src, dest)
            report[src.name] = state
            if state['source_sha256'] != row['sha256'] or digest(src) != row['sha256']:
                raise ValueError('Source library changed while building')
            row.update(sha256=state['sha256'], bytes=dest.stat().st_size)
        if dest.is_symlink() or dest.stat().st_size != row['bytes'] or digest(dest) != row['sha256']:
            raise ValueError('Check staged file ' + key)
    if digest(source / 'libraries.json') != prior:
        raise ValueError('Input manifest changed')
    doc[flag] = dict(info, previous=prior)
    write(target / 'libraries.json', doc)
    write(review / 'audit.json', report)
    for name in ('README.txt', 'NOTICE.txt'):
        src = source / name
        if src.is_file() and not src.is_symlink():
            copy(src, target / name)
    return report


def save_main(path):
    """Keep sibling archive paths across Save As and verify the new file.

    Blender normally rebases relative paths against the previous directory.
    That silently links a new edition back to the preceding six libraries.
    Check the working files as well as the staged bytes before switching.
    """
    import bpy

    import portable

    path = path.resolve()
    if path.name != 'Xianlin.blend' or path.exists():
        raise ValueError('Use a fresh portable main file')
    targets = {}
    for lib in bpy.data.libraries:
        if lib.parent or lib.is_missing or lib.packed_file:
            raise ValueError('Expected separate, direct library links')
        source = Path(bpy.path.abspath(lib.filepath)).resolve(strict=True)
        intended = path.parent / 'Libraries' / source.name
        if (
            intended.is_symlink()
            or not intended.is_file()
            or intended in targets
            or digest(source) != digest(intended)
        ):
            raise ValueError('Working library differs from the staged copy ' + source.name)
        targets[intended] = lib
    if len(targets) != 6:
        raise ValueError('Missing campus libraries')
    for intended, lib in targets.items():
        lib.filepath = '//Libraries/' + intended.name
    for image in bpy.data.images:
        if image.library or image.source in ('GENERATED', 'VIEWER'):
            continue
        if image.source != 'FILE' or not image.packed_file:
            raise ValueError('Pack all source images before editing the portable edition')
        image.filepath_raw = portable.plain_path(image)
        for pack in image.packed_files:
            if not pack.is_property_readonly('filepath'):
                pack.filepath = image.filepath_raw
    for scene in bpy.data.scenes:
        if not scene.library:
            scene.render.filepath = '//renders/' + Path(scene.render.filepath.replace('\\', '/')).name

    result = bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=False)
    if result != {'FINISHED'}:
        raise RuntimeError('Saving the portable main file failed')
    if bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False) != {'FINISHED'}:
        raise RuntimeError('Reloading the portable main file failed')
    portable.identify(path.parent)
    actual = {Path(bpy.path.abspath(lib.filepath)).resolve(strict=True) for lib in bpy.data.libraries}
    if actual != set(targets):
        raise ValueError('The reloaded edition did not open its own libraries')

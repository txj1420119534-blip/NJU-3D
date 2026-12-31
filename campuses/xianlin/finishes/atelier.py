"""Build and inspect a separate, fully editable Scope material edition.

Use the *original linked* cut as the source. The camera and score are
checked against the existing proof before surfacing and after reopening.
No images, material overrides or modelling changes go back to the master.
"""

import argparse
from collections import Counter
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'film/scope'), str(HERE.parent / 'film')]
import metric
import nodes
import proof
import local

EDITION = 'Surface edition.json'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def mesh_record(mesh):
    """Hash source positions, connectivity, assignment, pre-existing UVs.

    Names may acquire a numeric suffix in linked working copies. The
    sorted hashes describe the geometry independently of those names.
    """
    sha = hashlib.sha256()

    def update(data):
        sha.update(len(data).to_bytes(8, 'little'))
        sha.update(data)

    update(metric.read(mesh.vertices, 'co', 3, 'f'))
    update(metric.read(mesh.loops, 'vertex_index'))
    update(metric.read(mesh.polygons, 'loop_total'))
    update(metric.read(mesh.polygons, 'material_index'))
    if mesh.shape_keys:
        for key in mesh.shape_keys.key_blocks:
            update(key.name.encode())
            update(metric.read(key.data, 'co', 3, 'f'))
    for uv in mesh.uv_layers:
        if uv.name != metric.METRES:
            update(uv.name.encode())
            update(bytes((uv.active, uv.active_render)))
            update(metric.read(uv.data, 'uv', 2, 'f'))
    return sha.hexdigest()


def assembly(edit):
    strips = sorted(edit.sequence_editor.strips, key=lambda s: s.frame_final_start)
    shots = [s.scene for s in strips if s.type == 'SCENE']
    meshes = set()
    seen = set()
    counts = []
    for scene in shots:
        counts.append(len(scene.objects))
        seen.update(scene.objects)
    for obj in seen:
        if obj.type == 'MESH':
            meshes.add(obj.data)
        for mod in obj.modifiers:
            if mod.type != 'NODES' or not mod.node_group:
                continue
            for node in mod.node_group.nodes:
                if node.type == 'OBJECT_INFO':
                    other = node.inputs['Object'].default_value
                    if other and other.type == 'MESH':
                        meshes.add(other.data)
    results = sorted(mesh_record(mesh) for mesh in meshes)
    return dict(
        objects=len(seen),
        per_shot=counts,
        meshes=len(meshes),
        vertices=sum(len(m.vertices) for m in meshes),
        faces=sum(len(m.polygons) for m in meshes),
        corners=sum(len(m.loops) for m in meshes),
        digest=digest(''.join(results).encode()),
    )


def supports(mat):
    if not mat.node_tree or sum(n.type == 'BSDF_PRINCIPLED' for n in mat.node_tree.nodes) != 1:
        return 'Keep'
    return nodes.role_for(mat)


def check_edit(edit, doc):
    """Independent of linked data IDs. Check every edit and camera curve."""
    if edit.frame_start != 1 or edit.frame_end != len(doc['frames']) or edit.render.fps != doc['fps']:
        raise ValueError('Unexpected timebase')
    parts = list(edit.sequence_editor.strips)
    tracks = sorted((s for s in parts if s.type == 'SCENE'), key=lambda s: s.frame_final_start)
    sounds = [s for s in parts if s.type == 'SOUND']
    score = edit.get('xl_sound_sha256')
    if len(sounds) != int(bool(score)) or len(parts) != len(tracks) + len(sounds):
        raise ValueError('Changed edit')
    for s in sounds:
        if (
            s.mute
            or s.frame_final_start != 1
            or s.frame_final_end != edit.frame_end + 1
            or digest(s.sound.packed_file.data) != score
        ):
            raise ValueError('Changed score')
    poses, errors = {}, {}
    for i, (cut, strip) in enumerate(zip(doc['cuts'], tracks, strict=True)):
        start, end = cut['start'], cut['end']
        name = f'{i + 1:02d} {cut["name"]}'
        if (
            strip.mute
            or strip.scene.name != name
            or strip.name != name
            or strip.frame_final_start != start
            or strip.frame_final_end != end + 1
            or not strip.use_float
            or strip.frame_start != start
        ):
            raise ValueError('Changed shot ' + name)
        rows = doc['frames'][start - 1 : end]
        for key, value in proof.check_tracks(strip.scene, rows).items():
            errors[key] = max(value, errors.get(key, 0.0))
        for j, row in enumerate(rows, start):
            if j in poses or row['frame'] != j or row['cut'] != i:
                raise ValueError('Changed camera index')
            poses[j] = strip.scene, row
    if len(poses) != edit.frame_end:
        raise ValueError('Incomplete cut')
    return poses, errors


def validate(path, *, geometry=True):
    if bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False) != {'FINISHED'}:
        raise RuntimeError('Cannot reopen material edition')
    edit = bpy.context.scene
    item = json.loads(bpy.data.texts[EDITION].as_string())
    verify_links(path.parent, item['libraries'])
    if edit['xl_master_sha256'] != item['libraries']['Xianlin.blend']['sha256']:
        raise ValueError('Wrong campus master')
    for name, signature in item['notices'].items():
        local.check_file(path.parent / name, signature, path.parent)
    for im in bpy.data.images:
        if im.source not in {'VIEWER', 'GENERATED'} and not im.packed_files:
            raise ValueError('Unpacked image ' + im.name)
    source = bpy.data.texts['Scope.json'].as_string().encode('utf8')
    if digest(source) != item['cut'] or edit.get('xl_cut_sha256') != item['cut']:
        raise ValueError('Changed cut')
    poses, errors = check_edit(edit, json.loads(source))
    checked = nodes.check(linked=True)
    mats = Counter()
    for m in bpy.data.materials:
        label = m.get('xl_finish')
        if label:
            (bs,) = (n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            for key in ('Base Color', 'Normal', 'Roughness', 'Metallic'):
                (link,) = bs.inputs[key].links
                if link.from_node.type != 'GROUP' or link.from_node.label != '仙林 · ' + label:
                    raise ValueError('Incorrect node connection ' + m.name)
            mats[label] += 1
    if not mats or mats != item['roles']:
        raise ValueError('Material count changed ' + str(mats))
    uvs = [m.uv_layers[metric.METRES] for m in bpy.data.meshes if metric.METRES in m.uv_layers]
    if len(uvs) != item['uv']['meshes'] or sum(len(v.data) for v in uvs) != item['uv']['corners']:
        raise ValueError('Material coordinates changed')
    if check_scale() != item['uv']['shared_scale']:
        raise ValueError('Number of scaled instance bases changed')
    if geometry:
        now = assembly(edit)
        if now != item['geometry']:
            raise ValueError(f'Geometry or original UV changed {now} / {item["geometry"]}')
    report = dict(
        item,
        maps=checked,
        shots=len(item['geometry']['per_shot']),
        frames=len(poses),
        tracks=errors,
        blend=local.digest(path),
        version=bpy.app.version_string,
    )
    print(json.dumps(report, ensure_ascii=False), flush=True)
    return report, edit, poses


def verify_links(root, hashes):
    loaded = set()
    for lib in bpy.data.libraries:
        if lib.is_missing or not lib.filepath.startswith('//'):
            raise ValueError('Missing or non-portable .blend reference')
        src = Path(bpy.path.abspath(lib.filepath, library=lib.parent)).resolve(strict=True)
        name = src.relative_to(root).as_posix()
        local.check_file(src, hashes[name], src.parent)
        loaded.add(name)
    if loaded != hashes.keys() or len(loaded) != len(bpy.data.libraries):
        raise ValueError('Different library layout')


def open_copy(src, folder):
    # Blender resolves // against its open file. Stage a read-only copy
    # next to its destination to point *only* at the new relative links.
    with tempfile.NamedTemporaryFile(suffix='.blend', dir=folder) as f, src.open('rb') as inp:
        shutil.copyfileobj(inp, f)
        f.flush()
        state = bpy.ops.wm.open_mainfile(filepath=f.name, load_ui=False, use_scripts=False)
    if state != {'FINISHED'} or any(x.is_missing for x in bpy.data.libraries):
        raise ValueError('Could not open work copy of ' + src.name)


def instance_scale():
    """Transform each face's projection axes with the actual object matrix.

    The location is irrelevant. Lengths survive rotation, reflection and
    non-uniform scale. Missing attributes mean UV already contains metres.
    This adjustment belongs to the campus copy, not the baked GLB tiles.
    """
    tree = bpy.data.node_groups.new('XL · Instance metres', 'ShaderNodeTree')
    tree.interface.new_socket(name='Local UV', in_out='INPUT', socket_type='NodeSocketVector')
    tree.interface.new_socket(name='Metres', in_out='OUTPUT', socket_type='NodeSocketVector')
    g = nodes.Graph(tree)
    start = g.add('NodeGroupInput', 50, 405)
    end = g.add('NodeGroupOutput', 772, 165)
    gain = g.add('CombineXYZ', 110, 87)
    for i, key in enumerate(metric.AXES):
        y = 132 - 500 * i
        field = g.add('Attribute', -1124, y)
        field.attribute_type = 'GEOMETRY'
        field.attribute_name = key
        orient = g.add('VectorTransform', -911, y)
        orient.vector_type = 'VECTOR'
        orient.convert_from = 'OBJECT'
        orient.convert_to = 'WORLD'
        g.link(field.outputs['Vector'], orient.inputs[0])
        length = g.add('VectorMath', -683, y, 'Scale')
        length.operation = 'LENGTH'
        g.link(orient.outputs[0], length.inputs[0])
        factor = length.outputs['Value']
        missing = g.math(-501, y - 100, 'LESS_THAN', factor, 1.0e-7)
        value = g.math(-254, y, 'ADD', factor, missing, label='Use 1 if absent')
        g.link(value, gain.inputs[i])
    product = g.math(437, 144, 'MULTIPLY', start.outputs[0], gain.outputs[0], vector=True)
    g.link(product, end.inputs[0])
    return tree


def apply_scale():
    helper = instance_scale()
    for role in nodes.RECIPES:
        group = bpy.data.node_groups['XL · ' + role]
        (src,) = (n for n in group.nodes if n.type == 'UVMAP' and n.uv_map == metric.METRES)
        (wire,) = src.outputs[0].links
        dest = wire.to_socket
        if wire.to_node.label != 'Physical repeat':
            raise ValueError('Check metric mapping on ' + role)
        src.location.x -= 247
        g = nodes.Graph(group)
        correction = g.add('Group', -1710, -45, 'Instance scale')
        correction.node_tree = helper
        g.link(src.outputs[0], correction.inputs[0])
        g.link(correction.outputs[0], dest)


def check_scale():
    shared = 0
    for mesh in bpy.data.meshes:
        if not any(key in mesh.attributes for key in metric.AXES):
            continue
        for key in metric.AXES:
            field = mesh.attributes[key]
            if field.domain != 'FACE' or field.data_type != 'FLOAT_VECTOR':
                raise ValueError('Missing projection basis on ' + mesh.name)
        shared += 1
    for role in nodes.RECIPES:
        group = bpy.data.node_groups.get('XL · ' + role)
        if not group:
            continue
        (corrected,) = (n for n in group.nodes if n.type == 'GROUP' and n.label == 'Instance scale')
        if (
            corrected.node_tree.name != 'XL · Instance metres'
            or not corrected.inputs[0].is_linked
            or not corrected.outputs[0].is_linked
        ):
            raise ValueError('Unconnected instance coordinates for ' + role)
    return shared


def apply_local(palette):
    roles = {mat: supports(mat) for mat in bpy.data.materials if not mat.library}
    record = metric.map_meshes(roles, nodes.RECIPES)
    needed = sorted(set(roles.values()) & nodes.RECIPES.keys())
    groups = {}
    if needed:
        with bpy.data.libraries.load(str(palette), link=True, relative=True) as (_, dest):
            dest.node_groups = ['XL · ' + v for v in needed]
        groups = dict(zip(needed, dest.node_groups, strict=True))
        for role, group in groups.items():
            if not group or not group.library or group['xl_scan'] != nodes.SCANS[nodes.RECIPES[role].tile]:
                raise ValueError('Check studio node group ' + role)
    for mat, role in roles.items():
        if role == 'Keep':
            continue
        if role not in groups:
            groups[role] = nodes.film_group(role)
        nodes.connect(mat, role, groups[role])
    record['materials'] = sum(x != 'Keep' for x in roles.values())
    return record


def publish_linked(a):
    """One common palette, the original scene layout and editable local bases."""
    folder = a.package.resolve(strict=True)
    src = folder / a.name
    palette = a.palette.resolve(strict=True)
    out = a.out.resolve()
    if (
        src.parent != folder
        or src.suffix != '.blend'
        or src.name in {'Xianlin.blend', 'Surfaces.blend'}
        or out.is_relative_to(folder)
        or a.out.is_symlink()
    ):
        raise ValueError('Supply a Scope edit and a separate new package')
    edit, doc = proof.inspect(folder, src)
    proof.verify(edit, doc)
    cut = edit['xl_cut_sha256']
    if a.expected and cut != local.digest(a.expected):
        raise ValueError('Unexpected edit')
    before = assembly(edit)
    print('Preserving', before, flush=True)
    out.mkdir(parents=True, exist_ok=False)
    (out / 'Libraries').mkdir()
    common = out / 'Surfaces.blend'
    if bpy.ops.wm.open_mainfile(filepath=str(palette), load_ui=False, use_scripts=False) != {'FINISHED'}:
        raise ValueError('Could not open studio')
    packed = nodes.check()
    if (
        bpy.data.libraries
        or {m['xl_finish'] for m in bpy.data.materials if m.asset_data} != nodes.RECIPES.keys()
    ):
        raise ValueError('A complete packed studio is required')

    apply_scale()
    if bpy.ops.wm.save_as_mainfile(filepath=str(common), relative_remap=False, compress=True) != {
        'FINISHED'
    }:
        raise ValueError('Cannot save the shared studio')

    def stamp(file):
        return dict(sha256=local.digest(file), bytes=file.stat().st_size)

    notes = out / 'Finishes.txt'
    notes.write_text(
        f'仙林  /  电影材质工作副本    ·    Blender 4.5 LTS\n\n'
        f'从 {a.name} 打开剪辑，按空格预览，切换到各编号场景检查单镜头。\n'
        '整套目录一起移动。请在副本上编辑，保留原工程和校验记录。\n'
        'Xianlin.blend 是总装，Libraries 是各建筑源库。上游节点控制基色。\n'
        '在 Surfaces.blend 的资产浏览器中查看 22 件材质，编辑同名节点组可影响多座建筑。\n'
        'XL · Metres 使用局部米制 UV，Variation 控制色差，Relief 控制切线法线。\n'
        '多个物体共用网格时，Instance scale 从着色点所在面的 U/V 轴恢复该物体的实际纹理尺寸。\n'
        '影片另有独立渲染流程，Cycles 工作副本与影片在高光和细节上会有差异。\n'
        '请一并查阅原工程的使用说明和署名。\n\n' + nodes.credits(),
        encoding='utf-8',
    )
    notices = {notes.name: stamp(notes)}
    if (folder / 'NOTICE.txt').is_file():
        shutil.copyfile(folder / 'NOTICE.txt', out / 'NOTICE.txt')
        notices['NOTICE.txt'] = stamp(out / 'NOTICE.txt')
    entries = {common.name: stamp(common)}
    results = {}
    files = ['Libraries/' + name for name in local.read(folder / 'libraries.json')['links']]
    for key in files + ['Xianlin.blend']:
        dest = out / key
        open_copy(folder / key, dest.parent)
        info = results[key] = apply_local(common)
        print(key, info, flush=True)
        save = bpy.ops.wm.save_as_mainfile(filepath=str(dest), relative_remap=False, compress=True)
        if save != {'FINISHED'}:
            raise RuntimeError('Could not publish ' + key)
        entries[key] = stamp(dest)
    publish_cut(src, out, before, doc, results, entries, notices, local.digest(palette), packed)


def add_edit(a):
    """Add a separate cut beside a verified edition without rebuilding its libraries."""
    folder = a.package.resolve(strict=True)
    donor = a.edition.resolve(strict=True)
    out = donor.parent
    src = folder / a.name
    dest = out / a.name
    if (
        src.parent != folder
        or src.suffix != '.blend'
        or src.name in ('Xianlin.blend', 'Surfaces.blend')
        or out.is_relative_to(folder)
        or donor.suffix != '.blend'
        or a.edition.is_symlink()
    ):
        raise ValueError('Choose a new cut in a separate material package')
    for target in (dest, dest.with_suffix('.json')):
        if target.exists() or target.is_symlink():
            raise FileExistsError(target)
    edition, _, _ = validate(donor)
    if edition != local.read(donor.with_suffix('.json')) or edition['manifest'] != local.digest(
        HERE / 'swatches.json'
    ):
        raise ValueError('Use the checked edition with the original texture manifest')
    edit, doc = proof.inspect(folder, src)
    if edit['xl_master_sha256'] != edition['original_master']:
        raise ValueError('Both cuts must use the same unmodified campus')
    if a.expected and local.digest(a.expected) != edit['xl_cut_sha256']:
        raise ValueError('Unexpected edit')
    proof.verify(edit, doc)
    before = assembly(edit)
    items = {k: v for k, v in edition['files'].items() if k in edition['libraries']}
    if set(items) != set(edition['libraries']) - {'Surfaces.blend'}:
        raise ValueError('Incomplete list of source libraries')
    publish_cut(
        src,
        out,
        before,
        doc,
        items,
        edition['libraries'],
        edition['notices'],
        edition['studio'],
        edition['packed'],
    )


def publish_cut(src, out, before, doc, results, entries, notices, studio_hash, packed):
    path = out / src.name
    open_copy(src, out)
    doc_hash = bpy.context.scene['xl_cut_sha256']
    if json.loads(bpy.data.texts['Scope.json'].as_string()) != doc:
        raise ValueError('Source edit changed before linking')
    info = results[src.name] = apply_local(out / 'Surfaces.blend')
    print(src.name, info, flush=True)
    edit = bpy.context.scene
    check_edit(edit, doc)
    if assembly(edit) != before:
        raise ValueError('A linked scene, original UV or shape has changed')
    roles = Counter(m['xl_finish'] for m in bpy.data.materials if 'xl_finish' in m)
    uvs = [m.uv_layers[metric.METRES] for m in bpy.data.meshes if metric.METRES in m.uv_layers]
    uv = dict(
        meshes=len(uvs),
        corners=sum(len(m.data) for m in uvs),
        shared_scale=sum(x['shared_scale'] for x in results.values()),
        shared_users=sum(x['shared_users'] for x in results.values()),
    )
    item = dict(
        source=local.digest(src),
        cut=doc_hash,
        score=edit.get('xl_sound_sha256'),
        manifest=local.digest(HERE / 'swatches.json'),
        geometry=before,
        roles=roles,
        uv=uv,
        libraries=entries,
        notices=notices,
        original_master=edit['xl_master_sha256'],
        studio=studio_hash,
        files=results,
        packed=packed,
    )
    edit['xl_master_sha256'] = entries['Xianlin.blend']['sha256']
    bpy.data.texts.new(EDITION).write(json.dumps(item, ensure_ascii=False, indent=2))
    bpy.data.texts.new('Surface edition · 先读我.txt').write(
        '仙林  /  电影材质工作副本\n\n'
        '本剪辑、Xianlin.blend、Surfaces.blend 与 Libraries 目录应一起移动。\n'
        '打开编号场景查看各镜头。请在建筑源库中修改基色和构件。\n'
        'Surfaces.blend 中的同名节点组控制共用表面。修改前请另存整套副本。\n'
        'Variation 调整色差，Relief 调整法线强度。XL · Metres 使用米制贴图坐标。\n'
        'Surface edition.json 记录制作时的来源、文件校验值和所用表面。\n'
    )
    # Stage on the same volume. The relative paths have already been resolved
    # in the target directory. Publication must fail if another cut won a race.
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp) / src.name
        if bpy.ops.wm.save_as_mainfile(filepath=str(work), relative_remap=False, compress=True) != {
            'FINISHED'
        }:
            raise RuntimeError('Could not publish ' + src.name)
        path.hardlink_to(work)
    report, _, _ = validate(path)
    local.write(path.with_suffix('.json'), report)


def photograph(a):
    path = a.path.resolve(strict=True)
    report, edit, poses = validate(path, geometry=not a.frames)
    if report != local.read(path.with_suffix('.json')):
        raise ValueError('Use the checked edition and matching sidecar')
    if not a.frames:
        return
    if (
        not a.output
        or not 128 <= a.width <= 8192
        or not 1 <= a.samples <= 4096
        or not 0 <= a.threads <= 128
        or not set(a.frames) <= poses.keys()
    ):
        raise ValueError('Check output, one-based frames, resolution, samples and threads')
    out = a.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    settings = dict(
        project=report['blend'],
        recipe=local.digest(Path(__file__)),
        blender=report['version'],
        backend=a.device,
        samples=a.samples,
        dimensions=[a.width, round(a.width * 858 / 2048)],
        name='beauty.exr' if a.exr else 'beauty.png',
        shutter=not a.freeze,
        sequence=a.sequence,
        adaptive=a.samples >= 24,
        depth=16,
    )
    local.write(out / 'render.json', settings)
    for frame in sorted(set(a.frames)):
        proof.render(frame, *poses[frame], out, settings, a, edit)


def main():
    if not bpy.app.background or bpy.app.version[:2] != (4, 5):
        raise RuntimeError('Run in a fresh Blender 4.5 LTS background process')
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='task', required=True)
    linked = sub.add_parser('link', help='Publish working copies with one common shader library')
    linked.add_argument('package', type=Path)
    linked.add_argument('palette', type=Path, help='Surfaces.blend from studio.py')
    linked.add_argument('out', type=Path, help='A new package directory')
    linked.add_argument('--name', default='Glint.blend')
    linked.add_argument('--expected', type=Path)
    more = sub.add_parser('add', help='Add one new cut alongside a verified material edit')
    more.add_argument('package', type=Path, help='The unmodified, linked production package')
    more.add_argument('edition', type=Path, help='Verified material .blend inside the destination')
    more.add_argument('--name', required=True, help='Name of another linked .blend cut in the source')
    more.add_argument('--expected', type=Path)
    render = sub.add_parser('check')
    render.add_argument('path', type=Path)
    render.add_argument('--frames', nargs='+', type=int)
    render.add_argument('--output', type=Path)
    render.add_argument('--width', default=1280, type=int)
    render.add_argument('--samples', default=32, type=int)
    render.add_argument('--threads', default=4, type=int)
    render.add_argument('--device', choices=local.DEVICES, default='CPU')
    render.add_argument('--freeze', action='store_true')
    render.add_argument('--sequence', action='store_true')
    render.add_argument('--exr', action='store_true')
    a = parser.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    if a.task == 'link':
        publish_linked(a)
    elif a.task == 'add':
        add_edit(a)
    else:
        photograph(a)


if __name__ == '__main__':
    main()

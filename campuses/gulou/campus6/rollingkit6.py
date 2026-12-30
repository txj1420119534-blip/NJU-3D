"""Deliver the corrected camera rig, actor, animation, exchange proofs and score.

Keep the original Gulou VI files and the pre-correction movie intact.
Extract this supplement beside campus.blend. Requires Python 3.11 or newer.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import zipfile


def read(f):
    return json.loads(f.read_text(encoding='utf8'))


def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()


def sha(f):
    if isinstance(f, bytes):
        return hashlib.sha256(f).hexdigest()
    with f.open('rb') as src:
        return digest(src)


def listing(files):
    return ''.join(f'{files[k]}  {k}\n' for k in sorted(files)).encode()


def require(condition, name):
    if not condition:
        raise ValueError(name)


def assemble(o):
    rig = o.library/'Gulou-Rolling.blend'
    manifest = o.library/'SHA256SUMS.txt'
    base = {line[66:]:line[:64] for line in manifest.read_text().splitlines()}
    audit = rig.with_suffix('.audit.json')
    linked = read(audit)
    require(len(linked['libraries']) == 11 and 'campus.blend' in linked['libraries'], 'Link count')
    references = {}
    for name, size in linked['libraries'].items():
        require(Path(name).name == name and name in base, name)
        source = o.library/name
        require(source.stat().st_size == size and sha(source) == base[name], name)
        references[name] = base[name]
    require(sha(rig) == linked['sha256'] and linked['size'] == rig.stat().st_size, 'Saved scene')
    take = read(o.cut/'edit.json')
    sweep = read(o.cut/'sweep.json')
    ruta = read(o.route)
    contact = read(o.contact)
    actor = read(o.rider.with_suffix('.json'))
    camera = sha(o.cut/'camera.txt')
    require((take['frames'], take['fps'], take['resolution'], linked['shutter']) == (576, 24, [3840, 1620], 136)
            and take['clock_start'] == linked['clock_start'] == 456
            and take['hash'] == linked['timeline'] == camera == sweep['poses_sha256']
            and linked['resolution'] == take['resolution'] and take['proof'] == sha(o.cut/'proof.txt')
            and sweep['measurements_sha256'] == sha(o.cut/'rays.csv')
            and not sweep['failures'] and sweep['frames'] == 576 and sweep['cuts'] == 7, 'Camera')
    require(sha(o.route) == take['route'] == actor['route'] == contact['route']
            and actor['track'] == take['source'] == ruta['track']
            and sha(o.rider) == take['rider'] == linked['rider']['sha256'] == actor['rider'] == contact['rider']
            and actor['drive']['tyres']['bearing'] == ruta['bearing']
            and contact['stage'] == sweep['geometry_sha256'] == ruta['bearing']['geometry']
            and contact['shutter'] == linked['shutter'] and not contact['control'], 'Actor or road')
    for which in ('front', 'rear'):
        side = contact[which]
        require(side['samples'] == 2970 and side['points_per_ring'] == 240 and
                1 < side['depth_mm'][0] <= side['depth_mm'][2] < 2 and
                55 < side['length_mm'][0] <= side['length_mm'][2] < 70, which)
    local = o.studio/'Gulou-Lane-Cyclist.blend'
    studio = read(local.with_suffix('.json'))
    report = read(o.checked/'checks.json')
    require(studio['file'] == local.name and studio['bytes'] == local.stat().st_size
            and studio['blend'] == sha(local) and studio['sha256'] == take['rider']
            and studio['keys'] == linked['rider']['keys'] == report['rider']['evaluated'] == 40051
            and studio['triangles'] == report['rider']['triangles'] == actor['triangles'] == 412632
            and studio['vertices'] == actor['vertices'] == 229179
            and report['camera']['evaluated'] == report['camera']['embedded_optical_samples'] == take['frames']
            and report['rider']['corners_over_tenth_degree'] == 0
            and report['camera']['position_mm'] < .03, 'Rig interchange')
    for axles in [studio['axles'], linked['rider']['axles'], report['rider']['transfer']['axles']]:
        require(axles['samples'] == 2961 and axles['max_mm'] < .06, 'Axle drift')
    audio = read(o.score.with_suffix('.json'))
    require(sha(o.score) == audio['hash'] and audio['duration'] == 27 and audio['edit'] == camera
            and audio['route'] == take['route'] and audio['rider'] == take['rider']
            and audio['stream']['channels'] == 2 and int(audio['stream']['sample_rate']) == 48000, 'Score')

    files = {rig.name:rig, 'GULOU-ROLLING-BASE.txt':listing(references)}
    def add(s, path):
        name = 'Gulou-Rolling/' + s
        require(name not in files and not Path(name).is_absolute() and '..' not in Path(name).parts, name)
        files[name] = path
    add(audit.name, audit)
    for file in [o.score, o.score.with_suffix('.json'), local, local.with_suffix('.json')]:
        add(file.name, file)
    for label, key in [('Cyclist','rider'), ('Cameras','camera')]:
        model = o.exchange/f'Gulou-Lane-{label}.glb'
        test = o.exchange/f'{label}.json'
        data = read(test)
        issues = data['issues']
        require(sha(model) == report[key]['sha256'] and data['uri'] == model.name
                and data['info']['resources'][0]['storage'] == 'glb'
                and not issues['truncated'] and not (issues['numErrors'] or issues['numWarnings']), label)
        add(model.name, model)
        add('exchange/'+test.name, test)
    add('exchange/checks.json', o.checked/'checks.json')
    for name in ['edit.json','camera.txt','proof.txt','rays.csv','sweep.json']:
        add('timeline/'+name, o.cut/name)
    add('timeline/route.json', o.route)
    add('timeline/contact.json', o.contact)
    add('timeline/rider.json', o.rider.with_suffix('.json'))
    require(set(studio['preview']) == {'road','chain','back','grip','face','tread'}, 'Studio views')
    for name, row in studio['preview'].items():
        file = o.studio/(name+'.png')
        require(sha(file) == row['sha256'], name)
        add('studio/'+file.name, file)
    views = report['rider']['renders']
    require({s['image'] for s in views} == {'road.png','chain.png','grip.png','tread.png'}, 'Imported views')
    for item in views:
        file = o.checked/item['image']
        require(sha(file) == item['sha256'] and studio['preview'][file.stem]['frame'] == item['film']+1, file)
        add('exchange/'+file.name, file)
    shots = '\n'.join(f"{s['first']+1:03} – {s['stop']:03}    {s['title']}" for s in take['shots'])
    files['GULOU-ROLLING.txt'] = f"""南京大学鼓楼校区 · 骑过中大路    第六稿

骑行镜头按路面重新定位。将 Gulou-06-Blender.zip 解压到空目录，再把本包解压进去。
Gulou-Rolling.blend 与 campus.blend 同级。请保留文件间的相对路径。
Blender 4.5.16 LTS，米制，24 帧每秒。总装可继续调整灯光、相机、落叶和人物。
没有拷贝总装的 11 份链接文件。可用 GULOU-ROLLING-BASE.txt 核对它们的 SHA-256。
GULOU-ROLLING-SHA256.txt 记录本包的其余文件。读取场景无需启用脚本。

{shots}

共 576 个摄影帧。片尾另加 72 帧片名。声音位于 Gulou-Rolling 文件夹内，
把 FLAC 第一个采样对准第 1 帧。摄影程序的体积光、阴影、色彩与 Cycles 有差异。
Gulou-Lane-Cyclist.blend 可独立打开，供编辑人物和自行车。它使用原正片的时间轴。
独立文件中的第 541 至 870 帧对应短片第 85 至 414 帧。不要再导入旧版骑手。

Gulou-Lane-Cameras.glb 从 0 秒放置，Gulou-Lane-Cyclist.glb 从 3.5 秒放置。
17.25 秒隐藏骑手。请按 timeline/edit.json 的镜头区间切换相机。
该表以 0 起算，stop 为下一段首帧。各帧光学参数见 camera.txt 和 GLB 附加数据。
通用引擎中需恢复焦距、快门、景深与顶点色材质。未验证 Unity 或 UE5 导入。
studio 与 exchange 文件夹保留 Blender 原始及 GLB 重新导入后的实渲图。

骑手、秋日光线、落叶、路面厚度与轮胎受载量是场景设定。行驶路线和建模精度见
campuses/gulou/notes/bearing-06.md。轮胎与路面约 1.5 毫米的相交用于表现压缩。
底图与衍生数据来自 © OpenStreetMap contributors
https://www.openstreetmap.org/copyright    ODbL 1.0
""".encode()
    require(not set(files).intersection(base), 'Base file conflict')
    return files, references, take


def write(o):
    require(o.out.suffix == '.zip' and not o.out.with_suffix('.json').exists(), 'Output exists')
    files, references, take = assemble(o)
    hashes = {k:sha(v) for k,v in files.items()}
    table = 'GULOU-ROLLING-SHA256.txt'
    files[table] = listing(hashes)
    with zipfile.ZipFile(o.out, 'x') as out:
        for name, source in sorted(files.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            if Path(name).suffix not in {'.blend', '.png', '.flac'}:
                info.compress_type = zipfile.ZIP_DEFLATED
            with out.open(info, 'w') as target:
                if isinstance(source, bytes):
                    target.write(source)
                else:
                    with source.open('rb') as stream:
                        shutil.copyfileobj(stream, target, 1 << 20)
    with zipfile.ZipFile(o.out) as check:
        require(sorted(check.namelist()) == sorted(files) and check.read(table) == listing(hashes), 'Members')
        for name, expected in hashes.items():
            with check.open(name) as stream:
                require(digest(stream) == expected, name)
    detail = dict(file=o.out.name, bytes=o.out.stat().st_size, sha256=sha(o.out), linked=references,
                  frames=take['frames'], rider=take['rider'], edit=take['hash'], members=len(files), files=hashes)
    with o.out.with_suffix('.json').open('x') as f:
        json.dump(detail, f, indent=2)
    print(o.out, detail['bytes'], detail['members'], detail['sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['library','cut','route','rider','contact','studio','exchange','checked','score','out']:
        parser.add_argument(key, type=Path)
    write(parser.parse_args())

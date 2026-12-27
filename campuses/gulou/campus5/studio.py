"""Make a self-contained Blender-only delivery. Keep all library paths relative."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED

HERE = Path(__file__).resolve().parent
ROOT = 'Gulou-05-Studio/'
LIBRARIES = ('east','west','museum','hall','north','quads')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def main(folder,target):
    files = {name:folder/name for name in (
        'campus.blend','campus.json','shot.json','poses.txt','metric.json','look.json',
        'wind.json','grove.json','gate.json','roof.json','vegetation.json','course.png',
        'gulou.geojson','DATA.md','maps.json')}
    for key in LIBRARIES:
        obj=folder/(key+'.blend')
        note=folder/(key+'-craft.json')
        if sha(obj)!=json.loads(note.read_text())['sha256']:
            raise ValueError('Changed library '+key)
        files[obj.name]=obj
        files[note.name]=note
    files['local_cycles.py']=HERE/'local_cycles.py'
    readme=(HERE/'STUDIO.md').read_text()
    start=readme.index('- 在 `Gulou.html`')
    stop=readme.index('- 在 Blender 总装')
    readme=readme[:start]+'这是精简工程包。影片、对照页与图册另行下载。全片合成命令需另备原片音轨。\n\n'+readme[stop:]
    hashes={name:sha(p) for name,p in files.items()}
    hashes['README.md']=hashlib.sha256(readme.encode()).hexdigest()
    with ZipFile(target,'x',compression=ZIP_STORED) as z:
        for name,path in sorted(files.items()):
            z.write(path,ROOT+name)
        z.writestr(ROOT+'README.md',readme)
        z.writestr(ROOT+'SHA256SUMS',''.join(hashes[k]+'  '+k+'\n' for k in sorted(hashes)))
    with ZipFile(target) as z:
        for name,digest in hashes.items():
            with z.open(ROOT+name) as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=digest:
                    raise ValueError('Bad checksum for '+name)
    print(json.dumps(dict(filename=target.name,entries=len(hashes)+1,
                          sha256=sha(target),bytes=target.stat().st_size)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('target',type=Path)
    args=parser.parse_args()
    main(args.folder,args.target)

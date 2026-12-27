"""Build the screening copy and link every retained shot to its original."""
from pathlib import Path
import json,base64,sys,shutil,subprocess
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from screen import inspect
from compare4 import sha,read

def copy(src,dest):
    with src.open('rb') as f,dest.open('xb') as g:shutil.copyfileobj(f,g)

def release(folder,screen,out):
    out.mkdir(exist_ok=True,parents=True)
    v=folder/'views'
    matched=read(out/'matched.json')
    if len(matched)!=19 or any(len(r['sha256'])!=4 for r in matched.values()):
        raise ValueError('Missing matched comparisons')
    views={}
    for p in sorted(v.glob('*.png')):
        rec=read(p.with_suffix('.json'))
        if rec['engine']!='CYCLES' or rec['camera']!=p.stem:raise ValueError(p.stem)
        with Image.open(p) as im:
            if rec['pixels']!=list(im.size):raise ValueError('Dimensions')
            im.verify()
        views[p.stem]=dict(**rec,sha256=sha(p))
        if p.stem in matched and sha(p)!=matched[p.stem]['sha256'][-1]:
            raise ValueError(p.stem)
    if set(views)!=set(matched)|set('tower grass doorway hankou across lanterns'.split()):
        raise ValueError('View list')
    source=read(folder/'movie.json')
    if sha(folder/'Gulou.mp4')!=source['sha256']:raise ValueError('Source video hash')
    for name in ['campus.json','look.json','survey.json','fit.json','verified.json','vegetation.json','gate.json',
                 'north.json','terrain.png','atlas.html','Gulou.html','course.png']:
        copy(folder/name,out/name)
    for name in ['hankou','lanterns','tower','lobby','doorway']:
        with Image.open(v/(name+'.png'))as im:
            with (out/('view-'+name+'.jpg')).open('xb')as f:
                im.convert('RGB').save(f,format='JPEG',quality=94,subsampling=0,optimize=True)
    # Encode a smaller preview for Git. Validate both the frames and the stereo stream.
    movie=out/'Gulou.mp4'
    subprocess.run(['ffmpeg','-v','error','-n','-i',folder/'Gulou.mp4','-map','0:v','-map','0:a',
                    '-vf','scale=1152:648:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-crf','21',
                    '-preset','fast','-threads','3','-c:a','copy','-movflags','+faststart',movie],check=True)
    preview=screen/'preview'
    preview.mkdir()
    inspect(movie,preview,(1152,648))
    if movie.stat().st_size>48*1024**2:raise ValueError('Preview exceeds 48 MiB')
    for item in ['Gulou.pdf','compare.html','matched.json']:
        copy(out/item,folder/item)
    report=dict(baseline='1dc99b1c10a26e95bb495e79e0cc35d908ee6ad4',
                source=read(folder/'campus.json')['source'],views=views,
                motion_master=source,repository_preview=read(preview/'movie.json'),
                linked_scene=read(folder/'verified.json'),checksums={})
    for p in sorted(out.iterdir()):
        if p.is_file():report['checksums'][p.name]=dict(sha256=sha(p),bytes=p.stat().st_size)
    with (out/'manifest.json').open('x') as f:
        json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')
    copy(out/'manifest.json',folder/'manifest.json')
    # Optional single-file player for viewing away from the repository.
    body=(out/'Gulou.html').read_text()
    if body.count('src="Gulou.mp4"')!=1:raise ValueError('Video tag changed')
    embedded='src="data:video/mp4;base64,'+base64.b64encode(movie.read_bytes()).decode()+'"'
    with (screen/'Gulou.html').open('x')as f:f.write(body.replace('src="Gulou.mp4"',embedded))
    print('Verified',len(views),'views and two encodes')

if __name__=='__main__':
    release(*map(Path,sys.argv[1:]))

"""Bind public evidence to full resolution stills, movie streams and the Blender shot."""
from pathlib import Path
import sys,base64,json,shutil
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from compare5 import read,sha,main as compare
from portfolio5 import make,plates

def copy(a,b):
    with a.open('rb')as src,b.open('xb') as out:shutil.copyfileobj(src,out)

def release(first,second,third,fourth,folder,media,dest):
    dest.mkdir(exist_ok=True,parents=True)
    views=folder/'views'
    compare(first,second,third,fourth,views,dest)
    matched=read(dest/'matched.json')
    if len(matched)!=19 or any(len(r['sha256'])!=5 for r in matched.values()):raise ValueError('Missing fifth image')
    public=HERE.parents[2]/'docs/evidence'
    old=read(public/'campus-04/manifest.json')['views']
    prior=read(public/'campus-03/manifest.json')['views']
    manifest={}
    for img in sorted(views.glob('*.png')):
        rec=read(img.with_suffix('.json'))
        key=img.stem
        if rec['engine']!='CYCLES' or rec['camera']!=key:raise ValueError(key)
        with Image.open(img) as im:
            if rec['pixels']!=list(im.size):raise ValueError('Dimensions')
            im.verify()
        record=old.get(key) or prior[key]
        for name in ('pose','pixels','seed','samples','engine'):
            if rec[name]!=record[name]:raise ValueError((key,name))
        manifest[key]=dict(**rec,sha256=sha(img),reference='04' if key in old else '03')
        if key in matched and sha(img)!=matched[key]['sha256'][-1]:raise ValueError(key)
    if len(manifest)!=43 or not old.keys()<=manifest.keys():raise ValueError('Incomplete stills')
    plates(first,second,third,fourth,views,dest)
    make(first,second,third,fourth,folder,media,dest/'Gulou.pdf')
    for key in ['tower','hankou','doorway','lobby','gate','courts']:
        with Image.open(views/(key+'.png')) as im:
            with (dest/('view-'+key+'.jpg')).open('xb')as f:
                im.convert('RGB').save(f,format='JPEG',quality=94,subsampling=0,optimize=True)
    for name in ['campus.json','gate.json','vegetation.json','wind.json','look.json','roof.json','Gulou.html','course.png']:
        copy(folder/name,dest/name)
    for path,name in [(folder/'Gulou.mp4','movie'),(folder/'Passages.mp4','short'),(media/'Gulou.mp4','web')]:
        if sha(path)!=read(media/(name+'.json'))['sha256']:raise ValueError('Movie hash')
    copy(media/'Gulou.mp4',dest/'Gulou.mp4')
    copy(media/'movie.json',folder/'movie.json')
    for name in ['Gulou.pdf','compare.html','matched.json','editions.jpg','terrace.jpg']:copy(dest/name,folder/name)
    record=dict(baseline='11c0b8ffd191c974834a27cd206d8a548298f8e6',source=read(folder/'campus.json')['source'],
                views=manifest,motion_master=read(media/'movie.json'),repository_preview=read(media/'web.json'),
                selected=read(media/'short.json'),camera_path=sha(folder/'poses.txt'),
                libraries={p.name:sha(p)for p in sorted(folder.glob('*.blend'))},
                checksums={p.name:dict(sha256=sha(p),bytes=p.stat().st_size)for p in sorted(dest.iterdir())if p.is_file()})
    with (dest/'manifest.json').open('x')as f:
        json.dump(record,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')
    copy(dest/'manifest.json',folder/'manifest.json')
    body=(dest/'Gulou.html').read_text()
    if body.count('src="Gulou.mp4"')!=1:raise ValueError('Video tag changed')
    encoded='src="data:video/mp4;base64,'+base64.b64encode((dest/'Gulou.mp4').read_bytes()).decode()+'"'
    with (media/'Gulou.html').open('x')as f:f.write(body.replace('src="Gulou.mp4"',encoded))
    print('Published',len(manifest),'stills,',len(matched),'five-edition shots and three videos')

if __name__=='__main__':release(*(Path(x)for x in sys.argv[1:]))

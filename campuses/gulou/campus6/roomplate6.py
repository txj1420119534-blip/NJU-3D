"""Register one full-size still from a reconstructed room for the native album.

This imports only an exposure from roomlens6.py --still. Film frames,
thumbnails or a visually similar room shot are not substitutes. Control is
provided by the frame row in the unchanged stills6.csv and the room manifest.
"""
from pathlib import Path
from PIL import Image
import argparse,json,sys,os,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stills6 import sheet,read,SHEET,digest


def index(o):
    record=read(o.blend.with_suffix('.json'))
    shot=record['shot']
    if digest(o.blend)!=record['sha256'] or shot!='bottle':raise ValueError('Room')
    take=read(o.take/'edit.json')
    holes=read(o.take/'sweep.json')
    if (record['script']!=take['hash'] or holes['poses_sha256']!=record['script'] or holes['failures']
            or holes['geometry_sha256']!=record['source']):raise ValueError('Scene or track')
    track,=[r for r in take['shots'] if r['name']==shot]
    if (track['first'],track['frames'])!=(record['first'],record['frames']):raise ValueError('Cut')
    row,=[r for r in sheet(o.take) if r['name']==shot]
    f=row['frame']
    if not track['first']<=f<track['stop'] or row['gate']!='wide':raise ValueError('Frame')
    settings=o.input/'exposure.json'
    s=read(settings)
    w,h=s['size']
    if (s['engine']!='Cycles CPU' or not s['still'] or s['shutter']!=0. or s['shot']!=shot
            or s['track']!=take['hash'] or s['geometry']!=record['source'] or s['sha256']!=record['sha256']
            or w*27!=h*64):raise ValueError('Incompatible exposure')
    if not o.proof and ((w,h)!=(3840,1620) or s['samples']!=row['passes']):
        raise ValueError('Insufficient resolution or sampling')
    neg=o.input/f'F{f:04}.png'
    origin=read(neg.with_suffix('.json'))
    sha=digest(neg)
    if (origin['sha256']!=sha or origin['file']!=neg.name or origin['frame']!=f or
            origin['exposure']!=digest(settings) or origin['local']!=f-track['first']+1
            or origin['bytes']!=neg.stat().st_size):raise ValueError('Negative')
    with Image.open(neg) as pic:
        if pic.size!=(w,h) or pic.format!='PNG' or pic.mode!='RGB':raise ValueError('Image')
        pixels=hashlib.sha256(pic.tobytes()).hexdigest()
    name=row['filename']+'.png'
    source=dict(scene=record['source'],cameras=record['script'],plates=digest(SHEET),blend=record['sha256'],
                loose_shot=digest(neg.with_suffix('.json')),exposure=origin['exposure'])
    photo=dict(**row,source=source,mode='cycles',exposure=s,proof=o.proof,pixel_sha256=pixels,sha256=sha,
            bytes=origin['bytes'],height=h,width=w,samples=s['samples'],seconds=origin['seconds'],file=name)
    o.out.mkdir(parents=True)
    dst=o.out/name
    os.symlink(os.path.relpath(neg,o.out),dst)
    if not neg.samefile(dst) or digest(dst)!=sha:raise ValueError('Link')
    with dst.with_suffix('.json').open('x',encoding='utf8') as out:
        json.dump(photo,out,ensure_ascii=False,allow_nan=False,indent=2)
    print('Verified',name,w,h,s['samples'],sha)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('take','blend','input','out'):p.add_argument(k,type=Path)
    p.add_argument('--proof',action='store_true')
    index(p.parse_args())

"""Pack native Gulou VI stills as portable full-size photographic prints.

There is no cropping, enlargement, compositing or colour correction here.
The originals and the raw 8 bit RGB checksums stay in the exposure records.
"""
from pathlib import Path
import argparse,hashlib,io,json,math,sys,zipfile
import numpy as np
from PIL import Image,ImageCms
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stills6 import read,sheet,digest,SHEET
from loupe6 import assemble,topography

ATTRIBUTION='© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright'


def gather(o):
    source=sheet(o.take)
    cut=read(o.take/'sweep.json')
    if cut['failures']:raise ValueError('Camera clearance')
    plates={}
    common={}
    for folder in o.album:
        if not folder.is_dir():raise FileNotFoundError(folder)
        for p in folder.glob('*.json'):
            meta=read(p)
            if 'pixel_sha256' not in meta:continue
            i=meta['index']
            obj=source[i-1]
            key=meta['name']
            if not o.proof and key in plates:raise ValueError(('Ambiguous negative',key))
            if o.proof and (meta['pose']!=obj['pose'] or meta['gate']!=obj['gate']):continue
            if (not 1<=i<=len(source) or any(meta[k]!=v for k,v in obj.items()) or
                    meta['file']!=obj['filename']+'.png'):raise ValueError(('Plate changed',key))
            h=2160 if obj['gate']=='flat' else 1620
            if not o.proof and (meta['proof'] or (meta['width'],meta['height'])!=(3840,h) or
                    meta['samples']!=obj['passes']):raise ValueError(('Insufficient sample',key))
            ids=meta['source']
            if ids['cameras']!=cut['poses_sha256'] or ids['scene']!=cut['geometry_sha256']:
                raise ValueError(('Revision',key))
            if not o.proof and ids['plates']!=digest(SHEET):raise ValueError(('Camera sheet',key))
            cycles=meta['mode']=='cycles'
            if cycles:
                s=meta['exposure']
                if (key!='bottle' or s['engine']!='Cycles CPU' or s['shot']!=key
                    or not s['still'] or s['shutter']!=0 or s['size']!=[meta['width'],meta['height']]
                    or s['samples']!=meta['samples'] or s['sha256']!=ids['blend']
                    or s['track']!=ids['cameras'] or s['geometry']!=ids['scene']
                    or len(ids['exposure'])!=64 or len(ids['loose_shot'])!=64):
                    raise ValueError(('Unverified Cycles still',key))
            assets=('scene','cameras') if cycles else ('scene','maps','field','irradiance','detail','cameras')
            for m in assets:
                if common.setdefault(m,ids[m])!=ids[m]:raise ValueError(('Different set',m))
            if key in {'stalls','balcony'} and 'slides' not in ids:raise ValueError('Missing slides')
            if key in {'track','return'} and not {'rider','leaves'}<=set(ids):raise ValueError('Street motion')
            if key=='return' and not ids.get('aerosol'):raise ValueError('No backlight pass')
            original=folder/meta['file']
            if digest(original)!=meta['sha256']:raise ValueError(('File hash',key))
            plates[key]=(original,meta)
    if set(plates)!={t['name'] for t in source}:raise ValueError('Incomplete plate set')
    return [plates[s['name']] for s in source]


def encode(f,record,quality,profile):
    with Image.open(f) as photo:
        photo.load()
        if (photo.format!='PNG' or photo.mode!='RGB' or photo.size!=(record['width'],record['height'])
                or hashlib.sha256(photo.tobytes()).hexdigest()!=record['pixel_sha256']):
            raise ValueError(('Pixel error',f))
        buf=io.BytesIO()
        photo.save(buf,'JPEG',quality=quality,subsampling=0,optimize=True,progressive=True,
                   icc_profile=profile)
        buf.seek(0)
        with Image.open(buf) as check:
            if check.size!=photo.size or check.mode!='RGB':raise ValueError('Print size or mode')
            # Accumulate in bands for low peak memory on 4K files.
            error=0.
            for y in range(0,check.height,128):
                box=(0,y,check.width,min(check.height,y+128))
                delta=np.asarray(check.crop(box),'f')-np.asarray(photo.crop(box),'f')
                error+=np.sum(delta*delta,dtype='d')
            psnr=10*math.log10((255**2*3*photo.width*photo.height)/max(1.,error))
            if psnr<33:raise ValueError(('Unexpected compression loss',f,psnr))
    raw=buf.getvalue()
    return raw,dict(file=record['filename']+'.jpg',sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),
                    rgb_psnr_db=round(psnr,3))


def pack(o):
    sources=gather(o)
    catalog=dict(edition='NJU-3D | Gulou VI',attribution=ATTRIBUTION,
                 ODbL='https://opendatacommons.org/licenses/odbl/1-0/',film_fps=24,
                 format='JPEG, sRGB, 4:4:4, progressive',quality=o.quality,
                 proof=o.proof,files=[])
    profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    ImageCms.ImageCmsProfile(io.BytesIO(profile))
    index={}
    with zipfile.ZipFile(o.out,'x',allowZip64=True) as z:
        def store(name,b):
            item=zipfile.ZipInfo(name)
            item.external_attr=0o100644<<16
            z.writestr(item,b)
            index[name]=hashlib.sha256(b).hexdigest()
        for src,plate in sources:
            raw,data=encode(src,plate,o.quality,profile)
            catalog['files'].append(dict(jpeg=data,negative=plate))
            store(data['file'],raw)
            print(data['file'],data['bytes'],data['rgb_psnr_db'],flush=True)
        if o.plan:catalog['plan']=topography(catalog,o.plan)
        store('index.json',json.dumps(catalog,ensure_ascii=False,allow_nan=False,indent=2).encode())
        store('Gulou.html',assemble(catalog,z.read))
        store('说明.txt',('梧桐深处 · 南京大学鼓楼校区第六稿\n\n'
            '请完整解压本册并打开 Gulou.html。点按底片切换，双击放大，拖动查看细部。\n'
            '按 H 可隐藏地名，按 I 查看镜头和推定依据。也可以直接打开每幅 JPEG。\n'
            '本册为建模工程的独立静帧。每幅按相应机位重新曝光，保留全画幅。\n'
            'JPEG 采用 sRGB 和 4∶4∶4 色度取样。index.json 中 jpeg 指本包图像，negative 指生成它的摄影记录。\n'
            'frame 从零计，空值表示独立机位。第七幅为另设的逆光机位，人物为虚构。\n'
            '建筑、陈设、人物与季节均含推定，不能用于测量或导航。\n\n'
            '底图及衍生数据 '+ATTRIBUTION+'\nhttps://opendatacommons.org/licenses/odbl/1-0/\n').encode('utf-8-sig'))
        store('SHA256SUMS.txt',''.join(f'{v}  {k}\n' for k,v in index.items()).encode())
    with zipfile.ZipFile(o.out) as z:
        if len(z.infolist())!=34 or set(z.namelist())!=set(index):raise ValueError('Incomplete zip')
        for name,expected in index.items():
            if hashlib.sha256(z.read(name)).hexdigest()!=expected:raise ValueError(('Archive',name))
    print('Verified',len(sources),'pictures',o.out.stat().st_size,digest(o.out),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('take',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('album',nargs='+',type=Path)
    p.add_argument('--quality',default=96,type=int)
    p.add_argument('--plan',type=Path)
    p.add_argument('--proof',action='store_true')
    a=p.parse_args()
    if not 93<=a.quality<=99:raise ValueError('JPEG quality')
    pack(a)

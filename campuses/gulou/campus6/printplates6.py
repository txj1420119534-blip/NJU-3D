"""Make a still set with one pre-print half EXR and coverage masks.

These images share the existing campus scene, lens and light path.
The EXR is the average of the primary-camera samples including indirect
occlusion, before exposure, white balance and highlight compression.
No tone mapping, rescaling or gamma curve is applied to the masks.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

# Read only files written by this process and its registered checksums.
# Do not change codec availability globally.
os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import cv2 as cv
import numpy as np
from PIL import Image,ImageCms

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from finishlist6 import TAGS
from stockcheck6 import digest,identify,checklog

TAGS=(*TAGS,'sky')
cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)


def hashbytes(b):
    return hashlib.sha256(b).hexdigest()


def write(z,records,name,data):
    if name in records:raise ValueError('Duplicate file '+name)
    info=zipfile.ZipInfo(name)
    info.external_attr=0o100644<<16
    z.writestr(info,data)
    records[name]=dict(sha256=hashbytes(data),bytes=len(data))


def save_image(z,files,name,arr,opts):
    ext=Path(name).suffix
    ok,buf=cv.imencode(ext,arr,opts)
    if not ok:raise ValueError('Cannot encode '+name)
    decoded=cv.imdecode(buf,cv.IMREAD_UNCHANGED)
    ref=arr.astype('e').astype('f') if ext=='.exr' else arr
    if not (np.isfinite(decoded).all() and np.array_equal(decoded,ref)):
        raise ValueError('Data changed '+name)
    data=buf.tobytes()
    write(z,files,name,data)
    return dict(error=float(np.max(np.abs(decoded-ref))) if ext!='.exr' else
                float(np.max(np.abs(decoded-arr))))


def raw(stream,n):
    b=stream.read(n)
    if len(b)!=n:raise ValueError(('Camera pipe ended early',len(b),n))
    return b


def separate(stream,z,files,name,w,h,spp):
    rgb=np.frombuffer(raw(stream,w*h*12),'<f4').reshape(h,w,3)
    if not np.isfinite(rgb).all() or not np.max(rgb)<65504 or np.min(rgb)<-65504:
        raise ValueError('Outside half range')
    item=dict(name=name,space='scene-linear, working RGB, uncalibrated',float32_rgb_sha256=hashbytes(rgb),
              minimum=float(np.min(rgb)),maximum=float(np.max(rgb)),above_one=int((rgb.max(-1)>1.).sum()),
              exr=name+'.exr',matte=[],half=True)
    item['rounding']=save_image(z,files,item['exr'],rgb[:,:,::-1],
        [cv.IMWRITE_EXR_TYPE,cv.IMWRITE_EXR_TYPE_HALF,cv.IMWRITE_EXR_COMPRESSION,cv.IMWRITE_EXR_COMPRESSION_ZIP])
    del rgb
    hits=np.frombuffer(raw(stream,w*h*len(TAGS)),np.uint8).reshape(h,w,len(TAGS))
    total=hits.sum(-1,dtype=np.uint16)
    if np.any(total!=spp):raise ValueError('Incomplete masks')
    # Round the cumulative sum rather than the individual layers. The
    # masks still add to exactly 65535 across a subpixel colour boundary.
    accum=np.zeros((h,w),np.uint16)
    prev=np.zeros_like(accum)
    for j,key in enumerate(TAGS):
        count=hits[:,:,j]
        if not np.any(count):continue
        accum+=count
        now=((accum.astype(np.uint32)*65535+spp//2)//spp).astype(np.uint16)
        mask=now-prev
        prev=now
        path=f'Mattes/{j:02}-{key}.png'
        save_image(z,files,path,mask,[cv.IMWRITE_PNG_COMPRESSION,4])
        item['matte'].append(dict(layer=key,file=path,samples=int(count.sum()),
            pixels=int(np.count_nonzero(mask)),fractional=int(((mask>0)&(mask<65535)).sum())))
    if np.any(prev!=65535) or sum(e['samples'] for e in item['matte'])!=w*h*spp:
        raise ValueError('Unexpected category count')
    print('Masks',len(item['matte']),'over one',item['above_one'],'peak',item['maximum'],flush=True)
    return item


def materials():
    return ('南京大学鼓楼校区 · 第六稿 · 砖石与叶脉\n\n'
      'Prints 中为印片后的 JPEG，选自同一条摄影机轨道，每个角度单独重新追踪光线。\n'
      'EXR 是工作空间线性 RGB 的相机颜色。打开时按场景线性读取，先调曝光再套显示变换。\n'
      '它保留着色、空气透视和近处遮蔽，不含本片的高光抑制、显影曲线、暗角、光晕与颗粒。\n'
      '工作空间以线性 sRGB 为使用假设，没有现场测色标定。EXR 数值允许大于 1。\n'
      'Matte 只对应 EXR 和同名机位的 JPEG。以 16 位单通道、非彩色数据导入，不用 sRGB 转换。\n'
      '每像素所有通道合计 65535。白色表示样本全部在这一类表面，灰阶表示一部分。\n'
      '分类依据主光线第一次相交的材质槽。包含玻璃本身，不跟随镜中像或穿透后的景物。\n'
      '这是按材质分类的覆盖率，不能从中独立还原被遮挡的物体或单独分离反射照明。\n'
      'base 原材质，masonry 砖墙，fired 单砖，stone 石，road 路面，bark 树皮，wood 木作，\n'
      'tile 瓦，lime 抹灰，stripe 标线，enamel 珐琅涂层，metal 金属，pane 玻璃，\n'
      'foliage 树叶，grass 草，blade 爬山虎叶片，sky 无几何命中。无覆盖的通道不写文件。\n\n'
      '外观、光线与材质为三维视觉复原。Poly Haven CC0 · https://polyhaven.com/license\n'
      'brick_wall_08 · Amal Kumar\nasphalt_07 · Charlotte Baglioni\nbark_platanus · Dimitrios Savva\n'
      'fine_grained_wood / grey_plaster · Rob Tuytel\ngranular_concrete · Dario Barresi / Michael Jenkins\n'
      '© OpenStreetMap contributors · https://www.openstreetmap.org/copyright · ODbL 1.0\n'
      'https://github.com/txj1420119534-blip/NJU-3D · dev/gulou/campus-06\n'
      '完整来源和各图的机位、摘要见 Sources.json 和 Manifest.json。\n').encode('utf8')


def check(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        doc=json.loads(z.read('Manifest.json'))
        files=doc['files']
        if len(set(names))!=len(names) or set(names)!={'Manifest.json',*files}:raise ValueError('Archive')
        w,h=doc['size']
        seen=0
        level=np.zeros((h,w),np.uint32)
        for name in files:
            data=z.read(name)
            if hashbytes(data)!=files[name]['sha256'] or len(data)!=files[name]['bytes']:
                raise ValueError(name)
            if name.endswith('.jpg'):
                with Image.open(io.BytesIO(data)) as im:
                    im.load()
                    if not im.info.get('icc_profile') or im.size!=(w,h):raise ValueError(name)
            elif name.endswith('.png'):
                mat=cv.imdecode(np.frombuffer(data,'B'),cv.IMREAD_UNCHANGED)
                if mat.shape!=(h,w) or mat.dtype!=np.uint16:raise ValueError('Mask format')
                level+=mat
                seen+=1
            elif name.endswith('.exr'):
                buf=cv.imdecode(np.frombuffer(data,'B'),cv.IMREAD_UNCHANGED)
                if (buf.shape!=(h,w,3) or buf.dtype!=np.float32 or not np.isfinite(buf).all() or
                    float(np.max(buf))!=float(np.float16(doc['linear']['maximum']))):
                    raise ValueError('EXR format')
        if seen!=len(doc['linear']['matte']) or not np.all(level==65535):raise ValueError('Reopened coverage')
        if [f for f in names if f.endswith('.exr')]!=[doc['linear']['exr']]:raise ValueError('Linear frame')
    print('Verified',path.name,path.stat().st_size,len(doc['plates']),'plates',seen,'mattes',digest(path))
    return doc


def take(o):
    out=o.out
    if out.suffix!='.zip' or out.exists() or out.with_suffix('.json').exists():raise FileExistsError(out)
    w=o.width;h=27*w//64
    if w%64 or not 256<=w<=6144 or not 1<=o.samples<=128:raise ValueError('Sampling or image size')
    edit=json.loads((o.roll/'edit.json').read_bytes())
    camera=o.roll/'camera.txt'
    track=camera.read_bytes().splitlines(keepends=True)
    if edit['hash']!=digest(camera) or len(track)!=edit['frames']:raise ValueError('Master edit')
    shots={s['name']:s for s in edit['shots']}
    names=o.names
    if not set(names)<=set(shots) or len(set(names))!=len(names) or o.hero not in names:
        raise ValueError('Check the selected shots and the hero frame')
    selected=[shots[k]['first']+shots[k]['frames']//2 for k in names]
    path=out.with_suffix('.work')
    path.mkdir()
    take=path/'camera.txt'
    with take.open('xb') as f:f.write(b''.join(track[i] for i in selected))
    stage=o.stage
    canon=[stage/'survey.geo',stage/'film.bin',o.maps,stage/'sight06H.field',stage/'front.light']
    cmd=[o.exe.resolve(),canon[0],o.maps,take,str(w),str(h),str(o.samples),*canon[3:]]
    proof=dict(size=[w,h],samples=o.samples,negative={p.name:digest(p) for p in canon},
        picture_edit=edit['hash'],camera=digest(take),renderer=digest(o.exe),plates=[],files={})
    identify(o.exe,proof,o.baked/'surface.bin')
    env=os.environ.copy()
    for k in ['NJU_PROJECTION','NJU_RIDER','NJU_PAINT6','NJU_LEAVES']:env.pop(k,None)
    env['NJU_PRINT6']=str(names.index(o.hero))
    srgb=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    files=proof['files']
    log=path/'camera.log'
    with zipfile.ZipFile(out,'x') as z:
        with log.open('xb') as err,subprocess.Popen(cmd,env=env,stdout=subprocess.PIPE,stderr=err) as proc:
            try:
                for i,(name,f) in enumerate(zip(names,selected,strict=True)):
                    b=raw(proc.stdout,w*h*3)
                    rel=f'Prints/{i+1:02}-{name}.jpg'
                    im=Image.frombytes('RGB',(w,h),b)
                    stream=io.BytesIO()
                    im.save(stream,'JPEG',quality=96,subsampling=0,optimize=True,icc_profile=srgb)
                    write(z,files,rel,stream.getvalue())
                    proof['plates'].append(dict(key=name,title=shots[name]['title'],frame=f,
                          camera=list(map(float,track[f].split())),raw_rgb=hashbytes(b),file=rel))
                    print(name,rel,files[rel]['bytes'],flush=True)
                    del b,stream,im
                    if name==o.hero:proof['linear']=separate(proc.stdout,z,files,name,w,h,o.samples)
                if proc.stdout.read(1) or proc.wait()!=0:raise ValueError('Malformed camera output')
            finally:
                if proc.poll() is None:
                    proc.stdout.close()
                    proc.wait()
        checklog(log,proof)
        if log.read_text().count('Separation6 ')!=1:raise ValueError('A single linear output expected')
        write(z,files,'Sources.json',(HERE/'patina6.json').read_bytes())
        write(z,files,'Readme.txt',materials())
        write(z,files,'Camera.txt',take.read_bytes())
        z.writestr('Manifest.json',json.dumps(proof,ensure_ascii=False,allow_nan=False,indent=2).encode())
    if check(out)!=proof:raise ValueError('Readback mismatch')
    with out.with_suffix('.json').open('x') as f:
        json.dump(dict(file=out.name,bytes=out.stat().st_size,sha256=digest(out),**proof),
            f,indent=2,allow_nan=False,ensure_ascii=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('stage','maps','roll','exe','baked','out'):p.add_argument(k,type=Path)
    p.add_argument('--names',nargs='+',required=True)
    p.add_argument('--width',type=int,default=3840)
    p.add_argument('--samples',type=int,default=24)
    p.add_argument('--hero',default='threshold')
    take(p.parse_args())

"""Build a reproducible, CPU-readable finish library. No survey edits or installs.

CC0 photographs are external inputs. Six data sets share a common packing
of linear reflectance ratios, GL tangent X/Y, roughness, AO and spare. The
eight vine patches use original modelling UVs. Albedo, slope and structure
are generated from one plant skeleton per patch, independent of camera/time.
"""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request
import zlib

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SCANS = ('brick_wall_08', 'asphalt_07', 'bark_platanus', 'fine_grained_wood',
         'granular_concrete', 'grey_plaster')
IDS = ('brick', 'asphalt', 'plane', 'timber', 'aggregate', 'wash')


def inputs(folder, download=False):
    src = json.loads((HERE / 'patina6.json').read_text())
    if set(src) != set(SCANS):
        raise ValueError('Unexpected manifest')
    if download:
        folder.mkdir(exist_ok=True, parents=True)
    for key in SCANS:
        spec = src[key]
        if spec['license'] != 'CC0-1.0' or len(set(spec['metres'])) != 1:
            raise ValueError(key)
        paths = {}
        for channel, asset in spec['files'].items():
            url = asset['url']
            if not url.startswith('https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/'+key+'/'):
                raise ValueError(url)
            path = folder / url.split('/')[-1]
            if download and not path.exists():
                req = urllib.request.Request(url, headers={
                    'User-Agent': 'NJU-3D-Gulou/0.6 (github.com/txj1420119534-blip/NJU-3D)'})
                with urllib.request.urlopen(req, timeout=70) as body:
                    b = body.read(asset['bytes']+1)
                if len(b) != asset['bytes'] or hashlib.sha256(b).hexdigest() != asset['sha256']:
                    raise ValueError('Check download '+str(path))
                with path.open('xb') as f:
                    f.write(b)
            if path.stat().st_size != asset['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest() != asset['sha256']:
                raise ValueError('Wrong file '+str(path))
            paths[channel] = path
        yield key, paths, spec['metres'][0]


def packed(x):
    return np.clip(np.rint(x * 255), 0, 255).astype('u1')


def scan(files):
    def read(k, mode):
        with Image.open(files[k]) as im:
            if im.size != (1024, 1024) or im.format != 'JPEG':
                raise ValueError(str(files[k]))
            # Texture coordinates increase up. Only the tangent-space
            # green channel is *not* inverted on an OpenGL normal map.
            return np.asarray(im.convert(mode), dtype='f')[::-1] / 255
    rgb = read('Diffuse', 'RGB')
    rgb = np.where(rgb < .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
    avg = rgb.mean((0, 1), dtype='d')
    rel = rgb / avg
    n = read('nor_gl', 'RGB')[:, :, :2]
    # Remove the measurable DC bias of the rectified scan normal. Keep
    # the low frequencies in the reflectance and micro-scale channels.
    n = n - n.mean((0, 1), dtype='d') + .5
    r = read('Rough', 'L')
    a = read('AO', 'L')
    tex = np.dstack([rel / 3, n, r, a, np.zeros_like(r)])
    return packed(tex), dict(linear=avg.tolist(), rough=float(r.mean()), ao=float(a.mean()))


def vine(index):
    """8 distinct palmate networks. Coordinates follow the generated 'Blade' UV."""
    s = 512
    rng = np.random.default_rng(6143 + index*107)
    def grid(n):
        g = rng.uniform(-1, 1, (n, n)).astype('f')
        return cv2.resize(g, (s, s), interpolation=cv2.INTER_CUBIC)
    def soften(im, sigma):
        return cv2.GaussianBlur(im, (0, 0), sigma)
    y, x = np.mgrid[:s, :s].astype('f')
    x = (x+.5)/s*2.4-1.2
    y = 1.5-(y+.5)/s*2.4
    # Cell-sized noise and a smaller, shallow reticulate network.
    mottling = .52*grid(8)+.30*grid(22)+.18*grid(58)
    grain = .53*grid(95)+.47*grid(211)
    lattice = np.full((s, s), 255, dtype='u1')
    for i in range(1300):
        a,b = rng.integers(0, s, 2)
        lattice[b,a] = 0
    _, regions = cv2.distanceTransformWithLabels(
        lattice, cv2.DIST_L2, cv2.DIST_MASK_5, labelType=cv2.DIST_LABEL_PIXEL)
    cells = ((np.roll(regions, 1, 1) != regions) | (np.roll(regions, 1, 0) != regions)).astype('f')
    cells = soften(cells, .74)
    fine, thick = [np.zeros((s,s), dtype='u1') for _ in range(2)]
    def coord(p):
        return tuple(np.rint((np.array([p[0]+1.2, 1.5-p[1]])*s/2.4)).astype(int))
    def segment(a,b,width,value,drawer):
        # A tapered, bowed rib. Side veins share the actual origin point.
        vec = b-a
        bow = np.array([-vec[1],vec[0]])*rng.uniform(-.1,.1)
        def point(t):
            return a+t*vec+bow*(4*t*(1-t))
        p = coord(a)
        for k in range(1,10):
            t = k/9
            q = coord(point(t))
            cv2.line(drawer,p,q,int(value*(1-.42*t)),max(1,round(width*(1-.79*t))),cv2.LINE_AA)
            p = q
        return point
    def rib(a,b,width,n,reach):
        path = segment(a,b,width,245,thick)
        v = (b-a)/np.linalg.norm(b-a)
        side = np.array([-v[1],v[0]])
        for j in range(n):
            for sign in (-1,1):
                t = (j+rng.uniform(.72,1.22))/(n+1)
                start = path(t)
                length = reach*rng.uniform(.8,1.12)*(1-.49*t)
                end = start+length*(v*rng.uniform(.57,1.03)+side*sign)
                second = segment(start,end,1.7,197,fine)
                for f in (.36,.71):
                    u = second(f)
                    segment(u,u+length*.27*(sign*side+v*(-.39 if f<.6 else 1.44)),1,102,fine)
    zero = np.array([0.,-.484])
    rib(zero, np.array([rng.uniform(-.057,.057),1.29]),5.4,9,.393)
    for k in (-1,1):
        rib(zero,np.array([k*1.05,rng.uniform(.24,.38)]),4.2,6,.285)
        rib(zero,np.array([k*.8,rng.uniform(-.4,-.22)]),2.7,4,.21)
    # Shape and dry margin follow the large five-lobed fan of the tower.
    half = [(.24,-.69),(.45,-.70),(.69,-.51),(.79,-.32),(.73,-.23),(.92,.06),
            (1.04,.35),(.60,.26),(.56,.49),(.44,.47),(.35,.75),(.26,.72),(.19,.99)]
    pts = [(0,-.52),*half,(0,1.28),*((-a,b) for a,b in reversed(half))]
    mask = np.zeros_like(thick)
    cv2.fillPoly(mask,[np.asarray([coord(p) for p in pts],dtype='i')],255)
    border = cv2.distanceTransform(mask,cv2.DIST_L2,5)
    edge = np.clip(1-border/(10+6*grid(11)),0,1)
    # Sparse, clustered oxidation with a narrow yellow halo.
    damage = np.zeros_like(mask)
    for _ in range(6+index*2):
        a,b = rng.integers(51,s-51,2)
        for j in range(rng.integers(2,8)):
            u,v = rng.normal([a,b],9)
            cv2.circle(damage,(round(u),round(v)),max(1,round(rng.exponential(1.57))),255,-1,cv2.LINE_AA)
    spot = soften(damage.astype('f')/255,.65)
    rim = np.clip(soften(spot,2.3)*2-spot,0,1)
    rib = soften(thick.astype('f')/255,1.18)
    branch = soften(fine.astype('f')/255,.93)
    vein = np.clip(.78*rib+.42*branch+.074*cells,0,1)
    curl = grid(13)
    relief = .91*rib+.34*branch+.091*cells+.54*mottling+.71*curl+.077*grain-.32*spot
    nx = -cv2.Sobel(relief,-1,1,0)*.148
    ny = -cv2.Sobel(relief,-1,0,1)*.148
    chlorophyll = .52+(.41*mottling+.093*grain+.14*rim+.14*edge)
    rough = .435+.093*curl+.072*grain+.125*vein+.19*edge+.28*spot
    return packed(np.dstack([vein,chlorophyll,edge,.5+.5*nx,.5+.5*ny,rough,spot,rim]))


def sheets(folder):
    """Pack the three non-colour channels into images indexed by island."""
    for label in ('anatomy','slope','speckle'):
        page = Image.new('RGB',(2048,1024))
        for i in range(8):
            with Image.open(folder/('blade_%s_%02d.png'%(label,i))) as im:
                if im.mode!='RGB' or im.size!=(512,512):
                    raise ValueError('Missing plant field')
                page.paste(im,((i%4)*512, (1-i//4)*512))
        with (folder/('blade_%s.png'%label)).open('xb') as out:
            page.save(out,format='PNG')


def make(folder, target, plants=False):
    cv2.setNumThreads(1)
    target.mkdir(exist_ok=False)
    meta, lengths, crc = {}, [], 0
    def put(im):
        nonlocal crc
        # Seven reductions to 8x8 / 4x4. Average physical quantities
        # before quantising, including slopes in signed tangent space.
        level = im.astype('f')
        for _ in range(8):
            raw = np.rint(level).astype('u1').tobytes()
            f.write(raw)
            crc = zlib.crc32(raw,crc)
            h = level.shape[0]//2
            level = level.reshape(h,2,h,2,8).mean(axis=(1,3))
    src = target/'surface.bin'
    with src.open('xb') as f:
        for key, paths, size in inputs(folder):
            pix, meta[key] = scan(paths)
            lengths.append(size)
            put(pix)
            print(key, size, f.tell(),flush=True)
        for i in range(8):
            leaf = vine(i)
            put(leaf)
            if plants:
                # Separate non-colour samples for the optional Blender nodes.
                # PNG channels are veins/pigment/edge, X/Y/rough, spot/rim.
                for label, start in [('anatomy',0),('slope',3),('speckle',6)]:
                    a = leaf[::-1,:,start:start+3]
                    if start==6:a=np.dstack([a,np.zeros_like(a[:,:,0])])
                    Image.fromarray(a).save(target/('blade_%s_%02d.png'%(label,i)),compress_level=6)
    if plants:sheets(target)
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    # Include this header (-include) in the camera. A different atlas
    # changes the executable, and therefore invalidates old film receipts.
    params = ','.join(str(float(a))+'f' for a in lengths)
    (target/'surface.hpp').write_text(
        '#pragma once\n#define NJU_PATINA6 1\nnamespace Patina6 {\n'
        f'inline constexpr unsigned crc={crc}u;\n'
        f'inline constexpr unsigned bytes={src.stat().st_size}u;\n'
        f'inline constexpr float sizes[]={{ {params} }};\n'
        f'inline constexpr const char* fingerprint="{digest}";\n'
        '}\n')
    doc = dict(source=hashlib.sha256((HERE/'patina6.json').read_bytes()).hexdigest(),
               textures=meta,metres=lengths,types=IDS,leaves=8,mips=8,sha256=digest,crc32=crc)
    (target/'surface.json').write_text(json.dumps(doc,indent=2,allow_nan=False)+'\n')
    print('Checked 24 inputs, eight blade sets, 8 MIP levels',src.stat().st_size,digest)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['fetch','bake'])
    p.add_argument('folder',type=Path)
    p.add_argument('target',type=Path,nargs='?')
    p.add_argument('--plants',action='store_true')
    o=p.parse_args()
    if o.mode=='fetch':
        for key,paths,metres in inputs(o.folder,True):print('Checked',key,len(paths),metres)
    elif o.target is None:p.error('Expected a new output directory')
    else:make(o.folder,o.target,o.plants)

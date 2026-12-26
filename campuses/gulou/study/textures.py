"""Periodic material maps, generated from metric patterns and seeded noise."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image


def generate(out):
    out.mkdir()
    rng = np.random.default_rng(1919)

    def field(n, size, ny=None):
        # Resample wrapped guard bands so slopes also meet across tile seams.
        ny = ny or n
        a = rng.normal(size=(ny,n)).astype('f')
        padded = Image.fromarray(np.pad(a, 2, 'wrap'))
        bx,by = 2*size//n,2*size//ny
        return np.asarray(padded.resize((size+2*bx,size+2*by),
                                        Image.Resampling.BICUBIC))[by:-by,bx:-bx]

    def maps(name, color, height, rough):
        # Height in texels. Image y points down and tangent +V points up.
        dx,dy = [(np.roll(height,1,k)-np.roll(height,-1,k))*.5 for k in (1,0)]
        normal = np.stack([dx,-dy,np.ones_like(dx)],-1)
        normal /= np.linalg.norm(normal,axis=-1)[...,None]
        for kind,data in [('normal',.5+.5*normal),('color',color),('rough',rough)]:
            Image.fromarray(np.clip(data*255+.5,0,255).astype('uint8')).save(
                out/f'{name}_{kind}.png',compress_level=2)

    # An inferred 440 × 120 mm laid module, 44 courses on a 5.28 m repeat.
    # Perturb the beds before picking row IDs so there are no cut joints.
    n = 2048
    grain,pits,dust,patina = (field(k,n) for k in (2048,512,128,16))
    y,x = (np.indices((n,n),dtype='f')+.5)/n
    y = y*44 + .004*grain + .009*pits + .008*dust + .019*patina
    row = np.floor(y).astype(np.int32) % 44
    x = x*12 + .5*(row%2) + .002*grain + .004*pits + .014*dust
    x += rng.uniform(-.23,.23,44).astype('f')[row]
    index = (row,np.floor(x).astype(np.int32)%12)
    tone,oxide,depth = rng.normal(size=(3,44,12)).astype('f')[:,index[0],index[1]]
    # Rounded, occasionally spalled arrises with a recessed lime bed.
    h = .12*(.5-abs(y%1-.5))
    w = .44*(.5-abs(x%1-.5))
    edge = np.minimum(w,h) - .002*np.maximum(0,1-abs(w-h)*80)**2
    chip = np.clip(-1.13-pits*.6-dust*.46-grain*.23,0,1)
    mask = np.clip((edge-.0025-.005*chip)*192,0,1)
    coarse = field(32,n)
    salt = np.clip(.52*coarse+.27*grain+.3*patina+.22*pits-.62,0,.8)
    water = np.clip(field(128,n,8)*.6+dust*.24+patina*.5,0,1)
    height = mask*(1.84+.27*depth)+.12*grain+.18*pits+.11*dust-.38*chip
    grey = (.448+.044*tone*mask+.031*grain+.027*pits+.026*dust+.017*coarse
            +.023*patina+.16*salt-.047*water-.105*chip+.083*(1-mask))
    warm = .007+.018*oxide*mask+.011*dust-.009*coarse
    rgb = np.stack([grey+.88*warm,grey+.006,grey-.013-warm],axis=-1)
    maps('brick',rgb,height,.79+.08*(1-mask)-.066*grain+.055*dust-.086*water)

    # Exposed stone, clay and varnished timber. No photographic textures.
    for key,code,rough in [('stone','b7af9f',.79),('sill','d6cdbb',.74),('plinth','807b71',.86),
                           ('tile','565961',.59),('ridge','65666a',.66),('slate','38383e',.72),
                           ('wood','49352a',.49),('panel','784336',.47)]:
        n = 1024 if key in ('stone','tile') else 512
        tint = np.array(list(bytes.fromhex(code)),dtype='f')/255
        grain,dust,fade = (field(k,n) for k in (n,n//4,16))
        if key in ('wood','panel'):
            streak = field(n//2,n,8)+field(32,n,4)
            f = .018*grain+.014*dust+.023*streak+.024*fade
            h = .06*grain+.062*streak+.02*dust
        else:
            clay = key in ('slate','ridge','tile')
            pores = np.clip(-1.42-grain*.77-dust*.64,0,1)
            f = (.024*grain+.023*dust+.019*fade+.025*field(64,n)-.135*pores)
            h = (.13*grain+.11*dust-.17*pores)*(.51 if clay else 1.)
        maps(key,tint+f[...,None],h,rough+.048*grain+.042*dust-.03*fade)


if __name__ == '__main__':
    generate(Path(sys.argv[1])/'textures')

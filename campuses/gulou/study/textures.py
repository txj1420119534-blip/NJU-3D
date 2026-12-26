"""Generated periodic smoke-grey brickwork, not sampled from photographs."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image

def generate(out):
    out.mkdir()
    rng = np.random.default_rng(1919)
    size = 1024

    def field(n):
        # Wrap both axes before resampling, keeping gradients continuous at UV seams.
        a = rng.normal(size=(n,n)).astype('f')
        padded = Image.fromarray(np.pad(a, 2, 'wrap'))
        s = (n+4)*size//n
        border = 2*size//n
        return np.asarray(padded.resize((s,s), Image.Resampling.BICUBIC))[border:-border,border:-border]

    def save(name, a):
        Image.fromarray(np.clip(255*a+.5,0,255).astype('uint8')).save(out/(name+'.png'))

    grain = field(512)
    pits = field(128)
    dust = field(32)
    patina = field(8)
    fleck = .021*grain+.024*pits+.023*dust+.025*patina
    for mat, code in [('stone','bcb4a7'),('sill','dfd7c8'),('plinth','89837a'),
                      ('tile','626772'),('ridge','78797f'),('slate','40414a')]:
        tint = np.array(list(bytes.fromhex(code)))/255.
        variation = (.6*fleck + .009*pits + .013*dust)[::2,::2]
        save(mat+'_color',tint + variation[...,None])
    y, x = np.mgrid[:size,:size].astype('f')/size
    y = y*24 + .006*grain + .009*pits + .01*dust
    row = np.floor(y).astype(int)
    x = x*8 + .5*(row%2) + .003*grain + .004*pits
    tone = rng.normal(size=(24,8))[row%24,np.floor(x).astype(int)%8]
    distance = np.minimum(.12*(.5-abs(y%1-.5)), .36*(.5-abs(x%1-.5)))
    edge = np.clip((distance-.0032)*180,0,1)
    relief = 1.26*edge+.14*dust+.17*pits+.066*grain+.32*tone
    dx,dy = [(np.roll(relief,1,k)-np.roll(relief,-1,k))*.5 for k in (1,0)]
    normal = np.stack([dx,-dy,np.ones_like(dx)],-1)
    normal /= np.linalg.norm(normal,axis=-1)[...,None]
    save("brick_normal",.5+.5*normal)
    grey = .435 + fleck*.83 + .039*tone*edge + .071*(1-edge)
    save("brick_color", grey[...,None] * np.array([1.025,1.,.949]) +
         (.014*dust+.016*tone)[...,None]*np.array([1.,0.,-1.]))
    save("brick_rough",.813-.058*grain+.04*dust+.082*(1-edge))


if __name__ == '__main__':
    generate(Path(sys.argv[1])/'textures')

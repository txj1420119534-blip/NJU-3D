"""Original repeatable material swatches. Values are generated in metric UV space.

This produces neutral, height-derived PBR detail. It is not a bake of the
Blender graph, a lighting bake, a photo texture or a measured surface scan.
"""
import io
from functools import lru_cache
import numpy as np
from PIL import Image

BONDS={'brick':(.53,.174,2,6),'paving':(1.04,.59,2,3),'tile':(.36,.42,4,4)}
PITCH={'timber':(1.4,.46),'stone':(1.2,1.2),'roof':(.92,.92),'lawn':(3.1,3.1),
       'turf':(2.23,2.23),'asphalt':(1.78,1.78),'soil':(2.51,2.51)}
PITCH.update({k:(w*n,h*m) for k,(w,h,n,m) in BONDS.items()})


def png(q):
    dest=io.BytesIO()
    Image.fromarray(np.rint(np.clip(q,0.,1.)*255).astype('u1')).save(dest,format='PNG',compress_level=7)
    return dest.getvalue()


@lru_cache(None)
def tile(kind,n=256):
    w,h=PITCH[kind]
    v,u=(np.indices((n,n),dtype=float)+.5)/n
    rng=np.random.default_rng(913+list(PITCH).index(kind)*29)

    def noise(a,b=None):
        b=a if b is None else b
        table=rng.random((b,a))-.5
        x=u*a;y=v*b
        i=x.astype(int);j=y.astype(int)
        X=x-i;Y=y-j
        X=X*X*(3-2*X);Y=Y*Y*(3-2*Y)
        return ((1-X)*((1-Y)*table[j,i]+Y*table[(j+1)%b,i])
                +X*((1-Y)*table[j,(i+1)%a]+Y*table[(j+1)%b,(i+1)%a]))

    normal_strength=.62
    if kind in BONDS:
        width,height,cols,rows=BONDS[kind]
        y=v*rows;j=y.astype(int)
        x=u*cols+(.5*(j%2) if kind=='brick' else 0.);i=x.astype(int)
        edges=np.minimum(width*(.5-abs(x-i-.5)),height*(.5-abs(y-j-.5)))
        amount=np.clip((edges-.002)/(.008 if kind!='tile' else .012),0,1)
        amount*=amount*(3-2*amount)
        band=(rng.random((rows,cols))-.5)[j,i%cols]
        variation=band*(.114 if kind=='brick' else .055)
        color=.718+(.232+variation)*amount+.055*noise(89,92)+.054*noise(199)
        z=.0047*amount+.0008*noise(137)+.0005*noise(216)
    elif kind=='timber':
        grain=noise(5,89)+.42*noise(21,137)
        color=.937+.117*grain+.07*noise(22,114)
        z=.0009*grain
    elif kind in ('lawn','turf','soil'):
        rough=.7*noise(8)+.61*noise(31)+.85*noise(122)+.42*noise(214)
        color=.902+.177*rough
        z=.023*rough
        normal_strength=.39
    else:
        grain=noise(91)+noise(193)*.87+.66*noise(39)
        color=.946+(.118 if kind=='asphalt' else .07)*grain
        z=(.0017 if kind=='asphalt' else .00084)*grain
    gx=(np.roll(z,-1,axis=1)-np.roll(z,1,axis=1))*n/(2*w)
    gy=(np.roll(z,-1,axis=0)-np.roll(z,1,axis=0))*n/(2*h)
    normals=np.stack((-gx,-gy,np.ones_like(gx)),axis=-1)
    normals/=np.linalg.norm(normals,axis=-1,keepdims=True)
    return png(np.repeat(color[...,None],3,axis=-1)),png(normals*.5+.5),normal_strength

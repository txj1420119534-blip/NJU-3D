"""Sample Blender's active AgX display transform for the local motion renderer."""
import argparse
from pathlib import Path
import struct
import tempfile

import bpy
import numpy as np


def chart(path):
    # Linear Rec.709, log sampling to preserve precision over 16 stops.
    n = 65
    v = np.arange(n,dtype='f')*(16./(n-1))
    v = (np.exp2(v)-1.)/512.
    b,g,r = np.meshgrid(v,v,v,indexing='ij')
    rgba = np.stack([r,g,b,np.ones_like(r)],axis=3)
    scene = bpy.context.scene
    scene.display_settings.display_device = 'sRGB'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.
    scene.view_settings.gamma = 1.
    scene.render.dither_intensity = 0.
    im = bpy.data.images.new('Scene linear patches',n*n,n,float_buffer=True)
    im.colorspace_settings.name = 'Linear Rec.709'
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '16'
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        f = str(Path(temp)/'grade.png')
        im.save_render(f,scene=scene)
        # Mark the displayed values as raw on the second import. The strip
        # is read in Blender's lower-left pixel order in both directions.
        out = bpy.data.images.load(f,check_existing=False)
        out.colorspace_settings.name = 'Non-Color'
        data = np.empty(rgba.size,'f')
        out.pixels.foreach_get(data)
        result = data.reshape(rgba.shape)[:,:,:,:3]
        print('Display response',result[::8,::8,::8][np.diag_indices(9,3)][:,0].round(4))
    if np.min(result)<0 or not np.isfinite(result).all() or result[-1,-1,-1,0]<.95:
        raise ValueError('Invalid display conversion')
    with path.open('xb') as handle:
        handle.write(struct.pack('<8sI',b'XLlook01',n))
        result.astype('<f4').tofile(handle)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    chart(p.parse_args().output)

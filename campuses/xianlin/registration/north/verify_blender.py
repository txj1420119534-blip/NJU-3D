"""Project the solved 3D controls through the unmodified assembly camera helper."""
from pathlib import Path
import json
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent/'campus'))
from studio import camera


def verify(path):
    cams = json.loads((path/'cameras.json').read_text(encoding='utf8'))
    points = json.loads((path/'projection.json').read_text(encoding='utf8'))
    if set(cams) != set(points) or len(cams) != 6:
        raise RuntimeError('Expected six matching frames')
    # Standalone, transient scene only. The current assembly is never edited.
    scene = bpy.data.scenes.new('XL registration check')
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1.
    cameras = {k: camera(scene.collection, k, **v) for k, v in cams.items()}
    scene.view_layers[0].update()
    for k, eye in cameras.items():
        errors = []
        for xyz, screen in points[k]:
            x, y, z = world_to_camera_view(scene, eye, Vector(xyz))
            if z <= 0:
                raise ValueError('Control behind '+k)
            errors.append(np.array([x*1600, (1-y)*900])-screen)
        delta = np.max(np.abs(errors))
        print(k, len(errors), 'max component error %.5f px'%delta)
        if not delta < .05:
            raise ArithmeticError('Mismatched projection in '+k)


if __name__ == '__main__':
    verify(Path(sys.argv[1]))

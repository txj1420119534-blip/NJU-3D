"""Require the six rotated profiles to fit, and reject a 17% narrower frame."""
import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio import FACADES,shown,margin,settings
from frame import dump

VIEWS=("PolyFront","PolySide","PolyBack","PolyLeft","PolyStoreFront","PolyStoreBack")


def test(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    settings(scene,800,7,3)
    objects=[(o,o["part"],o.hide_render) for o in scene.objects if "part" in o]
    result={}
    for key in VIEWS:
        cam=scene.objects["pk_view_"+key]
        for o,name,hidden in objects:o.hide_render=hidden or not shown(name,FACADES[key])
        bpy.context.view_layer.update()
        borders=margin(scene,cam,objects)
        width=cam.data.ortho_scale
        cam.data.ortho_scale*=.83
        bpy.context.view_layer.update()
        try:
            margin(scene,cam,objects)
        except ValueError as error:
            if not str(error).startswith("cropped orthographic view "):raise
            result[key]=dict(width_m=width,edges=borders,rejected=str(error))
        else:raise AssertionError(key)
        finally:cam.data.ortho_scale=width
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    dump(args.out,test(args.model))

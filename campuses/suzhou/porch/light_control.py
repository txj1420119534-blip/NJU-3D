"""Lighting control only: n8 meshes, cameras and unrevised Blender lights."""
from pathlib import Path
import argparse
import sys

sys.path.append(str(Path(__file__).resolve().parent))
from exchange8 import settings
from fixtures import RIG
import blender


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path)
    p.add_argument('folder',type=Path)
    args=p.parse_args()
    with settings(args.site,use_bpy=False):
        blender.main(argparse.Namespace(model=args.site,file=args.folder,
            assets=list(RIG),active=None,groups=None))

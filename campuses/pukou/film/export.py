"""Pack source meshes and separate similarity transforms. Little-endian."""
from pathlib import Path
import argparse
import json
import struct
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'survey'))
from room_light import trailer

STYLES=["matte","grass","wall","alloy","glass","window","water","leaf","paver","beam","asphalt","wood","concrete","curtain","ceramic","courses"]


def pack(root,route,path):
    scene=json.loads((root/"scene.json").read_text())
    shots=json.loads(route.read_text())
    with np.load(root/"meshes.npz",allow_pickle=False) as meshes,path.open("xb") as stream:
        frames=np.array(shots["frames"],dtype="<f4")
        stream.write(b"PKE2")
        stream.write(struct.pack("<III",len(scene["materials"]),len(frames),len(scene["parts"])))
        for mat in scene["materials"]:
            stream.write(bytes.fromhex(mat["srgb"])+bytes([STYLES.index(mat["style"])]))
        stream.write(frames.tobytes())
        for part in scene["parts"]:
            k=part["key"]
            positions=meshes[k+"v"]
            faces=meshes[k+"f"]
            mats=meshes[k+"m"]
            inst=np.array(part["instances"] or [[0,0,0,0,1]],dtype="<f4")
            stream.write(struct.pack("<III",len(positions),len(faces),len(inst)))
            for array in (positions,faces,mats,inst):stream.write(array.tobytes())
        stream.write(trailer(scene))
    print("Film scene",path.stat().st_size,"bytes",len(frames),"frames",scene["evaluated_triangles"],"triangles")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("shots",type=Path)
    ap.add_argument("path",type=Path)
    args=ap.parse_args()
    pack(args.root,args.shots,args.path)

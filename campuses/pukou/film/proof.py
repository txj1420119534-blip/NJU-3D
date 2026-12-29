"""Prepare evenly spaced actual camera samples for every shot."""
import argparse
from pathlib import Path
import struct
import json

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("input",type=Path)
    parser.add_argument("route",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--samples",type=int,default=3)
    a=parser.parse_args()
    desc=json.loads(a.route.read_text())
    frames=[];names=[]
    for shot in desc["shots"]:
        for j in range(a.samples):
            k=shot["first"]+round((shot["count"]-1)*(j/(a.samples-1) if a.samples>1 else .5))
            frames.append(desc["frames"][k]);names.append(f'{k:04} {shot["key"]}')
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"index.txt").write_text("\n".join(names)+"\n")
    with a.input.open("rb") as src,(a.out/"proof.pk4").open("xb") as dst:
        magic,mats,n,parts=struct.unpack("<4sIII",src.read(16))
        assert magic==b"PKE2" and n==len(desc["frames"])
        dst.write(struct.pack("<4sIII",magic,mats,len(frames),parts))
        dst.write(src.read(4*mats));src.seek(n*28,1)
        for frame in frames:dst.write(struct.pack("<7f",*frame))
        for block in iter(lambda:src.read(1<<20),b""):dst.write(block)
    print(len(frames))

"""Audit the camera sensor against the actual expanded mesh, at every frame."""
import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import subprocess
import sys
import tempfile


def digest(path):
    h=sha256()
    with path.open("rb") as source:
        for block in iter(lambda:source.read(1024*1024),b""):h.update(block)
    return h.hexdigest()


def scan(engine,scene,frames,compact):
    args=[str(engine),"--depth",str(scene)]
    if not compact:return subprocess.check_output(args,text=True)
    if any(len(p)!=7 or not all(map(isfinite,p)) for p in frames):
        raise ValueError("Expected seven finite values per frame")
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from align import write_cases
    rig=[(None,None,p[:3],p[3:6],p[6]) for p in frames]
    with tempfile.TemporaryDirectory() as work:
        view=Path(work)/"path.pkv"
        write_cases(scene,view,rig,compact=True)
        return subprocess.check_output(args+["--rig",str(view)],text=True)


def run(engine, scene, shots, output, *, compact=False):
    desc = json.loads(shots.read_text())
    end=0
    for cut in desc["shots"]:
        if cut["first"]!=end or cut["count"]<1:raise ValueError("Invalid cut range")
        end+=cut["count"]
    if not end or end!=len(desc["frames"]):raise ValueError("Unassigned frames")
    payload = scan(engine,scene,desc["frames"],compact)
    rows = [[float(v) for v in row.split()] for row in payload.splitlines()]
    if len(rows) != len(desc["frames"]) or any(
            len(row)!=7 or row[0]!=i or not all(map(isfinite,row)) for i,row in enumerate(rows)):
        raise ValueError("Route and geometry length differ")
    details = []
    flagged = []
    for shot in desc["shots"]:
        start = shot["first"]
        frames = rows[start:start + shot["count"]]
        near = min(frames, key=lambda r: r[1])
        front = min(frames, key=lambda r: r[3])
        cover = max(frames, key=lambda r: r[4])
        # Each cut starts a new path. Do not trace a fictitious connector.
        crossings = [int(t[0]) for t in frames[1:] if t[6]]
        result = dict(key=shot["key"], first=start, frames=len(frames),
                      nearest_m=near[1], nearest_frame=int(near[0]), nearest_material_id=int(near[2]),
                      min_center_depth_m=front[3], center_frame=int(front[0]),
                      max_fraction_inside_0p8m=cover[4], max_occlusion_frame=int(cover[0]),
                      intersections=crossings)
        if near[1] < .15 or front[3] < .42 or cover[4] > .25 or crossings:
            flagged.append(result["key"])
        details.append(result)
        print(shot["key"], "min_m", near[1], "front_m", front[3], "near", cover[4], "crossed", crossings)
    report = dict(scene_sha256=digest(scene),
                  route_sha256=digest(shots), frames=len(rows),
                  screen_samples=[33, 19], proximity_radius_m=3, center_limit_m=2000,
                  sensor_ratio="16:9", review=flagged, shots=details)
    if compact:
        report.update(camera_source="external",rig_bytes=12+len(rows)*28)
    with output.open("x", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    if flagged:
        raise RuntimeError(f"Review these camera segments: {flagged}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for key in ("engine", "scene", "route", "output"):
        ap.add_argument(key, type=Path)
    ap.add_argument("--compact",action="store_true",
                    help="Use external poses from the route, leaving geometry in place")
    args = ap.parse_args()
    run(args.engine, args.scene, args.route, args.output, compact=args.compact)

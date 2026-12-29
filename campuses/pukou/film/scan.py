"""Audit the camera sensor against the actual expanded mesh, at every frame."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess


def run(engine, scene, shots, output):
    desc = json.loads(shots.read_text())
    payload = subprocess.check_output([str(engine), "--depth", str(scene)], text=True)
    rows = [[float(v) for v in row.split()] for row in payload.splitlines()]
    if len(rows) != len(desc["frames"]) or any(row[0] != i for i, row in enumerate(rows)):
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
    report = dict(scene_sha256=sha256(scene.read_bytes()).hexdigest(),
                  route_sha256=sha256(shots.read_bytes()).hexdigest(), frames=len(rows),
                  screen_samples=[33, 19], proximity_radius_m=3, center_limit_m=2000,
                  sensor_ratio="16:9", review=flagged, shots=details)
    with output.open("x", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    if flagged:
        raise RuntimeError(f"Review these camera segments: {flagged}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for key in ("engine", "scene", "route", "output"):
        ap.add_argument(key, type=Path)
    args = ap.parse_args()
    run(args.engine, args.scene, args.route, args.output)

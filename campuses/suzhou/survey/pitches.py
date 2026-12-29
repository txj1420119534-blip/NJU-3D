"""Compare the exported football pitches with independent 10 m TCI observations.

Read only the two playing surfaces, NOT the centre of the whole mesh including
stands. Source rasters are optional local inputs. Store point observations only.
"""
import argparse
import json
from math import atan2, cos, sin, degrees
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "campus"))
from geometry import read_model

DAYS = ("20261130", "20261220", "20261228")
WINDOW = (249850, 3472700, 10, 200)  # UTM col/row origin at NW *corner*, pixel size, cells
SEEDS = {"east_field": (112, 101), "west_field": (39, 84)}
LEVELS = (20, 25, 30)


def observations(tiles):
    from PIL import Image
    from scipy.ndimage import label

    e, n, res, size = WINDOW
    rows = []
    for day in DAYS:
        with Image.open(tiles / ("S" + day + ".png")) as img:
            rgb = np.array(img, dtype=float)
        if rgb.shape != (size, size, 3):
            raise ValueError((day, rgb.shape))
        green = rgb[:, :, 1] - .5 * (rgb[:, :, 0] + rgb[:, :, 2])
        for level in LEVELS:
            labels = label(green > level)[0]
            for name, (x, y) in SEEDS.items():
                lab = labels[y, x]
                v, u = np.where(labels == lab)
                if not lab or not 35 < len(v) < 110:
                    raise ValueError((day, name, level, len(v)))
                pts = np.c_[e + res * (u + .5), n - res * (v + .5)]
                mean = pts.mean(axis=0)
                vec = np.linalg.eigh(np.cov(pts.T))[1][:, -1]
                angle = degrees(atan2(-vec[0], vec[1])) % 180
                if angle > 90:
                    angle -= 180
                rows.append([day, name, level, len(v), *mean.round(3), round(angle, 3)])
    return rows


def compare(model, rows):
    info, streams = read_model(model)
    frame = info["frame"]
    assert frame["epsg"] == 32651
    origin = np.array([frame["E0"], frame["N0"]])
    mats = np.array([m[3] for m in info["materials"]])
    result = {}
    for name in SEEDS:
        v, f, mat, [(x, y, z, a, k)] = streams(next(p for p in info["parts"] if p["key"] == name))
        pts = v[np.unique(f[mats[mat] == "turf"]), :2].astype(float)
        # The two thin end strips are symmetric about the playing surface.
        center = (pts.min(axis=0) + pts.max(axis=0)) * .5
        span = np.ptp(pts, axis=0)
        assert 67 < span[0] < 69 and 104 < span[1] < 110
        pos = origin + [x, y] + k * np.array([[cos(a), -sin(a)], [sin(a), cos(a)]]) @ center
        vals = np.array([row[4:] for row in rows if row[1] == name], dtype=float)
        assert vals.shape == (len(DAYS) * len(LEVELS), 3)
        obs = np.median(vals, axis=0)
        delta = pos - obs[:2]
        result[name] = dict(model_utm_m=pos.tolist(), model_angle_deg=degrees(a),
                            observed_utm_m=obs[:2].tolist(), observed_angle_deg=obs[2],
                            delta_model_minus_tci_m=delta.tolist(),
                            residual_m=float(np.linalg.norm(delta)),
                            angle_delta_deg=degrees(a) - obs[2],
                            range_of_observations_m_m_deg=np.ptp(vals, axis=0).tolist())
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("model", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--tiles", type=Path, help="re-check the three local 200 x 200 TCI crops")
    args = ap.parse_args()
    saved = json.loads((HERE / "pitches.json").read_text())
    if args.tiles and observations(args.tiles) != saved["observations"]:
        raise ValueError("Local crop readings differ from the dated observations")
    result = compare(args.model, saved["observations"])
    with args.out.open('x') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")
    for name, r in result.items():
        print(name, round(r["residual_m"], 2), 'm', round(r["angle_delta_deg"], 2), 'deg')

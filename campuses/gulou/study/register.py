"""Optional local registration of two orthographic renders to archive drawings.

Usage: .venv/bin/python -I campuses/gulou/study/register.py <run> private/gulou

Use the unmodified south.png and east.png from the campus README. Do not
redistribute the local overlays. Coordinates are measured from the upper left
canvas boundary. Pixel (i, j) has centre (i+.5, j+.5). The reference positions
below are manual readings on the original linework, not survey measurements.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HEIGHT = 32.225
ARCHIVE = {
    "south": {
        "size": (1080, 417),
        "anchors": (513., 17.5, 359.),  # tower axis, finial, grade
        "shaft": (458.5, 567.5),
        "hall": (169.5, 855.5),
        "eaves": (145., 881.),
        "tower_eaves": (444., 581.),
        "crest_y": 158.5,
        "corner_y": 236.5,
    },
    "east": {
        "size": (1012, 697),
        "anchors": (508., 31.5, 651.5),  # main gable axis, tower finial, grade
        "shaft": (278., 476.),
        # The tower hides the south end of the main hall silhouette.
        "hall": (None, 696.),
        "eaves": (None, 732.),
        "tower_eaves": (252., 501.),
        "crest_y": 276.5,
        "corner_y": 411.5,
    },
}


def overlay(render, drawing, target, scale, dx, dy):
    """Pillow expects the inverse mapping. No rotation or anisotropic scaling."""
    warped = render.transform(drawing.size, Image.Transform.AFFINE,
                              (1/scale, 0, -dx/scale, 0, 1/scale, -dy/scale),
                              resample=Image.Resampling.BICUBIC)
    result = drawing.convert("RGB")
    alpha = warped.getchannel("A")
    result.paste(warped, mask=alpha.point(lambda v: v*.37))
    silhouette = alpha.point(lambda v: 255 if v >= 128 else 0)
    edge = np.asarray(silhouette) - np.asarray(silhouette.filter(ImageFilter.MinFilter(3)))
    result.paste((206, 40, 33), mask=Image.fromarray(edge))
    result.save(target)


def register(view, run, archive, out):
    ref = ARCHIVE[view]
    south = view == "south"
    png = run / f"{view}.png"
    original = archive / png.name
    drawing = Image.open(original).convert("RGBA")
    render = Image.open(png)
    if drawing.size != ref["size"]:
        raise ValueError(f"{view}: reference dimensions differ, re-pick the drawing points")
    if render.mode != "RGBA" or render.width != (2 if south else 1)*render.height:
        raise ValueError(f"{view}: expected an uncropped RGBA elevation from render.py")
    mask = np.asarray(render.getchannel("A")) >= 128
    rows, cols = np.nonzero(mask)
    top, grade = int(rows.min()), int(rows.max())+1
    if top == 0 or grade == render.height or cols.min() == 0 or cols.max()+1 == render.width:
        raise ValueError(f"{view}: cropped or opaque render")
    ppm = (grade-top)/HEIGHT
    if abs(ppm*(80 if south else 40)/render.width-1) > .015:
        raise ValueError(f"{view}: check the camera, landscape visibility and ground plane")

    # Isolate the highest silhouette within ±0.75 m of the expected centre.
    # The east reference uses the hall crest on purpose, leaving the tower
    # offset free for independent measurement. Exclude the overhanging tower
    # eave above the main gable by restricting the vertical range too.
    centre = render.width * (.5 if south else .55)
    selection = abs(cols+.5-centre) < .75*ppm
    if not south:
        selection &= rows >= grade-20*ppm
    if not np.any(selection):
        raise ValueError(f"{view}: cannot locate axis from the crest")
    at_tip = cols[selection & (rows == rows[selection].min())]
    axis = (float(at_tip.min()) + float(at_tip.max()) + 1)/2
    x0, y0, y1 = ref["anchors"]
    ref_ppm = (y1-y0)/HEIGHT
    k = ref_ppm/ppm
    dx, dy = x0-k*axis, y1-k*grade

    def span(zmin, zmax, extreme=False):
        # Median row edges suppress small trim details. Eave extrema are the
        # actual outer silhouette, including tiles and ridge projection.
        z = (grade-np.arange(render.height)-.5)/ppm
        band = mask[(z >= zmin) & (z <= zmax)]
        if not len(band) or not band.any(axis=1).all():
            raise ValueError(f"{view}: empty horizontal profile at {zmin}–{zmax} m")
        lo = band.argmax(axis=1)
        hi = render.width - band[:, ::-1].argmax(axis=1)
        return (lo.min(), hi.max()) if extreme else (np.median(lo), np.median(hi))

    def peak(xmin, xmax):
        # Absolute horizontal distance from the measured building axis in m.
        d = (cols+.5-axis)/ppm
        return rows[(d >= xmin) & (d <= xmax) & (rows >= grade-20*ppm)].min()

    checks = {}

    def check(label, coordinate, measured, reference):
        projected = float(measured)*k + {"x": dx, "y": dy, "width": 0}[coordinate]
        residual = projected - reference
        # First-order worst-case sensitivity to reading each anchor/edge
        # within ±2 drawing pixels and ±1 render pixel. Not a confidence
        # interval. Vertical interpolation uses correlated scale + origin.
        error = 2*(2+k)
        if coordinate != "y":
            radius = projected if coordinate == "width" else abs(projected-x0)
            error *= 1 + radius/(y1-y0)
        checks[label] = dict(
            axis=coordinate, render_px=float(measured), drawing_px=reference,
            projected_px=round(projected, 2), delta_px=round(residual, 2),
            delta_m=round(residual/ref_ppm, 3), sensitivity_m=round(error/ref_ppm, 3))

    shaft = span(19.35, 20.10)
    hall = span(6.60, 7.80)
    eaves = span(10.15, 13.10, True)
    cap = span(24.95, 26.67, True)
    for name, (left, right) in (("shaft", shaft), ("hall", hall),
                                ("eaves", eaves), ("tower_eaves", cap)):
        a, b = ref[name]
        if a is None:
            check(name+"_north_edge", "x", right, b)
        else:
            check(name+"_width", "width", right-left, b-a)
    if not south:
        check("shaft_center", "x", sum(shaft)/2, sum(ref["shaft"])/2)
    check("hall_crest", "y", peak(27, 29) if south else peak(-.75, .75), ref["crest_y"])
    check("hall_corner", "y", peak(34.45, 35.25) if south else peak(10.72, 11.65),
          ref["corner_y"])

    overlay(render, drawing, out / f"{view}-private.png", k, dx, dy)
    return dict(
        drawing_sha256=hashlib.sha256(original.read_bytes()).hexdigest(),
        render_sha256=hashlib.sha256(png.read_bytes()).hexdigest(),
        anchors_render_px=[axis, top, grade], anchors_drawing_px=ref["anchors"],
        drawing_px_per_m=round(ref_ppm, 5), scale=round(k, 8),
        translate_px=[round(dx, 4), round(dy, 4)], checks=checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    out = args.run/"registration"
    if not out.resolve().is_relative_to(Path(__file__).resolve().parents[3]/"build"):
        raise ValueError("Keep private overlay images inside the ignored build directory")
    out.mkdir(mode=0o700, exist_ok=False)
    report = dict(
        sign="render minus drawing, x right, y down, positive width means wider",
        anchors="axis / finial / grade, uniform scale from the 32.225 m tower",
        sensitivity="First-order reading budget per edge: drawing ±2 px, render ±1 px. "
                    "Excludes drafting distortion and physical survey uncertainty.",
        views={view: register(view, args.run, args.archive, out) for view in ARCHIVE})
    (out/"report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n",
                                   encoding="utf-8")
    print(out/"report.json")


if __name__ == "__main__":
    main()

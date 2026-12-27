"""Create private, metre-scalable inscriptions from pinned study material.

Input files, curves and layout proofs stay in a private cache outside Git.
Rendering a building for internal review does not grant logo re-use rights.
"""
from __future__ import annotations

import argparse
import ctypes as ct
from ctypes.util import find_library
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zlib

import cv2
import numpy as np
import shapely as sh

FILES = {
    "expo.jpg": (
        "https://vr.nju.edu.cn/static/krpano/image/notes/5.jpg",
        "5fc3b4c5c8aaff8aef382936b47168bc6fff4360b5687b41f8f7a90a43c755b2"),
    "mark.rar": (
        "https://ndbgs.nju.edu.cn/DFS//file/2022/03/17/20220317171634473nklaia.rar",
        "2cb0e8377dd79196c7092028559d3a7bc2b99431825a0af01051b7b549ecd19d"),
    "du.jpg": (
        "https://lib.nju.edu.cn/images/xianlin/DSCF0817.JPG",
        "5dd5417a0717ddfecdb54bcbc0a6cf1d301e9f01a652bd9ca56d94c505a63717"),
    "gate.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/6/62/%E5%8D%97%E5%A4%A7%E4%BB%99%E6%9E%97%E8%A5%BF%E9%97%A8.jpg",
        "883a2f745d3521d2a4fcb776bd6e123884a62aeabda37b81aa2d4f4c7b14a0f1"),
    "pair.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/0/0b/Du_Xia_Library_in_Nanjing_University_Xianlin_Campus_01_2013-05.JPG",
        "7b5df751558786d914ce3be59d2546dff03a67269ada2ba0f91a19c36e207714"),
    "jin.jpg": (
        "https://vr.nju.edu.cn/static/krpano/panos/xl-1-04.tiles/f/l4/06/l4_f_06_04.jpg",
        "c4705086a859cdcdd312e9c619ca426a64469519913630c08c574ce19f16dc8b"),
}
AI_SHA = "b9e0cde7b9f91b56b941a1044c97d61be49af57c917955a09c271a0461833591"


def check(data, sha, name):
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError(f"{name} has changed. Check source, rights and registration first.")
    return data


def sources(folder, fetch):
    folder.mkdir(parents=True, exist_ok=True)
    for name, (url, sha) in FILES.items():
        dst = folder / name
        if not dst.exists() and fetch:
            data = subprocess.check_output([
                "curl", "--fail", "--silent", "--show-error", "--location",
                "--proto", "=https", "--retry", "2", "--max-time", "80", "--max-filesize", "16000000",
                "-A", "NJU-3D campus architecture documentation (https://github.com/txj1420119534-blip/NJU-3D)",
                url])
            with dst.open("xb") as stream:
                stream.write(check(data, sha, name))
        check(dst.read_bytes(), sha, name)


def ai_from_rar(path):
    """Read only the signed-off first object in memory. Never extract arbitrary paths."""
    lib = ct.CDLL(find_library("archive") or "libarchive.so.13")
    ptr, size = ct.c_void_p, ct.c_size_t

    def fn(name, result, *args):
        f = getattr(lib, "archive_" + name)
        f.restype, f.argtypes = result, args
        return f
    a = fn("read_new", ptr)()
    if not a:
        raise MemoryError("libarchive")
    try:
        fn("read_support_format_rar", ct.c_int, ptr)(a)
        fn("read_support_format_rar5", ct.c_int, ptr)(a)
        ok = fn("read_open_filename", ct.c_int, ptr, ct.c_char_p, size)(a, bytes(path), 16384)
        entry = ptr()
        if ok or fn("read_next_header", ct.c_int, ptr, ptr)(a, ct.byref(entry)):
            raise OSError("libarchive could not open the standard")
        n = fn("entry_size", ct.c_int64, ptr)(entry)
        if not 0 < n < 16000000:
            raise ValueError("Unexpected object size")
        out = ct.create_string_buffer(n)
        if fn("read_data", ct.c_ssize_t, ptr, ptr, size)(a, out, n) != n:
            raise OSError("Incomplete AI data")
        return check(out.raw, AI_SHA, "AI")
    finally:
        fn("read_free", ct.c_int, ptr)(a)


def standard(path):
    """Parse the four glyphs in the black horizontal lockup, outside the AI artboard."""
    ai = ai_from_rar(path)
    obj = re.search(rb"814 0 obj.*?stream\r?\n(.{728296})", ai, re.S)[1]
    pdf = zlib.decompress(obj)
    first = pdf.index(b"q 1 0 0 1 -2356.6416 4196.9795 cm")
    ops = pdf[first:pdf.index(b"BT\n", first)].decode("ascii")
    glyphs = [sh.Polygon() for _ in range(4)]
    rings, cubic = [], 0
    for line in ops.splitlines():
        *a, op = line.split()
        if op == "cm":
            x, y = map(float, a[-2:])
            glyph = sh.Polygon()
            shift = x + 1j*y
            letter = sum(x > q for q in (-2310, -2230, -2130))
        elif op in ("m", "l", "c"):
            points = [complex(float(u), float(v)) + shift for u, v in zip(a[::2], a[1::2])]
            if op == "m":
                rings.append(points)
            elif op == "l":
                rings[-1].extend(points)
            else:
                cubic += 1
                p = rings[-1][-1]
                b, c, d = points
                for t in np.arange(1, 13) / 12:
                    s = 1-t
                    rings[-1].append(p*s**3 + 3*b*s*s*t + 3*c*s*t*t + d*t**3)
        elif op == "f*":
            # Even-odd fill preserves the inner counters in 南 and 學.
            for ring in rings:
                poly = sh.Polygon([(z.real, z.imag) for z in ring])
                glyph = glyph.symmetric_difference(sh.make_valid(poly))
            glyphs[letter] = glyphs[letter].union(glyph)
            rings.clear()
        elif op != "Q":
            raise ValueError(f"Unexpected operator {op!r}")
    if cubic != 496 or rings or any(g.is_empty for g in glyphs):
        raise ValueError("Incomplete standard")
    return glyphs


def polygons(g):
    if g.geom_type == "Polygon":
        yield g
    elif hasattr(g, "geoms"):
        for child in g.geoms:
            yield from polygons(child)


def mask_geometry(mask, min_area, tol=0.85):
    """Subpixel fit. Keep enclosed holes and disconnected brush marks."""
    contours, tree = cv2.findContours(np.uint8(mask), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for i, c in enumerate(contours):
        if tree[0, i, 3] >= 0 or cv2.contourArea(c) < min_area or len(c) < 3:
            continue
        holes = [a[:, 0] for j, a in enumerate(contours)
                 if tree[0, j, 3] == i and len(a) >= 3 and cv2.contourArea(a) > min_area * .12]
        obj = sh.Polygon(c[:, 0], holes)
        out.append(sh.make_valid(obj).buffer(1.9).buffer(-1.88).simplify(tol))
    return sh.transform(sh.union_all(out), lambda q: q * [1, -1])


def library(image):
    # Four picks on the tangent plane of the curved screen, cropped from DSCF0817.
    src = np.float32([[139, 187], [429, 96], [431, 169], [137, 248]]) + [1450, 271]
    dst = np.float32([[0, 0], [780, 0], [780, 163], [0, 163]])
    H = cv2.getPerspectiveTransform(src.astype(np.float32), dst * 2)
    im = cv2.warpPerspective(image, H, (1560, 328), flags=cv2.INTER_CUBIC)
    b, g, r = cv2.split(im)
    # Bright metallic lettering across very bright vertical fins. Restrict each
    # window, rejecting thin reflections until all five silhouettes are distinct.
    q = np.uint8((r > 242) & (g > 241))
    q = cv2.morphologyEx(q, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (8, 3)))
    q = cv2.medianBlur(q, 5)
    out = []
    for x0, x1 in [(41, 137), (193, 297), (352, 446), (499, 590), (650, 756)]:
        obj = mask_geometry(q[:, 2*x0:2*x1], 65, 1.05)
        # Remove isolated fin reflections and reduce halation on the first character.
        obj = sh.union_all([g for g in polygons(obj) if g.area > 235 and g.bounds[2]-g.bounds[0] > 12])
        if x0 == 41:
            obj = obj.buffer(-4.1).buffer(1.3).simplify(.8)
        out.append(sh.transform(obj, lambda xy: xy * [1.38, 1]))
    return out


def gold(image, box, threshold=39):
    x, y, w, h = box
    im = cv2.resize(image[y:y+h, x:x+w], (4*w, 4*h), interpolation=cv2.INTER_CUBIC)
    b, g, r = cv2.split(im.astype(np.float32))
    q = np.uint8((r - b > threshold) & (g > 63) & (r > 95))
    return cv2.morphologyEx(q, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))


def west(image):
    boxes = [(166, 109, 98, 120), (305, 152, 95, 96), (432, 168, 116, 105),
             (576, 184, 92, 119), (690, 213, 99, 94), (800, 235, 76, 99)]
    out = []
    for i, (x, y, w, h) in enumerate(boxes):
        mask = gold(image, (x+800, y+320, w, h), 45)
        if i == 5:  # Reopen the aperture and counter of 國 where gilt glints merge.
            for ring in [[(24, 44), (30, 43), (29, 48), (25, 50)],
                         [(32, 38), (37, 36), (38, 42), (35, 48)],
                         [(21, 53), (34, 49), (34, 52), (22, 57)],
                         [(41, 39), (48, 37), (43, 47)]]:
                cv2.fillPoly(mask, [np.int32(ring)*4], 0)
        obj = mask_geometry(mask, 75)
        # Back-project the four-times sampled mask to the near face of the
        # historical letters. Negative mask Y is the sign convention in
        # mask_geometry(). The fitted plane is checked by registration/west.py.
        H = np.array([[.00793958683057, -.00021155164251, -10.66178757993],
                      [-.00062512736964, -.00638229611841, 11.69231427801],
                      [-.00019633488479, .00005569962583, 1.]])

        def upright(points):
            pixels = points * [.25, -.25] + [x+800-.375, y+320-.375]
            lift = np.column_stack((pixels, np.ones(len(points)))) @ H.T
            return lift[:, :2] / lift[:, 2:]

        out.append(sh.transform(obj, upright))

    return out


def pair(image, patch):
    left = [mask_geometry(gold(image, (x+793, 2018, w, 109), 24), 130)
            for x, w in ((148, 86), (266, 103), (389, 109))]
    right = [mask_geometry(gold(image, (x+2839, 2075, w, 98), 40), 100)
             for x, w in ((83, 80), (172, 90), (269, 90), (369, 85), (456, 86), (550, 82))]
    # 金 is occluded by a bicycle in the 2013 view. The VR tile sees the apex,
    # but the lowest strokes disappear behind flowers. Complete those by eye.
    gold_top = gold(patch, (139, 35, 108, 85), 93)
    # Isolate the two sloping edges. Contrast has clipped on the sunlit slab.
    rim = np.zeros_like(gold_top)
    cv2.fillPoly(rim, [np.int32([(54, 7), (69, 7), (107, 55), (94, 59),
                                (59, 18), (18, 61), (4, 57)])*4], 1)
    gold_top &= rim
    strokes = [
        ([(60, 11), (38, 34), (24, 48), (10, 55)], 5),
        ([(61, 12), (82, 37), (91, 46), (103, 52)], 5),
        ([(36, 38), (57, 35), (74, 34)], 4),
        ([(57, 34), (59, 52), (58, 75)], 6),
        ([(28, 53), (58, 49), (80, 49)], 5),
        ([(39, 60), (46, 69)], 4),
        ([(73, 58), (67, 67)], 5),
        ([(18, 78), (62, 74), (80, 74), (95, 75)], 5)]
    for points, width in strokes:
        cv2.polylines(gold_top, [np.int32(points)*4], False, 1, 4*width)
    gold_top = cv2.morphologyEx(gold_top, cv2.MORPH_OPEN, np.ones((6, 6), np.uint8))
    left.append(mask_geometry(gold_top, 320))
    return left, right


def gallery(image):
    # Only 15–17 source pixels high. Keep a photographic impression on
    # the canopy, not a high-resolution type specimen or generic font.
    im = cv2.resize(image[322:341, 294:377], (664,152), interpolation=cv2.INTER_CUBIC)
    b, g, r = cv2.split(im.astype(np.int16))
    ink = np.uint8((r>179) & (g>117) & (r-b>45))
    ink[143:] = 0
    for hole in [[(125,38),(145,34),(137,43),(125,45)],
                 [(122,57),(143,49),(129,62)],[(129,68),(146,63),(138,76)],
                 [(134,93),(153,90),(145,99)], [(327,70),(338,70),(331,84)],
                 [(321,76),(332,74),(322,92)],[(547,111),(568,104),(564,115),(552,117)]]:
        cv2.fillPoly(ink,[np.int32(hole)],0)
    return [mask_geometry(ink[:,a:b],36,1.22) for a,b in [(56,208),(263,408),(458,621)]]


def encode(geometries):
    _, yl, _, yh = sh.total_bounds(geometries)
    data = []
    for geom in geometries:
        if geom.is_empty:
            raise ValueError("Missing inscription")
        x1, y1, x2, y2 = geom.bounds
        centre = (.5*(x1+x2), .5*(y1+y2))
        scale = (yh-yl)
        normal = sh.transform(geom, lambda xy: (xy-centre)/scale)
        normal = sh.set_precision(normal, .000005)
        faces = []
        for poly in polygons(normal):
            if poly.area < 1e-6:
                continue
            rings = [list(q.coords)[:-1] for q in [poly.exterior, *poly.interiors]]
            triangles = [list(q.exterior.coords)[:-1] for q in
                         sh.get_parts(sh.constrained_delaunay_triangles(poly))]
            error = abs(sum(sh.Polygon(t).area for t in triangles)-poly.area)
            if error > 1e-7:
                raise ValueError(f"Triangulation error {error}")
            faces.append(dict(rings=rings, triangles=triangles))
        if not faces:
            raise ValueError("Unresolved inscription")
        data.append(dict(width=round((x2-x1)/scale, 6), height=round((y2-y1)/scale, 6),
                         centre=centre, faces=faces))
    return data


def proof(folder, rows):
    image = np.full((224*len(rows), 1640, 3), (43, 32, 24), np.uint8)
    for j, (label, glyphs) in enumerate(rows.items()):
        for i, glyph in enumerate(glyphs):
            centre = [820+(i-(len(glyphs)-1)*.5)*258, 112+224*j]
            for shape in glyph["faces"]:
                pts = [np.round(np.array(t)*[192, -192]+centre).astype(np.int32) for t in shape["rings"]]
                cv2.fillPoly(image, pts, (135, 211, 250), lineType=cv2.LINE_AA)
    cv2.imwrite(str(folder / "study.png"), image)


def build(folder, fetch=False):
    sources(folder, fetch)
    def im(name):
        return cv2.imread(str(folder / (name + ".jpg")))
    jin, central = pair(im("pair"), im("jin"))
    out = dict(nju=encode(standard(folder / "mark.rar")), du=encode(library(im("du"))),
               west=encode(west(im("gate"))), jin=encode(jin), central=encode(central),
               gallery=encode(gallery(im("expo"))))
    proof(folder, out)
    (folder / "inscriptions.json").write_text(json.dumps(out, separators=(",", ":")))
    for name, entries in out.items():
        print(name, len(entries), sum(len(s["triangles"]) for g in entries for s in g["faces"]))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--fetch", action="store_true", help="Download pinned references to the private cache")
    args = cli.parse_args()
    build(args.folder, args.fetch)

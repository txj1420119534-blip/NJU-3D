"""Register two campus diagrams in image pixels. No map-to-world scale."""
import argparse
import cmath
import hashlib
import json
import math
from pathlib import Path
import tempfile
import urllib.request

SOURCES = {
    "campus.jpg": {
        "page": "https://jjc.nju.edu.cn/60485/list.htm",
        "url": ("https://jjc.nju.edu.cn/_upload/article/images/65/c9/"
                "516bff8049758298c07409ab4b60/cd18e2ed-4af3-477c-ba63-014f24f7b8b0.jpg"),
        "size_px": [3544, 5315],
        "sha256": "5db46017b47ac0a57560f95a527571f607fe4d6640421eccccadcdcc8097270a",
    },
    "floor1.jpg": {
        "page": "https://lib.nju.edu.cn/gytsg/gzbj/xlg.htm",
        "url": "https://lib.nju.edu.cn/__local/7/20/09/8F3565F3734E11C36C1CCBADE0D_DF39C712_9F037.jpg",
        "size_px": [1210, 775],
        "sha256": "8d60b4c9834005a5ad91c7cdbca2020ef7550111507e6aa3552c05b4349e1af4",
    },
}

# Manual readings in the original images, top left origin, x right, y down.
# The two corners flanking the west approach may refer to different levels.
POINTS = (
    ("P1", "西北角", (140, 46), (2011, 3435), "fit"),
    ("P2", "东北角", (986, 46), (2237, 3404), "fit"),
    ("P3", "西南角", (140, 675), (2034, 3601), "fit"),
    ("P4", "东南角", (986, 675), (2260, 3570), "check"),
    ("P5", "西侧北翼转角", (140, 247), (2017, 3481), "check"),
    ("P6", "西侧南翼转角", (140, 356), (2022, 3510), "check"),
)


def verify(local, online):
    if not online and local is None:
        return "offline coordinates only"
    for name, record in SOURCES.items():
        if online:
            with urllib.request.urlopen(record["url"], timeout=40) as reply:
                digest = hashlib.sha256(reply.read(8 * 1024 * 1024)).hexdigest()
        else:
            with (local / name).open("rb") as fp:
                digest = hashlib.file_digest(fp, "sha256").hexdigest()
        if digest != record["sha256"]:
            raise ValueError(f"{name} has changed. Recheck point locations before use.")
    return "online SHA-256" if online else "local SHA-256"


def similarity(ids):
    pairs = [(complex(*p), complex(*q)) for key, _, p, q, _ in POINTS if key in ids]
    x0, y0 = (sum(v) / len(pairs) for v in zip(*pairs))
    a = sum((x - x0).conjugate() * (y - y0) for x, y in pairs)
    a /= sum(abs(x - x0) ** 2 for x, _ in pairs)
    return a, y0 - a * x0


def register():
    a, b = similarity({key for key, _, _, _, role in POINTS if role == "fit"})
    # Secondary sensitivity test. Keep the main P4 residual independent.
    corners = {"P1", "P2", "P3", "P4"}
    alt, shift = similarity(corners)
    alternate = {
        "fit_ids": sorted(corners),
        "rotation_deg_clockwise": math.degrees(cmath.phase(alt)),
        "west_check_px": {
            key: abs(alt * complex(*p) + shift - complex(*q))
            for key, _, p, q, _ in POINTS if key not in corners
        },
    }

    def xy(z):
        return [z.real, z.imag]

    records = []
    for key, name, p, q, role in POINTS:
        predicted = a * complex(*p) + b
        residual = predicted - complex(*q)
        records.append(dict(id=key, name=name, role=role, floor_px=p, campus_px=q,
                            predicted_px=xy(predicted), residual_px=xy(residual),
                            distance_px=abs(residual)))
    rms = {}
    for role in ("fit", "check"):
        data = [p["distance_px"] for p in records if p["role"] == role]
        rms[role] = math.sqrt(sum(d*d for d in data) / len(data))
    return dict(sources=SOURCES, origin="top left, x right, y down",
                formula="campus = a * floor + b, using x + i*y, residual = predicted - observed",
                a=xy(a), b=xy(b), scale_px_per_px=abs(a),
                rotation_deg_clockwise=math.degrees(cmath.phase(a)),
                ground_control=None, rms_px=rms, points=records, sensitivity=alternate)


def diagram(report):
    """Only measurements and residuals. No traced facade, base map or bitmap."""
    ink, teal, rust, grey = "#152f38", "#07716e", "#b54c24", "#506471"
    elements = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="864" viewBox="0 0 1440 864">',
        '<rect width="1440" height="864" fill="#f6f5ef"/>',
        '<g font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif">',
        '<rect x="56" y="161" width="790" height="555" fill="white"/>',
        '<rect x="868" y="161" width="516" height="555" fill="white"/>',
    ]
    emit = elements.append

    def label(x, y, text, size=20, color=ink, bold=False, anchor="start"):
        weight = 700 if bold else 400
        emit(f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{anchor}" '
             f'font-size="{size}" font-weight="{weight}">{text}</text>')

    def line(x, y, xx, yy, color, width=2, dash="none"):
        emit(f'<line x1="{x}" y1="{y}" x2="{xx}" y2="{yy}" stroke="{color}" '
             f'stroke-width="{width}" stroke-dasharray="{dash}"/>')

    def screen(p):
        return 216 + 1.95 * (p[0] - 2011), 243 + 1.95 * (p[1] - 3404)

    label(56, 56, "NJU  /  仙林校区      01    空间校核", 20, teal, True)
    label(54, 118, "杜厦图书馆    一层图与校园图的六点配准", 43, ink, True)
    label(1384, 111, "未定米制比例  ·  未校准真北", 21, grey, anchor="end")
    label(86, 207, "点位叠合", 23, ink, True)
    label(816, 207, "图像 Y 轴向下", 18, grey, anchor="end")
    points = report["points"]
    for p, q in ((0, 1), (1, 3), (3, 2), (2, 5), (0, 4)):
        line(*screen(points[p]["predicted_px"]), *screen(points[q]["predicted_px"]),
             "#9eb3b7", 2, "8 5")
    for item, (dx, dy) in zip(points, [(-46,-12), (15,-6), (-46,15), (15,10), (-54,8), (-54,8)]):
        x, y = screen(item["campus_px"])
        u, v = screen(item["predicted_px"])
        color = teal if item["role"] == "fit" else rust
        line(x, y, u, v, color, 2)
        emit(f'<circle cx="{x}" cy="{y}" r="8" fill="white" stroke="{color}" stroke-width="3"/>')
        emit(f'<circle cx="{u}" cy="{v}" r="4" fill="{ink}"/>')
        label(x+dx, y+dy, item["id"], 19, color, True)
    angle = -report["rotation_deg_clockwise"]
    label(456, 420, f"逆时针旋转 {angle:.2f}°", 34, ink, True, "middle")
    label(456, 468, f'一层图 100 px 约合校园图 {100*report["scale_px_per_px"]:.2f} px',
          20, grey, anchor="middle")
    line(377, 532, 533, 532, ink, 2)
    for x in (377, 533):
        line(x, 527, x, 537, ink)
    label(455, 566, "校园图 80 px", 17, grey, anchor="middle")
    label(89, 684, "空心圈为校园图读数，实心点为一层图投影。虚线仅连接外侧测点。", 18, grey)
    label(896, 207, "两图偏差", 23, ink, True)
    label(1353, 207, "单位为校园图像素", 18, grey, anchor="end")
    for j, item in enumerate(points):
        y = 266 + 54*j
        color = teal if item["role"] == "fit" else rust
        label(896, y, item["id"], 19, color, True)
        label(944, y, item["name"], 18)
        line(1086, y-7, 1266, y-7, "#e9edec", 9)
        line(1086, y-7, 1086+item["distance_px"]*23, y-7, color, 9)
        label(1353, y, f'{item["distance_px"]:.2f}', 21, ink, True, "end")
    line(894, 567, 1353, 567, "#e1e6e4")
    for j, (role, desc, color) in enumerate((("fit","控制点",teal), ("check","保留点",rust))):
        x = 895 + 235*j
        label(x, 608, desc+"均方根差", 18, color, True)
        label(x, 667, f'{report["rms_px"][role]:.2f} px', 35, ink, True)
    label(56, 776, "西侧两处转角的偏差明显大于东南角。优先复核入口连廊与屋顶投影的差别。", 24, ink, True)
    label(56, 820, "手读来源    南京大学基本建设处《仙林校区平面图》    /    南京大学图书馆《仙林馆》一层平面图", 18, grey)
    emit("</g></svg>")
    return "\n".join(elements)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dest", nargs="?", type=Path, help="New output directory")
    source = cli.add_mutually_exclusive_group()
    source.add_argument("--verify", type=Path, help="Check local campus.jpg and floor1.jpg")
    source.add_argument("--online", action="store_true", help="Verify both official JPEGs in memory")
    args = cli.parse_args()
    result = register()
    result["verification"] = verify(args.verify, args.online)
    if args.dest:
        dest = args.dest
        dest.mkdir(parents=True, exist_ok=False)
    else:
        root = Path("build/xianlin")
        root.mkdir(parents=True, exist_ok=True)
        dest = Path(tempfile.mkdtemp(prefix="run-", dir=root))
    (dest / "registration.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf8")
    (dest / "comparison.svg").write_text(diagram(result), encoding="utf8")
    print(dest, result["verification"], result["rms_px"])


if __name__ == "__main__":
    main()

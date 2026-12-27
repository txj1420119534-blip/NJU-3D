"""Offline GIS scale study. Input OSM derivatives remain under ODbL 1.0."""
from pathlib import Path
import argparse
import cmath
import hashlib
import json
import math
import subprocess
import sys
from xml.etree import ElementTree

import pyproj
from pyproj import Geod, Proj, Transformer
import shapely
from shapely import Point, Polygon
from shapely.affinity import translate
from shapely.ops import nearest_points

HERE = Path(__file__).resolve().parent
OSM = "https://api.openstreetmap.org/api/0.6/map?bbox=118.946,32.109,118.962,32.124"
LICENSE = "https://opendatacommons.org/licenses/odbl/1-0/"
CREDIT = "© OpenStreetMap contributors · https://www.openstreetmap.org/copyright · ODbL 1.0"
# Left-to-right corners of north facade, then south facade, then two wing tips.
# Node selectors, not array indices, to avoid accidental shifts after an OSM edit.
KEYS = dict(P1=10132414827, P2=10132414846, P3=10132414832,
            P4=10132414843, P5=10132414828, P6=10132414831)
PAIR = ("P1", "P2", "P3")
FOUR = PAIR + ("P4",)
MOUTH = (1985941955, 10132414869)
PROJ = Transformer.from_crs(4326, 32650, always_xy=True)
GEO = Geod(ellps="WGS84")


def sha(path):
    with path.open('rb') as fp:
        return hashlib.file_digest(fp, 'sha256').hexdigest()


def dump(path, data):
    with path.open("x", encoding="utf8") as fp:
        json.dump(data, fp, ensure_ascii=False, allow_nan=False, indent=2)
        fp.write("\n")


def extract(source):
    """Whitelist only the library, its two entry nodes, and the named lake."""
    root = ElementTree.parse(source).getroot()
    bounds = root.find("bounds")
    fields = ("minlon", "minlat", "maxlon", "maxlat")
    if bounds is None or any(abs(float(bounds.get(k))-v) > 1.e-7 for k, v in
                             zip(fields, (118.946, 32.109, 118.962, 32.124))):
        raise ValueError("Expected map XML from the documented OSM API bounds.")
    nodes = {int(n.get("id")): n for n in root.findall("node")}
    ways = {int(n.get("id")): n for n in root.findall("way")}
    library = root.find("relation[@id='14737621']")
    members = {q.get("role"): int(q.get("ref")) for q in library.findall("member")}
    if members != {"outer": 1107356755, "inner": 1107358368} or len(library.findall("member")) != 2:
        raise ValueError("Unexpected topology. Recheck manually.")
    lake = ways[608727939]

    def keep(item):
        return {k: int(item.get(k)) for k in ("id", "version")} | {
            "timestamp": item.get("timestamp"),
            **{q.get("k"): q.get("v") for q in item.findall("tag") if q.get("k") in
               ("name", "building", "building:levels", "natural", "water", "entrance", "amenity")}}

    def pair(node_id):
        return [float(nodes[node_id].get(k)) for k in ("lon", "lat")]

    def area(record, items):
        rings = [[int(q.get("ref")) for q in w.findall("nd")] for w in items]
        if any(ids[0] != ids[-1] for ids in rings):
            raise ValueError("Open OSM polygon")
        props = keep(record) | {"rings": [keep(w) | {"nodes": ids} for w, ids in zip(items, rings)]}
        geometry = {"type": "Polygon", "coordinates": [[pair(k) for k in ids] for ids in rings]}
        return {"type": "Feature", "properties": props, "geometry": geometry}

    areas = [area(library, [ways[members[k]] for k in ("outer", "inner")]), area(lake, [lake])]
    doors = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": pair(node_id)},
              "properties": keep(nodes[node_id])} for node_id in MOUTH]
    return dict(type="FeatureCollection", attribution=CREDIT, license=LICENSE, source=OSM,
                features=areas + doors)


def xy(z):
    return [z.real, z.imag]


def register(points, world, image):
    # Real east, imaginary north. Reverse image y before similarity fit.
    pixels = {pt["id"]: complex(*pt[image]).conjugate() for pt in points}

    def transform(keys):
        xc = sum(pixels[k] for k in keys) / len(keys)
        yc = sum(world[k] for k in keys) / len(keys)
        a = sum((world[k] - yc) * (pixels[k] - xc).conjugate() for k in keys)
        a /= sum(abs(pixels[k] - xc)**2 for k in keys)
        return a, yc - a*xc

    def run(keys):
        a, b = transform(keys)
        diffs = {k: a*x + b - world[k] for k, x in pixels.items()}
        rms = {}
        for role, member in (("fit", True), ("check", False)):
            squares = [abs(z)**2 for k,z in diffs.items() if (k in keys) == member]
            rms[role] = math.sqrt(sum(squares) / len(squares))
        return dict(fit=list(keys), m_per_pixel=abs(a),
                    projected_rotation_ccw_deg=math.degrees(cmath.phase(a)), a=xy(a), b=xy(b),
                    rms_m=rms, distances_m={k: abs(v) for k,v in diffs.items()},
                    residuals_m={k: xy(z) for k,z in diffs.items()})

    return dict(main=run(PAIR), sensitivity_four_corners=run(FOUR))


def measure(osm, registration):
    data = json.loads(osm.read_text())
    base = json.loads(registration.read_text())
    by_id = {q["properties"]["id"]: q for q in data["features"]}
    main = by_id[14737621]
    if (main["properties"]["name"] != "杜厦图书馆" or
            set(KEYS) != {p["id"] for p in base["points"]} or len(base["points"]) != len(KEYS)):
        raise ValueError("Check building or diagram version")

    def polygon(feature):
        rings = [[PROJ.transform(*pair) for pair in ring] for ring in feature["geometry"]["coordinates"]]
        p = Polygon(rings[0], rings[1:])
        if not p.is_valid or p.is_empty:
            raise ValueError("Invalid building or water ring")
        return p

    campus = polygon(main)
    lake = polygon(by_id[608727939])
    ids = main["properties"]["rings"][0]["nodes"]
    ll = dict(zip(ids, main["geometry"]["coordinates"][0], strict=True))
    nodes = {k: complex(*PROJ.transform(*v)) for k,v in ll.items()}
    anchors = {k: nodes[v] for k,v in KEYS.items()}
    centroid = campus.centroid
    # Remove false easting/northing before computing tight rectangle.
    centered = translate(campus, -centroid.x, -centroid.y)
    hull = list(centered.minimum_rotated_rectangle.exterior.coords)
    rectangle = sorted([math.dist(x,y) for x,y in zip(hull, hull[1:])], reverse=True)[::2]
    outer = Polygon(campus.exterior)
    edges = {}
    for left, right in (("P1","P2"),("P3","P4"),("P3","P1"),("P4","P2"),("P6","P5")):
        vec = anchors[right] - anchors[left]
        bearing, _, distance = GEO.inv(*ll[KEYS[left]], *ll[KEYS[right]])
        edges[left+"-"+right] = dict(grid_length_m=abs(vec),
                                   grid_deg_ccw_east=math.degrees(cmath.phase(vec)),
                                   geodesic_m=distance, true_azimuth_from_start_deg=bearing % 360)
    entries = {}
    for key in MOUTH:
        f = by_id[key]
        if f["properties"].get("entrance") != "yes" or f["geometry"]["coordinates"] != ll[key]:
            raise ValueError("Recheck entry tags")
        entries[key] = dict(lon_lat=ll[key], grid_EN=xy(nodes[key]),
                            distance_to_water_polygon_m=lake.distance(Point(*xy(nodes[key]))))
    start, shore = nearest_points(campus, lake)
    factor = Proj("EPSG:32650").get_factors(*ll[KEYS["P1"]])
    return dict(attribution=CREDIT, license=LICENSE, source=data["source"],
                osm_versions={k: v["properties"]["version"] for k, v in by_id.items()},
                data_sha256=sha(osm), drawings=base["sources"],
                projection="WGS84 lon,lat (degrees) -> EPSG:32650 E,N (m). No height data.",
                pyproj=pyproj.__version__, shapely=shapely.__version__,
                P1_grid_convergence_deg=factor.meridian_convergence,
                P1_projection_scale=factor.meridional_scale, osm_control_ids=KEYS,
                envelope=dict(min_area_rectangle_m=rectangle, exterior_m2=outer.area,
                              inner_m2=outer.area-campus.area, footprint_m2=campus.area),
                chords=edges, entrances=entries,
                lake=dict(shortest_m=start.distance(shore), building_EN=list(start.coords[0]),
                          bank_EN=list(shore.coords[0])),
                registration="E+iN = a * (u-i*v) + b. Residual = projection - OSM.",
                floor=register(base["points"], anchors, "floor_px"),
                campus=register(base["points"], anchors, "campus_px"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("registration", type=Path, help="registration.json generated by register.py")
    cli.add_argument("output", type=Path, help="new output directory")
    src = cli.add_mutually_exclusive_group()
    src.add_argument("--xml", type=Path, help="original OSM API map in XML format")
    src.add_argument("--geojson", type=Path, help="previously extracted data, offline")
    args = cli.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    path = args.geojson or HERE / "library-lake.geojson"
    if args.xml:
        path = args.output / "library-lake.geojson"
        dump(path, extract(args.xml))
    report = measure(path, args.registration)
    dump(args.output / "study.json", report)
    subprocess.run([sys.executable, "-I", HERE / "plate.py", path, args.output], check=True)
    for name in ("floor", "campus"):
        print(name, "RMS (metres)", report[name]["main"]["rms_m"])

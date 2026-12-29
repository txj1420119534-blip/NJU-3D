"""Regenerate candidates from public, separately archived data, never fetch at build time."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
from pyproj import Transformer
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from shapely import contains_xy
from shapely.geometry import Polygon, LineString, mapping
from shapely.ops import unary_union
import rasterio

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frame import dump, load, ORIGIN, avenue, shapes

OSM = "e119dd41723e8cc778ed970f0b62e9ae1d46fd4ead967e9244e8f043ca078590"
DEM = "a630f65dd4c957f56ce2c6d1263156bb625dbf71949cd8f58f272ed43eae465b"
SRTM = "11d60481906f5a523f7d30372ba3f981debf39eb044058f9cd34022f40f5954f"
QUERY = """[out:json][timeout:60];
(nwr(32.17550,118.69465,32.18444,118.70700););
out body geom;
"""
GLO = ("https://copernicus-dem-30m.s3.amazonaws.com/"
       "Copernicus_DSM_COG_10_N32_00_E118_00_DEM/Copernicus_DSM_COG_10_N32_00_E118_00_DEM.tif")
SRTM_URL = "https://s3.amazonaws.com/elevation-tiles-prod/skadi/N32/N32E118.hgt.gz"


def verify(path, expected, latest):
    value = sha256(path.read_bytes()).hexdigest()
    if not latest and value != expected:
        raise ValueError(f"Input differs from measurement baseline: {path}")
    return value


def extract(path, target, latest):
    checksum = verify(path, OSM, latest)
    data = load(path)
    features = []
    keys = {"name", "highway", "building", "building:levels", "height", "landuse",
            "natural", "water", "waterway", "leisure", "amenity", "surface", "bridge"}
    for el in data["elements"]:
        tags = {k: v for k, v in el.get("tags", {}).items() if k in keys}
        if el["type"] != "way" or not tags or not el.get("geometry"):
            continue
        coords = [(p["lon"], p["lat"]) for p in el["geometry"]]
        poly = coords[0] == coords[-1] and "highway" not in tags
        geom = (Polygon if poly else LineString)(coords)
        features.append({"type": "Feature", "id": "w" + str(el["id"]),
                         "properties": tags, "geometry": mapping(geom)})
    dump(target, {"type": "FeatureCollection", "name": "Pukou",
                  "license": "© OpenStreetMap contributors · ODbL 1.0",
                  "sha256": checksum, "date": data["osm3s"]["timestamp_osm_base"],
                  "query": QUERY, "features": features})


def surface(file, exclude, pts):
    # Work in one-degree tiles. Suppress roofs but retain broad hillside trends.
    if file.suffix == ".gz":
        import gzip
        z = np.frombuffer(gzip.decompress(file.read_bytes()), dtype=">i2").reshape((3601, 3601))
        rows, cols = np.mgrid[2900:3000, 2440:2610]
        heights = z[rows, cols].astype(float).ravel()
        lon, lat = 118 + cols.ravel() / 3600, 33 - rows.ravel() / 3600
    else:
        with rasterio.open(file) as src:
            if src.crs.to_epsg() != 4326:
                raise ValueError(src.crs)
            win = rasterio.windows.from_bounds(118.679, 32.166, 118.725, 32.195, src.transform)
            win = win.round_offsets().round_lengths()
            heights = src.read(1, window=win).ravel()
            rows, cols = np.indices((win.height, win.width))
            lon, lat = src.xy(rows.ravel() + win.row_off, cols.ravel() + win.col_off)
    t = Transformer.from_crs(4326, 32650, always_xy=True)
    x, y = avenue(*t.transform(lon, lat))
    mask = ((heights > -20) & (heights < 160) & np.isfinite(heights)
            & ~contains_xy(exclude, x, y))
    xy = np.column_stack((x[mask], y[mask]))
    d, idx = cKDTree(xy).query(pts, k=60)
    w = np.exp(-0.5 * (d / 53.)**2)
    h = heights[mask][idx]
    order = np.argsort(h, axis=1, kind="stable")
    w = np.take_along_axis(w, order, axis=1)
    h = np.take_along_axis(h, order, axis=1)
    q = w.cumsum(1) / w.sum(1, keepdims=True)
    return np.sum(h * np.maximum(0, np.minimum(q, .44) - np.maximum(q - w/w.sum(1, keepdims=True), .15)), axis=1)/.29


def terrain(dem, check, target, latest):
    checksum = verify(dem, DEM, latest)
    vec = shapes()
    exclude = unary_union([g.buffer(11) for t, g in vec.values() if "building" in t])
    yy, xx = np.mgrid[-860:861:20, -1220:721:20]
    pts = np.column_stack((xx.ravel(), yy.ravel()))
    ix = (43, 61)
    def sample(f):
        h = gaussian_filter(surface(f, exclude, pts).reshape(xx.shape), sigma=1.22)
        return (h - h[ix]), float(h[ix])
    z, base = sample(dem)
    result = {"origin": ORIGIN, "x": int(xx.min()), "y": int(yy.min()), "step": 20,
              "reference": round(base, 4), "source": GLO, "sha256": checksum,
              "description": "Model terrain trend from Copernicus GLO-30; see NOTICE.txt",
              "z": z.round(3).tolist()}
    if check:
        result["check_hash"] = verify(check, SRTM, latest)
        checkz, offset = sample(check)
        valid = contains_xy(vec[89782182][1], xx, yy)
        delta = np.abs(z - checkz)[valid]
        result.update(check_source=SRTM_URL, srtm_z0=round(offset, 4),
                      samples=int(valid.sum()), p50_p90=np.percentile(delta, [50,90]).round(3).tolist())
        print("SRTM vs GLO", result["p50_p90"], "extremes", z[valid].min(),z[valid].max())
    dump(target, result)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    select = p.add_mutually_exclusive_group(required=True)
    select.add_argument("--overpass", type=Path)
    select.add_argument("--dem", type=Path)
    p.add_argument("--srtm", type=Path)
    p.add_argument("--new", action="store_true", help="create an unverified candidate")
    a = p.parse_args()
    if a.overpass:
        extract(a.overpass, a.out, a.new)
    else:
        terrain(a.dem, a.srtm, a.out, a.new)

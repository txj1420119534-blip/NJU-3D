"""Create a new survey candidate from licensed inputs. Never edits the frozen data."""
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import sys
import xml.etree.ElementTree as ET

import numpy as np
from pyproj import Transformer, Proj
from scipy.ndimage import map_coordinates, gaussian_filter
import rasterio
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parent))
from controls import calibrate

SOURCES = {
    "sz.osm": "https://api.openstreetmap.org/api/0.6/map?bbox=120.366,31.344,120.392,31.363",
    "glo.tif": ("https://copernicus-dem-30m.s3.amazonaws.com/"
                "Copernicus_DSM_COG_10_N31_00_E120_00_DEM/"
                "Copernicus_DSM_COG_10_N31_00_E120_00_DEM.tif"),
    "srtm.gz": "https://s3.amazonaws.com/elevation-tiles-prod/skadi/N31/N31E120.hgt.gz",
}
BOUNDARY = 887836372
SELECT = {BOUNDARY, 1596831409, 1596831413, *range(1596831414,1596831424),
          *range(1597405504,1597405512)}
NODES = {13592799618, 11266918127, 14161944844, 14161944847}
FWD = Transformer.from_crs(4326,32651,always_xy=True)
BACK = Transformer.from_crs(32651,4326,always_xy=True)


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def vectors(file):
    osm = ET.parse(file)
    node = {}
    for n in osm.findall("node"):
        p = FWD.transform(float(n.get("lon")),float(n.get("lat")))
        node[int(n.get("id"))] = [round(d,3) for d in p]
    ways = {}
    for way in osm.findall("way"):
        i = int(way.get("id"))
        if i in SELECT:
            ways[str(i)] = {"version": int(way.get("version")),
                            "date": way.get("timestamp")[:10],
                            "p":[node[int(x.get("ref"))] for x in way.findall("nd")]}
    if len(ways) != len(SELECT):
        raise RuntimeError("OSM ways changed, review control points first")
    return {"epsg":32651, "origin":FWD.transform(120.38,31.353),
            "license":"ODbL 1.0 © OpenStreetMap contributors, see NOTICE.txt",
            "ways":ways, "nodes":{str(n):node[n] for n in sorted(NODES)}}


def surface(path, ctrl):
    # Local 20-m grid in grid coordinates, no pixel-plane rotation.
    x,y = np.meshgrid(np.arange(-1300,821,20), np.arange(-1050,691,20))
    lon,lat = BACK.transform(x+ctrl["E0"],y+ctrl["N0"])
    with rasterio.open(path/"glo.tif") as src:
        assert src.crs.to_epsg()==4326
        u,v = (~src.transform)*(lon,lat)
        cop = map_coordinates(src.read(1),[v-.5,u-.5],order=1).astype(float)
    hgt = np.frombuffer(gzip.open(path/"srtm.gz").read(),dtype=">i2").reshape(3601,3601)
    srtm = map_coordinates(hgt.astype(float),[(32-lat)*3600,(lon-120)*3600], order=1)
    assert np.isfinite(cop).all() and 38<cop.max()<120 and cop.min()>-20
    assert np.isfinite(srtm).all() and 38<srtm.max()<120 and srtm.min()>-20
    # GLO-30 pre-grading canopy and absolute datum do not set FFL.
    relief = gaussian_filter(cop, .60)-6
    ds = np.abs((srtm-4)-relief)
    p = np.unravel_index(np.argmax(relief),relief.shape)
    return {"x":int(x.min()), "y":int(y.min()),"pitch":20, "z":relief.round(2).tolist(),
            "peak":[int(x[p]),int(y[p]),round(float(relief[p]),2)],
            "crosscheck":{"srtm_approx_abs_delta_median":round(float(np.median(ds)),2),
                          "p90":round(float(np.percentile(ds,90)),2)}}


def dump(path, data, pretty=False):
    path.write_text(json.dumps(data,indent=2 if pretty else None, ensure_ascii=False,
                               separators=(",",": ") if pretty else (",",":"))+"\n")


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("raw",type=Path)
    ap.add_argument("out",type=Path)
    opt=ap.parse_args()
    opt.out.mkdir(parents=True, exist_ok=False)
    meta={k:{"url":v,"sha256":digest(opt.raw/k)} for k,v in SOURCES.items()}
    roads=vectors(opt.raw/"sz.osm")
    dump(opt.out/"roads.json",roads)
    ctrl=calibrate(roads)
    poly=Polygon(roads["ways"][str(BOUNDARY)]["p"])
    assert poly.is_valid and poly.area>1e6
    ctrl["area_m2"]=round(poly.area,2)
    lon,lat=BACK.transform(ctrl["E0"],ctrl["N0"])
    ctrl["lonlat"]=[lon,lat]
    ctrl["meridian_convergence"]=Proj(32651).get_factors(lon,lat).meridian_convergence
    ctrl["inputs"]=meta
    dump(opt.out/"fit.json",ctrl,True)
    dem=surface(opt.raw,ctrl)
    dump(opt.out/"height.json",dem)
    print(ctrl["grid"]["fit"],ctrl["grid"]["validation"],ctrl["frame_degrees"],dem["peak"])


if __name__=="__main__":
    main()

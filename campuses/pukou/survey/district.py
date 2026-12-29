"""Freeze an ODbL extract of the urban context. No network at build time.

Use a separate layer so no campus footprint is ever replaced by a newer
neighbourhood export. Retain WGS84 coordinates and original identifiers.
"""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

from pyproj import Transformer
from shapely.geometry import Polygon, LineString

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import HERE, avenue, dump, load

HASH="68a8e2c37eeb3031d106632a3323b0f2a293a4c5112447c61900a62b9ab55ac4"
QUERY="""[out:json][timeout:60];
(way(32.155,118.673,32.205,118.728););
out body geom;
"""
WIDTH={"motorway":12.5,"trunk":13.6,"trunk_link":7.12,"primary":14.6,
       "secondary":14.5,"secondary_link":6.8,"tertiary":11.4,"tertiary_link":6.,
       "unclassified":9.5,"residential":7.21,"living_street":5.1,"service":5.13}
LOCAL={"学府路":22.,"兰山路":6.31,"永固路":13.24,"侨康路":13.4,"高新北路":18.1}
USES={"commercial","industrial","residential","grass","meadow","forest","retail",
      "orchard","reservoir","farmland","allotments","brownfield"}
KEYS={"name","highway","building","building:levels","height","landuse","natural","water",
      "waterway","leisure","amenity","bridge","lanes","tunnel","railway","layer","oneway"}


def freeze(src,out,update):
    h=sha256(src.read_bytes()).hexdigest()
    if not update and h!=HASH:raise ValueError("Use --update only with an explicitly revised extract")
    data=load(src)
    found=[]
    for way in data["elements"]:
        tags={k:v for k,v in way.get("tags",{}).items() if k in KEYS}
        g=way.get("geometry",[])
        if way["type"]!="way" or not g or "tunnel" in tags and tags["tunnel"]!="no":continue
        line=tags.get("highway") in WIDTH or "waterway" in tags or tags.get("railway")=="rail"
        area=(tags.get("building","no") not in ("no","construction","proposed","roof")
              or tags.get("landuse") in USES or tags.get("natural") in ("wood","water","grassland")
              or tags.get("amenity") in ("school","college","university")
              or tags.get("leisure") in ("park","stadium","pitch"))
        if not (line or area):continue
        points=[[p["lon"],p["lat"]] for p in g]
        if not line and (len(points)<4 or points[0]!=points[-1]):continue
        found.append(dict(type="Feature",id=f'w{way["id"]}',properties=tags,
                          geometry=dict(type="LineString" if line else "Polygon",
                                        coordinates=points if line else [points])))
    dump(out,dict(type="FeatureCollection",name="Pukou outer context",sha256=h,query=QUERY,
         date=data["osm3s"]["timestamp_osm_base"],license="© OpenStreetMap contributors · ODbL 1.0",
         features=found))
    print(out,len(found),Counter(x["geometry"]["type"] for x in found))


def context():
    tx=Transformer.from_crs(4326,32650,always_xy=True)
    for f in load(HERE/"district.geojson")["features"]:
        isline=f["geometry"]["type"]=="LineString"
        coords=f["geometry"]["coordinates"]
        x,y=tx.transform(*zip(*(coords if isline else coords[0])))
        xy=[avenue(e,n) for e,n in zip(x,y)]
        g=(LineString if isline else Polygon)(xy)
        if not g.is_valid:g=g.buffer(0)
        yield int(f["id"][1:]),f["properties"],g


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("source",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--update",action="store_true")
    a=ap.parse_args()
    freeze(a.source,a.out,a.update)

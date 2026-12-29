"""Engineering frame. Working axes along the avenue, exchange axes along UTM."""
from math import cos, radians, sin
from pathlib import Path
from json import loads, dumps

HERE = Path(__file__).resolve().parent
ORIGIN = (660636.8036710015, 3561676.6178467614)
ANGLE = 1.35
C, S = cos(radians(ANGLE)), sin(radians(ANGLE))


def grid(x, y):
    """Rotate avenue coordinates to Blender or UTM offsets."""
    return C * x - S * y, S * x + C * y


def avenue(e, n):
    x, y = e - ORIGIN[0], n - ORIGIN[1]
    return C * x + S * y, -S * x + C * y


def dump(path, data):
    with Path(path).open("x", encoding="utf8") as out:
        out.write(dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n")


def load(path):
    return loads(Path(path).read_text(encoding="utf8"))


def shapes():
    """Read the ODbL subset. Keep GIS dependencies out of Blender."""
    from pyproj import Transformer
    from shapely.geometry import shape
    from shapely.ops import transform
    t = Transformer.from_crs(4326, 32650, always_xy=True)

    def change(lon, lat):
        return avenue(*t.transform(lon, lat))

    return {int(f["id"][1:]): (f["properties"], transform(change, shape(f["geometry"])))
            for f in load(HERE / "pukou.geojson")["features"]}

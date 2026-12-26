"""Offline synthetic data test. No campus measurements or third-party assets."""
from importlib.metadata import version
from io import BytesIO
import math

import cv2
import numpy as np
import osmium
from PIL import Image
import pyproj
import rasterio
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from scipy.spatial import ConvexHull
from shapely import Polygon, from_geojson, to_geojson
import trimesh


def require(test, message):
    if not test:
        raise RuntimeError(message)


class Footprint(osmium.SimpleHandler):
    polygon = None

    def way(self, way):
        if way.tags.get("building") == "yes" and way.is_closed():
            self.polygon = Polygon([(pt.lon, pt.lat) for pt in way.nodes])


def projected_footprint():
    reader = Footprint()
    reader.apply_buffer(b"""<osm version="0.6">
      <node id="1" lon="117" lat="32"/>
      <node id="2" lon="117.001" lat="32"/>
      <node id="3" lon="117.001" lat="32.0005"/>
      <node id="4" lon="117" lat="32.0005"/>
      <way id="5"><nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="4"/>
        <nd ref="1"/><tag k="building" v="yes"/></way>
    </osm>""", "osm", locations=True)
    poly = reader.polygon
    require(poly is not None and poly.is_valid, "Invalid OSM building")
    decoded = from_geojson(to_geojson(poly))
    require(poly.equals_exact(decoded, 1e-10), "GeoJSON coordinates changed")
    lon, lat = decoded.exterior.xy
    project = pyproj.Transformer.from_crs(4326, 32650, always_xy=True)
    east, north = project.transform(lon, lat, errcheck=True)
    restored = project.transform(east, north, direction="INVERSE", errcheck=True)
    np.testing.assert_allclose(restored, (lon, lat), rtol=0, atol=1e-9)
    require(abs(east[0] - 500000) < 0.001 and east[1] > east[0] and north[3] > north[0],
            "UTM zone or axis order mismatch")
    building = Polygon(zip(east, north))
    require(5200 < building.area < 5300, "Unexpected footprint area in square metres")
    return building


def terrain_and_mask(building):
    # Place the building's centroid in row 1, column 2 of a synthetic GeoTIFF.
    x, y = building.centroid.coords[0]
    heights = np.arange(20, dtype="float32").reshape(4, 5)
    heights[0, 0] = -9999
    with MemoryFile() as mem:
        with mem.open(driver="GTiff", width=5, height=4, count=1, dtype="float32",
                      crs="EPSG:32650", transform=from_origin(x - 25, y + 15, 10, 10),
                      nodata=-9999) as dst:
            dst.write(heights, 1)
        with mem.open() as src:
            require(src.crs.to_epsg() == 32650, "DEM lost its CRS")
            z = float(next(src.sample([(x, y)]))[0])
            require(z == 7, "Incorrect DEM sample")
            mask = src.read_masks(1)
    png = BytesIO()
    Image.fromarray(mask).save(png, "PNG")
    decoded = cv2.imdecode(np.frombuffer(png.getvalue(), np.uint8), cv2.IMREAD_GRAYSCALE)
    np.testing.assert_array_equal(decoded, mask)
    require(decoded[0, 0] == 0 and cv2.countNonZero(decoded) == 19, "Incorrect nodata mask")
    return z


def mesh_check(building, z):
    # Use a local origin before meshing. A convex hull is suitable only for this fixture.
    xy = np.asarray(building.exterior.coords)[:-1]
    xy = xy - xy[0]
    vertices = np.array([(x, y, h) for h in (z, z + 3) for x, y in xy])
    hull = ConvexHull(vertices)
    mesh = trimesh.Trimesh(vertices=vertices, faces=hull.simplices)
    mesh.fix_normals()
    require(mesh.is_volume and math.isclose(mesh.volume, 3 * building.area, rel_tol=1e-8),
            "Footprint extrusion failed")
    return mesh.volume


if __name__ == "__main__":
    for pkg in ("osmium", "pyproj", "rasterio", "shapely", "numpy", "scipy",
                "trimesh", "networkx", "pillow", "opencv-python-headless"):
        print(pkg, version(pkg))
    print("PROJ", pyproj.proj_version_str, "GDAL", rasterio.__gdal_version__)
    footprint = projected_footprint()
    elevation = terrain_and_mask(footprint)
    volume = mesh_check(footprint, elevation)
    print(f"Synthetic OSM -> GeoJSON -> UTM 50N: {footprint.area:.2f} m²; "
          f"DEM: {elevation:.1f} m, PNG mask OK; closed prism: {volume:.2f} m³")

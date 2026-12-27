"""Pure Python sampling of the campus-scale trend. Z is not a surveyed datum."""
import json
from math import floor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(path=None):
    """Load the committed surface, or an explicit elevation.json."""
    path = Path(path) if path else HERE / 'elevation.json'
    return json.loads(path.read_text(encoding='utf8'))


def height(grid, x, y):
    """Bilinear terrain height before any building pads, road or bank constraints."""
    u = (x - grid['x0']) / grid['step']
    v = (y - grid['y0']) / grid['step']
    z = grid['z']
    if not (0 <= u <= len(z[0])-1 and 0 <= v <= len(z)-1):
        raise ValueError(f'Outside Xianlin grid: {x}, {y}')
    i = min(floor(u), len(z[0])-2)
    j = min(floor(v), len(z)-2)
    s, t = u - i, v - j
    a, b = z[j], z[j+1]
    return (a[i]*(1-s)+a[i+1]*s)*(1-t) + (b[i]*(1-s)+b[i+1]*s)*t


def sample(grid=None):
    if grid is None:
        grid = load()
    return lambda x, y: height(grid, x, y)


def water(grid, x, y):
    """Visual shore controls only, evaluated within the six mapped water polygons."""
    if y > 750:
        key = 'w882820204' if x < -500 else 'w882820203'
        return grid['basins'][key]
    # Both named lakes are level. Join the two canal reaches without edge jumps.
    east = min(1., max(0., (x+310.)/226.))
    north = min(1., max(0., (y-55.)/135.))
    return -3.15 + 2.20*east - (.75*north if x < -350. else 0.)

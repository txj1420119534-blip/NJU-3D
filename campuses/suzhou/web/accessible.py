"""One continuous browser-surface walk. Only the first location is snapped."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

sys.path.append(str(Path(__file__).resolve().parent))
from pack import pack_assets, terse, BASE
from geometry import wing

# Coordinates are independent of the rendered buffers. A lift command starts
# outside a doorway. The driver must call, board, ride and exit using that door.
WEST = (-20.23, -46.12)
NORTH = (23.73, -64.11)
SOUTH = (23.73, -109.24)
WELL = (15.37, -86.22)
# Tuples are local XY. A string specifies a destination by landing name.
ROUTE = [
    (0, 3.81), (0, -24.17), (-10.31, -24.17), (-10.31, -31.06), (-16.76, -31.06), (-16.76, -46.12), WEST, 'west/4',
    (-16.76, -46.12), (-16.76, -40.94), (23.73, -40.94), (23.73, -31.),
    (44.63, -31.), (44.63, -68.5), (23.73, -68.5), NORTH, 'north/5',
    (23.73, -67.), (15.37, -67.), (15.37, -103.), (23.73, -103.), SOUTH, 'south/4',
    (23.73, -112.1), (-16.76, -112.1),
    (-16.76,-121.16), (-68.261,-121.16), (-68.261,-131.4), (-65.13,-131.11),
    (-68.261,-131.4), (-68.261,-121.16), (-16.76,-121.16),
    (-16.76, -46.12), WEST, 'west/5',
    (-16.76, -46.12), (-16.76, -14.42), (-16.76, -46.12), WEST, 'west/4',
    (-16.76, -46.12), (-16.76, -112.1), (23.73, -112.1), SOUTH, 'south/3',
    (23.73, -102.5), (49.28, -102.5),
    (49.28, -68.5), (23.73, -68.5), NORTH, 'north/1',
    (23.73, -67.421), (44.63, -67.421), (44.63, -49.), (14.7, -49.),
    (14.7, -64.1), (1.31, -64.1), (1.31, -97.86), (15.09, -97.86), (15.09, -86.22),
    WELL, 'well/B1', (15.07, -86.22), (14.44, -82.68),
    (14.44, -84.04), (8.66, -84.04), (8.66, -86.22), (8.66, -84.04), (14.44, -84.04),
    (15.07, -86.22), WELL, 'well/1',
    (15.09, -86.22), (15.09, -97.86), (16.96, -97.86), (16.96, -121.),
    (44.63,-121.),(47.523,-121.),(47.523,-126.537),(53.237,-126.537),
    (53.237,-121.299),(64.757,-121.299),(53.237,-121.299),(53.237,-116.092),
    (44.63,-116.092),(44.63,-104.043),(23.73,-104.043),SOUTH,'south/2',(23.73,-104.043),
    (44.63, -104.043), (44.63, -137.263), (23.71,-137.263), (23.71,-132.51),
    (18., -132.51), (0., -132.51), (0., -130.74)
]


def program(meta, library=False, platforms=False, seventeen=False):
    """Metric checkpoints shared by the guide and the round-trip driver."""
    if not meta['lifts']:
        raise ValueError('Model does not contain lifts')
    route, transform = ROUTE, wing
    target = dict(label='garden', car='west', rides=10, height=5.435)
    if not (library or platforms or seventeen) and any(car['key']=='report' for car in meta['lifts']):
        from reportwalk import lift_trip
        at=route.index('well/1')+1
        route=route[:at]+[(15.09,-86.22),(15.09,-97.86),*lift_trip(),(15.09,-97.86)]+route[at+1:]
        target['rides']+=3
        if any(p['key']=='garage_shell' for p in meta['parts']):
            from garagewalk import through
            at=route.index((8.66,-86.22))
            underground=[q[:2] for q in through()]
            route=route[:at]+underground+underground[-2::-1]+route[at+1:]
    if library or platforms:
        from librarywalk import lift_route
        from library_frame import CENTER
        from civic import xyz
        route = lift_route(platforms)
        def transform(x,y):
            return xyz(CENTER,x,y,0.)[:2]
        target = dict(label='reading', car='library', rides=7, height=34.042)
    if seventeen:
        if library or platforms:raise ValueError('Choose a single route')
        from meal17 import trip
        from ren_frame import site
        from seventeen_frame import DECK
        route,transform=trip(),site
        target=dict(label='canteen',car='seventeen',rides=1,height=DECK,remote=True)
    target['origin'] = transform(0.,0.)
    # Return from the destination along the same polyline. Each outbound trip
    # records the original landing, independent of where the car was parked.
    legs = []
    floor = '1'
    for q in route:
        if isinstance(q, str):
            car, level = q.split('/')
            legs[-1] += [q, car + '/' + floor]
            floor = level
        else:
            legs.append([transform(*q)])
    tests = []
    for leg in legs:
        tests.extend(leg[:2])
    tests.append(target['label'])
    for leg in reversed(legs[:-1]):
        tests.extend(leg[::2])
    return target, tests


def run(model, out, library=False, platforms=False, seventeen=False):
    meta, raw = pack_assets(model, contacts_only=True)
    meta['circuit'], tests = program(meta, library, platforms, seventeen)
    payload = terse(dict(meta=meta, tests=tests)).encode()
    code = '\n'.join((BASE / (n + '.js')).read_text()
                     for n in ('reflection', 'draw', 'walk', 'lifts', 'test_stream', 'stepcheck'))
    result = subprocess.run(['node', '-e', code], input=len(payload).to_bytes(4, 'little') + payload + raw,
                            check=False, stdout=subprocess.PIPE)
    if result.returncode:
        raise SystemExit(result.returncode)
    info = json.loads(result.stdout)
    with out.open('x') as f:
        json.dump(info, f, indent=2, ensure_ascii=False)
        f.write('\n')
    print({k: v for k, v in info.items() if k != 'events'})


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('model', type=Path)
    ap.add_argument('report', type=Path)
    ap.add_argument('--library', action='store_true')
    ap.add_argument('--seventeen',action='store_true',help='Canteen 17 and its two-stop lift')
    ap.add_argument('--platforms', action='store_true',
                    help='Include two public-platform loops in the library walk')
    args = ap.parse_args()
    if args.seventeen and (args.library or args.platforms):
        ap.error('--seventeen cannot be combined with a library route')
    run(args.model, args.report, library=args.library, platforms=args.platforms, seventeen=args.seventeen)

"""Apparent solar longitude and geometric centre of the Sun at the campus.

NOAA solar calculator equations after Meeus, no atmospheric refraction.
All input clock readings are China Standard Time, with no summer adjustment.
Only the directions use this calculation, not cloud cover or illuminance.
"""

import argparse
from datetime import datetime, timezone, timedelta
from math import asin, atan2, cos, degrees, radians, sin, tan

LAT, LON = 32.1160364, 118.955073
# Clockwise angle from true north to grid north at the project origin.
GRID = 1.03968
CST = timezone(timedelta(hours=8))
DATES = ('2026-03-20', '2026-06-21', '2026-12-22')


def sun(day, minutes):
    """East-positive azimuth from north in degrees, altitude and horizontal shadow."""
    if not 0 <= minutes < 1440:
        raise ValueError('Clock time outside [00:00, 24:00)')
    local = datetime.strptime(day, '%Y-%m-%d').replace(tzinfo=CST) + timedelta(minutes=minutes)
    if not 2000 <= local.year <= 2050:
        raise ValueError('Use a modern 2000–2050 date')
    epoch = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
    t = (local - epoch).total_seconds() / (36525 * 86400)
    lon = (280.46646 + t * (36000.76983 + t * 0.0003032)) % 360
    mean = radians(357.52911 + t * (35999.05029 - t * 0.0001537))
    e = 0.016708634 - t * (0.000042037 + t * 0.0000001267)
    centre = (
        sin(mean) * (1.914602 - t * (0.004817 + 0.000014 * t))
        + sin(2 * mean) * (0.019993 - t * 0.000101)
        + sin(3 * mean) * 0.000289
    )
    omega = radians(125.04 - t * 1934.136)
    apparent = radians(lon + centre - 0.00569 - 0.00478 * sin(omega))
    seconds = 21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))
    tilt = radians(23 + (26 + seconds / 60) / 60 + 0.00256 * cos(omega))
    dec = asin(sin(tilt) * sin(apparent))
    y = tan(tilt / 2) ** 2
    l2 = 2 * radians(lon)
    correction = 4 * degrees(
        y * sin(l2)
        - 2 * e * sin(mean)
        + 4 * e * y * sin(mean) * cos(l2)
        - 0.5 * y * y * sin(2 * l2)
        - 1.25 * e * e * sin(2 * mean)
    )
    hour = radians((minutes + correction + 4 * LON - 480) / 4 - 180)
    lat = radians(LAT)
    east = -cos(dec) * sin(hour)
    north = cos(lat) * sin(dec) - sin(lat) * cos(dec) * cos(hour)
    up = sin(lat) * sin(dec) + cos(lat) * cos(dec) * cos(hour)
    az = degrees(atan2(east, north)) % 360
    el = asin(up)
    return dict(
        minute=minutes,
        true_az=az,
        bearing=(az - GRID) % 360,
        elevation=degrees(el),
        shadow_m=1 / tan(el) if el > 0 else None,
    )


def daylight(date, step):
    return [row for t in range(0, 1440, step) if (row := sun(date, t))['elevation'] >= 3.0]


def check():
    # Use an independent ephemeris only on request, never for normal renders.
    import ephem
    import pyproj
    import statistics

    observer = ephem.Observer()
    observer.lat = str(LAT)
    observer.lon = str(LON)
    observer.elevation = 16.0
    observer.pressure = 0.0
    err = abs(pyproj.Proj('EPSG:32650').get_factors(LON, LAT).meridian_convergence - GRID)
    if err > 0.00001:
        raise ValueError('Grid convergence differs from projection')
    d_az, d_alt = [], []
    for day in DATES:
        for row in daylight(day, 5):
            local = datetime.fromisoformat(day).replace(tzinfo=CST) + timedelta(minutes=row['minute'])
            observer.date = local.astimezone(timezone.utc).replace(tzinfo=None)
            other = ephem.Sun(observer)
            d_az.append(abs((degrees(other.az) - row['true_az'] + 180) % 360 - 180))
            d_alt.append(abs(degrees(other.alt) - row['elevation']))
    print('PyEphem', ephem.__version__, len(d_az), 'readings, grid error', err)
    for name, errors in [('azimuth', d_az), ('altitude', d_alt)]:
        print(name, 'median', statistics.median(errors), 'maximum', max(errors), 'degrees')
    if max(d_az) > 0.10 or max(d_alt) > 0.03:
        raise ValueError('Solar position outside angular tolerance')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('date', nargs='?', default=DATES[0])
    p.add_argument('time', nargs='?', default='12:00', help='Local time HH:MM')
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    if a.check:
        check()
    else:
        clock = datetime.strptime(a.time, '%H:%M')
        print(sun(a.date, clock.hour * 60 + clock.minute))

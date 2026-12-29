"""Approximate daylight direction, Nanjing local time. No weather inference.

Fractional-year solar series following NOAA's general solar calculations.
The parallel-ray estimate neglects refraction, terrain and local horizon.
"""
import argparse
import calendar
from datetime import datetime
import json
from math import asin, atan2, cos, degrees, pi, radians, sin

LAT=32.18015034
LON=118.70389464
GRID_NORTH_ROTATION=.90766  # true north is west of grid north in zone 50N


def rotate(x,y,a):
    a=radians(a)
    return x*cos(a)-y*sin(a),x*sin(a)+y*cos(a)


def direction(iso,working_angle=1.35):
    # Use only naive China civil time. Avoid dependence on host local timezone.
    timestamp=datetime.strptime(iso,"%Y-%m-%dT%H:%M")
    hours=timestamp.hour+timestamp.minute/60
    day=timestamp.timetuple().tm_yday
    fraction=2*pi/(366 if calendar.isleap(timestamp.year) else 365)*(day-1+(hours-12)/24)
    a=fraction
    eqtime=229.18*(.000075+.001868*cos(a)-.032077*sin(a)-.014615*cos(2*a)-.040849*sin(2*a))
    decl=(.006918-.399912*cos(a)+.070257*sin(a)-.006758*cos(2*a)+.000907*sin(2*a)
          -.002697*cos(3*a)+.00148*sin(3*a))
    ha=radians(hours*15+eqtime/4+LON-120-180)
    lat=radians(LAT)
    east=-cos(decl)*sin(ha)
    north=cos(lat)*sin(decl)-sin(lat)*cos(decl)*cos(ha)
    up=sin(lat)*sin(decl)+cos(lat)*cos(decl)*cos(ha)
    alt=degrees(asin(up))
    if alt<4:
        raise ValueError("Use this simple model for daytime only, elevation >=4 degrees")
    x,y=rotate(east,north,GRID_NORTH_ROTATION)
    u,v=rotate(x,y,-working_angle)
    return dict(iso=iso+"+08:00",latitude=LAT,longitude=LON,altitude_deg=alt,
                azimuth_true_deg=degrees(atan2(east,north))%360,
                azimuth_grid_deg=degrees(atan2(x,y))%360,
                grid=[x,y,up],working=[u,v,up])


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("timestamp",nargs="+")
    ap.add_argument("--args",action="store_true")
    a=ap.parse_args()
    for when in a.timestamp:
        values=direction(when)
        if a.args:print(*values["working"])
        else:print(json.dumps(values,ensure_ascii=False,indent=2))

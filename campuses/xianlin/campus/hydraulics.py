"""Lizhao water display, metric nozzle line, no dependence on Blender or a cache.

NJU 486971 frames 023/027 and 490641 frame 018 show a long row and
a violet wash. Choreography, pressures, optics, end points and nozzle spacing
are original visual estimates. The calm scene remains the default.
"""
from math import sin,cos,pi,tau,sqrt
from dataclasses import dataclass

G = 9.80665
N = 42
PERIOD = 24.
LEVEL = -1.95
YAW = 9.88*pi/180


@dataclass(frozen=True)
class Outlet:
    index: int
    tier: int
    location: tuple
    phase: float
    ux: float
    uy: float


def emitters(shift):
    for index in range(N):
        x,y = 104.2+.055*sin(1.27*index), -40.+39.*index/(N-1)
        height = 1 if (index+1)%3==0 else 0
        if index in (17,20,23):
            height = 2
        yaw = YAW+(.31*sin(.23*index) if height else .59*sin(.32*index))
        yield Outlet(index,height,(shift[0]+x*cos(YAW)-y*sin(YAW),
                                  shift[1]+x*sin(YAW)+y*cos(YAW),LEVEL+.08),
                     index*tau/(N-1),cos(yaw),sin(yaw))


def launch(outlet, t):
    """Initial speed from hydraulic head, transverse offset is a slight rake."""
    w = tau/PERIOD
    phi = outlet.phase
    sweep = .5+.5*cos(w*2*t-phi*1.77)
    beat = .5+.5*sin(w*7*t+phi*2.)
    halo = .5+.5*sin(w*3*t+phi*.106)
    head = ((.42+1.43*sweep+.36*beat),
            (1.52+2.417*sweep+1.86*halo),
            (2.98+2.12*sweep+3.94*halo))[outlet.tier]
    vz = sqrt(2*G*head)
    fan = (.73*sin(w*2*t+phi*.3)+.59*cos(w*3*t-phi*3.))*(1.41-outlet.tier*.26)
    return (fan*outlet.ux-.24*outlet.uy,fan*outlet.uy+.24*outlet.ux,vz)


def colour(o,t):
    """Linear RGB LED mix under each stream. Not a reconstruction of the score."""
    v = .5+.5*sin(o.phase*1.54+tau/PERIOD*t)
    high = (.458,.048,.941)
    low = (.094,.164,.794)
    return tuple(a*(1-v)+b*v for a,b in zip(low,high))


def drop(o,t,age,k=0,ambient=.154):
    """Path at absolute frame time, sampled at the earlier emission time.

    A small downwind component grows along the path. p(0) is exactly the
    spout location. An emitter addresses a different packet on each step.
    """
    ti = t-age
    dx,dy,dz = launch(o,ti)
    a = o.index*1.615+k*2.399963
    r = .021 if not k else .127+.159*(k%8)/8
    dx += r*sin(a+tau*ti*17/PERIOD)
    dy += r*cos(a-tau*ti*32/PERIOD)
    dz *= 1+r*.063*cos(a+tau*ti*65/PERIOD)
    x,y,z = o.location
    return (x+age*(dx+ambient*age), y+age*(dy+.037*age),
            z+age*(dz-.5*G*age))


def maxage(o,t,k=0):
    # Solve for the first outgoing crossing of the mean water surface.
    # No fast pressure envelopes in launch so this root is unique.
    lo,hi = .083,3.31
    for _ in range(19):
        s = .5*(lo+hi)
        if drop(o,t,s,k)[2]>LEVEL-.016:
            lo = s
        else:
            hi = s
    return .5*(lo+hi)

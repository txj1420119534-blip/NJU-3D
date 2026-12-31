"""Curved stone steps below the Bamboo Hill trail, local metres.

23 nosings read in 3-11 left. The 7 above them and 4 below are estimates.
The line faces downhill. Each station marks the outer face of a riser.
Only the middle section is constrained by distinct image edges.
"""
from math import cos,sin,radians

KEY="woodSteps"
VISIBLE=23
UPPER,LOWER=7,4
BASE=4.665
# x, y of the first visible nose, two pitches, three headings (degrees),
# rise, clear width, effective dark depth (includes shadow) in that image.
SOLUTION=(-515.389,125.258,.9385,1.0365,30.835,19.706,-2.068,.1667,1.5745,.1802)
RISE,WIDTH=SOLUTION[7:9]
TOP=BASE+(UPPER+VISIBLE+LOWER)*RISE
LAMP=(-524.72,121.34)


def heading(v,t):
    a,b,d=v[4:7]
    q=max(0.,min(1.,t/(VISIBLE-1)))
    return radians(a*(1.-q)**2+(4.*b-a-d)*q*(1.-q)+d*q*q)


def flight(v=SOLUTION,lower=LOWER,upper=UPPER):
    """List of (x, y, upper surface, CCW heading) from top to bottom."""
    x,y,j,k=v[:4]
    a=heading(v,0.)
    x-=upper*j*cos(a)
    y-=upper*j*sin(a)
    out=[]
    for i in range(-upper,VISIBLE+lower):
        top=BASE+(VISIBLE+lower-i)*v[7]
        out.append((x,y,top,heading(v,i)))
        a=heading(v,i+.5)
        gap=j+(k-j)*max(0.,min(1.,(i+.5)/(VISIBLE-1)))
        x+=gap*cos(a)
        y+=gap*sin(a)
    return out

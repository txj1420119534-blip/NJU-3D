"""Exterior science hall levels. See crown for origins of each section."""
from crown import EXITS,terrace


def landing(x,y):
    z=terrace(x,y)
    if z is not None:return z
    for i,j,u,v,w,l,n,d,z,top in EXITS:
        a,b=x-u,y-v
        t=a*i+b*j
        if abs(a*j-b*i)<w*.5 and 0<=t<=l+(n+.5)*d:
            return z+(top-z)*min(1.,max(0.,(l+(n+.5)*d-t)/(n*d)))
    return None

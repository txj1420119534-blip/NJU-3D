"""Paving around the open well behind the twin return flights.

Depth and use are estimates. Conditions in the inner courtyard have not
been confirmed on site. Local coordinates from twin.py, same X and Y.
"""
from math import cos,sin,pi

X,Y=-.002329,26.496997
RADIUS,CORE=3.237357,2.45453
TOP=.014
# local X, local Y, radius of bed, height, total fork spread in X
STEMS=[(-3.710494,24.151001,.578,5.86,2.84),(3.548207,23.981658,.548,6.183,2.727),
       (2.234,30.954,.681,6.102,3.684),(-.806,31.453,.563,5.041,2.77)]
LANE,START=2.329,9.692
# Rear wall from courtwall_fit. This plane is in front of the old
# service tower. Do not shift the observed service doors with it.
PLANE,ORIGIN,PITCH,OPENING=33.087131,-.141694,3.415735,3.079845
UPPER,LOWER=(12.538082,1.568501),(8.834159,1.704547)
CROWN=14.190177
FAR=PLANE-.123


def chain():
    # Approach between a column on the bridge and the middle flight.
    # Continue round the back of the planted area and use the opposite aisle.
    lead=[(LANE,START),(LANE,13.856),(LANE,17.13),(LANE,19.771),
          (2.282,21.732),(2.058,22.906),(1.908,23.455),(1.961,23.99)]
    d=2.882
    circle=[(X+d*cos(q*pi/180.),Y+d*sin(q*pi/180.)) for q in range(-45,226,9)]
    return lead+circle+[(-u,v) for u,v in lead[::-1]]


def grade(u,v,deck):
    if not (START-.635<=v<=FAR and -5.246<=u<=5.016):return None
    if v<20.915 and abs(u)>3.075:return None
    if 14.24<=v<=18.288 and abs(u)<1.673:return None
    if CORE<((u-X)**2+(v-Y)**2)**.5<RADIUS:return deck+TOP
    return deck


def guide():
    return dict(x=X,y=Y,outer=RADIUS,inner=CORE,lift=TOP,far=FAR,enter=START,
                lane=LANE,stems=STEMS,
                note="Circular planting and two openings. Access not verified.")

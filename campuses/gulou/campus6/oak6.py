"""Second fitting of the archive entrance, VR34 and archive photo 15.

All surfaces have thickness. Left and right refer to the view from outside.
The aligned timber and glass faces in the two open door leaves, the stone
return and the floor joint are capped with separate objects. Keep the 06
door positions and the 05 building library unchanged.
"""
import numpy as np
from math import pi
from summerforms6 import Mesh

OAK='522e23/33'
LIP='754631/33'
GRAIN='3b231c/33'
METAL='977243/31'
DULL='745d40/31'
PANE='48504a/32'


def rim(w,h,b=.004):
    x,z=w*.5,h*.5
    b=min(b,x*.88,z*.88)
    return np.array([(x,z-b),(x-b,z),(-x+b,z),(-x,z-b),(-x,-z+b),(-x+b,-z),(x-b,-z),(x,-z+b)])[::-1]


def block(g,x,y,z,w,th,h,mat,b=.0027):
    depth=min(b,th*.386)
    bevel=min(b*1.18,w*.21,h*.21)
    def edge(v,d):
        return np.insert(rim(w-d*2,h-d*2,b*1.56),1,v,axis=1)+[x,0,z]
    g.loop(np.stack([edge(y-th,0.),edge(y-depth,0.),edge(y,bevel)]),mat)


def beading(g,points,r,mat):
    g.tube(points,[r]*len(points),mat,n=9)


def curved(g,control,r,mat):
    # Cubic Bezier spline through the panel's central bud and leaf scrolls.
    path=np.asarray(control)
    if (len(path)-1)%3:raise ValueError('Cubic moulding')
    sample=[]
    for i in range(0,len(path)-1,3):
        a,b,c,d=path[i:i+4]
        for u in np.arange(9)/9:
            sample.append(a*(1-u)**3+3*b*(1-u)**2*u+3*c*u*u*(1-u)+d*u**3)
    sample.append(path[-1])
    beading(g,sample,r,mat)


def tablet(g,z,w,h,y):
    # The upper small lozenge and the lower inset have separate shoulders.
    block(g,0.,y,z,w,.026,h,OAK,.0061)
    ring=rim(w-.042,h-.038,.031)
    ring=np.vstack([ring,ring[0]])
    beading(g,np.insert(ring,1,y+.001,axis=1)+[0,0,z],.0093,LIP)
    if h<.18:return
    def pos(x,a,t):return [x,y+.008+a,z+t]
    for s in (1.,-1.):
        def curve(data,a=.0,r=.0106,colour=LIP):
            curved(g,[pos(x*s,a,t) for x,t in data],r,colour)
        curve([(.0,.014),(.078,.025),(.024,.069),(.088,.079),
               (.176,.089),(.24,-.054),(.117,-.047),
               (.089,-.045),(.105,-.006),(.134,-.011)],.0001)
        curve([(0.,.017),(.049,.027),(.053,-.069),(.079,-.076),
               (.174,-.104),(.038,-.132),(.0,-.124)],.0008)
        curve([(.0,.169),(.062,.107),(.165,.126),(.224,.15),
               (.277,.175),(.228,.092),(.283,.092)],-.0016,.008)
        curve([(.0,-.133),(.026,-.12),(.029,-.181),(.061,-.157)],.0014,.0066)
    g.ball(pos(.0,.013,.134),[.023,.014,.027],LIP,n=12,k=6)
    g.ball(pos(.0,.009,-.002),[.034,.009,.033],OAK,n=12,k=6)


def lattice(g,w,h,y,z):
    # Cut every diagonal at the glazed opening. Two depths give interlocking
    # highlight lines without sharing a coplanar end with the glass.
    block(g,0.,y,z,w,.006,h,PANE,.002)
    for s in (-1,1):
        for j in range(-7,8):
            start=max(-w*.5,(-h*.5-j*.205)/.705)
            end=min(w*.5,(h*.5-j*.205)/.705)
            if end-start<.035:continue
            a,b=[np.array([s*x,y+.009+.003*s,z+.705*x+j*.205]) for x in (start,end)]
            beading(g,[a,b],.012,OAK)
            beading(g,[a+[0,.01,.004],b+[0,.01,.004]],.0038,LIP)
    for s in (-1,1):
        block(g,s*w*.5,y+.031,z,.041,.038,h+.054,OAK,.0056)
        block(g,0,y+.031,z+s*h*.5,w+.027,.036,.047,OAK,.0051)
        beading(g,[[s*w*.5,y+.031,z-h*.5],[s*w*.5,y+.031,z+h*.5]],.0056,LIP)


def open_leaf(book,k):
    # Local positive Y faces the opening. Hinge at the back, handle forward.
    label='Museum | '+('Left' if k>0 else 'Right')
    g=Mesh(book,label+' outer leaf')
    # In local coordinates, plane y=0 is the 1.015 m hinge centre line.
    block(g,0,.055,1.086,.882,.011,1.052,GRAIN)
    for s in (-1,1):
        block(g,s*.393,.066,1.84,.094,.03,2.526,OAK,.0043)
    block(g,0,.067,3.086,.801,.032,.074,OAK,.0038)
    block(g,0,.063,.606,.826,.019,.074,OAK,.004)
    tablet(g,1.087,.671,.713,.075)
    tablet(g,1.507,.671,.111,.076)
    lattice(g,.697,1.402,.033,2.326)
    # The front stop hides the old zero-gap seam of glass and rail.
    # Its 88 mm coverage is larger than the 44 mm glazing cut.
    front=k
    stop=Mesh(book,label+' end stop')
    x=k*1.015
    block(stop,x,11.79,1.838,.094,.021,2.545,OAK,.0034)
    for s in (-1,1):
        block(stop,x+s*.035,11.7937,1.845,.0093,.008,2.491,LIP,.0021)
    for z in (.712,1.557,2.796):
        stop.ball([x,11.795,z],[.007,.0024,.007],DULL,n=10,k=5)
    stop.finish()
    # Cover the early rectangular hand plate with a round-ended escutcheon
    # and provide an actual arch with finger clearance on the inner face.
    x=front*.286
    for s in (-1.,1.):
        block(g,x,s*.092+.0075,1.632,.076,.017,.375,DULL,.006)
        for z in (1.48,1.785):
            g.ball([x,s*.101,z],[.024,.012,.023],METAL,n=12,k=6)
        curved(g,[[x,s*y,z] for y,z in
            ((.092,1.513),(.182,1.513),(.178,1.56),(.178,1.628),
             (.178,1.69),(.182,1.74),(.092,1.74))],.013,METAL)
    g.finish(rot=np.array([[0,-k,0],[k,0,0],[0,0,1]]),shift=(k*1.015,11.335,0.))


def inner(book):
    g=Mesh(book,'Museum | Inner door and lock')
    block(g,0,10.949,1.84,.932,.024,2.508,GRAIN)
    block(g,0,10.997,.924,.781,.067,.562,OAK,.006)
    tablet(g,.934,.724,.507,11.009)
    tablet(g,1.271,.734,.113,10.979)
    lattice(g,.734,1.603,10.969,2.169)
    for s in (-1,1):
        block(g,s*.415,10.982,1.827,.092,.056,2.546,OAK,.005)
    block(g,-.42,10.994,1.305,.057,.019,.27,DULL)
    for z in (1.215,1.394):
        g.ball([-.42,10.997,z],[.018,.012,.021],METAL,n=12,k=6)
    curved(g,[[-.42,y,z] for y,z in ((10.993,1.23),(11.063,1.23),(11.063,1.384),(10.993,1.384))],
           .011,METAL)
    g.finish(shift=(.477,0.,0.))


def sill(book):
    g=Mesh(book,'Museum | Threshold and drip edge')
    for k in (-1,1):
        block(g,k*1.892,11.402,1.558,1.657,.019,.074,'d3c6ad/21',.004)
        block(g,k*1.892,11.405,1.537,1.646,.009,.013,'b4a895/21',.0013)
    # A worn threshold is 9 mm proud of the early coplanar lime and granite.
    block(g,0.,11.165,.542,1.976,.935,.014,'978c7d/21',.0035)
    for j in range(2):
        block(g,0.,11.113-.019*j,.549,1.916,.008,.0018,'625c56/9',.0006)
    g.finish()


def door(book):
    for side in (1,-1):open_leaf(book,side)
    inner(book)
    sill(book)

"""South checkpoint. Coordinates measured in the SOUTH frame, see registration/apron.py.

The two sets of red bars in the winter material are closed. Building-mounted
systems behind the screen are not observable and are deliberately left out.
"""
from math import atan2, cos, pi, sin, tau, ceil

import numpy as np

from mesh import Mesh, xy, vector
from ground import SOUTH, PAVED


def bump(m, x0, x1, y, z=.0):
    count = round(abs(x1-x0)/.214)
    step = (x1-x0)/count
    for j in range(count):
        x = x0+step*(j+.5)
        m.box('rubber' if j%2==0 else 'caution', x,y,z-.004,abs(step)-.002,.345,.054,
              taper=(.986,.35))
        if j%2:
            for s in [-1,1]:
                m.box('ivory',x+s*.075,y,z+.05,.022,.062,.003)


def posts(m, x, y, side):
    """Transparent swing paddle frames with a continuous reader rail."""
    for i,u in enumerate(x):
        u *= side
        m.box('steel',u,y,-.082,.206,2.184,.163)
        m.box('alum',u,y,.079,.174,2.151,.79)
        m.box('steel',u,y,.861,.248,2.2,.077)
        m.box('ivory',u,y,.937,.259,2.205,.035)
        for j in (-.764,.764):
            m.box('dark',u,y+j,.972,.197,.458,.019)
            m.box('signal',u,y+1.294*j,.991,.129,.031,.006)
            m.box('steel',u,y+j,.991,.049,.049,.284)
            m.box('rubber',u,y+j,1.163,.172,.093,.263,lean=(0.,-.262*j*.252))
            m.box('glass',u,y+j+np.sign(j)*.047,1.178,.137,.012,.24,lean=(0.,-.262*j*.224))
        m.box('dark',u,y-1.081,.723,.119,.022,.091)
        m.box('signal',u,y-1.095,.755,.065,.009,.023)
        m.box('lip',u,y,.336,.196,.062,.48)
        for k in (-1,1):
            if 0<=i+k<len(x):
                half = abs(u-x[i+k]*side)*.5-.127
                m.box('crystal',u+k*side*(half*.5+.107),y,.189,half,.036,.632)
                m.box('alum',u+k*side*(half*.5+.107),y,.818,half,.042,.019)


def median(m,x,y,a,b,elevation):
    """Bolt-down fence panels. One post at each end and at each splice."""
    num = ceil(abs(b-y)/2.81)
    for j in range(num+1):
        t = j/num
        u,v = x*(1-t)+a*t,y*(1-t)+b*t
        z = elevation(u,v)
        m.box('steel',u,v,z-.02,.362,.121,.084)
        m.box('post',u,v,z+.051,.077,.074,.922)
        m.box('ivory',u,v,z+.967,.083,.082,.036)
        m.box('ruby',u,v,z+.862,.079,.076,.028)
        if not j:
            prior = np.array((u,v,z))
            continue
        end = np.array((u,v,z))
        for h in (.179,.873):
            m.bar('post',prior+[0,0,h],end+[0,0,h],.046,.052)
        pieces = round(np.linalg.norm(end-prior)/.143)
        for d in range(1,pieces):
            c = prior+d/pieces*(end-prior)
            m.bar('post',c+[0,0,.189],c+[0,0,.87],.024)
        prior = end


def boom(m, x, y, r):
    """Twin lifting arms, the measured W pivot marks are 0.541 m apart."""
    m.box('rubber',x,y,-.09,.327,.411,1.193)
    m.box('ivory',x,y,.025,.234,.431,1.051)
    m.box('dark',x,y-r*.224,.436,.206,.016,.625)
    m.box('signal',x,y-r*.236,.881,.163,.024,.096)
    m.box('ivory',x,y,1.088,.341,.458,.081,taper=(.96,.89))
    c = x+(.147 if abs(x)<20 else -.147)*np.sign(x)
    m.tube('dark',(c,y+.216,.905),(c,y+.331,.905),.12,n=12)
    sign = 1. if x<-21.87 or 0<x<21.87 else -1.
    length = abs(x+sign*.041-np.sign(x)*21.883)
    c = x+sign*.063
    t = y+.293
    m.box('rubber',c+sign*.207,t,.859,.495,.074,.094)
    m.box('paint',c+sign*length*.5,t,.866,length,.064,.077)
    for j in range(7):
        u = 25.421-.541*j if abs(x)>21 else 18.32+.541*j
        if abs(u-21.883)<.143:
            continue
        m.box('ruby',np.sign(x)*u,t,.864,.222,.068,.081)
    if x>0:
        # Small disc printed on the screen side in the east lane.
        d = x+.551*sign
        m.tube('ruby',(d,t-.039,.91),(d,t-.055,.91),.142,n=24)
        m.tube('white',(d,t-.055,.91),(d,t-.058,.91),.104,n=24)
        m.bar('ruby',(d-.076,t-.061,.987),(d+.076,t-.061,.833),.029,.007)


def lenspost(m,x,y,h,s):
    m.tube('alum',(x,y,0.),(x,y,h),.052,.039,10)
    m.box('dark',x,y,h-.423,.188,.27,.351)
    m.box('ruby',x,y-s*.14,h-.211,.139,.024,.082)
    m.box('signal',x,y-s*.14,h-.334,.139,.024,.081)
    m.box('ivory',x,y,h,.23,.415,.151,lean=(.0,.08*s))
    m.tube('dark',(x,y-.175*s,h+.086),(x,y-.251*s,h+.086),.074,n=12)
    m.tube('glass',(x,y-.25*s,h+.086),(x,y-.254*s,h+.086),.062,n=12)


def lantern(m,x,y,z):
    """Two low-profile white street lights and a finial behind them."""
    m.tube('post',(x,y,z-.4),(x,y,10.812),.129,.049,14)
    m.tube('alum',(x,y,z-.16),(x,y,z+.316),.205,.178,12)
    m.tube('ivory',(x,y,10.77),(x,y,10.994),.072,.061)
    for side in (-1,1):
        p = (x,y,9.523)
        for h in np.linspace(.185,1.,6):
            q = (x+side*.497*h,y,9.523+.34*(1-(1-h)**3))
            m.tube('post',p,q,.036,n=10)
            p = q
        m.sphere('post',(x+side*.561,y,9.859),(.291,.142,.067),12,5)
        m.sphere('bulb',(x+side*.573,y,9.82),(.248,.119,.031),12,5)


def route_sign(m,x,y,z):
    m.tube('post',(x,y,z-.48),(x,y,z+4.48),.058,.034,10)
    for j in range(4):
        a = z+2.08+j*.673
        m.tube('ruby',(x,y-.052,a),(x,y-.101,a),.321,n=32)
        m.tube('navy' if j==2 else 'white',(x,y-.101,a),(x,y-.114,a),.265,n=32)
        if not j:
            # Hand-formed 20 km/h symbol, not artwork from a type library.
            for u in [x+.093,x-.093]:
                if u>x:
                    arc = [(u+.066*cos(t),y-.132,a+.142*sin(t)) for t in np.linspace(0,tau,28)]
                else:
                    arc = [(u+.072*cos(t),y-.132,a+.062+.074*sin(t))
                           for t in np.linspace(pi,0,16)]+[(u+.047,y-.132,a),
                                                            (u-.077,y-.132,a-.131),(u+.082,y-.132,a-.131)]
                for v,w in zip(arc,arc[1:]):
                    m.tube('rubber',v,w,.019,n=5)
        else:
            if j!=2:
                m.box('rubber',x,y-.123,a-.039,.297,.009,.099)
                m.box('rubber',x,y-.124,a+.049,.19,.009,.061)
                for k in (-1,1):
                    m.tube('rubber',(x+k*.082,y-.118,a-.069),(x+k*.082,y-.129,a-.069),.036,n=12)
            m.bar('ruby',(x-.195,y-.155,a+.213),(x+.195,y-.155,a-.213),.047,.034)


def checkpoint(site,dst):
    z = site.level['gate_south']
    level = lambda u,v: site.point(*xy(SOUTH,u,v))+PAVED-z
    m = Mesh(SOUTH,z)
    for side in [-1,1]:
        e = side>0
        x0,x1 = (18.23,25.59) if e else (-25.667,-18.207)
        v = (4.40 if e else 2.482)-.293
        # The rear edge of the raised splitter is the post base.
        m.box('caution',25.54*side,2.98,-.059,.578,3.227,.242)
        for j in range(7):
            m.box('rubber',25.54*side,1.546+j*.474,-.06,.59,.206,.251)
        for u in [x0,x1]:
            boom(m,u,v,side)
            lenspost(m,u+np.sign(u)*(.038 if abs(u)>20 else -.048),v-1.083*side,1.364,side)
        posts(m,[26.089,27.59,29.154,30.31],2.473+.073*side,side)
        bump(m,26.17*side,30.056*side,-.63,.055)
        for y in ([10.024] if e else [-4.411,5.23,8.55]):
            for x in [19.953,23.788]:
                bump(m,side*(x-1.636),side*(x+1.636),y)
        # Separate photo-derived crossing and approach lights from the
        # generic street inventory, to avoid double-posting at the junction.
        u,y = (36.931,20.31) if e else (-36.84,20.24)
        lantern(m,u,y,level(u,y))
        u,y = (27.982,28.17) if e else (-28.29,28.96)
        route_sign(m,u,y,level(u,y))
        for x in [19.83,23.751]:
            x *= side
            j = v-1.93*side
            for d in [-1.,1.]:
                m.box('border',x+d*1.065,j,.002,.024,1.14,.003)
                m.box('border',x,j+d*.58,.002,2.15,.024,.003)
        # Concrete barrel and pierced foot of the lantern at the corner.
        u,y = side*37.3,18.947
        a = level(u,y)
        m.tube('pine',(u,y,a-.03),(u,y,a+1.219),.213,.222,14)
        m.tube('pine',(u,y,a+1.185),(u,y,a+1.347),.271,.205,16)
        m.box('rubber',u,y-.215,a+.92,.207,.012,.108)

    for row in [(-32.4,5.68,-31.84,16.47),(-26.054,4.44,-25.884,13.49),
                (-21.86,4.36,-21.897,13.52),(18.228,-.349,18.176,-8.54),
                (21.71,.85,21.722,-8.74),(25.611,.83,25.98,-8.13),
                (25.956,4.,26.45,15.29)]:
        median(m,*row,level)
    m.save(dst,'SouthPedestrian','South',note='2026-12 NJU views 001,003 · measured pitch, inferred finish')

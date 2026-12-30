"""Two public tram stops. Upper works are replaceable estimated designs.

Keep the site marker and old scatter reservation separate from the
georeferenced platform package. Type is Noto Serif CJK SC Bold, OFL 1.1.
"""
import numpy as np
from math import pi
from geometry import GRID,rotate,rect,mapxy
from signs import relief
from tram_frame import (ANGLE,ORIGIN,NAMES,ENTRY,PLATFORM,WALK,END,RAMP,
                        mid,rim,level,local)


def pave(m,i):
    v=ENTRY[i]
    upper=RAMP[i]
    last=END[i]
    # Follow both edge lines. Pin the foot and head of the ramp.
    ticks=[*np.linspace(v,upper,10),*np.linspace(upper,last,48)[1:]]
    for j,(a,b) in enumerate(zip(ticks,ticks[1:])):
        x=np.array([a,b])
        H=level(i,x)
        Y=mid(i,x)
        for k in (-1,1):
            E=rim(i,k,x)
            def strip(mat,u,w,h,thick):
                p,q=u if isinstance(u,np.ndarray) else E-u*k
                c,d=w if isinstance(w,np.ndarray) else E-w*k
                z,h0=H+h
                m.inclined(mat,[(a,p),(b,q),(b,d),(a,c)],[z,h0,h0,z],thick)
            strip('step',.155,Y,.0,.521)
            strip('base',.0,.155,.003,.518)
            strip('ochre',.246,.473,.005,.017)
            strip('slate',.177,.208,.004,.013)
            if a>upper+.003:
                m.beam('dust',(a,Y[0],PLATFORM-.001),(a,E[0]-.529*k,PLATFORM-.001),.012,.005)
        if b<upper+.021:
            for k in (-1,1):
                if j%2==0 or abs(b-upper)<.015:
                    y=rim(i,k,b)-k*.091
                    m.cylinder('steel',b,y,H[1]-.036,H[1]+.918,.034,8)
                y=rim(i,k,x)-k*.091
                for h,r in [(.91,.036),(.664,.029),(.148,.023)]:
                    m.tube('alum',(a,y[0],H[0]+h),(b,y[1],H[1]+h),r,n=7)
    for k in (-1,1):
        x=ENTRY[i]
        m.cylinder('iron',x,rim(i,k,x)-k*.091,WALK-.052,WALK+.917,.044,8)
    x=last-.121
    m.rail((x,rim(i,-1,x)+.058,PLATFORM),(x,rim(i,1,x)-.058,PLATFORM),h=1.237,step=1.327)
    return ticks


def panel(p,i,x,y,z,k,factor=1.):
    """Raise the five station characters and a line number on each face."""
    start=len(p.xyz)//3
    scale=.933*factor
    w=3.588*scale
    paint='lab_red' if i==49 else 'bluecoat'
    p.box('iron',0.,0.,0.,w+.044,.107,.748*scale)
    p.box('cloud',.331*scale,-.066,0.,w-.712*scale,.052,.671*scale)
    p.box(paint,-1.439*scale,-.066,0.,.649*scale,.054,.671*scale)
    relief(p,'white','line'+str(i),-1.439*scale,-.108,.013,.019,scale,scale,
           south=True,source='transit-signs.json')
    relief(p,'charcoal',str(i),.332*scale,-.108,.013,.019,scale,scale,
           south=True,source='transit-signs.json')
    v=np.frombuffer(p.xyz,dtype='<f4').reshape(-1,3)[start:]
    v[:,:2]*=-k
    v+=[x,y,z]


def canopy(m,i):
    large=i==50
    hw=2.588 if large else 1.245
    span=4.426 if large else 4.217
    axis=0.04 if large else -.084
    top=4.263 if large else 3.962
    bays=7 if large else 6
    first=1.4 if i==49 else .161
    deck=PLATFORM
    posts=np.linspace(-span*bays*.5,span*bays*.5,bays+1)+first
    for x in posts:
        m.box('base',x,axis,deck+.117,.398,.338,.248)
        m.box('iron',x,axis,deck+.244,.338,.285,.061)
        m.box('gunmetal',x,axis,(top+deck)*.5,.227,.236,top-deck-.274)
        for k in (-1,1):
            m.box('alum',x,axis+.106*k,(top+deck)*.5,.284,.046,top-deck-.271)
            m.beam('steel',(x,axis,top-1.04),(x,axis+k*hw*.79,top-.171),.149,.166)
            m.beam('steel',(x,axis,top-.413),(x,axis+hw*k,top-.177),.145,.206)
    for k in (-1,1):
        y0=axis+k*.028
        y1=axis+k*hw
        lo=posts[0]-1.243
        hi=posts[-1]+1.243
        m.box('iron',first,axis+k*.084,top-.225,hi-lo,.193,.212)
        m.box('lab_red' if not large else 'bluecoat',first,y1,top-.072,hi-lo,.173,.284)
        m.box('alum',first,y1+k*.071,top+.071,hi-lo+.146,.089,.084)
        m.box('opal',first,y1-k*.381,top-.248,hi-lo-.62,.066,.06)
        for a,b in zip([lo,*posts],[*posts,hi]):
            m.inclined('jade' if a>lo and large else 'alum',
                       [(a,y0),(b,y0),(b,y1),(a,y1)],
                       [top-.237,top-.237,top,top],.098)
            for x in np.linspace(a,b,5,endpoint=False):
                m.beam('steel',(x,y0,top-.224),(x,y1,top+.008),.076,.067)
        for j in (1,bays-2):
            x=posts[j]+span*.5
            for t in (-1,1):
                m.cylinder('steel',x+1.17*t,y1-k*.08,top-.612,top-.039,.031,7)
            panel(m,i,x,y1-.083*k,top-.686,k,.87 if not large else .995)
    # Glass screens hang between columns above the boarding zone.
    for j in range(1,bays-1,2):
        x=(posts[j]+posts[j+1])*.5
        L=span-.272
        m.box('clear',x,axis,1.625,L,.07,2.124)
        for z in (.612,1.352,2.713):
            m.box('steel' if z!=1.352 else 'opal',x,axis,z,L+.103,.084,.054)
        m.box('iron',x+.441,axis,1.76,.058,.116,2.19)
        if j==1 or i==49:
            for k in (-1,1):panel(m,i,x-.241,axis+k*.113,1.913,k,.681)
        elif large:
            for a in range(4):
                m.box('teak',x,axis+.232+a*.114,deck+.471,2.624,.091,.076)
            for a in (-1,1):m.box('charcoal',x+.814*a,axis+.412,deck+.218,.071,.416,.464)
    return posts


def station(s,park,i,u,v,angle):
    entry=s.part('10_places','tram_'+str(i),NAMES[i]+' | 站台及端坡',
                 base=(*ORIGIN[i],0.),theta=ANGLE[i],tags=(i,))
    roof=s.part('10_places','tram_roof_'+str(i),NAMES[i]+' | 候车棚和标识',
                base=(*ORIGIN[i],0.),theta=ANGLE[i],tags=(i,))
    ticks=pave(entry,i)
    canopy(roof,i)
    # Maintain the original reserve for seeded planting in the other
    # districts. The actual corridors are checked after that sampling.
    centre=mapxy(u,v)
    ring=[local(i,np.add(centre,rotate(*p,GRID+angle*pi/180.))) for p in rect(0.,0.,47.,9.)]
    s.avoid(entry,ring)
    for j in range(3):
        if i==50:park.local(entry,'bench',-8.34+10.12*j,-.572,PLATFORM,pi,k=.76)
    for j in range(4):
        x=-9.467+j*6.646
        offset=2.027 if i==50 else .462 if j==2 else .872
        park.local(entry,'human',x,(-1)**j*offset,PLATFORM,1.82,conf=j)
    s.meta.setdefault('tram',{})[str(i)]=dict(origin=ORIGIN[i],theta=ANGLE[i],
                samples=[[x,float(rim(i,-1,x)),float(rim(i,1,x)),float(level(i,x))] for x in ticks])

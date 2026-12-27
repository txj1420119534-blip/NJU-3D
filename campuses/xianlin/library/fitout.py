"""Spatial finishes and fittings for paths visible from the public spaces."""
from math import pi
from model import Batch, place
from plan import suites, LEVEL


def partitions(visitors=False):
    for i,z in enumerate(LEVEL[:-1]):
        h=LEVEL[i+1]-z-.39
        g=Batch()
        cells=list(suites(i))
        ends={(round(x+w,4),round(y,4)) for x,y,w,t in cells}
        tops={(round(x,4),round(y+t,4)) for x,y,w,t in cells}
        for j,(x,y,w,t) in enumerate(cells):
            if visitors and i in (1,2,3) and y<25:
                # SW research rooms have their own, cross-corridor layout.
                continue
            side=x< -63
            # One side is a glazed screen with a genuine door opening.
            if side or (round(x,4),round(y,4)) not in tops:
                if side:
                    g.box('white',x+w/2,y,z+h/2,w,.113,h)
            if (round(x,4),round(y,4)) not in ends:
                g.box('white',x,y+t/2,z+h/2,.115,t,h)
            if not side:
                g.box('white',x+w,y+t/2,z+h/2,.115,t,h)
            g.box('white',x+w/2,y+t,z+h/2,w,.113,h)
            def pane(key,a,b,lo,hi,thick):
                if side:
                    g.box(key,x+w,y+(a+b)/2,z+(lo+hi)/2,thick,b-a,hi-lo)
                else:
                    g.box(key,x+(a+b)/2,y,z+(lo+hi)/2,b-a,thick,hi-lo)
            limit=t if side else w
            pane('oak',0,limit,2.54,h,.158)
            pane('white',1.75,limit,0,.784,.149)
            pane('clear',1.75,limit,.784,2.54,.022)
            pane('oak',0,.523,0,2.55,.16)
            pane('silver',.508,.587,0,2.56,.21)
            pane('silver',1.681,1.79,0,2.56,.21)
            pane('silver',1.745,limit,.756,.803,.175)
            for k in range(3,int(limit)):
                pane('silver',k-.026,k+.026,.787,2.54,.116)
            # Flush wood-leaf stored open just inside the reveal.
            if side:
                g.box('oak',x+w-.584,y+.62,z+1.244,1.12,.053,2.486)
                g.box('silver',x+w-1.,y+.666,z+1.071,.181,.065,.028)
            else:
                g.box('oak',x+.626,y+.574,z+1.244,.053,1.12,2.486)
                g.box('silver',x+.679,y+1.,z+1.071,.067,.177,.028)
            g.box('white',x+w/2,y+t/2,z+h-.004,w-.14,t-.14,.069)
            for u in (.27,.73):
                g.box('strip',x+w*u,y+t/2,z+h-.058,.158,t*.48,.028)
            if w>13.:
                for r in range(4):
                    for u in range(2):
                        place(f'Du Xia | {i+1}F','study',x+3.1+r*3.53,y+2.43+u*4.15,z)
            else:
                place(f'Du Xia | {i+1}F','computer' if j%2==0 else 'study',x+w*.5,y+t*.5,z)
        g.finish(f'rooms_f{i+1}',f'Du Xia | {i+1}F')


def hall(film=False,visitors=False):
    g=Batch()
    z=4.8
    # Upper-floor strip lighting, bulkhead grilles and mullion fixings.
    for x in (() if film else (-6.1,-.6,4.9,10.4,15.9,21.4,26.9,32.4,37.9)):
        for k in range(-2,3):
            g.box('charcoal',x+k*.193,.209,9.18,.089,.049,.089)
        g.box('silver',x,.204,9.463,.103,.06,.209)
    # Black inlaid flooring and the pair of glazed admissions gates.
    for y in (() if visitors else (-8.64,-6.05,-3.46,-.87)):
        g.box('sill',-4.55,y,z+.004,13.91,.018,.008)
    for x in (-8.38,-7.218,-6.095,-3.405,-2.26,-1.12,.026):
        g.box('screen',x,-3.659,z+.843,.182,.234,.459)
        g.box('led',x,-3.784,z+.906,.144,.024,.086)
        g.box('cover',x,-3.096,z+.474,.25,.035,.699)
        g.box('black',x,-3.534,z+1.004,.146,.237,.017)
        g.box('silver',x,-2.53,z+.422,.248,.044,.844)
        for d in (-.08,.08):
            g.box('silver',x+d,-3.787,z+.509,.017,.017,.715)
    for x in (-7.805,-6.657,-2.84,-1.69,-.54):
        g.box('clear',x,-3.18,z+.69,.87,.035,.494)
        g.box('cover',x,-3.204,z+.79,.84,.012,.026)
    if visitors:
        g.v=[(x,y+3,z) for x,y,z in g.v]
    for x in (() if visitors else (-6.9,-2.6)):
        g.box('charcoal',x,-3.64,8.81,1.97,.32,.08)
        g.box('strip',x,-3.64,8.758,1.68,.168,.028)
    for x in (() if visitors else (-11.,-8.,-5.,-2.,1.,4.)):
        g.box('white',x,-1.97,8.865,2.977,3.931,.086)
        g.box('strip',x,-1.93,8.819,.132,2.386,.026)
    # Cloakroom, book-returns kiosk and freestanding reading room directories.
    for x in ((3.91,) if visitors else (-11.68,-10.21,1.65)):
        g.box('white',x,-4.618,z+.643,1.04,.69,1.283)
        g.box('charcoal',x,-4.614,z+1.477,1.034,.676,.389)
        g.box('led',x,-4.958,z+1.471,.729,.012,.297)
        g.box('sill',x,-5.,z+.91,.87,.172,.204)
        g.box('black',x,-5.09,z+.931,.661,.033,.093)
        g.box('cover',x,-4.969,z+.422,.936,.03,.648)
    for x in (-7.9,-1.54):
        g.box('silver',x,-10.908,z+2.841,.242,.046,.122)
        g.box('light',x,-10.921,z+2.84,.204,.026,.083)
    if film:
        g.finish('hall_trim','Du Xia | Service')
        return
    # Lobby stamp vitrines, stack of folios and low sloped inventory plinths.
    for x in (10.45,38.5):
        for y in ((1.92,3.97,8.79) if x<20 else (1.92,3.97,6.08)):
            for d in (-1,1):
                g.box('silver',x+.484*d,y,z+1.285,.015,1.11,.015)
                g.box('silver',x,y+d*.553,z+1.285,.973,.015,.015)
                g.box('silver',x+.489*d,y,z+.95,.013,1.11,.015)
                g.box('ink',x+d*.182,y+.061,z+.967,.312,.371,.013,-.12)
                g.box('ivory',x+d*.182,y+.061,z+.977,.246,.319,.01,-.12)
                for j in range(5):
                    g.box('dust',x+d*.181,y+.097-j*.024,z+.984,.116,.006,.005,-.12)
            g.box('ivory',x,y-.368,z+.949,.171,.118,.027)
    for i in range(9):
        x=13.49+i*3.058
        g.box('silver',x,13.593,z+.462,.014,.036,.602)
        g.box('flax',x+.205,13.575,z+.769,.139,.031,.052)
        if i==8:
            break
        g.box('paper',x+1.547,13.948,z+1.122,.37,.12,.173)
        g.box('cover',x+1.547,13.88,z+1.134,.306,.017,.088)
        g.box('black',x+1.547,13.94,z+1.021,.42,.22,.049)
    g.finish('hall_trim','Du Xia | Service')


def ledges():
    g=Batch()
    for bay in (-8.1,-4.7,-1.3,2.1,5.5):
        for z in (14.86,15.33):
            g.box('foil',bay,-10.799,z,.136,.126,.245)
    # Uplights and expansion joints across the granite approach.
    for y in (-30.62,-23.88,-18.85):
        for x in (-15.82,-10.,.55,4.67):
            lip=1.583 if y<-30 else 3.167 if y<-23 else 4.434
            g.box('silver',x,y,lip+.002,.228,.128,.012)
            g.box('light',x,y,lip+.011,.187,.086,.011)
    for x in (-16.,-12.812,-9.624,-6.436,-3.248,-.06,3.128,6.316,9.504,12.692):
        g.box('sill',x,-14.,4.751,.019,6.91,.006)
    for i in range(1,5):
        g.box('sill',-1.02,-17.42+i*1.25,4.751,34.45,.019,.006)
    for i in range(12):
        y=-37.25+(i+.5)*19.75/12
        x=32.5-16.28*(1-(1-i/12)**2)
        h=(i+1)*4.75/12
        # Dark cheeks of the stepped seating on the east side of the stair.
        g.box('sill',x-.116,y,h+.268,.235,1.646,.559)
        g.box('charcoal',x-.116,y,h+.554,.307,1.649,.042)
    g.finish('entrance_trim','Du Xia | South stair')

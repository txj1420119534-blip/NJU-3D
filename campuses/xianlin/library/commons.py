"""2F C information commons after the October 2009 library series.

Work in the camera-facing axes u,v. Positive u is north, positive v is west.
No original paintings, screens, book designs or displayed logos are embedded.
"""
from math import pi, sin, cos
from random import Random
from detailing import rounded, tube
from lending import area
from model import Batch, place
from observation import ICX, ICY, ICZ, commons
from surface import finish

ROOM = 'Du Xia | Information commons'
DIVIDER = 1.057
DESK = .755


def furniture():
    g=Batch()
    w=1.544
    rounded(g,'alloy',0,0,.723,w,1.618,.032,.042,6)
    for side in (-1,1):
        x=side*(w*.5-.058)
        g.post('brushed',x,0.,.054,.047,.68,14)
        g.box('silver',x,0.,.096,.044,1.368,.052)
        g.post('silver',x,0.,.748,.037,DIVIDER-.74,16)
        g.post('shade',x,0.,DIVIDER-.029,.041,.019,16)
        g.post('alloy',x,0.,DIVIDER-.014,.041,.02,16)
        for v in (-.573,.573):
            g.post('latex',x,v,.0,.032,.074,12)
            g.box('brushed',x,v*.81,.074,.066,.354,.051)
    g.box('frost',0,0,.911,w-.139,.014,.291)
    for i in range(8):
        g.box('mist',0,0,.788+.032*i,w-.149,.019,.015)
    g.box('foil',0,0,.765,w-.128,.032,.036)
    g.box('silver',0,0,DIVIDER-.014,w-.128,.03,.023)
    for side in (-1,1):
        x=-.142 if side<0 else -.312
        y=-.573 if side<0 else .29
        rounded(g,'charcoal',x,y,.758,.278,.188,.02,.022)
        g.box('charcoal',x,y,.861,.058,.042,.195)
        g.box('charcoal',x,y,1.008,.501,.043,.335)
        g.box('desktop',x,y+.023*side,1.008,.461,.007,.291)
        # Thin desktop and monitor status strips, simple keyboard and mouse.
        g.box('silver',x+.196,y+.024*side,.858,.016,.006,.003)
        g.box('shade',x,y-.036*side,1.008,.284,.036,.147)
        for j in range(8):
            g.box('rubber',x+.117-j*.035,y-.056*side,1.024,.024,.008,.037)
        g.box('led',x,y+.027*side,.876,.457,.003,.012)
        g.box('foil',x,side*.693,.768,.443,.143,.027)
        for j in range(6):
            g.box('shade',x,side*(.636+j*.023),.788,.423,.017,.013)
        rounded(g,'rubber',x-side*.286,side*.565,.758,.053,.095,.029,.024)
        for j in range(6):
            t=j/6
            def p(a):return (x-side*(.286-.038*sin(a*6.2)),side*(.54-.398*a),.758+.006*a)
            tube(g,'latex',p(t),p(t+1/6),.0024,6)
        u=.497*side
        g.box('charcoal',u,y,.342,.169,.41,.479)
        g.box('brushed',u,y,.091,.222,.46,.026)
        for k in (-1,1):
            g.post('rubber',u,y+k*.164,.01,.036,.084,10)
        for k in range(5):
            g.box('shade',u,y+side*.209,.144+k*.024,.137,.013,.009)
        g.box('led',u+.041,y+side*.211,.512,.019,.016,.012)
    g.finish('terminal')

    # Place the foreground divider post with the short upper edge and cap
    # close to the archived frame. The second row remains visible above it.
    for v,positions in [(-12.57, (-6.02,-4.476,-2.932,.214,1.758,3.302,4.846)),
                        (-6.31, (-5.91,-4.366,-2.822,1.66,3.204,4.748,6.292)),
                        (-3.27, (-6.711,-5.167,-3.623,-.755,.789,2.333,3.877,5.421))]:
        for u in positions:
            place(ROOM,'terminal',*commons(u,v,0.),pi/2)
            for direction in (-1,1):
                place(ROOM,'task_chair',*commons(u,v+1.139*direction,0.),
                      (0. if direction<0 else pi)+.161*sin(u*6.71))

    g=Batch()
    for i in range(3):
        x,y=5.383,-12.789
        z=.781+i*.051
        g.box('paper',x,y,z,.161,.235,.042,-.117)
        g.box(('slip','green','card')[i],x,y,z+.023,.168,.237,.007,-.117)
    g.box('slip',x,y,.913,.106,.056,.005,-.117)
    g.finish('desk_papers')
    place(ROOM,'desk_papers',*commons(0,0,0),pi/2)


def interior():
    g=Batch()
    g.box('ic_floor',0.,-8.54,-.006,17.91,17.68,.012)
    g.box('rubber',.0,.088,2.019,17.5,.149,4.038)
    rng=Random(13)
    for i in range(14):
        x=-8.125+1.25*i
        for j in range(13):
            g.box('latte',x,.012,.156+j*.311,1.236,.021,.301)
    for i in range(12):
        x=-6.44+i*1.296
        g.box('brass',x,-.024,2.017,.846,.052,.891)
        g.box('white',x,-.054,2.017,.794,.011,.848)
        # Generic abstract mounts, no photographs in the delivered asset.
        g.box('aqua',x,-.061,2.017,.591,.006,.604)
        g.box(rng.choice(('card','slate','ink','wine','cover')),x,-.066,1.921,.583,.006,.355)
        for j in range(4):
            h=rng.uniform(.071,.33)
            g.box(rng.choice(('slate','slip','card','ink')),x+(j-1.5)*.147,-.069,1.986+h/2,.126,.005,h)
        g.box('slip',x+.492,-.019,1.681,.105,.033,.059)
    for i in range(10):
        x=-7.81+1.739*i
        g.box('ceiling',x,-8.598,8.57-ICZ,1.585,17.342,.135)
        g.box('ink',x-.866,-8.598,8.55-ICZ,.165,17.33,.091)
        for j in range(8):
            y=-.904-j*2.188
            for sign in (-1,1):
                g.box('strip',x-.866+.04*sign,y,8.491-ICZ,.071,1.37,.026)
        if i%3==1:
            for y in (-3.7,-12.74):
                g.box('ivory',x,y,8.481-ICZ,.892,.817,.121)
                g.box('silver',x,y,8.419-ICZ,.463,.527,.029)
                for d in (-1,1):
                    g.box('frame',x+.337*d,y,8.415-ICZ,.058,.534,.026)
    # Wood return along the adjacent corridor. The low seat groups and
    # potted palms are inferred, like the other non-photographed returns.
    for i in range(14):
        x=-8.125+1.25*i
        for j in range(5):
            g.box('latte',x,.172,.377+j*.741,1.232,.023,.728)
    for u in (-4.86,.117,5.123):
        place(ROOM,'bench_round',*commons(u,.881,-.012),-pi/2)
    for u in (-2.352,2.624):
        place(ROOM,'palm',*commons(u,.781,-.012),u).scale=(.686,.686,.739)
    g.finish('wall_panels')
    place(ROOM,'wall_panels',*commons(0.,0.,0.),pi/2)
    for v in (-5.2,-13.14):
        area('ic',commons(0.,v,3.592),344.,(5.2,15.4),(.899,.954,1.))
    area('ic_wall',commons(.2,-1.37,3.467),242.,(.76,16.3),(.947,.915,.836),(-.57,0.,-.87))


def build():
    finish('ic_floor','b7bbb8',.218,.12,.092,16.)
    finish('alloy','abb4b8',.342,.31,.109,42.)
    finish('mist','b5c2c7',.391,.122,0,1,.16)
    finish('desktop','325bc3',.335,.118,0,1.,0.,.67)
    finish('latte','986f53',.439,.036,.17,4.)
    furniture()
    interior()

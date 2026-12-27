"""2F C reference room. Built-ins stop short of the east-side circulation zone."""
from math import pi, sin, cos
from random import Random
import bpy
from detailing import rounded, tube
from lending import area
from model import Batch, place, MATERIALS
from observation import RX, RY, RZ, DESK_WIDTH, DESK_DEPTH, DESK_TOP, PILLARS
from surface import finish

ROOM = 'Du Xia | Reference'


def palette():
    for name,base,rough,grain in (
            ('cognac','854627',.34,14.),('joinery','643821',.30,13.),
            ('boards','461f16',.219,12.),('boards2','381911',.229,13.),
            ('boards3','502217',.219,18.),('black_hide','25242a',.37,167.),
            ('spines','222d52',.5,44.),('gilt','d6b879',.37,78.),('green','94c738',.45,61.)):
        finish(name,base,rough,.053,.26,grain)
        if name not in ('black_hide','spines','gilt','green'):
            tree=MATERIALS[name].node_tree
            noise=next(n for n in tree.nodes if n.type=='TEX_NOISE')
            stretch=tree.nodes.new('ShaderNodeVectorMath')
            stretch.operation='MULTIPLY'
            stretch.inputs[1].default_value=(.144,1.6,1.74)
            stretch.location=-1260,219
            tree.links.new(noise.inputs[0].links[0].from_socket,stretch.inputs[0])
            tree.links.new(stretch.outputs[0],noise.inputs[0])
            bs=tree.nodes['Principled BSDF']
            bs.inputs['Coat Weight'].default_value=.19
            bs.inputs['Coat Roughness'].default_value=rough*.61


def furniture():
    g=Batch()
    w,d,h=DESK_WIDTH,DESK_DEPTH,DESK_TOP
    for end in (.062,w-.062):
        for y in (.062,d-.062):
            g.box('joinery',end,y,.361,.103,.104,.722)
            g.box('rubber',end,y,.014,.107,.111,.026)
        g.box('joinery',end,d/2,.043,.103,d-.095,.077)
    g.box('cognac',w*.5,d*.5,h-.027,w,d,.054)
    g.box('joinery',w*.5,d*.5,h-.071,w-.03,d-.031,.032)
    g.box('rubber',w*.5,d*.5,h-.055,w-.012,d-.012,.007)
    for side in (-1,1):
        g.box('joinery',w*.5,d*.5+side*(d*.5-.174),.683,w-.13,.051,.138)
    g.finish('oak_table')

    g=Batch()
    for s in (-1,1):
        x=s*.267
        g.box('joinery',x,0.,.362,.048,.512,.053)
        g.box('cognac',x,.037,.602,.045,.438,.048)
        g.box('black_hide',x,.037,.637,.058,.451,.027)
        for sign in (-1,1):
            y=sign*.193
            g.box('cognac',x,y,.3,.044,.049,.6)
            g.box('rubber',x,y,.014,.049,.052,.028)
    rounded(g,'black_hide',0.,0.,.381,.508,.466,.081,.059,5)
    g.box('joinery',0.,.218,.431,.554,.058,.065)
    back=Batch()
    rounded(back,'black_hide',0,0,0,.583,.092,.526,.038,6)
    for i,(x,y,z) in enumerate(back.v):
        back.v[i]=(x,y+.213+z*.16,z+.411)
    back.finish('sloping_back')
    g.finish('reading_chair')

    for style in range(5):
        g=Batch()
        rng=Random(4230+style)
        for j in range(rng.randint(1,3)):
            x,y=.431+j*.57+rng.uniform(-.087,.081),rng.uniform(.35,.83)
            a=rng.uniform(-.22,.22)
            g.box(('ink','card','cognac','cover','wine')[style],x,y,.007,.21,.282,.012,a)
            g.box('slip',x,y,.024,.195,.274,.028,a)
            g.box('white',x,y,.039,.207,.278,.004,a)
        g.finish('stationery'+str(style))
    rng=Random(200910)
    for i in range(8):
        y=RY+i*3.69
        for j in (-2,-1,0,1):
            x=RX+j*3.48
            place(ROOM,'oak_table',x,y,RZ)
            if not (i==j==0):
                if rng.random()<.78:
                    place(ROOM,'stationery'+str(rng.randrange(5)),x,y,RZ+h)
            for k in (.634,1.686):
                for side in (-1,1):
                    # The near two seats set the reserved-point check.
                    a=(0 if side==1 else pi)
                    shift=rng.uniform(.0,.156)
                    angle=rng.uniform(-.095,.095)
                    if i==j==0:
                        shift=angle=0.
                    v=y+d*.5+side*(d*.5+.27+shift)
                    for name in ('sloping_back','reading_chair'):
                        place(ROOM,name,x+k,v,RZ,a+angle)
    still_life()


def still_life():
    g=Batch()
    h=RZ+DESK_TOP
    for j in range(2):
        x,y=RX+.577+j*.37,RY+.925
        for s in (-1,1):
            g.box('paper',x+s*.083,y,h+.019,.161,.214,.038,.0)
            for i in range(10):
                g.box('sill',x+s*.081,y-.072+i*.016,h+.039,.111,.0014,.0008)
    for i in range(3):
        g.box(('ink','card','cover')[i],RX+1.436,RY+.655,h+.029+i*.055,.298,.216,.053,.102)
        g.box('paper',RX+1.437,RY+.656,h+.029+i*.055,.283,.218,.043,.102)
    tube(g,'ink',(RX+.31,RY+.89,h+.006),(RX+.401,RY+.78,h+.006),.006,10)
    # A soft document bag and folded straps. No photographed marks or faces.
    rounded(g,'green',RX+1.438,RY+.653,h+.168,.416,.303,.255,.071,6)
    for u in (-.125,.125):
        x,y=RX+1.438,RY+.653+u
        for i in range(8):
            a,b=pi*i/8,pi*(i+1)/8
            tube(g,'ink',(x+.143*cos(a),y,h+.401+.106*sin(a)),
                 (x+.143*cos(b),y,h+.401+.106*sin(b)),.012,8)
    g.finish('reading_table_objects',ROOM)


def shelves():
    # Major reference sets are a uniform cloth binding. Introduce seams,
    # impressed title bands and a smaller group of mixed-height books.
    for variant in range(4):
        g=Batch()
        rng=Random(843+variant)
        g.box('joinery',0.,.139,1.664,1.,.043,3.307)
        for x in (-.479,.479):
            g.box('cognac',x,0.,1.666,.042,.333,3.33)
        for i in range(10):
            z=.131+.351*i
            g.box('joinery',0.,0.,z,.931,.345,.043)
            if i==9:
                continue
            m=rng.choice(('spines','spines','wine','ink','cover','slate'))
            x=-.446
            while x<.406:
                w=rng.uniform(.039,.074)
                h=.274
                if variant==3 or i==3:
                    h=rng.uniform(.195,.296)
                    m=rng.choice(('paper','wine','ink','cover','slate','red','card'))
                g.box(m,x+w*.5,-.003,z+.022+h*.5,w-.003,.274,h)
                g.box('gilt' if variant!=3 else 'paper',x+.5*w,-.141,z+.113,w-.013,.004,.008)
                if variant!=3:
                    g.box('gilt',x+.5*w,-.141,z+.231,.007,.004,.066)
                x+=w
        g.box('joinery',0.,0.,.059,.961,.281,.118)
        g.finish('reference_set'+str(variant))
    def run(x,y0,y1,along_y):
        n=max(1,round((y1-y0)/1.159))
        for j in range(n):
            centre=y0+(j+.5)*(y1-y0)/n
            pos=(x,centre) if along_y else (centre,x)
            ob=place(ROOM,'reference_set'+str((j+round(y0))%4),*pos,RZ,-pi/2 if along_y else 0.)
            ob.scale.x=(y1-y0)/n-.008

    # Two tall openings in the east wall are seen from the nearest table.
    # Maintain the easterly passage from the C offices to the classic works.
    for a,b in ((-3.05,6.88),(7.59,12.67),(13.55,20.11),(21.33,29.87)):
        run(RX+9.84,RY+a,RY+b,True)
    run(RY+30.285,RX-7.578,RX+9.33,False)


def room():
    g=Batch()
    rng=Random(128)
    # Independent plank geometry and staggered end grain for near reflections.
    for j in range(174):
        x=RX-7.63
        y=RY-3.45+j*.196
        while x<RX+9.89:
            w=min(rng.uniform(1.14,3.13),RX+10.02-x)
            g.box(rng.choice(('boards','boards2','boards','boards3')),x+w/2,y,RZ-.012,w-.002,.194,.024)
            x+=w
    g.box('joinery',RX+1.18,RY+13.51,4.807,17.65,33.98,.013)
    for a,b in ((-3.14,6.88),(7.59,12.67),(13.55,20.11),(21.33,30.36)):
        g.box('joinery',RX+10.24,RY+(a+b)/2,RZ+1.967,.154,b-a,3.945)
    for a,b in ((6.88,7.59),(12.67,13.55)):
        g.box('clear',RX+10.24,RY+(a+b)/2,RZ+1.822,.031,b-a,3.644)
        g.box('foil',RX+10.24,RY+(a+b)/2,RZ+3.79,.11,b-a,.319)
        for h in (1.,2.55):
            g.box('foil',RX+10.24,RY+(a+b)/2,RZ+h,.108,b-a,.061)
    for y in PILLARS:
        x=RX+9.1
        for j in range(6):
            g.box('cognac',x,RY+y,RZ+.328+j*.657,.822,.794,.653)
        g.box('black',x,RY+y,RZ+.049,.841,.81,.095)
    # Ceiling tracks and cassette units. Local strips do not require an
    # external light collection and the optional broad luminaires do.
    for j in range(20):
        y=RY-2.663+j*1.692
        g.box('ceiling',RX+1.185,y,8.815,17.69,1.508,.164)
        g.box('frame',RX+1.185,y-.838,8.811,17.69,.192,.112)
        for k in range(8):
            x=RX-6.35+k*2.113
            for side in (-1,1):
                g.box('strip',x,y-.838+side*.046,8.723,1.117,.076,.035)
            if j%6==1 and k in (1,4):
                g.box('ivory',x,y,8.702,.905,.923,.088)
                g.box('silver',x,y,8.658,.507,.504,.023)
                for side in (-1,1):
                    g.box('sill',x+.361*side,y,8.654,.067,.621,.019)
                    g.box('sill',x,y+.36*side,8.654,.621,.067,.019)
    for y in (1.93,11.73,22.64):
        area('reference',(RX+.713,RY+y,8.603),464.,(15.9,9.37),(.872,.936,1.))
    g.finish('library_reference',ROOM)


def build():
    palette()
    room()
    shelves()
    furniture()

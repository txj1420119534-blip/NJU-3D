"""Five occupied levels, four stairs, lobby and shared fixtures."""
from math import pi, cos, sin
from random import Random
from model import Batch, place
from plan import LEVEL, STAIRS
from skin import rail

FURN = 'Du Xia | Reading'
LOBBY = 'Du Xia | Service'
CORE = 'Du Xia | Circulation'


def table(key,computer=False):
    g=Batch()
    g.box('lightwood',0,0,.763,2.92,1.14,.066)
    for s in (-1,1):
        for x in (-1.34,1.34):
            g.box('oak',x,s*.49,.373,.103,.103,.746)
        for x in (-.94,0,.94):
            for t in (-1,1):
                for dx in (-.191,.191):
                    g.box('walnut',x+dx,s*.918+t*.191,.215,.043,.043,.43)
            g.box('rust' if computer else 'cover',x,s*.918,.456,.475,.46,.072)
            g.box('rust' if computer else 'cover',x,s*1.13,.688,.476,.062,.452)
            if computer:
                g.box('charcoal',x,s*.275,.816,.36,.185,.03)
                g.box('silver',x,s*.275,.939,.046,.045,.24)
                g.box('charcoal',x,s*.275,1.116,.493,.044,.328)
                g.box('screen',x,s*.299,1.116,.456,.003,.285)
                g.box('silver',x,s*.483,.815,.439,.111,.034)
            elif (s>0 and x>0) or x<0:
                g.box('ink',x,s*.345,.803,.174,.246,.014,s*.137)
                g.box('paper',x,s*.345,.821,.162,.235,.024,s*.137)
    g.finish(key)


def stacks(seed):
    g=Batch()
    rng=Random(830+seed)
    for i in range(5):
        y=(i-2)*.952
        g.box('ivory',0,y,1.093,.624,.043,2.186)
        if i in (0,4):
            d=-1 if i==0 else 1
            g.box('aqua',0,y+d*.023,1.914,.567,.006,.316)
            for z,w in ((1.889,.356),(1.846,.278),(1.805,.187)):
                g.box('ink',0,y+d*.029,z,w,.005,.013)
            for x in (-.124,.123):
                g.box('ink',x,y+d*.03,1.983,.011,.005,.09)
                for a in (-1,1):
                    g.line('ink',(x+.005,y+d*.031,1.985),
                           (x+.048,y+d*.031,1.99+.046*a),.008,.012)
    for j in range(7):
        z=.12+j*.339
        g.box('white',0,0,z,.61,3.815,.033)
        if j==6:
            continue
        for i in range(4):
            a=-1.88+i*.952
            u=a
            n=0
            while u+.072<a+.885:
                w=rng.uniform(.036,.097)
                h=rng.uniform(.194,.306)
                m=rng.choice(('ink','paper','white','dust','cover','red','flax','slate','ivory','paper'))
                g.box(m,0,u+w/2,z+.017+h*.5,.562,w-.002,h)
                if n%3==0:
                    g.box('paper',0,u+w/2,z+.083,.57,w-.003,.047)
                if rng.random()<.087:
                    u+=rng.uniform(.016,.063)
                u+=w
                n+=1
    g.box('sill',0,0,.05,.59,3.8,.1)
    g.finish('stack'+str(seed))


def sofa():
    g=Batch()
    g.box('charcoal',0,0,.086,2.64,.93,.171)
    for i in (-1,0,1):
        g.box('rust',i*.914,0,.31,.902,.972,.31)
        g.box('rust',i*.914,.395,.634,.902,.222,.526)
    g.finish('sofa')


def fixtures(layout):
    table('study')
    table('computer',True)
    sofa()
    for i in range(5):
        stacks(i)
    for i,batch in enumerate(layout):
        section=f'Du Xia | {i+1}F'
        g=Batch()
        z,t=LEVEL[i:i+2]
        for k,x,y,a in batch:
            if k=='support':
                g.box('white',x,y,(z+t)/2,.54,.55,t-z)
                g.box('sill',x,y,z+.075,.563,.577,.15)
            elif k=='fixture':
                g.box('charcoal',x,y,t-.391,.207,3.942,.047)
                for j in (-.98,.98):
                    for u in (-.046,.046):
                        g.box('strip',x+u,y+j,t-.419,.068,1.29,.021)
            else:
                place(section,k,x,y,z,a)
        g.finish(f'reading_f{i+1}',section)


def stairs():
    for i,(z,t) in enumerate(zip(LEVEL,LEVEL[1:-1])):
        g=Batch()
        for x,y in STAIRS:
            # The stairwell has two adjacent flights, joined by an intermediate landing.
            half=(t-z)*.5
            run=4.48
            for j in range(14):
                u=(j+.5)*run/14
                r=(j+1)*half/14
                g.box('paving',x+1.18,y+u,z+r-.113,2.08,run/14,.226)
                g.box('paving',x+3.32,y+run-u,z+half+r-.113,2.08,run/14,.226)
                g.box('sill',x+1.18,y+u-.14,z+r+.002,2.078,.035,.004)
                g.box('sill',x+3.32,y+run-u,z+half+r+.002,2.078,.035,.004)
            g.box('paving',x+2.25,y+5.36,z+half-.113,4.5,1.76,.226)
            rail(g,(x+2.17,y,z),(x+2.17,y+run,z+half))
            rail(g,(x+2.32,y+run,z+half),(x+2.32,y,t))
            for k in (0,4.5):
                g.box('white',x+k,y+3.16,(z+t)/2,.205,6.45,t-z)
            g.box('white',x+2.25,y+6.24,(z+t)/2,4.53,.19,t-z)
            # Adjacent elevator lobby and pair of brushed stainless sliding doors.
            for u in (x+5.33,x+6.97):
                g.box('cap',u,y+1.24,(z+t)/2,1.64,2.31,t-z)
                for dx in (-.305,.305):
                    g.box('silver',u+dx,y+.059,z+1.137,.595,.073,2.274)
                g.box('black',u,y+.025,z+2.489,.273,.043,.124)
        g.finish(f'switchback_f{i+1}',CORE)


def plant():
    rng=Random(2008)
    g=Batch()
    g.post('walnut',0,0,0,.221,.52,22,.323)
    g.post('ashlar',0,0,.5,.342,.037,22)
    g.post('dust',0,0,.535,.312,.022,22)
    for k in range(35):
        a=k*2.4
        r=rng.uniform(.19,.83)
        end=rng.uniform(.86,1.79)
        last=(0.,0.,.536)
        for j in range(1,7):
            f=j/6
            tip=r*f*cos(a),r*f*sin(a),.55+(end-.55)*(2.38*f-1.38*f*f)
            g.line(('leaf','leaf2')[k%2],last,tip,.017+.078*sin(pi*f),.014)
            last=tip
    g.finish('palm')


def gallery():
    rng=Random(1012)
    g=Batch()
    plant()
    z=4.8
    for x in (7.,15.5,24.,32.5):
        for y in (2.15,10.81):
            for i in range(6):
                g.post('vein',x,y,z+1.457*i,.527,1.454,36)
            for w,r,h in ((0,.608,.067),(.067,.558,.054),(8.445,.565,.068)):
                g.post('vein',x,y,z+w,r,h,36)
    for x,y in ((7.8,11.84),(33.3,11.94),(2.53,2.3),(41.2,3.4),(-8.6,-7.)):
        place(LOBBY,'palm',x,y,z)
    # Polished black inlays, alternating by bay, deliberately offset from the circulation line.
    for i in range(17):
        for j in range(4):
            x=-6.9+2.86*i+1.41*(j%2)
            y=1.69+3.28*j
            if y>9.5 and x<4.:
                continue
            g.box('black',x,y,z+.002,.178,2.176,.004)
    # The long service counter faces south, east of the public entrance.
    g.box('walnut',26.45,18.26,9.08,29.,.47,8.56)
    for n in range(26):
        u=11.99
        while u<40.7:
            w=min(rng.uniform(1.8,7.8),40.9-u)
            d=rng.uniform(.08,.304)
            g.box(rng.choice(['walnut','walnut','oak']),u+w/2,18.-d/2,z+.194+n*.322,w-.012,d,.311)
            u+=w
    g.box('black',26.4,17.713,z+.185,29.,.148,.37)
    g.box('black',26.4,14.274,z+.43,26.3,1.284,.86)
    g.box('black',26.4,14.27,z+.922,26.44,1.43,.124)
    g.box('silver',26.4,13.621,z+.17,26.26,.027,.082)
    for j in range(8):
        x=15.4+j*3.12
        for l in (-1,1):
            g.box('white',x+l*.16,14.14,z+1.03,.212,.21,.083)
        g.box('charcoal',x,14.41,z+1.156,.047,.071,.359)
        g.box('charcoal',x,14.41,z+1.33,.58,.071,.353)
        g.box('screen',x,14.46,z+1.33,.53,.034,.304)
        g.box('rust',x,15.74,z+.473,.484,.483,.096)
        g.box('rust',x,15.97,z+.71,.464,.081,.402)
        g.post('silver',x,15.74,z,.055,.45,12)
        g.post('charcoal',x,15.74,z,.317,.052)
        g.box('paper',x-.639,14.02,z+1.014,.57,.35,.067,.08)
    # A bridge gallery, glazed balustrades and edge-mounted air outlets.
    for a,b in [((-9.4,.1),(41.88,.1)),((42.,.1),(42.,21.8)),((4.2,21.79),(42.,21.79))]:
        g.line('white',(*a,9.11),(*b,9.11),.205,.758)
        g.line('white',(*a,9.49),(*b,9.49),.135,.46)
        g.line('clear',(*a,9.994),(*b,9.994),.024,.784)
        g.line('silver',(*a,10.396),(*b,10.396),.105,.056)
        for i in range(1,15):
            x,y=[a[t]+(b[t]-a[t])*i/15 for t in (0,1)]
            g.post('silver',x,y,9.7,.022,.692,8)
    # Slim rows of small warm downlights seen in the library photographs.
    for x in [i*2.75-8. for i in range(19)]:
        a,b=(.25,9.56) if x<4 else (.25,20.72)
        g.box('white',x,(a+b)/2,13.373,2.694,b-a,.139)
        g.box('charcoal',x-1.36,(a+b)/2,13.35,.069,b-a,.118)
        for k in range(1 if x<4 else 2):
            for j in range(4):
                for u in (-.216,.216):
                    y=a+.84+2.31*j+k*9.7+u
                    g.post('white',x-1.36,y,13.134,.115,.2,10)
                    g.post('light',x-1.36,y,13.127,.093,.014,10)
    for row in range(3):
        for x in (10.45,38.5):
            y=(1.92,3.97,8.79)[row] if x<20 else (1.92,3.97,6.08)[row]
            g.box('black',x,y,z+.461,.99,1.13,.922)
            g.box('clear',x,y,z+1.106,.971,1.11,.364)
            for u in (-.204,.204):
                g.box('paper',x+u,y,z+.951,.324,.4,.062,-.12)
    for x in (-8.38,-7.218,-6.095,-3.405,-2.26,-1.12,.026):
        g.box('charcoal',x,-3.11,z+.442,.223,1.31,.88)
        g.box('silver',x,-3.11,z+.946,.25,1.42,.13)
        g.box('led',x,-3.614,z+1.024,.166,.22,.025)
    g.finish('reference_hall',LOBBY)


def lecture():
    g=Batch()
    g.box('walnut',-38.,27.96,2.17,25.3,.27,4.36)
    g.box('paper',-38.,27.62,2.51,8.5,.12,2.82)
    g.box('oak',-38.,25.44,.17,22.,3.96,.34)
    for x in (-50.66,-25.34):
        g.box('walnut',x,17.87,2.22,.185,20.4,4.438)
    g.box('white',-38.,7.67,2.24,18.,.218,4.47)
    g.finish('auditorium',CORE)
    seat=Batch()
    seat.box('charcoal',0,0,.19,.446,.46,.38)
    seat.box('red',0,0,.438,.62,.59,.119)
    seat.box('red',0,-.29,.71,.627,.095,.696)
    seat.finish('armchair')
    for i in range(10):
        for j in range(29):
            x=-38.+(j-14)*.681+(-1.03 if j<9 else 1.03 if j>19 else 0)
            place('Du Xia | 1F','armchair',x,9.41+i*1.344,0.)


def build(layout,film=False,visitors=False):
    if film:
        from stacks import prototype
        prototype()
    fixtures(layout)
    stairs()
    if film:
        plant()
    else:
        gallery()
    lecture()
    import fitout
    fitout.partitions(visitors)
    fitout.hall(film,visitors)
    fitout.ledges()

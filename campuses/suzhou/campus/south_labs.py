"""South-end teaching rooms. Drawn second floor, inferred upper rooms.

Positive d points south. The local axes are expressed in the Nanyong frame.
Keep the passage to the garden and the high gallery independent of the rooms.
"""
from math import pi
from geometry import wing,AXIS
from facade import glazed
from lab_frame import (ROOMS, GATES, WEST, EAST, MID, FRONT, BACK, AISLE, SEMINARS,
                       BANKS, X0, PITCH)
from lab_equipment import furniture, chair, front, console, place, plot


def partition(m,k,x,X,d,z,h,gates,side):
    """Operable clear width 1.48 m. Doors recessed alongside the opening."""
    p=x
    top=z+2.412
    for a in [*sorted(gates),X+.808]:
        b=a-.808
        if b-p>.002:
            # Low timber panels, translucent high lights and a continuous head.
            m.slab('ivory',p,-d-.072,b,-d+.072,z,z+.931)
            if b-p>1.591:
                glazed(m,(p,-d),(b,-d),z+.919,top,1.31,'clear','iron',mull=.039,cross=0)
                k.slab('oak',p,-d-.092,b,-d+.092,z+.863,z+.932)
            else:m.slab('ivory',p,-d-.072,b,-d+.072,z+.921,top)
            m.slab('slate',p,-d-.081,b,-d+.081,z,z+.109)
        if a>X:break
        for u in (a-.775,a+.775):
            m.box('iron',u,-d,z+1.225,.073,.181,2.45)
        k.box('alum',a,-d,z+.006,1.543,.179,.012)
        k.box('oak',a,-d,top-.024,1.621,.216,.095)
        # Door leaf shown fully open against the adjacent reveal.
        sign=1 if a-(x+X)/2>0 else -1
        if a-x<1.321 or X-a<1.321:sign=-sign
        for t in (-1,1):
            # Folded pair of panels stacked into a shallow pocket. Only the
            # panel nearest the clear opening has the exposed steel pull.
            u=a+sign*1.139
            Y=-d-.117*side-t*.028
            m.box('cedar',u,Y,z+1.178,.716,.041,2.342)
            m.box('teak',u,Y,z+.51,.664,.05,.843)
        m.box('steel',u-sign*.286,-d-side*.196,z+1.163,.029,.023,.56)
        k.box('greyblue',a,-d+side*.128,z+2.672,.806,.058,.273)
        k.box('paper',a-.068,-d+side*.163,z+2.696,.456,.013,.027)
        k.box('paper',a-.154,-d+side*.163,z+2.625,.284,.013,.017)
        k.box('ochre',a+.276,-d+side*.163,z+2.671,.086,.013,.168)
        p=a+.808
    m.slab('ivory',x,-d-.079,X,-d+.079,top,h)


def ceiling(m,k,x,X,z,j,flipped):
    mid=(x+X)*.5
    h=z+3.697
    m.slab('white',x,-147.661,X,-FRONT,h,h+.091)
    for i in range(1,14):
        m.box('alabaster',mid,-FRONT-i*.612,h-.003,X-x,.014,.009)
    for i in range(1,14):
        m.box('alabaster',x+(X-x)*i/14,-143.318,h-.003,.014,8.531,.009)
    for i in (1,4,9,12):
        for d in (140.389,146.136):
            a=x+(X-x)*(i+.5)/14.
            k.box('pearl',a,-d,h-.029,.587,.571,.053)
            k.box('slate',a,-d,h-.057,.461,.459,.012)
            for w in range(5):
                k.box('pearl',a,-d-.185+w*.0925,h-.069,.481,.04,.018)
    # A row of square fittings can be seen one storey below the continuous
    # linear pendants on V127. The remaining types are approximate.
    for i in range(5):
        a=x+(X-x)*(i+.5)/5
        if j in (1,4):
            for u in (-1,1):
                at=a+.096*u
                for d in (140.118,143.361,146.494):
                    k.tube('steel',(at,-d,h-.259),(at,-d,h+.043),.009,n=5)
                k.box('pearl',at,-143.291,h-.257,.121,6.593,.071)
                k.box('opal',at,-143.291,h-.303,.082,6.483,.028)
        elif j==3:
            for d in (140.355,142.196,144.037,145.878):
                k.box('pearl',a,-d,h-.04,.692,.692,.073)
                k.box('opal',a,-d,h-.076,.612,.614,.033)
        else:
            for d in (141.238,143.317,145.396):
                k.box('pearl',a,-d,h-.044,2.696,.18,.081)
                k.box('opal',a,-d,h-.091,2.623,.128,.024)
    for a in (mid-3.263,mid+3.263):
        m.cylinder('ivory',a,-143.492,h-.123,h+.013,.121,10)
        k.cylinder('white',a,-143.492,h-.138,h-.102,.073,8)
    for d in (140.19,146.541):
        a=(X-.268 if flipped else x+.268)
        k.box('iron',a,-d,z+2.983,.242,.309,.361)
        k.box('inside',a+(.124 if not flipped else -.124),-d,z+2.976,.016,.236,.285)


def skin(s,levels):
    m=s.east('lab_wall','南翼 | 机房隔墙、侧门与高窗')
    k=s.east('lab_finish','南翼 | 机房吊顶、灯带与门牌',level=1)
    for j,z in enumerate(levels[1:-1],1):
        h=levels[j+1]-.309
        for a in (WEST,MID,EAST):
            m.slab('ivory',a-.094,-FRONT,a+.094,-147.68,z,h)
            m.slab('slate',a-.11,-FRONT,a+.11,-147.68,z,z+.116)
        for i,((a,b,side),gates) in enumerate(zip(ROOMS,GATES)):
            x,X=sorted((a,b))
            partition(m,k,x,X,FRONT,z,h,gates,1)
            ceiling(m,k,x,X,z,j,i==1)
            m.slab('alabaster',x+.118,-FRONT-.125,X-.118,-147.636,z-.003,z+.009)
            for d in (142.687,144.001):
                k.box('slate',(a+b)*.5,-d,z+.011,X-x-.26,.034,.005)
            k.box('cedar',(a+b)*.5,-147.508,z+.433,X-x-.19,.303,.058)
            k.box('ivory',(a+b)*.5,-147.523,z+.213,X-x-.18,.117,.421)
            k.box('steel',(a+b)*.5,-147.386,h-.159,X-x-.17,.151,.31)
            for t in (.215,.499,.782):
                k.box('ivory',x+t*(X-x),-147.523,z+1.233,.187,.188,1.65)
        # The west end of the cross corridor is a real turn, including
        # the shared access to the level-two garden and the high gallery.
        m.slab('cloud',18.394,-139.08,47.888,-135.507,h-.343,h-.216)
        k.box('oak',33.133,-139.014,h-.293,29.52,.184,.563)
        k.box('light',33.133,-138.844,h-.472,29.42,.167,.044)
        k.box('slate',33.133,-135.725,z+.004,29.35,.124,.008)
        for i in range(14):
            x=19.434+2.069*i
            k.box('joint',x,-137.265,h-.351,.019,3.45,.019)
            k.box('pearl',x,-137.265,h-.382,.139,1.67,.054)
            k.box('opal',x,-137.265,h-.411,.108,1.488,.024)
        for a in (19.242,22.76):
            k.box('white',a,-143.379,h-.193,.219,8.181,.385)
            k.box('opal',a,-143.379,h-.409,.073,8.111,.058)


def equipment(s,levels):
    station,table=furniture(s,True),furniture(s,False)
    pc,shell=chair(s,True),chair(s,False)
    screen,lectern,chart=front(s),console(s),plot(s)
    k=s.east('lab_books','南翼 | 桌上物与墙柜',level=1)
    for j,z in enumerate(levels[1:-1],1):
        for i,(a,b,side) in enumerate(ROOMS):
            angle=0. if not i else pi
            place(screen,a+side*.094,AISLE,z,angle)
            if j!=3:place(chart,a+side*.256,AISLE,z+1.774,angle)
            place(lectern,a+side*1.42,141.575,z,angle)
            if j==1:
                for n in range(8):
                    x=a+side*(X0+n*PITCH)
                    for t,d in enumerate(BANKS):
                        place(station,x,d,z+.009,angle)
                        if (n*3+t+i)%4!=1:
                            chart.add(*wing(x-side*.02,-d),z+1.149,AXIS+angle,.27)
                        place(pc,x+side*.611,d,z+.009,angle+.043*((n*2+t)%5-2))
            else:
                for n in range(7 if j!=3 else 5):
                    x=a+side*(3.873+n*(1.657 if j!=3 else 2.403))
                    for t,d in enumerate(BANKS):
                        turn=angle+(pi if j==3 and n%2==0 else 0.)
                        place(table,x,d,z+.009,turn)
                        dx=-1 if j==3 and n%2==0 else 1
                        place(shell,x+side*.624*dx,d,z+.009,turn+.037*((n+t*3)%5-2))
                        if (n+3*t+4*j+i)%7==1:
                            k.box('denim',x,-d,z+.798,.247,.328,.041,.178)
                            k.box('paper',x+.018,-d,z+.828,.24,.313,.023,.056)
            # Absorptive pads and low storage on the rear wall.
            for n in range(7):
                d=140.215+n*1.024
                k.box('oak',b-side*.284,-d,z+.392,.382,1.017,.766)
                k.box('teak',b-side*.478,-d,z+.6,.024,.219,.034)
                k.box('grey_tile' if (n+2*j)%3 else 'slate',b-side*.146,-d,z+1.728,
                      .132,.923,1.233)
    return shell,lectern


def build(s,levels):
    skin(s,levels)
    chairs,lectern=equipment(s,levels)
    seminars(s,levels,chairs)
    import south_meet
    south_meet.build(s,levels,chairs)
    import tier_room
    tier_room.build(s,lectern)
    import welcome
    welcome.build(s,chairs)


def seminars(s,levels,chairs):
    m=s.east('lab_seminar','南翼 | 研讨室与内廊')
    k=s.east('lab_round','南翼 | 研讨室活动桌与灯',level=1)
    d=132.194
    for j,z in enumerate(levels[1:-1],1):
        h=levels[j+1]-.309
        for a in [v[0] for v in SEMINARS]+[SEMINARS[-1][1]]:
            m.slab('ivory',a-.079,-135.49,a+.079,-130.272,z,h)
            m.slab('slate',a-.09,-135.49,a+.09,-130.272,z,z+.119)
        for i,(a,b,g) in enumerate(SEMINARS):
            partition(m,k,a,b,135.499,z,h,[g],-1)
            m.slab('white',a,-135.53,b,-130.309,h-.372,h-.247)
            center=(a+b)*.5
            place_count=(2,6,1)[i]
            length=(1.992,6.757,1.084)[i]
            x=center+(-.16,.41,.047)[i]
            if i==1:
                k.box('cedar',a+.114,-132.367,z+1.597,.137,3.688,2.491)
                k.box('iron',a+.21,-132.367,z+1.631,.098,2.24,1.413)
                k.box('display',a+.264,-132.367,z+1.631,.015,2.132,1.218)
                k.box('oak',b-.287,-132.353,z+.354,.41,3.68,.708)
                k.box('paper',b-.287,-132.353,z+.738,.486,3.708,.067)
            k.box('teak',x,-d,z+.729,length,1.112,.081)
            k.box('oak',x,-d,z+.763,length+.036,1.163,.033)
            k.box('anodized',x,-d,z+.78,length-.367,.097,.012)
            for n in range(place_count):
                p=x-length/2+(n+.5)*length/place_count
                k.box('opal',p,-d,h-.697,.79,.064,.048)
                k.box('charcoal',p,-d,h-.651,.793,.068,.068)
                for u in (-1,1):
                    k.tube('iron',(p+.323*u,-d,h-.652),(p+.323*u,-d,h-.296),.008,n=5)
                    k.box('steel',p,-d+u*.352,z+.35,.069,.059,.698)
                    place(chairs,p,d+.929*u,z,-u*pi/2+.065*((j+i+n)%3-1))
            for u in (-1,1):
                k.box('steel',center,-d+u*1.746,h-.407,b-a-.448,.187,.07)
                k.box('opal',center,-d+u*1.746,h-.451,b-a-.613,.112,.031)

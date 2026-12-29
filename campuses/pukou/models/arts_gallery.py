"""Red gallery on the west side of the east courtyard, VR 2-15_b/r."""
from math import pi,cos,sin
from atelier import PAVING,GALLERY,CENTER
from details import stairs,sign

# Positions measured from the central bay. The 2.97 m outer pair belongs
# to the projecting pavilion. The wings return behind the middle four posts.
POSTS=(-8.265,-5.672,-2.97,-1.637,1.637,2.97,5.672,8.265)
LACQUER="red_lacquer"
SHADOW="lacquer_shadow"


def rail(p,t,a,b,y,center=False,wing=False):
    """The openings are glazed nowhere, including behind the lettering."""
    w=b-a
    x=(b+a)/2
    p.box(x,y,3.238,w+.018,.301,.312,SHADOW)
    p.box(x,y-.018,3.571,w+.022,.256,.341,"stone")
    p.box(x,y-.04,3.746,w+.019,.252,.124,"pale")
    p.box(x,y-.1,4.399,w+.032,.182,.09,LACQUER)
    if not center:
        # Red meander on an ivory backing. Maintain a clear gap all the way
        # from the top rail to the roof, as in the opening behind the plaque.
        p.box(x,y+.018,4.072,w-.092,.105,.62,"alabaster")
        for z in (3.834,4.308):t.box(x,y-.086,z,w-.172,.044,.041,LACQUER)
        n=max(1,round((w-.196)/.451))
        pitch=(w-.214)/n
        for i in range(n):
            u=a+.107+pitch*(i+.5)
            for q in (-1,1):
                t.box(u+q*pitch*.37,y-.081,4.07+q*.063,.026,.045,.301,LACQUER)
                t.box(u+q*pitch*.19,y-.082,4.07-q*.084,pitch*.4,.046,.027,LACQUER)
                t.box(u-q*.02,y-.082,4.07-q*.154,.028,.046,.172,LACQUER)
        p.box(x,y,.51,w-.063,.168,.22,SHADOW)
        p.box(x,y,1.005,w-.071,.13,.1,LACQUER)
        for z in (.708,.881):
            t.box(x,y,z,w-.078,.068,.034,LACQUER)
        n=max(1,round(w/.53))
        for i in range(n):
            u=a+(i+.5)*w/n
            t.box(u,y,.711,.045,.064,.434,LACQUER)
            t.box(u+w/n*.31,y,.905,.036,.058,.134,SHADOW)
    # The timber frieze is recessed behind the cylinder axes.
    for level in (2.927,5.89 if wing else 6.412):
        h=.038
        mat=SHADOW if level<5 else "rust"
        t.box(x,y+.057,level+.157,w,.081,.043,mat)
        t.box(x,y+.057,level-.059,w-.128,.049,.032,mat)
        n=max(2,round(w/.358))
        pitch=(w-.122)/n
        for i in range(n):
            u=a+.061+pitch*(i+.5)
            for q in (-1,1):
                t.box(u+q*pitch*.283,y+.057,level+.047*q,.027,.061,.188,mat)
                t.box(u+q*pitch*.244,y+.057,level+h,pitch*.442,.048,.032,mat)
            if i in (0,n-1):
                t.box(u,y+.056,level-.106,pitch,.062,.124,"mahogany")
    p.box(x,y,6.139 if wing else 6.672,w,.29,.226,SHADOW)


def pillar(c,key,p,t,x,y,wing):
    radius=.163 if wing else .175
    top=6.285 if wing else 6.832
    p.cyl(x,y,.412,radius,top-.412,LACQUER,16)
    p.cyl(x,y,.154,.222,.319,"blue_stone",12)
    t.cyl(x,y,.435,.253,.048,"stone",12)
    for z in (3.011,top-.391):
        for h,w,mat in ((0,.391,SHADOW),(.106,.515,"mahogany"),(.203,.621,LACQUER)):
            t.box(x,y,z+h,w,w,.102,mat)
    u,v,_=p.pos(x,y,0)
    c.obstacle(key,u,v,.432,.432,PAVING+.376,top-.376)


def plaques(p,t,letter,q):
    # Secondary face and traditional characters are transcriptions for
    # scale. The strokes use the project's redistributable serif font.
    p.box(0,-3.689,3.851,2.974,.135,.987,"mahogany")
    p.box(0,-3.768,3.851,2.919,.038,.913,"weathered_ink")
    for side in (-1,1):
        t.box(0,-3.8,3.851+side*.454,2.932,.025,.029,"copper")
    sign(letter,"美為道原",0,-3.798,3.823,.535,"pale_script",spacing=1.29,serif=True,thick=.023)
    for side,text in ((-1,"雅識六藝究問人情善行"),(1,"博聞五經所尚事理真言")):
        u=side*1.637
        p.box(u,-3.661,1.781,.372,.074,2.108,"weathered_ink")
        if q<0:
            sign(letter,text,u,-3.706,1.779,.167,"pale_script",
                 vertical=True,spacing=1.147,serif=True,thick=.012)
        for i in (-1,1):t.cyl(u,-3.711,1.779+i*.996,.015,.029,"brass",6)


def gallery(c,key):
    """Three roofs and paired stair flights. Local Y increases westwards."""
    from artcourt import roof,lion
    p=c.part(key,"gallery")
    t=c.part(key,"fretwork",1)
    letter=c.part(key,"inscriptions",1)
    with p.at(GALLERY,CENTER,PAVING,pi/2),t.at(GALLERY,CENTER,PAVING,pi/2),letter.at(GALLERY,CENTER,PAVING,pi/2):
        ends=(-11.662,10.766)
        # Central bay, flanking galleries, solids and joints set separately.
        for a,b,depth in ((ends[0],-3.18,2.075),(-3.18,3.18,3.594),(3.18,ends[1],2.075)):
            p.block(a,b,-depth,depth,-.257,.373,"blue_stone")
            p.block(a,b,-depth,depth,3.115,3.431,"pale")
            p.box((a+b)/2,0,.374,b-a,depth*2,.004,"joint")
            count=max(2,round((b-a)/.778))
            n=round(2*depth/.811)
            for i in range(count):
                for j in range(n):
                    t.top(a+(i+.5)*(b-a)/count,-depth+(j+.5)*2*depth/n,.38,
                          (b-a)/count-.011,2*depth/n-.011,"flag"+str((i*i+j)%4))
            for j in range(1,n*2):
                t.box((a+b)/2,-depth+depth*j/n,3.051,b-a,.062,.135,"mahogany")
            for i in range(count+1):
                t.box(a+(b-a)*i/count,0,3.04,.189,2*depth,.174,"rust")
        for side in (-1,1):
            end=ends[side>0]
            roof(p,t,(side*3.004+end)/2,0,6.383,abs(end)-2.527,5.438,1.17,True,.169)
        roof(p,t,0,0,6.93,7.482,8.801,1.669,True,.466)
        for q in (-1,1):
            a=0 if q<0 else pi
            with p.at(0,0,0,a),t.at(0,0,0,a),letter.at(0,0,0,a):
                for u in POSTS:
                    wing=abs(u)>3.1
                    pillar(c,key,p,t,u,-1.895 if wing else -3.441,wing)
                lo,hi=ends if q<0 else (-ends[1],-ends[0])
                stations=(lo,*POSTS,hi)
                for u,v in zip(stations,stations[1:]):
                    mid=(u+v)*.5
                    wing=abs(mid)>3.1
                    rail(p,t,u,v,-1.895 if wing else -3.441,
                         center=abs(mid)<.01,wing=wing)
                    n=round((v-u)/.287)
                    for j in range(n):
                        t.box(u+(j+.5)*(v-u)/n,-2.134 if wing else -3.725,
                              6.281 if wing else 6.81,.103,1.073,.111,SHADOW)
                # Close the short returns. No obstruction on the lower main axis.
                for side in (-1,1):
                    x=side*2.97
                    with p.at(x,-2.668,0,pi/2),t.at(x,-2.668,0,pi/2):
                        rail(p,t,-.776,.776,0)
                    t.box(x,0,6.742,.204,7.726,.185,SHADOW)
                stairs(p,0,-4.589,0,2.88,3,tread=.333,rise=.125,curbs=False)
                for side in (-1,1):
                    u=side*1.916
                    p.box(side*1.562,-4.087,.185,.237,1.031,.414,"blue_stone")
                    lion(t,u,-4.103,.013,side)
                    x,y,_=p.pos(u,-4.103,0)
                    c.obstacle(key,x,y,.501,.543,PAVING,1.295)
                plaques(p,t,letter,q)

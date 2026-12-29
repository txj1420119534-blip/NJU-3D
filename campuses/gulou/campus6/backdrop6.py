"""Two neighbouring volumes in the North Building sightline.
Western high-rise based on measured cornice endpoints and observed rhythm
of the first two elevations. Other faces and all thicknesses are estimates.
"""
from random import Random

from kit import Batch,edges,COLOURS
from skyline6 import TOWER,FLATS

COLOURS.update(band_ceramic='ddd4c6',band_sill='b6afa1',band_frame='8e9fa5',
               curtain_glass='3d6c7b',day_glass='91adbb',dark_reveal='29424d',
               old_apron='a49c87',old_balcony='bdb3a2',old_brown='7a6c60',
               cooling='c7caca',grate='697b83')


def screen(e,w0,w1,base,top,n):
    width=max(.1,w1-w0)
    length=width/n
    e.face('curtain_glass',w0+.5*width,.027,.5*(base+top),width,top-base)
    floors=round((top-base)/1.46)
    for i in range(n+1):
        x=w0+i*length
        e.box('band_frame',x,.061,(base+top)*.5,.061,.089,top-base+.059)
    for j in range(floors+1):
        z=base+(top-base)*j/floors
        e.box('grate',(w0+w1)*.5,.057,z,width,.063,.051)
        if j not in (0,floors) and not j%2 and (j*3+7)%9<n:
            # Open vent light and its return edge.
            x=w0+((j*3+7)%9+.5)*length
            e.box('dark_reveal',x,.054,z+.297,length*.927,.047,.57)
            e.box('grate',x,.121,z+.068,length*.94,.174,.051)


def band(g,ring,lo,hi):
    g.wall('dark_reveal',ring,lo,hi)
    for e in edges(g,ring):
        screen(e,0,e.length,lo,hi,max(2,int(e.length/1.468)))
        e.box('band_frame',e.length/2,.051,hi+.031,e.length,.143,.12)
        # Handrail, short posts and a second weather edge.
        e.box('grate',e.length/2,-.032,hi+.734,e.length,.044,.051)
        n=max(2,round(e.length/1.733))
        for j in range(n):e.box('silvery',e.length*j/n,-.032,hi+.368,.036,.045,.733)


def high(g,b,reading):
    h=reading['cornice']
    ring=b['ring']
    edge=list(edges(g,ring))
    # Ground podium follows all eight OSM vertices. Step the upper corner
    # back from its plot at four levels, as read against VR59's skyline.
    z=b['ground']
    g.wall('band_ceramic',ring,z-5.31,26.137)
    for i,e in enumerate(edge):
        for j in range(7):
            e.box('dark_reveal',e.length*.5,.041,1.715+3.71*j,e.length*.907,.087,1.845)
            if not j:continue
            e.box('band_sill',e.length*.5,.113,2.84+3.71*j,e.length,.318,.159)
    top_level=63.26
    g.wall('dark_reveal',ring,26.117,top_level)
    t=edge[0]
    def p(x,y):return t.pos(t.length+x,-y,0)[:2]
    crown=[ring[0],ring[1],p(8.26,6.89),p(8.46,20.81),p(1.14,31.7),
           p(-17.44,31.84),p(-25,27.46),p(-26.65,5.749)]
    g.wall('band_ceramic',crown,top_level-.027,h-.853)
    # The uninterrupted pale wall faces the front lens. Three unequal window
    # strips per floor and an expressed reveal down the right edge.
    L=t.length
    t.box('band_ceramic',.5*L,.161,.5*(h+24.5),L,.374,h-24.5)
    t.box('band_sill',.56,.218,.5*(h+24.5),1.12,.496,h-24.5)
    t.box('band_ceramic',.5*L,.281,h-.123,L,.338,.282)
    for j in range(18):
        seam=h-j*3.454
        window=seam-(2.633 if j==0 else 2.522)
        for l,r,n in [(1.84,6.985,4),(8.07,14.89,6),(16.01,20.38,4)]:
            x=(l+r)*.5
            w=r-l
            t.box('dark_reveal',x,.357,window,w,.06,1.969 if not j else 1.56)
            t.face('day_glass',x,.393,window,w-.109,1.79 if not j else 1.394)
            for i in range(n+1):
                u=l+i*w/n
                t.box('band_frame',u,.412,window,.071,.065,1.922 if not j else 1.564)
            t.box('band_sill',x,.448,window-.779,w,.167,.104)
            if (j+n)%5==0:t.box('grate',r-.48,.513,window-.465,.814,.109,.337)
        for y in (.06,.18):
            t.box('band_sill',L*.5,.354,seam-y,L,.016,.018)
    # Recessed stair return and offset curtain wall. Give the side glazing
    # its own planes and mullions instead of repeating a facade texture.
    for i,e in enumerate(edge[1:],1):
        screen(e,0,e.length,26.137,top_level,round(e.length/1.434))
        if i in (1,2):e.box('band_frame',.5*e.length,.059,57.679,e.length,.169,.273)
    for i,e in enumerate(list(edges(g,crown))[1:],1):
        screen(e,0,e.length,top_level,h-.839,max(3,round(e.length/1.434)))
        if i==1:
            e.box('dark_reveal',1.867,.261,(h+top_level)*.5,3.673,.514,h-top_level)
            for k in [0,1,2]:
                e.box('band_ceramic',1.871,.543,h-1.741-k*3.4,3.725,.278,.594)
            e.box('band_ceramic',1.161,.533,(h+top_level)*.5,.512,.313,h-top_level-.58)
    for corners,z1 in [((-16.44,-4.555,5.41,16.37),h+7.14),
                        ((-4.538,.347,9.77,17.73),h+4.72)]:
        l,r,v,u=corners
        band(g,[p(l,v),p(r,v),p(r,u),p(l,u)],h-.878,z1)
    # Silver baffles over plant, open stanchions and the fine mast.
    pts=[p(-13.32,7.67),p(-6.22,7.67),p(-6.22,14.42),p(-13.32,14.42)]
    cap=h+13.225
    g.wall('dark_reveal',pts,h+7.14,cap)
    for e in edges(g,pts):
        for j in range(11):
            e.box('silvery',.5*e.length,.201,cap-.52*j,e.length+.069,.451,.148)
        for k in range(4):
            e.box('grate',e.length*k/3,.167,cap-2.861,.088,.144,5.775)
    corners=[p(-10.14+i*.641,11.02+j*.613) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for k,e in enumerate(edges(g,corners)):
        e.rod('steel',(0,0,cap),(0,0,cap+4.19),.051,n=6)
        for i in range(3):
            e.rod('steel',(0,0,cap+i*1.34),(e.length,0,cap+(i+1)*1.34),.034,n=5)
            e.rod('steel',(0,0,cap+(i+1)*1.34),(e.length,0,cap+i*1.34),.034,n=5)
            e.rod('steel',(0,0,cap+(i+1)*1.34),(e.length,0,cap+(i+1)*1.34),.037,n=6)
    g.rod('steel',(*corners[0],cap+3.99),(*corners[0],cap+10.42),.051,.43,7)
    return dict(cornice=h,plant_cap=cap,lanced_tip=cap+10.42,
                window_strips=54)


def block(g,b,reading):
    z=reading['cornice']
    ring=b['ring']
    base=b['ground']
    g.wall('old_apron',ring,base-4.8,z)
    rng=Random(88778545)
    for i,e in enumerate(edges(g,ring)):
        w=e.length
        e.box('old_balcony',w*.5,.059,z,w+.139,.269,.309)
        if i in (0,2):
            for j in range(7):
                f=z-.163-j*2.919
                for k in range(4):
                    a=w*(k+.277)*.25
                    e.box('old_balcony',a,.598,f-1.417,5.534,1.294,2.757)
                    e.box('concrete',a,.593,f-.099,5.719,1.496,.121)
                    e.box('day_glass',a,1.285,f-.967,5.293,.125,1.417)
                    for m in range(-3,4):
                        e.box('silvery',a+m*.867,1.35,f-.93,.079,.057,1.661)
                    u=a+4.643
                    e.box('dark_reveal',u,.061,f-1.106,1.116,.144,1.596)
                    e.box('enamel',u,.137,f-1.106,.067,.046,1.617)
                    e.box('old_brown',u,.149,f-1.951,1.183,.213,.084)
                    if rng.random()<.6:
                        e.box('cooling',u+.788,.313,f-2.228,.811,.403,.51)
                        for r in range(5):
                            e.box('grate',u+.788,.524,f-2.4+r*.081,.724,.031,.026)
            for t in (6.217,18.682,31.425):
                e.box('old_apron',t,-3.92,z+.421,3.724,2.647,.861)
            for t in range(2,37,7):
                e.rod('silvery',(t,-1.057,z+.208),(t,-1.834,z+1.216),.438,n=9)
        else:
            for j in range(7):
                for t in (4.,9.84):e.box('dark_reveal',t,.081,z-1.284-2.91*j,1.226,.164,1.391)
    return dict(parapet=z,rows=7)


def load(bodies,survey):
    g=Batch()
    index={t['id']:t for t in bodies}
    result={}
    for code,method in [(TOWER,high),(FLATS,block)]:
        result[str(code)]=method(g,index[code],survey[str(code)])
    return g,result

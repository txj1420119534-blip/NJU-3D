"""Shen Xiaoping Hall, four parcel stations and a shelter at the dining court.

The registered entrance defines the local axes. Glazed pavilions use the photo
silhouette, upper galleries and the stair use inferred positions. Keep the
footprint and each cluster's plinth separate from the ground mesh.
"""
from math import cos, sin, degrees, atan2
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ground import Site, parser, read
from jingwen import wall_frame
from mesh import Mesh, polygons, script

HALL = 'w99814426'
PARCEL = ('w881594555', 'w881594556', 'w881594557', 'w881594564')
STOP = 'w990260844'
PLINTH = .968


def faces(g):
    for polygon in polygons(sh.orient_polygons(g)):
        for row in (polygon.exterior,*polygon.interiors):
            p = np.asarray(row.coords)
            yield from zip(p,p[1:])


def plan(site):
    p = sh.get_coordinates(site.geo[HALL])[:-1]
    u = p[11]-p[10]
    a = atan2(u[1],u[0])
    frame = (*p[10],degrees(a))
    r = (p-p[10]) @ np.array([[cos(a),-sin(a)],[sin(a),cos(a)]])
    fp = sh.Polygon(r)
    main = sh.Polygon([*r[10:13],(27.57,32.78),r[17],r[18],(-.93,29.18),r[9]]).intersection(fp)
    upper = sh.Polygon([(-18.5,47.8),(-3.05,33.13),r[19],r[20],r[0],r[1]]).intersection(fp)
    lower = fp.difference(sh.union_all([main,upper]))
    return frame,r,fp,main,upper,lower


def curtain(m, p,q, cap, front=False):
    # Twenty-one modules are visible from the steps. The outer transoms sit
    # proud of a secondary mullion grid, with a narrow shadow gap at each slab.
    g,w = wall_frame(p,q)
    if w < .1:
        return
    n = 21 if front else max(1,round(w/1.338))
    dx = w/n
    step = (cap-PLINTH)/3.
    rng = np.random.default_rng(round(w*814))
    for i in range(n+1):
        g.box('alum',dx*i,-.068,PLINTH-.23,.063,.227,cap-PLINTH+.28)
    for j in range(3):
        z = PLINTH+j*step
        for h in [0.,.195*step,.711*step]:
            g.box('alum',w/2,-.047,z+h,w,.114,.058)
        for i in range(n):
            u = dx*(i+.5)
            if j == 0 and front and abs(u-13.31)<3.26:
                continue
            mat = rng.choice(['glass_green','glass_green','screen','glass','aquamarine'])
            g.box(mat,u,.011,z+.031,dx-.037,.031,.195*step-.029)
            g.box('crystal',u,.004,z+.195*step,dx-.031,.031,.516*step)
            g.box('screen' if j else 'glass_green',u,.021,z+.711*step,dx-.03,.027,.289*step-.009)
            if j == 2 and i%10 == 6 and n>12:
                g.box('glass',u,-.46,z+.71*step,dx-.075,.068,.27*step,lean=(0,.423))
                g.box('alum',u,-.46,z+.71*step,dx-.067,.115,.062)
                for sign in (-1,1):
                    l = u+sign*.5*(dx-.056)
                    g.bar('alum',(l,-.46,z+.71*step),(l,-.041,z+.98*step),.053)
        g.box('ice',w*.5,.223,z-.28,w,.102,.56)
        if j != 0:
            g.box('lip',w*.5,.925,z-.17,w,1.58,.3)
    g.box('alum',w/2,-.042,cap-.103,w+.127,.243,.169)
    g.box('post',w/2,.04,cap+.065,w+.193,.436,.079)
    m.merge(g)


def roof(m, g, h, high):
    garden = g.buffer(-.273,join_style='mitre')
    m.horizontal('cement' if high else 'silt',garden,h-.35,h-.58)
    m.horizontal('lip',g.difference(garden),h,h-.63)
    for a,b in faces(g):
        m.bar('post',(*a,h+.01),(*b,h+.01),.153,.076)
    # Panel joints confined to each roof. The lower wings have a gravel deck.
    if high:
        x0,y0,x1,y1 = g.bounds
        rows = [sh.LineString([(x,y0),(x,y1)]) for x in np.arange(x0+1.,x1,2.63)]
        rows += [sh.LineString([(x0,y),(x1,y)]) for y in np.arange(y0+.8,y1,2.45)]
        for line in rows:
            for cut in sh.get_parts(line.intersection(garden)):
                if cut.length > .077:
                    m.bar('flint',(*cut.coords[0],h-.352),(*cut.coords[-1],h-.352),.043,.026)


def skylight(m, frame, z, width, depth, nx, ny):
    a = Mesh(frame)
    a.box('ivory',0,0,z-.32,width+.47,depth+.47,.63)
    a.box('glass_dark',0,0,z+.298,width+.21,depth+.21,.18)
    for ix in range(nx):
        x = ((ix+.5)/nx-.5)*width
        for iy in range(ny):
            y = ((iy+.5)/ny-.5)*depth
            a.box('screen',x,y,z+.463,width/nx-.053,depth/ny-.065,.055)
    for x in np.linspace(-width*.5,width*.5,nx+1):
        a.box('alum',x,0.,z+.5,.059,depth+.057,.068)
    for y in np.linspace(-depth*.5,depth*.5,ny+1):
        a.box('alum',0.,y,z+.5,width+.057,.059,.068)
    m.merge(a)


def cladding(m, p,q):
    g,w = wall_frame(p,q)
    if w < .068:
        return
    # Rust-red cladding runs diagonally. Restrict all seams and clerestory
    # strips to a single wall so the corners retain a solid return.
    g.box('maroon',w*.5,.015,-.36,w,.24,9.33)
    g.box('shale',w*.5,-.086,.01,w,.143,.66)
    g.box('terracotta',w*.5,-.074,8.88,w,.17,.17)
    for j,s in enumerate(np.arange(-9.,w,.86)):
        lo,hi = max(0.,s+.62),min(w,s+8.89)
        if hi-lo < .05:
            continue
        g.bar('shale',(lo,-.114,lo-s),(hi,-.114,hi-s),.024,.022)
        if j%5==3 and w>5.5 and hi-lo>3. and lo>1.39:
            start = lo+.52+(hi-lo)*.19
            end = min(hi-.33,start+2.61)
            for mat,width,delta in [('ivory',.341,-.147),('satin',.222,-.191)]:
                g.bar(mat,(start,delta,start-s),(end,delta,end-s),.084,width)
    m.merge(g)


def forecourt(m, marks):
    x = 13.32
    m.box('granite',x,-1.89,-.14,26.55,4.05,1.11)
    for i in range(7):
        y = -6.09+.346*i
        m.box('paving_light',x+.41,y,-.4,19.78,.36,.54+i*.1371)
        m.box('border',x+.41,y-.17,.075+i*.1371,19.8,.037,.069)
    for u in (1.89,25.51):
        m.box('lip',u,-4.93,-.57,3.71,2.64,1.76)
        m.box('soil',u,-4.91,1.18,3.41,2.38,.046)
        for i in range(4):
            for j in range(3):
                m.instance('hedge',u-1.26+i*.827,-5.69+.767*j,1.2,.31*i,.86)
    for side in (-1.,1.):
        l = x+12.82*side
        m.bar('steel',(l,-3.88,2.07),(l,-.11,2.07),.059)
        for y in np.arange(-3.8,-.09,.94):
            m.box('steel',l,y,.92,.056,.062,1.16)
        for z in (1.3,1.66):
            m.bar('alum',(l,-3.8,z),(l,-.1,z),.028)
        m.box('granite',x+side*3.274,-1.39,PLINTH,.564,3.2,4.47)
        m.box('steel',x+side*3.022,-2.943,PLINTH,.098,.12,4.26)
    m.box('granite',x,-1.39,5.15,7.21,3.27,.426)
    m.box('panel',x,-2.976,5.526,7.26,.114,.13)
    m.box('frame',x,.194,1.,6.,.49,4.25)
    for i in range(6):
        u = x+i-2.5
        m.box('crystal',u,-.131,1.023,.953,.153,3.944)
        m.box('alum',u-.49,-.216,.996,.048,.136,4.1)
        m.box('brass',u+.334*(-1)**i,-.26,1.83,.031,.061,.85)
        m.box('ivory',u,-1.475,5.128,.848,.142,.042)
    m.box('alum',x,-.29,4.28,6.04,.098,.118)
    for i in range(3):
        u = x+(i-1)*1.476
        m.box('steel',u,-2.81,5.579,.042,.056,.91)
        script(m,marks,'gallery',i,(u,-2.983,6.149),.921,.105)


def foyer(m, main):
    # Three landings and two runs. Stair position is interpreted from an
    # interior photo, not surveyed. Keep the opening clear through both slabs.
    inner = main.buffer(-.18)
    stair = sh.box(16.04,8.,23.26,15.72)
    atrium = sh.box(6.06,9.6,15.68,19.42)
    for j,z in enumerate([.97,5.28,9.59]):
        if j:
            m.horizontal('ivory',inner.difference(stair).difference(atrium),z,z-.286)
            for p,q in faces(atrium):
                m.bar('brass',(*p,z+1.1),(*q,z+1.1),.053)
                m.poly('crystal',[(*p,z),(*q,z),(*q,z+1.09),(*p,z+1.09)])
        for x in (3.08,8.59,14.11,24.79):
            for y in (5.05,21.3,27.12):
                if inner.contains(sh.Point(x,y)):
                    m.box('ivory',x,y,z,.46,.46,4.32)
                    m.box('brass_old',x,y,z,.485,.485,.18)
        for side in (-1.,1.):
            u = 13.6+side*11.1
            for i in range(6):
                y = 7.5+i*1.91
                m.box('tint_8b7258',u,y,z,1.07,1.89,3.95)
                m.box('room',u-side*.581,y,z+.43,.138,1.675,2.55)
                m.box('room_light',u-side*.64,y,z+.71,.041,1.46,1.966)
        if j<2:
            for half in range(2):
                start = z+half*2.155
                x = 17.95+3.58*half
                a = Mesh((x,8.18 if not half else 12.86,180*half))
                for n in range(14):
                    a.box('stone',0.,n*.36,start+.15393*(n+1)-.251,3.41,.362,.251)
                if half == 0:
                    a.box('granite',1.68,6.241,start+1.92,7.06,2.82,.235)
                for s in (-1.,1.):
                    a.bar('oak',(s*1.63,-.06,start+1.13),(s*1.63,4.97,start+3.28),.088)
                    for k in range(13):
                        a.box('steel',s*1.63,.4*k,start+.43*.4*k,.048,.066,1.199)
                m.merge(a)
    for x in (4.15,8.5,13.24,18.42,23.37):
        for y in (3.47,7.94,23.46,28.01):
            m.box('bulb',x,y,4.862,1.24,.23,.048)
    m.box('oak',11.36,8.1,1.03,5.76,1.21,.921)
    m.box('stone',11.36,8.1,1.951,5.88,1.28,.091)
    m.box('terracotta',11.36,9.64,1.01,6.51,.25,4.21)


def museum(site, marks, dst):
    frame,r,fp,main,upper,lower = plan(site)
    m = Mesh(frame,z=site.level[HALL])
    m.horizontal('granite',fp,.97,-.47)
    for shape,cap in [(main,13.91),(upper,12.69)]:
        for p,q in faces(shape):
            if shape is main and abs(p[1])+abs(q[1])<.01:
                curtain(m,r[10],r[11],cap,True)
            else:
                curtain(m,p,q,cap)
        roof(m,shape,cap,True)
    for z in (4.86,8.69):
        m.horizontal('concrete',upper.buffer(-.12),z,z-.247)
    for p,q in faces(fp):
        mid = sh.Point(.5*(p+q))
        if lower.distance(mid)<.074:
            cladding(m,p,q)
    roof(m,lower,9.012,False)
    for pose,z,w,h,n in [((13.4,18.27,0.),13.68,6.07,5.58,5),((13.4,7.36,0.),13.68,2.63,2.45,3),
                         ((37.51,23.2,-1.2),8.826,5.4,6.24,5),((-10.81,24.54,22.4),8.826,5.73,5.91,5),
                         ((-19.26,51.,17.),8.826,4.6,5.97,5)]:
        skylight(m,pose,z,w,h,n,n)
    forecourt(m, marks)
    foyer(m,main)
    data = m.save(dst,'Shen_Xiaoping_Hall','Museum',note='2021 aerial, VR note 5, university archives · schematic foyer')
    openings = sh.union_all([sh.box(16.04,8.,23.26,15.72),sh.box(6.06,9.6,15.68,19.42)])
    slabs = fp.area+2*main.buffer(-.18).difference(openings).area+2*upper.buffer(-.12).area
    print('gallery plate area m2',round(slabs,1),'triangles',data['triangles'])


def station(site,key,dst):
    m = Mesh(z=site.level[key])
    fp = site.geo[key]
    shelter = key==STOP
    eaves = 3.56 if shelter else (2.97 if key==PARCEL[2] else 3.66)
    m.horizontal('paving',fp.buffer(.24),.138,-.21)
    m.horizontal('lip' if shelter else 'slate',fp.buffer(.51,join_style='mitre'),eaves,eaves-.22)
    opening = max((np.linalg.norm(q-p) for p,q in faces(fp)),default=0.)
    for j,(p,q) in enumerate(faces(fp)):
        g,w = wall_frame(p,q)
        n = max(1,round(w/3.41))
        for u in np.linspace(0,w,n+1):
            g.box('steel',u,.08,.063,.126,.121,eaves-.13)
            g.box('ochre',u,.08,.18,.137,.132,.46)
        g.box('alum',w/2,-.47,eaves-.25,w+.81,.155,.25)
        g.box('frame' if shelter else 'mint',w/2,.11,eaves-.72,w,.091,.47)
        if shelter:
            if j%3 and w>7.5:
                g.box('oak',w/2,.65,.55,w-3.2,.58,.081)
                for u in np.arange(2.2,w-1.,1.82):
                    g.box('steel',u,.68,.08,.143,.53,.48)
                g.box('screen',w/2,.072,.52,w,.093,2.21)
        elif w>=.83*opening:
            for l in range(max(1,int(w/1.632))):
                u = l*1.632+.915
                if l%5==2:
                    continue
                g.box('flint',u,.56,.14,1.606,.876,2.246)
                for ix in range(3):
                    for iy in range(5):
                        x = u+(ix-1)*.531
                        mat = 'paper' if (l+ix)%6 else 'ochre'
                        g.box(mat,x,.049,.196+iy*.432,.51,.112,.412)
                        g.box('steel',x+.163,-.015,.31+iy*.432,.098,.028,.047)
                g.box('bulb',u,.07,2.568,1.276,.08,.094)
        else:
            g.box('panel',w/2,.046,.13,w,.091,1.053)
            g.box('glass_green',w/2,.009,1.18,w,.057,eaves-1.93)
        m.merge(g)
    name = ('Dining_Shelter' if shelter else 'Parcel_')+key
    return m.save(dst,name,'Services',note='mapped utility footprint · interpreted open facade')


if __name__=='__main__':
    p = parser(__doc__)
    p.add_argument('signs',type=Path)
    p.add_argument('output',type=Path)
    args = p.parse_args()
    site = Site(args.vectors,args.library,args.landmarks,args.base)
    museum(site,None if str(args.signs)=='-' else read(args.signs),args.output)
    for key in (*PARCEL,STOP):
        station(site,key,args.output)

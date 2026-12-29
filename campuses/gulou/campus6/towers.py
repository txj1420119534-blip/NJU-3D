"""Gulou's two strong vertical silhouettes. Solar screen and crown are geometry.
W98, W76, VR45 & VR66. Only Meng's 113.6 m overall height is tagged in OSM.
"""
from math import pi
from kit import Edge, edges, rectangle, local


def bay(e,x,z,w,h,n,k='pane',frame='silvery',out=.11,transom=False):
    e.box(k,x,out*.45,z,w,out,h)
    e.box(frame,x,out+.016,z-h/2,w+.085,.128,.076)
    e.box(frame,x,out+.021,z+h/2,w+.085,.116,.084)
    for j in range(n+1):
        e.box(frame,x-w/2+w*j/n,out+.035,z,.04,.098,h)
    if transom:
        e.box(frame,x,out+.062,z+h*.19,w,.077,.054)


def meng(g,trim,record):
    # VR45: wide low plinth; W98: narrow shaft, flanking strips of curtain wall,
    # stepped corners, double-height gallery, chamfered hip and steel table.
    p = local(record)
    g.wall('lightstone',p,-.39,9.60)
    g.wall('zinc',p,9.60,9.89)
    for i,e in enumerate(edges(g,p)):
        n = max(1,round(e.length/3.21))
        for j in range(n):
            x = (j+.5)*e.length/n
            bay(e,x,5.11,e.length/n*.81,7.77,3,'glass','steel',.12,True)
            e.box('porcelain',x,.21,4.77,.215,.6,9.53)
        for z,w in ((.34,.51),(4.43,.58),(9.24,.61),(9.72,.24)):
            e.box('granite' if z<1 else 'white',e.length/2,.36,z,e.length+.24,1.09,w)
        if i==0:
            e.box('steel',e.length*.53,2.1,5.,13.82,5.,.55)
            for t in (-1,1):
                e.box('granite',e.length*.53+t*6.1,3.84,2.42,.62,.62,4.84)
            bay(e,e.length*.53,2.25,9.26,4.49,8,'pane','silvery',.74,True)
    # The north and south faces share a measured rhythm. South is inferred.
    def layer(k,z0,z1,w,d):
        g.box(k,0,0,(z0+z1)/2,w,d,z1-z0)
    layer('limestone',9.82,88.31,34,28)
    layer('glass',88.31,93.65,28.2,27.3)
    for i,e in enumerate(edges(g,rectangle(34,28))):
        x = e.length*.5
        main = i%2==0
        if main:
            for s in (-1,1):
                u = x+s*12.16
                e.box('glass',u,.18,49.08,3.96,.53,78.43)
                e.box('zinc',u+s*1.89,.44,49.08,.14,.13,78.43)
                for j in range(45):
                    e.box('steel',u,.454,10.4+j*1.74,3.86,.105,.061)
                e.box('concrete',x+s*8.43,.27,80.52,3.61,.76,15.63)
                e.box('porcelain',x+s*8.43,.37,88.43,4.06,1.0,.42)
                for a in (-.26,0,.26):
                    e.box('zinc',x+s*8.43+a,.672,86.91,.13,.12,1.04)
            for j in range(19):
                z = 11.88+3.29*j
                for a,w,b in [(-5.36,2.76,3),(0,6.18,7),(5.36,2.76,3)]:
                    bay(e,x+a,z,w,1.74,b,'glass','silvery',.12)
                e.box('weather',x,.102,z+1.36,20.29,.33,.28)
                for s in (-1,1):
                    e.box('weather',x+s*15.6,.13,z+1.36,2.8,.29,.29)
            for j in range(3):
                bay(e,x+(j-1)*4.36,78.72,3.81,7.94,2,'glass','steel',.14)
            for j in range(6):
                e.box('zinc',x,.276,75.47+1.34*j,12.83,.14,.105)
            e.box('teal',x,.36,85.172,12.98,.46,2.44)
            for z in (74.414,83.047,86.563):
                e.box('porcelain',x,.47,z,13.2,.68,.41)
        else:
            for j in range(19):
                z = 11.88+j*3.29
                bay(e,x,z,18.1,1.61,10,'pane','zinc',.14)
                e.box('weather',x,.17,z+1.34,e.length+.08,.38,.375)
            for side in (-1,1):
                bay(e,x+side*5.35,80.32,9.96,12.15,5,'glass','steel',.14,True)
                e.box('white',x+side*10.62,.37,80.28,.55,.88,13.54)
            e.box('white',x,.44,73.67,21.81,.92,.51)
            e.box('white',x,.44,86.96,21.81,.92,.51)
    for e in edges(g,rectangle(28.2,27.3)):
        for j in range(1,5):
            e.box('white',e.length*j/5,.18,91.06,1.04,.53,5.55)
        for j in range(3):
            e.box('steel',e.length/2,.12,89.1+1.66*j,e.length,.28,.09)
    for j in range(3):
        layer('white',93.36+j*.45,93.69+j*.45,29.6+j*.37,28.6+j*.37)
    layer('slate',93.62,94.68,28.92,28.45)
    layer('glass',94.61,99.46,20.76,20.76)
    for e in edges(trim,rectangle(20.76,20.76)):
        for j in range(4):
            e.box('porcelain',6.92*j,.25,97.02,.89,.92,4.93)
        for j in range(3):
            u = (j+.5)*6.92
            e.box('white',u,.18,97.02,.13,.42,4.8)
            e.box('white',u,.18,97.02,6.7,.42,.13)
            pts = [(u-1.9,.27,97.02),(u,.27,94.94),(u+1.9,.27,97.02),(u,.27,99.1)]
            for a,b in zip(pts,pts[1:]+pts[:1]):
                e.rod('silvery',a,b,.081)
    for x in (-13,13):
        for y in (-12,12):
            g.box('white',x,y,97,.55,.55,4.92)
    layer('limestone',99.28,99.98,30.10,29.18)
    g.frustum('green_tile',0,0,99.98,30,29,108.72,13.01,12.26)
    for j in range(4):
        # Separated dormer vents and floodlights follow each sloping face.
        e = edges(trim,rectangle(30,29))[j]
        for i in range(-5,6):
            a = e.length/2+i*1.87
            h = 3.06 if abs(i)<3 else 1.40
            e.g.face('pane',[e.pos(a+u,-.90-(z-100.98)*.928,z) for u,z in
                             ((-.87,100.98),(.87,100.98),(.87,100.98+h),(-.87,100.98+h))])
        for a in (4.,e.length/2,e.length-4.):
            e.rod('steel',(a,.11,99.78),(a,.17,100.63),.083)
            e.box('silvery',a,.16,100.56,.5,.31,.29)
    for x in (-6,0,6):
        for y in (-5.75,5.75):
            g.box('white',x,y,109.58,.38,.43,1.82)
    layer('white',110.35,111.16,13.55,12.56)
    trim.ball('enamel',1.46,.82,111.28,1.53,1.53,1.37,18,10)
    for i,(x,y) in enumerate([(-6,-5.7),(6,5.7),(-6,5.7),(6,-5.7)]):
        trim.rod('steel',(x,y,111.12),(x,y,113.6-.24*i),.058,.47)
    return {'top_m':113.6,'observation':'W98 north crown; upper mass inferred within OSM height'}


def management(g,t,b):
    w,d = b['frame'][3:5]
    # Street-level photograph VR66 shows a through-portico under a cantilever.
    for s in (-1,1):
        g.box('limestone',s*(w/2-6),0,4.26,12,d,9.12)
        for y in (-d/2+1.08,0,d/2-1.08):
            g.box('granite',s*4.11,y,4.26,1.43,1.57,9.12)
    h = 8.64+18*3.6
    g.box('porcelain',0,0,(8.64+h)*.5,w,d,h-8.64)
    for i,e in enumerate(edges(g,rectangle(w,d))):
        mid = e.length/2
        if i%2==0:
            e.box('zinc',mid,3.64,8.12,23.14,8.41,.91)
            e.box('limestone',mid,3.67,8.54,23.38,8.44,.33)
            for x in (-16.5,16.5):
                bay(e,mid+x,4.2,8.8,7.68,6,'glass','steel',.16,True)
            for sign in (-1,1):
                e.box('lightstone',mid+sign*19.4,.45,h/2,6.34,1.1,h+.56)
                e.box('white',mid+sign*19.4,.48,h+2.35,6.4,1.22,4.83)
                bay(e,mid+sign*19.4,h+1.65,4.7,3.52,3,'glass','silvery',1.11,True)
                x = sign*19.4
                g.box('limestone',x,0,h+2.31,6.36,d,4.98)
                g.box('zinc',x,0,h+4.89,7.54,d+3.38,.4)
                g.frustum('slate',x,0,h+5.03,7.78,d+3.64,h+6.25,4.68,d-.86)
                for k in range(9):
                    e.box('taupe',mid+x-2.56+k*.635,1.48,h+4.18,.18,1.68,.97)
            for j in range(16):
                z = 10.66+3.6*j
                for a in (-13.44,-10.19,-6.94,6.94,10.19,13.44):
                    bay(e,mid+a,z,2.21,1.94,2,'glass','silvery',.117,True)
                bay(e,mid,z,8.27,2.59,5,'pane','silvery',.158,True)
            for a in (-15.07,-11.8,-8.56,-5.3,-4.42,4.42,5.3,8.56,11.8,15.07):
                e.box('white',mid+a,.237,37.4,.372,.68,57.5)
            bay(e,mid,h-3.5,29.48,6.4,23,'glass','steel',.17,True)
            for j in range(-3,4):
                e.box('limestone',mid+j*4.71,.82,h-3.37,.74,1.93,6.74)
            e.box('slate',mid,1.53,h+.24,30.76,4.83,.62)
        else:
            for j in range(19):
                bay(e,mid,6.48+j*3.6,d*.47,1.96,6,'pane','zinc',.12)
            for a in (-1,1):
                e.box('lightstone',mid+a*d*.36,.28,h/2,d*.193,.7,h)
    for j in (-1,1):
        g.box('concrete',j*6,0,h+1.13,9.4,12.87,2.31)
        for i in range(-2,3):
            t.box('zinc',j*6,i*2.18,h+2.6,7.12,1.9,1.22)
    return {'through_portico':True,'observation':'W76 & VR66; proportions estimated'}

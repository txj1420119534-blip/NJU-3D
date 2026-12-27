"""Removable Gulou V details, constructed in each building's original local grid."""
from math import cos, sin, pi, tau
from fabric import Parts


def auditorium(g):
    # NJU Archives 3171 shows red under-eave tails and green-blue tile ends.
    # Keep the centre pair open, despite all three bays being shut in this image.
    for u in (-2.64,0,2.64):
        for side in (-1,1):
            y = u+.428*side
            for z in (2.439,3.125):
                g.box('wood',16.758,y,z,.09,.837,.037)
            for a in (-1,1):
                g.box('wood',16.746,y+a*.398,2.775,.092,.033,.673)
            if u==0:
                continue
            for z in (.312,.69):
                for s in (-1,1):
                    g.box('oak',16.785,y+s*.277,z,.029,.017,.179)
                    g.box('oak',16.785,y,z+.089*s,.029,.572,.019)
                    for t in (-1,1):
                        g.box('wood',16.791,y+s*.241,z+t*.059,.029,.074,.017)
            for z in (.32,.894,2.13):
                for t in (-1,1):
                    a = u+side*(.816+.025*t)
                    g.rod('brass',(16.812,a,z),(16.833,a,z),.009,.73,8)
    for j in range(-14,15):
        y = j*.293
        g.box('wood',17.112,y,3.28,.289,.117,.123)
        g.box('oak',17.219,y,3.324,.193,.143,.073)
        g.rod('ridge',(17.292,y,3.326),(17.334,y,3.326),.032,.64,10)
    for i in range(6):
        x = 19.175-(i+.5)*2.225/6
        for j in range(-4,5):
            y = j*.988+(.204 if i%2 else -.204)
            g.box('joint',x,y,-.69+(i+1)*.85/6,.365,.008,.004)
    # Timber packing and escutcheons on the existing balcony face.
    for j in range(33):
        y = (j-16)*.409
        for h in (4.336,4.648):
            g.box('oak',-10.194,y,h,.034,.353,.034)
        for h in (4.196,4.465,4.751):
            g.rod('brass',(-10.2,y,h),(-10.166,y,h),.015,.71,8)


def west(g):
    # Portal plates, paired keys and diagonal caulking. Geometry here is in the
    # early working grid, scaled once alongside the existing east entrance.
    for sign in (-1,1):
        u = 2.166*sign
        for z in (1.214,4.488):
            g.box('stone',11.466,u,z,.029,.935,.046)
            for t in (-1,1):
                g.box('joint',11.473,u,z+t*.034,.018,.877,.008)
        for t in (-1,1):
            y = u+t*.467
            g.box('stone',11.423,y,2.861,.035,.022,3.109)
        for z in (.334,.534,.728):
            g.box('joint',11.456,u,z,.009,.902,.009)
        for i in range(3):
            for j in range(3):
                g.box('stone',11.41+j*.038,sign*(1.632+i*.417),4.81+.044*j,
                      .117+.092*j,.176,.044)
    for y,z,w,h in [(2.153,2.26,.393,1.352),(-2.168,1.918,.806,.584),(-2.168,2.682,.806,.584)]:
        for s in (-1,1):
            for t in (-1,1):
                p = (11.489,y+s*(w/2-.04),z+t*(h/2-.044))
                g.rod('gold',p,(11.513,p[1],p[2]),.014,.78,10)
    for j in range(26):
        y = -2.916+(j+.5)*5.832/26
        z = 5.546+.111*(abs(y)/2.91)**3
        g.rod('tile',(11.798,y,z),(11.851,y,z),.019,.855,10)
        g.rod('ridge',(11.843,y,z),(11.862,y,z),.009,.644,8)
    for k in (-1,1):
        g.box('brass',11.385,k*.125,4.526,.019,.009,.118)
        for h in (4.464,4.547):
            g.box('brass',11.387,k*.066,h,.023,.152,.012)


def arch(g, museum):
    front, level, edge = (-10.695,.54,2.69) if museum else (-12.1775,.10,2.37)
    top = level+3.37
    for side in (-1,1):
        x = side*(edge-.483)
        for j in (-1,1):
            g.box('stone',x+j*.437,front-.662,level+1.732,.021,.02,2.489)
        for z in (.237,.396,1.033,2.965):
            g.box('joint',x,front-.655,level+z,.891,.011,.007)
        for i in range(3):
            for s in (-1,1):
                g.box('stone',x+s*.26,front-.699-i*.019,top+.298+i*.066,.133,.094+i*.039,.067)
        # Plates and offset pull handles stay behind the open-leaf edges.
        u = 1.015*side
        for z in (.996,1.186):
            g.rod('brass',(u,front-.932,level+z),(u,front-.996,level+z),.021,.83,8)
        g.rod('bronze',(u,front-.992,level+.981),(u,front-.992,level+1.201),.015,n=9)
        if museum:
            for dz in ((1.472,1.983,2.494) if side<0 else (1.604,2.163)):
                for sign in (-1,1):
                    g.box('bronze',x,front-.695,level+dz+.206+sign*.196,.68,.012,.009)
                    g.box('bronze',x+sign*.332,front-.696,level+dz+.206,.011,.012,.401)
        else:
            for k in (-1,0,1):
                g.box('stone',x+k*.217,front-.687,level+2.031,.055,.029,1.777)
                for z in (1.168,2.894):
                    g.rod('lime',(x+k*.217,front-.69,level+z),
                          (x+k*.217,front-.711,level+z),.046,.842,10)
    for i in range(-12,13):
        x = i*(edge-.135)/12
        g.box('stone',x,front-.722,top+.629,.119,.099,.107)
    if museum:
        for i in range(4):
            for j in range(-3,4):
                x = .769*j+(.193 if i%2 else -.193)
                g.box('joint',x,front-2.122+.356*i,.135*(i+1),.006,.353,.002)
        # Boxed frames on the approach to the interior cases.
        for x in (-3.374,3.374):
            for y in (-2.529,3.177):
                for z in (1.803,1.899,3.69):
                    g.box('wood',x,y,z,.746,.744,.019)
    else:
        for z in (.1,3.6,7.1):
            for side in (-1,1):
                for u in (12.279,17.):
                    x = side*u
                    for dx in (-.366,.366):
                        g.box('oak',x+dx,-1.327,z+1.389,.018,.021,1.029)
                    for h in (.916,1.865):
                        g.box('oak',x,-1.327,z+h,.741,.021,.019)
                    for h in (.953,1.137):
                        g.rod('brass',(x+.301,-1.329,z+h),(x+.301,-1.384,z+h),.017,n=8)
                    g.rod('bronze',(x+.301,-1.384,z+.939),(x+.301,-1.384,z+1.151),.015,n=8)


def school(g):
    for sign in (-1,1):
        for j in (5,9,13,17,21):
            x = sign*j
            for level in (4.677,8.719):
                for z in (level,level+3.211):
                    g.box('stone',x,-14.164,z,.431,.015,.047)
                for s in (-1,1):
                    g.box('joint',x+s*.162,-14.163,level+1.589,.009,.013,3.086)
        for z in (.727,5.167):
            for s in (-1,1):
                g.box('stone',3.49*sign,-23.625 if z<1 else -16.717,z+.218*s,.525,.024,.035)
        for k in range(26):
            y = -16.38-(k+.5)*.267
            h = 4.52*(26-k)/26
            for j in range(3):
                x = sign*(.491+j*1.063+.13*(-1)**k)
                g.box('joint',x,y,h,.006,.257,.003)
    for j in range(-20,21):
        x = j*.204
        g.rod('ridge',(x,-17.246,8.991),(x,-17.264,8.991),.022,.91,8)


def dorm(g, key):
    width, d = (45,6.24) if key in ('wu','xin') else (31.56,5.98)
    n = 15 if key=='wu' else (14 if key=='xin' else 10)
    units = 3 if key=='wu' else 2
    for i in range(units):
        x = width*((i+.5)/units-.5)
        for sign in (-1,1):
            u = x+sign*1.06
            for z in (.631,.891,2.721,2.861):
                g.box('stone',u,-d-.169,z,.353,.036,.037)
            g.box('joint',u+sign*.134,-d-.16,1.819,.015,.02,2.213)
        for j in range(3):
            for s in (-1,1):
                g.box('joint',x+s*(.442+.124*(j%2)),-d-.325*(j+.5),.16*(3-j),.008,.321,.003)
    for side in (-1,1):
        for i in range(n):
            x = width*((i+.5)/n-.5)
            for level in (.48,3.96):
                if side<0 and level==.48 and any(abs(x-width*((j+.5)/units-.5))<1.87 for j in range(units)):
                    continue
                g.box('joint',x,side*(d+.091),level+.786,1.248,.013,.008)
                for s in (-1,1):
                    g.box('stone',x+s*.457,side*(d+.035),level+.724,.084,.109,.098)
                    g.box('stone',x+s*.457,side*(d+.051),level+.75,.111,.121,.044)


def geometry(key):
    if key=='quads':
        layers = []
        for tag,turn in dict(sw=1,se=-1,jia=-1,bing=0,wu=1,xin=1).items():
            g = Parts()
            if tag in ('sw','se'):
                school(g)
            else:
                dorm(g,tag)
            layers.append((tag,g,'Asset '+tag,turn*pi/2,1))
        return layers
    g = Parts()
    function, col, angle, scale = {
        'hall': (auditorium,'03 Auditorium',0,1),
        'west': (west,'06 West joinery',0,51/56.96),
        'east': (lambda ob:arch(ob,False),'Asset east',-pi/2,1),
        'museum': (lambda ob:arch(ob,True),'Asset museum',pi,1)
    }[key]
    function(g)
    return [(key,g,col,angle,scale)]

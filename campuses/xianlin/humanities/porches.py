"""Individual entrances photographed around the humanities courts."""
from math import pi, sin, cos
from kit import uv0
from lettering import contour_mesh

SIGNS = {
    'archive':'南京大学档案馆','network':'信息化建设管理服务中心','foreign':'外国语学院',
    'society':'社会学院','letters':'文学院','journalism':'新闻传播学院','philosophy':'哲学系',
    'government':'政府管理学院','astronomy':'天文与空间科学学院','history':'历史学院',
    'management':'信息管理学院','kuang':'匡亚明学院',
}


def title(g,text,x,y,z,height,width,material='brass'):
    ob = g.letters(text,x,y,z,height,material,1.18)
    contour_mesh(ob.data,uv0)
    xs,ys = zip(*[v.co.xy for v in ob.data.vertices])
    ob.scale.x = width/(max(xs)-min(xs))
    ob.scale.y = height/(max(ys)-min(ys))
    u = x-(max(xs)+min(xs))*.5*ob.scale.x
    v = z-(max(ys)+min(ys))*.5*ob.scale.y
    ob.location = (*g.at(u,y),v)


def lantern(g, x, y, top):
    """Silk body, ribs, collars and the fringe below the finial."""
    levels = ((0,.09),(.20,.09),(.24,.17),(.27,.27),(.34,.378),
              (.48,.432),(.61,.386),(.70,.264),(.74,.147))
    rings = 24
    def at(i,z,r):
        a = i*2*pi/rings
        return x+cos(a)*r,y+sin(a)*r,top-z
    verts=[at(i,z,r) for z,r in levels for i in range(rings)]
    n = len(verts)
    faces=[tuple(range(rings)),tuple(reversed(range(n-rings,n)))]
    for j in range(1,len(levels)):
        for i in range(rings):
            a,b = j*rings+i,j*rings+(i+1)%rings
            faces.append((a,b,b-rings,a-rings))
            if i%2==0 and j>2:
                za,ra=levels[j-1]
                zb,rb=levels[j]
                g.rod('brass',at(i,za,ra+.003),at(i,zb,rb+.003),.012,5)
    g.add('lacquer',verts,faces)
    g.rod('brass',(x,y,top-.81),(x,y,top-.73),.25,18)
    g.rod('lacquer',(x,y,top-1.25),(x,y,top-.81),.105,12,.7)


def platform(g,w,risers,depth,family):
    step = .15
    h = step*risers
    width = w+1.6
    if family in ('archive','network'):
        width += 6.2
    d = .354
    g.box('paver',0,-depth/2,-.32,width,depth,.32+h)
    for j in range(risers):
        y = -depth-(j+.5)*d
        z = h-step*j
        g.box('ashlar',0,y,-.29,width,d-.002,.29+z)
        g.box('nickel',0,y-.108,z-.004,width-.02,.038,.005)
        if family=='archive' and j==4:
            g.box('paver',0,y-d*.5-.64,-.28,width,1.28,.28+z)
            depth += 1.28
    if family in ('philosophy','network','archive','government','foreign'):
        for side in (-1,1):
            x = side*(width/2-.09)
            g.box('gate',x,-depth/2,-.34,.22,depth,h+.62)
            g.slope('gate',x,-depth-risers*d/2,.24,.22,risers*d,h,.17)
            if family=='government' and side==-1:
                gx = x-1.02
                g.slope('paver',gx,-3.14,-.095,1.7,6.28,h,.18)
                for a in (-.81,.81):
                    for z in (.64,.99):
                        g.rod('aluminium',(gx+a,-6.28,z),(gx+a,0,z+h),.045)
                    for j in range(8):
                        t = j/7
                        g.rod('aluminium',(gx+a,(t-1)*6.28,h*t),(gx+a,(t-1)*6.28,h*t+1.),.041)
    return depth+risers*d


def screen(g,z,w,h,shade,body,metal):
    """Portal infill with metallic push bars and sidelights."""
    g.box('darkroom',0,2.01,z,w,.18,h)
    g.box('ashlar',0,1.1,z-.094,w,2.14,.12)
    for side in (-1,1):
        g.box('timber',side*w*.46,1.12,z,.47,1.96,h)
        g.box('warmroom',side*w*.29,1.75,z+1.04,w*.17,.09,1.17)
        for j in range(4):
            g.box('lamp',side*(j+.5)*w*.108,1.77,z+2.66,.62,.12,.056)
    g.box(shade,0,.19,z,w,.054,h)
    n = max(6,2*round(w/2.67))
    for i in range(n+1):
        g.box(metal,w*(i/n-.5),.139,z,.067,.094,h)
    for a in (.06,2.43,h-.06):
        g.box(metal,0,.11,z+a-.04,w,.11,.08)
    if h>4.25:
        g.box(metal,0,.09,z+3.46,w,.138,.09)
    for side in (-1,1):
        g.box(metal,side*.13,-.039,z+.68,.053,.143,1.01)
        g.box(body,side*(w*.5+.065),.091,z,.13,.68,h)
        g.box('brass',side*(w*.5-.53),.069,z+1.31,.44,.038,.23)


def tile_pitch(g,z,width,depth,drop,rows):
    """Two sloping planes around a horizontal ridge and projecting round tile ends."""
    for side in (-1,1):
        g.slope('tile',0,side*depth/4,z-drop*(side<0),width,depth/2,-drop*side,.155)
        for j in range(rows):
            x = width*((j+.5)/rows-.5)
            a,b = (x,0,z+.147),(x,side*(depth/2+.06),z-drop+.15)
            g.rod('slate',a,b,.177,8)
            g.rod('ash',b,(x,b[1]+side*.046,b[2]),.185,8)
        g.box('timber',0,side*depth*.484,z-drop-.073,width+.08,.17,.211)
    g.rod('slate',(-width*.52,0,z+.20),(width*.52,0,z+.20),.308,12)


def history_beams(g,w,z):
    for side in (-1,1):
        for y in (-.72,-4.52):
            x=side*(w*.5-.43)
            g.box('ashlar',x,y,z,.88,.88,.28)
            g.box('gate',x,y,z+.28,.64,.64,2.51)
            g.box('timber',x,y,z+2.79,.50,.50,3.54)
            for tier in range(3):
                g.box('timber',x,y,z+3.02+tier*.22,.87+.32*tier,.49,.22)
                g.box('oak',x,y,z+3.14+tier*.22,.44,1.22+tier*.29,.14)
        g.box('timber',side*(w/2-.44),-2.62,z+3.84,.51,5.29,.40)
        g.box('timber',side*(w/2-.44),-2.62,z+5.16,.49,5.04,.31)
        lantern(g,side*3.17,-5.05,z+3.98)
    for y in (-.72,-4.52):
        g.box('timber',0,y,z+3.72,w+1.18,.48,.51)
        g.box('timber',0,y,z+5.86,w+1.87,.44,.49)
    tile_pitch(g.turn(0,-2.69),z+4.86,w+.72,6,.75,60)
    tile_pitch(g.turn(0,-2.54),z+7.11,w+2.08,6.76,.98,68)
    g.box('timber',0,-4.91,z+3.14,4.51,.18,1.12)
    title(g,'历史学院',0,-5.033,z+3.67,.56,3.21)


def porch(g,key,w,n,h):
    """Local origin is at the midpoint of an entrance on its mapped footprint."""
    z = n*.15
    depth = {'history':5.7,'archive':4.01,'network':4.7,'government':3.63,
             'letters':2.16,'philosophy':2.28,'astronomy':2.81}.get(key,2.65)
    projection = platform(g,w,n,depth,key)
    sign = SIGNS[key]
    high = key in ('archive','society','government','history','philosophy','astronomy','letters','foreign')
    fit = h*2 if high else h
    gl = 'glass_shadow' if key!='society' else 'glass_sage'
    metal = 'rust' if key=='letters' else 'aluminium'
    screen(g,z,w,fit,gl,'gate',metal)
    if key=='archive':
        g.box('library_red',0,.038,z+2.65,w,.35,1.45)
        title(g,sign,0,-.171,z+3.34,.43,4.74,'nickel')
        g.box('aluminium',0,-1.74,z+6.41,w+1.09,4.21,.38)
        g.box('library_red',0,.05,z+6.82,w,.24,fit-6.82)
        title(g,'淮安楼',0,-3.894,z+7.24,.72,4.73,'nickel')
        for side in (-1,1):
            x=side*(w/2+.22)
            g.box('library_red',x,-1.46,z,.64,3.51,6.43)
            for i in range(4):
                for j in range(3):
                    g.box('brass',x-side*.33,-.54-i*.61,z+1.09+.51*j,.05,.49,.35)
        for x in range(-4,5,2):
            g.box('lamp',x,-2.7,z+6.38,.13,.13,.038)
    elif key=='network':
        for side in (-1,1):
            g.box('purple_red',side*(w*.5+.49),-1.74,z,1.02,4.13,h)
        g.box('steel',0,-1.78,z+h-.28,w+2.27,4.35,.31)
        for j in range(-4,5):
            if j==0: continue
            g.box('aluminium',j*1.04,-3.48,z,.19,.67,.96)
            g.box('darkmetal',j*1.04,-3.48,z+.96,.22,.62,.049)
        g.box('darkmetal',0,.004,z+2.52,w,.11,1.21)
        title(g,sign,0,-.088,z+3.05,.334,6.35,'nickel')
        title(g,'ITSC',-2.47,-.567,z+3*h-1.21,.91,3.52,'clay')
        title(g,sign,3.67,-.57,z+3*h-1.28,.51,7.92,'nickel')
    elif key in ('kuang','management','journalism'):
        g.box('steel',0,-1.18,z+3.66,w+1.05,3.10,.24)
        for i in range(15):
            g.box('aluminium',(i-7)*w/14,-1.27,z+3.62,.088,2.83,.068)
        for a in (-1,1):
            g.box('coolbrick',a*(w/2-.14),-1.03,z,.51,2.53,3.65)
        if key!='journalism':
            title(g,sign,0,-2.775,z+4.89,.85,w*.87,'nickel')
            small = 'KUANG YAMING HONORS SCHOOL' if key=='kuang' else 'SCHOOL OF INFORMATION MANAGEMENT'
            title(g,small,0,-2.776,z+4.16,.26,w*.91,'nickel')
            for u in (-2.5,2.5):
                lantern(g,u,-1.73,z+3.62)
    elif key=='astronomy':
        g.box('aluminium',0,-1.21,z+3.71,w*.81,2.97,.24)
        for j in range(-32,33):
            low = 4. if abs(j)<15 else 0.
            g.box('nickel',j*w/66,-.40,z+low,.086,.52,fit+1.21-low)
        title(g,sign,0,-.739,z+6.79,.72,11.4)
    elif key=='history':
        history_beams(g,w,z)
    else:
        pale = key=='letters'
        stone = 'limestone' if pale else 'gate'
        top = 7.48 if key in ('government','society') else 5.88
        header = 1.38 if key in ('philosophy','society','government') else 1.09
        g.box(stone,0,-.91,z+top-header,w+2.72,2.37,header)
        g.box('ashlar',0,-.942,z+top,w+2.93,2.48,.113)
        for side in (-1,1):
            x = side*(w*.5+.26)
            g.box(stone,x,-.89,z,1.48,2.42,top-header)
            g.box('limestone',x,-.89,z,1.71,2.49,.64)
            g.box('pewter',x,-.89,z+.64,1.68,2.43,.089)
            if key in ('society','government'):
                for j in range(3):
                    g.box('ashlar',x-side*(.72+.104*j),-1.93,z+top-header-.18*j-.22,
                          .16,.38,.24+.18*j)
            lantern(g,side*w*.26,-1.42,z+top-header)
        if pale:
            g.box('porcelain',0,-2.11,z+top-header+.05,6.01,.12,header-.10)
            tile_pitch(g.turn(0,-.96),z+top+.71,w+3.05,2.81,.47,69)
        if key=='government':
            for side in (-1,1):
                x = 3.75*side
                g.rod('gate',(x,-3.19,z),(x,-3.19,z+3.26),.54,18)
                s = g.turn(0,-1.66,side*pi/2)
                s.slope('timber',0,2.21,z+4.94,4.21,4.42,-1.82,.31)
                s.slope('limestone',0,2.21,z+5.25,4.43,4.42,-1.82,.12)
        width = {'letters':3.68,'philosophy':3.90,'government':8.44,'foreign':6.13}.get(key,6.16)
        title(g,sign,0,-2.221 if pale else -2.137,z+top-header*.5,.55 if pale else .74,width)
    return projection,fit

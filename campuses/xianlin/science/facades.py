"""Science campus facades. One linked vertical bay per style and occupancy preset."""
from math import pi
import lab_fronts
from kit import distance, edges, rings, simplify, lines
from facade import bay, glazing, light_room, rail, sill, plant_unit

# z=0 is each laboratory group's finished exterior level. Elevations are hypotheses.
FLOORS = {
    'environment': [0,4.6,8.7,12.65,16.6,20.55],
    'chemistry': [0,4.65,8.98,13.16,17.34,21.52,24.1],
    'atmosphere': [0,4.65,8.77,12.92,17.08,21.06],
    'life': [0,4.54,8.56,12.58,16.6,20.62],
    'medicine': [0,4.53,8.58,12.63,16.68,20.73],
    'engineering': [0,3.92,8.11,12.3,16.49,20.68,24.87]
}
GLASS = ['glass_blue','glass_sage','glass_blue','glass_shadow','glass_blue']


def column(g, style, heights, seed, inner):
    w = 3.6
    for k,(z,top) in enumerate(zip(heights,heights[1:])):
        h = top-z
        code = (seed*7+k*2+3)%17
        glass = GLASS[code%len(GLASS)]
        if style=='lab' and k==5:
            g.box('slate',0,.15,z,w,.32,h)
            g.box('steel',0,-.04,z+.35,.55,.10,h-.71)
            for j in range(8):
                g.box('aluminium',0,-.115,z+.4+j*.24,.61,.09,.049)
        elif style=='laboratory-tower':
            if k==0:
                g.box('brick',0,.19,z,w,.4,h)
                g.rod('basalt',(0,-.11,z),(0,-.11,top),.56,10)
            else:
                # Staggered alternating silver fins and vertical ribbon windows.
                for j in range(2):
                    x = (j-.5)*1.8 + (-.38 if k%2 else .38)
                    g.box('steel',x,.28,z,.95,.31,h)
                    g.box('aluminium' if j==0 else 'steel',x,-.004,z,.91,.19,h-.013)
                    g.box('aluminium',x+.46,-.13,z,.039,.29,h)
                    xx = x + (.9 if k%2 else -.9)
                    glazing(g,xx,.27,z+.13,.93,h-.24,glass,1,False,'steel')
                    g.box('darkmetal',xx,.22,z+.22,.90,.09,.76)
                    if (j+k+seed)%3==0:
                        for n in range(5):
                            g.box('steel',xx,.13,top-.38+n*.071,.88,.07,.034)
                light_room(g,0,.59,z,w-.02,h-.12,code)
        elif style=='tower-end':
            if k==0:
                g.box('brick',0,.24,z,w,.49,h)
            else:
                g.box('porcelain',-.35,.15,z,w-.70,.36,h)
                glazing(g,1.44,.27,z+.12,.72,h-.12,'glass_shadow',1)
                g.box('black',1.44,.62,z,.72,.05,h)
                for n in range(6):
                    g.box('ashlar',-.35,-.047,z+n*h/6,w-.70,.04,.02)
        elif style in ('brick','lab','clay'):
            red=style=='brick'
            if style=='lab' and k<2:
                glazing(g,0,.37,z,w,h,'glass_shadow',3,True,'steel')
                light_room(g,0,.58,z,w-.056,h-.17,code)
                g.box('graphite',-1.52,.03,z,.54,.84,h)
                g.box('basalt',0,-.06,z-.04,w,.22,.46)
            elif red:
                bay(g,0,z,w,h,code,'brick',.46,.18,.16,.33,glass=glass)
                for n in range(5):
                    g.box('clay',.03,-.029,z+.17*n,w-.05,.06,.018)
            else:
                bay(g,0,z,w,h,code,'clay',.79,.14,.18,.31,glass=glass,count=3)
                g.box('oxide',-1.49,-.34,z,.48,.82,h)
                g.box('clay',-1.49,-.775,z,.56,.102,h-.02)
                g.box('sandstone',0,-.245,top-.39,w,.59,.39)
                g.box('steel',0,-.36,z+.048,w,.52,.087)
                if style=='lab':
                    rail(g,.28,-.39,z+.05,w-.64,'steel',.93,2)
        elif style=='curtain':
            glazing(g,0,.062,z,w,h,glass,3,True,'steel')
            g.box('slate',0,.19,z,w,.12,.72)
            g.box('aluminium',0,.04,top-.19,w,.26,.19)
            light_room(g,0,.43,z,w-.04,h-.14,code)
        elif style=='weather':
            bay(g,0,z,w,h,code,'ash',.81,.18,.10,.42,glass=glass,count=3)
            g.box('limestone',0,-.035,top-.38,w,.47,.40)
            g.box('ashlar',-1.54,-.15,z,.28,.57,h-.41)
            g.box('aluminium',-1.54,-.47,z,.33,.084,h-.41)
            g.box('limestone',0,-.09,z,w,.48,.39)
            if k in (1,2):
                rail(g,.12,-.23,z+.22,w-.6,'aluminium',.90,2)
        elif style in ('bio','medical'):
            wall = 'sandstone' if style=='medical' else 'limestone'
            if inner:
                bay(g,0,z,w,h,code,'ashlar',.68,.16,.14,.33,glass=glass)
            else:
                bay(g,0,z,w,h,code,'slate',.75,.19,.12,.41,glass=glass,count=3)
                g.box(wall,0,-.18,top-.37,w,.74,.42)
                g.box(wall,0,-.14,z,w,.78,.39)
                g.box('ashlar',-1.54,-.022,z,.51,.57,h-.22)
                g.box('limestone',-1.64,-.37,z,.08,.18,h-.3)
                g.box('aluminium',0,-.59,top-.11,w,.1,.09)
        else:
            bay(g,0,z,w,h,code,'ashlar',.65,.19,.16,.34,glass=glass)
    g.box('ash',0,.11,heights[-1],w,.25,.71)
    g.box('aluminium',0,.11,heights[-1]+.71,w,.41,.082)


def describe(key,idx,length,mid,nx,ny,inner):
    """Select street-facing and internal elevations in the group's oriented frame."""
    x,y=mid
    if inner:
        return 'bio' if key=='life' else 'plain'
    if key=='engineering':
        return 'tower-end' if abs(nx)>.88 and abs(x)>59 else 'laboratory-tower'
    if key=='medicine':
        return 'medical'
    if key=='chemistry':
        if idx==6:
            return 'brick'
        if idx in (2,3,4,5,9):
            return 'curtain'
        return 'lab'
    if key=='atmosphere':
        return 'curtain' if idx==0 else 'weather'
    if key=='life':
        return 'brick' if idx in (4,5,6) else 'bio'
    return 'clay' if idx==0 and length>15 else 'plain'


def fronts(g,row,frame,key,idx,heights):
    for j,loop in enumerate(rings(row)):
        for a,b in edges(simplify(loop,.12)):
            length=distance(a,b)
            side=g.side(a,b)
            al,bl=frame.local(*a),frame.local(*b)
            x,y=frame.local(*side.at(length/2,0))
            nx,ny=(bl[1]-al[1])/length,(al[0]-bl[0])/length
            h=heights[-1]-heights[0]
            if length<2.95:
                if length>.01:
                    side.box('ashlar',length/2,.11,heights[0],length,.29,h+.8)
                continue
            if key=='environment' and idx==2:
                continue
            if key=='chemistry' and idx in (7,8):
                continue
            if not j and lab_fronts.frontage(g,row,a,b,length):
                continue
            style=describe(key,idx,length,(x,y),nx,ny,j)
            # The principal entrance bays have their own templates.
            portal = ((key=='chemistry' and idx==1 and ny<-.98 and y<-50)
                      or (key=='medicine' and idx==0 and nx<-.98 and x<-20)
                      or (key=='life' and idx==4 and nx<-.98 and x<-42)
                      or (key=='atmosphere' and idx==0 and nx<-.98 and x<-16))
            if portal:
                side.box('ashlar',length/2,.18,heights[-1],length,.39,.67)
                continue
            width=3.12 if style in ('bio','weather','laboratory-tower') else 3.67
            n=max(1,round(length/width))
            module=length/n
            for i in range(n):
                seed=(i+idx+j)%4
                name=f'sci_{style}_{heights[0]:.2f}_{heights[-1]:.2f}_{seed}_{int(j>0)}'
                side.repeat(name,lambda u:column(u,style,heights,seed,j),
                            (i+.5)*module,0,scale=module/3.6)


def roof(g,row,z,lab=False):
    for j,loop in enumerate(rings(row)):
        for a,b in edges(simplify(loop)):
            length=distance(a,b)
            if length<=.15:
                continue
            side=g.side(a,b)
            side.box('steel',length/2,.09,z+.75,length,.44,.09)
            if j or length<22 or row['id'] in ('r2534398','r9602132'):
                continue
            n=round(length/(6.1 if lab else 17.5))
            for k in range(1,n):
                x=k*length/n
                side.repeat('sci_roofplant',plant_unit,x,2.43,z)
                if lab:
                    side.repeat('sci_duct',duct,x,4.34,z)


def duct(g):
    g.box('steel',0,0,.1,1.04,.75,.74)
    g.rod('aluminium',(0,-.93,.91),(0,-.03,.91),.59,9)
    g.rod('aluminium',(0,0,.55),(0,0,2.68),.65,9)
    g.rod('steel',(0,0,2.51),(0,0,2.74),.76,9)
    g.rod('black',(0,0,2.70),(0,0,2.753),.58,9)

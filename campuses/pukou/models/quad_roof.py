"""Service strip, parapet, exhaust ducting and roof plant.

The rectangular strip and west equipment are visible from two sides.
Routing, contents, rust and access are interpreted, not field surveys.
"""
from math import pi,sin,cos
import humanities as h
from quad_skin import local,ring


def membrane(p):
    z=h.DECK
    for m,(l,r,a,b) in enumerate(ring()):
        p.block(l+.018,r-.018,a+.02,b-.02,z-.328,z,"quad_dry")
        count=round((r-l)/2.645)
        stacks=round((b-a)/2.509)
        w,d=(r-l)/count,(b-a)/stacks
        for i in range(count):
            for j in range(stacks):
                x,y=l+w*(i+.5),a+d*(j+.5)
                tone=(17*i+31*j+i*j+m)%3
                p.box(x,y,z,w-.026,d-.025,.017,"quad_floor"+str(tone))
                if (i*73+j*13+m)%9==2:
                    p.box(x-.345,y+.238,z+.009,.267,.55,.004,"quad_stain")
    # Slim cover at the four deck junctions.
    for left,right in ((0.,h.WEST),(h.EAST,h.LENGTH)):
        for y in (h.SOUTH,h.NORTH):
            p.box((left+right)*.5,y,z-.081,right-left,.147,.21,"quad_stain")


def well(p,q):
    a,b=8.526,13.465
    l,r=18.196,61.076
    z,u=h.DECK,h.APEX
    # Five sunken compartments with a low return on each side. The first
    # and last wells appear lighter. Their floor material is uncertain.
    for side in (a+.238,b-.238):
        p.block(l,r,side-.238,side+.238,z-.12,u-.021,"quad_ash")
        p.box((l+r)/2,side,u-.026,r-l+.065,.529,.084,"quad_trim")
        for i in range(1,45):
            q.box(l+(r-l)*i/45,side,u-.049,.011,.534,.079,"quad_grout")
    for i in range(6):
        x=l+.255+(r-l-.51)*i/5
        if 0<i<5:
            p.box(x,(a+b)/2,z+1.201,.313,b-a-.627,2.405,"quad_grout")
            p.box(x,(a+b)/2,z+2.426,.382,b-a-.677,.109,"quad_trim")
            for y in (a+.703,b-.701):
                p.box(x+.204,y,z+.795,.174,.312,1.622,"quad_dark")
        else:
            p.box(x,(a+b)/2,z+.168,.51,b-a-.644,.422,"quad_dry")
            p.box(x,a+.895,(u+z)/2,.51,.923,u-z,"quad_ash")
            p.box(x,b-1.415,(u+z)/2,.51,2.069,u-z,"quad_ash")
            p.box(x,a+2.063,u-.361,.51,1.644,.709,"quad_ash")
            p.box(x,(a+b)/2,u-.029,.532,b-a-.911,.086,"quad_trim")
            with q.at(x,(a+b)/2-.407,z,pi/2 if i else -pi/2):
                q.box(0.,.129,1.022,1.437,.105,2.046,"quad_dark")
                for dx in (-.671,.671):
                    q.box(dx,-.208,1.044,.081,.159,2.073,"quad_tin")
                q.box(0.,-.248,2.053,1.611,.483,.121,"quad_tin")
                q.box(.413,.041,1.07,.026,.082,.227,"quad_tin")
                for j in range(13):
                    q.box(0.,.043,.231+j*.029,.964,.066,.016,"quad_hinge")
                q.box(0.,-.447,.109,1.68,.53,.216,"quad_grout")
    for i in range(5):
        x=l+.255+(r-l-.51)*(i+.5)/5
        height=1.912 if i in (0,4) else .268
        p.box(x,(a+b)/2,z+height/2.,7.807,b-a-.847,height,
              "quad_floor1" if i in (0,4) else "quad_stain")
        for j in range(1,4):
            q.box(x-3.966+j*1.988,(a+b)/2,z+height+.007,.013,3.934,.014,"quad_stain")


def vents(p,q,n):
    for j in range(n):
        x=(j-(n-1)/2)*1.204
        for dx in (-.359,.359):
            p.box(x+dx,0,.105,.162,.751,.216,"quad_dark")
        p.box(x,0,.755,1.06,.578,1.173,"quad_trim")
        p.box(x,0,1.32,1.103,.618,.081,"quad_tin")
        for side in (-1,1):
            with q.at(x,side*.284,0,pi if side>0 else 0.):
                q.box(0.,-.012,.754,.878,.035,.879,"quad_mullion")
                for i in range(12):
                    q.box(0.,-.041,.352+i*.072,.871,.045,.026,"quad_grout")
        q.cyl(x,0,1.333,.263,.061,"quad_trim",16)
        q.cyl(x,0,1.391,.214,.006,"quad_grout",16)
    p.box(0.,.403,.477,n*1.205,.169,.169,"quad_dark")


def condenser(p,q):
    # The short end with split panels faces the north wall. A short plinth
    # and a pair of heat exchangers sit above the western galleries.
    for j in range(2):
        with p.at(0,j*2.037),q.at(0,j*2.037):
            p.box(0.,0.,.265,2.729,1.977,.157,"quad_dark")
            for x in (-1.176,1.176):
                p.box(x,0.,.133,.138,1.982,.274,"quad_dark")
            p.box(0.,0.,1.465,2.617,2.014,2.312,"quad_trim")
            p.box(0.,0.,2.638,2.734,2.097,.132,"quad_tin")
            for x in (-1.31,1.31):
                for y in (-.447,.491):
                    q.box(x,y,1.303,.057,.351,.412,"quad_hinge")
                    q.box(x*1.022,y,1.305,.023,.274,.316,"quad_dry")
                for y in (-.97,.011,.969):
                    q.box(x,y,1.452,.052,.033,2.231,"quad_grout")
                q.box(x,0,1.799,.059,1.984,.027,"quad_mullion")
            for x in (-.93,-.299,.316,.947):
                q.box(x,0.,2.713,.543,1.877,.033,"quad_trim")
    for x in (-.634,.589):
        for z in (.936,1.987):
            tint="quad_back" if x>0 or z>1.5 else "rear_rust"
            q.box(x,3.071,z,.966,.195,.731,tint)
            if x<0:
                q.box(x,3.172,z,.663,.222,.493,"quad_grout")
            else:
                for k in range(6):q.box(x,3.183,z-.286+.116*k,.855,.048,.024,"quad_hinge")
            for dx in (-.441,.441):
                q.box(x+dx,3.171,z,.062,.099,.743,"quad_tin")
    q.box(.282,3.364,1.572,2.244,.816,.122,"quad_tin")
    for x in (-.728,.989):
        q.box(x,3.135,1.432,.062,.187,2.205,"quad_tin")
    for i in range(8):
        q.box(.333,3.223,.418+i*.278,.84,.058,.059,"quad_mullion")
    p.box(-1.676,0.,1.153,.781,1.425,1.643,"quad_tin")
    q.box(-1.996,-.04,1.722,.687,1.134,.199,"rear_rust")


def duct(p,q,x,y,length,width,angle):
    with p.at(x,y,h.DECK,angle),q.at(x,y,h.DECK,angle):
        p.box(length/2,0.,.671,length,width,.629,"quad_tin")
        n=max(1,round(length/1.143))
        for i in range(n):
            off=length*(i+.5)/n
            q.box(off,0.,.989,length/n-.019,width-.033,.014,
                  ("rear_rust","rear_damp","rear_rain","quad_stain","quad_grout")[(7*i+n)%5])
            for k in range(5):
                d=(.5-.032*((7*k+11*i)%33))*width
                q.box(off+sin(k+i)*.071,d,1.002,
                      length*(.33+.39*sin(k-i)**2)/n,width*(.041+.141*abs(cos(k-i))),
                      .012+.001*k,"rear_rust" if (i+k)%3 else "quad_dry")
            q.box(i*length/n,0.,.677,.05,width+.074,.703,"quad_grout")
            if i%2==0:
                p.box(off,0.,.337,.113,width+.147,.064,"quad_hinge")
                for b in (-1,1):
                    p.box(off,b*width*.354,.17,.073,.082,.333,"quad_dark")


def build(c):
    with local(c,"deck") as p,local(c,"plant_detail",1) as q:
        membrane(p)
        well(p,q)
        z=h.DECK
        for x,y,angle,n in ((69.22,32.25,0.,4),(69.22,34.12,0.,4),
                              (33.71,4.695,0.,11),(5.419,42.296,0.,7)):
            with p.at(x,y,z,angle),q.at(x,y,z,angle):vents(p,q,n)
        for x,y,w,d in ((70.46,38.864,3.076,2.961),(12.057,38.092,2.88,3.173)):
            p.box(x,y,z+.162,w-.682,d-.537,.331,"quad_dark")
            p.box(x,y,z+.372,w,d,.183,"quad_tin")
            for i in range(1,10):
                q.box(x,y+(i/10-.5)*d,z+.466,w-.037,.027,.028,"quad_mullion")
        with p.at(12.942,18.053,z),q.at(12.942,18.053,z):condenser(p,q)
        for coords in ((3.68,18.414,7.661,1.476,0.),(4.391,19.076,3.17,1.464,pi/2),
                       (11.681,20.758,3.485,1.362,0.),(14.612,20.15,6.78,1.143,-pi/2),
                       (15.17,13.925,11.991,1.274,pi),(11.808,20.476,8.142,1.103,pi)):
            duct(p,q,*coords)
        for y in (34.14,34.59):
            q.box(9.77,y,z+.174,15.493,.192,.343,"quad_tin")
        for i in range(11):
            q.box(2.171+1.335*i,34.3,z+.136,.133,1.11,.307,"quad_hinge")

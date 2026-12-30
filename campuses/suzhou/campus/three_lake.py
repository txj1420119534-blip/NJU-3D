"""14, towers C and D. C has a folded return, D encloses a light well."""
from math import pi,cos,sin
from geometry import rect
from facade import glazed,local
from three_frame import (part,N,P,Q,Z,F,I,J,M,RN,RECESS,RED,RIDGE,OFF,DROP,RETURN,point)
from three import roof,face,cover,FLOOR


def letter(p,x,y,z,d=False):
    # Plain geometric wayfinding, no institution marks.
    if d:
        p.box('lab_lip',x-.546,y,z,.234,.17,1.672)
    start,end=(pi/2.,-pi/2.) if d else (pi*.231,pi*1.769)
    radius=.717
    for i in range(21):
        def at(t):
            a=start+(end-start)*t/21
            return x+radius*cos(a),y,z+radius*sin(a)
        p.beam('lab_lip',at(i),at(i+1),.173,.213)
    if d:
        for j in (-1,1):
            p.box('lab_lip',x-.3,y,z+j*radius,.62,.162,.223)


def fold(s,p):
    cover(s,p,I,0.,J,N)
    p.slab('base',I,0.,J,N,-.186,0.)
    p.slab('lab_red',I,0.,J,N,0.,RED-DROP-.992)
    eaves=[RED,RED-DROP,RED-DROP,RED]
    p.inclined('lab_pink',[(I,-OFF),(J,-OFF),(J,N),(I,N)],eaves,.519)
    for y in (-OFF,N-.19):
        p.slab('lab_rose',I,y,J,y+.181,3.53,RED-DROP-.312)
        p.inclined('lab_rose',[(I,y),(J,y),(J,y+.212),(I,y+.212)],
                   [h-.357 for h in eaves],4.091)
    letter(p,I+6.194,-OFF-.147,23.632)
    p.slab('charcoal',I,-.641,J,-.067,.053,3.795)
    glazed(p,(I,-.708),(J,-.708),.058,3.672,.881,'lab_blue','lab_screen',cross=0)
    for j in range(9):
        lo=j*N/9.
        p.slab('lab_rose',J,lo,J+.492,lo+.384,.058,RED-DROP-.762)
        p.slab('lab_base',I,lo,I+.482,lo+.411,20.113,RED-.376)
        for k in range(5):
            h=5.131+k*4.58
            p.slab('lab_pink',J,lo+.123,J+.514,lo+N/9.,h-.872,h-.106)
            glazed(p,(J+.031,lo+.42),(J+.031,lo+N/9.),h-3.416,h-.771,
                   1.53,('lab_blue','jade','lab_blue'),'lab_red',cross=0)
            for i in range(4):
                p.box('lab_red',J+.216,lo+1.128+2.991*i,h-2.18,.489,.162,2.61)


def tower(s):
    p=part(s,'research_3_c','C 座 · 折面山墙')
    cover(s,p,P,RECESS,I,N)
    p.slab('base',P,RECESS,Q,N,-.182,0.)
    p.slab('inside',P+.53,RECESS+.724,I-.113,N-.639,FLOOR,F-.361)
    floor=[FLOOR,5.354,10.163,14.885,19.736,F]
    for j,(lo,hi) in enumerate(zip(floor,floor[1:])):
        face(p,(P,RECESS),(M,RECESS),lo,hi,j==0)
        face(p,(M,N),(P,N),lo,hi,j==0)
        face(p,(P,N),(P,RECESS),lo,hi,j==0)
        p.slab('lab_lip',P,RECESS,M,N,hi-.379,hi)
        for x in (P,RN,RN+4.911,RN+9.923,Q-.229,M-.148):
            p.box('ivory',x,RECESS-.16,(lo+hi)/2,.311,.447,hi-lo)
        if j:
            for i in range(3):
                p.slab('lab_screen',P,RECESS-.55,Q,RECESS-.28,lo+1.2+i*.509,lo+1.334+i*.509)
    p.slab('slate',P+.257,RECESS+.437,Q-.351,N-.31,F,F+.055)
    p.slab('alloy',RN,RECESS,Q,RECESS+.281,F-.223,F)
    p.slab('alloy',Q,RECESS,M,RECESS+.281,F-.223,F)
    roof(p,P,RIDGE,Q,N-RETURN,F,Z,32,True)
    fold(s,p)


# V125 roof edges projected onto the plan of M2. Lift and rear heights
# remain especially uncertain where D masks the line of the lakeshore.
PADS=[(144.91,15.43,164.06,32.12,18.263),
      (165.74,15.147,177.331,28.199,21.233),
      (143.036,32.35,155.029,72.21,17.859),
      (165.21,28.427,178.544,72.317,18.192),
      (155.299,59.267,164.972,72.292,17.91),
      (143.597,76.38,156.03,92.271,18.049),
      (158.81,72.833,177.931,80.94,16.983)]
DECK=6.24
BRIDGE=56.27


def cluster(s):
    p=part(s,'research_3_d','D 座 · 方院与水边配楼')
    for i,(x,y,u,v,h) in enumerate(PADS):
        cover(s,p,x,y,u,v)
        p.slab('base',x,y,u,v,-.173,.533)
        p.slab('lab_red',x+.154,y+.167,u-.249,v-.173,.316,h-.283)
        p.slab('lab_rose',x,y,u,v,h-.504,h)
        p.slab('lab_base',x+.288,y+.411,u-.411,v-.331,h,h+.029)
        p.slab('lab_pink',x+.498,y+.591,u-.558,v-.579,h+.021,h+.042)
        for j,(a,b) in enumerate([((x,y),(u,y)),((u,y),(u,v)),((u,v),(x,v)),((x,v),(x,y))]):
            d=((a[0]-b[0])**2+(a[1]-b[1])**2)**.5
            p.wall('lab_rose',a,b,h-.867,h-.039,.167)
            if i==1 and j==0:
                p.wall('lab_rose',a,b,4.284,h,.228)
                letter(p,x+1.411,y-.233,h-1.641,True)
            elif i==0 and j==0:
                p.wall('lab_base',a,b,FLOOR,h-.321,.132)
                for lo,hi in [(FLOOR,5.021),(6.349,h-1.119)]:
                    glazed(p,local(a,b,.817,.141),local(a,b,d-.876,.141),lo,hi,
                           1.319,('lab_blue','ink','vision'),'lab_red',cross=0)
                p.wall('lab_rose',a,b,5.559,6.337,1.022)
                p.wall('lab_rose',a,b,h-1.217,h-.177,.691)
            else:
                for j in range(3):
                    lo=.291+j*(h-.74)/3
                    hi=.279+(j+1)*(h-.74)/3
                    a1=local(a,b,.302,.057)
                    b1=local(a,b,d-.271,.057)
                    glazed(p,a1,b1,lo+.736,hi-1.211,1.322,('lab_blue','jade','ink'),
                           'lab_red',cross=0)
                    p.wall('lab_rose',a,b,hi-1.269,hi+.138,.346)
                    p.wall('lab_pink',a,b,hi-.218,hi-.069,.441)
            for k in (0.,d):
                p.box('lab_rose',*local(a,b,k),h/2.,.586,.584,h)
        if i in (2,3,5):
            p.box('lab_red',x+4.56,v-4.628,h+.727,6.558,5.631,1.411)
            p.box('lab_pink',x+4.56,v-4.628,h+1.436,6.693,5.783,.135)
    # Two in-court links and one elevated bridge over the lake approach.
    for a,b,c,d,z in [(155.016,40.572,165.38,45.612,DECK),
                      (149.681,72.2,153.97,76.6,DECK),(J,BRIDGE-1.946,143.1,BRIDGE+1.946,DECK)]:
        p.slab('lab_red',a,b,c,d,z-.611,z)
        p.slab('lab_rose',a,b,c,d,z+3.332,z+3.703)
        for y in (b,d):
            glazed(p,(a,y),(c,y),z,z+3.446,1.322,'jade','lab_red',cross=0)
            p.box('lab_pink',(c+a)*.5,y,z+.31,c-a,.126,.626)


def build(s):
    tower(s)
    cluster(s)

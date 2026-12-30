"""14, towers C and D. C has a folded return, D encloses a light well."""
from math import pi,cos,sin
from facade import glazed,local
from three_frame import (part,N,P,Q,Z,F,I,J,M,RN,RECESS,RED,RIDGE,OFF,DROP,RETURN)
from lize_frame import PADS,RETURN_D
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


# G07 resolves a roof return over an open ground arcade. The deep,
# stepped bays cut the row of fins. They are not a second flat screen.
SILL=6.318
EXIT=5.083
BOTTOM=FLOOR
PAIRS=(SILL,10.781,15.182,19.691,RED-DROP-.43)
STRIDE=(N+OFF-2*1.443)/36
START=1.443-OFF


def fins(p):
    def slot(j):return START+j*STRIDE
    glazing=('lab_blue','jade','vision','lab_blue','ink')
    for storey,(lo,hi) in enumerate(zip(PAIRS,PAIRS[1:])):
        cut=6 if storey in (0,3) else 4
        end=10 if storey in (0,3) else 9
        # The reveals are deep enough for the shadows to change with viewpoint.
        bays=[(0,cut,False),(cut,end,True),(end,36-end,False),
              (36-end,36-cut,True),(36-cut,36,False)]
        for a,b,cavity in bays:
            y=slot(a)
            u=slot(b)
            depth=J-3.116 if cavity else J-.861
            glazed(p,(depth,y),(depth,u),lo+.028,hi-.536,1.221,glazing,
                   'iron',splits=(b-a)*3,mull=.078,cross=0)
            p.slab('lab_base' if cavity else 'lab_screen',depth-.078,y,
                   J-.208 if not cavity else depth+.323,u,hi-.641,hi-.031)
            p.slab('lab_base' if cavity else 'lab_lip',depth-.303,y,
                   J-.228 if not cavity else J+.415,u,lo-.255,lo+.075)
            if cavity:
                for t in (y,u):
                    p.box('lab_rose',J-1.415,t,(hi+lo)/2,3.821,.386,hi-lo+.28)
                for h in (lo,hi):
                    p.slab('lab_rose',depth,y,J+.487,u,h-.259,h+.186)
                    p.box('lab_pink',J+.447,(u+y)/2,h+.175,.134,u-y,.085)
                p.slab('ink',J+.29,y+.129,J+.392,u-.133,lo+.173,lo+1.277)
                p.slab('iron',J+.218,y,J+.445,u,lo+1.255,lo+1.345)
                for i in range((b-a)*2+1):
                    p.box('iron',J+.359,y+STRIDE*i/2,lo+.718,.063,.067,1.12)
            else:
                for i in range(a,b+1):
                    t=slot(i)
                    if i in (cut,end,36-cut,36-end):continue
                    p.box('lab_lip',J-.312,t,(lo+hi)*.5,1.387,.496,hi-lo+.079)
                    p.box('lab_screen',J+.395,t+.186,(lo+hi)*.5,.067,.151,hi-lo+.053)
                for i in range(a,b):
                    for j in (1,2):
                        t=slot(i)+j*STRIDE/3
                        p.box('lab_screen',J-.581,t,(lo+hi)*.5,.517,.074,hi-lo+.046)


def fold(s,p):
    cover(s,p,I,0.,J,N)
    p.slab('base',I,0.,J,N,-.186,0.)
    p.slab('stone',I,0.,J,N,-.047,BOTTOM)
    p.slab('inside',I,0.,J-3.568,N,BOTTOM,RED-DROP-.365)
    p.slab('lab_base',J-3.516,-OFF,J,N,EXIT,SILL-.129)
    p.slab('lab_rose',J-.422,-OFF,J+.512,N,EXIT,SILL)
    # C's projecting canopy, with actual pitch and a folded soffit.
    eaves=[RED,RED-DROP,RED-DROP,RED]
    p.inclined('lab_pink',[(I,-OFF),(J,-OFF),(J,N),(I,N)],eaves,.519)
    for k in range(1,49):
        y=-OFF+(N+OFF)*k/49.
        p.beam('lab_rose',(I,y,RED+.007),(J,y,RED-DROP+.007),.044,.036)
    for y in (-OFF,N-1.456):
        p.slab('lab_rose',I,y,J+.321,y+1.451,EXIT-.027,RED-DROP-.312)
        p.inclined('lab_rose',[(I,y),(J,y),(J,y+1.454),(I,y+1.454)],
                   [h-.357 for h in eaves],4.091)
    letter(p,I+6.194,-OFF-.147,23.632)
    glazed(p,(I,-.208),(J-3.454,-.208),BOTTOM,EXIT,.881,'lab_blue','lab_screen',cross=0)
    glazed(p,(I,N+.208),(J-3.454,N+.208),BOTTOM,EXIT,.881,'lab_blue','lab_screen',cross=0)
    glazed(p,(J-3.484,0.),(J-3.484,N),BOTTOM,EXIT,1.303,
           ('vision','jade','ink','lab_blue'),'iron',cross=1)
    for y in (1.122,10.451,19.78,29.11,38.45,47.76,57.093,66.429,75.76,
              85.091,94.419,103.746,N-.52):
        p.box('lab_red',J-.095,y,EXIT/2,.546,.551,EXIT)
        p.box('lab_base',J-.095,y,.254,.738,.677,.508)
        p.box('lab_lip',J-1.975,y,4.957,.335,.974,.117)
    fins(p)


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


# Six distinct roof plates in front of C, from G07 and V125.
# The southern folded wall (letter D) returns behind the recessed gallery.
DECK=6.24
BRIDGE=56.27
COLORS=('ink','lab_blue','vision','lab_blue','jade','lab_blue')
LOW=.138


def cap(p,x,y,u,v,h,split=None):
    edges=(y,split,v) if split else (y,v)
    for a,b in zip(edges,edges[1:]):
        p.slab('lab_rose',x,a,u,b,h-.437,h)
    p.slab('lab_pink',x+.214,y+.215,u-.287,v-.246,h-.057,h+.013)
    p.slab('marl',x+.331,y+.357,u-.369,v-.391,h-.019,h+.051)
    for a,b in [((x,y),(u,y)),((u,y),(u,v)),((u,v),(x,v)),((x,v),(x,y))]:
        p.wall('lab_base',a,b,h-.319,h-.194,.124)
        p.wall('lab_rose',a,b,h-.193,h+.181,.145)
        p.wall('lab_pink',a,b,h+.152,h+.211,.216)
    if split:
        p.wall('lab_rose',(x,split),(u,split),h,h+.172,.153)
    # Metal room dividers and a small service strip on the roof.
    for i in range(3):
        a=x+.978+i*1.181
        p.box('lab_screen',a,v-1.379,h+.327,.833,1.473,.602)
        p.box('alloy',a,v-1.379,h+.652,.858,1.492,.082)
        p.cylinder('iron',a,v-1.278,h+.687,h+.744,.316,9)


def window(p,a,b,lo,hi,off=.0,second=False):
    from math import dist
    d=dist(a,b)
    def at(x,z):return local(a,b,x,z)
    x=at(.168,off)
    y=at(d-.168,off)
    glazed(p,x,y,lo,hi,1.457,COLORS,'charcoal',mull=.083,cross=1 if second else 0)
    for h in (lo,hi-.278):
        p.wall('lab_base',a,b,h-.068,h+.297,.327)
        p.wall('lab_rose',a,b,h+.224,h+.354,.381)
    p.wall('lab_red',a,at(.328,0.),lo,hi,.431)
    p.wall('lab_red',at(d-.328,0.),b,lo,hi,.431)


def rail(p,a,b,z):
    from math import dist
    p.wall('ink',a,b,z+.032,z+1.106,.082)
    p.wall('charcoal',a,b,z+1.05,z+1.196,.156)
    n=round(dist(a,b)/1.426)
    for i in range(n+1):
        x,y=local(a,b,dist(a,b)*i/n)
        p.box('iron',x,y,z+.553,.081,.083,1.124)


def balcony(p,x,y,u,v,h,northern):
    """Upper light boxes, carved in plan as well as elevation."""
    a=u-2.628
    p.slab('lab_rose',x,y,u,v,DECK-.533,DECK)
    p.slab('lab_base',u-.118,y,u+.038,v,DECK-.422,DECK-.271)
    p.slab('charcoal',x+.287,y+.374,a-.314,v-.343,DECK,h-.348)
    if northern:
        cut=y+13.003
        p.slab('lab_rose',x,y,u,v,LOW-.229,LOW)
        p.slab('lab_red',x,y,a-.638,v,LOW,DECK-.32)
        window(p,(a,y),(a,cut),LOW,DECK-.311,.032)
        p.slab('lab_rose',a-.191,y,u,y+3.276,LOW,DECK)
        p.slab('lab_red',a-.127,cut,u-.326,v,LOW,DECK)
        p.slab('lab_pink',u-.449,cut,u-.198,v,LOW,1.134)
        for i in range(6):
            b=cut+i*(v-cut)/6
            p.slab('lab_rose',u-.326,b,u-.262,b+.114,1.13,DECK-.569)
        p.box('marl',u-.171,v-2.093,3.212,.213,2.149,2.348)
        p.box('ink',u-.044,v-2.093,3.212,.148,1.943,2.136)
        rail(p,(u-.165,y+6.357),(u-.165,cut-.211),LOW)
        p.box('lab_base',u-1.216,cut,DECK+2.73,2.38,.603,5.497)
        p.box('lab_rose',u-.214,cut,DECK+3.985,.821,.517,5.152)
        rail(p,(u-.142,y+2.149),(u-.142,y+6.997),DECK)
        rail(p,(u-.142,cut-2.331),(u-.142,cut+1.256),DECK)
    else:
        p.slab('lab_red',x,y,a-.638,v,LOW,DECK-.32)
        window(p,(a,y),(a,v),LOW,DECK-.312,.032)
        p.slab('lab_rose',a-.287,v-4.029,u,v,DECK,h-.161)
        rail(p,(u-.184,y-2.947),(u-.184,y+3.128),DECK)
        rail(p,(u-.184,v-6.176),(u-.184,v-2.528),LOW)
    window(p,(a,y),(a,v),DECK,h-.153,.062,True)
    for i in (y+.241,v-.241):
        p.slab('lab_rose',a-.321,i-.226,u,i+.226,DECK-.33,h)
        p.box('lab_pink',u-.121,i,DECK*.5,.264,.417,DECK)
    for i in range(8):
        b=y+.435+i*(v-y-.811)/7
        p.box('alloy',u-1.124,b,h-.521,2.223,.123,.197)
    p.slab('lab_pink',u-.129,y,u+.076,v,DECK-.178,DECK+.062)
    p.slab('lab_pink',u-.129,y,u+.076,v,h-.182,h-.025)


def wing(p,i,x,y,u,v,h):
    # Side and courtyard walls. A continuous shadow line at the shared slab.
    p.slab('base',x,y,u,v,-.544,LOW)
    if i not in (1,2):
        p.slab('inside',x+.39,y+.433,u-1.022,v-.396,LOW,h-.267)
        p.slab('lab_rose',x,y,u,v,DECK-.512,DECK)
    for j,(a,b) in enumerate([((x,y),(u,y)),((u,y),(u,v)),((u,v),(x,v)),((x,v),(x,y))]):
        if i in (1,2,3) and j==1:continue
        if i==1 and j==0:
            by=y+RETURN_D
            front=y-3.257
            p.slab('lab_rose',x,y,u-3.224,y+.228,LOW,h-.324)
            p.slab('lab_rose',x,by-.086,u-3.167,by+.264,LOW,h)
            # The stair head and the lower cantilever each have their own
            # offset in G07. Carry the handrail all the way to the jamb.
            p.slab('lab_rose',x,front,u,y+.019,DECK-.54,DECK)
            p.slab('lab_rose',x,front,u-1.494,y+.163,LOW,h-.711)
            p.slab('lab_red',x-.237,front-.15,u-2.311,y+.188,h-.837,h+1.575)
            p.slab('lab_pink',x-.376,front-.258,u-1.914,y+.279,h+1.458,h+1.837)
            p.slab('alloy',x+.352,front+.046,u-2.357,y-.391,h+1.801,h+1.872)
            letter(p,x+1.337,front-.412,h+.254,True)
            # The darker recess below and to the right of the letter is
            # visible from the south, behind the cheek of the upper gallery.
            a,b=x+5.172,u-.281
            p.slab('lab_base',a-.268,front-.874,b+.123,front+.019,7.041,7.463)
            p.slab('lab_base',a-.268,front-.874,b+.123,front+.019,9.741,10.118)
            p.slab('lab_red',a-.268,front-.874,a,front+.019,7.39,9.798)
            glazed(p,(a,front-.152),(b,front-.152),7.436,9.794,1.013,
                   'ink','charcoal',mull=.078,cross=0)
            p.slab('lab_red',x+.86,front-.458,x+4.756,front,3.184,3.613)
            glazed(p,(x+1.073,front-.243),(x+4.64,front-.243),LOW,3.233,
                   1.16,'lab_blue','lab_base',cross=0)
            for l in range(1,11):
                p.box('lab_base',x+.059+.651*l,front-.011,5.186,.017,.038,3.023)
            for j in (front+.221,y-.195):
                p.slab('lab_red',u-2.186,j-.154,u,j+.154,.045,h+1.543)
            for z,b in [(LOW,DECK-.13),(DECK,h+1.11)]:
                window(p,(u-1.404,front+.181),(u-1.404,y-.168),z,b,-.019)
            p.slab('lab_base',u-2.338,front,u,y,h-2.168,h-1.737)
            p.slab('lab_base',u-2.338,front,u,y,h+1.286,h+1.631)
            rail(p,(u-.06,front+.16),(u-.06,y-.131),h-1.735)
            for a1,b1 in [(front+.814,y-.934),(y+.361,by-.482)]:
                p.slab('lab_base',u-2.527,a1,u-1.304,b1,LOW-.041,LOW+.012)
            continue
        if i==4 and j!=3:
            p.wall('lab_rose',a,b,LOW,h-.119,.461)
            p.wall('lab_pink',a,b,h-1.081,h-.597,.531)
            if j==1:
                p.box('ink',u+.239,y+.983,DECK+1.327,.211,1.327,2.666)
            continue
        for l,r in [(LOW,DECK-.277),(DECK,h-.21)]:window(p,a,b,l,r,-.106,r>DECK)
    if i in (1,2):
        balcony(p,x,y,u,v,h,i==2)
    if i==3:
        p.slab('lab_red',u-1.264,y,u-.146,v-1.836,LOW,DECK)
        window(p,(u-1.256,v-1.839),(u-1.256,v),LOW,DECK)
        p.slab('lab_rose',u-1.384,y,u,v,DECK-.161,h)
        for k in range(6):
            p.box('lab_red',u+.014,y+(v-y)*(k+.5)/6,(DECK+h)/2,.061,.047,h-DECK)
        for k in range(1,4):
            p.box('lab_red',u+.016,(y+v)/2,DECK+(h-DECK)*k/4,.051,v-y,.035)
    cap(p,x,y,u,v,h,y+RETURN_D if i==1 else None)


def crossing(p):
    # The dark slit in the east elevation has a full-height curtain wall.
    # Keep an actual passage underneath the transverse corridor from C.
    x,y,u,v=143.691,49.046,176.588,58.978
    p.slab('step',x,y,u,v,-.183,.052)
    for i in (50.293,57.691):
        for j in (144.315,150.783,158.574,166.644,174.631):
            p.box('lab_base',j,i,DECK/2,.416,.417,DECK)
        p.box('lab_rose',(x+u)/2,i,5.321,u-x,.633,.761)
    for a,b in [((x,y),(u,y)),((u,v),(x,v)),((x,v),(x,y))]:
        window(p,a,b,DECK,13.128,-.085,True)
    p.slab('lab_base',x,y,u,v,DECK-.681,DECK)
    p.slab('lab_red',x+.751,y+.434,u-1.834,v-.453,DECK,12.995)
    p.slab('lab_blue',x+.136,y,u,v,12.743,13.021)
    window(p,(u,y),(u,v),.05,13.142,.016,True)
    for h in (4.861,9.093):
        p.box('lab_blue',u+.093,(y+v)/2,h,.075,v-y,.428)
    for a,b,k,w in [
            (J,BRIDGE-1.946,x+.288,BRIDGE+1.946),
            (155.014,76.952,168.337,81.034),
            (147.723,82.114,152.262,90.424)]:
        p.slab('lab_base',a,b,k,w,DECK-.572,DECK)
        p.slab('lab_rose',a,b,k,w,DECK+3.332,DECK+3.703)
        edges=[((a,b),(k,b)),((k,w),(a,w))] if k-a>w-b else [((k,b),(k,w)),((a,w),(a,b))]
        for i,j in edges:
            glazed(p,i,j,DECK,DECK+3.446,1.322,'jade','lab_red',cross=0)
            p.wall('lab_pink',i,j,DECK,DECK+.499,.195)
    # North connector. The high, square end room stands behind it.
    p.slab('lab_rose',155.126,81.054,178.018,85.695,DECK-.51,DECK)
    p.slab('lab_blue',155.127,81.058,177.562,85.703,DECK,12.922)
    p.slab('lab_rose',155.124,81.051,178.02,85.712,12.913,13.12)
    window(p,(177.375,81.187),(177.375,85.782),.052,12.981,.142)
    p.slab('lab_rose',156.821,59.565,166.368,60.072,DECK,12.847)
    p.slab('lab_base',158.802,59.829,164.629,65.524,8.761,9.171)
    for k in range(6):
        p.box('alloy',157.931+k*1.445,60.519,12.621,.086,1.158,.101)


def cluster(s):
    p=part(s,'research_3_d','D 座 · 方院与水边配楼')
    for i,pad in enumerate(PADS):
        cover(s,p,*pad[:4])
        wing(p,i,*pad)
    cover(s,p,143.015,48.52,178.6,89.935)
    crossing(p)


def build(s):
    tower(s)
    cluster(s)

"""A and B of the science building, south of the planted crossing.

External dimensions follow the two maps and V195. The height of the northern
half of A, number of concealed low floors and circulation are estimates.
"""
from geometry import rect
from facade import glazed
from research import shade_bank
from tech import Wall,part,ribbons,ground

SOUTH=(-69.036919,69.725437,-71.429046,-72.511871,
       53.679,55.104051,53.937657,53.191651,
       22.599637,5.092643,.998998,.340464,
       41.513320,3.376571,.926543,.683797)
A0,B1,AY,BY,AD,BD,AW,BW=SOUTH[:8]
A1=A0+AW
B0=B1-BW
AX=(A0+A1)*.5
BX=(B0+B1)*.5
HA,PA,TA,GA,HB,PB,TB,GB=SOUTH[8:]
FLOOR_A=HA-3*PA
FLOOR_B=HB-10*PB


def skin(w,face,a):
    H,h,t,g,n=(HA,PA,TA,GA,3) if a else (HB,PB,TB,GB,10)
    pitch=w.length/(19 if a else 16)
    for r in range(n):
        first,last=0,(18 if a else 15)
        # B has an unshifted, narrower course. Its corner box turns onto
        # the side in the long-lens view.
        if not a:
            if face=='S' and r in (2,3):last=11
            if face=='E' and r in (2,3):first=3
        z=H-r*h
        lo=z-h
        start=0. if first==0 else pitch*(g+first-.17)
        end=pitch*(g+last-.17) if last==11 else w.length
        w.band('inside',start,end,lo,z,-.727,-.562)
        back=start
        for j in range(first,last):
            L=pitch*(j+g)
            B=L+pitch*(.662 if a else .63)
            if a:
                panel='carbon'
                accent=face in 'SN' and j>=13
            else:
                panel='titanium' if face in 'SW' else 'lightbrick'
                accent=face=='E' and j<(5 if r>=5 else 2)
            # The outer plates mask a deep reveal. High-contrast edges and
            # a sloped return can be edited independently of the glass.
            w.band(panel,back,L,lo+.016,z-.013,-.594,-.012)
            w.band('cherry' if accent else panel,L,B,z-t,z,-.58,0.)
            w.band('scarlet',L-.03,L,lo+.224,z-t,-.51,.0)
            w.band('cherry',L-.093,L,lo+.218,z-t,-.182,.068)
            w.band('iron',B-.048,B,lo+.224,z-t,-.537,-.067)
            sill=lo+h*.165
            w.fold('cherry',L,B,sill-.051,lo+.197,-.523,.037,sill,lo+.247)
            w.fold(panel,L,B,lo+.011,lo+.011,-.573,-.021,sill-.035,lo+.213)
            pane=('vision','graphite','vision','jade','vision','sky','vision')[(r*3+j)%7]
            w.band(pane,L,B,lo+.209,z-t+.051,-.567,-.472)
            w.band('iron',L,B,z-t-.091,z-t+.023,-.476,-.321)
            back=B+.014
        w.band(panel,back,end,lo+.021,z-.013,-.579,-.015)
        w.band('rouge',start,end,z-.024,z,-.474,.008)
    if not a and face in 'SE':
        cut(w,face)
    w.band('carbon',0.,w.length,H-.04,H,-.693,0.)


def cut(w,face):
    top=HB-PB*2
    low=HB-PB*4
    if face=='S':
        a,b=w.length-15.384,w.length+1.49
        left=a
    else:
        a,b=-1.491,12.739
        left=b-.371
    w.screen(a,b,low,top,-1.042,'graphite',cross=0)
    w.band('iron',a,b,top-1.37,top,-1.066,.241)
    w.band('vermilion',a,b,top-1.644,top-1.367,-1.163,1.587)
    w.screen(a,b,low+.149,top-1.644,1.358,'vision',step=1.219,cross=0)
    w.band('cherry',left,left+.367,low,top-1.368,-1.216,1.594)
    w.band('scarlet',a,b,low,low+.343,-1.160,1.578)
    w.screen(a,b,top-1.345,top-.038,1.496,'clear',step=2.417,cross=0)


def gallery(m,x,y,a,b,c,d,Y,V,z,base,h,n,park):
    # The slim inner walls face the open court. At grade there are two
    # glazed entrances under the traversable N/S path through each block.
    for i in (-1,1):
        for X in (x-2.886,x+2.886):
            P,Q=(Y+1.673,c) if i<0 else (d,V-1.673)
            glazed(m,(X,P),(X,Q),.052,base-.51,2.154,'graphite','iron')
        D=c if i<0 else d
        for A,B in ((a,x-2.886),(x+2.886,b)):
            glazed(m,(A,D),(B,D),.046,base-.51,2.122,'jade','iron')
        X=a if i<0 else b
        glazed(m,(X,c),(X,d),.058,base-.512,1.718,'vision','iron')
        m.box('titanium',X,y,base*.5,.864,.913,base-.311)
        m.slab('base',x+i*3.835,c+1.056,X-i*.771,d-1.052,.061,.417)
        m.slab('fern',x+i*4.046,c+1.211,X-i*.986,d-1.198,.398,.48)
        park.local(m,'tree',x+i*6.437,y,.476,.689*i,conf=0 if i<0 else 3,mode='sapling',k=.775)
        for j in (-1,1):
            m.box('cedar',x+i*3.828,y+j*1.28,.466,.511,2.51,.11)
        for j in range(6):
            m.box('opal',x+1.942*i,Y+(V-Y)*(j+.5)/6,base-.622,.133,2.119,.041)
    for j in range(n):
        level=z-h*(j+1)
        for p,q in (((a,c),(b,c)),((b,c),(b,d)),((b,d),(a,d)),((a,d),(a,c))):
            m.wall('carbon',p,q,level,level+h*.197,.359)
            m.wall('cherry',p,q,level+h*.18,level+h*.192,.411)
            glazed(m,p,q,level+h*.197,level+h,1.828,'graphite','steel',cross=0)
    m.path('alum',rect(x,y,b-a,d-c),.298,.434,z+.063,True)


def upper_a(m,x,c,d,b):
    # M1 shows two equipment banks separated by a long skylight. Raise the
    # north wing provisionally, leaving the long narrow central court open.
    y=AY+AD
    z=HA+PA*.859
    m.slab('roof',A0+.083,d+.468,A1-.083,y-.061,z-.317,z)
    for f in 'SNWE':
        w=Wall(m,A0+.247,d+.267,A1-.217,y-.129,f)
        w.screen(0.,w.length,HA-.021,z-.218,-.281,'vision',step=1.47,cross=0)
        w.band('carbon',0.,w.length,HA,HA+.43,-.355,0.)
        w.band('carbon',0.,w.length,z-.584,z,-.472,0.)
        for j in range(round(w.length/3.1)):
            u=(j+.5)*w.length/round(w.length/3.1)
            w.band('rouge',u-.114,u+.114,HA+.217,z-.127,-.29,.264)
    shade_bank(m,x-1.981,AY+10.278,HA-.192,23.06,7.811,12)
    shade_bank(m,x+7.131,d+6.468,z,20.394,7.924,9)
    for X,Y,Z in ((x-20.511,AY+6.79,HA),(x-16.826,y-5.411,z),(b+1.467,c-3.728,HA)):
        m.box('alum',X,Y,Z+.707,4.232,4.566,1.801)
        m.box('tar',X,Y,Z+1.663,4.483,4.854,.136)


def roof_b(m,x,a,b,c,d):
    m.slab('tar',B0+.15,BY+.265,B1-.173,c-.23,HB-.261,HB-.129)
    for X,Y,width,depth in ((a+4.124,d-3.717,8.37,7.646),(a+6.03,c+4.551,9.971,9.351)):
        m.box('carbon',X,Y,(FLOOR_B+HB)*.5,width,depth,HB-FLOOR_B)
        # Truncated stair cores in the inner court, as indicated on M2.
        m.box('alloy',X,Y,HB+.245,width+.224,depth+.226,.552)
        for j in range(10):
            m.box('vision',X+width*.5,Y,FLOOR_B+(j+.54)*PB,.086,1.891,1.997)
    for j in range(23):
        X=x-23.503+2.13*j
        for i in range(2):
            Y=BY+1.629+3.963*i
            xy=rect(X,Y,1.986,3.832)
            m.inclined('screen',xy,[HB+.268]*2+[HB+.99]*2,.146)
            m.box('steel',X,Y+1.611,HB+.375,.249,.121,1.091)
    for X in (x-13.581,x+10.159):
        m.box('alloy',X,d+6.509,HB+.58,11.04,5.812,1.452)
        m.box('roof',X,d+6.509,HB+1.364,11.321,5.946,.169)
        for i in (-1,1):
            m.cylinder('alum',X+i*3.143,d+6.477,HB+1.391,HB+1.76,1.599,14)
            m.cylinder('iron',X+i*3.143,d+6.477,HB+1.739,HB+1.804,1.29,14)


def tower(s,park,key):
    alpha=key=='a'
    if alpha:
        x0,x1,x,y0,y1=A0,A1,AX,AY,AY+AD
        H,h,n,base=HA,PA,3,FLOOR_A
        u,v=x-18.026,x+18.026
        c,d=AY+26.582,AY+36.061
    else:
        x0,x1,x,y0,y1=B0,B1,BX,BY,BY+BD
        H,h,n,base=HB,PB,10,FLOOR_B
        u,v=x-16.11,x+16.11
        c,d=BY+12.591,BY+44.716
    m=part(s,key,key.upper()+' 座 | 南楼与内庭通廊')
    r=part(s,key+'_roof',key.upper()+' 座 | 庭墙与屋盖')
    s.avoid(m,rect(x,(y0+y1)*.5,x1-x0+1.361,y1-y0+1.361))
    m.slab('terrazzo',x0,y0,x1,y1,-.163,.063)
    for face in 'NSWE':
        wall=Wall(m,x0,y0,x1,y1,face)
        skin(wall,face,alpha)
        ground(wall,face in 'NS',base)
    for X,Y,U,V in ribbons(x0+.537,x1-.537,y0+.537,y1-.537,u,c,v,d):
        m.slab('mist',X,Y,U,V,base-.604,base)
        r.slab('roof',X,Y,U,V,H-.864,H-.227)
    gallery(m,x,(c+d)*.5,u,v,c,d,y0,y1,H,base,h,n,park)
    if alpha:
        upper_a(r,x,c,d,v)
    else:
        roof_b(r,x,u,v,c,d)
    s.meta['tech_'+key]=dict(xy=(x0,y0,x1,y1),well=(u,c,v,d),
                             base_m=base,roof_m=H,pitch_m=h,courses=n)

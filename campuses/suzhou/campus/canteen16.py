"""Furniture and ceiling of the curved window dining hall.

All prototypes have a true local origin. The service counter faces +X, the
table's long axis is local X, and the window side is positive radial distance.
"""
from math import cos, sin, radians
from random import Random

from geometry import wing, AXIS, ellipse
from shiliu import R, NORTH, SOUTH, LOW, DECK, TOP, ROOF, outer
from signs import relief
from plants import spray


def chair(m,x,y,z,direction):
    # Bentwood shell, padded seat and four splayed legs. Positive y is the back.
    def pt(u,v,h):
        return x+u,y+direction*v,z+h
    m.prism('bluecoat',ellipse(x,y,.233,.216,12),z+.417,z+.475)
    for side in (-1,1):
        for k in (-1,1):
            m.beam('oak',pt(side*.201,k*.172,.006),pt(side*.159,k*.146,.442),.044,.04)
        m.beam('teak',pt(side*.17,.141,.411),pt(side*.189,.136,.776),.038,.038)
    for i in range(7):
        a=(i/7-.5)*2.26
        b=((i+1)/7-.5)*2.26
        u,v=[pt(.274*sin(t),.256*cos(t)-.011,.78) for t in (a,b)]
        m.wall('oak',u[:2],v[:2],z+.688,z+.818,.046,.011)
        m.beam('cedar',u,v,.049,.019)


def lunch(m):
    m.box('oak',0.,0.,.788,1.544,.908,.075)
    m.box('cedar',0.,0.,.704,1.363,.766,.105)
    for side in (-1,1):
        for end in (-1,1):
            m.box('oak',end*.662,side*.371,.386,.079,.078,.77)
            m.box('steel',end*.662,side*.371,.018,.085,.085,.036)
            chair(m,end*.383,side*.784,0.,side)
    m.box('alum',-.572,0.,.869,.131,.092,.1)
    m.box('paper',-.572,0.,.948,.078,.009,.086)


def booth(m):
    # Opposing violet benches and a planter on the common high back.
    m.box('ivory',0.,0.,.368,1.95,.394,.733)
    m.box('earth',0.,0.,.741,1.871,.323,.048)
    for side in (-1,1):
        m.box('charcoal',0.,side*.448,.221,1.863,.518,.442)
        m.box('lilac',0.,side*.511,.47,1.96,.608,.161)
        m.box('lilac',0.,side*.237,.693,1.969,.203,.563)
        m.box('lilac',0.,side*.233,.979,1.938,.208,.082)
        m.box('oak',0.,side*1.18,.783,1.831,.824,.075)
        for end in (-1,1):
            m.box('iron',end*.702,side*1.209,.369,.077,.09,.744)
            chair(m,end*.429,side*1.87,0.,side)
    rng=Random(167)
    for j in range(42):
        u=rng.uniform(-.871,.871)
        v=rng.uniform(-.142,.142)
        branch=(u,v,.84+rng.random()*.232)
        m.beam('fir',(u-.021,v,.73),branch,.012,.012)
        spray(m,branch,j*2.4,('gan','fir','green','young','box'),rng,count=9,length=.20+rng.random()*.2)


def counter(m):
    # A glazed ordering recess above a white counter, two screens and a hood.
    m.box('ivory',-1.76,0.,1.86,.234,5.5,3.72)
    m.box('alabaster',-.08,0.,.49,.905,5.4,.988)
    m.box('white',.25,0.,1.017,.762,5.474,.089)
    m.box('oak',.012,0.,2.909,.648,5.61,1.29)
    m.box('light',.312,0.,2.247,.033,5.139,.031)
    for sign in (-1,1):
        m.box('cedar',-.47,sign*2.612,1.817,1.173,.39,3.653)
        m.box('oak',.18,sign*2.579,1.74,.191,.457,3.475)
        m.box('alum',-1.064,sign*.84,1.421,1.09,1.54,.845)
        m.box('iron',-1.018,sign*.84,1.836,1.141,1.64,.062)
        for j in range(3):
            m.box('steel',-1.015,sign*(.337+j*.508),1.859,.658,.427,.091)
        m.box('ink',.19,sign*1.316,2.039,.092,.891,.487)
        m.box('screen',.246,sign*1.316,2.046,.029,.842,.437)
        m.box('anodized',.186,sign*2.26,1.68,.076,.068,1.234)
        m.box('anodized',.184,sign*.871,1.68,.051,.061,1.234)
        m.box('clear',.186,sign*1.56,1.69,.031,1.47,1.198)
        m.box('steel',.537,sign*1.16,1.185,.154,.194,.225)
        m.box('iron',.534,sign*1.16,1.273,.188,.323,.211)
        m.box('ink',.645,sign*1.16,1.272,.034,.289,.167)
    m.box('charcoal',.11,2.467,2.672,.747,.752,.478)
    m.box('bluecoat',.51,2.467,2.672,.064,.704,.441)


def ceiling(s):
    p=s.east('yuanhe_wood','十六食堂 | 悬吊木格栅与回风口',tags=(11,36))
    z=DECK+3.54
    # A shallow strip of wood slats follows the façade at a constant setback.
    # The ceiling stops before the well. Its side-return and end cap are real.
    for i in range(88):
        a,b=[NORTH+j*(SOUTH-NORTH)/88 for j in (i,i+1)]
        def strip(mat,r,t,z0,z1):
            p.prism(mat,(outer(a,r),outer(b,r),outer(b,t),outer(a,t)),z0,z1)
        strip('white',R-2.77,R-.14,z,z+.176)
        strip('white',R-17.38,R-7.56,z-.117,z+.164)
        strip('white',R-7.584,R-7.45,z-.118,z+.39)
        strip('white',R-2.81,R-2.725,z,z+.44)
        strip('teak',R-7.5,R-2.8,z+.28,z+.425)
        for j in range(5):
            t=a+(b-a)*j/5
            p.wall('oak',outer(t,R-7.512),outer(t,R-2.779),z-.053,z+.328,.061)
        if i%3==1:
            u=(a+b)/2
            for r in (R-1.477,R-9.98,R-12.51):
                h=z-(.126 if r<R-7.5 else .005)
                p.cylinder('pearl',*outer(u,r),h-.032,h+.046,.124,10)
                p.cylinder('opal',*outer(u,r),h-.051,h-.027,.091,10)
            for r in (R-8.323,R-11.74):
                A,B=outer(u,r-.835),outer(u,r+.835)
                p.wall('steel',A,B,z-.146,z-.125,.333)
                for off in (-.11,-.056,.0,.056,.11):
                    p.wall('pearl',outer(u+off,r-.82),outer(u+off,r+.82),z-.155,z-.145,.022)
        # Oak flooring ends on the restaurant side of the escalator well.
        if 149.<a and b<194.06:
            strip('cedar',R-9.97,R-.113,DECK-.024,DECK+.023)
            for k in range(1,26):
                rr=R-.113-.375*k
                strip('teak',rr,rr+.009,DECK+.022,DECK+.025)
    # Lower hall bands and a double-height welcome zone at the stairs.
    for j in range(25):
        a,b=146.+j*2.38,146.+(j+1)*2.38
        if b>202.: continue
        p.wall('ivory',outer(a,61.42),outer(b,61.42),LOW+.037,DECK-.322,.188)
        p.wall('cedar',outer(a,61.58),outer(b,61.58),LOW+2.24,LOW+3.35,.221)
        if j%2==0:
            p.wall('opal',outer(a,67.4),outer(b,67.4),DECK-.427,DECK-.381,.147)
    for j in range(23):
        a=147.28+2.5*j
        for r in (65.,74.7):
            if 195.2<a and r<70:continue
            p.cylinder('cloud',*outer(a,r),LOW,DECK-.332,.203,12)


def build(s):
    ceiling(s)
    def prototype(key,label):
        return s.part('10_places','yuanhe_'+key,'十六食堂 | '+label,tags=(11,36),proto=True,level=1)
    table=prototype('table','木餐桌与曲背椅')
    lunch(table)
    bench=prototype('booth','卡座与蕨类种植槽')
    booth(bench)
    stall=prototype('stall','备餐窗口')
    counter(stall)
    signs={}
    for key in ('snacks','mains','noodles','daily'):
        m=prototype(key,'发光排字 · '+dict(snacks='小吃',mains='自选餐',noodles='面点',daily='特色菜')[key])
        relief(m,'light',key,.396,0.,2.967,.067,source='canteen-signs.json')
        signs[key]=m
    def place(p,a,r,z):
        p.add(*wing(*outer(a,r)),z,radians(a)+AXIS)
    for i in range(9):
        a=191.2-i*5.14
        place(stall,a,62.73,DECK)
        place(signs[('snacks','mains','noodles','daily')[i%4]],a,62.73,DECK)
    for i,a in enumerate((151.74,157.73,163.72,169.71,175.70,181.69,187.68,191.75)):
        for j,r in enumerate((73.88,69.46,67.56)):
            if j==2 and i in (0,3,6,7):continue
            if i==7 and j==1:continue
            if (i+j)%3==1 and j!=2:
                place(bench,a,r,DECK+.023)
            elif j==0 and i in (2,5):
                place(bench,a,r,DECK+.023)
            else:
                for t in (-1.137,1.137):
                    place(table,a+t,r,DECK+.023)
    for i in range(18):
        a=148.8+i*2.61
        for r in (72.74,68.07):
            if i in (5,6,13,14):continue
            place(table,a,r,LOW)
    s.meta['canteen16'] = dict(tables=len(table.transforms), booths=len(bench.transforms),
                              stalls=len(stall.transforms), levels=[LOW,DECK],
                              service_m=TOP, roof_base_m=ROOF)

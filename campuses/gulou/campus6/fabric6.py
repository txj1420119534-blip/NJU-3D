"""Survey-fitted facade families for 112 buildings. The original OSM plan is retained.

Primary solids, relief, returns, shallow balcony slabs and separate service plant
work in the round. Room rhythms and heights not in the survey are provisional.
"""
from math import pi,cos,sin,hypot
from random import Random
from kit import Batch, Edge, edges, rectangle, local, letters
from masonry import air, stairs, fanlight, door, openwork, ridge
from towers import bay
from lanterns import zheng, physics, astronomy, bell

# material range, nominal story height, bay axis spacing, clear fraction,
# window-to-floor height ratio, frame and horizontal emphasis
TYPES={
    'dorm':(('plaster','weather','sand','dunbrick'),3.27,3.58,.581,.54,'porcelain','piers'),
    'terracotta':(('redbrick','ochrebrick','dunbrick'),3.28,3.47,.629,.586,'white','return'),
    'residence':(('sand','weather','dunbrick','plaster'),3.142,3.19,.679,.56,'silvery','balcony'),
    'flats':(('porcelain','sand','ochrebrick'),3.161,3.474,.708,.597,'steel','balcony'),
    'taoyuan':(('weather','plaster'),3.345,3.687,.593,.572,'steel','paired'),
    'science':(('plaster','taupe','weather'),3.817,3.81,.715,.591,'zinc','horizontal'),
    'archive':(('brick','weather','plaster'),3.704,3.371,.562,.538,'silvery','reveals'),
    'school':(('plaster','limestone','taupe'),3.623,3.351,.669,.598,'silvery','paired'),
    'hotel':(('brick','graybrick','weather'),3.521,3.294,.552,.634,'shutter','reveals'),
    'gallery':(('porcelain',),3.441,3.723,.772,.594,'zinc','walk'),
    'court':(('redbrick','concrete','porcelain'),3.921,4.175,.662,.591,'steel','return'),
    'gray':(('graybrick','brick'),3.972,3.143,.499,.572,'shutter','heritage'),
    'villa_yellow':(('ochre',),3.838,3.164,.571,.57,'shutter','heritage'),
    'annex':(('weather',),3.82,3.563,.737,.612,'silvery','horizontal'),
    'pool':(('porcelain',),4.695,4.153,.809,.664,'zinc','sports'),
    'gym':(('plaster',),6.258,4.539,.687,.577,'steel','truss'),
    'service':(('brick','granite','plaster','weather'),3.481,3.512,.523,.468,'steel','sill'),
    'street':(('zinc','brick'),3.527,3.946,.887,.701,'silvery','shops')
}


def strip(e,x,z,w,h,style,glazing,frame,deep):
    depth=.124 if deep else .072
    e.box(glazing,x,depth*.4,z,w,depth,h)
    outside=depth+.004
    if style in ('heritage','reveals','piers') or deep:
        e.box('limestone' if style=='heritage' else 'granite',x,.118,z-h*.5-.059,w+.228,.462,.125)
    if deep:
        for k in (-1,1):
            e.box(frame,x+k*(w*.5+.006),.122,z,.087,.167,h+.109)
        e.box(frame,x,.128,z+h*.5,w+.142,.178,.086)
    else:
        for k in (-1,1):e.face(frame,x+w*k*.489,outside,z,.057,h)
    n=2 if w<1.851 else 3 if w<3.2 else 4
    for j in range(1,n):
        u=x+(j/n-.5)*w
        e.face(frame,u,outside+.005,z,.053 if deep else .042,h)
    if style not in ('sill','balcony','piers') or deep:
        e.face(frame,x,outside+.008,z+h*.214,w,.051)
    if style in ('return','horizontal','paired','sill','heritage'):
        e.box('lightstone' if style!='horizontal' else 'zinc',x,.145,z+h*.5+.081,w+.194,.391,.143)
    if style=='heritage':
        for j in range(-3,4):
            e.face('joint',x+j*w*.162,.348,z+h*.5+.084,.026,.134)


def depot(e,u,z,phase):
    """Split units and exposed pipe rack. Place only on selected bays."""
    e.box('concrete',u,.138,z-.284,1.027,.533,.093)
    e.box('plaster',u,.201,z+.055,.936,.448,.582)
    e.face('zinc',u-.089,.438,z+.045,.594,.47)
    for i in range(3):
        e.face('weather',u-.089,.441,z-.098+i*.159,.616,.032)
    e.face(('cobalt','petrol','bronze')[phase%3],u+.346,.433,z+.201,.137,.061)


def interior(e,u,z,w,h,deep,level,key,rng):
    """Street-side shades and screens. Set in front of the pane, below its bars."""
    out=.117 if deep else .069
    pick=rng.random()
    if pick<.266:
        width=w*rng.uniform(.134,.362)
        for s in (-1,1):
            v=u+s*(w-width)*.5
            e.face('window_lace',v,out,z,width,h-.027)
            e.face('window_milk',v+s*width*.282,out+.001,z,.058,h-.027)
    elif pick<.371:
        dr=h*rng.uniform(.233,.623)
        e.face(rng.choice(['window_lace','sunblind','zinc']),u,out,z+(h-dr)*.5,w-.036,dr)
        e.face('steel',u,out+.001,z+h*.5-dr,.943*w,.04)
    if level==0:
        for j in range(9):
            e.face('rail',u+(j-4)*w*.108,out+.163,z,.021,h)
        for s in (-1,1):
            e.box('rail',u,out+.158,z+s*.234*h,w+.079,.07,.036)
    elif rng.random()<.174:
        for s in (-1,1):
            e.box('fence',u+s*.433*w,.331,z+.28*h,.038,.582,.044)
        e.box('rail',u,.604,z+.28*h,w,.041,.044)
        if key!=99978657 and rng.random()<.472:
            for j in (-1,1):
                w1=.205*w
                length=rng.uniform(.453,.908)
                e.box(rng.choice(['red_sash','chalk','cobalt','teal','sunblind']),
                      u+j*.146*w,.612,z+.28*h-length*.5,w1,.066,length)


def balcony(e,u,z,w,style,level):
    d=1.066 if style=='balcony' else .761
    e.box('concrete',u,d*.5,z-.072,w+.132,d+.172,.178)
    e.box('limestone',u,d,z+.289,w+.113,.102,.625)
    for side in (-1,1):
        e.box('plaster',u+side*w*.5,d*.5,z+.347,.133,d+.08,.749)
    e.box('rail',u,d,z+.963,w+.16,.072,.076)
    for j in range(5):
        e.box('steel',u+(j*.25-.5)*w,d,z+.761,.041,.046,.443)
    if level%6==0:
        e.box('terracotta',u+.27,d-.027,z+.734,.517,.182,.257)
        e.box('leaf',u+.264,d+.023,z+.924,.591,.308,.212)


def curtain(e,u,width,h,n):
    e.box('glass',u,.113,h*.5,width,.314,h)
    for j in range(n+1):
        e.box('silvery',u+width*(j/n-.5),.32,h*.5,.076,.249,h+.036)
    for j in range(2*round(h/3.8)):
        e.box('steel',u,.316,1.006+j*1.855,width+.089,.162,.093)


def body(g,b,p,finish,roof):
    from porches import vestibule
    family=b['family']
    elevated=b['id'] in (88779111,1191601260)
    inside=[]
    if vestibule(g,b,p,finish,roof):return inside
    if elevated:
        # The external OSM records are rectangles at these sites. Treat the
        # inner court as a replaceable estimate. No floor spans the pilot hole.
        w,d=b['frame'][3:]
        iw,idp=w*.41,d*.401
        ax,ay=iw/2,idp/2
        pieces=[rectangle(w,(d-idp)*.5,0,(d+idp)*.25*s) for s in (-1,1)]
        pieces.extend(rectangle((w-iw)*.5,idp,s*(w+iw)*.25,0) for s in (-1,1))
        for piece in pieces:
            g.wall('granite',piece,-1.325,.712)
            g.wall(finish,piece,.71,roof)
            g.wall('weather',piece,roof,roof+.161)
        inside=rectangle(iw,idp)[::-1]
        g.box('concrete',0,0,-.19,iw,idp,.541)
        g.box('moss',0,0,.223,iw-5.21,idp-5.04,.296)
        for y in [0]:
            g.box('granite',0,y,.478,iw,3.532,.281)
    else:
        g.wall('granite',p,-1.263,.688)
        g.wall(finish,p,.688,roof)
        g.wall('concrete' if family!='pool' else 'weather',p,roof,roof+.168)
    return inside


def regular(g,t,e,a,b,wall,profile,side,front,rng,inner=False):
    options,fh,target,ratio,factor,frame,style=profile
    d=e.length
    floors=b['levels']
    h=floors*fh+.51
    if d<.991:return 0
    n=max(1,round(d/target))
    step=d/n
    broad=d>10.6
    hbase=.531
    portal=d*front['frac']
    main=not inner and side==front['edge']
    key=b['id']
    paired=key==99978657 and side in (5,6)
    if paired and side==5:portal=(.07-e.x)/e.c
    if key==156229061:frame='red_sash'
    exempt=main and front['clear']
    major=b['tier']=='B'
    glass='pane glass glass sky_glass'.split()
    hostel=style in ('balcony','piers','return','paired') and b['family']!='school'
    if hostel:glass='pane glass window_milk sky_glass'.split()
    rail=key in (99978657,156229061,156229064)
    if key==99978657:frame='zinc'
    def lintel(material,offset,z,depth,high):
        if (exempt or paired) and rail and z<4.7:
            span={99978657:2.54,156229064:1.973,156229061:1.82}[key]
            for u,v in [(-.03,portal-span),(portal+span,d+.03)]:
                if v-u>.015:e.box(material,(u+v)/2,offset,z,v-u,depth,high)
        else:e.box(material,d*.5,offset,z,d+.122,depth,high)
    if style in ('truss','sports'):
        return athletic(e,a,d,step,n,fh,floors,main,style)
    wraps=style=='walk' and d>10.1 and not inner
    for j in range(n):
        x=(j+.5)*step
        if style in ('balcony','piers','return','paired') and n>6:
            x+=(j%2*2-1)*.104
        # Recessed stair glazing at intervals interrupts the residential rhythm.
        glazed=style in ('paired','balcony','return') and n>=6 and j%7==1
        dw=step*ratio
        if d<1.585:dw=d*.519
        if style=='heritage':dw=min(dw,1.907)
        threshold={88779165:7.07,156087240:6.99,88778541:7.071,156229061:2.863,
                   156229064:2.615,101178673:2.621,156050898:3.153}.get(key,min(4.01,d*.385))
        if glazed and not (exempt and abs(x-portal)<threshold+.6):
            curtain(e,x,min(step*.621,2.416),h-.47,2)
            continue
        for level in range(floors):
            z=hbase+level*fh
            if exempt and level<2 and abs(x-portal)<threshold+dw*.37:
                if not level or key in (88779165,156087240,156229064,101178673,156050898):continue
            if paired and level<2 and abs(x-portal)<4.373:continue
            if style=='walk' and not broad and j not in (0,n-1):continue
            if (style in ('balcony','piers') and d<10.1 and n>2 and j==1):continue
            col=glass[rng.choices(range(4),weights=(19,35,35,11))[0]]
            if key in (99978657,156229061,101178673,156229064):
                col=rng.choice(['glass','pane','pane','glass','window_milk'])
            deep=major and d>2.24
            strip(e,x,z+.521*fh,dw,fh*factor,style,col,frame,deep)
            if hostel and broad:
                interior(a,x,z+.521*fh,dw,fh*factor,deep,level,key,rng)
            if style=='balcony' and broad and level>0 and j%3==0 and step>2.4:
                balcony(a,x,z,step*.804,style,level+j)
            if style=='return' and level%2==0 and j%3==2 and d>12:
                balcony(a,x,z,step*.764,style,level+j)
            if style=='piers' and broad and step>2.71 and (j+side)%2==1 and rng.random()<.813:
                depot(a,x+min(step*.343,dw*.506),z+.332,j+level)
            if key==156229061 and (j+level)%3!=0:
                air(a,x+.541,z+.483,.117,.823)
            if style in ('horizontal','reveals','walk') and j%3==1 and (level+2*j)%3!=1:
                if major and j%5==1:air(a,x,z+.391,.188)
                else:depot(a,x,z+.416,j)
            if style=='heritage' and deep and b['id'] in (101178673,156229064) and level==0:
                for p in range(6):
                    a.box('rail',x+(p/5-.5)*dw,.266,z+.522*fh,.024,.058,fh*factor)
                a.box('rail',x,.268,z+fh*.381,dw+.071,.046,.037)
        if (paired or exempt) and abs(j*step-portal)<threshold+.12:continue
        if style in ('piers','horizontal','return','truss','paired') and d>5.22:
            e.box('weather' if style!='return' else 'porcelain',j*step,.135,h*.529,
                  .211 if style!='piers' else .412,.487,h-.649)
        if broad and style!='heritage' and (j%5==2 or j==0):
            a.box('zinc',step*j+.073,.236,h*.518,.116,.19,h-.261)
    for z,d1,high,k in [(.661,.347,.162,'granite'),(h+.113,.515,.307,'limestone')]:
        lintel(k,.104,z,d1,high)
    if wraps:
        for level in range(floors):
            z=.555+level*fh
            e.box('concrete',d/2,.717,z-.077,d,1.652,.186)
            e.box('porcelain',d/2,1.484,z+.491,d+.18,.237,1.167)
            e.box('silvery',d/2,1.486,z+1.127,d+.202,.204,.084)
        for j in range(0,n+1,2):
            e.box('porcelain',step*j,1.396,h*.493,.423,.408,h+.42)
        e.box('white',d/2,.733,h,d+.39,1.941,.273)
    elif style in ('horizontal','balcony','sill','paired','return','piers','heritage','shops'):
        for level in range(1,floors):
            z=.531+fh*level
            lintel('granite' if style=='heritage' else 'lightstone',.109,z,
                   .529 if style in ('horizontal','heritage') else .407,.259 if style=='horizontal' else .162)
    if style!='heritage' and key!=99978657:
        e.box(wall,d*.5,.014,h+.441,d+.158,.283,.689)
        a.box('limestone',d*.5,.016,h+.791,d+.241,.392,.104)
    if key==99978657 and d>5.:
        e.box('gray_blue',d*.5,.135,3.876,d+.119,.391,.357)
    if exempt:
        entry(g,t,e,a,b,portal,min(d*.764,7.179),style)
    return n


def athletic(e,t,d,step,n,fh,floors,main,style):
    h=floors*fh+.51
    gym=style=='truss'
    for i in range(n):
        u=(i+.5)*step
        e.box('limestone',i*step,.206,h/2,.503,.75,h+.256)
        if gym:
            bay(e,u,h-2.739,step*.81,2.522,3,'sky_glass','porcelain',.161,True)
            if d>20:bay(e,u,3.693,step*.672,3.821,2,'glass','steel',.14,True)
        else:
            # VR56 entry has light spandrel panels, not a continuous glass hall.
            if main or d<24:
                for j in range(floors):
                    if main and abs(u-d*.5)<7.7 and j<2:continue
                    bay(e,u,2.453+fh*j,step*.903,2.127,3,'glass','silvery',.213,True)
                t.box('weather',i*step,.419,h*.493,.069,.103,h-.275)
            else:
                bay(e,u,h*.485,step*.785,h*.753,3,'glass','silvery',.175,True)
                for j in range(6):
                    t.box('zinc',u,.314,h*.174+j*1.881,step*.829,.149,.079)
                t.box('white',u+step*.255,.587,h*.47,.249,1.33,h*.833)
    if main and not gym:
        for j in range(1,6):
            e.box('limestone',d*.5,.311,.276+j*fh*.5,d,.319,.291)
    for z in (h-.232,1.076,h-4.354):
        e.box('lightstone',d*.5,.416,z,d+.421,1.209,.417)
    if main:
        s=min(12.048,d*.74)
        e.box('steel',d*.5,1.261,2.833,s,.934,4.776)
        for j in (-1,0,1):door(t,d*.5+s*.274*j,1.833,.477,s*.249,3.208,'silvery')
        stairs(e,d*.5,s+.457,3,.159,.354,1.036,2.916)
        e.box('white',d*.5,2.11,5.421,s+.934,5.194,.651)
        if not gym:
            t.box('cobalt',d*.5,1.091,7.146,s+.044,.306,1.392)
            letters(t,'南京大学学生体育活动中心',d*.5,7.145,1.269,.602,.863,'white')
            for j in (-1,0,1):
                t.box('steel',d*.5+j*.374*s,.672,7.132,.153,1.131,1.011)
    return n


def entry(g,t,e,a,b,x,w,style):
    from porches import bespoke
    if bespoke(g,t,e,a,b,x,w):return
    w=min(w,1.75*min(x,e.length-x))
    edgesafe=max(.89,w*.23)
    layers=b['levels']
    historic=style=='heritage'
    n=3 if historic else 2 if w>3.01 else 1
    if b['fit06']['front']['ground']>.131:n+=1
    z=.153*n
    depth=1.13 if w>2.85 else .891
    e.box('granite' if historic else 'steel',x,.371,1.907,w,.929,3.773)
    e.box('limestone' if historic else 'concrete',x,.844,3.497,w+.317,1.196,.486)
    door(a,x,.911,z,min(3.421,w*.716),2.66,'varnish' if historic else 'silvery')
    stairs(e,x,w,n,.153,.312,.32,depth+.898)
    for s in (-1,1):
        e.box('lightstone' if historic else 'weather',x+s*w*.452,1.123,1.947,.265,.627,3.426)
    if historic:
        e.box('granite',x,1.207,3.843,w+.675,2.911,.228)
        t.frustum('slate',*e.pos(x,1.211,4.082),1.713,1.847,4.388,.888,.771)
    else:
        e.box('white',x,1.506,3.837,w+.792,3.689,.256)
        a.box('steel',x,3.306,3.842,w+.79,.175,.145)
        for j in (-1,1):
            a.box('lampglass',x+j*w*.288,2.281,3.688,.394,.821,.069)
    signs={88779165:'知行楼',88779109:'田家炳楼',99978638:'南苑宾馆',100950704:'树华楼',
           156087240:'鼓楼校区综合服务大厅',88779104:'逸夫楼',88778623:'新教学楼',88779107:'化学楼'}
    if b['id'] in signs:
        text=signs[b['id']]
        a.box('granite',x,.359,4.571,w,.768,1.284)
        letters(a,text,x,4.572,.767,min(.717,w/(len(text)+2)),w/(len(text)+1),'gold')


def equipment(g,t,b,h,p,style):
    w,d=b['frame'][3:]
    x,y=b['fit06']['core']
    r=b['fit06']['radius']
    key=b['id']
    if key in (88779111,1191601260):x,y,r=0,d*.351,d*.133
    if key==99978657:
        ridge(g,t,0,3.218,107.317,14.201,h+.324,h+3.151,97.148)
        for u,v in [(-24.368,-.336),(27.424,-.396)]:
            ridge(g,t,u,v,15.103,20.734,h+.347,h+3.947,13.526)
        return 'hip + wings'
    if style=='heritage' or b['family']=='hotel':
        intact=len(p)<=5 or key in (101178673,156229064)
        if key==156563541:
            for xx,yy,dd in [(-4.083,.821,22.536),(4.032,-3.64,16.582)]:
                ridge(g,t,xx,yy,9.427,dd,h+.218,h+2.751,dd*.728)
        elif key==88779169:
            ridge(g,t,0,-2.072,w+.974,10.726,h+.273,h+2.826,9.792)
            ridge(g,t,3.142,1.519,10.449,11.847,h+.305,h+3.216,3.51)
        else:
            ht=max(1.363,min(3.845,min(w,d)*.263))
            span=max(w,d)-min(.603*min(w,d),.694*max(w,d))
            ridge(g,t,0,0,w+1.481 if key==156229064 else w+.892,d+1.442 if key==156229064 else d+.976,h+.313,h+.313+ht,span,
                  'terracotta' if key==101178673 else 'slate',detail=b['tier']=='B')
        if key==156229064:
            g.box('graybrick',.116,-5.623,h+1.327,2.744,3.017,2.828)
            ridge(g,t,.116,-5.623,3.032,3.278,h+2.766,h+3.311,2.894)
            bay(Edge(g,(-1.271,-7.134),(1.513,-7.134)),1.382,h+2.143,1.715,.991,4,'pane','porcelain',.068)
        if key==156229061:
            for side in (-1,1):
                t.rod('ridge',(0,side*d*.427,h+2.13),(0,side*d*.487,h+3.981),.187,.787,9)
                t.ball('ridge',0,side*d*.487,h+4.06,.26,.26,.344)
        if key in (156229064,88779169,156563541):
            for i in (-1,1):
                u,v=.249*w*i,.154*d
                t.box('brick',u,v,h+1.926,.841,.872,3.999)
                t.box('granite',u,v,h+3.991,1.035,1.089,.235)
        return 'tiled pitch'
    if style=='truss':
        ridge(g,t,0,0,w+1.257,d+1.168,h+.28,h+3.07,w*.987,'zinc')
        for i in (-1,1):
            for j in range(9):
                t.box('sky_glass',(j-4)*4.311,i*.239*d,h+1.787,2.981,.684,.15)
        return 'shallow truss'
    if style=='sports':
        for i in range(11):
            u=x+(i-5)*2.384
            t.box('zinc',u,y,h+.316,.253,1.198*r,.307)
            if i<10:t.box('sky_glass',u+1.167,y,h+.248,2.068,1.141*r,.155)
    if r<1.38 or max(w,d)<10:return 'parapet'
    # Inscribed circle, not the centre of the bounding rectangle, determines location.
    ww=min(r*1.27,10.84)
    dd=min(r*.931,7.95)
    top=2.842 if b['levels']>=6 else 1.797
    g.box('weather',x,y,h+.124+top*.5,ww,dd,top)
    g.box('zinc',x,y,h+.177+top,ww+.309,dd+.271,.171)
    for j in range(3):
        t.box('rail',x,y-dd/2-.055,h+.673+j*.314,ww*.641,.127,.191)
    if r>3.318:
        for k in range(2):
            t.box('silvery',x+(k-.5)*ww*.52,y,h+top+.522,ww*.344,dd*.541,.572)
            t.rod('rail',(x+(k-.5)*ww*.52,y,h+top+.789),
                  (x+(k-.5)*ww*.52,y,h+top+.866),min(.931,ww*.124),n=10)
    if style=='walk' or b['levels']>=10:
        for s in (-1,1):
            for j in (-1,1):
                t.box('white',x+s*.411*ww,y+j*.413*dd,h+top+1.138,.254,.293,1.938)
        t.box('plaster',x,y,h+top+2.271,ww+1.81,dd+1.24,.384)
        t.rod('zinc',(x,y,h+top+1.941),(x,y,h+top+5.778),.071,n=7)
    return 'service penthouse'


def routine(g,t,b):
    if 'fit06' not in b:raise ValueError('Use siting.py to generate metric.json before making the complete library')
    p=local(b)
    rng=Random(b['id']+203)
    profile=TYPES[b['family']]
    surfaces,fh,_,_,_,_,style=profile
    wall=rng.choice(surfaces)
    wall={88778541:'sand',88779107:'plaster',156229061:'graybrick',156229064:'graybrick',
          156050898:'graybrick',99978657:'dorm_sand',99978638:'graybrick',156087240:'plaster'}.get(b['id'],wall)
    h=b['levels']*fh+.51
    inner=body(g,b,p,wall,h)
    front=b['fit06']['front']
    nb=0
    for ring in [p,inner]:
        for i,(e,a) in enumerate(zip(edges(g,ring),edges(t,ring))):
            nb+=regular(g,t,e,a,b,wall,profile,i,front,rng,inner=ring is inner)
    cap=equipment(g,t,b,h,p,style)
    return dict(level_pitch=fh,cornice_m=round(h,5),method='facade family',wall=wall,roof=cap,
                rhythm=style,horizontal_bays=nb,inner_court=bool(inner),candidate_front=front,
                estimate='Dimensions, bays and equipment are interpretive, not surveyed interiors.')


def envelope(g,t,b):
    return {'lecture':zheng,'physics':physics,'observatory':astronomy,
            'chapel':bell}.get(b['family'],routine)(g,t,b)

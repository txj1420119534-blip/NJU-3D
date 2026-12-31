"""Street displays and the gardens at the Hall 15 crossing.

Two-level cases follow the photographs but the actual changing content
does not. Mount a simple, typeset campus illustration with no logos,
telephone numbers, photographs, advertisements or copied codes.
"""
from math import cos,sin,pi
from random import Random
import numpy as np
import shapely as sh

from details import glyph,sign
from foresteps import clipped_shrub
from residence_wings import place
import dining as d
import jinling_green as g


def led(p,word,x,z,step):
    # Each lit pixel has a physical face in front of the black substrate.
    n=22
    u,v=np.meshgrid(np.arange(n),np.arange(n))
    for j,ch in enumerate(word):
        shape=sh.union_all(glyph(ch,False))
        on=sh.contains_xy(shape,(u+.5)/n-.5,(v+.5)/n-.5)
        for a,b in zip(u[on],v[on]):
            p.box(x+(j*(n+3)+a)*step,-.125,z+(b-.5*n)*step,
                  step*.914,.009,step*.914,"led_red")


def display(p,q,width,bottom,head,strip,top,index):
    # The rear of the cabinet and the rain shelter are inferred.
    w=width-.145
    p.block(-w*.5,w*.5,-.117,.112,strip,top-.035,"display_umber")
    p.block(-w*.5+.064,w*.5-.064,-.122,-.115,strip+.033,top-.068,"ink")
    p.box(0.,-.008,top-.022,w+.072,.263,.044,"display_lip")
    p.block(-w*.5,w*.5,-.141,.082,bottom,head,"ink")
    p.box(0.,.089,(bottom+head)/2,w-.09,.032,head-bottom-.084,"display_umber")
    # Thin cantilever with a pitched top and two folded returns.
    from foresteps import slope
    with p.at(-.5*w,-.377,0.,0.):
        slope(p,0.,w,0.,.427,head+.056,head+.164,head+.082,head+.19,"display_lip")
    for side in (-1,1):
        p.box(side*(w/2-.048),-.132,(bottom+head)*.5,.083,.118,head-bottom,"display_umber")
        for f in (.237,.751):
            q.cyl(side*(w/2-.048),-.197,bottom+(head-bottom)*f,.021,.118,"chrome_edge",8)
    for row in (bottom+.038,head-.038):
        p.box(0.,-.171,row,w-.145,.041,.062,"display_umber")
    for j in range(4):
        p.box((j-1.5)*w*.234,.092,(bottom+head)*.5,.025,.048,head-bottom-.03,"display_lip")
    led(q,("校园安全提示","校园生活","安全提示","校园公告","出行提示")[index],
        -.5*w+.18,top-.199,.0102 if not index else .0087)
    led(q,("注意来车","文明出行","谨防诈骗","爱护环境","礼让行人")[index],
        -.5*w+.18,strip+.153,.00985 if not index else .0085)
    poster(q,w-.322,bottom+.137,head-.137,index)


def poster(p,w,a,b,j):
    """Original graphic, tangent along +X. Raised print in relief."""
    h=b-a
    dark=("notice_jade","notice_blue","oxblood","notice_blue","notice_jade")[j]
    field=("notice_yellow","notice_light","notice_white","notice_yellow","notice_light")[j]
    def tile(u,v,r,t,tint,layer=0):
        p.box(w*u,-.144-.003*layer,a+h*v,w*r,.004,h*t,tint)
    tile(0.,.5,1.,1.,field)
    tile(0.,.154,.996,.304,dark,1)
    tile(.002,.669,.826,.594,dark,1)
    tile(-.009,.688,.825,.59,"notice_white",2)
    tile(-.009,.659,.782,.013,dark,3)
    # A graphic of the gate, memorial and hall across a folded leaflet.
    for i in (-1,0,1):
        u=i*.257
        tile(u,.663,.087,.044,dark,4)
        for k in (-1,1):tile(u+k*.104,.858,.004,.162,field,4)
        if not i:
            for k in (-1,1):
                tile(u+k*.012,.805,.011,.166,dark,5)
                tile(u+k*.018,.815,.012,.088,dark,5)
            tile(u,.939,.039,.031,dark,5)
        elif i<0:
            for k in (-1,1):
                tile(u+k*.058,.837,.022,.183,dark,5)
                tile(u+k*.058,.939,.032,.024,dark,5)
            tile(u,.821,.123,.022,dark,5)
        else:
            tile(u,.819,.159,.153,dark,4)
            for k in range(-3,4):tile(u+.022*k,.815,.006,.105,"notice_white",5)
            tile(u,.924,.171,.022,dark,4)
        sign(p,("南一门","南京大学星","科学会堂")[i+1],u*w,-.156,a+.514*h,.086*h,
             dark,spacing=1.13,thick=.005)
    sign(p,("校园漫步","校园风景","浦口印象","金陵大道","校园一角")[j],
         -.188*w,-.15,a+.153*h,.154*h,"notice_white",spacing=1.17,thick=.005)
    for k in range(3):tile(.199,.132+.034*k,.294-.022*k,.009,field,3)


def kiosks(c,kit):
    count=0
    for x,y,yaw,n,pitch,bottom,head,strip,top in g.BOARDS:
        key=kit.key
        with place(c,key,"cases",x,y,yaw) as p,place(c,key,"placards",x,y,yaw,1) as q:
            w=(n-1)*pitch
            for j in range(n):
                s=pitch*j-w/2
                p.box(s,0.,(top-.15)*.5,.158,.187,top+.15,"display_umber")
                p.box(s,0.,top-.035,.184,.215,.048,"display_lip")
                p.box(s,0.,.019,.342,.306,.176,"concrete")
                q.box(s,-.094,top*.51,.109,.017,top*.941,"display_lip")
                for a in (-.13,.13):
                    q.cyl(s+a,-.118,.104,.019,.027,"gunmetal",8)
                if j==0:continue
                with p.at(s-pitch/2),q.at(s-pitch/2):
                    display(p,q,pitch,bottom,head,strip,top,count)
                count+=1
            c.obstacle(key,*d.world(x,y),w+.154,.382,d.Z+.015,top,d.ANGLE+yaw)


def beds(c,kit,tree):
    key=kit.key
    with place(c,key,"beds",0.,0.) as p,place(c,key,"margins",0.,0.,detail=1) as q:
        # The measured avenue meets a wider access path to the pump
        # and a narrower path behind the break in the parking stripe.
        p.block(-48.52,g.WEST,-19.104,-12.693,-.22,.014,"concrete")
        p.block(-48.52,g.WEST,6.317,8.386,-.22,.012,"light_walk")
        for n,(l,r,a,b) in enumerate(g.SOD):
            p.block(l,r,a,b,-.25,.05,("turf2","turf1","turf2","turf2","turf2","turf1")[n])
        # P25 apron already covers the central part of both tree islands.
        for i,(a,b) in enumerate(((35.302+d.DY,49.299),(-52.44,-35.648+d.DY))):
            p.block(g.EAST,-5.341,a,b,-.239,.011,"concrete")
            yc=44.506 if not i else -49.478
            for x in (-17.225,-11.663):
                q.box(x,.5*(a+b),.01,.021,b-a-.02,.009,"weatherbar")
            for v in (-.948,1.238):
                q.box(.5*(g.EAST-5.341),yc+v,.009,-5.358-g.EAST,.019,.01,"weatherbar")
        # 2-06_d. Rounded ends, a short return hedge, soil around each
        # trunk and parallel cycle parking along the dining side.
        for j,(l,r,a,b,rad,side) in enumerate(g.ISLANDS):
            shape=sh.box(l+rad,a+rad,r-rad,b-rad).buffer(rad,quad_segs=9)
            rim=shape.buffer(.081,quad_segs=2).difference(shape)
            p.prism(shape,-.106,.109,"turf2" if j else "turf1")
            q.prism(rim,-.037,.123,"stone")
            y0=a if side>0 else b
            # Split the physical boundary into a body and inset ends.
            for x,y,w,dep in (((l+r)*.5,(a+b)*.5,r-l,b-a-rad*2.),
                              ((l+r)*.5,(a+b)*.5,r-l-rad*1.32,b-a)):
                c.obstacle(key,*d.world(x,y),w,dep,d.Z+.019,.81,d.ANGLE)
            hedge=[(l+2.74+k*.911,y0+side*.791) for k in range(5)]
            hedge.extend((r-.817,y0+side*(1.644+k*.963)) for k in range(7))
            hedge.append((l+1.968,y0+side*1.248))
            for n,(x,y) in enumerate(hedge):
                kit.repeat(p,"road_hedge"+str(n%3),(x,y,.109,n*2.399),
                           clipped_shrub,0.,0.,0.,.71,.894,673+n%3,(1,0,1)[n%3],detail=0)
        for j,(x,y,conifer,size) in enumerate(g.ROW):
            z=.05 if x<g.WEST else .109
            tree(x,y,z,j,conifer,size,g.LIMB_LIFT if j in g.HIGH_BRANCHES else 0.,
                 upright=j in g.UPRIGHT)
            q.cyl(x,y,z-.024,.637+.057*sin(1.31*j),.031,"soil" if j%3 else "peat",14)


def recycling(p):
    # Sheltered mouths with dark inset trays and a stainless separator.
    p.box(0.,0.,.049,1.235,.541,.103,"concrete")
    p.box(0.,0.,.42,1.073,.422,.68,"chrome_edge")
    for sign in (-1,1):
        x=.264*sign
        for side in (-1,1):
            p.box(x,side*.219,.414,.459,.024,.586,"gunmetal")
            p.box(x,side*.234,.42,.355,.009,.336,"canopy_cyan" if sign<0 else "smoke")
            for z in (.369,.409):
                p.box(x,side*.242,z,.283,.008,.011,"chalk")
        p.box(x,0.,.761,.413,.343,.022,"ink")
        p.box(sign*.528,0.,.91,.048,.432,.296,"brushed")
    p.box(0.,0.,.921,.058,.439,.341,"brushed")
    p.box(0.,0.,1.077,1.157,.475,.057,"brushed")
    p.box(0.,0.,1.116,.83,.356,.041,"smoke")


def furniture(c,kit):
    key=kit.key
    with place(c,key,"turnouts",0.,0.) as p:
        for x,y,angle in ((-21.269,22.658,.084),(-22.777,-29.501,-.581)):
            kit.repeat(p,"bins",(x,y,0.,angle),recycling,detail=0)
            c.obstacle(key,*d.world(x,y),1.217,.552,d.Z,1.126,d.ANGLE+angle)
        with p.at(-23.568,-29.948,0.,-.581):
            p.box(0.,0.,.398,.467,.433,.796,"court_yellow")
            p.box(0.,0.,.793,.524,.479,.071,"bright_gold")
            p.box(0.,0.,.848,.232,.312,.037,"yellow")
            p.box(0.,.223,.568,.205,.017,.164,"notice_blue")
        c.obstacle(key,*d.world(-23.568,-29.948),.497,.462,d.Z,.85,d.ANGLE-.581)
        # The north pole carries two banner leaves. Preserve their sizes,
        # use a plain band and independent lettering on the two faces.
        with p.at(*g.LAMPS[0]):
            for sign0,word in ((-1,"爱国"),(1,"敬业")):
                x=sign0*.391
                p.box(x,0.,2.857,.631,.022,1.767,"pearl")
                for y in (-.02,.02):
                    p.box(x,y,2.031,.634,.024,.106,"red_lacquer")
                for h in (1.965,3.754):
                    p.box(x,0.,h,.842,.046,.034,"chrome")
                for k in (0,1):
                    sign(p,word,x,.011*(2*k-1),2.881,.275,"weathered_ink",
                         yaw=k*pi,spacing=1.784,vertical=True,serif=True,thick=.006)


def understory(c,kit):
    """Patchy shade and short grass at the western, unkerbed edge."""
    rng=Random(9103)
    with place(c,kit.key,"shaded_bed",0.,0.,detail=1) as p:
        for j,(x,y,kind,t) in enumerate(g.ROW):
            if x>g.WEST:continue
            l,r,a0,b0=next(s for s in g.SOD if s[0]<x<s[1] and s[2]<y<s[3])
            wide=min(1.23 if abs(y)>13 else 1.611,.9*min(x-l,r-x,y-a0,b0-y))
            bank,edge=[],[]
            for k in range(28):
                a=k*pi/14
                d0=wide*(.751+.129*sin(a*3+j)+.093*cos(a*7)+rng.uniform(-.085,.091))
                bank.append((x+d0*cos(a),y+d0*sin(a)))
                d1=d0*(.586+.193*cos(a*4))
                edge.append((x+d1*cos(a),y+d1*sin(a)))
            p.prism(bank,.019,.0525,"turf_dust" if j%3==0 else "turf0")
            p.prism(edge,.013,.0568,"dirt")
        for k in range(1390):
            a=k*2.39996
            u=rng.uniform(-48.23,-39.22)
            v=rng.uniform(-12.462,6.01)
            if (-44.678<u<-43.902 and -2.79<v<1.91):continue
            color=rng.choice(("bark","turf0","trunk_olive","dirt","leaf3_2","turf_straw"))
            with p.at(u,v,.05,a):
                w=rng.uniform(.024,.063)
                if k%4==0:
                    for j in range(3):
                        p.panel([(-.008,0.,-.004),(.009,0.,-.004),
                                 (.038*sin(j*2.1),.058*cos(j*2.1),.038+.81*w)],"hedge2")
                else:
                    mid=(w,.027,.009)
                    p.add([(-w,0.,-.001),(0.,-w*.48,.014),mid,(.01,w*.37,.012),(0.,0.,.007)],
                          [(0,1,4),(1,2,4),(4,2,3),(3,0,4)],color)


def crossing(c,kit,tree):
    beds(c,kit,tree)
    kiosks(c,kit)
    furniture(c,kit)
    understory(c,kit)

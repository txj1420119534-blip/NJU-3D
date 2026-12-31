"""Century stone, dressed-stone planter, commemorative panel and street furniture."""
from math import atan2,cos,pi,sin,tau
from random import Random
import numpy as np
import shapely as sh
from details import sign
import lion_site as t
import lion_garden


def plaque(c,key):
    from century_road import faced
    from karst import sculpt
    p=c.part(key,"pedestal")
    stone=c.part(key,"rock")
    f=c.part(key,"masonry",1)
    d=c.part(key,"characters",1)
    w=t.SPAN/2
    rng=Random(10502)
    with p.at(t.X,t.Y,t.CUT),f.at(t.X,t.Y,t.CUT),d.at(t.X,t.Y,t.CUT):
        # Front panel and the two returns extend below the sloping lawn.
        p.block(-w,w,.024,3.024,-1.88,-.028,"jasper_red")
        p.block(-w,w,0,.117,-1.63,-.013,"jasper_red")
        p.block(-w,w,.001,3.045,-.038,0.,"jasper_rim")
        for side in (-1,1):
            f.box(side*(w-.01),-.006,-.742,.016,.009,1.453,"jasper_rim")
        p.block(w,5.441,.314,3.67,-1.778,-.225,"socle")
        p.block(-w,5.441,3.024,3.67,-1.731,-.225,"socle")
        p.block(-w,5.48,3.015,3.689,-.238,-.174,"retaining_sand")
        p.block(w,5.48,.292,3.027,-.234,-.174,"retaining_sand")
        p.block(2.085,5.382,.397,3.683,-.175,-.112,"soil")
        for a,b,zx,zy,angle in [(w,5.432,0.,.314,0.),
                                  (.321,3.66,5.441,0.,pi/2),
                                  (0.,7.438,5.441,3.67,pi),
                                  (0.,.646,-w,3.67,-pi/2)]:
            with f.at(zx,zy,0.,angle):
                faced(f,a,b,0.,1.333/2.548,0.,0.,rng,
                      profile=lambda x,y,k:(x,y,-1.546+2.548*k))
        # Generic typeset text. Do not trace a logo, invent illegible
        # names or attribute a particular donor from these few pixels.
        sign(d,"世纪雄狮",.446,-.003,-.482,.298,"bright_gold",spacing=1.171,serif=True,thick=.011)
        sign(d,"贺母校百年华诞",-.486,-.004,-.143,.157,"sign_gold",spacing=1.031,serif=True,thick=.008)
        sign(d,"100",-1.517,-.003,-.421,.409,"sign_gold",spacing=.57,serif=True,thick=.012)
        for a,wid,z in [(-1.539,.558,-.754),(-1.539,.356,-.807),
                         (1.152,1.033,-.997),(1.394,.542,-1.111)]:
            d.box(a,-.005,z,wid,.012,.014,"gold")
    with stone.at(t.X,t.Y,t.CUT):
        sculpt(stone)
    c.obstacle(key,t.X+1.724,t.Y+1.848,7.504,3.749,t.CUT-1.966,5.273)


def notice(c,key,s):
    p=c.part(key,"kiosk")
    f=c.part(key,"fittings",1)
    left,right=t.POSTS
    x,y=np.mean([left,right],axis=0)
    z=s.z(x,y)+lion_garden.RAISE
    theta=atan2(right[1]-left[1],right[0]-left[0])
    half=np.linalg.norm(np.subtract(right,left))/2.
    with p.at(x,y,z,theta),f.at(x,y,z,theta):
        for a in (-half,half):
            p.cyl(a,0.,-.191,.047,2.718,"rail",10)
            f.cyl(a,0.,2.522,.06,.042,"chrome_edge",10)
            f.cyl(a,0.,-.061,.089,.182,"foundation",10)
            for h in (.516,.711,2.341):
                f.cyl(a,0.,h,.058,.056,"brushed",10)
        for h in (.418,.634,2.38):
            p.tube((-half,0.,h),(half,0.,h),.036,"metal",8)
        pts=[(u*half,0.,2.42+.431*(1-u*u)) for u in np.linspace(-1.,1.,21)]
        for a,b in zip(pts,pts[1:]):f.tube(a,b,.022,"brushed",8)
        p.box(0.,0.,.524,1.79,.041,.163,"metal")
        p.box(0.,0.,1.518,1.798,.055,1.656,"chalk")
        for side in (-1,1):
            f.box(0.,.032*side,2.121,1.673,.015,.164,"pale_script")
            for j in range(5):
                f.box(-.381,.035*side,1.866-j*.177,.524,.014,.091,"guide_blue" if j%2 else "canopy_fold")
                f.box(.307,.035*side,1.866-j*.177,.656,.014,.041,"pale_script")
            f.box(0.,.034*side,.884,1.666,.016,.118,"canopy_zinc")
    c.obstacle(key,float(x),float(y),2.059,.174,z-.139,3.049,theta)


def pole(c,key,s):
    p=c.part(key,"column")
    x,y=t.LAMP
    z=s.z(x,y)+lion_garden.RAISE
    with p.at(x,y,z):
        p.frustum(0.,0.,-.152,.125,.097,1.622,"metal",14)
        p.frustum(0.,0.,1.47,.092,.063,6.711,"porcelain",14)
        for h,r in ((.026,.157),(1.391,.106),(1.455,.104),(1.545,.1),(1.648,.091)):
            p.cyl(0.,0.,h,r,.041,"metal",14)
        p.box(.077,.102,2.282,.369,.128,.364,"pearl")
        p.box(.124,.032,2.26,.248,.031,.293,"metal")
        for h in (2.01,2.458):
            p.box(.064,.037,h,.308,.117,.042,"stone")
        for dx,dy,l in ((0.,-1.,1.),(-1.,0.,.826)):
            x1,y1=dx*l,dy*l
            p.tube((0.,0.,7.794),(x1,y1,8.431),.042,"metal",8)
            p.tube((0.,0.,8.171),(x1,y1,8.431),.031,"metal",8)
            p.tube((x1,y1,8.431),(x1*1.455,y1*1.455,8.544),.041,"brushed",8)
            p.oval(x1*1.631,y1*1.631,8.581,.155+.238*abs(dx),
                   .164+.237*abs(dy),.107,"stone",12,6)
            p.box(x1*1.627,y1*1.627,8.487,.184+.256*abs(dx),.184+.271*abs(dy),.044,"beam")
    c.obstacle(key,x,y,.331,.331,z-.164,8.828)


def cameras(c):
    for name,title,rise in (("StoneFacade","题铭正面",-16.),("StoneReverse","石身背面（推定）",16.)):
        c.camera(name,"世纪雄狮 · "+title,(t.X+1.697,t.Y+rise,-.074),
                 (t.X+1.697,t.Y+1.673,-.074),ortho=10.073)
    c.camera("NoticeAcross","育英路 · 路北看宣传栏",(-195.623,-146.73,-.684),
             (-194.667,-168.91,-.498),24.)
    c.camera("NoticeDeck","育英路 · 从台上回望东口",(-205.1,-167.643,-.508),
             (-191.378,-168.415,-.744),21.)
    c.camera("NoticeStep","育英路 · 东段靠街台阶",(-181.573,-161.462,-1.127),
             (-188.683,-166.691,-1.275),27.)
    c.camera("NoticeLeft","行知路 · 自行车停放点向北",(-171.883,-184.524,-1.884),
             (-174.194,-167.977,-1.83),26.)
    c.camera("NoticeBack","育英路 · 宣传栏背面推定",(-191.921,-176.405,-.204),
             (-195.941,-169.626,-.633),22.)
    c.camera("NoticePlan","育英路 · 台地与坡道",(-172.921,-146.802,32.453),
             (-190.149,-164.764,-1.986),27.)
    c.camera("StoneFront","世纪雄狮 · 育英路正面",(-168.295,-145.611,-.863),
             (-168.626,-135.688,.163),32.)
    c.camera("StoneCorner","世纪雄狮 · 题铭和挡墙东侧",(-161.033,-140.914,-.391),
             (-168.133,-135.192,.139),26.)
    c.camera("StoneBack","世纪雄狮 · 林下北侧推定",(-165.186,-128.339,-.312),
             (-168.765,-135.187,.153),26.)
    c.camera("StoneLeft","世纪雄狮 · 西侧形态推定",(-175.484,-136.876,-.24),
             (-168.335,-135.1,.149),25.)
    c.camera("StoneRise","桃花山 · 东南口",(-150.769,-135.47,12.688),
             (-169.881,-137.353,-.532),24.17)


def build(c,s):
    key=c.group("lion","世纪雄狮",kind="prop",ref="VR 2-01 / 2-07 · 202409 guide",
                xy=(t.X,t.Y+1.428),confidence="two views, inferred sections")
    plaque(c,key)
    cameras(c)
    side=c.group("lionVerge","桃花山东南口 · 公告栏与双臂灯","prop","VR 2-01 / 2-07",
                 (-172.139,-147.388),"estimated")
    notice(c,side,s)
    pole(c,side,s)
    s.reserve.append(sh.box(-193.,-150.37,-157.775,-127.47))
    lion_garden.build(c,s)
    import notice_gallery
    notice_gallery.build(c,s)

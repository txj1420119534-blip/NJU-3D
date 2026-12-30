"""Recessed school windows fitted into strips of ceramic-faced masonry.

The recurring sash is placed at the opening in the host wall's local frame.
Spandrels and piers never cross the window recess. The closed rooms behind
these frames use a dark backing and glass proxy, not a fitted room plan.
"""
from math import atan2,pi


class SchoolWalls:
    def __init__(self,campus,key):
        self.campus=campus
        self.key=key
        self.lists={}

    def repeat(self,part,name,pose,build,*args,detail=1):
        if name not in self.lists:
            m=self.campus.part(self.key,name,detail)
            build(m,*args)
            self.lists[name]=m
        x,y,z,turn=pose
        c,s=part.matrix[-2:]
        self.campus.instance(self.lists[name],*part.pos(x,y,z),turn+atan2(s,c))

    def window(self,part,x,z,w,h,*,guard=False,panels=None,sash="rail",seed=0):
        k=panels or max(2,round(w/.732))
        style=(int(seed)%7)
        group=int(style in (1,2,4))+2*int(style in (5,6))
        name=f"sash{round(w*1000)}x{round(h*1000)}n{k}_{group}_{sash}{int(guard)}"
        self.repeat(part,name,(x,0.,z,0.),casement,w,h,k,sash,group,guard,detail=0)

    def face(self,p,x,y,yaw,start,end,bottom,roof,levels,bays,
             skirting=None,colour="white_tile",guard=True,sash="rail",seed=0,
             depth=.372,breaks=None,crown=True):
        """Local x follows the wall. Positive y enters the building.

        A break is a list of open spans in a particular storey. Its sill and
        head are given by that storey's 'levels', with no automatic window.
        """
        def fill(i,j,a,b,m):
            if b-a>1.e-5 and j-i>1.e-5:p.block(i,j,0.,depth,a,b,m)
        with p.at(x,y,0.,yaw):
            z=bottom
            if skirting is not None:
                if skirting>levels[0][0]+.0001:raise ValueError("Sill below dado")
                fill(start,end,z,skirting,"sandstone")
                z=skirting
            for j,(lo,hi) in enumerate(levels):
                if lo<z-.0001 or hi>roof:raise ValueError((start,lo,hi,roof,z))
                fill(start,end,z,lo,colour)
                past=start
                open_level=breaks and j in breaks
                spans=breaks[j] if open_level else bays
                for i,pair in enumerate(spans):
                    at,w=pair[:2]
                    a,b=at-w/2,at+w/2
                    if a<past-.0001 or b>end+.0001:raise ValueError((at,w,start,end,past))
                    fill(past,a,lo,hi,colour)
                    if not open_level:
                        self.window(p,at,lo,w,hi-lo,guard=guard and j==0,
                                    panels=pair[2] if len(pair)>2 else None,
                                    sash=sash,seed=seed+j*3+i*5)
                    past=b
                fill(past,end,lo,hi,colour)
                z=hi
            fill(start,end,z,roof,colour)
            if crown:
                p.box((start+end)*.5,.156,roof-.022,end-start+.046,.419,.077,"stone")

    def ac(self,p,x,y,z,yaw=0.):
        self.repeat(p,"condenser",(x,y,z,yaw),condenser)

    def slab(self,p,u1,u2,v1,v2,b,h,cover=None):
        # Roof membrane inset to expose the parapet and coping.
        p.block(u1,u2,v1,v2,b-.27,b,"concrete")
        (cover or roof)(p,u1,u2,v1,v2,h-.39)
        for x in (u1+.156,u2-.156):
            p.box(x,(v1+v2)/2,h-.26,.209,v2-v1,.473,"cool_tile")
        for y in (v1+.118,v2-.118):
            p.box((u1+u2)/2,y,h-.26,u2-u1-.099,.209,.473,"cool_tile")


def roof(p,l,r,b,t,z,finish="membrane"):
    """Separate felt joins and patched areas behind the parapet."""
    p.block(l+.14,r-.14,b+.14,t-.14,z-.34,z,finish)
    along_u=r-l>t-b
    w,d=(t-b,r-l) if along_u else (r-l,t-b)
    with p.at((l+r)/2,(t+b)/2,z,pi/2 if along_u else 0.):
        n=max(2,round((w-.442)/1.078))
        for j in range(1,n):
            q=(w-.442)*(j/n-.5)
            p.box(q,0.,.005,.022,d-.46,.018,"slate" if j%4 else "rail")
        for j in range(1,round(d/6.831)):
            p.box(0.,j*d/round(d/6.831)-d*.5,.009,w-.442,.049,.017,"smoke")
        for j in range(max(1,int(d/4.58))):
            q=(-.36+.184*(j*7%5))*w
            a=(j+.61)*d/max(1,int(d/4.58))-d*.5
            p.top(q,a,.003,.748,.59+(j%3)*.31,"slate" if j%2 else "smoke")


def casement(p,w,h,n,trim,kind,guard):
    a=w*.5
    spacing=w/n
    top=h*.697
    # The window is 143 mm behind the reveal. Each pane has a separate
    # return, sill, lintel, top light and the appropriate intermediate post.
    p.box(0.,.304,.5*h,w,.077,h,"ink")
    p.box(0.,.068,.008,w+.067,.256,.069,"stone")
    for x in (-a+.038,a-.038):
        p.box(x,.189,h/2,.077,.163,h,trim)
    for z in (.073,top,h-.041):
        p.box(0.,.167,z,w,.096,.066,trim)
    for i in range(n-1):
        x=(i+1)*spacing-a
        p.box(x,.166,h*.5,.057,.101,h,trim)
        if i%2==1:p.box(x,.136,h*.374,.102,.111,h*.651,trim)
    for i in range(n):
        x=(i+.5)*spacing-a
        albedo=("pane1","pane0","pane2","pane1","pane2","pane2","pane3")[(i*7+i//2+kind)%7]
        if kind==2 and 0<i<n-1 and i not in (2,3):albedo="pane4"
        p.box(x,.238,(h+top)/2,spacing-.036,.031,h-top-.03,"pane"+str(1+kind))
        if kind==1 and i in (0,n-2):
            # An awning leaf projects outwards from its top hinge.
            l,r=x-spacing*.5+.034,x+spacing*.5-.034
            p.panel([(l,.016,.11),(r,.016,.11),(r,.221,top-.013),(l,.221,top-.013)],albedo)
            p.box(x,.012,.112,spacing-.048,.052,.053,trim)
            for u in (l,r):p.tube((u,.012,.113),(u,.218,top-.014),.026,trim,5)
        else:
            p.box(x,.209,(top+.08)*.5,spacing-.039,.038,top-.087,albedo)
            if kind==2 and i%4==0:
                for j in range(4):
                    p.wall(x-spacing*.44+j*spacing*.089,.185,top*.51,
                           spacing*.086,top*.862,"smoke" if j%2==0 else "weatherbar")
    if guard:
        nbar=round(w/.12)
        for j in range(1,nbar):
            # Thin rectangular bars with a shallow return on the shadow side.
            x=-a+j*w/nbar
            p.box(x,.049,h*.5,.016,.023,h-.052,"chrome_edge")
        for v in (.114,top,h-.091):
            p.box(0.,.041,v,w,.03,.029,"chrome_edge")


def condenser(p):
    p.box(0.,-.345,.38,.966,.477,.752,"pearl")
    p.box(.302,-.593,.394,.242,.019,.666,"stone")
    p.box(-.131,-.591,.405,.638,.026,.665,"metal")
    with p.at(-.124,-.601,.411):
        p.tube((0.,-.023,0.),(0.,.012,0.),.292,"rail",16)
        for i in range(1,12):
            p.box(0.,-.032,(i-6)*.049,.629,.018,.016,"cool")
        for u in (-.25,0.,.25):
            p.box(u,-.031,0.,.021,.024,.65,"metal")
    for j in (-.326,.326):
        p.box(j,-.316,-.035,.047,.643,.058,"rail")
        p.tube((j,-.527,-.037),(j,0.,-.368),.025,"rail",6)
    p.tube((.482,-.296,.153),(.61,-.153,.21),.044,"stone",7)
    p.tube((.61,-.153,.21),(.61,-.024,.52),.044,"stone",7)


def antenna(p,x,y,z,h=1.61):
    p.box(x,y,z+.12,.534,.466,.24,"stone")
    p.cyl(x,y,z+.21,.051,h,"rail",8)
    p.box(x,y,z+h*.79,.238,.176,h*.73,"pearl")
    p.tube((x-.133,y+.11,z+.052),(x,y,z+h*.38),.02,"ink",5)


def coping(f,x,y,z,l,theta=0.):
    with f.at(x,y,z,theta):
        n=max(1,round(l/1.62))
        f.box(0.,0.,.245,l,.046,.043,"rail")
        for k in range(n+1):
            f.box(-l/2+l*k/n,0.,.12,.032,.031,.25,"rail")

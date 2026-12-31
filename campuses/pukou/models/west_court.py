"""The four wings of Xiping. See survey/xiping.py and notes/west.md.

An individual pitched wing uses X along the ridge and Y towards the court.
The standing seams, repairs and door bays are editable interpretations.
"""
from math import cos,sin,pi,hypot,atan2
from random import Random

import dining as g
import jinling_lane
import xiping as x
from residence_wings import place
from masonry import SchoolWalls
from avenue_plants import broadleaf,cedar

Q=pi/2
KEY="xiping"
BASE=x.SITE


def barrier(c,key,u,v,w,d,z,h,yaw=0.):
    c.obstacle(key,*g.world(u,v),w,d,g.Z+z,h,g.ANGLE+yaw)


def slope(p,l,r,b,t,z0,z1,h,mat):
    top=((l,b,z0),(r,b,z0),(r,t,z1),(l,t,z1))
    p.add([(a,y,z-h) for a,y,z in top]+list(top),
          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def panels(p,q,a,b,top,eave,index):
    """Two slopes. The long dark strips follow the slope, not the ridge."""
    rng=Random(821+index*113)
    n=round(2*a/.973)
    step=2*a/n
    for side in (-1,1):
        v,u=sorted((0.,side*b))
        def z(y):return top+(eave-top)*abs(y/b)
        slope(p,-a,a,v,u,z(v),z(u),.18,"clad")
        for j in range(n):
            left=-a+j*step
            tone=rng.random()
            if index<4 and side<0: # the narrow outside faces have dark repair strips
                m=("clad" if tone<.134 else "stone" if tone<.263 else "seam" if tone<.48
                   else "flag_dusk" if tone<.57 else "smoke" if tone<.66 else "shadowline")
            elif index==6:
                m=("stone" if tone<.16 else "smoke" if tone<.51 else "slate" if tone<.74 else "shadowline")
            else:
                m=("clad" if tone<.21 else "stone" if tone<.42 else "cool" if tone<.58
                   else "smoke" if tone<.77 else "slate" if tone<.9 else "shadowline")
            slope(p,left+.012,left+step-.015,v,u,z(v)+.021,z(u)+.021,.026,m)
            # Spliced sheets differ in length. Leave continuous gutters.
            if rng.random()<.36:
                t=rng.uniform(.12,.81)
                y=v+(u-v)*t
                slope(q,left+.031,left+step-.035,v+.039,y,z(v+.039)+.029,z(y)+.029,
                      .015,"smoke" if j%3 else "cool")
            slope(q,left-.014,left+.014,v,u,z(v)+.054,z(u)+.054,.081,"weatherbar")
        p.box(0.,side*b,eave-.092,2*a+.082,.123,.236,"pearl")
        q.box(0.,side*(b+.074),eave-.033,2*a+.083,.066,.066,"rail")
        for end in (-1,1):
            slope(p,end*a-.047,end*a+.047,v,u,z(v)+.066,z(u)+.066,.239,"stone")
            pipe=end*(a-.414)
            q.tube((pipe,side*b,eave-.158),(pipe,side*(b-.17),eave-.458),.064,"metal")
            q.cyl(pipe,side*(b-.17),.118,.061,eave-.572,"metal",8)
            for level in (.406,1.98,eave-.62):
                q.box(pipe,side*(b-.173),level,.155,.156,.046,"brushed")
    p.box(0.,0.,top+.041,2*a+.16,.271,.122,"pearl")


def gable(p,a,r,e,t):
    pts=[(side*u,v,h) for side,u in [(-1,a-.19),(1,a-.19)]
         for v,h in ((-r+.195,e-.201),(r-.195,e-.201),(0.,t-.152))]
    p.add(pts,[(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],"ivory_tile")


def door(p,x,z,w,h,mat="ink"):
    """Closed door and small clerestory. Face towards local -Y."""
    p.box(x,.107,z+h*.5,w,.054,h,mat)
    for i in (-1,1):
        p.box(x+i*w*.491,.052,z+h*.5,.087,.139,h+.042,"pearl")
        p.box(x+i*.073,.015,z+1.01,.024,.052,.316,"brushed")
    p.box(x,.037,z+h-.19,w-.073,.041,.376,"pane2")
    for a in (h-.382,h):p.box(x,.029,z+a,w+.041,.142,.054,"pearl")
    p.box(x,.036,z+.5*h,.036,.061,h,"rail")


def inside(p,kit,a,b,e,index,large):
    """Window rhythm underneath the courtyard verandas."""
    y=b-.21
    lo=-a+.19
    end=a-.19
    n=max(3,round(a*.593))
    dx=(end-lo)/n
    with p.at(0.,y,0.,pi):
        for k in range(n):
            left=lo+k*dx
            mid=left+dx*.5
            if k==(n-1)//2 or (large and k%4==0):
                w=min(1.67,dx*.62)
                p.block(left,mid-w/2,0.,.312,-.219,e-.147,"ivory_tile")
                p.block(mid+w/2,left+dx,0.,.312,-.219,e-.147,"ivory_tile")
                p.block(mid-w/2,mid+w/2,0.,.312,2.785,e-.147,"ivory_tile")
                door(p,mid,.091,w,2.692,"pane0" if (index+k)%3 else "ink")
            else:
                kit.face(p,0.,0.,0.,left,left+dx,-.212,e-.147,[(1.08,2.862)],
                         [(mid,min(dx*.648,2.192),3)],.459,"ivory_tile",False,"pearl",index+k,
                         crown=False)
                if (k+index)%3==1:kit.ac(p,mid+.136,0.,.201)
        p.box(0.,-.03,3.089,2*a-.234,.081,.13,"sandstone")


def veranda(c,p,q,u,v,yaw,a,b,e,index):
    # The columns are outside the classroom envelope and have their own
    # collision volumes. Paths underneath remain open from end to end.
    top=min(3.72,e-.292)
    d=2.182 if index!=6 else 2.483
    p.block(-a,a,b-.24,b+d,-.242,.087,"concrete")
    p.block(-a,a,b-.24,b+d,top-.173,top,"stone")
    p.box(0.,b+d-.104,top-.201,2*a,.247,.417,"ivory_tile")
    n=round(a*.357)
    for i in range(n+1):
        a0=(a-.21)*(2*i/n-1)
        b0=b+d-.279
        p.box(a0,b0,(top-.153)/2,.35,.378,top-.153,"ivory_tile")
        p.box(a0,b0,.329,.405,.429,.488,"sandstone")
        q.box(a0,b0,top+.104,.081,.081,.319,"rail")
        x0,y0,_=p.pos(a0,b0)
        c.obstacle(KEY,x0,y0,.405,.429,g.Z,top,g.ANGLE+yaw)
        if i<n:
            mid=a0+(a-.21)/n
            q.box(mid,b+d*.464,top-.233,1.358,.238,.121,"tube_light")
            q.box(mid,b+d*.3,.088,.013,d+.196,.006,"dryjoint")
    q.box(0.,b+d-.279,top+.221,2*a-.376,.044,.043,"rail")
    q.box(0.,b+d-.041,.06,2*a,.152,.093,"sandstone")

def wing(c,kit,name,index,u,v,w,r,t,e,yaw):
    a=w*.5
    barrier(c,KEY,u,v,w-.321,r*2-.309,-.22,e+.22,yaw)
    with place(c,KEY,name,u,v,yaw) as p,place(c,KEY,name+"_trim",u,v,yaw,1) as q:
        p.block(-a+.19,a-.19,-r+.18,r-.18,-.476,.091,"sandstone")
        # The clear spans are deep enough to see the clerestories in relief.
        p.block(-a+.19,a-.19,-r+.18,r-.18,e-.386,e-.165,"pearl")
        for side in (-1,1):
            p.box(side*(a-.339),0.,(e-.351)*.5,.31,2*r-.38,e+.036,"ivory_tile")
            p.box(side*(a-.178),0.,.392,.046,2*r-.361,.569,"sandstone")
            p.box(side*(a-.172),0.,e-.277,.078,2*r-.327,.232,"pearl")
        inside(p,kit,a,r,e,index,index==6)
        low=1.163 if index!=5 else 1.731
        high=min(e-.611,low+2.077)
        n=round(w/3.689)
        windows=[((w-.738)*((i+.5)/n-.5),1.886 if index<4 else 2.206,3) for i in range(n)]
        if index==5:windows=windows[2:] # entrance projection and its stair
        kit.face(p,0.,-r+.201,0.,-a+.188,a-.188,-.246,e-.146,
                 [(low,high)],windows,.619,"ivory_tile",False,"pearl",index)
        for i,(y,_,_) in enumerate(windows):
            if i%3==1 and index!=5:kit.ac(p,y-.22,-r+.192,.223)
        p.box(0.,-r+.204,high+.211,w-.338,.19,.092,"pale")
        gable(p,a,r,e,t)
        panels(p,q,a,r,t,e,index)
        veranda(c,p,q,u,v,yaw,a,r,e,index)


def flat(c,kit,name,u,v,w,d,h,turn=0.,windows=True):
    """Low annex or enclosed link. Local X along its long side."""
    a,b=w/2,d/2
    barrier(c,KEY,u,v,w,d,-.35,h+.35,turn)
    with place(c,KEY,name,u,v,turn) as p,place(c,KEY,name+"_cover",u,v,turn,1) as q:
        p.block(-a,a,-b,b,-.42,.097,"sandstone")
        for j in (-1,1):
            p.box(j*(a-.137),0.,h*.5,.274,d,h,"ivory_tile")
        n=max(1,round(w/3.55))
        for side in (-1,1):
            with p.at(0.,side*b,0.,0. if side<0 else pi):
                if windows and side<0:
                    bays=[((w-.61)*(k/n+.5/n-.5),1.556,2) for k in range(n)]
                    kit.face(p,0.,0.,0.,-a+.26,a-.26,-.229,h-.19,
                             [(1.125,min(h-.52,3.002))],bays,.45,"ivory_tile",False,"pearl")
                else:
                    p.box(0.,.144,h*.5,w-.534,.29,h,"wall")
        p.box(0.,0.,h-.135,w+.118,d+.118,.299,"pearl")
        p.box(0.,0.,h+.021,w-.273,d-.29,.064,"stone")
        for j in range(1,int(w)):
            q.box(-a+j,0.,h+.069,.025,d-.25,.059,"rail")
        for j in (-1,1):
            p.box(0.,j*b,h+.08,w+.057,.133,.205,"pale")
            p.box(j*a,0.,h+.08,.133,d,.205,"pale")
            for y in (-b+.427,b-.427):
                q.box(j*(a-.316),y,h+.172,.133,.109,.279,"metal")
            q.box(j*(a-.316),0.,h+.321,.037,d-.852,.037,"rail")


def cross(c):
    """Entrance canopy. Two parallel edges, leaving the door axis clear."""
    y=x.EAST[0]+x.EAST[2]+.5*x.EAST[3]
    l,r=-80.211,-57.936
    d=x.EAST[3]-.184
    with place(c,KEY,"street_portico",0.,y) as p:
        p.block(l,r,-d/2,d/2,3.693,3.948,"pale")
        p.block(l+.142,r-.14,-d/2+.166,d/2-.166,3.948,3.976,"seam")
        p.box(r,0.,3.942,.205,d+.086,.576,"ivory_tile")
        p.box(l,0.,3.842,.205,d+.086,.423,"ivory_tile")
        for j in (-1,1):
            b=j*(d/2-.238)
            p.box((l+r)/2,b,3.582,r-l,.242,.34,"pearl")
            for a in (l+.297,-69.342,r-.371):
                p.box(a,b,1.793,.365,.35,3.598,"pearl")
                p.box(a,b,.373,.414,.405,.746,"sandstone")
                barrier(c,KEY,a,y+b,.414,.405,0.,3.69)
        for k in range(4):
            p.box(l+2.2+k*5.861,0.,3.598,.41,1.02,.155,"tube_light")
        for k in range(1,21):
            p.box(l+k*1.079,0.,3.993,.031,d-.108,.051,"stone")
        p.block(-81.046,-56.991,-d/2,d/2,-.258,.041,"stair")


def stair(c):
    east,y,w,t,h,n=x.FLIGHT
    west=east-w
    base=x.BASE_STEP
    head=y-(n-1)*t
    z=x.HIGH
    with place(c,KEY,"east_steps",0.,0.) as p:
        p.block(west-.408,east+.176,y,y+2.333,-.31,base,"stair")
        p.block(west-.15,east+.045,x.END,head,-.326,z,"granite")
        for k in range(n-1):
            a=y-k*t
            p.block(west,east,a-t,a,-.357,base+(k+1)*h,"granite")
        # The upper landing is the eleventh tread, not a coincident slab.
    with place(c,KEY,"east_step_trim",0.,0.,detail=1) as p:
        for k in range(n):
            a=y-k*t
            p.box(east-w/2,a-.026,base+(k+1)*h-.014,w+.014,.073,.041,"stair")
        # Rail control follows the measured rake.
        rx=east-.048
        for top in (.312,.562,.982):
            p.tube((rx,y,base+h+top),(rx,head,z+top),.027,"chrome",8)
            p.tube((rx,head,z+top),(rx,x.END,z+top),.027,"chrome",8)
            p.tube((rx,x.END,z+top),(west,x.END,z+top),.027,"chrome",8)
        for k in (0,3,7,10):
            p.cyl(rx,y-k*t-.026,base+k*h,.034,h+.99,"brushed",8)
        for a in (head-1.512,x.END):
            p.cyl(rx,a,z-.058,.036,1.073,"chrome",8)
    with place(c,KEY,"east_return",0.,0.) as p:
        # Back of this landing is obscured. Treat the side door as closed.
        p.block(-62.151,west-.032,x.END-.051,y+.053,-.198,z+.027,"stone")
        p.block(-62.11,west-.128,x.END-.149,head+.178,z,4.318,"ivory_tile")
        p.block(-62.206,west+.61,x.END-.295,head+.484,4.069,4.232,"pale")
        with p.at(west+.019,.5*(x.END+head),0.,Q):
            door(p,0.,z,1.463,2.193,"pane0")
        p.box(west-.101,x.END,z+.469,.195,.091,1.031,"rail")
    barrier(c,KEY,(west-62.164)/2,(x.END+y)/2,west+62.159,y-x.END+.123,-.15,4.419)
    barrier(c,KEY,east-.05,(y+x.END)*.5,.087,y-x.END,-.12,z+1.1)
    barrier(c,KEY,east-w/2,x.END,w,.114,-.1,z+1.1)

def plant(c,key,a,b,z,kind,i,scale):
    if kind=="palm":
        from landscape import palm
        name="palm"
    else:
        name=kind+str(i%2)
    p=c.part(key,name)
    if not p.vertices:
        if kind=="palm":palm(p,Random(92))
        elif kind=="fir":cedar(p,i%2)
        else:broadleaf(p,i%2,(0,2)[i%2])
    c.instance(p,*g.world(a,b,z),i*2.39996,scale)
    barrier(c,key,a,b,.493*scale,.493*scale,z-.15,1.86*scale)


def yard(c):
    # Four lawns broken by a cross. Drive and paving kept below the
    # veranda slabs. The circle is interrupted by a square patch in 2-06_b.
    cx,cy=x.CENTRE
    with place(c,KEY,"court_paths",0.,0.) as p:
        p.block(-104.977,-79.549,cy-1.405,cy+1.405,-.266,.036,"walk")
        p.block(cx-1.376,cx+1.376,-105.214,-59.479,-.262,.033,"walk")
        p.cyl(cx,cy,-.187,2.64,.229,"concrete",20)
        p.box(cx,cy,.042,1.714,1.109,.024,"seam",.12)
        p.box(cx,cy,.055,1.588,.995,.023,"aggregate",.12)
        for v in (-101.589,-91.114,-70.446,-61.551):
            p.box(cx,v,.033,2.741,.031,.009,"weatherbar")
        for u in (-100.646,-85.127):
            p.box(u,cy,.037,.024,2.79,.008,"weatherbar")
        p.block(-57.08,jinling_lane.WEST+.05,cy-1.994,cy+1.994,-.26,.028,"concrete")
        p.block(-61.887,-58.341,-79.867,-40.154,-.23,.026,"walk")
        p.block(-61.643,-59.198,-102.491,-84.532,-.257,.018,"walk")
        p.block(-127.46,-123.796,-69.496,-57.289,-.266,.023,"light_walk")
        p.block(-50.919,-48.69,-132.84,-36.45,-.296,.019,"walk")
        p.block(-61.25,jinling_lane.WEST+.05,-68.824,-66.592,-.285,.031,"walk")
    with place(c,KEY,"garden",0.,0.,detail=1) as p:
        for j,(u,v) in enumerate([(-87.,-89.94),(-101.302,-68.535),(-87.061,-66.441),(-84.239,-98.44)]):
            for i in range(19):
                q=2.4*i
                r=.437*i**.5
                p.oval(u+r*cos(q),v+r*sin(q),.236-.04*r,.824,.766,.528-.082*r,
                       ("hedge","hedge2","leaf1_0")[i%3],7,3)
    for i,(u,v) in enumerate(((-89.19,-65.566),(-90.854,-98.927),(-84.346,-95.801))):
        plant(c,KEY,u,v,-.089,"palm",i,1.07-.061*i)
    for i,(u,v) in enumerate(((-84.889,-62.287),(-84.213,-102.185))):
        plant(c,KEY,u,v,-.089,"shade",i,.678)


def utilities(c,s):
    key=c.group("services","西平北侧 · 变电所与泵房",ref="2024 campus map · VR 2-06_l, 2-17_r",
                xy=g.world(-89.,-14.8),confidence="provisional")
    kit=SchoolWalls(c,key)
    u,v,w,d,h=x.UTILITY
    a,b=w/2,d/2
    with place(c,key,"flat_plant",u,v) as p:
        # Only the external form of the two small buildings is observed.
        p.box(0.,0.,.346,w,d,1.338,"rose_band")
        p.box(0.,0.,(h+.637)/2,w-.039,d-.051,h-1.34,"white_tile")
        p.box(0.,0.,h-.377,w-.044,d-.048,.071,"bitumen")
        for j in (-1,1):
            p.box(0.,j*(b-.088),h-.173,w,.176,.349,"slate")
            p.box(j*(a-.095),0.,h-.175,.19,d,.35,"slate")
            p.box(j*(a-.095),0.,h+.005,.203,d+.023,.017,"metal")
            p.box(0.,j*(b-.088),h+.004,w,.204,.021,"metal")
        for i in range(7):
            dx=(i-3)*2.54
            with p.at(dx,-b,0.):
                if i in (2,5):
                    with p.at(0.,-.163):door(p,0.,.09,1.664,2.787,"gunmetal")
                    p.box(0.,-.37,.022,1.814,.789,.273,"stair")
                else:
                    p.box(0.,-.01,2.093,1.231,.178,1.527,"ink")
                    for l in range(11):p.box(0.,-.112,1.414+l*.137,1.197,.057,.057,"rail")
            kit.ac(p,dx,b+.103,.368,pi)
            p.box(dx,b+.04,2.437,1.422,.142,1.579,"pane0")
            for i0 in (-1,0,1):p.box(dx+i0*.68,b+.116,2.437,.051,.073,1.603,"pearl")
    barrier(c,key,u,v,w,d,-.329,h+.33)
    u,v,w,d,t,e=x.PUMP
    with place(c,key,"pump",u,v) as p:
        a,b=w/2,d/2
        p.box(0.,0.,(e-.31)*.5,w-.52,d-.529,e+.09,"sand")
        p.box(0.,0.,.324,w-.449,d-.471,.795,"stone")
        gable(p,a,b,e,t)
        for j in (-1,1):
            l,r=sorted((0.,b*j))
            def z(y):return t-abs(y)/b*(t-e)
            slope(p,-a,a,l,r,z(l),z(r),.19,"tile")
            for k in range(-36,37):
                p.tube((k*.254,0.,t+.011),(k*.254,j*b,e+.011),.059,"gable_red" if k%4 else "roof_rust",5)
        p.box(0.,0.,t+.035,w+.169,.246,.146,"tile")
        for l in (-1,1):
            with p.at(0.,l*(b-.219),0.,pi if l>0 else 0.):
                with p.at(0.,-.13):door(p,0.,.046,2.002,2.4)
                for i in (-3,-2,-1,1,2,3):
                    p.box(i*2.614,-.017,1.912,1.442,.065,1.51,"bay_glass")
                    for k in (-1,0,1):p.box(i*2.614+.691*k,-.06,1.912,.048,.07,1.563,"pale")
    barrier(c,key,u,v,w-.468,d-.471,-.25,t+.25)
    with place(c,key,"aprons",0.,0.) as p:
        p.block(-113.22,-93.191,-20.454,-8.892,-.273,.03,"walk")
        p.block(-85.32,-63.858,-20.509,-8.47,-.282,.026,"walk")
        p.block(-105.156,-101.561,-34.217,-20.128,-.241,.018,"walk")
        p.block(-76.514,-72.842,-34.12,-20.32,-.214,.022,"walk")
        p.block(-105.143,jinling_lane.WEST+.049,-36.194,-32.492,-.26,.01,"walk")
    for j in range(8):
        u,v=-121.643+8.66*j,-26.535+.749*cos(j)
        if min(abs(u+103),abs(u+74))>3.5:
            plant(c,key,u,v,float(s.z(*g.world(u,v)))-g.Z,"fir",j,.331+.149*sin(j))

def build(c,s):
    c.group(KEY,"西平教学区 · 终身教育学院培训基地",
            ref="NJU 2024 · 2-20_f · 2-06_l,b · 2-17_r,f · w89782129 vicinity",
            xy=g.world(*x.CENTRE))
    kit=SchoolWalls(c,KEY)
    for i,(label,data,turn) in enumerate((("south",x.SOUTH,0.),("north",x.NORTH,pi),("east",x.EAST,Q))):
        start,normal,w,gap,r,t,e=data
        def pos(along):
            return (normal,along) if turn==Q else (along,normal)
        for j in range(2):
            wing(c,kit,label+str(j),i*2+j,*pos(start+w/2+j*(gap+w)),w,r,t,e,turn)
        if turn!=Q:
            flat(c,kit,label+"_link",*pos(start+w+.5*gap),gap-.19,2*r-.538,e-.372,turn,False)
            with place(c,KEY,label+"_pass",*pos(start+w+.5*gap),turn) as p:
                p.box(0.,r+.931,.006,gap+.013,2.502,.159,"concrete")
                p.box(0.,r+.884,3.513,gap+.026,2.478,.275,"pale")
    y,u,w,r,t,e=x.WEST
    wing(c,kit,"west_hall",6,u,y+w*.5,w,r,t,e,-Q)
    flat(c,kit,"south_annex",-66.88,-110.508,20.448,11.162,4.57,Q)
    flat(c,kit,"north_annex",-66.713,-53.314,19.243,11.462,4.152,Q)
    flat(c,kit,"west_annex",-116.138,-71.447,22.327,6.99,4.429,pi)
    cross(c)
    stair(c)
    yard(c)
    utilities(c,s)
    s.free(*g.world(-89.,-72.3),83.7,109.7,g.ANGLE)
    s.free(*g.world(-94.,-15.),67.,18.214,g.ANGLE)

def cameras(c):
    def view(name,title,a,b,lens=30,ortho=None):
        c.camera(name,title,g.world(*a),g.world(*b),lens,ortho)
    view("Xiping","西平教学区 · 十字院",(-94.25,-95.58,1.706),(-95.59,-55.99,2.735),23)
    view("XipingGate","金陵大道 · 入西平",(-49.02,-82.282,1.708),(-78.584,-81.487,2.628),27)
    view("XipingWalk","西平教学区 · 廊下",(-85.982,-59.237,1.742),(-102.631,-59.115,1.401),20)
    view("XipingHall","西平教学区 · 西厅",(-83.481,-79.828,1.701),(-104.61,-89.478,3.514),19)
    view("XipingRear","西平教学区 · 晾晒区回望",(-84.016,-146.871,1.621),(-91.043,-112.638,3.037),22)
    view("XipingStair","东排北端 · 室外梯推定",(-59.086,-65.041,1.683),(-60.331,-73.87,1.538),24)
    view("XipingLanding","东排北端 · 梯顶回望",(-60.254,-75.828,x.HIGH+1.66),(-60.241,-69.821,.551),19)
    view("XipingAir","西平与泵房 · 东南鸟瞰",(-33.877,-163.062,54.04),(-92.517,-80.023,1.312),34)
    view("XipingUtilities","西平北草地 · 后勤设施",(-89.627,-38.118,1.68),(-92.625,-15.051,2.417),19)
    target=(-92.724,-82.113,4.79)
    for name,side,u,v,w in (("Ortho","东",62,0,85.2),("BackOrtho","西",-62,0,85.2),
                            ("NorthOrtho","北",0,66,78.),("SouthOrtho","南",0,-66,78.)):
        view("Xiping"+name,"西平 · "+side+"立面",(target[0]+u,target[1]+v,target[2]),target,ortho=w)

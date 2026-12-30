"""Qin, Zhen, Cheng and Pu C. Public lobbies and courts only.
Each tower owns its kit and a separate roof. Local +x east, +y into court.
"""
from math import atan2,pi
from geometry import GRID,mapxy,rotate,rect,SCALE
from facade import local,glazed
from pu_tower import bay,grille,stairlight,facade,GROUP,STONES,MODULE,roof
from pu_frame import STEP,CAP
from signs import relief
from dorm_frame import BLOCKS,ORIGIN

GLASS=('ink','graphite','vision','ink')
WING=12.698
NOTCH=1.36


class Block:
    def __init__(self,scene,park,place,code,name):
        from residence import NAMES
        self.place=place
        self.key=f'dorm_{place}_{code}'
        self.id=str(place)+code
        self.name=NAMES[place]+name
        n,x,X,y,Y,L,R,h,e=BLOCKS[self.id]
        self.rows=n
        self.top=h
        self.first=h-CAP-STEP*(n-.5)
        self.w=X-x
        self.left=L-y
        self.right=R-y
        self.back=Y-y
        self.main=self.w-e
        self.count=7 if e else 8
        self.pitch=self.main/(self.count+.5)
        self.open=self.pitch*.753
        self.pier=self.pitch-self.open
        self.axis={'25a':23.842,'25b':28.24}.get(self.id,self.pitch*(4 if e else 3))
        self.u=ORIGIN[0]+x/SCALE
        self.v=ORIGIN[1]-y/SCALE
        self.center=mapxy(self.u,self.v)
        self.s=scene
        self.park=park
        self.units={}
        self.p=self.part('','窗带、返翼与外屏')
        self.d=self.part('_public','檐下门厅与内院')
        self.r=self.part('_roof','屋面与设备')
        front=[(0.,0.),(self.main,0.)]
        if e:front.extend([(self.main,NOTCH),(self.w,NOTCH)])
        self.plan=front+[(self.w,self.right),(self.w-WING,self.right),
                        (self.w-WING,self.back),(WING,self.back),(WING,self.left),(0.,self.left)]
        scene.avoid(self.p,self.plan)

    def part(self,key,label,proto=False):
        name=self.name+' | '+label
        if proto:
            return self.s.part(GROUP,self.key+key,name,proto=True,tags=(self.place,))
        return self.s.site(GROUP,self.key+key,name,self.u,self.v,tags=(self.place,))

    def unit(self,key,x,a,b,z):
        if key not in self.units:
            name={'pier':'通风竖带','stair':'楼梯间采光窗'}.get(key,'窗组 '+str(key))
            p=self.part('_bay_'+str(key),name,True)
            if key=='pier':grille(p)
            elif key=='stair':stairlight(p)
            else:bay(p,key%4,key>=4)
            # Set the pitch once per master. Do not scale the storey height,
            # louvre depth or glass thickness with the facade length.
            for i in range(0,len(p.xyz),3):p.xyz[i]*=self.pitch/MODULE
            self.units[key]=p
        u,v=rotate(*local(a,b,x),GRID)
        self.units[key].add(self.center[0]+u,self.center[1]+v,z,GRID+atan2(b[1]-a[1],b[0]-a[0]))

    def field(self,a,b,openings,piers,seed):
        h=self.top
        low=self.first
        length,panel=facade(self.p,a,b)
        panel('inside',length*.5,(h+low)*.5,length,h-low,.248,-.125)
        for i,(t,half,clear,start) in enumerate(openings):
            if start:
                w=self.open*(.5 if half else 1.)
                glazed(self.p,local(a,b,t-w/2,.036),local(a,b,t+w/2,.036),low,
                       low+start*STEP,1.45,GLASS,'anodized',splits=2 if half else 4,cross=start-1)
                panel('steel',t,low+start*STEP-.097,w+.08,.201,.37,.138)
            for j in range(start,self.rows):
                k=(seed*7+i*5+j*19+j//3)%4
                self.unit('stair' if clear else k+4*half,t,a,b,low+STEP*(j+.5))
            z=low+self.rows*STEP
            if clear:
                self.unit('stair',t,a,b,h-STEP*.5)
            else:
                w=self.open/6.
                n=3 if half else 6
                for i0 in range(n):
                    x=t+(i0-(n-1)*.5)*w
                    panel('pearl' if i0%3 else 'shell',x,(z+h)/2,w-.047,h-z,.417,.116)
                    panel('alum',x+.5*w-.017,(z+h)/2,.045,h-z,.233,.153)
        for t in piers:
            for j in range(self.rows+1):
                self.unit('pier',t,a,b,min(low+STEP*(j+.5),h-STEP*.5))
        panel('alum',length*.5,h-.074,length,.151,.807,.062)

    def front(self):
        m=self.pitch
        mid=self.count==8
        base={'27b':2,'27d':1,'26c':1}.get(self.id,0)
        bays=[(self.open*.25+.06,True,False,base+(self.id=='27d'))]
        for i in range(1,self.count+1):
            bays.append((m*i,False,mid and i==3,base))
        self.field((0.,0.),(self.main,0.),bays,[m*(j+.5) for j in range(self.count)],self.place)
        p=self.p
        low=self.first
        h=self.top
        p.box('shell',self.main-self.pier/4,-.135,(low+h)/2,self.pier/2,.586,h-low)
        p.box('pearl',.063,-.082,(low+h)/2,.146,.401,h-low)
        # Upper left on the eight-bay facades, upper right by the inset otherwise.
        x=0 if mid else self.main-3.69
        for text,u,v,r in [(self.name[0],.98,1.189,1.061),('园',.98,2.194,1.044),
                           (self.name[2],2.54,1.689,1.513)]:
            relief(p,'winery',text,x+u,-.511,h-v,.189,r,r,source='residence-signs.json',south=True)
        if not mid:self.corner()

    def corner(self):
        """Alternating recessed glazed landings and pale open terrace bands."""
        p=self.p
        a,b=self.main,self.w
        w=b-a
        u=(a+b)*.5
        v=NOTCH
        low=self.first
        h=self.top
        p.slab('pearl',a-.18,-.08,a+.193,v+1.76,low,h)
        p.slab('inside',a+.159,v+1.85,b,v+2.07,low,h)
        p.slab('ivory',b-.126,v-.078,b+.071,v+2.,low,h)
        for j in range(self.rows):
            z=low+j*STEP
            shaded=(self.rows-j-1)%5<3
            p.box('stone',u,v+.937,z+.054,w,2.21,.189)
            if shaded:
                glazed(p,(a+.14,v),(b-.09,v),z+.124,z+STEP,1.45,
                       ('vision','graphite','ink'),'steel',splits=3,cross=1)
                p.box('ink',u,v-.04,z+.468,w-.212,.109,.542)
                p.box('alum',u,v-.084,z+STEP-.103,w-.177,.168,.195)
            else:
                glazed(p,(a+.182,v+1.67),(b-.09,v+1.67),z+.114,z+STEP,1.321,
                       GLASS,'alum',splits=3,cross=0)
                p.box('pearl',u,v-.09,z+.601,w,.28,1.218)
                p.box('alum',u,v-.083,z+1.217,w+.11,.391,.084)
                p.box('gunmetal',u,v-.061,z+1.369,w,.062,.062)
                for t in range(5):
                    p.box('iron',a+w*(t+.5)/5,v-.053,z+1.267,.048,.056,.222)
                p.box('ivory',u,v-.066,z+STEP-.319,w,.332,.672)
                p.box('shell',a+.55,v+.014,z+2.21,.917,.381,2.041)
                for i in range(12):
                    p.box('steel',a+.55,v-.202,z+1.367+i*.148,.793,.059,.056)
        z=low+self.rows*STEP
        p.slab('shell',a,v-.116,b,v+.55,z,h)
        p.box('charcoal',u,v-.166,z+.91,w-.32,.089,.476)
        p.box('stone',u,v-.045,h-.082,w+.221,.631,.16)

    def end(self,side):
        p=self.p
        h=self.top
        low=self.first
        bottom=NOTCH if side>0 and self.count==7 else 0.
        a,b=(((self.w,bottom),(self.w,self.right)) if side>0 else ((0.,self.left),(0.,0.)))
        length,panel=facade(p,a,b)
        m=self.pitch
        def x(t):return t if side>0 else length-t
        # End is measured from the rear. G13 sees two tall paired bays
        # and a separate narrow dark slot further south.
        half=not (self.id=='25a' and side<0)
        lead=length-(2.0 if half else 1.606)*m
        openings=[(x(lead+i*m),False,False,0) for i in range(2)]
        if half:openings.append((x(length-self.open*.25-.157),True,False,0))
        else:
            w=length-lead-m*1.5-self.pier*.5
            w=max(.147,w)
            panel('pearl',x(length-w*.5),(h+low)*.5,w,h-low,.421,.131)
        self.field(a,b,openings,[x(lead+(i-.5)*m) for i in range(3)],self.place+side)
        band=1.758
        width=lead-m+self.open*.5-band
        n=max(4,round(width/1.43))
        for j in range(self.rows+1):
            z=low+j*STEP
            t=h if j==self.rows else z+STEP
            for i in range(n):
                panel(STONES[(19*i+5*j+j//2+side)%7],x(width*(i+.5)/n),(z+t)/2,
                      width/n-.014,t-z-.012,.406,.107)
            u=x(width+band*.5)
            panel('graphite',u,z+.552*STEP,band,2.033,.121,.068)
            panel('iron',u,z+.552*STEP,.076,2.027,.126,.161)
            panel('dust',u,z+.138*STEP,band,.281*STEP,.207,.081)
            panel('grey_tile',u,z+.895*STEP,band,.236*STEP,.196,.073)
            panel('alum',u,z+.282*STEP,band,.081,.308,.116)
        for t in (x(width),x(width+band)):
            panel('steel',t,(h+low)*.5,.079,h-low,.466,.143)
        panel('pearl',x(length-.068),(h+low)/2,.151,h-low,.509,.136)

    def qin_return(self,L,panel):
        # Seen from the north gate behind Zhen. One narrow vertical light
        # on the north face of the west wing. The east wing remains inferred.
        low,h=self.first,self.top
        a,b=1.462,4.204
        panel('inside',L*.5,(h+low)*.5,L,h-low,.244,-.127)
        for r,s,n in [(0.,a,2),(b,L,9)]:
            w=(s-r)/n
            for i in range(n):
                u=r+(i+.5)*w
                for j in range(self.rows+1):
                    z=low+j*STEP
                    z1=h if j==self.rows else z+STEP
                    mat=STONES[(i*17+j*5+j//3)%len(STONES)]
                    panel(mat,u,(z+z1)*.5,w-.022,z1-z-.015,.39,.118)
        for j in range(self.rows+1):
            z=low+j*STEP
            z1=h if j==self.rows else z+STEP
            panel('sky' if j%3 else 'greyblue',(a+b)*.5,(z+z1)*.5,b-a+.016,z1-z,.134,.084)
            panel('steel',(a+b)*.5,z+.051,b-a,.091,.093,.162)
            panel('grey_tile',(a+b)*.5,z+.203,b-a,.241,.074,.153)
        for u in (a,(a+b)*.5,b):
            panel('alum',u,(h+low)*.5,.112 if u!=a else .259,h-low,.261,.175)
        panel('pearl',a+.161,(h+low)*.5,.28,h-low+.004,.461,.217)
        panel('alum',L*.5,h-.074,L,.151,.807,.062)

    def rear(self):
        # Faces inside both north returns and the back at the central court.
        for i,(a,b) in enumerate(zip(self.plan[-6:],self.plan[-5:])):
            L,panel=facade(self.p,a,b)
            if i==4 and self.id=='27c':
                self.qin_return(L,panel)
                continue
            n=max(1,int((L+.31)/self.pitch))
            pitch=L/n
            positions=[]
            for j in range(n):
                u=pitch*(j+.5)
                positions.append((u,False,i==2 and j==n//2,0))
                for side in (-1,1):
                    panel('shell',u+side*(pitch+self.open)*.25,(self.top+self.first)*.5,
                          (pitch-self.open)/2-.024,self.top-self.first,.424,.121)
            self.field(a,b,positions,[],i+7)

    def lobby(self):
        p=self.d
        x=self.axis
        b=self.back
        top=self.first
        h=top-.326
        L=self.w
        plan=self.plan
        # Recessed shopfront and passage leave the whole pale frame above.
        p.prism('stone',plan,top-.336,top+.011)
        p.prism('step',plan,-.221,.053)
        y0=1.847 if self.main!=L else 1.044
        y1=b-.841
        p.slab('terrazzo',x-5.341,-4.992,x+5.341,y1+1.21,-.138,.067)
        p.box('stone',x,(y0+y1)/2,h-.118,10.84,y1-y0+.57,.296)
        for y,side in [(y0,-1),(y1,1)]:
            edge=.11 if side<0 else WING-.026
            for start,end in [(edge,x-1.936),(x+1.936,L-edge)]:
                glazed(p,(start,y),(end,y),.054,h,1.565,('graphite','vision','ink'),'iron')
                p.box('steel',(start+end)*.5,y,3.14,end-start,.132,.11)
                p.box('stone',(start+end)*.5,y,.182,end-start,.248,.292)
            glazed(p,(x-1.94,y),(x+1.94,y),3.12,h,1.45,'ink','alum',cross=0)
            p.box('steel',x,y,3.142,3.889,.189,.136)
            for i in (-1,1):
                u=x+1.966*i
                p.box('steel',u,y,1.59,.158,.38,3.094)
                p.box('clear',u-i*.087,y-side*.721,1.564,.088,1.439,2.959)
                p.box('iron',u-i*.167,y-side*1.233,1.183,.054,.069,.776)
                p.box('opal',x+2.311*i,y+side*.128,2.588,.189,.077,.883)
        for u,v in [(0.,self.left),(L,self.right)]:
            glazed(p,(u,y0),(u,v),.047,h,1.586,'graphite','iron')
            p.box('shell',u+.237*(1 if not u else -1),y0*.5,h*.5,.58,y0+.21,h)
        for j,(a,c) in enumerate(zip(plan[-6:],plan[-5:])):
            if j!=2:glazed(p,a,c,.047,h,1.541,'vision','iron')
        for u in (WING,L-WING):
            p.box('shell',u,b-.343,h*.5,.442,1.186,h)
        # Roof columns follow the bay axes. At Cheng, the old through routes
        # fall between optical axes so the jamb and pier are resolved apart.
        for i in range(self.count):
            u=(i+.5)*self.pitch
            if abs(x-u)<2.414:continue
            p.box('shell',u,.407,h/2,.644,.908,h)
            p.box('stone',u,.406,.307,.693,.956,.524)
            p.box('alum',u,.407,h-.271,.781,.992,.22)
        p.box('anodized',x,-1.479,3.864,9.568,6.728,.24)
        p.box('alum',x,-1.479,4.023,9.519,6.617,.146)
        p.box('teak',x,-1.479,3.707,9.459,6.682,.124)
        for j in range(5):
            p.box('opal',x+(j-2)*1.793,-1.55,3.626,.122,5.43,.042)
        for i in (-1,1):
            u=x+4.24*i
            p.box('charcoal',u,-4.228,1.892,.186,.192,3.646)
            p.box('steel',u,-4.228,.349,.251,.25,.566)
        for i in (-1,1):
            u=x+5.304*i
            p.box('pearl',u,(y0+y1)/2,h/2,.452,y1-y0,h)
            for j in range(5):
                v=y0+(j+.5)*(y1-y0)/5
                if (j+(i>0))%3:
                    p.box('oak',u-i*.24,v,h/2,.098,(y1-y0)/5-.019,h-.26)
                    for k in range(8):
                        p.box('teak',u-i*.33,v+(k-3.5)*(y1-y0)/40,h/2,.098,.069,h-.27)
                else:
                    p.box('dust',u-i*.24,v,1.872,.092,2.308,1.47)
                    for k in range(4):
                        p.box('paper',u-i*.297,v-.695+k*.454,1.867,.028,.391,.891)
            p.box('opal',x+i*2.593,(y0+y1)*.5,h-.311,.124,y1-y0-.967,.058)
            for j in range(4):
                p.cylinder('opal',x+i*3.867,3.35+j*3.67,h-.344,h-.276,.138,16)
        p.box('teak',x+3.746,6.591,.609,2.559,1.14,1.101)
        p.box('oak',x+3.746,6.591,1.184,2.721,1.236,.142)
        p.box('screen',x+3.861,6.762,1.532,.61,.079,.443)
        for j in range(2):
            v=7.1+3.268*j
            p.box('teak',x-4.471,v,.556,.867,2.561,.118)
            for i in (-1,1):p.box('stone',x-4.471,v+i*.917,.297,.772,.418,.502)
        self.park.local(p,'seated',x-4.42,7.21,.078,.143,conf=self.place%6)
        self.park.local(p,'human',x+3.731,8.461,.078,-pi*.5,conf=(self.place+4)%6)
        for j in range(5):
            self.park.local(p,'bike',x+.944*j+7.433,-1.689,.042,1.414,conf=j%4)

    def gardens(self):
        p=self.d
        x=self.axis
        b=self.back
        e=self.w
        L=max(self.left,self.right)
        def walk(a,c,d,f,h=.043):
            p.slab('walk',a,c,d,f,-.132,h)
            self.s.avoid(p,rect((a+d)/2,(c+f)/2,d-a,f-c))
        walk(x-5.37,-5.51,x+5.38,.04)
        walk(1.13,-3.221,e-1.253,.036,.039)
        # South approaches meet the nearest cross path. The northern tower
        # by the canal has a different path to the west and clinic.
        reach={'27b':9.264,'27d':8.083,'27c':9.09,'25a':6.047,'25b':14.232,
               '26c':10.81,'28a':6.279}[self.id]
        walk(x-2.573,-reach,x+2.573,-5.31,.041)
        if self.id in ('27c','28a','25b'):
            left={'27c':26.877,'28a':15.231,'25b':10.596}[self.id]
            walk(-left,-reach-.014,x+.052,-reach+3.68)
        if self.id in ('28a','27c'):
            walk(-3.31,-reach+1.627,-.091,L+.89,.039)
        walk(WING+.06,b-.281,e-WING-.068,L+.044,.05)
        back={'27c':3.143,'27b':9.03,'27d':7.28,'25b':5.247,'25a':3.293,
              '26c':17.99,'28a':26.564}[self.id]
        axis=x-7.616 if self.id=='25b' else x
        walk(axis-2.016,L-.135,axis+2.016,L+back,.043)
        for j in range(1,round((e-2*WING)/1.349)):
            p.box('stone',WING+j*1.343,(b+L)/2,.05,.017,L-b,.009)
        for j in range(1,round((L-b)/1.368)):
            p.box('stone',e/2,b+1.34*j,.051,e-2*WING-.193,.015,.011)
        for i,u in enumerate((WING+2.985,e-WING-3.075)):
            v=b+3.991
            p.box('stone',u,v,.293,4.834,1.31,.474)
            p.box('box',u,v,.753,4.64,1.171,.441)
            p.box('teak',u,v+.908,.517,4.361,.557,.126)
            for j in (-1,1):p.box('iron',u+1.682*j,v+.915,.297,.176,.591,.475)
            self.park.local(p,'human',u,v+2.426,.055,-1.023,conf=(i+self.place)%6)

    def build(self):
        self.front()
        for i in (-1,1):self.end(i)
        self.rear()
        roof(self.r,self.plan,L=self.w,TOP=self.top,REAR=self.back,END=WING,
             west=self.left,east=self.right,inset=NOTCH if self.main!=self.w else 0.)
        self.lobby()
        self.gardens()
        self.s.meta.setdefault('dorm_rows',{})[self.id]=dict(
            first=self.first,parapet=self.top,axis=self.axis,rows=self.rows,
            pitch=self.pitch,width=self.w,main=self.main)
        return dict(key=self.key,u=self.u,v=self.v,w=self.w,d=self.back,
                    north_add_w=self.left-self.back,north_add_e=self.right-self.back,
                    parapet=self.top,plan=self.plan)

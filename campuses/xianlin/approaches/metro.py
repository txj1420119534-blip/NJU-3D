"""Paired viaduct, island station and arched roof at the edge of Xianlin Avenue."""
from math import pi, sin, cos, hypot
import numpy as np

from kit import Batch
from facade import glazing


def run(g,tag,centres,normal,a,b,lo,hi):
    """A continuous, closed sweep along a rail. Offsets are from its own centre."""
    vertices=[]
    faces=[(0,3,2,1)]
    for i,((x,y,z),(dx,dy)) in enumerate(zip(centres,normal)):
        vertices.extend((x+t*dx,y+t*dy,z+h) for t,h in ((a,lo),(b,lo),(b,hi),(a,hi)))
        if i:
            n=4*i
            faces.extend((n+j-4,n+(j+1)%4-4,n+(j+1)%4,n+j) for j in range(4))
    n=len(vertices)
    faces.append((n-4,n-3,n-2,n-1))
    g.add(tag,vertices,faces)


def running(g,samples,idx):
    x,y=samples[:,5+idx*2:7+idx*2].T
    z=samples[:,2]
    angles=np.arctan2(np.gradient(y),np.gradient(x))
    norm=np.stack([-np.sin(angles),np.cos(angles)],axis=1)
    xyz=np.stack([x,y,z],axis=1)
    # Two independent box girders with upper cantilever and a drainage lip.
    for label,w,b,h in [('ash',1.11,-2.47,.35),('ashlar',1.32,-2.13,1.21),
                         ('ash',1.66,-.98,.28),('ashlar',2.02,-.72,.31),('slate',1.29,-.41,.095)]:
        run(g,label,xyz,norm,-w,w,b,b+h)
    for side in (-1,1):
        off=side*(1.435/2+.035)
        for tag,height,width,bottom in [('darkmetal',.15,.17,-.205),('nickel',.068,.07,-.068)]:
            run(g,tag,xyz,norm,off-width/2,off+width/2,bottom,bottom+height)
        if side==(1 if idx==0 else -1):
            for lo,hi,tag,b,h in [(1.82,2.02,'limestone',-.41,.88),
                                   (1.79,2.05,'steel',.45,.094),(1.91,1.96,'aluminium',.83,.055)]:
                a,c=sorted((lo*side,hi*side))
                run(g,tag,xyz,norm,a,c,b,b+h)
    run(g,'darkmetal',xyz,norm,-.014,.014,5.12,5.15)
    for j in range(len(x)-1):
        length=hypot(x[j+1]-x[j],y[j+1]-y[j])
        n=max(1,round(length/.67))
        for t in ((k+.5)/n for k in range(n)):
            a,b,c=xyz[j]+t*(xyz[j+1]-xyz[j])
            g.turn(a,b,angles[j]).box('paver',0,0,c-.32,.199,2.38,.125)
        if j%2==0:
            g.turn(x[j],y[j],angles[j]).box('steel',0,1.92*(1-2*idx),z[j]+.46,.061,.065,.398)
        if j%15==0 and abs(samples[j,0])>76:
            q=g.turn(x[j],y[j],angles[j])
            w=(1-2*idx)*1.93
            q.box('darkmetal',0,w,z[j]+.44,.241,.226,5.84)
            q.rod('steel',(0,w,z[j]+5.54),(0,-.16*w,z[j]+5.54),.093)
            q.rod('steel',(0,w,z[j]+6.13),(0,.1*w,z[j]+5.54),.07)
            q.rod('nickel',(0,0,z[j]+5.12),(0,0,z[j]+5.55),.088)
            q.rod('steel',(0,w,z[j]+5.2),(0,.78*w,z[j]+5.2),.21,8)


def pier(g,terrain,z,gap):
    length=gap+3.46
    g.box('ashlar',0,0,terrain-.87,2.34,2.89,1.12)
    g.rod('ash',(0,0,terrain),(0,0,z-3.49),1.91,10,.92)
    g.box('ash',0,0,z-3.32,1.87,length,.64)
    for sign in (-1,1):
        g.rod('ash',(0,0,z-4.56),(0,sign*(length*.5-.84),z-3.02),1.76,8,.66)
        g.box('steel',0,sign*(gap/2+.54),z-2.69,1.15,.73,.24)
    g.box('rhyolite',0,0,z-3.35,1.9,length+.03,.093)


def grade(g,z,entries):
    centres=[-p['uv'][0] for p in entries]
    g.box('ashlar',0,0,z-1.48,139.,21.12,1.48)
    # Keep the north entrance openings clear. Door pairs 3 and 4 are inferred.
    for sign in (-1,1):
        side=g.turn(0,-10.23*sign,0 if sign>0 else pi)
        for i in range(34):
            x=(i-16.5)*4.
            portal=sign<0 and any(abs(abs(x)-q)<3.75 for q in centres)
            solid=sign>0 and x<0
            if portal:
                side.box('steel',x,-1.73,z+4.2,4.1,4.21,.11)
                side.box('glass_silver',x,-1.73,z+4.3,4.,4.2,.04)
                side.box('porcelain',x,-3.8,z+3.95,4.1,.29,.47)
                side.box('chalk',x,-3.97,z+4.,3.7,.03,.34)
                side.box('limestone',x,-1.96,z-.64,4.,4.24,.665)
                for j in range(3):
                    side.box('ashlar',x,-4.21-.36*j,z-.83,4.,.37,.7-.146*j)
                for pos in (-1.87,1.87):
                    side.box('limestone',x+pos,-3.71,z,.24,.29,4.26)
                glazing(side,x,.035,z+4.28,4.,1.41,'glass_sage',2,False,'steel')
            elif solid:
                side.box('porcelain',x,.15,z,4.,.28,6.03)
                side.box('glass_shadow',x,-.021,z+1.19,.91,.035,3.83)
                for j in range(3):
                    side.box('steel',x,-.053,z+2.1+j,.95,.048,.048)
            else:
                glazing(side,x,0,z+.2,4.,5.79,'glass_shadow' if i%5 else 'glass_blue',2,False,'steel')
                side.box('limestone',x,.05,z,4.,.24,.31)
                for h in (1.32,2.58,3.81,5.1):
                    side.box('aluminium',x,-.014,z+h,4.,.084,.07)
                if i%4==3:
                    for j in range(9):
                        side.box('steel',x+.99,-.063,z+3.88+j*.129,1.88,.092,.068)
            side.box('shadow',x,.013,z+5.93,4.,.18,1.34)
            for j in range(6):
                side.box('aluminium',x,-.038,z+5.95+.196*j,4.,.26,.126)
        q=g.turn(68*sign,0,sign*pi/2)
        q.box('limestone',0,.22,z,20.56,.39,7.36)
        glazing(q,0,-.11,z+.31,12.,5.62,'glass_blue',7)
        side.letters('南大仙林校区',0,-.234,z+6.58,.81,'gymred')
    for i in range(-8,9):
        for j in (-5.79,5.79):
            g.box('ashlar',8*i,j,z,.94,1.09,6.64)
        g.box('porcelain',8*i,0,z+6.1,.46,20.33,.43)
        for j in (-4.,4.):
            g.box('lamp_white',8*i+3.1,j,z+5.96,3.52,.24,.061)
    for i in (-1,1):
        for x in (13.,16.,19.,22.):
            g.box('aluminium',i*x,0,z,1.,1.75,.93)
            g.box('lagoon',i*x,0,z+.93,.92,1.73,.082)


def shelter(g,x,z):
    """Tree columns branching toward an arched truss, as seen from the island."""
    for j in (-1,1):
        y=j*2.33
        g.rod('porcelain',(x,y,z),(x,y,z+5.11),.42,10)
        g.rod('limestone',(x,y,z),(x,y,z+.5),.62,12)
        g.rod('ashlar',(x,y,z+4.8),(x,0,z+7.04),.314,8)
        g.rod('ashlar',(x,y,z+4.8),(x,j*6.83,z+6.63),.32,8)
        g.rod('steel',(x,j*10.11,z-1.9),(x,j*12.26,z+5.73),.31)
        for k in (-1,1):
            g.rod('aluminium',(x,j*10.23,z-.99),(x+k*4.52,j*12.26,z+5.42),.21)


def roof(g,z):
    # The alternating translucent bands trace a measured 14-bay sawtooth pattern.
    span=138./14
    def profile(j):
        t=(j-7)/7
        return 12.28*t,z+7.27-1.62*t*t
    for j in range(14):
        y,a=profile(j)
        yy,b=profile(j+1)
        for i in range(28):
            translucent=(4,3,2,1,0,1,2,3,2,1,0,1,2,3,3,2,1,0,1,2,3,2,1,0,1,2,3,4)[i]
            tag='glass_sage' if min(j,13-j)==translucent else 'aluminium'
            x=(i-13.5)*span/2
            g.slope(tag,x,(y+yy)/2,a,span/2,yy-y,b-a,.16)
            g.slope('steel' if i%2==0 else 'ashlar',x-span/4,(y+yy)/2,a+.157,
                    .115 if i%2==0 else .052,yy-y,b-a,.052)
        g.rod('steel',(-69,y,a+.162),(69,y,a+.162),.052)
        g.rod('steel',(-69,y,a-.033),(69,y,a-.033),.108)
    for i in range(15):
        x=span*(i-7)
        for j in range(14):
            y,a=profile(j)
            yy,b=profile(j+1)
            g.rod('ashlar',(x,y,a-.19),(x,yy,b-.19),.318,6)
        if i%2==1:
            shelter(g,x,z)
    for side in (-1,1):
        y,z0=profile(0)
        g.rod('steel',(-69,side*y,z0),(69,side*y,z0),.46,10)
        # Open semicircular frame around each end of the roof.
        for i in range(18):
            a,b=pi*i/18,pi*(i+1)/18
            g.rod('aluminium',(side*(69+11.3*sin(a)),y*cos(a),z0),
                  (side*(69+11.3*sin(b)),y*cos(b),z0),.39,8)
        for w in (-8.,0.,8.):
            g.rod('steel',(side*69,w,z0),(side*(69+11.3*(1-(w/y)**2)**.5),w,z0),.248)


def station(g,railway):
    z=railway['station_z']+1.11
    grade(g,railway['forecourt'],railway['entries'])
    # Leave space for the two escalators instead of filling the whole platform.
    for x,w in ((-54,16.),(54,16.),(0.,58.)):
        g.box('paver',x,0,z-3.44,w,11.87,3.44)
    for sign in (-1,1):
        x=sign*37.5
        for v in (-3.91,3.91):
            g.box('paver',x,v,z-3.44,17.,4.05,3.44)
        q=g.turn(x,0,pi*sign/2)
        lo=railway['forecourt']
        for j in range(49):
            q.box('steel',0,(j-24)*17./49,lo+(z-lo)*(j+1)/49-.35,3.28,.35,.35)
        for dx in (-1.76,0.,1.76):
            q.slope('glass_sage',dx,0.,lo-.19,.14,17.,z-lo,1.28)
            q.slope('darkmetal',dx,0.,lo+1.082,.19,17.,z-lo,.06)
        for j in range(36):
            x=(j-17.5)*3.4
            g.box('saffron',x,sign*5.17,z,3.4,.27,.022)
            g.box('glass_shadow',x,sign*5.67,z,3.37,.052,1.64)
            g.box('aluminium',x-1.67,sign*5.67,z,.093,.11,2.07)
            g.box('steel',x,sign*5.67,z+1.59,3.4,.17,.11)
            g.box('enamel',x,sign*5.67,z+1.07,3.4,.059,.104)
        for offset in (-44,-11,14,41):
            banner=g.turn(offset,sign*5.49,pi if sign>0 else 0.)
            banner.box('porcelain',0,0,z+2.21,8.5,.19,.91)
            banner.box('enamel',0,-.11,z+2.23,8.49,.048,.085)
            banner.letters('南大仙林校区',0,-.135,z+2.75,.397,'graphite')
            for j in (-3.88,3.88):
                banner.box('steel',j,0,z+3.09,.048,.086,3.59)
        for offset in (-48,-18,18,48):
            for j in range(4):
                x=offset+(j-1.5)*.68
                g.box('steel',x,sign*.45,z+.44,.64,.57,.086)
                g.box('aluminium',x,sign*.19,z+.46,.63,.072,.54)
                g.box('darkmetal',x,sign*.45,z,.084,.38,.45)
    roof(g,z)


def metro(kit,data):
    rail=data['rail']
    g=kit.begin(dict(key='metro',name='南大仙林校区站及两线高架',ids=[],anchor=rail['anchor'],
                     collection='xl_approaches_metro'))
    station(g.turn(*rail['anchor'],rail['yaw']),rail)
    kit.collection['station']='w187486133'
    kit.collection['mapped_entries']='n8040237016,n8040237017'
    kit.collection['study']='东侧出入口参考位置，桥跨与高程推定'
    kit.collection['ground_sha256']=data['ground_sha256']
    g.emit('island')
    track=np.asarray(rail['samples'])
    for idx,suffix in enumerate(('w863035760','w863066554')):
        b=Batch(kit)
        running(b,track,idx)
        b.emit(suffix)['osm_id']=suffix
    g=Batch(kit)
    for x,y,base,z,angle,gap in rail['supports']:
        pier(g.turn(x,y,angle),base,z,gap)
    g.emit('supports')

"""Raised hall and stage volumes behind the P18 glass lobby.

The two outer eaves are fixed by survey.crown. Vents, access ways and
the sizes of individual plant items remain optical approximations.
"""
from math import pi

import crown as s


def saw(p,l,r,a,b,top,other,depth,mat):
    """One closed pitched plate with a continuous fall towards the east."""
    pts=[(l,a),(r,a),(r,b),(l,b)]
    z=(top,other,other,top)
    p.add([(x,y,z[i]-h) for h in (depth,0.) for i,(x,y) in enumerate(pts)],
          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def rooflights(c,key):
    p=c.part(key,"rooflights")
    q=c.part(key,"light_frames",1)
    x0,t=s.FIRST,s.PITCH
    a,b=s.SOUTH_END,s.NORTH_END
    pitch=(s.PEAK-s.EAVE)/(t-.108)
    p.block(x0-.09,x0+12*t+.09,a-.16,b+.14,s.DECK-.081,s.DECK+.069,"silver")
    for j,colours in enumerate(s.TINTS):
        x=x0+t*j
        def z(u):return s.PEAK-pitch*(u-x-.054)
        p.block(x+.031,x+.106,a+.04,b-.04,s.DECK+.034,s.PEAK-.037,"shadowline")
        p.block(x+t-.225,x+t-.042,a-.018,b+.044,s.DECK+.055,s.EAVE-.019,"weatherbar")
        for i,label in enumerate(colours):
            a0=a+(b-a)*i/2
            b0=a+(b-a)*(i+1)/2
            l,r=x+.054,x+t-.054
            saw(p,l,r,a0+.009,b0-.009,z(l),z(r),.041,"hall_bronze" if label=="d" else ("hall_lime" if (i+j)%2 else "hall_snow"))
            for k in range(1,5):
                v=a0+(b0-a0)*k/5
                saw(q,l,r,v-.009,v+.009,z(l)+.008,z(r)+.008,.018,"hall_lead" if label=="d" else "hall_frame")
        for v in (a,(a+b)*.5,b):
            l,r=x+.025,x+t-.015
            saw(q,l,r,v-.032,v+.032,z(l)+.032,z(r)+.032,.066,"rail")
        for v in (a+.011,b-.012):
            # Tapered ends sit in front of the same dark frame seen
            # from the opposite side of the entrance.
            l,r=x+.052,x+t-.052
            q.add([(u,y,h) for y in (v-.025,v+.025)
                   for u,h in ((l,s.DECK+.062),(r,s.DECK+.062),(r,z(r)-.016),(l,z(l)-.016))],
                  [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],"duct")
        for u in (x+.09,x+t-.081):
            q.box(u,(a+b)*.5,z(u)+.012,.046,b-a+.054,.029,"weatherbar")
    for v in (a-.271,b+.269):
        q.box(x0+t*6,v,s.DECK+.009,12*t+.6,.171,.026,"socle")
        for i in range(25):
            q.box(x0+t*.48*i,v,s.DECK+.024,.026,.176,.019,"silver")


def ridge(p,q,l,r,a,b,z,mask=None):
    """Build an exposed flat perimeter and lip. Leave the union open
    under the other level so it does not raise a false internal sill."""
    f=z-.468
    z0=s.DECK-.057
    if mask:
        u,v,j=mask[:3]
        ring=[(l,a),(r,a),(r,b),(v,b),(v,j),(u,j),(u,b),(l,b)]
        rear=[(l,u),(v,r)]
    else:
        ring=[(l,a),(r,a),(r,b),(l,b)]
        rear=[(l,r)]
    p.prism(ring,z0,f,"stone")
    p.prism([(x+(l+r-2*x)*.00012,y+(a+b-2*y)*.00012) for x,y in ring],
            f-.061,f+.007,"hall_roll1")
    for x in (l+.104,r-.104):
        p.block(x-.115,x+.115,a+.014,b-.014,f-.182,z-.061,"porcelain")
        p.box(x,(a+b)*.5,z-.035,.244,b-a+.014,.07,"metal")
    for y,segments in ((a+.102,[(l,r)]),(b-.102,rear)):
        for start,end in segments:
            n=end-start
            p.box((start+end)/2,y,z-.305,n-.41,.227,.513,"ash2")
            p.block(start+.157,end-.157,y-.127,y+.127,z-.072,z-.009,"clad")
    # Inner flashing and its fixing clips. The paired horizontal
    # tones are most apparent at the back of the tower in 3-05.
    for x,sign in ((l+.235,1),(r-.235,-1)):
        q.box(x,(a+b)*.5,f+.076,.084,b-a-.416,.135,"hall_shadow")
        q.box(x+.019*sign,(a+b)*.5,f+.158,.056,b-a-.437,.035,"hall_frame")
        for i in range(1,round((b-a)/3.71)):
            y=a+i*(b-a)/round((b-a)/3.71)
            q.box(x+sign*.026,y,f+.183,.047,.065,.073,"hall_lead")
    for y,sections in ((a+.232,[(l,r)]),(b-.232,rear)):
        for u,v in sections:
            q.box((u+v)*.5,y,f+.093,v-u-.483,.082,.137,"hall_shadow")
    # Small change in colour across the roof bays. Keep a clear
    # expansion joint under the parapet at the two exposed ends.
    for i in range(14):
        x=l+.292+(r-l-.584)*i/13
        end=b-.32 if not mask or x<mask[0] or x>mask[1] else mask[2]-.042
        q.top(x,(a+.32+end)*.5,f+.01,.018,end-a-.32,"silver")
    at=a+2.143
    while at<b-.413:
        for start,end in (rear if mask and at>mask[2] else [(l,r)]):
            q.top((start+end)*.5,at,f+.012,end-start-.551,.023,"seam")
        at+=4.54
    for x,d in ((l,-1),(r,1)):
        with q.at(x,0,0,d*pi/2):
            length=b-a
            for i in range(1,round(length/1.387)):
                y=a+length*i/round(length/1.387)
                q.box(d*y,-.001,.5*(f+s.DECK),.012,.012,f-s.DECK-.09,"seam")
            for j in range(1,7):
                h=z-.695*j
                if h<s.DECK+.15:break
                q.box(.5*d*(a+b),-.008,h,length-.017,.018,.014,"weatherbar")
    for y,rot,segments in ((a,0.,[(l,r)]),(b,pi,rear)):
        foot=s.LOW[-1]-.507 if y==s.HIGH[2] else s.DECK
        with q.at(0,y,0,rot):
            d=1 if y==a else -1
            for l0,r0 in segments:
                n=round((r0-l0)/1.33)
                for j in range(1,n):
                    x=l0+(r0-l0)*j/n
                    q.box(d*x,-.004,(z+foot)/2,.011,.013,z-foot-.171,"seam")
                for j in range(1,8):
                    h=z-.688*j
                    if h<foot+.04:break
                    q.box(d*.5*(l0+r0),-.009,h,r0-l0-.19,.026,.021,"weatherbar")


def membrane(c,key):
    """Seamed membrane, gutter and dark rolled ends above the lobby."""
    p=c.part(key,"apron_flashings",1)
    z=s.DECK
    # Cover the low exposed slab as far as the raised auditorium rim.
    for j in range(31):
        pitch=(s.EAST-s.WEST-.677)/31
        x=s.WEST+.342+(j+.5)*pitch
        for k in range(4):
            length=(s.LOW[2]-.048)/4
            y=.054+length*(k+.5)
            p.box(x,y,z+.007,pitch-.027,length-.036,.025,
                  "hall_roll"+str((j*17+k*5+j*k)%5))
        for y in (1.126,10.17,12.435):
            p.box(x,y,z+.031,.043,.227,.05,"hall_lead")
    p.box(8.112,10.993,z+.043,48.817,.219,.071,"hall_shadow")
    for y in (10.837,11.136):
        p.box(8.137,y,z+.092,48.822,.066,.107,"hall_frame")
    for x in (s.WEST+.262,s.EAST-.262):
        p.box(x,41.221,z+.089,.17,81.891,.163,"hall_shadow")
        p.box(x,41.159,z+.182,.218,81.92,.053,"clad")
    for x in (s.WEST+.777,s.EAST-.861):
        for j in range(21):
            y=2.198+3.811*j
            p.box(x,y,z+.115,.204,.274,.211,"hall_roll1")
            p.box(x,y,z+.224,.083,.131,.067,"hall_lead")
        p.cyl(x,1.661,z+.011,.021,.484,"silver",6)
        p.tube((x,1.057,z+.257),(x,80.174,z+.257),.014,"silver",6)
    # Patches surrounding individual plant items in the long side bay.
    for a,b in ((s.WEST+.531,s.LOW[0]-.138),(s.LOW[1]+.177,s.EAST-.521)):
        for i in range(3):
            pitch=(b-a)/3
            x=a+(i+.5)*pitch
            for k in range(18):
                p.top(x,16.094+3.73*k,z+.009,pitch-.046,3.672,
                      "hall_roll"+str((i+k+3*i*k)%5))
        for k in range(1,18):
            y=14.216+3.73*k
            p.box((a+b)*.5,y,z+.021,b-a,.034,.045,"hall_lead")


def cap(c,key):
    p=c.part(key,"upper_roofs")
    q=c.part(key,"upper_joints",1)
    p.block(s.WEST+.16,s.EAST-.16,-.02,s.NORTH-.13,12.665,s.DECK,"smoke")
    # The solid entrance wings already have the P18 perimeter. Close
    # the break behind the centre post-and-beam façade only.
    p.block(-8.17,8.17,-.043,.184,s.DECK-.134,13.078,"ash3")
    p.block(-8.214,8.214,-.078,.192,13.077,13.139,"metal")
    ridge(p,q,*s.LOW,s.HIGH)
    ridge(p,q,*s.HIGH)
    for x in (s.WEST+.151,s.EAST-.151):
        p.box(x,.5*s.NORTH,s.CAP-.043,.324,s.NORTH-.129,.086,"metal")
    for a,b in ((s.WEST,s.HIGH[0]),(s.HIGH[1],s.EAST)):
        p.box((a+b)*.5,s.NORTH-.131,s.CAP-.046,b-a-.034,.304,.076,"clad")
    membrane(c,key)
    rooflights(c,key)


def bend(p,x,y,z,w,r,d):
    """Weather jacket turning from the tall wall towards a roof curb."""
    from math import cos,sin
    outer,inner=r+d*.5,r-d*.5
    points=[]
    for k in range(10):
        a=pi*k/18
        for dist,u in ((inner,x-w/2),(outer,x-w/2),(outer,x+w/2),(inner,x+w/2)):
            points.append((u,y+sin(a)*dist,z+cos(a)*dist))
    faces=[(0,1,2,3)]
    for k in range(9):
        for a in range(4):
            j=4*k+a
            b=4*k+(a+1)%4
            faces.append((j,j+4,b+4,b))
    faces.append((39,38,37,36))
    p.add(points,[ring[::-1] for ring in faces],"copper")
    p.box(x,y+r,z-.208,w,d,.43,"bronze")
    for a in (-1,1):
        for k in (0,3,6):
            b=pi*k/18
            u=x+a*(w/2+.007)
            p.tube((u,y+sin(b)*inner,z+cos(b)*inner),
                   (u,y+sin(b)*outer,z+cos(b)*outer),.016,"silver",6)


def bank(p,q,length,wide):
    y=4.57
    # Trunk and collar. The rear group starts at the stage return.
    p.box(.014,length*.5-.037,1.352,1.018,length+.144,.683,"copper")
    for j in range(3):
        q.box(0,.218+j*(length-.248)/2,1.344,1.054,.045,.741,"bronze")
    bend(q,.014,length,.73,1.018,.622,.683)
    p.box(.014,length+.56,.325,1.213,.98,.651,"bronze")
    for sign in (-1,1):
        v=y+sign*.633
        p.box(.938,v,.146,4.347,.167,.295,"stone")
        q.box(1.108,v,.317,4.031,.216,.053,"iron")
    p.box(-.243,y,.705,1.941,1.51,.763,"copper")
    for k in range(4):
        q.box(-.86+.394*k,y,.71,.06,1.565,.795,"bronze")
    if not wide:return
    p.box(1.876,y,.923,2.191,1.70,1.248,"metal")
    p.box(1.876,y,1.525,2.259,1.761,.136,"porcelain")
    p.box(1.876,y+.847,.938,2.01,.037,.903,"iron")
    for k in range(13):
        q.box(1.876,y+.885,.511+k*.072,2.0,.066,.027,"duct")
    for x in (1.369,2.382):
        q.cyl(x,y,1.591,.444,.035,"rail",16)
        q.cyl(x,y,1.621,.391,.013,"dark",16)
        for j in range(5):q.box(x,y,1.648,.721,.04,.016,"seam",pi*j/5)
        q.cyl(x,y,1.642,.081,.038,"iron",8)
    for i in range(5):
        q.box(1.88,y-.881,.473+i*.135,2.07,.106,.069,"cool")


def plant(c,key):
    p=c.part(key,"air_plant")
    q=c.part(key,"duct_hardware",1)
    for direction,wall in ((1,s.LOW[1]),(-1,s.LOW[0])):
        for j,y in enumerate(s.RISERS):
            with q.at(wall,y,0,-direction*pi/2):
                q.box(0,.061,15.082,.923,.155,2.043,"seam")
                q.box(0,.133,15.077,.793,.165,1.948,"stone")
                for i in range(7):q.box(0,.22,14.795+.091*i,.551,.022,.04,"weatherbar")
        for j,centre in enumerate(s.GROUPS):
            start=wall if j<4 else s.HIGH[1 if direction==1 else 0]
            y=centre+(.337 if direction<0 else 0.)
            with p.at(start,y,s.DECK,-direction*pi/2),q.at(start,y,s.DECK,-direction*pi/2):
                bank(p,q,1.83 if j<4 else 2.966,j!=0 or direction<0)
        # Two shallow partitions toward the glazed side door.
        for y in s.PORTAL:
            with p.at(wall,y,s.DECK,-direction*pi/2):
                p.box(0,3.67,.485,.194,7.16,1.026,"clad")
                p.box(0,3.655,1.013,.227,7.22,.064,"stone")
        for y in (21.996,39.998,51.26,61.313,79.084):
            x=wall+direction*.519 if y<67 else s.HIGH[1 if direction==1 else 0]+direction*.483
            q.cyl(x,y,s.DECK-.012,.075,2.024,"porcelain",8)
            q.tube((x,y,s.DECK+1.977),(x-.573*direction,y,s.DECK+1.977),
                   .071,"porcelain",8)
        # A string of smaller condensing units along the rear parapet.
        for j in range(5):
            x=(24.61+j*1.143 if direction>0 else -8.123-j*1.143)
            y=81.73
            p.box(x,y,s.DECK+.103,.921,.608,.209,"stone")
            p.box(x,y,s.DECK+.57,.921,.448,.757,"metal")
            q.tube((x+.091,y-.27,s.DECK+.569),(x+.091,y-.22,s.DECK+.569),.283,"rail",14)
            for i in range(7):
                q.box(x+.091,y-.284,s.DECK+.341+i*.075,.438,.025,.021,"cool")
        # Maintenance ladder is inside the roof screen.
        with q.at(wall,31.984,s.DECK,-direction*pi/2):
            for x in (-.271,.271):
                q.cyl(x,.334,.073,.039,4.303,"silver",8)
                for h in (.554,2.062,3.332):
                    q.tube((x,-.011,h),(x,.336,h),.027,"rail",6)
            for j in range(12):
                h=.423+.32*j
                q.tube((-.27,.334,h),(.27,.334,h),.021,"rail",8)

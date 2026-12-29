"""A single corner of the old student lodging. Furniture and decoration are conjectural."""
from math import sin,cos,sqrt,tau,pi,exp
import math


def curtain(s):
    s.group('06   窗帘  ·  Linen')
    s.rod('Curtain pole','end',(-.967,5.303,3.032),(.967,5.303,3.032),.023)
    for sign in [-1,1]:
        x=.852*sign
        s.ellipse('Finial','gold',.976*sign,5.303,3.032,.042,.035,.035)
        s.rod('Bracket','bronze',(x,5.306,3.042),(x,5.604,3.093),.013)
        for j in range(11):
            u=j/10
            x=sign*(.343+.502*u)
            s.line('Curtain ring','bronze',[(x,5.303+.034*cos(a*tau/24),3.032+.04*sin(a*tau/24))
                                             for a in range(24)],.0045,True)

        def cloth(u,v):
            a=(1.-v)
            x0=.313+.147*a+.108*sin(a*3.411)+.02*cos(7.*a+u)
            w=.591-.308*sin(a*2.88)**2+.056*a
            x=sign*(x0+w*u+.013*sin(u*12.+a*2.2))
            y=5.306+(.067+.022*sin(a*7.))*sin(6.*tau*u+sin(a*3.81)*.37+.17*sin(u*16.))
            y+=.013*sin(17.*tau*u+a*2.)-.056*a-.029*cos(u*15.+3.4*a)
            z=2.994-2.493*a+.028*a*sin(u*17.+sign)-.073*sin(pi*u)*a
            return x,y,z
        ob=s.patch('Tied back linen',['linen','hem','sheet'],96,128,cloth,.0022,back=sign<0)
        for f in ob.data.polygons:
            j,i=divmod(f.index,128)
            if j in (3,5,90) or i==2:f.material_index=1
            elif j in (4,92):f.material_index=2
        for t in [0.,.995]:
            s.line('Hem','hem',[cloth(t,k/68) for k in range(69)],.004)
        s.line('Tieback','gold',[(.89*sign,5.557,1.717),(.922*sign,5.21,1.584),
            (.741*sign,5.092,1.56),(.584*sign,5.14,1.547),(.532*sign,5.338,1.628),
            (.901*sign,5.551,1.713)],.012)
        s.line('Cord','line',[(.724*sign,5.094,1.56),(.733*sign,5.107,1.432),
                              (.712*sign,5.111,1.324)],.008)
        s.lathe('Tassel','line',(.711*sign,5.11,1.306),[(.035,-.097),(.014,.003),(.022,.012),
                                                       (.015,.024)],14)


def bedding(s):
    s.group('07   旧舍  ·  Bedstead')
    B=s.box
    x=-.672
    for k in [-1,1]:
        u=x+.452*k
        for y,z in [(2.123,.58),(4.224,.825)]:
            B('Bed post','leg',u,y,z*.5,.056,.065,z,.006)
            s.ellipse('Turned end','end',u,y,z,.031,.034,.023)
        B('Long rail','base',u,3.19,.344,.048,2.096,.184,.004)
    B('Foot end','oak',x,2.123,.419,.885,.041,.255,.007)
    B('Head end','oak',x,4.224,.59,.874,.064,.403,.009)
    B('Head rail','desk',x,4.219,.805,.943,.088,.052,.015)
    B('Inset panel','desk',x,4.189,.641,.762,.021,.214,.009)
    B('Mattress','sheet',x,3.175,.507,.914,2.01,.157,.062)
    for z in (.582,.426):
        s.line('Seam','canvas',[(x+.457,2.199,z),(x+.46,4.14,z)],.006)
    def sheet(u,v):
        a=2.*u-1.
        y=2.137+2.003*v
        h=.598-.022*a**8+.019*sin(13*u-3*v)*sin(6*v)+.011*sin(27*u+14*v)
        h+=.008*sin(33*v+6*u)+.004*cos(69*v+14*u)
        return (x+a*.461,y,h)
    s.patch('Linen','sheet',95,52,sheet,.03)
    def blanket(u,v):
        a=u*2-1.
        l,r=max(0.,-a-.74)/.26,max(0.,a-.74)/.26
        z=.661-.229*max(l,r)**1.68+.011*sin(24*u+15*v)+.009*cos(46*u-18*v)
        z+=.015*sin(16*u-10*v)+.036*sin(v*pi)**3*exp(-((a-.77)/.2)**2)
        return x+.643*a-.163*(r**1.51-l**1.51),2.123+1.369*v+.04*sin(7*u+4*v),z
    ob=s.patch('Striped wool',['bluewool','blueweft','line','sheet'],154,98,blanket,.021)
    for f in ob.data.polygons:
        j,i=divmod(f.index,98)
        if j in (1,5,6,135,147) or i in (8,85):f.material_index=2
        elif j in (3,9,139,140,145,151) or i in (11,80):f.material_index=3
        elif (j//14)%2:f.material_index=1
    # Separate, convex top and bottom surfaces share a piped edge. Small
    # folds towards the centre leave the pillow full at the corners.
    def pillow(u,v,upper=1.):
        a,b=2*u-1.,2*v-1.
        fillet=max(0.,1.-a*a)*max(0.,1.-b*b)
        z=upper*(.097 if upper>0 else .065)*fillet**.36
        crease=.007*(sin(18*a-7*b)+cos(20*b))*abs(a)**5
        crease+=.007*sin(12*a+3*b)*abs(b)**4
        z+=crease-.036*exp(-((a-.11)**2+.78*b*b)*7.)
        return (x-.009+.391*a*(1-.049*b*b)+.018*b,
                3.856+.241*b*(1.-.075*a*a)-.013*a,.691+.039*b+z)
    s.patch('Pillow · top','pillow',46,83,pillow)
    s.patch('Pillow · reverse','sheet',46,83,lambda u,v:pillow(u,v,-1.),back=True)
    for i in (0.,1.):
        s.line('Piping','canvas',[pillow(i,k/44) for k in range(45)],.0048)
        s.line('Piping','canvas',[pillow(k/70,i) for k in range(71)],.0048)
    def end(u,v):
        x,y,z=pillow(.083+.029*u,v)
        return x,y,z+.0019
    s.patch('Sewn stripe','hem',44,4,end)


def book(s,name,x,y,z,w,d,h,c,angle=0.,side=False):
    # Front edge of an individual book, with exposed leaves, binding and a
    # pair of narrow bands of worn gold. Return the actual height of the stack.
    def part(label,color,a,b,q,u,v,k,m=.001):
        s.box(name+' · '+label,color,x+a*cos(angle)-b*sin(angle),y+a*sin(angle)+b*cos(angle),
              z+q,u,v,k,m,angle)
    part('Pages','paper',.001,0.,h*.5,w-.01,d-.01,h-.006,.0018)
    for q in (.002,h-.002):part('Cover',c,0.,0.,q,w,d,.004)
    part('Spine',c,0.,-d*.5,h*.5,w,.014,h,.004)
    for a in [-.356,.38]:
        for t in [0.,.007]:
            part('Band','gold',a*w+t,-d*.5-.008,h*.5,.0023,.0016,h*.69,0.)
    part('Label','ivory',0.,-.5*d-.008,h*.5,w*.258,.0015,h*.52,0.)
    if not side:
        for a in range(5):
            part('Stamped title','gold',w*(.241-.049*a),0.,h+.00036,w*.031,d*.207,.00064,0.)
    return z+h


def cup(s,x,y,z,m='edge'):
    s.lathe('Enamel cup','china',(x,y,z),[(.033,0.),(.039,.004),(.042,.01),(.044,.088),
                          (.043,.092),(.041,.092),(.039,.017),(.036,.007)],48)
    s.lathe('Enamel rim',m,(x,y,z),[(.043,.086),(.046,.089),(.046,.093),(.04,.093),
                          (.04,.091),(.043,.087)],48,cap=False)
    s.lathe('Tea','coffee',(x,y,z),[(.041,.073),(.041,.075)],40)
    s.line('Handle','china',[(x+.041+.032*sin(k*pi/32),y,z+.049+.032*cos(k*pi/32))
                              for k in range(33)],.006)
    s.lathe('Enamel band',m,(x,y,z),[(.0436,.061),(.0437,.063)],48,False)
    s.lathe('Saucer','china',(x,y,z-.002),[(.043,-.002),(.071,.008),(.068,.011),(.041,.002)],44)
    for u in [-.011,0.,.011]:
        s.ellipse('Brush detail',m,x+u,y-.0416,z+.036+u*.4,.007,.0016,.008,10,6)


def flask(s,x,y,z):
    s.lathe('Flask · bamboo green','sea',(x,y,z),[(.064,.012),(.075,.017),(.076,.023),
                  (.076,.041),(.073,.048),(.074,.268),(.076,.274),(.076,.287),(.073,.294)],56)
    for d in (0.,.011,.043,.237,.243,.274):
        s.lathe('Nickel band','silver',(x,y,z),[(.071,d),(.076,d+.003),(.076,d+.007),
                                                (.074,d+.009)],48,False)
    s.lathe('Shoulder','silver',(x,y,z),[(.075,.285),(.073,.297),(.063,.309),(.048,.319),
                 (.046,.328),(.05,.332)],56)
    s.lathe('Cap','sea',(x,y,z),[(.051,.322),(.051,.374),(.048,.381),(.044,.385)],48)
    s.lathe('Lip','silver',(x,y,z),[(.052,.321),(.053,.326)],48)
    s.line('Handle','sea',[(x+.063,y,.258+z),(x+.115,y,.248+z),(x+.131,y,.23+z),
                       (x+.131,y,.11+z),(x+.116,y,.094+z),(x+.065,y,.085+z)],.012)
    for c,b,a in [('ivory',.019,-.074),('red',.013,-.075)]:
        s.ellipse('Vacuum flask seal',c,x,y+a,z+.188,b,.002,b*1.22,32,12)
    for k in range(9):
        a=.46*(k-4)/4
        s.line('Painted sprig','line',[(x+.074*cos(t),y+.074*sin(t),z+.093+.024*j/8.)
                  for j,t in enumerate([a-pi/2+.064*sin(j*.395) for j in range(9)])],.0012)


def lamp(s,x,y,z):
    s.lathe('Desk lamp · foot','green',(x,y,z),[(.098,.0),(.101,.009),(.098,.024),(.083,.033),
                          (.038,.038),(.029,.053),(.022,.056)],48)
    s.rod('Brass post','gold',(x,y,z+.038),(x,y,z+.418),.012,n=24)
    s.line('Reading lamp · neck','gold',[(x,y-.138*(1.-cos(t*pi/2)),
                  z+.415+.161*sin(t*pi/2)) for t in [j/21 for j in range(22)]],.011)
    y-=.138
    s.lathe('Reading lamp · cap','bronze',(x,y,z+.463),[(.035,.021),(.04,.026),(.035,.1),(.022,.118)])
    s.lathe('Green glass','green',(x,y,z+.438),[(.158,-.069),(.16,-.054),(.158,-.048),
                   (.114,-.014),(.083,.026),(.037,.067),(.016,.077)],68,False)
    s.lathe('Cream diffuser','lamp',(x,y,z+.438),[(.152,-.064),(.113,-.018),(.058,.034)],48,False)
    s.lathe('Brass rolled edge','gold',(x,y,z+.438),[(.16,-.074),(.163,-.069),(.159,-.064)],64,False)
    s.ellipse('Bulb','bulb',x,y,z+.397,.042,.042,.048)
    s.line('Pull switch','bronze',[(x+.084,y,z+.399),(x+.085,y,z+.271)],.0016)
    s.ellipse('Pull','gold',x+.085,y,z+.267,.006,.006,.01)
    s.light('Reading lamp','AREA',(x,y,z+.349),4.5,(1.,.604,.27),.195,(x+.122,y-.139,z+.05))
    s.line('Braided cord','ink',[(x-.081,y+.138,z+.02),(x-.128,y+.247,z+.004),(x-.179,y+.32,z+.005),
              (x-.163,y+.399,z+.002),(x-.158,y+.412,z-.066),(x-.162,y+.417,.113),
              (x-.157,y+.523,.021),(x+.24,y+.778,.008)],.0045)


def notes(s,x,y,z):
    B=s.box
    B('Notebook · leather','leather',x,y,z+.004,.346,.242,.008,.005,-.083)
    for a in [-1,1]:
        def page(u,v):
            p=(u-.5)*.16+a*.084
            t=(v-.5)*.228
            return x+p+.081*t,y+t-.081*p,z+.018+.009*sin(u*pi)+a*.001*p
        s.patch('Notes','paper',8,14,page,.009)
        lines=[]
        for i in range(14):
            x0=.094
            length=s.rng.uniform(.559,.888)
            def ink(t):
                px,py,pz=page(x0+t*length,.93-i*.061)
                return px,py,pz+.00496+.00044*sin(t*150+i)
            lines.append([ink(k/20) for k in range(21)])
        s.lines('Notes · rules','grey',lines,.00037)
    s.rod('Fountain pen','blue',(x+.032,y-.112,z+.043),(x+.132,y+.008,z+.038),.0056)
    s.rod('Nib','gold',(x+.132,y+.008,z+.038),(x+.139,y+.016,z+.036),.005,.0003)
    # A thin round wire frame and temples folded under the bridge.
    for side in (-1,1):
        a=x+.213+.027*side
        s.line('Wire glasses','bronze',[(a+.023*cos(t*tau/32),y+.061+.021*sin(t*tau/32),
                            z+.019) for t in range(32)],.0018,True)
        s.line('Temple','bronze',[(a+.023*side,y+.062,z+.019),(a+.025*side,y+.036,z+.009),
                     (a-.057*side,y-.01,z+.005),(a-.068*side,y-.007,z+.009)],.00145)
    s.line('Bridge','bronze',[(x+.208,y+.059,z+.02),(x+.213,y+.059,z+.024),
                      (x+.218,y+.059,z+.02)],.0018)


def plant(s,x,y,z,size=1.):
    h=.135*size
    s.lathe('Pot','clay',(x,y,z),[(h*.479,0.),(h*.612,h*.831),(h*.683,h*.85),
                (h*.683,h),(h*.542,h),(h*.539,.91*h)])
    s.lathe('Compost','soil',(x,y,z),[(h*.58,.88*h),(h*.58,.932*h)],28)
    for k in range(26):
        a=k*2.39996
        r=h*s.rng.uniform(.454,1.187)
        rise=h*s.rng.uniform(.815,1.75)
        def leaf(u,v):
            width=(2*u-1.)*sin(pi*v)**.739
            t=r*(.219+.818*v**1.43)
            return (x+t*cos(a)-.233*h*width*sin(a),y+t*sin(a)+.233*h*width*cos(a),
                    z+.889*h+rise*(sin(v*2.)-.345*v**4)+.087*h*abs(width))
        s.patch('Foliage',s.rng.choice(['leaf','tea','sap','moss']),8,6,leaf)


def board(s):
    B=s.box
    x=1.456
    B('Notice board','oak',x,3.959,1.723,.058,1.301,.849,.01)
    B('Cork','cork',x-.036,3.959,1.721,.028,1.222,.765)
    x-=.055
    for i in range(3):
        y=3.59+.354*i
        z=1.793-i*.051
        depth=x-i*.004
        B('Pinned sketch','paper' if i!=1 else 'ivory',depth,y,z,.003,.314,.435,.001)
        s.rod('Pin','gold',(depth-.008,y,z+.193),(depth-.016,y,z+.193),.005)
        s.ellipse('Pinhead','seal',depth-.016,y,z+.193,.006,.009,.009,10,6)
        strokes=[]
        def add(a,b,c,d):strokes.append([(depth-.002,y+a,z+b),(depth-.002,y+c,z+d)])
        for j in range(8):
            v=-.161+.0125*j
            add(-.12,v,s.rng.uniform(.046,.121),v)
        if i!=1:
            for k in range(4):add(-.119,.123-k*.054,.12,.123-k*.054)
            for j in range(8):add(-.114+.032*j,-.041,-.114+.032*j,.116)
            for j in [-1,1]:
                add(.127*j,.12,.081*j,.142)
                add(.081*j,.142,0.,.143)
        else:
            add(-.107,-.034,-.107,.135)
            add(-.107,-.034,.103,-.034)
            for k in range(2):
                strokes.append([(depth-.002,y-.099+.202*t/32,
                                z+.039+.076*sin(t*.296+k+.2)) for t in range(33)])
        s.lines('Ruled diagrams','ink',strokes,.00084)
        B('Header','seal',depth-.002,y+.026,z+.162,.0012,.18,.0034,0.)
    for i in range(7):
        s.ellipse('Pinhead',s.rng.choice(['gold','seal','fir']),x-.008,
                  3.481+.131*i,1.413+s.rng.random()*.06,.004,.009,.009,10,5)


def dormitory(s):
    curtain(s)
    bedding(s)
    s.group('09   旧舍  ·  Table')
    B=s.box
    B('Desktop','desk',.664,4.468,.772,1.201,.74,.083,.008)
    B('Front edge','oak',.664,4.097,.761,1.196,.019,.039,.003)
    for x in (.145,1.183):
        for y in (4.21,4.738):B('Tapered leg','leg',x,y,.369,.064,.074,.738,.003)
        B('Brace','base',x,4.468,.218,.037,.526,.051)
    for i in (-1,1):
        x=.666+.254*i
        B('Drawer','oak',x,4.178,.65,.506,.119,.149,.004)
        B('Drawer front','desk',x,4.116,.651,.463,.014,.108,.003)
        B('Handle','bronze',x,4.079,.656,.087,.02,.012,.006)
        for k in (-1,1):
            s.rod('Handle post','bronze',(x+k*.036,4.104,.656),(x+k*.036,4.067,.656),.005)
    s.lathe('Stool','desk',(.52,3.763,.39),[(.218,0.),(.235,.019),(.239,.042),(.225,.056)],54)
    for k in range(3):
        a=k*tau/3
        s.rod('Seat leg','leg',(.52+.211*cos(a),3.763+.211*sin(a),.0),
              (.52+.125*cos(a),3.763+.125*sin(a),.403),.022,.029)
    s.line('Brace','base',[(.52+.176*cos(a*tau/32),3.763+.176*sin(a*tau/32),.18)
                          for a in range(32)],.012,True)
    z=.8135
    lamp(s,.236,4.661,z)
    flask(s,1.111,4.706,z)
    cup(s,1.092,4.248,z+.004)
    notes(s,.446,4.303,z)
    for i,c in enumerate(['blue','fir','red','paper','blue','leather']):
        h=.186+(i%4)*.025
        x=.428+i*.039
        B('Course reader',c,x,4.722,z+h*.5,.038,.183,h,.004)
        for v in (.035,.121):
            B('Title band','ivory',x,4.629,z+v,.028,.003,.003,0.)
        B('Spine label','paper',x,4.629,z+.065,.018,.002,.049,0.)
    level=z
    for k,c in enumerate(['red','card','fir']):
        level=book(s,'Atlas',.856,4.521,level,.298-.013*k,.21,.042+k*.005,c,(k-1)*.067)
    plant(s,-.232,5.528,.86,.742)
    board(s)

"""Reversible facade and threshold details for the southern residence courts."""
from math import sin, cos, isfinite

from clearance import RES02, RES03, FOURTH
from components import Forecourt, canopy, circle, facing, planting_ring, spaced, typeface


def lobby(m, number):
    # The source lobby has one narrow name panel above the canopy. Jacket the
    # existing panel behind the four framed plaques instead of stacking text.
    m.box('steel',0,-.316,4.76,6.33,.084,1.14)
    m.box('steel',0,-.067,5.866,6.34,.62,.048)
    for sign in (-1,1):
        m.box('steel',3.14*sign,-.068,4.79,.093,.62,1.105)
    for i, text in enumerate((number,'幢','B','区')):
        x = (i-1.5)*1.296
        for sign in (-1,1):
            m.box('alum',x+sign*.411,-.573,4.62,.047,.045,1.59)
            m.bar('steel',(x+sign*.435,-.58,5.77),(x+sign*.435,.225,4.59),.043)
        m.box('granite',x,-.666,5.074,1.138,.153,1.141)
        m.box('panel',x,-.747,5.09,1.111,.029,1.102)
        typeface(m,text,x,-.846,5.646,.965,.756,'inlay',.093)
    facing(m,0,-1.269,4.031,11.86,.647,.113)
    m.box('post',0,-1.127,4.635,11.89,.306,.062)
    for x in (-4.91,-2.71,0,2.71,4.91):
        m.tube('alum',(x,-.755,3.939),(x,-.755,3.996),.125,n=16)
        m.tube('bulb',(x,-.755,3.932),(x,-.755,3.951),.095,n=16)
    # Door reveals, three pairs of push handles and the deep glass transom.
    # The source doors sit 1.12 m inside the south/west gallery.
    m.box('terracotta',0,-.055,3.902,9.29,.189,.153)
    m.box('glass',0,-.053,3.405,8.702,.143,.485)
    m.box('glass_soft',0,-.149,3.456,8.661,.05,.431)
    for i, title in enumerate((number,'幢','B','区')):
        typeface(m,title,(-1.45,-.68,.68,1.36)[i],-.233,3.667,.69,.405,'ruby',.069)
    for j in range(8):
        x = (j-3.5)*1.07
        m.box('glass' if j in (0,7) else 'glass_dark',x,.831,1.,1.065,.048,2.377)
        m.box('alum',x,.759,1.017,1.043,.101,.104)
        m.box('steel',x,.762,2.956,1.046,.065,.047)
    for i in range(9):
        x = (i-4)*1.07
        m.box('alum',x,.699,1.01,.078,.181,2.405)
        if i not in (0,8):
            m.box('alum',x,-.194,3.414,.042,.047,.491)
    m.box('frame',0,.691,3.372,8.64,.216,.096)
    for i in (2,4,6):
        for s in (-1,1):
            x = (i-4)*1.07+s*.124
            m.tube('post',(x,.55,1.801),(x,.55,2.309),.024,n=8)
            for z in (1.821,2.288):
                m.tube('alum',(x,.54,z),(x,.76,z),.023)
    for s in (-1,1):
        # Fit a narrower masonry reveal over the old wide jamb and an
        # independent circular facing column, leaving a 6.37 m opening.
        m.box('terracotta',s*4.137,.144,.931,1.902,1.423,3.021)
        m.box('granite',s*4.128,-.161,.507,1.961,.974,.501)
        m.box('terracotta',s*4.92,-.254,1.038,1.011,.718,2.976)
        m.tube('post',(s*3.657,-.878,.831),(s*3.657,-.878,4.009),.128,n=18)
        m.tube('slate',(s*3.657,-.878,.698),(s*3.657,-.878,.917),.162,n=16)
        m.box('frame',s*3.369,-.591,1.406,.196,.056,1.95)
        m.box('navy',s*3.369,-.628,1.446,.158,.022,1.874)
        for j in range(10):
            m.box('sky',s*3.369,-.645,1.593+.178*j,.103,.014,.073)
    # Preserve the original stair geometry and add the tread contrast strips.
    for i in range(6):
        y, z = -2.81+.475*i, -.06+.97*(i+1)/6+.036
        for delta in (.024,.073):
            m.box('granite',0,y+delta,z-.002,8.96,.02,.008)


def dormitory(skin, site, number):
    frame = RES02 if number=='02' else RES03
    court = Forecourt(skin,frame,site.level['res'+number])
    m = court.m
    lobby(m, number)
    # In the two opposite street views the end panels are blind. The source
    # gallery modules stay intact behind a separately removable rain screen.
    end0, end1 = ((11.905,22.16) if number=='02' else (12.336,21.639))
    x = .5*(end0+end1)
    w = end1-end0
    m.box('stone_4d6b89' if number=='02' else 'stone_555c67',
          x,-.295,3.331,w,.64,17.487)
    m.box('slate',x,-.289,20.79,w+.037,.723,.187)
    if number=='03':
        # 4-01 / front face: southeast return of the southmost wing.
        m.box('stone_656169',-85.636,-.274,2.917,10.235,.66,17.966)
        m.box('slate',-85.636,-.31,20.846,10.266,.724,.144)
        typeface(m,'03',-88.598,-.711,19.031,1.35,.769,'post',.128)
        m.box('post',-88.598,-.706,18.31,1.28,.117,.056)
        for i,text in enumerate('诚园'):
            typeface(m,text,-88.598,-.717,16.966-1.63*i,1.36,1.277,'post',.129,True)
        m.box('brass_old',-88.598,-.679,13.16,.948,.091,.921)
    # The lighter crossing is the existing longitudinal footway, retained.
    depth = 18.3 if number=='02' else 13.8
    for x0,x1 in ((-4.08,-2.625),(-2.625,2.625),(2.625,4.08)):
        court.patch('paving_dark',x0,-depth,x1,-2.8)
    for sign in (-1,1):
        a,b = sorted([sign*4.08,sign*4.62])
        court.patch('border',a,-depth,b,-2.8)
        x = 6.17*sign
        m.box('granite',x,-1.979,-.16,3.13,3.31,.54)
        m.box('soil',x,-1.971,.366,2.81,3.026,.045)
        for j in range(3):
            m.instance('hedge_ruby' if sign>0 else 'hedge',
                       sign*(5.084+1.02*j),-3.021,.394,.21*j,(1.036,1.17,.84))
        m.instance('tree_camphor_mid' if sign<0 else 'tree_maple_high',
                   x+.49*sign,-1.73,.31,sign*.824,.868 if sign<0 else 1.091)
        for i in range(6):
            m.instance('shrub_gloss' if i%2 else 'shrub',x+.775*cos(i*2.4),
                       -1.672+.764*sin(i*2.4),.36,i*2.4,.94)
        # Short verges only. The lamps in the arterial corridor remain visible.
        for i in range(15):
            y = -depth+.86+i*.64
            if (number=='02' and -12.62<y<-8.83) or y>-6.04:
                continue
            x = (5.41+.18*cos(i*2.79))*sign
            h = court.height(x,y)
            if isfinite(h):  # A planted ground triangle is required.
                m.instance('shrub_red' if i%5==2 else 'shrub_gloss',x,y,h,i*.676,.79)
                m.instance('marigold',x-.51*sign,y,h-.02,i,.905)
        # A leaf canopy screens the two ground-floor shop fronts.
        for x0,y0,k in ((8.499,-2.96,1),(6.932,-8.04,3)):
            if number=='02' and sign<0 and k==1:
                continue  # retained avenue tree at (-9.94,-4.73)
            z = court.height(sign*x0,y0)
            if isfinite(z):
                kind = 'maple_green'
                m.instance(kind,sign*x0,y0,z-.031,sign*1.22*k,1.141 if k==1 else .946)
        canopy(m,x+.49*sign,-1.73,.31,8.21 if sign<0 else 6.52,
               3.461 if sign<0 else 2.802,22 if sign<0 else 21)
        for j in range(7):
            y = -7.566-.513*j if number=='03' else -12.65-.661*j
            z = court.height(sign*6.6,y)
            if isfinite(z):
                m.instance('shrub_gloss',sign*6.6,y,z,.939*j,1.36)
    return court.finish(.086)


def vent(m, x, y, z):
    """Ventilation head, sheet-metal return and wall-side condensate run."""
    m.box('post',x,y,z,1.43,1.138,1.89)
    m.box('alum',x,y,z+1.88,1.47,1.186,.139,taper=(.878,.891))
    m.box('frame',x,y-.592,z+.533,1.27,.068,1.101)
    for j in range(11):
        m.box('alum',x,y-.64,z+.558+j*.098,1.306,.102,.041)
    for sx in (-.282,.282):
        m.box('paint',x+sx,y-.707,z+.52,.041,.08,1.141)
    m.box('cement',x,y+.033,z-1.67,1.37,1.04,1.699)
    route = [(x,y-.125,z-1.59),(x,y-.125,z-2.39),
             (x-.19,y-.125,z-2.57),(x-1.067,y-.125,z-2.57)]
    for a,b in zip(route,route[1:]):
        m.tube('post',a,b,.063,n=12)


def menu_board(m):
    """Freestanding red menu placard by the left column, without a vendor logo."""
    x, y = -7.27,-5.56
    m.box('steel',x,y+.12,-.127,1.11,.49,.113)
    m.box('alum',x,y+.031,-.028,1.032,.116,1.974)
    m.box('ruby',x,y-.036,.002,.983,.025,1.909)
    typeface(m,'第四餐厅',x,y-.079,1.565,.888,.155,'paper',.028)
    for j in range(3):
        m.box('paint',x,y-.061,1.045+.112*j,.521+.086*(j%2),.022,.024)
    circle(m,'white',x,y-.084,.525,.774,.436,.042)
    circle(m,'ochre',x,y-.094,.525,.679,.328,.021)
    for j in range(17):
        a = 2.399*j
        circle(m,('redtan','ivory','cover','yellow')[j%4],
               x+.22*cos(a),y-.114-j*.001,.525+.083*sin(a),.076,.058,.02,8)


def dining(skin, site):
    c = Forecourt(skin,FOURTH,site.level['dining'])
    m = c.m
    # The former model labelled the glass at the back. Cover just that short
    # band with spandrels, then set four raised letters at the free roof edge.
    for i in range(9):
        x = (i-4)*1.363
        m.box('glass_dark' if i%3==0 else 'glass',x,-.353,5.217,1.358,.066,1.213)
        m.box('frame',x+.668,-.389,5.186,.035,.021,1.258)
    facing(m,0,-5.279,4.161,15.47,.502,.126)
    m.box('post',0,-5.157,4.632,15.5,.278,.063)
    facing(m,0,-.926,2.643,12.99,1.502,.136)
    m.box('post',0,-.501,2.638,12.996,.782,.12)
    spaced(m,'学生第四餐厅',0,-.996,3.063,.961,.501,'ruby',.071,True)
    for i, char in enumerate('学生餐厅'):
        x = (i-1.5)*3.224
        for sign in (-1,1):
            xx = x+sign*.711
            m.bar('alum',(xx,-4.716,4.523),(xx,-4.716,6.33),.057)
            m.bar('steel',(xx,-4.716,6.281),(xx,-3.47,4.63),.043)
        m.box('glass_soft',x,-4.848,4.811,1.908,.186,1.885)
        typeface(m,char,x,-5.078,5.826,1.485,1.313,'post',.161,True)
        m.bar('steel',(x,-5.177,4.314),(x,-5.839,4.856),.047)
        m.box('frame',x,-5.837,4.744,.645,.157,.301)
        m.box('alum',x,-5.928,4.785,.595,.046,.22)
    for s in (-1,1):
        facing(m,7.103*s,-5.279,-.163,1.091,4.326,.126)
        m.box('ivory',7.602*s,-2.89,-.128,.18,4.729,4.353)
        m.box('panel',6.645*s,-2.686,-.13,.237,4.924,4.33)
        m.tube('steel',(6.535*s,-4.949,3.23),(6.535*s,-4.949,4.33),.027,n=8)
    # The historic red banner is a removable element of this 2021 view.
    m.box('ruby',0,-4.86,3.411,13.438,.09,.832)
    spaced(m,'第四餐厅欢迎您',0,-4.947,3.82,1.397,.482,'gilt',.049)
    for sx in (-3.91,0,3.91):
        m.tube('alum',(sx,-1.65,-.067),(sx,-1.65,2.085),.069,n=12)
    for j in range(2):
        m.box('steel',0,-1.65,2.038+j*.612,11.022,.178,.138)
    # The smaller yellow sign over the right-hand wing labels the fifth hall.
    m.box('wood',11.745,-1.313,5.184,5.42,.518,.922)
    for i,char in enumerate('学生第五餐厅'):
        x = 11.745+(i-2.5)*.879
        circle(m,'bleached',x,-1.645,5.652,.817,.834,.073)
        typeface(m,char,x,-1.698,5.652,.672,.562,'gilt',.062)
    vent(m,8.207,-2.124,3.944)
    for j in range(6):
        x=8.22+j*1.127
        m.box('glass_green',x,-1.576,3.04,1.124,.085,.964)
        m.box('alum',x+.549,-1.641,3.051,.048,.072,.984)
    m.box('post',11.025,-1.618,4.01,6.798,.133,.061)
    # Stainless return shelf visible between the column and terrace.
    m.box('steel',11.137,-2.475,.661,6.35,.92,.121)
    for i in range(7):
        m.box('alum',8.051+1.03*i,-2.84,-.095,.053,.053,.779)
    m.box('alum',11.098,-2.842,.285,6.274,.055,.062)
    menu_board(m)
    atrium(m)
    # Dark doors behind the propped display frame. Preserve the historic
    # glazed entrance farther in; the underlying bright lobby is not a texture.
    for j in range(9):
        x = (j-4)*1.282
        m.box('frame',x,-.194,-.071,1.284,.197,3.338)
        m.box('glass' if j in (0,8) else 'glass_dark',x,-.318,.075,1.227,.048,2.921)
        m.box('steel',x,-.363,2.287,1.271,.067,.076)
        if j in (2,6):
            m.box('alum',x-.458,-.418,.838,.035,.069,.691)
        if j in (3,4,5):
            m.box('maroon',x,-.384,.028,1.256,.06,.918)
    for j in range(4):
        x = -4.353+j*2.85
        m.box('bulb',x,-1.371,2.625,.676,.097,.026)
    # Dark slate courses, warm stone replacements and long pale inlay strips.
    # Start beyond the west return. No paving overlaps a mapped footway.
    for i in range(46):
        x = (i-13)*1.318
        hi = -4.14 if i<4 else -9.99 if i>23 else -.095
        c.patch('paving_light',x-.659,-27.6,x-.514,hi)
        for j in range(16):
            y = -27.6+j*1.733
            if y>=hi:
                break
            slate = ('stone_68696d','stone_696b6e','stone_68686b','stone_6e6c69')
            mat = 'stone_path' if (i*5+j*7)%19==1 else slate[(i+3*j)%4]
            c.patch(mat,x-.514,y,x+.659,min(y+1.719,hi))
            if y+1.719<hi:
                c.patch('joint',x-.514,y+1.719,x+.659,min(y+1.733,hi))
    for x,y,r,key,scale,n in ((8.8,-12.05,1.191,'tree_maple_high',.669,4),
                              (14.39,-14.25,1.883,'tree_camphor_high',.673,5),
                              (22.36,-15.77,1.961,'tree_camphor_mid',.812,81),
                              (28.813,-14.04,2.067,'tree_camphor_mid',.785,82),
                              (36.33,-15.39,1.859,'tree_camphor_mid',.855,83),
                              (-11.69,-13.98,1.548,'tree_camphor_mid',.737,6),
                              (-15.45,-7.305,1.251,'maple_green',.934,7)):
        planting_ring(m,x,y,c.height(x,y)+.108,r,key,scale,n)
    return c.finish(.043)


def stone_stair(m, x, y, z, width, run, rise, count, rails):
    for i in range(count):
        h = z+rise*(i+1)/count
        m.box('cement',x,y+(i+.5)*run/count,z-.262,width,run/count,h-z+.227)
        m.box('border',x,y+(i+.446)*run/count,h-.038,width+.011,run/count+.041,.038)
        m.box('joint',x,y+(i+.08)*run/count,h-.003,width,.016,.008)
    for u in rails:
        for n in range(9):
            v = n/8
            m.tube('alum',(u,y+run*v,z+rise*v-.07),(u,y+run*v,z+rise*v+.991),.032)
        for dh in (.574,1.02):
            m.tube('alum',(u,y,z+dh),(u,y+run,z+rise+dh),.035,n=10)


def atrium(m):
    """Eastern opening surveyed from xl-4. The upper stair stays in the
    opening bounded by X=14.74 and the diagonal returning to X=31.77.
    """
    # Slim aluminium rails and dark glass banding. The rightmost return
    # covers a misleading row of free columns in the original opaque shell.
    for i in range(10):
        x = -11.125+i*2.731
        setback = -1.017 if i>=8 else -.557
        if i>=8:
            m.box('glass',x,setback+.12,6.262,2.709,.218,7.32)
        for j,z in enumerate((6.442,8.377,10.031,11.822)):
            if (i*3+j)%4!=1:
                m.box('glass_dark' if (j+i)%3 else 'glass_soft',x,setback,z,2.697,.061,.656)
        m.box('steel',x+1.339,setback-.047,6.31,.068,.115,7.428)
    for z in (6.394,7.086,8.351,9.022,10.,10.686,11.788,12.477):
        m.box('alum',-1.594,-.624,z,21.794,.056,.056)
        m.box('alum',12.032,-1.062,z,5.473,.059,.056)
    # Unify the two formerly disconnected eaves in front of the outside stair.
    m.box('slate',9.944,-2.778,13.689,64.59,.43,1.127)
    m.box('panel',9.944,-2.671,13.664,64.63,.69,.113)
    m.box('cement',9.944,-1.577,14.697,64.67,3.11,.12)
    m.box('plaster',23.176,7.627,14.432,16.91,15.536,.375)
    m.box('slate',23.102,.111,14.772,17.01,.29,.203)
    m.box('cement',23.057,-1.485,13.62,16.572,2.604,.861)
    for i in range(6):
        x = 15.11+2.975*i
        m.box('plaster',x,6.81,13.858,.391,18.95,.589)
    for x in (16.115,25.34,27.033,28.72):
        m.tube('stone',(x,-2.222,3.048),(x,-2.222,13.814),.322,n=24)
        m.tube('post',(x,-2.222,3.154),(x,-2.222,3.375),.364,n=24)
    # Upper landing and stair. The lower apron is an independent rise from
    # the continuous plaza so that no original floor plane has to move.
    m.box('cement',28.083,-1.842,-.154,27.39,3.399,3.136)
    m.box('glass_dark',11.046,-1.812,-.124,6.653,.43,3.103)
    for x in (8.143,9.211,10.281,11.35,12.42,13.489,14.47):
        m.box('frame',x,-2.104,-.12,.073,.269,3.181)
    m.box('steel',11.11,-2.154,2.36,6.75,.144,.074)
    m.box('paving',24.746,-1.842,2.962,34.081,3.413,.217)
    stone_stair(m,27.793,-10.386,-.089,26.067,6.87,3.268,20,(15.,22.3,32.12,40.58))
    m.box('paving',20.092,4.604,2.91,10.734,9.59,.269)
    stone_stair(m,20.957,.303,3.179,6.749,10.149,5.411,32,(17.727,21.038,24.237))
    m.box('granite',20.98,10.561,8.289,6.82,.383,.307)
    # Dark stepped belt and flanking glazed cheeks beside the return flight.
    for j in range(38):
        q = (j+.5)/38.
        m.box('rubber',16.243,.303+q*10.149,3.053+q*5.411,1.694,.272,.153)
        m.box('alum',16.243,.319+q*10.149,3.196+q*5.411,1.692,.029,.024)
    for x in (15.34,17.148):
        m.bar('steel',(x,.303,3.04),(x,10.452,8.451),.183,.266)
        m.bar('glass_green',(x,.303,3.611),(x,10.452,9.022),.082,.832)
        m.bar('dark',(x,.303,4.074),(x,10.452,9.485),.13,.082)
    # Side returns photographed at either end of the open level.
    for x,w in ((-17.538,10.037),(36.714,10.348)):
        y = -4.66 if x<0 else -2.578
        z = .032 if x<0 else 3.178
        m.box('stone_56565d',x,y+.352,z,w,.67,13.803-z)
        for j in range(2):
            for offset,width in ((-1.924,1.883),(1.689,.924)):
                xx,zz=x+offset,7.215+3.566*j
                m.box('frame',xx,y-.026,zz,width,.157,1.415)
                m.box('glass',xx,y-.127,zz+.041,width-.097,.053,1.335)
                m.box('steel',xx,y-.165,zz+.043,.048,.032,1.327)
                m.box('stone',xx,y-.198,zz-.021,width+.107,.257,.073)
    for x,y in ((11.771,-1.348),(35.247,-2.738)):
        m.box('room',x,y,3.167,4.854,.241,2.032)
        for j in range(4):
            m.box('glass_dark',x+(j-1.5)*1.119,y-.139,3.241,1.074,.033,1.94)
        for dx in (-2.529,2.529):
            m.box('flint',x+dx,y+.037,3.166,.267,.407,2.943)
    m.box('wood',35.247,-2.712,5.191,5.606,.349,.919)
    for i,char in enumerate('学生第六餐厅'):
        x = 35.247+(i-2.5)*.889
        circle(m,'bleached',x,-2.936,5.644,.824,.823,.094)
        typeface(m,char,x,-2.994,5.644,.671,.556,'gilt',.069)

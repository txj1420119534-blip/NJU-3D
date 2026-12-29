"""Zheng Gang, Physics, Astronomy and the chapel. Rooms behind glazing are omitted."""
from math import cos, sin, pi, tau
from kit import Edge, edges, rectangle, letters, local
from masonry import stairs, air, openwork, fanlight, door, ridge
from towers import bay


def zheng(g,t,b):
    # Model the two offset wings and projecting central block separately.
    # The five-level section in JJC4 sheet 58a takes precedence over the
    # four-storey OSM attribute. W69 is north, the VR25 entrance is south.
    for offset,w,d,y,sign in [(-49.33,31.34,14.11,-3.05,-1),(50.17,29.66,14.1,-4.055,1),
                              (-.575,75.16,15.29,3.456,0)]:
        ring=rectangle(w,d,offset,y)
        roof=20.362 if not sign else 18.863
        if sign:
            g.wall('granite',ring,-.611,1.653)
            g.wall('graybrick',ring,1.653,roof)
        else:
            for l,r in [(-38.155,-15.071),(5.531,37.005)]:
                w0=r-l
                g.box('granite',(l+r)/2,y,.498,w0,d,2.238)
                g.box('graybrick',(l+r)/2,y,3.719,w0,d,4.205)
            g.wall('graybrick',ring,7.821,roof)
            g.box('graybrick',-.575,1.031,6.792,75.16,10.438,2.061)
            for l,r in [(-38.155,-2.411),(2.411,37.005)]:
                g.box('graybrick',(l+r)/2,8.669,6.794,r-l,4.873,2.065)
        g.wall('weather',ring,roof,roof+.173)
        for i,e in enumerate(edges(g,ring)):
            if sign and ((i==1 and sign<0) or (i==3 and sign>0)):continue
            if not sign and i%2:continue
            n=round(e.length/3.42)
            for j in range(n):
                u=(j+.5)*e.length/n
                if not sign and abs(e.pos(u,0,0)[0])<8.8:continue
                # Sunken service windows read through the raised plinth.
                e.box('pane',u,.115,.859,1.606,.296,.643)
                for level in range(4):
                    z=4.001+level*4.101
                    width=1.421 if (j%4 in (0,3) or i%2) else 2.274
                    if level==0 and i%2:width=1.334
                    bay(e,u,z,width,2.348,3 if width>1.8 else 2,'glass','steel',.132,True)
                    e.box('limestone',u,.158,z-1.224,width+.259,.477,.126)
                    e.box('brick',u,.102,z+1.341,width+.241,.262,.359)
                if j%4 in (1,2) and i%2==0:
                    for z in (7.22,11.321,15.422):
                        e.box('weather',u,.054,z-.946,2.441,.181,1.526)
                if j%4==0:
                    e.box('brick',u-e.length/n*.5,.139,roof*.52,.649,.425,roof-.319)
            for z,h,k,out in ((1.634,.239,'limestone',.276),(5.948,.109,'weather',.146),
                              (10.066,.102,'weather',.168),(14.154,.125,'weather',.172),
                              (roof-.371,.474,'granite',.246),(roof+.048,.235,'lightstone',.378)):
                if sign or z>6.1:
                    e.box(k,e.length/2,out,z,e.length+.513,.443,h)
                else:
                    # Stone string courses must terminate before the open passages.
                    mid=-e.x if i==0 else e.x
                    for l,r in [(-.201,mid-5.673),(mid+5.673,e.length+.201)]:
                        e.box(k,(l+r)/2,out,z,r-l,.443,h)
    # Set-back central door line, high attic and tripartite arcades.
    g.box('brick',0,3.506,15.49,18.33,15.866,15.411)
    g.box('graybrick',0,4.651,23.448,16.27,13.563,1.283)
    g.box('limestone',0,4.651,24.183,16.553,13.85,.203)
    for i,k in enumerate((-1,1)):
        e=Edge(g,(-9.16,-4.43),(9.16,-4.43)) if k<0 else Edge(g,(9.16,11.45),(-9.16,11.45))
        a=Edge(t,(e.x,e.y),e.pos(e.length,0,0)[:2])
        x=e.length*.5
        for s in (-1,1):
            e.box('graybrick',x+s*7.536,.299,12.343,3.295,.97,21.557)
            e.box('lightstone',x+s*7.536,.526,23.028,3.609,1.62,.352)
            for j in range(4):
                bay(e,x+s*7.519,4.301+j*4.127,1.369,2.291,2,'pane','steel',.907,True)
            for j in range(3):
                e.box('limestone',x+s*7.536,.872,5.97+4.127*j,3.319,.209,.157)
            for j in range(4):
                for m in range(3):
                    e.box('porcelain',x+s*(7.451+(j-1.5)*.321),.828,20.181+(m-1)*.347,.278,.173,.297)
                    e.box('joint',x+s*(7.451+(j-1.5)*.321),.929,20.181+(m-1)*.347,.121,.049,.181)
        for side in (-1,1):
            e.box('graybrick',x+side*4.331,-.111,3.641,3.092,.569,4.329)
        if k<0:e.box('graybrick',x,-.111,5.371,11.761,.569,.902)
        e.box('granite',x,.304,13.996,11.761,.647,15.27)
        for j in range(4):
            u=x+(j-1.5)*3.411
            e.box('limestone',u,.846,12.426,1.021,.773,11.938)
            e.box('lightstone',u,.981,17.922,1.185,.799,.298)
            e.box('limestone',u,.702,20.025,1.049,.76,4.366)
        for j in (-1,0,1):
            u=x+j*3.411
            ww=2.391 if not j else 1.937
            e.box('plaster',u,.419,12.222,2.491,.588,11.317)
            for m in range(3):
                bay(e,u,8.222+m*3.859,ww,2.249,3 if not j else 2,'glass','zinc',.763,True)
            for level in range(2):
                z=10.146+3.859*level
                for s in (-1,1):
                    a.box('limestone',u+s*(ww*.5-.091),.817,z,.067,.132,1.084)
                    a.box('limestone',u,.817,z+.521*s,ww-.136,.117,.071)
            bay(e,u,20.144,ww,1.107,3,'pane','silvery',.794)
            fanlight(a,u,.747,20.693,ww*.5,'limestone','pane',True)
        for z,d,h in [(6.683,1.273,.29),(17.811,1.6,.274),(18.132,1.684,.234),
                      (19.633,1.174,.201),(22.164,1.113,.128),(23.984,1.14,.306)]:
            e.box('limestone',x,d/2,z,11.776 if z<22 else 16.511,d,h)
        e.box('graybrick',x,.146,23.028,16.197,.427,1.646)
        if k<0:
            letters(a,'嚴謹求實勤奮創新',x,22.997,.421,.791,1.724,'brass')
            letters(a,'鄭鋼樓',x+6.481,16.187,.895,.647,1.17,'silvery',True)
            letters(a,'教學樓',x,7.691,1.185,.702,3.411,'gold')
            for j in (-1,0,1):
                a.box('rail',x+j*3.411,1.085,7.689,.067,.231,.087)
            for j in range(4):
                u=x+(j-1.5)*3.411
                a.box('lightstone',u,1.512,17.758,.329,.462,.573)
                a.box('weather',u,1.336,17.481,.277,.425,.287)
            a.box('plaster',x,1.419,18.704,4.258,.73,1.003)
            a.box('lightstone',x,1.486,19.224,4.369,.82,.16)
    for side in (-1,1):
        for j in range(3):
            u=side*(17.049+j*6.021)
            g.box('tin',u,3.161,21.047,4.318,2.612,1.191)
            for k in range(9):
                t.box('zinc',u,2.101+.273*k,21.667,4.2,.074,.054)
        for j in range(4):
            t.box('basalt',side*(44+j*4.55),-3.14,19.427,3.113,5.874,.858)
            t.box('tin',side*(44+j*4.55),-3.14,19.888,3.298,6.073,.109)
        offset=36.994 if side>0 else -38.184
        e=Edge(t,(offset,7.05-side*3.981),(offset,7.05+side*3.981))
        for j in range(4):
            for l in (2.364,5.411):
                bay(e,l,4.133+j*4.061,1.571,2.346,2,'glass','steel',.258,True)
    from steps import set_section, entrance, teaching
    set_section(g,t)
    entrance(g,t)
    teaching(g,t)
    return {'source':'W69, VR25 and JJC4 pp.57b-58a','storeys':5,'osm_levels':4,
            'section_m':[-1.5,0.,2.4,4.05,7.65,11.25,14.85,19.05,20.85],
            'entrance':[0,-10.24,.082],'upper_entrance':[0,14.43,2.482],
            'estimate':'Ground lobby and west classroom fit to plan. Typeset, no facsimile.'}


def physics(g,t,b):
    p=local(b)
    g.wall('granite',p,-.583,.817)
    g.wall('plaster',p,.817,21.083)
    g.wall('weather',p,21.083,21.213)
    for e in edges(g,p):
        if e.length<1.013:continue
        n=max(1,round(e.length/3.449))
        for j in range(n):
            x=e.length*(j+.5)/n
            u,v,_=e.pos(x,0,0)
            if u>28.35 and abs(v-4.021)<12.93:continue
            for level in range(5):
                z=3.075+3.966*level
                bay(e,x,z,e.length/n*.646,2.341,3,'glass','steel',.151,True)
            e.box('limestone',x-e.length/(2*n),.159,10.873,.49,.529,20.53)
        for z,h,w,k in [(.827,.116,.509,'granite'),(20.967,.393,.793,'plaster'),(21.271,.112,1.232,'slate')]:
            e.box(k,e.length/2,.169,z,e.length+.179,w,h)
    # W70: recessed lobby below a screen of small ventilated service balconies.
    e=Edge(g,(28.661,-8.286),(28.661,16.348))
    a=Edge(t,(e.x,e.y),(e.x,e.y+e.length))
    x=e.length*.5
    e.box('graybrick',x,.096,12.799,24.63,.469,15.876)
    for j in range(7):
        u=x+(j-3)*3.447
        if j in (0,1,5,6):bay(e,u,2.916,2.48,2.763,3,'pane','rail',.386,True)
        for i in range(4):
            z=7.604+i*3.827
            bay(e,u,z,2.953 if j==3 else 2.382,2.583,4 if j==3 else 3,'glass','steel',.437,True)
            if i:
                openwork(a,u,z-1.29,2.481 if j==3 else 1.953,1.312,1.729,13)
                if (j+i)%4!=1:
                    air(a,u,z-.854,.632)
            for s in (-1,1):
                if j not in (0,6):
                    a.box('zinc',u+s*1.307,.547,z,.075,.144,3.832)
        for z in (5.376,9.217,13.041,16.865,20.698):
            e.box('concrete',u,.496,z,3.457,.553,.47)
    for j in range(8):
        u=x+(j-3.5)*3.447
        e.box('weather',u,.583,13.137,.384,.692,15.936)
    for j in (-1,1):
        u=x+j*5.974
        e.box('limestone',u,.967,12.941,.849,1.641,16.177)
        e.box('granite',u,1.164,4.687,.647,2.291,9.032)
        e.box('limestone',u,1.019,21.076,1.198,2.091,.513)
    for j in (-1,0,1):
        door(a,x+3.183*j,.147,.636,2.992,3.719,'rail')
    e.box('granite',x,1.84,5.143,13.445,3.987,.534)
    e.box('lightstone',x,1.838,5.447,13.895,4.417,.213)
    for j in range(4):
        u=x+(j-1.5)*3.892
        e.box('plaster',u,2.938,2.799,.548,.785,4.563)
        e.box('granite',u,2.938,.977,.674,.891,.718)
    letters(a,'物理楼',x,6.703,1.955,1.01,3.297)
    for j in (-1,0,1):
        a.box('steel',x+3.297*j,1.272,6.703,.111,1.421,.111)
    stairs(e,x,13.833,4,.159,.353,.01,4.74)
    for j in range(4):
        t.box('steel',21.2,26-j*11,22.124,4.94,6.94,1.825)
        for k in range(4):
            t.box('zinc',19.75+k*.94,26-j*11,23.121,.188,6.855,.167)
    return {'source':'VR29 and W70','entrance':[32.29,4.031,.636],
            'estimate':'Eastern canopy position from approach. Rear wings, roof plant inferred.'}


def dome(g,t,x,y,z,r,h):
    """Segmented rotating drum, roof gores and the two sliding doors on top."""
    n=36
    for i in range(n):
        u=tau*i/n
        v=tau*(i+1)/n
        def pos(a,m,offset=0):
            q=(r+offset)*cos(m)
            return x+q*cos(a),y+q*sin(a),z+h*sin(m)
        strip=[]
        for j in range(10):
            m=pi*j/20
            strip.extend((pos(u,m),pos(v,m)))
            if j:t.rod('tin',pos(u,m-pi/20),pos(u,m),.039,n=4)
        strip.append((x,y,z+h))
        faces=[(2*j,2*j+1,2*j+3,2*j+2) for j in range(9)]+[(18,19,20)]
        g.add('silvery' if i%5 else 'weather',strip,faces)
    for j in range(22):
        m0=pi*j/22
        m1=pi*(j+1)/22
        def pt(s,m,k):
            return (x+s*r*.25,y+(r+k)*cos(m),z+(h+k)*sin(m))
        for s in (-1,1):
            t.rod('zinc',pt(s,m0,.279),pt(s,m1,.279),.068,n=6)
            t.face('steel',[pt(s,m0,-.18),pt(s,m0,.281),pt(s,m1,.281),pt(s,m1,-.18)][::s])
        t.face('tin',[pt(-1,m0,.276),pt(-1,m1,.276),pt(1,m1,.276),pt(1,m0,.276)])
        t.rod('weather',pt(0,m0,.301),pt(0,m1,.301),.041,n=4)
    g.rod('zinc',(x,y,z-.511),(x,y,z+.022),r+.119,n=36)
    for u in (-.441,-.055):
        t.ring('white',(x,y,z+u),r+.146,.073,36)


def astronomy(g,t,b):
    # VR64d to VR64b. Two small domes towards the drive, a third on the
    # polygonal projection behind. Roof terrace with lawn between the drums.
    for x,y,w,d in [(0,5.788,54.661,7.714),(-24.32,-4.411,6.279,18.445)]:
        g.box('graybrick',x,y,3.883,w,d,8.729)
        g.box('granite',x,y,.372,w+.125,d+.127,1.256)
        g.box('moss',x,y,8.306,w,d,.138)
        for i,e in enumerate(edges(g,rectangle(w,d,x,y))):
            n=max(1,round(e.length/3.94))
            for j in range(n):
                u=e.length*(j+.5)/n
                ux,uy,_=e.pos(u,0,0)
                if y>0 and ((i==2 and any(abs(ux-v)<4.51 for v in (-17.086,3.694,24.241))) or
                            (i==0 and (abs(ux-3.694)<4.95 or ux<-21.089))):continue
                if y<0 and i==2:continue
                for z in (2.449,6.321):
                    bay(e,u,z,e.length/n*.58,2.048,3,'glass','porcelain',.102,True)
                    e.box('granite',u,.122,z-1.097,e.length/n*.61,.438,.143)
            for z,h,d1 in ((.921,.171,.317),(4.211,.157,.396),(8.228,.298,.582)):
                e.box('granite',e.length*.5,.091,z,e.length+.11,d1,h)
            e.box('rail',e.length*.5,-.083,8.866,e.length,.207,1.02)
            e.box('lightstone',e.length*.5,-.084,9.409,e.length+.091,.356,.169)
    for x,y,r,h in [(-17.094,10.101,3.306,9.942),(24.217,9.723,3.577,9.942),(3.826,-2.334,4.993,10.887)]:
        g.rod('graybrick',(x,y,-.4),(x,y,h),r,n=40)
        for z in (1.168,4.187,8.184):
            g.rod('granite',(x,y,z-.096),(x,y,z+.076),r+.177,n=40)
        for j in range(9):
            u=tau*j/9
            dx,dy=-.571*sin(u),.571*cos(u)
            e=Edge(g,(x+r*cos(u)-dx,y+r*sin(u)-dy),(x+r*cos(u)+dx,y+r*sin(u)+dy))
            for z in (2.591,6.426):
                bay(e,.571,z,1.127,1.881,2,'glass','porcelain',.129,True)
        dome(g,t,x,y,h,r+.173,.821*r)
    x=3.842
    g.box('graybrick',x,5.059,7.091,9.637,10.431,14.682)
    g.box('slate',x,5.059,14.562,10.017,10.827,.283)
    e=Edge(g,(x+4.827,10.303),(x-4.827,10.303))
    a=Edge(t,(e.x,e.y),(e.x-e.length,e.y))
    u=e.length/2
    stairs(e,u,9.629,3,.159,.414,.079,2.331)
    e.box('granite',u,.974,4.196,9.727,2.656,.392)
    e.box('lightstone',u,1.098,4.41,9.839,2.649,.088)
    for j in (-1,0,1):
        v=u+j*2.429
        door(e,v,.14,.477,1.642,2.29,'porcelain')
        for side in (-1,1):
            e.box('white',v+.949*side,.251,1.694,.142,.173,2.432)
            e.box('granite',v+side*1.213,.17,1.018,.449,.286,1.103)
            e.box('weather',v+side*1.215,.15,9.49,.348,.198,9.845)
        fanlight(a,v,.138,2.803,.891,'porcelain','glass')
        for z in (6.234,9.688):
            bay(e,v,z,1.682,2.018,3,'glass','porcelain',.139,True)
            e.box('granite',v,.18,z-1.074,1.832,.414,.119)
        e.box('pane',v,.047,12.046,1.513,.168,1.049)
        fanlight(a,v,.096,12.578,.756,'granite','pane',True)
    e.box('lightstone',u,.14,14.172,9.813,.611,.226)
    for d in (-1,1):
        e.box('zinc',u+d*4.714,.186,7.123,.157,.309,14.317)
    for i,e in enumerate(edges(t,rectangle(9.637,10.431,x,5.059))):
        if i==2:continue
        for j in range(3):
            u=(j+.5)*e.length/3
            if i==0 and j==1:continue
            for z in (10.414,12.749):
                bay(e,u,z,1.317,1.649,2,'glass','porcelain',.116,True)
            e.box('brick',u+1.321,.077,11.391,.444,.221,5.61)
        e.box('granite',e.length/2,.074,13.961,e.length+.246,.382,.217)
        e.box('limestone',e.length/2,.052,8.619,e.length+.112,.313,.178)
    for s in (-1,1):
        for j in range(3):
            t.box('limestone',x+s*3.766,11.304+.256*j,.599-.156*j,.481,.402,.361)
        t.rod('terracotta',(x+s*3.943,11.214,.476),(x+s*3.943,11.214,.94),.264,1.412,n=12)
        for j in range(12):
            t.ball('leaf' if j%3 else 'olive',x+s*3.943+cos(13*j)*.26,11.214+.19*sin(13*j),
                   1.281+.279*sin(2*j),.274,.261,.281,8,4)
    # Grassed terrace appears in the aerial survey, including a few round tables.
    for cx in (-12.24,-8.215,-2.244,10.664,15.729,19.114):
        t.rod('steel',(cx,5.416,8.372),(cx,5.416,9.064),.046,n=8)
        t.rod('lightstone',(cx,5.416,9.061),(cx,5.416,9.141),.549,n=15)
        for side in (-1,1):
            t.box('redwood',cx-sin(cx)*.55,5.416+side*.941,8.869,.672,.467,.105)
            for dx in (-.262,.262):
                t.box('steel',cx-sin(cx)*.55+dx,5.416+side*.941,8.598,.066,.296,.457)
    return {'reference':'VR51f, VR51l, VR64d, VR64b',
            'domes':3,'entrance':[x,10.303,.477],'estimate':'Dominant wing 2 floors, taller central segment, variable height turrets.'}


def bell(g,t,b):
    # W32. Model the east end, the little forecourt and a separately roofed bell.
    x,y=0.,0.
    g.box('graybrick',x,y,3.003,11.557,6.53,7.071)
    g.box('granite',x,y,.269,11.849,6.813,1.522)
    ridge(g,t,x,y,12.797,7.93,6.291,8.817,12.451)
    for side in (-1,1):
        e=Edge(g,(side*5.779,-side*3.265),(side*5.779,side*3.265))
        a=Edge(t,(e.x,e.y),(e.x,e.y+side*e.length))
        u=e.length/2
        door(e,u,.161,1.032,2.372,3.065,'shutter')
        fanlight(a,u,.124,4.114,1.207,'limestone','pane',True)
        for s in (-1,1):
            for x1,w,k in [(1.31,.249,'limestone'),(1.494,.107,'white')]:
                e.box(k,u+s*x1,.228,2.547,w,.339,3.107)
            e.rod('pane',(u+2.401*s,.089,3.642),(u+2.401*s,.168,3.642),.477,n=24)
            a.arch('limestone',u+2.401*s,.207,3.642,.446,.144,.208,30,angle=tau)
            for j in (-1,1):
                a.rod('shutter',(u+2.401*s-.296,.201,3.642-j*.294),
                      (u+2.401*s+.296,.201,3.642+j*.294),.026,n=6)
        stairs(e,u,4.228,7,.14743,.301,.06,1.221,True)
    for e in edges(g,rectangle(11.557,6.53))[::2]:
        for j in range(4):
            u=(j+.5)*e.length/4
            bay(e,u,3.117,1.381,2.465,3,'pane','redwood',.183,True)
            a=Edge(t,(e.x,e.y),e.pos(e.length,0,0)[:2])
            fanlight(a,u,.156,4.357,.702,'granite')
    # Double bracketing and a bent hip cover. The pavilion is offset from the
    # doorway so the entry remains accessible. Position needs a field check.
    cx,cy=11.44,-2.846
    g.box('granite',cx,cy,-.018,3.341,2.338,.469)
    for x in (-1.063,1.063):
        t.rod('limestone',(cx+x,cy,.154),(cx+x,cy,3.547),.247,n=14)
        for z,r,k in [(.186,.314,'granite'),(.368,.28,'granite'),(3.364,.343,'redwood')]:
            t.rod(k,(cx+x,cy,z),(cx+x,cy,z+.159),r,n=14)
        for j in range(3):
            t.box('redwood',cx+x,cy,3.557+j*.139,.384+j*.363,1.381,.138)
            t.box('varnish',cx+x,cy,3.622+j*.139,1.203,.657+j*.415,.112)
    g.box('redwood',cx,cy,3.569,2.83,.321,.322)
    g.box('redwood',cx,cy,4.055,3.077,1.821,.277)
    for i in range(9):
        t.box('varnish',cx+(i-4)*.406,cy,4.131,.131,2.582,.191)
    ridge(g,t,cx,cy,4.153,2.966,4.346,5.297,2.19)
    for i in (-1,1):
        for j in (-1,1):
            a=(cx+i*1.087,cy+j*.614,4.389)
            for m in range(1,9):
                q=(cx+i*(1.087+.145*m),cy+j*(.614+.115*m),4.389+.008*m*m)
                t.rod('ridge',a,q,.093,n=7)
                a=q
    for j in range(-10,11):
        for sign in (-1,1):
            u=j*.19
            x1=j*.099
            r=4.348+.166*(.1*j)**4
            t.rod('slate',(cx+u,cy+sign*1.493,r),(cx+x1,cy+sign*.04,5.303),.071,n=7)
            t.rod('ridge',(cx+u,cy+sign*1.585,r),(cx+u,cy+sign*1.466,r+.096),.088,n=7)
            t.rod('redwood',(cx+u,cy+sign*.31,4.219),(cx+u,cy+sign*1.505,r-.126),.049,n=6)
    # Lathed bronze with enlarged lip and raised bands.
    t.ring('bronze',(cx,cy,3.331),.193,.056,20,(0,1,0))
    for low,high,r,s in [(2.081,2.169,.478,.478),(2.169,2.328,.443,.362),
                         (2.328,2.916,.362,.297),(2.916,3.117,.297,.149),(3.117,3.232,.147,.069)]:
        t.rod('bronze',(cx,cy,low),(cx,cy,high),r,s/r,28)
    for z,r in [(2.109,.479),(2.261,.411),(2.681,.326),(2.753,.323),(2.918,.297)]:
        t.ring('brass',(cx,cy,z),r,.023,28)
    return {'reference':'W32','estimate':'Gable entrance and bell relative setting inferred. Traditional timber supports simplified.',
            'bell_local':[cx,cy,2.081],'entry_local':[5.778,0,1.032]}

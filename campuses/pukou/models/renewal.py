"""Alternative, provisional refit of the VR 1-22 room.

The April 2025 university report does not identify room 109. Side galleries,
stairs with desks, door positions and splayed stage walls make it a useful
hypothesis. Keep the original as a reproducible variant. No lecture content.
"""
from math import pi


def revise(c,key,cx,cy,z,w,d,t,h):
    # Shallow maple podium and inset wall panels. Two steps by the wings.
    w.box(0,-8.625,.247,13.27,3.538,.479,"maple")
    w.box(0,-6.853,.479,13.36,.092,.067,"birch")
    c.obstacle(key,cx,cy-8.625,13.27,3.538,z,.512)
    for i in range(17):
        d.box(0,-6.96-i*.198,.495,13.16,.194,.017,"maple" if i%4 else "birch")
    for j in range(21):w.box((j-10)*.96,-10.058,4.91,.953,.35,9.33,"birch")
    w.box(0,-9.812,3.44,5.68,.211,3.237,"ink")
    w.box(0,-9.693,3.44,5.585,.056,3.144,"screen_idle")
    w.box(-3.877,-9.392,2.175,1.49,.174,1.412,"black")
    w.box(-3.877,-9.276,2.175,1.445,.074,1.347,"dark")
    w.box(-3.877,-9.294,1.443,1.566,.25,.087,"rail")
    w.box(0,-9.701,.542,9.52,.126,.062,"leather")
    # White lectern on the audience's right, dual monitor and goose-neck.
    d.box(-3.22,-7.51,.543,1.337,.715,.069,"chrome")
    d.box(-3.22,-7.51,1.015,1.23,.607,.946,"chalk")
    d.box(-3.22,-7.18,1.173,1.799,.181,.622,"ivory")
    d.box(-3.22,-7.47,1.501,1.81,.826,.083,"maple")
    d.box(-3.22,-7.32,.746,.659,.259,.481,"ink")
    for j in (-1,1):
        x=-3.22+j*.38
        d.box(x,-7.536,1.623,.653,.184,.192,"ink")
        d.box(x,-7.424,1.609,.61,.092,.135,"iron")
        d.tube((x,-7.34,1.547),(x-j*.07,-7.43,1.838),.018,"iron",8)
        d.tube((x-j*.07,-7.43,1.838),(x-j*.133,-7.6,1.921),.014,"iron",8)
        d.tube((x-j*.133,-7.6,1.921),(x-j*.179,-7.69,1.965),.027,"black",8)
    for side in (-1,1):
        # Splayed side walls terminate at the main stage, with a pair of
        # separate return walls for speaker rig and utility door.
        with w.at(5.65*side,-8.46,0,.927*side):
            for i in range(8):w.box((i-3.5)*.434,0,4.38,.431,.193,7.842,"birch")
            w.box(0,.116,.542,3.472,.06,.078,"leather")
        x=side*7.772
        w.box(x,-6.97,4.45,2.31,.26,8.889,"birch")
        w.box(x,-6.813,1.153,1.03,.081,2.23,"maple")
        w.box(x,-6.739,3.983,.115,.14,2.86,"ink")
        w.box(x,-6.617,6.695,.823,.461,1.393,"black")
        w.box(x,-6.352,6.683,.763,.095,1.335,"ink")
        w.box(x-side*.456,-6.67,3.246,.17,.193,.192,"pearl")
        w.box(x-side*.456,-6.553,3.246,.123,.069,.093,"dark")
        # Angled vestibule return. Leaves stay closed during interactive use.
        x=9.441*side
        with w.at(x,-6.142,0,side*.706):
            w.box(0,0,3.581,2.049,.181,7.031,"birch")
            w.box(0,.153,1.189,1.776,.168,2.377,"wood")
            w.box(0,.167,2.566,.564,.108,.183,"teal")
            for i in (-1,1):
                w.box(i*.423,.239,1.15,.798,.105,2.292,"mahogany")
                w.box(i*.44,.307,1.783,.386,.036,.441,"pane0")
                w.box(i*.11,.343,1.057,.046,.077,.301,"chrome")
        c.obstacle(key,cx+x,cy-6.142,2.06,.324,z,7.021,side*.706)
        for j in range(2):
            rise=.163*(j+1)
            d.box(6.142*side,-6.345-j*.343,rise*.5,.974,.338,rise,"maple")
            d.box(6.142*side,-6.501-j*.343,rise,.974,.028,.019,"leather")
        c.obstacle(key,cx+x,cy-6.97,2.31,.26,z,8.82)
        # Light oak gallery skin with an inset luminous strip, upper exit.
        t.box(side*8.102,-4.499,4.845,.197,3.895,1.078,"birch")
        t.box(side*7.993,-4.499,5.222,.056,3.841,.046,"beam")
        with t.at(side*10.32,0,0,side*pi/2):
            t.box(-4.36*side,.199,5.65,1.382,.136,2.436,"mahogany")
            t.box(-4.36*side,.281,5.958,.43,.042,.713,"pane0")
            t.box(-4.36*side,.272,7.042,.529,.137,.201,"teal")
        # Individual student desks on stepped side bays. Leave a narrow
        # stair corridor between these and the outer wall.
        for i in range(6):
            step=2+i*4
            y=-1.73+step*.348
            zp=.194*(step+1)
            x=8.625*side
            t.box(x,y-.347,zp-.197,1.006,1.044,.399,"birch")
            t.box(x,y-.855,zp+.342,1.082,.099,.713,"birch")
            t.box(x,y-.756,zp+.714,1.124,.334,.054,"oak_light")
            t.box(x,y-.38,zp+.397,.547,.346,.069,"maple")
            t.box(x,y-.178,zp+.631,.518,.069,.445,"maple")
            t.box(x,y-.391,zp+.222,.059,.086,.421,"metal")
            t.box(x-.488*side,y-.534,zp+.317,.055,1.2,.92,"birch")
        for j in range(3):
            x=side*(9.03+j*.294)
            t.box(x,9.39,1.331,.28,.518,2.374,"ivory")
            for k in range(7):t.box(x,9.119,2.343-k*.044,.276,.047,.021,"dark")
        for j in range(4):
            x=side*(1.22+j*1.948)
            t.box(x,9.822,1.459,1.902,.088,2.79,"sky_glass")
            t.box(x,9.76,1.459,.057,.053,2.818,"iron")
            t.box(x,9.758,2.061,1.936,.049,.038,"iron")
    # Upper glazing and ledge. The report shows an open gallery on this side.
    t.box(0,5.783,5.257,20.446,.056,.057,"beam")
    t.box(0,5.816,5.692,20.447,.186,.107,"mahogany")
    for j in range(17):
        x=(j-8)*1.185
        t.box(x,9.473,7.061,1.132,.055,3.781,"sky_glass")
        t.box(x+.59,9.429,7.061,.062,.048,3.83,"iron")
        t.box(x,9.426,8.463,1.189,.052,.038,"rail")
    for y in (6.889,8.136):
        for j in range(-11,12):
            if abs(j) in (5,6):continue
            x=j*.724
            t.box(x,y,4.88,.539,.424,.074,"maple")
            t.box(x,y+.22,5.11,.534,.072,.449,"maple")
            for k in (-1,1):t.box(x+.184*k,y,4.61,.054,.087,.503,"metal")
            t.box(x,y-.366,5.164,.709,.356,.063,"oak_light")
            t.box(x,y-.406,4.88,.686,.058,.484,"birch")
    for j in range(11):h.cyl((j-5)*1.842,6.399,3.91,.109,.087,"beam",12)
    # Recessed timber squares with bright perimeter slots and downlights.
    for i in range(-3,4):
        for j in range(-2,4):
            x,y=i*2.811,j*2.668
            h.box(x,y,9.313,2.617,2.471,.209,"white")
            h.box(x,y,9.203,2.411,2.29,.079,"beam")
            h.box(x,y,9.176,2.27,2.159,.119,"maple")
            h.cyl(x,y,9.049,.084,.083,"beam",12)
    h.box(0,-8.439,8.014,17.37,3.088,2.788,"birch")
    for i in range(9):
        x=(i-4)*1.771
        h.cyl(x,-7.398,6.536,.122,.088,"beam",10)
        h.cyl(x,-9.289,6.536,.082,.088,"beam",10)

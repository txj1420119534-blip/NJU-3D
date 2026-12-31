"""Pukou clinic. The east court, three-storey south block and flat north wing."""
from math import pi

import clinic as s
from clinic_parts import N,E,W,envelope,Stock,vents


def roof_frame(c):
    """The south screen has real gaps. E shows the rail running through them."""
    p=c.part(s.KEY,"open_frame")
    lo=s.FRAME-.236
    for x in (s.FW+.151,s.FE-.151):
        p.box(x,(s.FS+s.FN)*.5,(lo+s.FRAME)/2,.302,s.FN-s.FS,s.FRAME-lo,"porcelain")
    for y in (s.FS+.173,s.FN-.173):
        p.box((s.FW+s.FE)/2,y,s.FRAME-.121,s.FE-s.FW-.604,.346,.242,"wall")
        p.box((s.FW+s.FE)/2,y,lo-.141,s.FE-s.FW-.651,.27,.283,"bluebrick1")
    p.box((s.FW+s.FE)/2,69.718,s.FRAME-.191,s.FE-s.FW-.604,.228,.262,"stone")
    for j in range(25):
        x=s.FW+.348+(s.FE-s.FW-.696)*j/24.
        p.box(x,(s.FS+s.FN)/2,s.FRAME-.119,.241,s.FN-s.FS-.692,.192,"pale")
    # Keep the perimeter frame tied to the inset roof, including the
    # overhang at the east end. The bays project in front of these piers.
    for j in range(6):
        x=s.FW+.465+(s.FE-s.FW-.93)*j/5.
        for y in (67.872,73.69):
            p.block(x-.218,x+.218,y-.22,y+.22,s.TOP-.847,lo,"stone")
            p.box(x,y,lo-.19,.612,.75,.376,"porcelain")
        p.box(x,(s.FS+s.FN)*.5,lo-.19,.348,s.FN-s.FS-.43,.387,"stone")


def south(c,t):
    p=c.part(s.KEY,"south_bays")
    trim=c.part(s.KEY,"south_trim",1)
    # Recessed base with the repeated upper bays under two sun blades.
    for j,x in enumerate((-615.42,-607.54,-599.64,-591.74)):
        p.box(x,66.506,10.879,5.946,1.992,7.828,s.WALL)
        p.box(x,66.482,7.08,6.22,2.077,.327,"lintel")
        for i in (-1,1):
            p.box(x+i*2.615,66.82,4.924,.337,1.289,4.163,"porcelain")
            t.light(x+i*1.232,s.SOUTH,3.489,0,2.412,3.126,"green_glass",True,.56)
        for z in (8.143,12.12):
            for k in (-1,1):
                t.light(x+k*1.194,65.51,z,0,2.202,1.918,"pane1",False,.43)
            for u in (2.013,2.32):
                trim.box(x,65.166,z+u,5.053,.872,.134,"stone")
                trim.box(x,64.788,z+u+.012,5.076,.111,.186,"pale")
            trim.box(x,65.151,z-.494,4.894,.691,.14,"lintel")
            # A balustrade, open between the bars.
            for k in range(32):
                trim.box(x-2.366+.1527*k,64.875,z-.18,.033,.051,.618,"metal")
            trim.box(x,64.879,z+.148,4.808,.07,.047,"metal")
        c.obstacle(s.KEY,x,66.506,5.946,1.992,6.91,7.91)
        for i in (-1,1):c.obstacle(s.KEY,x+i*2.615,66.82,.337,1.289,2.74,4.34)
    for x in (-585.488,-582.694):
        for z in (4.616,8.523,12.41):
            t.light(x,s.SOUTH,z,0,1.98,1.644,"pane2",True,.362)
            t.fan(x+.061,s.SOUTH,z-1.103,0)
    # Vertical green glazing wrapping the narrow eastern return.
    x0=s.RETURN-3.289
    p.block(x0,s.RETURN+.065,s.SOUTH-.14,s.SOUTH+.012,3.135,s.TOP-.149,"glass")
    for x in (x0,s.RETURN-.083):
        trim.box(x,s.SOUTH-.162,9.408,.11,.196,12.578,"brushed")
    for x in (x0+1.106,x0+2.147):
        trim.box(x,s.SOUTH-.154,9.408,.038,.045,12.578,"metal")
    for z in (3.28,6.69,10.39,14.19,s.TOP-.201):
        trim.box(s.RETURN-1.61,s.SOUTH-.175,z,3.265,.106,.088,"metal")
    roof_frame(c)


def east(c,t):
    p=c.part(s.KEY,"east_ends",1)
    for z in (7.969,11.843):
        t.light(s.EAST,74.32,z,E,1.583,2.032,"pane1",True,.417)
    t.light(s.EAST,74.32,3.166,E,1.663,2.802,"pane0",True,.404)
    p.box(s.EAST+.737,74.699,6.545,1.635,2.748,.131,"clad")
    for y in (73.76,75.644):
        p.tube((s.EAST+.03,y,7.016),(s.EAST+1.416,y,6.615),.028,"rail",7)
    for j in range(3):
        p.box(s.EAST+1.487-j*.323,74.389,2.708+j*.144,.415,2.282,.344+j*.288,"aggregate")
    p.block(s.EAST,s.EAST+.721,73.25,75.53,s.BASE,3.162,"aggregate")
    for z in (4.719,8.459):
        t.light(s.NE,105.467,z,E,1.526,1.634,"pane1",True,.312)
    # 3-10 left, not the lower-resolution aerial view used for the shell.
    # Caption for the image period only. This asset retains its survey ID.
    from details import sign
    words=c.part(s.KEY,"east_inscription")
    sign(words,"办公楼",s.RETURN+.003,69.271,12.333,.931,"brass",E,
         spacing=1.513,vertical=True,serif=True,thick=.053)
    for z in (10.35,14.155):
        for x,a,b in ((s.RETURN,s.SOUTH,s.STEP),(s.EAST,s.STEP,s.BACK)):
            p.box(x+.005,(a+b)*.5,z,.013,b-a,.027,"stone")
        p.box((s.EAST+s.RETURN)*.5,s.STEP-.005,z,s.EAST-s.RETURN,.013,.027,"stone")
    c.obstacle(s.KEY,s.EAST+.823,74.389,1.647,2.281,2.48,.699)


def court(c,t):
    # Windows on the north wing facing the court. 3-13_F and 2-17_B
    # both show pairs, a single end bay and a shallow hood above the door.
    for j,x in enumerate((-603.34,-599.37,-596.46,-592.49,-589.53,-585.56,-582.61,-578.63,-574.764)):
        w=1.365 if j==8 else 1.946
        t.light(x,s.NS,8.648,0,w,1.387,"pane1",True,.28,hood=j==7)
        if j!=7:
            # Shortened or blind return at the east end behind the tree.
            if j!=8:t.light(x,s.NS,4.569,0,w,1.934,"pane2",True,.461)
        else:
            t.light(x,s.NS,3.256,0,1.831,2.957,"pane0",True,.5,hood=True)
        if j==1:
            t.fan(x+.138,s.NS,7.415,0)
            t.fan(x-.068,s.NS,3.415,0)
    # In 3-13 f the four upper units sit in two pairs. The first
    # pair straddles a pipe, the second is between sash centres.
    for x in (-591.91,-589.99,-584.65,-583.173):
        t.fan(x,s.NS,7.464,0)
    for x in (-593.927,-591.18):
        t.fan(x,s.NS,3.51,0)
    # 2-17 b, between the entrance and the narrowest opening.
    # The extra unit and the short top hood are only seen in profile.
    t.fan(-576.463,s.NS,4.337,0)
    p=c.part(s.KEY,"inner_wall",1)
    p.box(-578.63,s.NS-.552,10.205,2.142,.108,.154,"tile_cream")
    p.box(-578.63,s.NS-.6,10.132,2.107,.053,.133,"culm_winter")
    p=c.part(s.KEY,"side_flight")
    a,b=s.SIDE-s.SIDE_WIDTH/2,s.SIDE+s.SIDE_WIDTH/2
    for j in range(4):
        y=s.SIDE_TOE+j*s.SIDE_RUN
        end=s.SIDE_TOE+(j+1)*s.SIDE_RUN if j<3 else s.NS
        z=s.ROAD+(j+1)*s.SIDE_RISE
        p.block(a,b,y,end,s.BASE,z-.018,"aggregate")
        p.block(a,b,y,end,z-.018,z,"stair")
        for dy in (.035,.062):
            p.box(s.SIDE,y+dy,z,2.401,.008,.003,"stone")
    p=c.part(s.KEY,"side_pulls",1)
    for step in (-1,1):
        x=s.SIDE+step*.124
        u=s.NS-.25
        p.box(s.SIDE+step*.459,s.NS-.136,s.SIDE_Z+.131,.823,.023,.187,"metal")
        for z in (s.SIDE_Z+.83,s.SIDE_Z+1.318):
            p.tube((x,u,z),(x,s.NS-.08,z),.02,"metal",8)
        p.tube((x,u,s.SIDE_Z+.798),(x,u,s.SIDE_Z+1.358),.025,"brushed",9)
    # Second hood over the entrance itself.
    p.box(s.SIDE,s.NS-.555,6.354,2.046,.109,.141,"tile_cream")
    # South wing. Omit the last window where the tower meets the ward.
    for j,x in enumerate((-576.84,-579.96,-583.75,-586.64,-590.63,-593.544,-597.48,-600.432,-603.593)):
        for k,z in enumerate((4.141,8.057,11.923)):
            t.light(x,s.BACK,z,N,1.62 if j in (0,1,8) else 2.03,2.001,
                    "pane2" if (j+k)%4==1 else "pane1",True,.433)
            if j in (1,3,5,6,8) and k<2:
                t.fan(x-.21,s.BACK,z-1.017,N)
    for z in (4.061,7.88,11.671,15.54):
        t.light(s.TE,85.024,z,E,.915,2.742,"green_glass",False,.646)
    t.light(s.TE,77.421,16.181,E,1.595,1.70,"pane2",True,.325)
    t.light(-607.015,s.TS,16.243,0,1.524,1.765,"glass",True,.493)
    t.light((s.TW+s.BX)/2,s.TN,s.BRIDGE,N,1.258,2.645,"pane1",True,.373)


def west(c,t):
    # Blank high return, two narrow voids and intermediate condensers.
    for y in (82.021,77.942):
        t.light(s.WEST,y,4.432,W,1.744,1.842,"pane2",True,.445,True)
    t.fan(s.WEST,83.622,3.265,W)
    t.fan(s.WEST,80.56,3.249,W,True)
    for j,x in enumerate((-620.787,-618.021,-614.795,-611.977)):
        for z in (8.113,12.037):
            t.light(x,s.FRONT_N,z,N,1.996,2.174,"pane1",True,.544)
        if j in (0,2):
            t.fan(x-.327,s.FRONT_N,7.17,N)
            t.fan(x+.327,s.FRONT_N,11.095,N)
    # North elevation and rear emergency windows are inferred. Keep the
    # row in a separate mesh family to allow future on-site replacement.
    for j in range(13):
        x=s.NW+2.065+j*3.839
        for z in (4.527,8.491):
            t.light(x,s.NN,z,N,1.745,1.705,"pane2",True,.45)


def build(c):
    envelope(c)
    t=Stock(c)
    south(c,t)
    east(c,t)
    court(c,t)
    west(c,t)
    vents(c)
    return t

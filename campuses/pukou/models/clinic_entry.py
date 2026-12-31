"""The west entrance of Pukou hospital. The short lobby is a neutral estimate."""
from math import pi

from details import sign
from clinic_parts import W,N
import clinic as h


def sloping(p,x0,x1,y0,y1,a,b,material):
    """Solid ramp between two Y stations."""
    v=[(x0,y0,h.BASE),(x1,y0,h.BASE),(x1,y1,h.BASE),(x0,y1,h.BASE),
       (x0,y0,a),(x1,y0,a),(x1,y1,b),(x0,y1,b)]
    p.add(v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
             (2,3,7,6),(3,0,4,7)],material)


def doorstep(c):
    p=c.part(h.KEY,"three_steps")
    apron=c.part(h.KEY,"threshold",1)
    x0,x1=h.STOOP,h.ENTRY
    y0,y1=h.FRONT_N,h.RAMP_Y
    p.block(x0,x1,y0,y1,h.BASE,h.SILL,"aggregate")
    for j in range(h.RISERS):
        a=h.TOE+h.RUN*j
        b=h.SILL-(h.RISERS-1-j)*h.RISE
        p.block(a,a+h.RUN,y0,y1,h.BASE,b,"stair")
        apron.box(a-.009,(y0+y1)*.5,b-.012,.035,y1-y0,.024,"stone")
        apron.box(a+.058,(y0+y1)*.5,b+.0015,.035,y1-y0,.003,"granite_wet")
    sloping(p,x0,x0+1.474,y1,h.RAMP_END,h.SILL,h.APR,"stone")
    apron.tube((x0+.019,y1,h.SILL+.022),(x0+.019,h.RAMP_END,h.APR+.022),.028,"seam",7)
    # Doorstep borders under the two smaller canopies at the north end.
    for mid,width,depth,len_,ramp in ((106.215,2.29,1.362,2.644,True),(99.664,1.964,1.235,1.763,False)):
        y=mid-width*.5
        outer=h.NW-depth
        p.block(outer,h.NW,y,y+width,h.BASE,h.SILL,"concrete")
        p.box(h.NW-.188,mid,h.SILL+.013,.375,width-.097,.026,"granite")
        # The short inclined surfaces in 3-08 do not establish a compliant
        # accessible route. No walking path depends on them.
        with p.at(outer,mid,0,-pi/2):
            sloping(p,-width*.5,width*.5,-len_,0.,h.APR,h.SILL,"concrete")
        for side in (-1,1):
            yc=mid+side*(width*.5+.052)
            p.box(h.NW-depth/2,yc,3.049,depth,.103,.846,"wall")
            apron.tube((outer-len_,yc,h.APR+.031),(outer,yc,h.SILL+.045),.046,
                       "stone" if ramp else "lintel",5)
        c.obstacle(h.KEY,(outer+h.NW-len_)/2,mid,depth+len_,width,h.GRADE-.12,.925)


def north(c,t):
    p=c.part(h.KEY,"low_entry",1)
    for mid,w,visor,z in ((106.215,1.612,2.961,6.465),(99.664,1.478,2.714,6.528)):
        t.light(h.NW,mid,h.SILL,W,w,2.898,"pane0",True,.62)
        with p.at(h.NW,mid,h.SILL,W):
            p.box(0,-.1825,1.157,.079,.057,2.308,"pearl")
            for side in (-1,1):
                p.box(side*.207,-.225,1.091,.034,.069,.639,"brushed")
                p.box(side*.104,-.228,1.117,.179,.034,.327,"paper")
            p.box(0,-.716,z-h.SILL,visor,1.54,.244,"wall")
            p.box(0,-1.426,z-h.SILL+.204,visor,.172,.299,"pale")
            for side in (-1,1):
                p.box(side*(visor*.5-.094),-.69,z-h.SILL+.176,.185,1.48,.242,"pale")
            p.box(0,-.22,2.588,w-.11,.04,.472,"pane0")
    t.light(h.NW,103.19,4.403,W,1.441,1.759,"pane3",True,.551)
    t.light(h.NW,99.651,7.712,W,1.448,1.846,"pane1",True,.59,True)
    t.fan(h.NW,102.681,3.431,W)
    t.light(h.ENTRY,96.318,4.456,W,1.612,1.854,"pane1",True,.571,True)
    t.light(h.ENTRY,92.827,4.461,W,1.565,1.862,"pane2",True,.628)
    t.fan(h.ENTRY,94.769,3.543,W)
    p.box(h.NW-.032,98.324,5.073,.081,.539,.31,"blue")
    p.box(h.ENTRY-.034,85.666,5.606,.078,.714,.506,"oxblood")


def fascia(c):
    # The lettering uses generic Noto glyphs and an approximate arch.
    p=c.part(h.KEY,"fascia",1)
    a,b=85.938,96.506
    lo,hi=7.812,11.623
    x=h.ENTRY-.235
    p.block(x,h.ENTRY+.063,a,b,lo,hi,"chrome_edge")
    for j in range(9):
        for k in range(6):
            y=a+(b-a)*(j+.5)/9
            z=lo+(hi-lo)*(k+.5)/6
            p.box(x-.028,y,z,.071,(b-a)/9-.018,(hi-lo)/6-.016,"clinic_fascia" if k%3 else "pearl")
    f=c.part(h.KEY,"name",1)
    for glyph,y,z in zip("南京大学医院",(94.99,93.55,92.05,90.47,89.01,87.56),
                        (10.12,10.39,10.615,10.636,10.432,10.084)):
        sign(f,glyph,x-.071,y,z,.956,"gilt",W,serif=True,thick=.071)
    # A small light-coloured emblem on a square set on its point.
    mid,z=91.214,9.116
    for offset,r,mat in ((.101,.645,"carving"),(.135,.568,"pink_granite")):
        corners=[(x-offset,mid,z+r),(x-offset,mid+r,z),(x-offset,mid,z-r),(x-offset,mid-r,z)]
        p.panel(corners,mat)
    p.box(x-.145,mid,z,.084,.253,.882,"ivory")
    p.box(x-.148,mid,z,.095,.883,.249,"ivory")


def portal(c):
    a,b=h.ENTRY,h.CORE
    y0,y1=h.FRONT_N,h.TIP
    j,k=h.DOOR-h.GAP,h.DOOR+h.GAP
    p=c.part(h.KEY,"porch")
    p.block(a,b,y0,y1,h.BASE,h.SILL-.052,"stone")
    p.block(a,b,y0,y1,h.SILL-.052,h.SILL,"marble_warm")
    p.block(a,b,y0,y1,h.DECK,h.LOW-.532,h.NORTH_WALL)
    p.block(a+.193,b,y0,y1,h.LOW-.532,h.LOW-.44,"bluebrick2")
    p.block(a,a+.193,y0,y1,h.LOW-.532,h.LOW,h.NORTH_WALL)
    for u,v in ((y0,j),(k,y1)):
        c.obstacle(h.KEY,a+.142,(u+v)*.5,.284,v-u,h.SILL-.2,h.DECK-h.SILL+.2)
    # Real opening. Slid-back leaves occupy only the side lights, including
    # on the inside where a full wall would hide the frame and transom.
    half=2.076
    for u,v in ((y0,h.DOOR-half),(h.DOOR+half,y1)):
        p.block(a,a+.284,u,v,h.SILL,h.DECK,h.NORTH_WALL)
    p.block(a,a+.284,h.DOOR-half,h.DOOR+half,h.SILL+3.023,h.DECK,h.NORTH_WALL)
    c.obstacle(h.KEY,b-.116,(y0+y1)*.5,.232,y1-y0,h.BASE,h.LOW-h.BASE)
    p.block(b-.232,b,y0,y1,h.SILL,h.DECK,"wall")
    # Clear opening in the centre. Glazed sides slide behind the outer panels.
    frame=c.part(h.KEY,"doors",1)
    with frame.at(a,h.DOOR,h.SILL,W):
        frame.box(0,-.026,2.737,4.152,.128,.617,"pane1")
        frame.box(0,.122,2.424,4.161,.146,.074,"metal")
        frame.box(0,.146,3.012,4.161,.222,.088,"pearl")
        for sign_ in (-1,1):
            frame.box(sign_*1.483,-.052,1.216,1.193,.081,2.432,"pane1")
            for dy in (.92,1.977):
                frame.box(sign_*dy,-.111,1.497,.082,.104,3.014,"brushed")
                frame.box(sign_*dy,.182,1.497,.071,.132,3.014,"metal")
            frame.box(sign_*1.421,.11,1.219,.948,.089,2.406,"pane0")
            frame.box(sign_*(h.GAP+.048),.119,1.176,.078,.081,2.349,"metal")
            frame.box(sign_*1.229,-.198,1.225,.033,.05,.814,"chrome")
            frame.box(sign_*1.063,.237,1.225,.036,.052,.809,"chrome")
        for z in (2.387,3.02):
            frame.box(0,-.136,z,4.139,.114,.088,"pearl")
        frame.box(0,.089,.009,1.775,.266,.018,"chrome_edge")
    canopy=c.part(h.KEY,"canopy")
    canopy.block(h.WEST-.11,a+.048,y0,h.RAMP_Y,6.659,6.798,"ash1")
    canopy.box(h.WEST-.126,(y0+h.RAMP_Y)*.5,6.723,.112,h.RAMP_Y-y0,.135,"metal")
    for n in range(6):
        y=y0+.21+n*1.248
        canopy.box(a-1.381,y,6.559,2.825,.136,.21,"rail")
        canopy.tube((a-.17,y,6.441),(a-1.96,y,6.597),.052,"ash2",6)
    for y in (86.484,88.937,91.309):
        canopy.cyl(a-1.439,y,6.586,.164,.102,"mirror")


def lobby(c):
    """What can be seen through the open doorway. No clinical rooms."""
    p=c.part(h.KEY,"lobby",1)
    y0,y1=h.FRONT_N,h.TIP
    for y,angle in ((y0,N),(y1,0)):
        with p.at((h.ENTRY+h.CORE)/2,y,h.SILL,angle):
            p.box(0,-.041,.419,h.CORE-h.ENTRY,.082,.839,"marble_cap")
            p.box(0,-.061,.082,h.CORE-h.ENTRY,.108,.164,"slate")
            p.box(0,-.077,.881,h.CORE-h.ENTRY,.074,.059,"teal")
            for n in (-3.48,.06,3.57):
                p.box(n,-.087,1.955,1.444,.123,1.172,"chrome")
                p.box(n,-.158,1.926,1.348,.028,1.061,"paper")
                p.box(n,-.178,2.31,1.332,.027,.265,"teal")
    for y in (86.87,90.264):
        for x in (-618.46,-615.55,-612.651,-610.431):
            p.box(x,y,h.DECK-.039,1.134,.461,.081,"brushed")
            p.box(x,y,h.DECK-.087,1.07,.428,.021,"mirror")
    for x in (-617.25,-614.37):
        for i in range(4):
            a=x-.883+i*.598
            p.box(a,91.28,h.SILL+.447,.535,.492,.083,"teal")
            p.box(a,91.56,h.SILL+.722,.535,.069,.536,"green_glass")
            p.box(a,91.35,h.SILL+.215,.078,.094,.434,"rail")
            p.box(a,91.35,h.SILL+.036,.287,.426,.055,"chrome")
        c.obstacle(h.KEY,x,91.372,2.384,.728,h.SILL,.998)
    p.box(-613.94,86.069,h.SILL+.453,3.941,1.367,.901,"alabaster")
    p.box(-613.94,86.111,h.SILL+.957,4.052,1.559,.131,"brushed")
    c.obstacle(h.KEY,-613.94,86.111,4.052,1.559,h.SILL,1.032)
    for i in (-1,1):
        p.box(h.CORE-.271,h.DOOR+i*.661,h.SILL+1.297,.119,1.26,2.594,"pane0")
        p.box(h.CORE-.366,h.DOOR+i*.139,h.SILL+1.21,.084,.045,.877,"chrome")


def build(c,t):
    portal(c)
    doorstep(c)
    north(c,t)
    fascia(c)
    lobby(c)


def notices(c):
    """Unlettered boards, drip lines and the outer sills visible in 3-08_F."""
    p=c.part(h.KEY,"stands",2)
    for i,(y,x) in enumerate(((91.216,-622.91),(90.527,-622.89),(89.838,-622.85),
                              (86.94,-622.19),(85.99,-622.52))):
        hue="teal" if i<3 else "guide_blue"
        with p.at(x,y,h.SILL,W+(.204 if i==4 else .015)):
            for sign_ in (-1,1):
                p.tube((sign_*.294,-.17,.035),(sign_*.294,0,1.177),.021,"metal",6)
                p.tube((sign_*.294,.242,.035),(sign_*.294,.025,1.132),.019,"metal",6)
                p.box(sign_*.294,.046,.035,.052,.469,.046,"rail")
            p.box(0,-.065,.739,.642,.078,1.023,hue)
            p.box(0,-.111,.748,.593,.025,.891,"paper")
            for z in (.435,.584,.939,1.084):
                p.box(0,-.13,z,.527,.018,.032,"collector_sky" if z<1. else "azalea")
            p.box(0,-.118,.236,.664,.164,.06,"brushed")
        c.obstacle(h.KEY,x,y,.522,.686,h.SILL,1.263,(.204 if i==4 else .015))
    for x,y,z in ((h.NW,102.163,5.727),(h.ENTRY,94.299,5.51),(h.WEST,83.071,5.44)):
        side=1 if x==h.NW else -1
        p.tube((x-.288,y,3.732),(x-.112,y+side*.21,4.283),.026,"chrome",7)
        p.tube((x-.112,y+side*.21,4.283),(x-.061,y+side*.21,z),.029,"slate",7)
    p.tube((h.WEST-.11,85.047,2.791),(h.WEST-.106,85.047,6.654),.064,"chrome",8)
    p.tube((h.WEST-.106,85.047,6.654),(h.WEST-.106,85.992,6.654),.064,"chrome",8)

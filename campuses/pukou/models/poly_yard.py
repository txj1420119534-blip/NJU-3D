"""Tie three perpendicular driveways to the north edge of Jinling Avenue."""
import shapely as sh
from lixing_terrace import wedge
from ribbons import lane
import poly_site as a
import poly_green as g

KEY="polyRoad"


def openings():
    # Cut only the 240 mm kerb of the existing avenue at these mouths.
    return sh.union_all([sh.Polygon([a.world(x+w*k,a.limit(x+w*k,d))
           for k,d in ((-1,5.),(1,5.),(1,5.8),(-1,5.8))]) for x,w,_ in a.RANGES])


def site(c,s):
    key=c.group(KEY,"研究中心 · 两侧边路与后院","road",
                "2024-09 guide · estimates under the trees",a.world(0.,28.91))
    p=c.part(key,"paving")
    d=c.part(key,"drain",1)
    trim=c.part(key,"edges")
    with p.at(a.X,a.Y,0.,a.ANGLE),d.at(a.X,a.Y,0.,a.ANGLE),trim.at(a.X,a.Y,0.,a.ANGLE):
        for x,w,z in a.RANGES:
            top=a.FOOT
            l,r=x-w,x+w
            y0,y1=a.limit(l),a.limit(r)
            tone="plaza" if not x else "service"
            p.prism([(l,y0),(r,y1),(r,top),(l,top)],1.38,z,tone)
            for k in (-1,1):
                u=x+k*(w-.116)
                trim.box(u,(a.limit(u)+top)*.5,z-.077,.231,top-a.limit(u),.198,"edge")
            if not x:continue
            wedge(p,l,r,top,a.CROSS,z,a.YARD,tone,1.382)
            for k in (-1,1):
                u=x+k*(w-.116)
                edges=[(top,a.CROSS)]
                if x==a.WEST and k==-1:
                    import net_site
                    left=net_site.junction(net_site.APR)[1]
                    right=net_site.junction(0.)[1]
                    edges=[(top,left-.016),(right+.016,a.CROSS)]
                for v0,v1 in edges:
                    g0=z+.022+(a.YARD-z)*(v0-top)/(a.CROSS-top)
                    g1=z+.022+(a.YARD-z)*(v1-top)/(a.CROSS-top)
                    wedge(trim,u-.116,u+.116,v0,v1,g0,g1,"edge",1.754)
        # Leave three square pits open through the apron to the soil.
        apron=sh.box(a.WEST-a.WK,a.CROSS,a.OUTER,a.END)
        for x,y in g.PITS:
            t=g.BED
            hole=sh.box(x-t,y-t,x+t,y+t)
            apron=apron.difference(hole)
            bezel=hole.buffer(.115,join_style="mitre")
            trim.prism(bezel.difference(hole),a.YARD-.272,a.YARD+.085,"edge")
            c.obstacle(key,*a.world(x,y),2*t+.23,2*t+.23,2.149,.363,a.ANGLE)
        p.prism(apron,1.369,a.YARD,"concrete")
        # Channels and grates end short of both turning radii.
        for u in (-23.,-15.,-7.,1.,9.,17.):
            d.top(u+3.996,30.337,a.YARD+.0017,7.984,.19,"gunmetal")
            for j in range(54):
                d.top(u+.078+j*.148,30.337,a.YARD+.0034,.046,.159,"silver")
        for u in (-24.,-18.,-12.,-6.,0.,6.,12.,18.,24.):
            d.top(u,(a.END+a.CROSS)*.5,a.YARD+.001,.018,a.END-a.CROSS,"seam")
        p.block(-a.HALF,a.HALF,a.FOOT,a.F+.702,1.376,a.PAD,"stair")
        for k in range(15):
            u=(k-7)*.842
            d.top(u,-4.334,a.PAD+.0017,.007,2.716,"seam")
        for j in range(4):
            d.top(0.,a.FOOT+.621+j*.62,a.PAD+.0014,2*a.HALF,.008,"seam")
        for k in (-1,1):
            trim.box(k*(a.HALF-.114),-3.538,a.PAD-.099,.226,4.343,.267,"edge")
            d.top(0.,a.FOOT-.19+k*.054,a.PAD+.002,2*a.FRONT-.503,.061,"gunmetal")
        for j in range(47):
            d.top((j-23)*.145,a.FOOT-.19,a.PAD+.003,.018,.178,"chrome_edge")
        for j in range(8):
            d.top(0.,a.FOOT-1.08-j, a.PAD+.001,2*a.FRONT-.493,.014,"slate")
    for name,u,end,w in (("研究中心西路",a.WEST,a.END,2*a.WK),
                         ("研究中心正门",0.,a.FOOT,2*a.FRONT),
                         ("研究中心东路",a.EAST,a.CROSS,2*a.EK)):
        lane(s,name,sh.LineString([a.world(u,a.limit(u)),a.world(u,end)]),w)
    lane(s,"研究中心后院",sh.LineString([a.world(k,29.547) for k in (a.WEST,a.EAST)]),8.473)
    s.reserve.append(sh.Polygon([a.world(u,v) for u,v in [
        (-7.,a.FOOT),(7.,a.FOOT),(7.,1.15),(-7.,1.15)]]))
    # The two low cheeks flank the upper flight, far enough apart for a
    # person to turn back at the door. Block cutting through their sides.
    for k in (-1,1):
        c.obstacle("northCourt",*a.world(3.063*k,(a.TOE+a.F+.653)*.5),
                   .322,a.F+.653-a.TOE,1.95,1.35,a.ANGLE)

"""Individual tiled slopes, soldered flashings and the two solar groups.

All components are meshes. Material changes follow the roof grid, no
map or imagery is attached to the model. See notes/gables.md.
"""
from random import Random
import gables as g


def wedge(p,lo,hi,a,b,za,zb,down,far,mat):
    q=[(lo,a,down),(hi,a,down),(hi,b,far),(lo,b,far),
       (lo,a,za),(hi,a,za),(hi,b,zb),(lo,b,zb)]
    p.add(q,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def panel(p,x0,x1,y0,y1,z0,z1,mat):
    p.panel([(x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1)],mat)


def layer(p,i,j,left,right,south,north,za,zb,k=0):
    """Coursed plates on an actual pitched slab, with a separate drip edge."""
    dark=i==4
    red=i>=10
    if red:
        colors=("slope_scarlet","slope_red","slope_red","slope_patch")
    elif dark:
        colors=("slope_soot","slope_dark","slope_dark")
    else:
        colors=("slope_fawn","slope_sand","slope_fawn","slope_sun","slope_ochre")
    r=Random(i*1037+j*81+3302*k)
    low=min(za,zb)
    slope=(zb-za)/(north-south)
    wedge(p,left+.049,right-.049,south+.044,north-.044,
          za-.148+.044*slope,zb-.148-.044*slope,low-.47,low-.47,"tile_cream")
    # The fascia follows both pitches. The soffit used to be a level
    # plane, obscuring the whole end triangle and the rear wall.
    wedge(p,left,right,south,north,za-.04,zb-.04,za-.161,zb-.161,"slope_drain")
    # Rectangular replacement patches accumulated along the ridge.
    w=right-left
    nr=round((north-south)/.301)
    nc=round(w/.356)
    marks=[]
    if not dark and not red:
        for n in range(3 if not k else 1):
            span=r.randint(3,8)
            col=r.randint(0,max(1,nc-span))
            row=r.randint(max(0,nr-5),nr-1) if n!=2 else r.randint(0,nr-1)
            marks.append((col,col+span,max(0,row-r.randint(1,4)),row,r.choice(("slope_patch","slope_plum","slope_rose"))))
    for row in range(nr):
        v=row/nr
        v1=(row+1)/nr
        y0=south+(north-south)*v
        y1=south+(north-south)*v1
        z0=za+(zb-za)*v
        z1=za+(zb-za)*v1
        z0+=.003 if za<zb else -.014
        z1+=-.014 if za<zb else .003
        for col in range(nc):
            a=left+w*col/nc
            b=left+w*(col+1)/nc
            mat=r.choice(colors)
            for l,h,m,n,tint in marks:
                if l<=col<h and m<=row<=n:mat=tint
            panel(p,a,b,y0,y1,z0,z1,mat)
        # Exposed lateral rim of each row, facing away from the ridge.
        if za<zb:
            p.wall((left+right)/2,y0,z0-.015,w,.03,colors[0])
        else:
            p.panel([(right,y1,z1-.03),(left,y1,z1-.03),(left,y1,z1),(right,y1,z1)],colors[0])
    for col in range(1,nc,3):
        x=left+w*col/nc
        p.tube((x,south,za-.009),(x,north,zb-.009),.022,colors[-1],5)
    y=south if za<zb else north
    p.box((left+right)*.5,y,low-.14,w+.032,.11,.115,"slope_drain")
    y=north if za<zb else south
    p.box((left+right)*.5,y,max(za,zb)-.039,w+.052,.139,.119,"tile_grey")
    for x in (left+.016,right-.016):
        p.tube((x,south,za+.008),(x,north,zb+.008),.038,"tile_grey",6)


def solar(p,j):
    """Two racks on the long plane, plus a pair of tanks on the west unit."""
    for k in range(6):
        x=2.95+2.39*k
        a,b=.31,4.23
        up=g.RISE/g.RUN
        z,z2=a*up+.213,b*up+.213
        for y in (a,b):
            p.box(x,y,y*up+.109,2.34,.086,.213,"collector_edge")
        panel(p,x-1.147,x+1.147,a,b,z,z2,"collector_edge")
        panel(p,x-1.094,x+1.094,a+.042,b-.042,z+.037,z2+.012,
              "collector_sky" if (k+2*j)%5==1 else "collector")
        for i in range(1,6):
            y=a+(b-a)*(i/6)
            p.box(x,y,up*y+.245,2.179,.016,.01,"slate")
    for y in (.272,4.287):
        p.tube((1.4,y,y*g.RISE/g.RUN+.221),(16.42,y,y*g.RISE/g.RUN+.221),.032,"collector_edge",8)
    if j:return
    for x in (6.41,12.29):
        p.cyl(x,6.748,1.073,.69,1.648,"brushed",20)
        for d in (1.381,2.061,2.646):
            p.cyl(x,6.748,d,.704,.041,"silver",20)
        p.cyl(x,6.748,2.721,.716,.126,"metal",20)
        p.cyl(x,6.748,2.847,.382,.069,"cap_cold",16)
        p.tube((x,6.105,1.815),(x,4.262,1.815),.058,"silver",8)
        p.tube((x,4.262,1.845),(x,4.262,1.512),.058,"silver",8)
    p.tube((6.993,6.748,2.202),(11.68,6.748,2.202),.052,"metal",10)


def deck(c,key,i,j):
    part=c.part(key,"tiles")
    face=c.part(key,"attic")
    x,y,z=g.place(i,j,0,0,0)
    with part.at(x,y,z,g.ANGLE),face.at(x,y,z,g.ANGLE):
        layer(part,i,j,0.,g.WIDTH,0.,g.RUN,0.,g.RISE)
        face.block(.051,g.WIDTH-.051,g.RUN-.052,g.RUN+.101,-.51,g.RISE-.035,"pale")
        face.block(g.ENDS[0]+.034,g.ENDS[-1]-.034,g.RUN+.099,5.581,-.416,-.142,"membrane")
        for bay in range(3):
            a,b,v,h,d,k=g.profile(i,j,bay)
            layer(part,i,j,a,b,v,d,h,k,bay+1)
            if (i,j) in g.HIGH_ROOMS and bay==1:
                face.block(a+.059,b-.059,v+.061,d-.122,-.46,k-.38,"tile_cream")
                for u in (a+1.64,a+3.507):
                    face.wall(u,v+.051,3.014,.699,.779,"pane1")
                    face.box(u,v+.01,2.609,.811,.131,.068,"stone")
            face.block(a+.042,b-.042,v+.024,v+.176,k-.441,h-.151,"pale")
        if i>=10:
            with c.part(key,"collector").at(x,y,z,g.ANGLE) as rack:solar(rack,j)

"""Faded PU finish for the nine western outdoor courts.

3-11_d shows uneven wear in the eastern pair and dark seams across
the lanes. View 3-11_f has deeper grey tones at the northwest basket.
The fields below are drawn from scratch in court space.
Nothing depends on a panorama texture, a UV unwrap or vertex colours.
"""
import numpy as np
from scipy.spatial import Delaunay
from materials import MAT
import west_runoff as outer

# Approximate centre lines and half widths of the darker seams. The
# same direction is used on both sides of the pedestrian crossing.
SCARS=(
    [(-4.3,-13.9,-4.71,-4.,.112)],
    [(-7.28,-12.8,-7.46,14.,.228),(-7.88,14.3,-2.1,13.97,.302),
     (-7.9,6.17,-1.4,6.27,.264),(-7.98,2.63,-.2,2.607,.219),
     (-7.94,.21,-3.46,.18,.109),(-8.06,-6.3,.4,-6.9,.152),
     (-.12,-13.,-.37,5.3,.342)],
    [(.08,-6.2,-.05,.31,.194),(1.16,-5.77,8.01,-5.7,.09),
     (-.23,2.4,-.41,9.7,.109)],
    [(-8.15,-14.1,-8.2,2.4,.2),(-8.11,-5.76,.43,-5.84,.283),
     (-6.78,-8.,-6.55,-4.7,.208),(-8.14,.12,-.15,.13,.131),
     (4.94,-9.45,5.08,10.39,.238)],
    # The trees hide individual cracks in the upper rows. Preserve
    # the broad colour transitions without adding spurious repair lines.
    [],[],[],[],[])
GREEN=np.array([MAT["surf_"+str(j)] for j in range(10)])
RED=np.array([MAT["key_"+str(j)] for j in range(5)])


def wear(x,y,j):
    def waves(f,a,b):
        s=f*x+a
        t=f*y+b
        return np.sin(s+.764*np.sin(.79*t))*np.cos(t+np.cos(.87*s))
    rough=(.716*waves(9.23,.7,j)+.436*waves(16.914,1.,1.)+.321*waves(26.33,j,0.))
    fine=.48*waves(2.372,j,6.1)+.55*waves(4.316,.274,11.)+.71*rough
    soft=waves(.471,1.23,j*1.87)+.84*waves(.928,2.,1.37*j)
    # The finish is greener towards the western trees. Leave grey
    # margins outside the paint and broad bands in the eastern pair.
    clip=lambda t:np.minimum(1.,np.maximum(0.,t))
    base=(.273,.398,.147,.312,.143,.242,.316,.181,.336)[j]
    end=clip((abs(y)-11.6)/3.65)
    side=clip((abs(x)-5.87)/2.29)
    faded=clip(base+.075*soft+.096*fine+.231*end+.189*side)
    if j in (1,3):
        faded+=.188*clip((x+.71)/4.97)+.074*clip((y+8.)/13.1)
    if j==0:faded+=.224*clip((-y-3.)/10.)
    if j==6:faded+=.332*clip((-x+1.1)/6.)+.149*clip((-y-1.)/9.)
    repair=0.
    for u,v,a,b,w in SCARS[j]:
        f=clip(((x-u)*(a-u)+(y-v)*(b-v))/((a-u)**2+(b-v)**2))
        dist=np.hypot(x-u-f*(a-u),y-v-f*(b-v))
        near=clip((1.21*w+.162*fine+.063*soft+.337-dist)/.471)
        repair=np.maximum(repair,near)
    return clip(faded+repair*(.392+.059*fine))


def layer(p,j,x0,y0,w,h,z,key=False):
    # Sample irregularly, retaining a straight boundary. Use triangles
    # as one thin editable paint film, with no superposed stain decals.
    pitch=.264 if key else .361
    nx,ny=round(w/pitch),round(h/pitch)
    grid=np.array(np.meshgrid(np.arange(nx+1),np.arange(ny+1)),float).reshape(2,-1).T
    rng=np.random.default_rng(15421+j+round(100*(y0+16.)))
    grid+=rng.uniform(-.418,.418,grid.shape)*((grid>0)&(grid<[nx,ny]))
    uv=(grid/[nx,ny]-.5)*[w,h]+[x0,y0]
    faces=Delaunay(uv).simplices
    if not key:
        # The narrow repaint bands need more samples than the flat
        # centre. Split only edges carrying a substantial change.
        e=faces[:,[0,1,1,2,2,0]].reshape(-1,2)
        a,b=np.unique(np.sort(e,axis=1),axis=0).T
        mask=wear(*uv.T,j)
        change=(abs(mask[a]-mask[b])>.164)&(np.maximum(mask[a],mask[b])>.53)
        middle=(uv[a[change]]+uv[b[change]])*.5
        # Boundary points are kept on the line of the original rectangle.
        uv=np.vstack([uv,middle])
        faces=Delaunay(uv).simplices
    levels=wear(*uv[faces].mean(1).T,j)
    if key:ink=RED[np.searchsorted([.267,.454,.621,.816],levels)]
    else:ink=GREEN[np.searchsorted([.138,.263,.386,.508,.606,.705,.786,.86,.925],levels)]
    pts=np.column_stack([uv,np.full(len(uv),z)])
    p.add(pts.tolist(),faces.tolist(),"court_green")
    p.materials[-len(faces):]=ink.tolist()


def paint(p,j,span):
    layer(p,j,0.,0.,span,30.7,0.)
    for y in (-11.1,11.1):
        layer(p,j,0.,y,4.9,5.8,.002,True)


def asphalt(p,level):
    """Broken grey surfacing just outside the first north basket."""
    left=outer.WEST
    a,b=outer.END
    right=-484.066
    nx,ny=14,109
    grid=np.indices((nx+1,ny+1),dtype=float).reshape(2,-1).T
    r=np.random.default_rng(37181)
    grid+=r.uniform(-.376,.376,grid.shape)*((grid>0)&(grid<[nx,ny]))
    xy=[left,a]+grid/[nx,ny]*[right-left,b-a]
    faces=Delaunay(xy).simplices
    x,y=xy[faces].mean(axis=1).T
    age=.111*np.sin(x*3.54+y*.898)+.116*np.cos(y*2.31+np.sin(x*4.3))
    age+=r.normal(0.,.087,len(x))+.181*np.cos(x*.968)*np.sin(y*1.19)
    grad=np.searchsorted([-.225,-.113,.117,.28],age)
    shades=np.array([MAT[k] for k in ("surf_8","surf_7","surf_joint","surf_6","surf_5")])
    points=np.c_[xy,np.full(len(xy),level-.008)]
    p.add(points.tolist(),faces.tolist(),"surf_joint")
    p.materials[-len(faces):]=shades[grad].tolist()


def crossing(c,level):
    """Grey square inserts across the pedestrian gap on 3-11_d."""
    from random import Random
    rng=Random(1812)
    p=c.part("ball","passage")
    d=c.part("ball","pavers",1)
    # Narrow mortar joints over the entire pedestrian gap. Pillar and
    # tree surrounds are separate from the walking surface.
    span=34.421
    with p.at(-448.543,201.826,level,-.01526),d.at(-448.543,201.826,level,-.01526):
        p.box(0.,0.,-.045,span,6.134,.094,"surf_joint")
        w=span/86.
        h=6.128/15.
        for i in range(86):
            for j in range(15):
                u=(i-42.5)*w
                v=(j-7.)*h
                mat=rng.choices(("surf_gray","surf_old","surf_light"),(55,43,2))[0]
                if (i,j) in ((38,11),(63,4),(63,11)):mat="surf_light"
                d.top(u,v,.005,w-.008,h-.009,mat)
        # Drain cover and small white repairs, also in the overhead.
        for u,v in ((-3.208,1.744),(-13.465,2.421),(14.033,.663)):
            p.box(u,v,.008,.561,.593,.012,"surf_joint")
            d.top(u,v,.016,.502,.534,"service")
            for x in (-.136,.136):d.top(u+x,v,.017,.072,.029,"tar")
    # Three trunks project into the path. Two matching pits are empty.
    for j,(x,y) in enumerate(PITS):
        mat="soil" if j<3 else "turf_straw"
        p.box(x,y,.02+level,1.13,1.14,.082,mat)
        for side in (-.564,.564):
            p.box(x+side,y,level+.088,.119,1.246,.232,"ash2")
            p.box(x,y+side,level+.088,1.01,.118,.232,"ash2")
            d.top(x+side,y,level+.205,.097,1.228,"cap_warm")
            d.top(x,y+side,level+.205,.996,.105,"cap_warm")
        c.obstacle("ball",x,y,1.22,1.22,level-.04,.307)
    # Continue the substrate under the rotated green deck.
    asphalt(c.part("ball","runoff"),level)
    # The tower and track are on opposite sides. Both outside lines
    # in D and U have a low curb.
    p=c.part("ball","kerbs")
    for x,lo,hi in ((-465.697,134.873,198.922),(-467.423,204.985,237.98),
                    (-431.392,134.873,198.395),(-430.413,204.489,271.135),
                    (outer.WEST+.119,*outer.END)):
        n=round((hi-lo)/1.584)
        for j in range(n):
            p.box(x,lo+(hi-lo)*(j+.5)/n,level-.11,.226,(hi-lo)/n-.009,.298,"surf_trim")
        # Also guard against walking off the artificial level change
        # where grass heights along the terrace are still approximate.
        c.obstacle("ball",x,.5*(hi+lo),.217,hi-lo,level-.18,.487)
    c.camera("BankGap","球场中横道",(-462.329,201.915,level+1.66),
             (-441.236,201.488,level+1.29),29)
    c.camera("BankPits","树池和铺砖",(-436.946,197.344,level+1.66),
             (-442.238,203.882,level+1.314),23)


PITS=((-442.098,203.738),(-437.252,203.564),(-432.063,203.369),
      (-442.294,199.842),(-432.122,199.651))

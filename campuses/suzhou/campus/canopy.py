"""Small branching shoots used by the repeated broadleaf and hedge meshes.

Values are visual approximations in metres. A coarse crown lobe represents
several adjacent shoots. The outline is built from actual geometry at every
view angle. Verge clearance is evaluated on the resulting meshes.
"""
from math import cos,sin,pi
from geometry import lerp


def tuft(m,root,colors,length,rng,count):
    """Overlapping groups of blades around a bud, open at the stem end."""
    x,y,z=root
    theta=rng.uniform(0.,pi*2)
    for i in range(count):
        theta+=2.39996
        side=rng.uniform(-.38,.38)
        r=length*rng.uniform(.761,1.137)
        a=(i+.51)/count
        wind=(a-.39)*2.784
        u,v=cos(theta),sin(theta)
        tip=r*cos(wind)
        h=r*sin(wind)
        b=rng.uniform(.286,.44)*r
        l=.619*tip+.168*r*sin(wind)
        t=h*.63+r*.122
        m.poly(rng.choice(colors),[root,
               (x+l*u+v*b,y+l*v-u*b,z+t+side*b),
               (x+u*tip,y+v*tip,z+h),
               (x+l*u-v*b,y+l*v+u*b,z+t-side*b)])


def spray(m,root,theta,rise,length,size,colors,rng,count,woody=False):
    """Opposite pairs bend out from the shoot. Individual blades are two triangles."""
    x,y,z=root
    dx,dy=length*cos(theta),length*sin(theta)
    dz=length*rise
    if woody:m.tube('bark',root,(x+dx,y+dy,z+dz),.008,.0035,3,False)
    for j in range(count):
        t=(j+1)/(count+.3)
        side=1 if j%2 else -1
        turn=theta+side*rng.uniform(.46,1.44)*(1.-.5*t)
        r=size*rng.uniform(.773,1.18)*(1.14-.359*t)
        u,v=r*cos(turn),r*sin(turn)
        a,b,c=x+dx*t,y+dy*t,z+dz*t
        w=r*(rng.uniform(-.876,.711)+.26*rise)
        tilt=rng.uniform(-.182,.162)
        g=r*rng.uniform(.057,.166)
        d=rng.uniform(.241,.406)
        # Vary blade angle as well as the local plane of the twig.
        m.poly(rng.choice(colors),[(a,b,c),
              (a+.466*u+d*v,b+.466*v-d*u,c+.51*w+g+tilt*r),
              (a+u,b+v,c+w),
              (a+.503*u-d*v,b+.503*v+d*u,c+.53*w+g-tilt*r)])


def bough(m,start,tip,angle,radius,colours,rng,detail=1):
    """Tapered forks, groups of short shoots and a small shaded leaf core."""
    a,b,c=colours
    x,y,z=tip
    forks,shoots,leaves=[(4,3,5),(5,5,7),(6,7,8)][detail]
    d=radius
    tone=(a,a,b)
    tuft(m,tip,tone,d*.512,rng,18+detail*6)
    # A short inner lateral breaks up the bare radial spoke.
    node=lerp(start,tip,.696)
    tuft(m,node,(a,a,b),d*.372,rng,12)
    for j in range(forks):
        az=angle+2*pi*j/forks+rng.uniform(-.37,.37)
        along=rng.uniform(.481,.777)
        lift=(j%3-1)*.45+rng.uniform(-.23,.225)
        joint=(x+d*along*cos(az),y+d*along*sin(az),z+d*lift)
        seed=lerp(start,tip,.593 if j%2 else .783)
        m.tube('bark',seed,joint,.026,.007,4,False)
        scale=d*rng.uniform(.9,1.215)
        tone=(a,b,b) if lift<0 else (b,b,c)
        # The denser core is tucked inside the outermost leaf tips.
        tuft(m,joint,tone,scale*(.439-.029*detail),rng,15+detail*2)
        for i in range(shoots):
            theta=az+2.39996*i+rng.uniform(-.44,.44)
            rise=rng.uniform(-.88,.99)+lift*.247
            length=scale*rng.uniform(.425,.717)
            size=rng.uniform(.238,.327)*scale**.44*(1.21 if detail==0 else 1.)
            colors=colours if i%3 else tone
            spray(m,joint,theta,rise,length,size,colors,rng,leaves,detail>=1 or i%2==0)


def hedge(m,x,y,theta,colours,rng):
    """Low hedge at path edges. Preserve the nominal 1 m plant radius."""
    a,b,c=colours
    z=.409+rng.uniform(-.065,.082)
    foot=(x*.78,y*.78,-.082)
    tip=(x,y,z-.123)
    m.tube('bark',foot,tip,.029,.015,4,False)
    tuft(m,tip,(a,b,b),.399,rng,20)
    for j in range(9):
        az=theta+j*2.39996
        start=(x+.243*cos(az),y+.247*sin(az),z+rng.uniform(-.149,.273))
        if j%2==0:m.tube('bark',tip,start,.011,.006,3,False)
        spray(m,start,az,rng.uniform(-.41,.903),.254,.211,colours,rng,5)

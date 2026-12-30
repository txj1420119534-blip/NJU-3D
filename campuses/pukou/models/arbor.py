"""Avenue planting close to the camera. Scale and species are estimates."""
from math import sin,cos,sqrt,tau


def add(p,v,t=1):
    return (p[0]+v[0]*t,p[1]+v[1]*t,p[2]+v[2]*t)


def direction(angle,t):
    k=sqrt(max(0.,1-t*t))
    return k*cos(angle),k*sin(angle),t


def spray(p,r,base,az,level,shade,size):
    # A pair of folded blades at each node. The two halves have separate
    # normals. Smallest twigs are implicit in the blades.
    tilt=r.uniform(-.84,.82)
    branch=direction(az,tilt)
    for j in range(6):
        a=az+(-1 if j%2 else 1)*r.uniform(.41,1.42)
        blade=direction(a,r.uniform(-.62,.91))
        b=add(base,branch,size*.185*j)
        length=size*r.uniform(.56,.98)
        bend=add(add(b,blade,length*.46),(0,0,1),.096*length)
        fold=(-sin(a),cos(a),r.uniform(-.48,.37))
        colour=max(0,min(4,level+r.choice((-1,0,0,0,1))))
        p.panel([b,add(bend,fold,-length*.277),add(b,blade,length),
                 add(bend,fold,length*.216)],f"leaf{shade}_{colour}")


def bole(p,wash,radius):
    """Continuous buttress flares and a whitewashed shaft."""
    n=18
    last=[]
    for z,swell in ((-.319,1.26),(.018,1.),(.187,.534),(.369,.187),(wash[2],.0)):
        ring=[]
        for j in range(n):
            a=tau*j/n
            d=radius*(1.+swell*(.273+.563*(.5+.5*sin(5*a+.23))**2))
            ring.append((wash[0]*z/wash[2]+cos(a)*d,wash[1]*z/wash[2]+sin(a)*d,z))
        if last:
            for j in range(n):p.panel((last[j-1],last[j],ring[j],ring[j-1]),"whitewash")
        last=ring
    return last


def canopy(p,r,shade,street=False):
    """A split trunk with radial scaffold, staggered clusters and outer sprays."""
    fork=(r.uniform(-.17,.12),r.uniform(-.15,.12),r.uniform(2.31,2.62))
    wash=(fork[0]*.47,fork[1]*.47,1.22)
    centre=(r.uniform(-.16,.25),r.uniform(-.21,.16),5.858)
    if street:
        wash=(*wash[:2],1.38)
        centre=(centre[0],centre[1],6.956)
        bole(p,wash,.168)
    else:p.tube((0,0,-.34),wash,.224,"whitewash",12,end=.178)
    p.tube(wash,fork,.18,"bark",11,end=.158)
    p.tube(fork,centre,.165,"bark",9,end=.058)
    for i in range(0 if street else 6):
        az=i*tau/6
        p.tube((0,0,.37),(.51*cos(az),.51*sin(az),-.033),.098,"whitewash",6,end=.033)
    # Fibonacci directions distributed on a rounded crown. Keep a rough
    # silhouette from below while hiding the larger internal volumes.
    for j in range(24):
        t=(j+.55)/24
        az=j*2.39996+r.uniform(-.19,.19)
        v=direction(az,2*t-1)
        end=add(centre,v,r.uniform(1.934,2.236) if street else r.uniform(2.12,2.46))
        root=(fork[0],fork[1],fork[2]+t*2.437)
        bend=add(root,direction(az+.29,.5),r.uniform(.94,1.23))
        p.tube(root,bend,.079-t*.027,"bark",7,end=.046)
        p.tube(bend,end,.05,"bark",6,end=.023)
        dark=max(0,min(2,int(t*3.1)))
        p.oval(*add(centre,v,1.724),1.16,1.21,1.13,f"leaf{shade}_{dark}",7,4,r,.58)
        for i in range(7):
            a=i*2.3999+az
            d=direction(a,(i+.71)/3.5-1)
            g=add(end,d,r.uniform(.59,.974))
            k=max(0,min(4,round(.22+(g[2]-2.96)*.522+r.uniform(-.36,.54))))
            p.tube(end,g,.027,"bark",4,end=.009)
            width=r.uniform(.48,.77)
            p.oval(*g,width,width*r.uniform(.9,1.1),width*.93,f"leaf{shade}_{max(0,k-1)}",7,4,r,.72)
            for q in range(4):
                b=a+q*1.573+r.uniform(-.34,.34)
                limb=direction(b,r.uniform(-.93,.95))
                h=add(g,limb,width*.924)
                p.oval(*h,.383,.346,.327,f"leaf{shade}_{k}",5,3,r,.69)
                for f in range(7):
                    az2=b+2.3999*f
                    start=add(h,direction(az2,(f+.54)/3.5-1),r.uniform(.221,.364))
                    spray(p,r,start,az2,k,shade,r.uniform(.155,.252))


def topiary(p,r,shade):
    """Clipped round evergreen with sprays over a darker core."""
    p.tube((0,0,-.13),(0,0,.57),.082,"bark",6,end=.041)
    p.oval(0,0,.693,1.033,1.04,.681,f"leaf{shade}_0",11,5,r,.23)
    for j in range(32):
        az=j*2.399
        u,v,w=direction(az,(j+.5)/16-1)
        a=(u*.95,v*.959,.697+w*.583)
        k=min(3,max(0,round(1.09+w*1.62+r.uniform(-.6,.52))))
        p.oval(*a,.312,.318,.239,f"leaf{shade}_{k}",6,3,r,.533)
        for i in range(8):
            b=az+2.399*i
            start=add(a,direction(b,(i+.53)/4-1),.219)
            spray(p,r,start,b,k,shade,.132)

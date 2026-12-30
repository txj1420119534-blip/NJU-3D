"""Two sunken vehicle approaches in V125. Model the exterior, not a garage."""
from math import pi
from geometry import rotate
from ring_road import Z
from ring_frame import GREEN,RED,AX,point

# metres, plan position of crest, direction, outer clear width, run, bottom
SLOPES=[
 ('west',GREEN,pi/2,6.387,25.073,-3.282,'green_lane'),
 ('east',RED,0.,6.723,32.471,-3.411,'brick_lane')]


def profile(d,length,base):
    """Half-grade transitions at both ends of the open cut."""
    t=2.102
    g=(base-Z)/(length-t)
    if d<=0.:return Z
    if d<t:return Z+d*g*.5
    if d<length-t:return Z+(d-t*.5)*g
    if d<length:return base-(length-d)*g*.5
    return base


def build(s):
    group=s.meta['south_ring']={'openings':[]}
    for key,(x,y),theta,w,d,base,tone in SLOPES:
        label='四号楼前绿坡' if theta else '三号楼前红坡'
        p=s.part('09_roads','ring_ramp_'+key,label,point(x,y,0.),AX+theta)
        half=w*.5
        s.avoid(p,[(-.171,-half-.816),(d+1.132,-half-.816),(d+1.132,half+.816),(-.171,half+.816)])
        def place(a,b):
            i,j=rotate(a,b,theta)
            return point(x+i,y+j,0.)[:2]
        # Validate that the walk surface and film use the same terrain void.
        group['openings'].append([place(a,b) for a,b in
           [(-.108,-half-.109),(d+.17,-half-.109),(d+.17,half+.109),(-.108,half+.109)]])
        heights=(0.,2.102,d-2.102,d)
        def band(k,a,b,v,r,h=0.,thick=.022):
            e,f=profile(a,d,base)+h,profile(b,d,base)+h
            return p.inclined(k,[(a,v),(b,v),(b,r),(a,r)],(e,f,f,e),thick)
        for a,b in zip(heights,heights[1:]):
            band(tone,a,b,-half-.16,half+.16,0.,.254)
            band('ochre',a,b,-.057,.057,.012)
            for k in (-1,1):
                band('step',a,b,k*(half-.161),k*(half+.137),.175,.304)
                band('pearl',a,b,k*(half-.447),k*(half-.508),.011)
        for k in (-1,1):
            r=k*half
            p.slab('stone',-.073,r,d+.514,r+k*.381,base-.16,.328)
            p.slab('slate',-.117,r-k*.043,d+.543,r+k*.455,.317,.437)
            p.rail((.221,r+.185*k,.389),(d-2.33,r+.185*k,.389),1.124,1.363,'lab_rib',True)
            p.slab('base',d-2.513,r-k*.084,d+.313,r+k*.517,.283,1.018)
            for j in range(6):
                a=2.037+j*(d-3.882)/5
                h=profile(a,d,base)
                p.box('alloy',a,r-k*.057,h+.428,.154,.144,.283)
                p.box('light',a,r-k*.125,h+.465,.121,.037,.128)
                if j>2:
                    p.box('lab_ash',a,r-k*.008,(h+.252)*.5,.047,.045,.354-h)
        for i in range(int((d-6.)/.499)):
            a=2.719+i*.499
            if 4.17<a<7.42:continue
            for k in (-1,1):
                band('lab_rib' if theta else 'mulberry',a,a+.027,k*.177,k*(half-.614),.007,.012)
        for k in (-1,1):
            mid=k*w*.231
            tip=5.924-k*1.593
            for lateral in (-1,1):
                def arrow(x,y):
                    return x,y,profile(x,d,base)+.018
                p.beam('line',arrow(tip,mid),arrow(tip+k*.993,mid+lateral*.56),.185,.018)
            band('line',4.491,7.241,mid-.096,mid+.096,.021,.016)
        p.slab('charcoal',d-.151,-half,d+.441,half,base-.309,.381)
        p.slab('lab_ash',d-2.62,-half-.526,d+.784,half+.533,.193,.851)
        p.slab('slate',d-2.441,-half-.261,d+.561,half+.24,.847,.944)
        p.slab('meadow',d-2.342,-half-.162,d+.466,half+.132,.927,1.036)
        p.box('light',d-2.394,0.,.138,w-.53,.168,.112)
        p.slab('base',d-2.66,-half-.067,d-2.316,half+.123,-.124,.212)
        for a in (-.311,d-.57):
            p.slab('lab_rib',a-.161,-half,a+.141,half,profile(a,d,base)-.043,profile(a,d,base)+.008)
            for t in range(28):
                p.box('alloy',a,-half+w*(t+.5)/28.,profile(a,d,base)+.011,.338,.041,.015)

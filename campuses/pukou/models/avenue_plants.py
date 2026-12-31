"""Layered broadleaves and cedar-like trees in the residential courtyards.

The two rows follow breaks in the canopy on 2-06 and 3-04. Tree heights,
species, trunks and crown shapes are illustrative. Multiple prototypes
vary the scaffold as well as the tint, taper and orientation.
"""
from math import cos,sin,pi,sqrt,tau
from random import Random
from arbor import direction,add,spray
from residence_wings import place
import dining as g
import residence as r


def bole(p,rng,height,radius,washed=True):
    """Flared trunk with a continuous, tapered ring at the root collar."""
    u,v=rng.uniform(-.25,.25),rng.uniform(-.19,.22)
    wash=.98+.277*sin(12*u+6*v)
    n=14
    vertices=[]
    for z,r,flare in ((-.19,1.35,.544),(.01,1.18,.467),(.186,1.062,.288),
                      (.423,1.,.091),(wash,.899,.036),(height,.682,.019)):
        for j in range(n):
            a=tau*j/n
            d=radius*(r+flare*(.52+.41*sin(5*a+3*u)+.066*cos(2*a))+.027*sin(a*3))
            t=z/height
            vertices.append((u*t+.047*sin(pi*t)+d*cos(a),v*t+d*sin(a),z))
    # A single indexed boundary. The paint stops at the fourth ring.
    fs=[]
    for k in range(5*n):
        j=k+1 if (k+1)%n else k+1-n
        fs.append((k,j,j+n,k+n))
    fs.extend((tuple(reversed(range(n))),tuple(range(5*n,6*n))))
    first=len(p.faces)
    p.add(vertices,fs,"trunk_ash" if not washed else "trunk_chalk")
    from materials import MAT
    start=first+(8*n if washed else 4*n)
    p.materials[start:first+10*n]=[MAT["trunk_brown" if washed else "trunk_grey"]]*(first+10*n-start)
    return u,v,height


def roadside(p,seed):
    """Spreading forks above the Hall 15 notice board and the road edge."""
    rng=Random(4821+seed)
    palette=(2,0,2)[seed]
    trunk=bole(p,rng,2.031+.287*seed,.185+.018*seed,seed==1)
    rng2=Random(2230+seed)
    # More than one upright leader, with irregular, higher medial limbs.
    for i in range(7):
        theta=i*2.399+seed*.46
        width=1.074+.47*sin(theta)
        radius=.096+.039*(i%2)
        fork=add(trunk,(width*cos(theta),width*sin(theta),2.563+.352*cos(theta)))
        elbow=add(trunk,(width*.48*cos(theta+.351),width*.48*sin(theta+.351),1.033))
        p.tube(trunk,elbow,radius,"trunk_grey",8,end=radius*.83)
        p.tube(elbow,fork,.874*radius,"trunk_grey",7,end=.069)
        for j in range(4):
            # Climb towards the centre. Keep the low outer branches
            # clear of the top rail of the four-metre case.
            t=j/3
            az=theta+(-1 if (i+j)%2 else 1)*(.87-.552*t)
            reach=2.254-.255*t-1.619*t**3
            mid=add(fork,(cos(az+.241)*reach*.577,sin(az+.241)*reach*.577,.286+1.731*t))
            core=add(fork,(cos(az)*reach,sin(az)*reach,.97+4.492*t+.351*cos(i+j)))
            p.tube(fork,mid,.056,"trunk_brown",7,end=.034)
            p.tube(mid,core,.036,"trunk_brown",6,end=.015)
            low=0 if j<2 else 1
            p.oval(*core,1.191,1.085,1.168,f"leaf{palette}_{low}",8,5,rng,.667)
            for k in range(7):
                angle=az+k*2.399
                twig=add(core,direction(angle,(k-3)*.292),rng.uniform(.813,1.181))
                p.tube(core,twig,.018,"trunk_brown",5,end=.008)
                light=max(0,min(3,int(j*.723+rng.random()*1.252+.154*k-.421)))
                p.oval(*twig,.591,.604,.628,f"leaf{palette}_{light}",7,4,rng,.773)
                for h in range(6):
                    spin=h*2.4+angle
                    tip=add(twig,direction(spin,(h-2.5)*.324),rng.uniform(.435,.599))
                    spray(p,rng2,tip,spin,light,palette,.272)
                    spray(p,rng2,tip,spin+1.73,light,palette,.229)


def broadleaf(p,seed,palette,upright=False):
    rng=Random(197+seed)
    # Narrow crowns in the strip behind the white post. Keep real branch
    # lengths, crown depth and root width separate from trunk height.
    spread=.545 if upright else 1.
    base=bole(p,rng,3.03 if upright else 2.63,.201 if upright else .269)
    centre=add(base,(.048,-.067,3.961))
    for j in range(19):
        a=j*2.399963+rng.uniform(-.31,.31)
        t=(j+.5)/19
        rayon=sqrt(1.-(t*1.94-1.)**2)*2.77*spread
        b=(rayon*cos(a),rayon*sin(a),(4.14 if upright else 3.6)+t*6.46)
        u=add(base,direction(a-.287,1.171 if upright else .82),1.118+1.64*t)
        p.tube(base,u,.121-.041*t,"bark",7,end=.062)
        p.tube(u,b,.069,"bark",5,end=.021)
        low=min(int(t*2.95),2)
        core=add(centre,tuple((v-w)*.76 for v,w in zip(b,centre)))
        p.oval(*core,1.78*spread,1.761*spread,1.722,f"leaf{palette}_{low}",8,5,rng,.758)
        for k in range(6):
            az=k*2.4+a
            v=direction(az,2.*(k+.71)/6.41-1.)
            twig=add(b,v,rng.uniform(.68,1.103)*spread)
            m=max(0,min(3,int((twig[2]-3.)*.458+rng.uniform(-.351,.781))))
            p.tube(b,twig,.027,"bark",4,end=.009)
            width=rng.uniform(.629,.86)*(.748 if upright else 1.)
            p.oval(*twig,width,width*.883,width*1.021,f"leaf{palette}_{m}",6,4,rng,.84)
            for l in range(3):
                theta=az+l*2.206
                w=add(twig,direction(theta,l*.66-.693),width*.784)
                spray(p,rng,w,theta,m,palette,rng.uniform(.258,.405))
                # Two small tufts mask the silhouette of the inner volume.
                # Use an independent stream so the larger branch stays put.
                flecks=Random(191*seed+j*311+k*17+l)
                for t in (-1,1):
                    a=theta+.721*t
                    tip=add(w,direction(a,flecks.uniform(-.755,.76)),.228)
                    spray(p,flecks,tip,a,m,palette,.216)


def frond(p,x,y,z,az,reach,dip,rng,level):
    # Each drooping branch has two irregular flanks with staggered tips.
    colour=f"leaf2_{level}"
    with p.at(x,y,z,az):
        b=(.537*reach,0.,-.517*dip)
        e=(reach,0.,-dip+.127)
        p.tube((0.,0.,0.),b,.046,"bark",5,end=.029)
        p.tube(b,e,.031,"bark",5,end=.016)
        spine=[(0.,0.,0.)]
        for j in range(1,7):
            t=j/6
            w=(.17+sin(t*pi)*.359)*min(reach,1.425)
            mid=(reach*t,0.,-.976*t*dip+.092*t**3)
            for side in (-1,1):
                d=side*w*rng.uniform(.814,1.128)
                a=(mid[0]-.057,d,mid[2]-.134)
                b=(mid[0]+.251,d*.416,mid[2]-.267)
                c=(mid[0]-.318,d*.581,mid[2]-.033)
                k=max(0,min(4,level+rng.choice((-1,0,0,1))))
                p.add([spine[-1],c,a,b,mid],
                      [(0,1,4),(4,1,2),(4,2,3)] if side<0 else [(4,1,0),(2,1,4),(3,2,4)],colour)
                # Folded tufts break the planar edge and catch backlight.
                p.add([c,a,b,(a[0]+.176,1.033*a[1],a[2]-.385),
                       (a[0]+.091,a[1]*.61,a[2]+.174)],[(0,1,4),(1,3,2),(2,4,1)],f"leaf2_{k}")
            spine.append(mid)


def cedar(p,seed,lift=0.):
    rng=Random(3119+seed)
    root=bole(p,rng,2.85,.237)
    apex=(root[0]+.31,root[1]-.147,13.896)
    p.tube(root,apex,.139,"bark",8,end=.012)
    for j in range(12):
        t=(j+.217)/12
        # Retain both the bole and the leader. The lower branch whorls
        # on the footpath trees start farther up the same stem.
        axis=t+lift*(1.-t)/(apex[2]-root[2])
        x,y,z=add(root,tuple((u-v)*axis for u,v in zip(apex,root)))
        reach=3.968*(1-t)**.783
        m=0 if j<3 else 1 if j<7 else 2
        p.oval(x,y,z-.14,reach*.655,reach*.639,.858,"leaf2_"+str(m),9,4,rng,.791)
        for k in range(10-j//3):
            a=2.409*j+k*tau/(10-j//3)+rng.uniform(-.24,.24)
            frond(p,x,y,z+rng.uniform(-.29,.306),a,reach*rng.uniform(.881,1.137),
                  (.136+.944*(1.-t))*rng.uniform(.601,1.176),rng,m+k%2)
    for j in range(11):
        a=j*2.399
        frond(p,*add(apex,(0.,0.,-.069*j)),a,.285+.244*j/11.,.144,rng,3)


def belt(c,kit,site=None):
    """Two discontinuous rows with concrete access to the bicycle racks.
    The parapet at each change of grade meets the side of the approach."""
    key=kit.key
    rng=Random(31004)
    with place(c,key,"walk_verges",0.,0.) as p,place(c,key,"edging",0.,0.,detail=1) as q:
        def tree(u,v,z,j,mode,scale,lift=0.,upright=False,winter=False):
            if site is not None and z<0.:z=float(site.z(*g.world(u,v)))-g.Z
            # From the 3-04 station directly south of house 25 we see
            # the tiles and two complete window bands behind tower 24.
            # Only the tips of the closer conifers enter the lower crop.
            if mode and -55.<u<-51. and 136.<v<158.:
                scale=.925 if v<141. else .944 if v<150. else .952
            species="fir" if mode else "canopy"
            k=(2*j+int(abs(v)))%(2 if mode else 4)
            raised=not mode and -49.<u<-39. and -13.<v<50.
            if raised:k=j%3
            shape="_winter" if winter else "_raised" if raised else "_high" if lift else "_narrow" if upright else ""
            item=species+shape+str(k)
            part=c.part(key,item)
            if not part.vertices:
                if raised:roadside(part,k)
                elif mode:cedar(part,k,lift)
                elif winter:
                    # Seven positions between houses 19 and 21, bare in 2-12 and 3-10.
                    from ball_grove import bare
                    bare(part,661655+k,False)
                else:broadleaf(part,k,(0,2,0,2)[k],upright)
            c.instance(part,*g.world(u,v,z),rng.uniform(0.,tau),scale)
            c.obstacle(key,*g.world(u,v),.53*scale,.53*scale,g.Z+z-.084,2.66*scale)
        for i in range(6):
            for side in (-1,1):
                if side<0 and i<3:continue
                a,b=r.verge_plot(i,side)
                x=r.VERGE_E if side>0 else r.VERGE_W
                span=r.verge_depth(i,side)
                u,v=sorted((x,x+side*span))
                z=.106
                p.block(u,v,a,b,-.146,z,("turf2","turf1","turf0")[i%3])
                for y in (a,b):
                    q.box((u+v)*.5,y,.034,v-u+.078,.165,.23,"stone")
                for t in (u,v):
                    q.box(t,.5*(a+b),.021,.161,b-a,.252,"stone")
                for j in range(3):
                    y=a+(b-a)*(j+.5)/3
                    tree(x+side*rng.uniform(2.649,3.66),y+rng.uniform(-.516,.46),z,j,False,
                         rng.uniform(.946,1.147))
                    tree(x+side*rng.uniform(8.89,9.61),y+rng.uniform(-.729,.775),z,j,j!=1,
                         rng.uniform(.91,1.177))
                    for l in range(2):
                        m=y-.699+1.63*l
                        at=x+side*min(span-1.282,12.97)
                        q.cyl(at,m,.079,.071,.438,"bark",7)
                        q.oval(at,m,.793,1.092,.994,.739,"leaf2_1",9,4,rng,.32)
        for i in (20,23):
            _,x,y,s,n,rise,level,edge,toe,top=r.layout(i)
            for side in (-1,1):
                u=17.419 if i==23 else 17.115
                v=side*9.835
                h=level*(edge-u)/(edge-r.APRON)
                dx,dy=r.centre(i,u,v)
                p.cyl(dx,dy,h-.172,1.158,.291,"stone",18)
                p.cyl(dx,dy,h+.107,1.041,.041,"turf2",18)
                tree(dx,dy,h+.133,1,True,1.06 if side>0 else .981)
                c.obstacle(key,*g.world(dx,dy),1.983,1.983,g.Z+h-.168,.311,g.ANGLE)
        # The western verge in front of the Xiping court has no matching
        # pair of dormitory entrances. Leave the junction itself unobstructed.
        for j in range(14):
            y=-158.02+j*7.915
            if y>-53. or -139.<y<-133. or -86.4<y<-77.62:continue
            tree(r.VERGE_W-3.321+.563*cos(j),y,-.073,j,False,.926+.109*sin(j))
        for k in range(8):
            y=48.611+18.93*k
            if y>164.:break
            import rear_lane
            tree(-139.71,y,-.08,k,False,rng.uniform(.893,1.05))
            u,v=rear_lane.TREES[k]
            tree(u,v,-.08,k,False,rng.uniform(.893,1.05),winter=True)
        # Append after all the existing courts to preserve their seeds.
        from dining_garden import crossing
        crossing(c,kit,tree)

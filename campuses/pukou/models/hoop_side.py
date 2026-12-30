"""South retaining wall, approach and stairs for the west court."""
import numpy as np
import shapely as sh

from ribbons import ground,triangulate
from palm_walk import record
import banks as b
import hoop_steps as q


def edge(x):
    line=sh.LineString(b.LINE).offset_curve(.5*b.WIDTH)
    a,v=np.array(line.coords).T
    return np.interp(x,a,v)


def pave(c,s):
    # Triangulate the grass fill on each side independently of the
    # straight threshold. Meet all the break lines of the draped road.
    side=sh.LineString(b.LINE).offset_curve(.5*b.WIDTH)
    rim=sh.Polygon([*side.coords,(-380.,138.),(-487.31,138.)])
    def patch(name,left,right,end,mat):
        shape=sh.box(left,122.,right,end).intersection(rim)
        xy,faces=triangulate(s,shape.segmentize(.474))
        x,y=xy.T
        foot=edge(x)
        h=ground(s,xy)
        z0=ground(s,np.c_[x,foot])
        soil=name!="landing"
        f=np.clip((y-foot)/(q.BEGIN-foot),0.,1.)
        if soil:
            # Shrubs stand immediately below the cap. Reduce the level
            # by the notch as well as the continuation at the east.
            notch=np.maximum(0.,np.minimum(1.,np.minimum((x+443.68)/.62,(-x-441.11)/.63)))
            high=q.HEAD-.007-.135*notch-.237*np.clip((x+441.1)/9.,0.,1.)
            f=np.clip((y-foot)/(q.LIP-.31-foot),0.,1.)
            levels=(1.-f)*(z0+.021)+f*high
            levels=np.maximum(h+.02,levels)
        else:
            levels=(1.-f)*(z0+.088)+f*q.HEAD
            if min(levels-h)<.028:raise ValueError(("Buried stair access",min(levels-h)))
        pos=np.c_[xy,levels]
        record(s,pos,faces)
        # Embed the apron against the flanking grass. A return fills the
        # cut between the end of the wall and the natural ground.
        pairs=faces[:,[0,1,1,2,2,0]].reshape(-1,2)
        _,idx,n=np.unique(np.sort(pairs,axis=1),axis=0,return_index=True,return_counts=True)
        a,d=pairs[idx[n==1]].T
        boundary,index=np.unique(np.stack([a,d]),return_inverse=True)
        left,right=index.reshape(2,-1)+len(pos)
        tris=np.vstack([faces,np.c_[a,left,d],np.c_[d,left,right]])
        verts=np.vstack([pos,np.c_[xy[boundary],h[boundary]-.132]])
        c.part("ball",name).add(verts.tolist(),tris.tolist(),mat)
        s.reserve.append(shape.buffer(.242))
    patch("westbank",q.LOW,q.X-.5*q.W,q.LIP-.208,"turf3")
    patch("eastbank",q.X+.5*q.W,q.HIGH,q.LIP-.208,"turf3")
    patch("landing",q.X-.5*q.W,q.X+.5*q.W,q.BEGIN,"concrete")


def wall(c,s):
    p=c.part("ball","retaining")
    j=c.part("ball","capping",1)
    wallruns=[(q.LOW,q.X-.5*q.W,4.641),(q.X+.5*q.W,-443.043,4.647),
              (-443.043,-441.817,4.354),(-441.817,-437.036,4.571),
              (-437.036,q.HIGH,4.494)]
    for a,d,z in wallruns:
        p.block(a,d,q.LIP-.242,q.LIP,b.COURT-1.16,z-.078,"socle")
        n=round((d-a)/1.174)
        for i in range(n):
            u=a+(d-a)*(i+.5)/n
            j.box(u,q.LIP-.134,z-.04,(d-a)/n-.004,.293,.086,"cap_warm")
        c.obstacle("ball",(a+d)/2,q.LIP-.124,d-a,.255,b.COURT-.075,z-b.COURT+.075)
    for side in (-1.,1.):
        x=q.X+(.5*q.W+.083)*side
        a,d=q.BEGIN-.389,q.LIP-.241
        p.box(x,(a+d)/2,3.881,.167,d-a,1.485,"socle")
        j.box(x,(a+d)/2,4.636,.186,d-a,.064,"cap_warm")
        c.obstacle("ball",x,(a+d)/2,.175,d-a,b.COURT-.36,1.207)
    # Four equal risers. Read the fourth nosing just over the runoff.
    for i in range(q.N):
        z=q.HEAD-q.RISE*i
        front=q.BEGIN+(i+1)*q.PITCH
        p.box(q.X,front-q.PITCH*.5,(z+3.086)*.5-.019,q.W,q.PITCH,z-3.086-.038,"socle")
        p.box(q.X,front-q.PITCH*.5+.004,z-.019,q.W,q.PITCH+.007,.038,"stair")
        for t in (.043,.071):j.box(q.X,front-t,z+.0011,q.W-.048,.012,.0022,"seam")
    pave(c,s)
    q.cameras(c)


def frame(c):
    """Green fixed cantilever seen from both sides of the western strip."""
    p=c.part("ball","west")
    pane=c.part("ball","west_glazing")
    post="hoop_green"
    metal="rig_green"
    # All origins refer to the shared net. The west rig has a shorter
    # projection than the southern one. Preserve the surveyed base.
    p.box(0,.489,.022,.411,.416,.065,metal)
    p.box(0.,.488,1.755,.167,.147,3.442,post)
    p.box(0.,.508,.189,.207,.194,.277,post)
    for x in (-.146,.146):
        for y in (.354,.646):p.cyl(x,y,.054,.022,.034,"rail",7)
    for u in (-.051,.051):
        p.tube((u,.435,.29),(u,-.029,1.98),.037,metal,9)
        p.tube((u,-.025,1.98),(u,-1.17,3.161),.042,post,9)
        p.tube((u,.466,1.58),(u,-1.149,3.183),.034,metal,9)
        p.tube((u,.467,3.413),(u,-.059,1.974),.033,post,9)
        p.tube((u,.465,2.706),(u,-1.146,3.196),.025,metal,9)
    p.box(0.,.222,1.991,.171,.607,.105,post)
    p.box(0.,.466,3.481,.206,.201,.205,post)
    p.box(0.,.558,3.557,1.048,.168,.13,post)
    p.box(0.,.56,3.621,1.073,.179,.029,"rig_fade")
    for side in (-1.,1.):
        p.tube((0.,.557,2.647),(.353*side,.532,3.553),.023,metal,8)
        p.tube((.484*side,.547,3.562),(.557*side,-1.171,3.716),.024,post,9)
        p.tube((.133*side,.497,3.563),(.281*side,-1.178,3.186),.021,metal,9)
        p.tube((0.,-1.16,3.215),(.62*side,-1.175,3.884),.022,post,9)
    # Projecting edge tube and mounting plate behind the board. Split
    # glass from the frame so the sandbox can sort transparent panes.
    p.box(0.,-1.163,3.171,.614,.091,.132,metal)
    p.box(0.,-1.221,3.107,.313,.032,.29,"iron")
    pane.wall(0.,-1.234,3.431,1.788,1.042,"curtain")
    for i in (-1.,1.):
        p.box(.882*i,-1.224,3.431,.036,.096,1.05,"white")
        p.box(0.,-1.224,3.431+i*.505,1.744,.096,.04,"white")
        p.box(.285*i,-1.248,3.284,.04,.015,.452,"paint")
        p.box(0.,-1.248,3.284+.207*i,.535,.015,.038,"paint")
        p.box(.826*i,-1.19,3.431,.072,.058,.96,post)
        p.box(0.,-1.206,3.431+i*.457,1.623,.046,.054,post)
    p.box(0.,-1.269,3.021,.194,.061,.188,"rim_red")
    p.box(0.,-1.372,3.022,.151,.212,.052,"rim_red")
    for s in (-1.,1.):
        p.tube((.061*s,-1.285,2.943),(.149*s,-1.472,3.047),.013,"rim_red",7)
    return p,pane

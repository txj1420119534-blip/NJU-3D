"""Paving fitted between the existing campus road surfaces. The yard does
not extend through the ramp mouth or cover the narrow islands on either side.
"""
from math import cos,sin,pi,atan2,hypot
import numpy as np
import shapely as sh
import dining as d
import refectory_east as g
from dining_apron import part,barrier,KEY,Q
from refectory_stairs import rail
from ribbons import cover


def round_rect(a,b,x,y,r):
    return sh.box(a+r,b+r,x-r,y-r).buffer(r,quad_segs=8)


def areas():
    """Meal coordinates, clipped again in the site frame."""
    street=sh.box(d.DEPTH-.041,-38.881,60.861,48.29)
    west=sh.box(.04,d.HALF-.049,54.132,48.29)
    # The older edges of dining_garden.beds and dining_apron.apron
    # already meet to the west. Close the two remaining short gaps.
    join=-5.341-d.DX
    north=sh.box(join,35.302,.14,40.994)
    sw=sh.box(join,-38.881,.14,-35.648)
    south=sh.box(.04,-38.881,55.695,-d.HALF+.049)
    yard=sh.union_all([west,north,south,sw,street])
    grass=[
        round_rect(43.588,-34.936,56.872,-29.011,1.162),
        round_rect(d.DEPTH-.18,-26.006,56.361,-18.06,.936),
        round_rect(54.328,.074,56.617,21.098,.54),
        round_rect(50.266,31.312,54.38,35.638,.491),
        round_rect(41.344,41.212,50.379,46.702,.93),
        round_rect(25.884,40.912,36.234,46.712,1.204),
        round_rect(1.168,41.233,11.352,46.721,1.275)]
    # Include the two pedestrian cuts in the bamboo strip. The boundary
    # across the carriageway remains the one in back_lane.drive().
    return yard.difference(sh.union_all([*grass,g.hole()]))


def yard(c,s,walls):
    shape=areas()
    cut=getattr(s,"rear_paving",None)
    vertex0=len(s.paths.vertices)
    face0=len(s.paths.faces)
    def adjust(xy,z):
        x,y=d.meal_local(*xy.T)
        t=np.clip((x-21.08)/12.979,0.,1.)
        want=d.Z+g.ROAD*t*t*(3.-2.*t)
        # Match the bank exactly near the lane and taper the level
        # differences over the final metre. The active ramps have a flat
        # toe and the same standing level as the continuous service deck.
        k=np.clip(np.minimum((57.081-x)/.937,(46.739-y)*.76),0.,1.)
        return z+k*(want-z)
    # Add vertices at both ends of the transition. Without those cuts
    # a DEM diagonal can cross the toe and pull a corner of it down.
    limits=(-11.,21.08,34.059,56.144,57.081,62.)
    for a,b in zip(limits,limits[1:]):
        for lo,hi in ((-42.,45.423),(45.423,49.)):
            cell=shape.intersection(sh.box(a,lo,b,hi))
            world=sh.transform(cell,lambda xy:np.column_stack(d.meal_world(*xy.T)))
            if cut is not None:world=world.difference(cut)
            if not world.is_empty:cover(s,s.paths,world,"rear_concrete",.082,adjust=adjust)
    # Preserve the cut, graded surface in both walking solvers. The
    # coarser DEM can differ by 14 cm at the southern toe. Exclude the
    # vertical skirts, which have zero projected area.
    faces=np.asarray(s.paths.faces[face0:])-vertex0
    tri=np.asarray(s.paths.vertices[vertex0:])[faces].round(7)
    keep=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]>1.e-8
    c.supply_yard=tri[keep].reshape(-1,9).tolist()
    with part(c,"service_court") as p,part(c,"grates",1) as q:
        grates(c,p,q)
        bins(c,p,q)
        northwest(c,p,q,walls)
    with part(c,"lower_bend") as p,part(c,"bend_rail",1) as q:
        ramp_well(c,p,q)
    import refectory_green as green
    green.ground(c,s)
    green.bikes(c,walls)
    green.manholes(c)


def grates(c,p,q):
    for x,y in [*g.GRATES,(44.432,-31.826),(47.129,-31.813),(49.465,-32.042)]:
        h=g.ROAD-.076
        # The two islands are lower than the paving. Sink the rings into
        # the soil. These covers are separate from the recessed slab.
        p.cyl(x,y,h-.232,.426,.278,"clad",24)
        q.cyl(x,y,h+.048,.341,.017,"smoke",24)
        q.cyl(x,y,h+.065,.321,.007,"concrete",24)
        for j in range(8):
            a=j*pi/4.
            q.cyl(x+.306*cos(a),y+.306*sin(a),h+.071,.016,.009,"rail",7)
        for k in range(-3,4):
            q.box(x+.065*k,y,h+.073,.009,.33,.006,"seam",pi/4.)
    p.box(49.311,-32.091,g.ROAD-.101,2.317,1.522,.151,"load_strip")
    for x,y in ((55.616,25.093),(54.883,-15.361)):
        p.box(x,y,g.ROAD+.001,.591,.61,.013,"iron")
        q.box(x,y,g.ROAD+.012,.535,.543,.011,"rear_shadow")
        for i in range(-5,6):
            q.box(x,y+.047*i,g.ROAD+.021,.494,.013,.01,"load_shade")
    # Contraction joints. Keep the recess away from the building apron.
    for y in (-24.6,-18.771,-11.91,-6.53,24.36,28.758):
        q.box(56.915,y,g.ROAD-.003,1.414,.017,.012,"weatherbar")


def bins(c,p,q):
    for j,col in enumerate(("tray_green","rear_teal","blue","rear_teal","blue","rear_teal")):
        x,y,z=55.277,-4.034+.808*j,g.ROAD
        p.box(x,y,z+.469,.591,.629,.833,col)
        q.box(x-.174,y,z+.953,.415,.686,.074,col)
        q.box(x+.141,y,z+.939,.281,.665,.097,"bin_lid" if j==0 else col)
        q.box(x,y,z+.89,.632,.706,.069,"iron")
        q.box(x+.064,y,z+.99,.059,.184,.071,"gunmetal")
        q.box(x+.306,y,z+.61,.027,.282,.129,"clad")
        for k in (-1,1):
            v=y+k*.277
            q.tube((x-.227,v-.041,z+.079),(x-.227,v+.041,z+.079),.079,"ink",10)
            q.box(x+.215,v,z+.047,.131,.089,.097,"gunmetal")
        barrier(c,x-.349,x+.341,y-.357,y+.357,z-.069,z+1.011)


def northwest(c,p,q,walls):
    # 2-06_d. Narrow drain precedes eleven nearly level slats. The area
    # behind the taps is guarded in dining_apron. Keep the recess closed.
    a,b=.484,7.162
    p.block(a-.207,b+.171,29.347,35.253,-.161,.063,"load_shade")
    q.block(a,b,34.727,35.108,.062,.138,"rail")
    for j in range(48):
        x=a+(j+.5)*(b-a)/48.
        q.box(x,34.904,.144,.023,.38,.041,"metal")
    for j in range(11):
        v=34.363-.444*j
        p.box((a+b)/2,v,.141,b-a,.238,.118,"stone")
        q.box((a+b)*.5,v+.102,.192,b-a,.041,.037,"metal")
    for u in (a-.107,b+.08):
        p.box(u,32.309,.129,.193,5.874,.151,"clad")
    barrier(c,a-.184,b+.15,29.36,35.29,-.122,.288)
    # Hedge and coping, in the step between the two western returns.
    from foresteps import clipped_shrub
    p.block(-7.036,.285,29.613,35.194,-.179,.162,"soil")
    for j in range(6):
        for i in range(8):
            x=-6.605+i*.907+.033*sin(j)
            y=30.061+j*.898+.05*cos(i*.4)
            idx=(i+2*j)%3
            walls.repeat(p,"gate_hedge"+str(idx),(x,y,.158,(i+3*j)*1.649),
                         clipped_shrub,0.,0.,0.,.466,.496,238+idx,1)
    rail(q,-7.008,29.603,.164,.273,29.603,.164,7,.451)
    barrier(c,-7.126,.248,29.574,35.198,-.09,.887)
    for i in range(6):
        x=-6.964+.131*i
        y=35.493+i*.947
        p.cyl(x,y,-.12,.161,.873,"stone",12)
        q.cyl(x,y,.588,.165,.104,"paint",12)
        q.oval(x,y,.738,.159,.161,.076,"granite",12,4)
        barrier(c,x-.157,x+.157,y-.153,y+.153,-.119,.859)


def run(q,left,right,lower,upper,mat):
    """Closed eight-vertex segment. Following the curve from the road,
    left is inside the turn. Keep the hollow open between the two walls."""
    for j,((a,b),(c,e)) in enumerate(zip(zip(left,right),zip(left[1:],right[1:]))):
        base=lower[j],lower[j],lower[j+1],lower[j+1]
        top=upper[j],upper[j],upper[j+1],upper[j+1]
        xy=[a,b,e,c]
        q.add([(*pt,z) for pt,z in zip(xy*2,base+top)],
              [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def ramp_well(c,p,q):
    r=g.WELL/2.
    line=np.array(g.curve(0.))
    distance=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
    drop=g.ROAD-g.DROP*np.minimum(distance/(distance[-1]-.86),1.)
    run(p,g.curve(-r),g.curve(r),drop-.316,drop,"load_shade")
    # The invisible extent is blocked, even when the surface is on the
    # same level as the walk on the first few centimetres.
    for a,b in zip(line,line[1:]):
        x,y=.5*(a+b)
        dx,dy=b-a
        c.obstacle(KEY,*d.meal_world(x,y),hypot(dx,dy)+.147,g.WELL+.374,
                   d.Z-g.DROP-.401,g.DROP+1.838,d.ANGLE+atan2(dy,dx))
    for sign in (-1,1):
        u,v=sorted((sign*r,sign*(r+.196)))
        top=drop*0.+g.ROAD+.391
        run(p,g.curve(u),g.curve(v),drop-.427,top,"load_strip")
        run(q,g.curve(u-.016),g.curve(v+.016),top,top+.064,"stone")
        pts=g.curve((u+v)*.5)
        z=g.ROAD+.454
        for j,(x,y) in enumerate(pts):
            if not j%3 or j==1 or j==len(pts)-1:
                q.cyl(x,y,z-.015,.026,.598,"chrome",9)
                q.cyl(x,y,z-.011,.061,.034,"brushed",8)
            if j==0:continue
            for h,rad in ((.181,.013),(.382,.014),(.572,.034)):
                q.tube((*pts[j-1],z+h),(x,y,z+h),rad,"brushed",8)
        x,y=pts[0]
        for offset in (1.027,2.473):
            q.cyl(x-offset,y,z,.024,.573,"chrome",8)
    x=g.ORIGIN[0]-g.RADIUS
    y=d.HALF+.021
    p.box(x,y,-.64,g.WELL+.208,.183,3.62,"ink")
    q.box(x,y+.047,1.374,g.WELL+.681,1.687,.231,"stone")
    q.box(x,y+.128,1.227,g.WELL+.482,1.392,.092,"load_strip")
    for i in range(6):
        q.box(x,y+.173,-1.904+i*.591,g.WELL+.101,.041,.037,"gunmetal")

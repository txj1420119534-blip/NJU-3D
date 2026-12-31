"""Jinling Avenue entrance. All geometry here is in dining.py coordinates."""
from contextlib import contextmanager
from math import cos,sin,pi
import dining as s
from dining import TOE,GO,RISE,RISERS,FLIGHT,PLANT,JAW,HEAD,TOP,HALF,PEDESTRIAN
from foresteps import clipped_shrub,slope

KEY="dining15"
Q=pi*.5


@contextmanager
def part(c,label,level=0):
    p=c.part(KEY,label,level)
    with p.at(*s.meal_world(0.,0.,0.),s.ANGLE):
        yield p


def barrier(c,l,r,a,b,z,h):
    if l>=r or a>=b or z>=h:raise ValueError((l,r,a,b,z,h))
    c.obstacle(KEY,*s.meal_world(.5*(l+r),.5*(a+b)),r-l,b-a,s.Z+z,h-z,s.ANGLE)


def wedge(p,x0,x1,y0,y1,b0,b1,t0,t1,colour):
    with p.at(x0,y1,0.,-Q):
        slope(p,0.,y1-y0,0.,x1-x0,b0,b1,t0,t1,colour)


def stair(c):
    with part(c,"stone_steps") as p,part(c,"step_edges",1) as q:
        for a,b in s.BANDS:
            # Each cut stone is a closed body. End the highest course
            # against the landing instead of stacking two visible faces.
            for j in range(RISERS):
                x=TOE+j*GO
                h=(j+1)*RISE
                p.block(x,x+GO,a,b,-.201,h,"stair" if j%4!=2 else "plaza2")
                q.block(x-.013,x+.021,a+.005,b-.005,h-.027,h-.004,"weatherbar")
                q.block(x+.041,x+.055,a+.003,b-.003,h-.005,h+.001,"smoke")
                for i in range(1,7):
                    y=a+(b-a)*i/7.
                    q.block(x+.006,x+GO-.006,y-.004,y+.004,h-.011,h+.0018,"smoke")
    with part(c,"porch") as p,part(c,"step_edges",1) as q:
        p.block(HEAD+GO,.075,-JAW,JAW,-.32,TOP,"plaza")
        for side in (-1,1):
            a,b=sorted((JAW*side,s.END*side))
            p.block(s.LOBBY+.016,.074,a,b,-.36,TOP,"granite")
        for k in range(-10,11):
            q.box((HEAD+GO)/2,k*1.186,TOP-.004,-HEAD-GO-.02,.011,.011,"smoke")
        for k in range(1,4):
            q.box(HEAD+GO+1.27*k,0.,TOP-.004,.012,JAW*2-.011,.013,"smoke")


def planters(c,walls):
    # The inner pair ends between the three openings. All four have a
    # low tubular return rail outside the shrubs. No rail in the aisle.
    with part(c,"planter") as p,part(c,"tubes",1) as q:
        for j,y in enumerate((-JAW-PLANT*.5,-FLIGHT-PLANT*.5,FLIGHT+PLANT*.5,JAW+PLANT*.5)):
            outer=j in (0,3)
            x0,x1=TOE-.174,HEAD+GO
            edge=y-PLANT*.5
            end=y+PLANT*.5
            # The two flights finish on a slightly longer flat top stone.
            lip=.412 if outer else .372
            limit=TOP+.233
            wedge(p,x0,x1,edge,end,-.294,-.294,lip,limit,"brown_granite")
            for u in (edge+.046,end-.046):
                wedge(p,x0-.009,x1+.008,u-.055,u+.055,lip-.028,limit-.028,
                      lip+.052,limit+.052,"sandstone")
                q.tube((x0+.04,u,lip+.462),(x1-.05,u,limit+.462),.023,"chrome",8)
                for t in (.018,.519,.972):
                    x=x0+(x1-x0)*t
                    q.cyl(x,u,lip+t*(limit-lip),.022,.463,"chrome",8)
            wedge(p,x0+.071,x1-.075,edge+.093,end-.093,lip-.086,limit-.086,
                  lip+.017,limit+.017,"soil")
            for k in range(8):
                f=(k+.5)/8
                pos=(x0+f*(x1-x0),y,lip+f*(limit-lip)-.094,f*pi)
                walls.repeat(p,"hedge"+str(k%2),pos,clipped_shrub,0.,0.,0.,.355,.529,795+k%2,1)
            for h in (.16,.46):
                q.tube((x0+.04,edge+.051,lip+h),(x0+.04,end-.051,lip+h),.021,"chrome",8)
            barrier(c,x0,x1,edge,end,-.271,limit+.51)
            if outer:
                a,b=sorted(((JAW+.003)*(-1 if y<0 else 1),(JAW+PLANT)*(-1 if y<0 else 1)))
                p.block(x1,s.LOBBY+.016,a,b,-.297,TOP+.225,"sandstone")
                barrier(c,x1,s.LOBBY+.016,a,b,-.297,TOP+.225)


def manholes(q):
    for i,(x,y) in enumerate(s.COVERS):
        if i<2:
            q.cyl(x,y,-.055,.427,.061,"marble_cap" if i==1 else "smoke",28)
            q.cyl(x,y,.006,.361,.009,"rail",28)
            q.cyl(x,y,.015,.302,.005,"chrome_edge",28)
            for theta in range(6):
                a=theta*pi/3
                q.cyl(x+.331*cos(a),y+.331*sin(a),.014,.014,.004,"dark",6)
            for k in range(-4,5):
                q.box(x+.057*k,y,.021,.019,2*(.275**2-(.057*k)**2)**.5,.003,"rail")
            continue
        count=(4,4,3,2,2)[i-2]
        with q.at(x,y,0.,-Q if i==4 else 0.):
            q.block(-.694,.694,-.242*count,.242*count,-.093,.008,"iron")
            for k in range(count):
                b=.484*(k+.5-.5*count)
                q.box(0.,b,.011,1.284,.403,.008,"smoke")
                for dx in (-.583,.583):
                    q.cyl(dx,b,.015,.021,.006,"tar",8)


def light(p):
    from jinling_green import STEM,HEAD,ARM
    p.cyl(0.,0.,-.07,.193,.183,"concrete",14)
    p.cyl(0.,0.,.113,.149,.038,"chrome_edge",14)
    p.frustum(0.,0.,.15,.091,.069,.625,"blue",14)
    p.frustum(0.,0.,.775,.07,.046,STEM-.713,"brushed",12)
    for k in range(6):
        ang=k*pi/3.
        p.cyl(.115*cos(ang),.115*sin(ang),.148,.015,.032,"brushed",6)
    for j in (-1,1):
        last=(0.,0.,STEM)
        for k in range(1,9):
            a=k*pi/16
            b=(j*ARM*.855*(1.-cos(a)),0.,STEM+(HEAD-STEM)*sin(a))
            p.tube(last,b,.034,"metal",8)
            last=b
        p.box(j*ARM,0.,HEAD,.475,.223,.104,"metal")
        p.box(j*ARM,0.,HEAD-.061,.413,.176,.022,"chalk")
        p.box(j*ARM,0.,HEAD+.057,.344,.208,.014,"dove")


def basin(p):
    # Exterior sink with open trough, folded rim, three taps and a trap.
    p.box(0.,0.,.599,.572,2.026,.039,"rail")
    for i in (-1,1):
        p.box(.286*i,0.,.714,.042,2.027,.241,"brushed")
        p.box(.285*i,0.,.842,.077,2.034,.024,"metal")
        p.box(0.,1.001*i,.707,.581,.032,.255,"chrome_edge")
        p.box(0.,1.002*i,.844,.591,.063,.025,"metal")
        for x in (-.243,.246):
            p.box(x,.959*i,.309,.051,.053,.629,"chrome_edge")
            p.box(x,.959*i,.023,.095,.086,.034,"rail")
        p.box(.005,.964*i,.407,.509,.034,.048,"chrome")
    for x in (-.243,.246):
        p.box(x,.002,.332,.042,1.878,.043,"chrome")
    p.box(.241,0.,.819,.157,1.992,.073,"metal")
    p.box(.106,0.,.278,.04,1.953,.042,"chrome_edge")
    for i in (-1,0,1):
        y=.678*i
        p.cyl(.238,y,.849,.044,.045,"chrome_edge",9)
        p.cyl(.238,y,.89,.022,.153,"brushed",9)
        p.tube((.236,y,1.023),(.024,y,1.019),.017,"chrome",8)
        p.cyl(.024,y,.944,.021,.093,"brushed",8)
        p.box(.234,y,1.058,.023,.122,.021,"chrome_edge")
        p.cyl(.028,y,.617,.046,.006,"smoke",12)
        p.cyl(.028,y,.623,.029,.005,"iron",10)
        p.cyl(.028,y,.311,.024,.292,"chrome",8)
        p.tube((.028,y,.313),(.158,y,.313),.024,"metal",8)
    p.tube((.161,-1.027,.321),(.161,1.027,.321),.033,"metal",10)


def washing(c,walls):
    # 2-03_f ground and 2-06_d from above. The south wall has a darker
    # recess; its depth and function have not been resolved. The strip
    # behind the taps is not modelled as a public basement stair.
    with part(c,"wash_row") as p,part(c,"wash_detail",1) as q:
        for k in (-1,1):
            x=-8.452 if k<0 else -8.431
            for i in range(3):
                y=k*(14.581+i*2.048)
                walls.repeat(p,"basin",(x,y,0.,0.),basin,detail=0)
                q.box(x-.312,y,.726,.031,.319,.176,"blue" if i==1 else "sky_glass")
                for j in (-1,0,1):
                    q.box(x-.333,y+j*.074,.728,.01,.058,.067,"chalk")
            barrier(c,x-.329,x+.326,*sorted((k*13.545,k*19.715)),0.,1.068)
            q.tube((x+.162,k*13.662,.316),(x+.162,k*13.662,.019),.034,"metal",9)
            q.tube((x+.162,k*19.6,.315),(x+.162,k*19.6,.021),.034,"metal",9)
            # A narrow catch drain below each bank and a guarded apron
            # behind it. Dark granite at the base of the side elevations.
            q.box(x-.526,k*16.658,.0028,.193,6.181,.012,"granite_wet")
            for i in range(52):
                q.box(x-.526,k*(13.628+i*.118),.01,.183,.028,.009,"metal")
            y1,y2=sorted((k*13.488,k*28.422))
            p.block(-7.914,-.174,y1,y2,-.053,.018,"granite_wet")
            for j in range(8):
                q.box(-7.876+.981*j,(y1+y2)/2,.019,.019,y2-y1,.013,"rail")
            p.box(-.069,k*24.418,.36,.229,7.494,.709,"foundation")
            p.box(-.122,k*24.418,.674,.255,7.573,.114,"sandstone")
            if k==1:
                for j in range(10):
                    u=13.907+.612*j
                    q.box(-5.051,u,.343,.478,.49,.64,("teal","ginger","blue")[j%3])
                    q.box(-5.062,u,.681,.522,.529,.083,"rail")
                    q.box(-5.148,u,.727,.157,.27,.034,"smoke")
                barrier(c,-5.353,-4.705,13.591,19.768,.012,.742)
            else:
                p.box(-.301,-24.632,.317,.323,4.828,.568,"dining_reveal")
                for i in range(6):
                    q.box(-.46,-22.812-.737*i,.381,.034,.712,.378,"dining_ceramic")
            for i in range(9):
                y=k*(19.787+i*1.067)
                p.cyl(-8.294,y,.0,.031,1.074,"chrome_edge",8)
                q.cyl(-8.294,y,.004,.066,.053,"metal",10)
            for h,r in ((.31,.016),(.675,.017),(1.055,.032)):
                p.tube((-8.294,19.787*k,h),(-8.294,28.323*k,h),r,"brushed",8)
            barrier(c,-8.333,-8.265,*sorted((k*19.739,k*28.379)),0.,1.095)


def apron(c,walls):
    from life import bicycle
    with part(c,"forecourt") as p,part(c,"drains",1) as q:
        # Main slab joins the avenue at the low western kerb. The
        # three flights and two side aisles remain distinct surfaces.
        p.block(PEDESTRIAN,TOE,-35.648,35.302,-.204,0.,"concrete")
        for sign in (-1,1):
            l,r=sorted([sign*(JAW+PLANT),sign*(35.648 if sign<0 else 35.302)])
            p.block(TOE,.04,l,r,-.209,0.,"concrete")
            a,b=sorted((sign*HALF,sign*33.862))
            p.block(.04,s.DEPTH+2.31,a,b,-.251,0.,"light_walk")
        p.block(s.DEPTH,58.79,-HALF,HALF,-.313,0.,"concrete")
        manholes(q)
        for k in range(1,6):
            x=TOE-.47-k*3.865
            q.box(x,0.,-.003,.019,70.482,.011,"weatherbar")
        for k in range(-8,9):
            y=k*3.921+.817
            q.box((PEDESTRIAN+TOE)/2,y,-.004,TOE-PEDESTRIAN-.037,.022,.014,"weatherbar")
        from jinling_green import LAMPS,HEAD as LIGHT_HEAD
        for u,v in LAMPS:
            x,y=u-s.DX,v-s.DY
            walls.repeat(p,"fork_lamp",(x,y,0.,0.),light)
            barrier(c,x-.174,x+.174,y-.174,y+.174,-.023,LIGHT_HEAD+.065)
        # 2-06_d. Thin transverse stripes across the avenue extend from
        # the western parking strip to the edge of the smoother apron.
        for k in range(3):
            q.box(PEDESTRIAN-7.426,9.539+.775*k,.007,14.722,.236,.009,"paint")
        for i in (-1,1):
            for j in range(4):
                x,y=TOE-1.967-j*.952,30.641*i
                q.cyl(x,y,-.05,.141,.805,"stone",12)
                q.cyl(x,y,.526,.146,.078,"paint",12)
                q.oval(x,y,.748,.142,.142,.069,"granite",12,3)
                barrier(c,x-.141,x+.141,y-.14,y+.14,0.,.82)
        for sign,x,y,count in ((1,-9.752,23.104,8),(1,-18.73,32.1,7),(-1,-18.28,-31.77,8)):
            for k in range(count):
                col=("chrome","blue","black")[k%3]
                walls.repeat(p,"cycle_"+col,(x+.09*sin(k),y+.788*(k-(count-1)*.5),.012,
                             Q*sign+.11*cos(k)),bicycle,col)
            barrier(c,x-1.01,x+1.01,y-count*.394,y+count*.394,0.,1.162)
    stair(c)
    planters(c,walls)
    washing(c,walls)

"""Foothill lecture room. A12 and A16L show different parts of the same end.

A29 gives a rounded inner projection between two longer cheeks. The narrow
planting strip and the return of the coping are inferred. All coordinates
below are in wing metres. The outer glass is separate from the inner lining.
"""
from math import cos,sin,pi
from geometry import lerp

# Move only the last 2.25 m of the old *inner* shell, matching the straight
# zone behind the stepped seating in A29. Nothing on the fan is changed.
def inset(y):
    return max(y,-99.142+.284*(y+99.142))


def return_end(m,start=0):
    for j in range(start+1,len(m.xyz),3):
        if m.xyz[j]<-99.142:m.xyz[j]=inset(m.xyz[j])


# Bottom and top stations. The outer end of the west cheek remains the
# control used for A12, independent of the fit of the smaller east coping.
WEST=[((-68.036,-97.34),(-67.09,-97.21,6.71)),
      ((-66.04,-99.66),(-66.52,-99.04,6.704)),
      ((-64.156,-101.262),(-63.573,-100.611,6.838)),
      ((-63.52,-101.348),(-62.848,-100.343,6.922)),
      ((-63.12,-100.312),(-62.667,-99.823,6.381))]
EAST=[((-57.032,-100.197),(-57.132,-100.035,6.119)),
      ((-56.731,-101.118),(-57.054,-100.082,6.938)),
      ((-55.827,-101.091),(-56.437,-100.149,6.915)),
      ((-54.251,-99.631),(-53.61,-98.92,6.382)),
      ((-52.089,-97.251),(-52.097,-97.293,6.159))]
COURSES=13


def end_panels(m):
    for leaf in (WEST,EAST):
        for (a,A),(b,B) in zip(leaf,leaf[1:]):
            def at(c,C,j):
                t=j/COURSES
                return (*lerp(c,C[:2],t),.026+(C[2]-.026)*t)
            for j in range(COURSES):
                p,q=at(a,A,j),at(b,B,j)
                u,v=at(a,A,j+1),at(b,B,j+1)
                m.poly('scarlet' if j%5 else 'vermilion',[p,q,v,u])
                m.beam('rouge',u,v,.044,.039)
            m.beam('rouge',A,B,.128,.122)
            m.beam('vermilion',(*a,.024),A,.056,.061)
    # The recessed dark band leans toward the coping. Three of the glazing
    # bars show above the smaller, convex red end when seen from the pool.
    def sill(j,z):
        t=j/5
        return (-63.433+6.59*t+.22*(z-3.13),-100.052-.238*sin(t*pi)+.05*(z-3.13),z)
    for j in range(5):
        a,b=sill(j,3.162),sill(j+1,3.162)
        c,d=sill(j,5.909),sill(j+1,5.909)
        m.poly('vision',[a,b,d,c])
        m.poly('vermilion',[sill(j,.031),sill(j+1,.031),b,a])
        m.beam('steel',a,c,.071,.102)
        for z in (3.16,4.093,4.995,5.886):
            m.beam('iron',sill(j,z),sill(j+1,z),.073,.095)
        # The shallow apron behind the slot hides the ends of the ribs.
        m.poly('gunmetal',[c,d,(d[0],d[1]+.073,6.844),(c[0],c[1]+.073,6.844)])
    m.beam('iron',sill(5,3.162),sill(5,5.9),.069,.089)

    def cone(a,t,r=0.):
        # Narrow at the top. Raised lap seams also continue around the curve.
        return (-60.124+(2.603-.298*t+r)*cos(a),
                -100.338+(1.719-.265*t+r)*sin(a),.032+t*4.028)
    n=30
    for j in range(7):
        s,t=j/7,(j+1)/7
        for k in range(n):
            a,b=-pi+pi*k/n,-pi+pi*(k+1)/n
            m.poly('scarlet' if j!=4 else 'vermilion',
                   [cone(a,s),cone(b,s),cone(b,t),cone(a,t)])
            m.beam('rouge',cone(a,t,.02),cone(b,t,.02),.051,.033)
            if k%6==0:m.beam('rouge',cone(a,s),cone(a,t),.013,.016)
            if j==6:
                m.beam('scarlet',cone(a,t,.047),cone(b,t,.047),.111,.083)
                m.poly('gunmetal',[cone(a,t),cone(b,t),(-60.124,-100.338,4.06)])


# Low corner of the return facing the pool. Its soffit rises to the west.
TIP=(-49.274,-107.137,7.94)


def pool_screen(s):
    from road_frame import RETURN
    from southwest import SCREEN,WALL,NORTH,END,FASCIA
    m=s.east('oval_veil','南雍楼 | 石岸上方斜向回屏')
    d=s.east('oval_braces','南雍楼 | 悬挑杆件和灰砖腰线',level=1)
    top=SCREEN[4]
    outer=(*RETURN,SCREEN[-1]-.203)
    corner=(WALL,-111.928,9.082)
    for side,(p,q,n) in enumerate(((TIP,outer,14),(corner,TIP,4))):
        def at(i):return lerp(p,q,i/n)
        def face(a,z):return (*a[:2],z)
        for i in range(n):
            a,b=at(i),at(i+1)
            for u,v,z,w in ((a[2]+.086,b[2]+.086,SCREEN[6],SCREEN[6]),
                            (SCREEN[6],SCREEN[6],top-.092,top-.092)):
                m.poly('silver_frit',[face(a,u),face(b,v),face(b,w),face(a,z)])
                for j in (1,2):
                    d.beam('steel',face(a,u+(z-u)*j/3),face(b,v+(w-v)*j/3),.046,.046)
            for u,v in ((a[2]+.071,b[2]+.071),(SCREEN[6],SCREEN[6]),(top-.083,top-.083)):
                m.beam('gunmetal',face(a,u),face(b,v),.181,.146)
                d.beam('alum',face(a,u+.067),face(b,v+.067),.213,.024)
            m.box('steel',a[0],a[1]-.058,(a[2]+top)/2,.056,.069,top-a[2])
            if side==0:
                # Sloping soffit to the high glazing and diagonal hangers.
                A=(a[0],-111.876,9.085)
                B=(b[0],-111.876,9.085)
                m.poly('inside',[a,b,B,A])
                for z in (9.37,13.63,18.21,22.366):
                    d.beam('iron',face(a,z),(a[0],-111.89,z),.159,.144)
                if i%2==0:
                    d.beam('steel',face(a,9.455),(a[0],-111.901,11.047),.119,.112)
    # Return of the masonry band below the high glazing.
    m.slab('slate',END-.166,NORTH+.094,WALL,NORTH+.354,4.765,FASCIA)
    m.slab('stone',END-.207,NORTH+.351,WALL,NORTH+.388,4.611,4.786)
    m.slab('limestone',END-.198,NORTH+.351,WALL,NORTH+.402,FASCIA-.09,FASCIA+.009)
    m.slab('step',END+.08,NORTH+.166,WALL,NORTH+.26,-.035,.798)
    m.slab('vermilion',END+.08,NORTH+.193,WALL,NORTH+.245,.794,.827)
    for j in range(22):
        for i in range(37):
            x=END+.473+.468*i+.23*(j%2)
            if x>WALL-.233:continue
            tint=('base','bluebrick','base','slate','lightbrick','bluebrick','sand','bluebrick','slate')
            h=(j*13+i*7+j*i)%23
            d.box(tint[h] if h<9 else 'bluebrick',x,NORTH+.214,.912+.167*j,.46,.032,.159)
    s.avoid(m,[RETURN,TIP[:2],corner[:2]],overhead=True)

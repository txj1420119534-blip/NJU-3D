"""Swept tile surfaces and timber frames for Purple Garden #56.

The eaves and ridge follow the aerial controls. Under-eave structure,
column centres, screen patterns and roof subdivisions are inferred.
"""
from math import pi,sin,cos
import numpy as np
from geometry import GRID,rotate
from violet_frame import HALL,TOWER,Z,RIDGE,STEPS,pos

ROWS=(0.,.031,.094,.187,.329,.512,.738,.876,.965,1.)


def piece(s,key,title,x,y,a):
    return s.part('10_places','violet_'+key,'紫园 | '+title,base=pos(x,y,0.),
                  theta=GRID+a,tags=(56,))


def surface(p,rows,mat,flip=False):
    w=len(rows[0])
    i0=p.verts(v for points in rows for v in points)
    faces=[]
    for j in range(len(rows)-1):
        for k in range(w-1):
            i=j*w+k
            face=(i,i+1,i+1+w,i+w)
            faces.append(face[::-1] if flip else face)
    p.index(i0,faces,mat)


def slope(p,at,count,reverse=False,trim=.55):
    """A single continuous underlay, rounded tiles above, and shaped
    fascia boards along the lower edge. Shared vertices along each roll."""
    ts=ROWS
    pattern=((0.,0.),(.154,.0),(.294,.038),(.493,.054),(.716,.037),(.82,.0))
    rows=[[(j+u,dh) for j in range(count) for u,dh in pattern]+[(count,0.)],
          [(j,-.147) for j in range(count+1)]]
    for k,row in enumerate(rows):
        surface(p,[[at(-1.+2.*u/count,t,h*(1.-t*trim)) for u,h in row] for t in ts],
                'tile' if not k else 'walnut',reverse!=bool(k))
    for i in range(count):
        u,v=[-1.+2.*j/count for j in (i,i+1)]
        r=(u+v)*.5
        p.beam('coalbrick',at(u,.0,-.068),at(v,.0,-.068),.061,.148)
        p.beam('walnut',at(u,.019,-.176),at(v,.019,-.176),.145,.102)
        p.tube('slate',at(r,.022,.018),at(r,-.005,.002),.059,.073,7)
        if i%2==0:p.tube('cedar',at(r,.0,-.161),at(r,.36,-.141),.071,.078,7)
    for sign in (-1,1):
        for i,(a,b) in enumerate(zip(ts,ts[1:])):
            p.tube('coalbrick',at(sign,a,.037),at(sign,b,.037),.139,.135,9)
            p.beam('walnut',at(sign,a,-.104),at(sign,b,-.104),.171,.176)


def long_roof(p,L,D,rise,h,tip,overhang):
    # Piecewise tile rows share the same eave, with a greater upward curl
    # along the last two tile radii. Ends are closed with a staggered barge.
    n=round((L+overhang*2)/.233)
    for sign in (-1,1):
        def at(r,t,c=0.):
            x=(L*.5+overhang*(1.-t)**1.32)*r
            y=D*.5*(1.-t)*sign
            z=h+rise*(.246*t+.754*t*t)+tip*(.178*r*r+.822*r**6)*(1.-t)**3
            return x,y,z+c
        slope(p,at,n,sign==1,.15)
        for k in (-1,1):
            x=k*(L*.5-.124)
            # At a fixed x, the gable has less lift than the outer roll.
            # Match the same finite stations as the roof skin.
            def line(t):
                return at(x/at(1.,t)[0],t)
            for a,b in zip(ROWS,ROWS[1:]):
                u,v=line(a),line(b)
                panel=[(x,u[1],h-.326),(x,v[1],h-.326),
                       (x,v[1],v[2]-.103),(x,u[1],u[2]-.103)]
                p.poly('base',panel[::-1] if k==sign else panel)
                p.beam('coalbrick',(x+k*.075,u[1],u[2]-.253),
                       (x+k*.075,v[1],v[2]-.253),.148,.179)
            # Fill the projecting gable with graduated horizontal battens.
            for j in range(5):
                t=.12+j*.146
                p.box('slate',x+k*.048,at(1.,t)[1]*.5,h-.271+(t*.548)**2*rise,
                      .113,abs(at(1.,t)[1]),.071)
        for i in range(13):
            x=L*(i-6)/12
            p.beam('cedar',(x,sign*D*.33,h-.443),(x,sign*D*.08,h+rise*.514),.161,.182)
    p.box('slate',0.,0.,h+rise-.136,L+.063,.176,.279)
    p.tube('coalbrick',(-L/2,0.,h+rise),(L/2,0.,h+rise),.114,n=12)
    for k in (-1,1):
        x=k*L/2
        p.tube('roof',(x-.42*k,0.,h+rise+.02),(x+.238*k,0.,h+rise+.163),.124,.086,9)
        p.tube('coalbrick',(x+.215*k,0.,h+rise+.146),(x+.282*k,0.,h+rise+.336),.092,.047,8)


def lattice(p,a,b,z,h,count,*,pane=False):
    """Small frames, scalloped centre screens and a real row of apertures."""
    a,b=np.array(a),np.array(b)
    def at(t,v):return (*(a*(1.-t)+b*t),v)
    for y in (z,z+.109,h-.08,h):
        p.beam('walnut',at(0.,y),at(1.,y),.081,.085)
    if pane:p.wall('clear',a,b,z+.04,h-.041,.018)
    for j in range(count+1):
        p.beam('walnut',at(j/count,z),at(j/count,h),.067,.064)
        if j==count:break
        k=(h-z)*.5
        p.beam('walnut',at(j/count,z+k),at((j+.5)/count,z+.129),.043,.046)
        p.beam('walnut',at(j/count,z+k),at((j+.5)/count,h-.129),.043,.046)
        p.beam('walnut',at((j+1)/count,z+k),at((j+.5)/count,z+.129),.043,.046)
        p.beam('walnut',at((j+1)/count,z+k),at((j+.5)/count,h-.129),.043,.046)


def pillar(p,x,y,z,h,width=.16):
    p.cylinder('grey_tile',x,y,z-.127,z+.244,width*1.691,10)
    p.cylinder('base',x,y,z+.222,z+.413,width*1.54,12)
    p.cylinder('slate',x,y,z+.408,z+.492,width*1.23,12)
    p.cylinder('walnut',x,y,z+.47,h-.18,width,14)
    for i in range(3):
        p.box('walnut' if i!=1 else 'cedar',x,y,h-.362+i*.152,width*(2.261+1.231*i),
              width*(2.78+1.119*i),.161)
    for k in (-1,1):
        p.beam('walnut',(x,y,h-.881),(x+.872*k,y,h-.157),.114,.141)
        p.beam('walnut',(x,y,h-.761),(x,y+.699*k,h-.152),.126,.137)


def chamber(s):
    x,y,a,L,D,f,h,tip=HALL
    p=piece(s,'hall','厅堂、六扇格窗和木地板',x,y,a)
    roof=piece(s,'tiles','厅堂瓦垄、戗角和脊饰',x,y,a)
    long_roof(roof,L,D,f-h,h,tip,.978)
    w=4.923
    d=3.978
    top=.271
    p.box('base',.0,.0,top*.5-.074,2*w+2.341,2*d+2.441,top+.036)
    p.box('oak',0.,0.,top-.046,2*w+2.214,2*d+2.323,.092)
    for i in range(-19,20):
        p.box('walnut',0.,i*.25,top+.001,2*w+2.17,.009,.004)
    for k in (-1,1):
        p.box('stone',0.,k*(d+1.544),.073,4.426,.711,.112)
        # Sloped side entrance and the four uninterrupted column bays.
        p.inclined('stone',[(k*(w+1.012),-1.056),(k*(w+5.998),-1.056),
                             (k*(w+5.998),1.056),(k*(w+1.012),1.056)],
                   [top, Z+.003,Z+.003,top],.331)
        for u in [-w,-1.893,1.893,w]:pillar(p,u,k*d,top,h-.214,.194)
        for v in [-1.91,1.91]:pillar(p,k*w,v,top,h-.214,.191)
        for u,v in [(w,d),(1.893,d)]:
            p.beam('walnut',(u*k,-v,h-.308),(u*k,v,h-.308),.296,.416)
        p.beam('walnut',(-w-.671,k*d,h-.254),(w+.671,k*d,h-.254),.254,.391)
        lattice(p,(-w,d*k),(w,d*k),3.89,h-.582,33)
        lattice(p,(w*k,-d),(w*k,d),3.913,h-.585,27)
        p.box('teak',k*3.361,2.217,top+.509,1.021,2.846,.099)
        for j in (-1,1):
            p.box('walnut',k*3.361,2.217+j*1.072,top+.246,.688,.081,.463)
            p.wall('walnut',(w*k,d*j),(w*k,1.91*j),top,.977,.137)
            lattice(p,(w*k,d*j),(w*k,1.91*j),.94,3.832,7,pane=True)
            p.wall('walnut',(1.893*k,d*j),(w*k,d*j),top,1.146,.147)
            lattice(p,(1.893*k,d*j),(w*k,d*j),1.146,3.821,12,pane=True)
    for i in range(-9,10):
        p.box('cedar',0.,i*.444,h-.186,10.662,.432,.152)
    for i in (-1,0,1):
        p.tube('brass',(i*3.261,0.,h-.78),(i*3.261,0.,h-.136),.033,n=6)
        p.cylinder('walnut',i*3.261,0.,h-1.318,h-.769,.247,8)
        p.cylinder('opal',i*3.261,0.,h-1.221,h-.872,.265,8)


def pavilion(s):
    x,y,z=TOWER
    p=piece(s,'pavilion','假山上的四柱亭和登亭石阶',x,y,0.)
    core=1.214
    r=2.24
    h=5.74
    half=2.149
    p.box('base',0.,0.,z/2-.22,half*2-.28,half*2-.271,z+.159)
    p.box('slate',0.,0.,z-.196,half*2+.134,half*2+.131,.263)
    p.box('stone',0.,0.,z-.034,half*2,half*2,.068)
    start=-half-5.31
    p.stair('base',start,0.,Z,5.31,1.734,z-Z,STEPS,0.,'step')
    for k in (-1,1):
        p.beam('slate',(start,k*.961,Z+.112),(-half,k*.961,z+.057),.217,.203)
        p.rail((start,k*.968,Z+.106),(-half,k*.968,z+.062),1.02,1.468,'walnut')
        for j in (-1,1):pillar(p,core*k,core*j,z,h-.135,.152)
    for i in range(4):
        def pt(a,b,c):
            return (*rotate(a,b,i*pi/2),c)
        if i!=3:
            p.beam('walnut',pt(-core,-core,z+.464),pt(core,-core,z+.464),.398,.121)
            p.beam('walnut',pt(-core,-core,z+.965),pt(core,-core,z+.965),.171,.142)
            for a in range(-4,5):
                p.beam('walnut',pt(a*.226,-core,z+.014),pt(a*.226,-core,z+.91),.072,.073)
        p.beam('walnut',pt(-core-.297,-core,h-.247),pt(core+.297,-core,h-.247),.266,.267)
        lattice(p,pt(-core,-core,0.)[:2],pt(core,-core,0.)[:2],h-.841,h-.319,8)
        def surface_pt(u,t,w=0.):
            seal=.95*t
            edge=r*(1.-seal)
            lift=.941*(.29*u*u+.71*u**6)*(1.-seal)**3
            top=h+lift+2.735*(.842*max(0.,t)**2.41+.158*t)+w
            return pt(u*edge,-edge,top)
        slope(p,surface_pt,19,trim=.94)
        for u in (-1,1):
            p.tube('coalbrick',surface_pt(u,.065,.041),pt(u*2.437,-2.437,h+1.189),.099,.028,9)
    p.cylinder('roof',0.,0.,h+2.373,h+2.941,.243,8)
    p.cylinder('brass',0.,0.,h+2.892,h+3.15,.211,12)
    p.cylinder('paper',0.,0.,h+3.118,RIDGE,.072,8)
    for j in range(-4,5):
        p.box('cedar',0.,j*.307,h-.163,2.812,.297,.1)


def wings(s):
    # Two returns seen through separate gaps between roof and trees.
    for i,(x,y,a,L,D,f,h,tip) in enumerate([
        (-25.16,55.31,-1.327,6.318,5.568,7.36,4.73,.764),
        (-57.841,26.501,.163,4.211,5.871,6.24,3.97,.832)]):
        p=piece(s,'return_'+str(i+1),'半廊与小轩',x,y,a)
        long_roof(p,L,D,f-h,h,tip,.416)
        w=L*.417;d=D*.351
        p.box('grey_tile',0.,0.,-.038,L+.362,D+.202,.17)
        for k in (-1,1):
            for j in (-1,1):
                pillar(p,w*k,d*j,.047,h-.176,.144)
            p.beam('walnut',(w*k,-d-.456,h-.23),(w*k,d+.456,h-.23),.212,.25)
            p.beam('walnut',(-w-.384,d*k,h-.28),(w+.384,d*k,h-.28),.21,.314)
            lattice(p,(-w,d*k),(w,d*k),h-1.217,h-.334,11)
            if i==0:p.beam('oak',(-w,k*d,.511),(w,k*d,.511),.418,.126)
        p.box('walnut',0.,0.,h-.213,L+.04,D-.929,.095)
        p.box('opal',0.,0.,h-.308,.628,.628,.116)

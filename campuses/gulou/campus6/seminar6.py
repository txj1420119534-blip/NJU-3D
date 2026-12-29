"""Furniture for the West Building study. M108 and M308 document the board
walls but not the seating counts, placement within the building, or finishes
of the opposite walls. All slide graphics and chalk lines are new geometry.
Front of each teaching wall faces -Y, finished floor Z=0.
"""
from math import pi,tau,sin,cos,hypot,sqrt
from random import Random
from kit import COLOURS,Batch,Edge,letters
import joinery6 as j

COLOURS.update(board_old='28503c',board_left='225e4e',green_tall='296452',
    maple_veneer='dcb782',beige_top='ddc797',seat_wall='c7a273',paperboard='ebdfc8',
    chalk_flash='e8e7cd',chalk_line='bfd4c9',chalk_shadow='628c78',
    indigo_mark='565a94',plum_mark='49224c',rack='5c5d63',chalk_eraser='bcd9b3',
    display_face='ebe9f1',slide_ink='313751',slide_blue='4061a3',slide_teal='167175',
    slide_gold='ae4e40',ledge='a49b86',display_side='16191f',plug='2a2a2d',
    rail_white='d0c8b3',glow_rose='e77c72',lead='b2ae9f',script_cream='e7dcc3',
    seat_hinge='525054',seat_cushion='6d3540',lectern_silver='d7d7d2',screen_glass='191e28',
    old_leaf='7a884a',grain='c6a570',blond_pin='cba268',drop_lamp='f6eee8',
    shadow_west='79684f',dust_mop='476673')


def polyline(g,k,points,y,r=.008,n=6):
    for (x,z),(xx,zz) in zip(points,points[1:]):
        if hypot(xx-x,zz-z)>.0001:g.rod(k,(x,y,z),(xx,y,zz),r,1.,n)


def slide(g,x,y,z,width,height):
    # Left panel is a true projection of a ruled saddle. Right panel shows
    # a family of its planar cuts. Mark each family with a different colour.
    def plot(u,v):
        return (x+width*(-.216+.148*(u-v)),z+height*(-.029-.159*u*v+.092*(v+u)))
    for i in range(-6,7):
        t=i/6.
        for j0,k in enumerate(('slide_blue','slide_gold')):
            line=[plot(t,u) if j0==0 else plot(u,t) for u in (-.936,.936)]
            polyline(g,k,line,y-.0015*j0,.0055 if i else .0085)
    for i in (-1,0,1):
        line=[(x+width*(.272+t*.183),z+height*(-.149+.383*t*t+.063*i))
              for t in [j0/22 for j0 in range(-21,22)]]
        polyline(g,'slide_teal' if i else 'slide_blue',line,y,.006)
    for line in (((.059,-.197),(.472,-.197)),((.272,-.306),(.272,.272))):
        polyline(g,'slide_ink',[(x+width*t,z+height*v) for t,v in line],y,.004)
    g.box('indigo_mark',x,y,z+height*.424,width,.008,height*.146)
    g.box('indigo_mark',x,y,z-height*.466,width,.008,height*.048)
    f=Edge(g,(x,y),(x+1,y))
    letters(f,'双曲抛物面',-.287*width,z+height*.424,.014,.129,.146,'paper')
    letters(f,'z=xy',.26*width,z+height*.433,.013,.099,.122,'paper')


def chalk(g,x,y,z,rng,mode):
    def stroke(points,r=.0051,k='chalk_line'):
        for (u,v),(p,q) in zip(points,points[1:]):
            l=hypot(u-p,v-q)
            n=max(1,round(l/.082))
            line=[(x+u+(p-u)*j0/n+rng.uniform(-.002,.002),
                   z+v+(q-v)*j0/n+rng.uniform(-.002,.002)) for j0 in range(n+1)]
            polyline(g,k,line,y,r*rng.uniform(.82,1.16),5)
    if mode==0:
        stroke([(-.568,-.293),(.487,-.292),(.428,-.256)])
        stroke([(.17,-.357),(.17,.331),(.212,.292)])
        curve=[(.164+.47*cos(tau*i/54),-.016+.269*sin(tau*i/54)) for i in range(55)]
        stroke(curve,.0063,'chalk_flash')
        stroke([(-.423,-.279),(.453,.344)])
        stroke([(-.274,.213),(.422,-.246)])
    else:
        for i in range(-3,4):
            stroke([(-.505,-.233+.05*i),(.537,.138+.069*i)],.0037)
        stroke([(-.47,.266),(.182,.331),(.469,-.178),(-.13,-.342),(-.47,.266)],.0067,'chalk_flash')
        stroke([(-.466,.261),(.47,-.178)])
    for j0 in (-1,1):
        for i in range(3):
            xx=x+j0*rng.uniform(.14,.42)
            zz=z+rng.uniform(.21,.31)
            g.box('chalk_shadow',xx,y+.003,zz,rng.uniform(.05,.172),.004,.003)


def projection(large):
    g=Batch()
    rng=Random(308 if large else 108)
    # Panels are inside separate metallic frames. The 308 left panel lifts
    # in two leaves. Behind the active display is a real timber substrate.
    h=2.059 if large else 1.843
    low=1.099 if large else 1.016
    centre=low+h/2
    width=3.424 if large else 3.114
    half=width/2+1.771
    g.box('west_paint',0,.041,centre,half*2+.209,.081,h+.207)
    g.box('strap',0,-.046,centre,half*2+.126,.102,h+.072)
    for s in (-1,1):
        x=s*(width/2+.878)
        for i in range(2 if large else 1):
            step=h*(.5 if large else 1.)
            z=low+(i+.5)*step
            k=('green_tall' if i==0 else 'board_left') if large else 'board_old'
            g.box(k,x,-.152,z,1.653,.087,step-.031)
            for t in (-1,1):
                g.box('lead',x,-.197,z+t*(step*.5-.016),1.703,.078,.034)
                g.box('rail_white',x+t*.835,-.195,z,.036,.076,step-.008)
                g.box('iron_stair',x+t*.811,-.203,z,.009,.031,step-.057)
            if i==0:chalk(g,x,-.204,z,rng,int(s>0))
        if large:
            f=Edge(g,(x,-.209),(x+1,-.209))
            letters(f,'z=xy',0,low+.756*h,.006,.133,.164,'chalk_line')
        for t in (-1,1):
            g.box('rail_white',x+.858*t,-.123,centre,.032,.271,h+.083)
        g.box('strap',x,-.213,low-.064,1.738,.262,.043)
        g.box('chalk_eraser' if s<0 else 'sky_glass',x+.21,-.26,low-.018,.164,.071,.054)
        g.box('iron_stair',x+.21,-.26,low-.039,.169,.075,.012)
        for i in range(4):
            g.rod('chalk_flash' if i<3 else 'signal',(x-.391+.081*i,-.286,low-.034),
                  (x-.342+.079*i,-.273,low-.034),.009,.964,9)
    # Projected area and a black LCD bezel with the conference camera above.
    g.box('display_side',0,-.141,centre,width,.094,h)
    g.box('screen_glass',0,-.207,centre,width-.047,.067,h-.086)
    g.box('display_face',0,-.244,centre,width-.212,.034,h-.219)
    slide(g,0,-.27,centre,width-.212,h-.219)
    for s in (-1,1):
        g.box('rail_white',0,-.153,centre+s*(h/2+.027),half*2+.149,.239,.041)
        g.box('lead',0,-.279,centre+s*(h/2+.032),half*2+.108,.013,.022)
        for i in range(6):
            g.rod('lead',(s*(width/2-.247+i*.035),-.226,low+.044),
                  (s*(width/2-.247+i*.035),-.251,low+.044),.007,1.,7)
    g.rod('plug',(0,-.213,low+h-.038),(0,-.259,low+h-.038),.034,.891,18)
    g.rod('jade',(0,-.252,low+h-.038),(0,-.263,low+h-.038),.018,1.,18)
    g.box('white',.741,-.019,low-.178,.154,.083,.152)
    cable=[(.741,-.067,low-.181),(.74,-.162,low-.185),(.756,-.156,low-.244),
           (.803,-.148,low-.271),(.891,-.132,low-.246),(.944,-.114,low-.202),(.967,-.133,low-.003)]
    for a,b in zip(cable,cable[1:]):g.rod('plug',a,b,.009,.972,7)
    if not large:
        # Pale wall panels, including the cable conduit, in the M108 frame.
        for i in range(11):
            g.box('rail_white',(i-5)*.564,-.038,low*.437,.55,.047,low*.864)
        g.box('iron_stair',-.427,-.088,low*.451,.083,.086,low*.91)
        g.box('lead',-.427,-.14,low*.451,.048,.042,low*.913)
    return g


def speaking():
    g=Batch()
    g.box('rack',0.,0.,.037,1.429,.672,.074)
    g.box('lectern_silver',0,.055,.576,1.315,.473,1.089)
    g.box('maple_veneer',-.152,-.207,.639,1.047,.14,1.203)
    g.box('lectern_silver',.522,-.184,.657,.475,.144,1.168)
    g.box('rail_white',0.,-.014,1.162,1.424,.655,.056)
    for s in (-1,1):
        g.box('lectern_silver',s*.714,.054,.664,.052,.658,1.152)
        for y in (-.229,.268):
            g.rod('strap',(s*.617,y,0.),(s*.617,y,.067),.052,n=9)
    g.box('paperboard',-.199,-.284,.719,.397,.021,.48)
    # A new, neutral roof motif. Do not counterfeit an official seal.
    for s in (-1,1):
        polyline(g,'plum_mark',[(-.199,.87),(-.199+.157*s,.781),(-.199+.073*s,.787),
                  (-.199+.073*s,.604),(-.199,.572)],-.301,.009)
        for i in range(3):
            g.box('plum_mark',-.199+.038*i*s,-.298,.727,.019,.013,.072)
    g.box('plum_mark',-.199,-.303,.665,.148,.018,.094)
    p=(-.402,.097,1.184)
    for i in range(11):
        t=(i+1)/11
        q=(-.402+.111*t,.097+.176*t*t,1.184+.563*t-.137*t*t)
        g.rod('ink',p,q,.0095,n=8)
        p=q
    q=(p[0]+.047,p[1]+.062,p[2]+.039)
    g.rod('signal',p,q,.021,1.,10)
    g.rod('plug',q,(q[0]+.046,q[1]+.062,q[2]+.04),.027,.657,12)
    g.rod('bottle',(-.174,.116,1.194),(-.174,.116,1.39),.042,.847,12)
    g.rod('glow_rose',(-.174,.116,1.39),(-.174,.116,1.439),.026,1.,10)
    g.append(j.folio(1925,True),.296,.074,1.194,-.102)
    return g


def seat(seed,cushion=False):
    g=Batch()
    r=Random(seed)
    wood=r.choice(['maple_strip','beige_top','blond_pin'])
    # Folded steel legs, a curved plywood shell and shoulder cutout at back.
    for s in (-1,1):
        x=s*.249
        for t in (-1,1):
            g.rod('seat_hinge',(x,.233*t,.013),(x,.158*t,.492),.022,n=8)
            g.rod('plug',(x,.235*t,0.),(x,.231*t,.059),.026,n=8)
        g.rod('seat_hinge',(x,.147,.442),(x,.266,.909),.019,n=7)
        g.rod('seat_hinge',(x,-.168,.429),(x,.157,.429),.022,n=7)
    g.rod('seat_hinge',(-.237,.112,.263),(.237,.112,.263),.014,n=7)
    g.box(wood,0,.0,.471,.537,.449,.051)
    if cushion:g.box('seat_cushion',0,-.019,.506,.491,.419,.037)
    # Front of chair faces -Y.
    def val(i,j0,t):
        x=i*.057
        return (x,.176+.076*j0+.043*(1.-(i*.2)**2)+.029*t,.658+j0*.32-.022*(i*.2)**2)
    pts=[val(i,z,t) for t in (0,1) for i in range(-5,6) for z in (0,1)]
    faces=[]
    for i in range(0,20,2):
        faces+= [(i,i+1,i+3,i+2),(i+22,i+24,i+25,i+23),(i,i+2,i+24,i+22),(i+1,i+23,i+25,i+3)]
    faces.extend([(0,22,23,1),(20,21,43,42)])
    g.add(wood,pts,faces)
    for x in (-.192,.192):g.rod('silver',(x,.199,.773),(x,.276,.773),.012,n=8)
    return g


def desk(seed,large=False):
    r=Random(seed)
    g=Batch()
    w=1.796 if large else 1.672
    g.box('strap',0,0,.789,w,.537,.071)
    g.box('beige_top',0.,0,.818,w+.012,.551,.043)
    g.box('seat_wall',0,.207,.561,w-.057,.04,.384)
    g.box('maple_strip',0,.026,.57,w-.067,.349,.026)
    for i in (-1,1):
        x=(w/2-.094)*i
        g.box('rack',x,-.016,.043,.087,.589,.086)
        for s in (-1,1):
            g.box('seat_hinge',x,s*.18,.428,.048,.069,.748)
        g.box('lead',x,0,.739,.084,.517,.043)
        # Facing the teaching wall at +Y from negative Y.
        chair=seat(seed+i,large)
        g.append(chair,w*i*.251+r.uniform(-.046,.046),-.58+r.uniform(-.062,.033),0.,pi+r.uniform(-.07,.07))
        if r.random()<.22:
            g.append(j.folio(seed+23*i,r.random()<.61,r.choice(j.COVERS)),w*.253*i,-.077,.841,r.uniform(-.276,.234))
    return g


def shade(g,x,y,z,width):
    # Roller with woven fabric hanging just inside an existing sash.
    for p in (-1,1):
        g.box('rack',x,y+width*.5*p,z,.142,.034,.091)
    g.rod('white',(x,y-width*.5,z),(x,y+width*.5,z),.054,n=12)
    h=.48+.364*cos(y*7.17)
    g.box('paperboard',x-.054,y,z-.5*h,.009,width-.06,h)
    g.box('lead',x-.054,y,z-h,.021,width-.047,.024)
    g.rod('silver',(x,y+width*.488,z),(x,y+width*.488,z-1.176),.003,n=5)


def lights(g,w,plate,cols,rows,h):
    for x in cols:
        for y in rows:
            g.box('lectern_silver',x,y,h,.722,1.237,.077)
            for i in (-1,1):
                g.box('drop_lamp',x+.17*i,y,h-.056,.291,1.165,.043)
                for k in range(6):
                    g.box('rail_white',x+.17*i,y+(k-2.5)*.201,h-.079,.318,.012,.016)
                g.rod('lead',(x,y+.531*i,h),(x,y+.531*i,h+.442),.009,n=6)
    for i,y in enumerate(rows):
        for k,x in enumerate((cols[0],cols[-1])):
            w.light('west',plate+'_'+str(i)+'_'+str(k),'05 West rig',(0.,51/56.96),
                (x,y,h-.121),(x,y+.377,h-3.11),83 if plate=='308' else 56,1.429,(1.,.961,.887))


def corridor_lamp(g,x,y,z):
    g.box('rack',x,y,z,.869,.394,.073)
    g.box('west_diffuser',x,y,z-.064,.811,.363,.072)
    for k in (-1,0,1):
        g.box('iron_stair',x+.337*k,y,z-.103,.016,.379,.024)


def principal(w):
    from west6 import L1,L2,L3,COL,WEST
    # A raised transverse hall. The gabled ends and the existing high west
    # windows determine the envelope, not the modern room number.
    g=Batch()
    g.box('west_lime',-7.395,0.,15.12,9.877,16.58,.155)
    g.box('beige_top',-7.427,0.,L3+.004,9.863,16.546,.017)
    for i in range(38):
        g.box('grain',-7.451+(i-18.5)*.257,0.,L3+.013,.004,16.552,.003)
    for s in (-1,1):
        g.box('west_paint',-7.413,8.071*s,12.826,9.904,.149,4.591)
        g.box('dado_west',-7.426,7.967*s,L3+.31,9.875,.044,.594)
        g.box('strap',-7.398,7.913*s,L3+.073,9.873,.061,.143)
        for u,v in ((0.,5.374),(6.926,8.129)):
            y=s*(u+v)*.5
            g.box('west_paint',-2.449,y,12.783,.187,v-u,4.575)
            g.box('rail_white',-2.564,y,L3+.989,.055,v-u,1.963)
            g.box('strap',-2.617,y,L3+.076,.078,v-u,.141)
        label=s*6.146
        g.box('west_paint',-2.449,label,14.131,.19,1.574,1.898)
        g.box('beam_west',-2.449,label,13.217,.269,1.634,.126)
        g.box('lead',-2.361,label,L3+.016,.337,1.567,.014)
        for d in (-1,1):
            g.box('beam_west',-2.436,label+.774*d,11.889,.238,.118,2.791)
        # Swung along the return, clear of the cross-aisle.
        g.box('oak',-3.149,s*6.871,11.85,1.401,.069,2.632)
        for h in (11.123,12.329):
            g.box('carved_pin',-3.146,s*6.871,h,1.168,.079,1.01)
        g.box('brass',-3.666,6.871*s,11.546,.247,.27,.056)
    for i in range(8):
        shade(g,-12.097,(i-3.5)*1.79,14.523,1.376)
    g.append(projection(True),-7.594,7.835,L3+.02)
    g.append(speaking(),-9.988,6.157,L3+.02)
    g.append(j.clock(.247),-3.344,7.956,L3+3.597)
    for i in range(8):
        for k,dx in enumerate((-3.129,-1.313,1.288,3.129)):
            g.append(desk(11+47*i+k,True),-7.414+dx,4.183-1.191*i,L3+.021)
    for s in (-1,1):
        # Flush side wall power trunk, ceiling vents and hanging speakers.
        for y in (-4.934,4.656):
            x=-7.392+s*3.568
            g.box('rail_white',x,y,15.001,1.041,1.047,.124)
            for k in range(13):
                g.box('lead',x,y+(k-6)*.061,14.913,.777,.027,.048)
        x=-7.421+s*4.227
        g.box('west_zinc',x,7.831,14.371,.087,.448,.19)
        g.box('display_side',x,7.572,14.329,.401,.312,.612)
        for z in (14.174,14.46):
            g.rod('rack',(x,7.41,z),(x,7.393,z),.119,.891,14)
    lights(g,w,'308',[-10.141,-7.45,-4.804],[5.954,2.479,-1.214,-4.366],14.641)
    w.add('west','lecture',g,COL,WEST)
    g=Batch()
    # M108, a smaller display with one moving chalk panel each side.
    g.append(projection(False),5.443,10.406,L1)
    for row in range(4):
        for k,x in enumerate((3.293,5.504,7.746)):
            g.append(desk(108+row*17+k),x,8.042-row*1.176,L1+.009)
    for i,y in enumerate((4.,6.365,7.98,9.595)):
        shade(g,9.284,y,5.334,1.323)
    g.append(j.clock(.202),5.631,10.412,4.986)
    for i in range(4):
        g.box('terrazzo_joint',5.421,3.098+i*2.315,L1+.006,8.412,.005,.009)
    g.box('west_paint',5.43,10.512,3.639,8.458,.049,4.164)
    lights(g,w,'108',[3.105,5.438,7.683],[4.307,6.751,9.05],5.455)
    w.add('west','lecture_small',g,COL,WEST)
    return {'upper_furniture_analogue':'M308','upper_seats':64,
            'lower_furniture_analogue':'M108','lower_seats':24,'room_numbers_assigned':False}

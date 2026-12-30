"""West library colonnade, external shade and concave eaves.

Control dimensions in library_frame.py. The open-book symbol is original.
It marks the location of a shield seen in photography without reproducing
the university seal. Lettering is independent, see survey/NOTICE.txt.
"""
from math import sin,cos,pi
import numpy as np

from geometry import rect,lerp
from signs import relief
from facade import glazed
from library_frame import (CENTER,W,D,PODIUM,SILL,TOP,CROWN,U,DEPTH,FRAME,
                           GLASS,EDGE,ROOF,SPAN,RISE,WELL,LENGTH,PORTAL,
                           BAND,Z,MEZZ,DECK)


def part(s,key,name,*,deg=0):
    if key in ('library_walk','library_motto','library_book','library_seams'):
        return s.site('08_land',key,'图书馆 | '+name,*CENTER,deg=deg)
    return s.site('02_library',key,'图书馆 | '+name,*CENTER,deg=deg,tags=(4,))


def portal(s,park):
    p=part(s,'library_base','入口门廊与外柱')
    eave=PODIUM-BAND
    # Pedestrian loggia. The first window bay after the inner pier is
    # twice as wide as the subsequent bays in both front photographs.
    for k in (-1,1):
        for side in (-1,1):
            y=side*(D/2-.449)
            for i in [0,*range(2,13)]:
                x=k*(PORTAL/2+(W/2-.521-PORTAL/2)*i/12)
                p.box('bluebrick',x,y,(eave+Z)/2,.739,.88,eave-Z)
                p.box('stone',x,y,Z+.185,.801,.921,.37)
                p.box('alabaster',x,y,eave-.151,.784,.908,.321)
                if i<12:
                    p.box('slate',x,y+side*.467,eave*.74,.184,.102,1.551)
                    p.box('rosemetal',x,y+side*.526,eave*.733,.117,.025,1.32)
                if i:
                    p.box('light',x,y+side*.617,.069,.31,.183,.023)
            # Stone parapet over a dark, glazed lower volume.
            p.slab('bluebrick',0.,side*(D/2-1.726),k*W*.5,side*D*.5,eave,PODIUM)
            p.slab('slate',0.,side*(D/2-1.806),k*W*.5,side*(D/2-.135),eave-.134,eave+.061)
            p.slab('stone',0.,side*(D/2-1.801),k*(W/2+.056),side*(D/2+.072),PODIUM-.083,PODIUM+.069)
            for j in range(3):
                p.wall('joint',(0.,side*(D/2+.009)),(k*W/2,side*(D/2+.009)),
                       eave+.666*(j+1),eave+.666*(j+1)+.012,.015)
            # Lower entrance. Keep the central doors and the colonnade open.
            y=side*27.857
            glazed(p,(3.874*k,y),(30.208*k,y),Z,DECK-.311,1.623,
                   'clear','anodized',cross=3,mull=.094)
            p.box('gunmetal',k*17.,y,MEZZ-.058,26.293,.359,.732)
            p.box('anodized',3.833*k,y,2.089,.193,.32,4.07)
            p.box('brass',k*3.217,y-.11,3.927,1.306,.413,.268)
            p.slab('gunmetal',0.,side*27.871,k*3.884,side*30.141,3.992,4.253)
            p.box('opal',k*2.024,y+side*1.786,3.944,3.276,.114,.103)
            # Clear, sidelighted vestibule.
            p.slab('clear',k*3.79,y,k*3.846,side*23.724,Z,4.252)
            p.box('brass',k*3.823,side*23.764,2.093,.178,.174,4.136)
            p.slab('ivory',k*3.89,y,0.,side*23.634,4.118,4.306)
            for j in range(8):
                p.box('alum',k*(4.72+3.249*j),side*32.24,eave-.043,.242,8.61,.481)
            p.box('light',k*18.112,side*32.704,eave-.393,29.966,.131,.074)
            for j in range(3):
                x=k*(12.551+8.477*j)
                park.local(p,'tree',x,side*40.813,.068,.571*j,k=.627,conf=j,mode='sapling')
                p.box('box',x,side*40.813,.153,6.297,2.401,.231)
                p.box('stone',x,side*40.813,.082,6.541,2.561,.119)
        x=k*(W/2-.541)
        for y in np.linspace(-33.65,33.65,19):
            p.box('bluebrick',x,y,4.983,.876,.784,9.867)
            p.box('stone',x,y,.189,.928,.816,.331)
        x=k*30.184
        glazed(p,(x,-27.847),(x,27.847),Z,MEZZ-.293,1.812,
               'greyblue','anodized',cross=2)
        for y,b in [(-27.847,-26.123),(-21.277,21.277),(26.123,27.847)]:
            glazed(p,(x,y),(x,b),MEZZ-.013,DECK-.311,1.812,
                   'greyblue','anodized',cross=2)
        for y in (-23.7,23.7):
            glazed(p,(x,y-2.423),(x,y+2.423),MEZZ+3.13,DECK-.311,1.812,
                   'clear','anodized',cross=0)
        p.box('slate',k*30.392,0.,MEZZ-.203,.398,55.68,.39)
        for a,b in [(-35.66,-28.21),(-19.19,19.19),(28.21,35.66)]:
            p.slab('bluebrick',k*(W/2-1.31),a,k*W/2,b,eave,PODIUM)
        for y in (-23.7,23.7):
            p.box('pearl',k*(W/2-.578),y,PODIUM-.098,1.392,9.244,.306)
    for k in (-1,1):
        glazed(p,(-3.895,k*27.857),(3.895,k*27.857),4.132,DECK-.311,1.611,
               'clear','charcoal',cross=2)
        p.slab('alum',-3.881,k*28.184,3.881,k*27.747,4.097,4.233)
    title=part(s,'library_letters','门楣题字',deg=-90)
    relief(title,'pearl','library',D*.5+.151,0.,PODIUM-BAND*.485,.144,.964,.93,
           source='civic-signs.json')
    s.avoid(p,rect(0.,0.,W+1.4,D+11.62))


def open_book(m,x,y,z,w,h,a):
    """A two-leaf book and an eight-ray star, centred in the glazed bay."""
    def line(P,Q,size):
        m.beam('alum',(x+w*P[0],y,z+h*P[1]),(x+w*Q[0],y,z+h*Q[1]),size)
    for k in (-1,1):
        points=[(0.,-.423),(.327*k,-.301),(.473*k,-.291),(.47*k,.138),(.247*k,.105),(0.,0.)]
        for p,q in zip(points,points[1:]):line(p,q,a)
        line((.091*k,-.061),(.384*k,.035),a*.442)
        line((.093*k,-.167),(.385*k,-.063),a*.442)
    line((0.,-.422),(0.,0.),a)
    for j in range(8):
        t=j*pi/4
        line((.05*cos(t),.314+.05*sin(t)),(.178*cos(t),.314+.178*sin(t)),a*.827)


def front(m,k):
    """Swept corners, broad spandrels, open slots and the central glass unit."""
    fore=k*DEPTH
    z=TOP-SILL
    pane_y=fore-k*1.671
    # Centre bay has a folded apron at the foot of the shaft.
    glazed(m,(-GLASS/2,pane_y),(GLASS/2,pane_y),SILL+2.196,TOP-3.77,
           2.91,'clear','steel',splits=7,cross=6,mull=.081)
    for j in range(14):
        x=-GLASS*.5+j*GLASS/14
        X=x+GLASS/14
        m.inclined('graphite',[(x,fore),(X,fore),(X,pane_y),(x,pane_y)],
                   (SILL+.181,SILL+.181,SILL+2.211,SILL+2.211),.147)
        m.beam('gunmetal',(x,fore,SILL+.176),(x,pane_y,SILL+2.224),.106,.11)
    m.box('anodized',0.,fore,SILL+.023,FRAME+.746,.393,.375)
    m.box('anodized',0.,fore,TOP-3.629,FRAME+.453,.539,.281)
    for side in (-1,1):
        m.slab('charcoal',side*FRAME/2,fore,side*GLASS/2,pane_y,SILL,TOP-3.517)
        m.wall('anodized',(side*GLASS/2,fore),(side*GLASS/2,pane_y),
               SILL+1.936,TOP-3.531,.149)
        # The outer four or five metres read as stacked, shaded end fins.
        def shoulder(t):
            return side*(EDGE+(1-t)*1.38)
        for i in range(55):
            t=i/54
            a,b=shoulder(t),side*U/2
            zz=SILL+(TOP-SILL-.129)*t
            m.slab('steel' if i%6 else 'pearl',a,k*(DEPTH-2.31),b,fore,zz,zz+.188)
            m.slab('anodized',a,fore,b,fore+k*.046,zz-.018,zz+.022)
        for u in (.13,.61,.954):
            x=lerp((shoulder(.5),0.),(side*U/2,0.),u)[0]
            m.box('steel',x,fore-1.01*k,(SILL+TOP)/2,.148,.26,z)
        m.slab('greyblue',side*(EDGE-.311),k*(DEPTH-2.117),side*(U/2-.128),
               k*(DEPTH-1.988),SILL+.16,TOP-.167)
        # Four clear slots, each with sun fins in bands between them.
        for i in range(5):
            t=i/5;h=SILL+z*t
            a=FRAME*.5*side
            b=shoulder(t+.1)
            glazed(m,(a,fore-.766*k),(b,fore-.766*k),h,h+z/5,
                   1.291,('vision','greyblue','sky','vision','graphite'),'anodized',
                   cross=2,mull=.067)
            m.wall('slate',(a,fore-.569*k),(b,fore-.569*k),h,h+.614,.461)
            m.wall('pearl',(a,fore),(b,fore),h+.031,h+.284,.698)
            for j in range(4):
                q=h+.526+j*.712
                u=shoulder((q-SILL)/z)
                m.wall('alum' if j%2 else 'pearl',(a,fore-.407*k),(u,fore-.407*k),
                       q,q+.132,1.291)
                m.wall('anodized',(a,fore+.268*k),(u,fore+.268*k),q+.023,q+.091,.069)
            for j in range(9):
                x=a+(b-a)*(j+.11)/9
                m.box('steel',x,fore-.364*k,h+z/10,.054,.191,z/5)
        m.wall('pearl',(0.,fore),(side*U/2,fore),TOP-.318,TOP,.458)
        m.wall('charcoal',(0.,fore),(side*U/2,fore),SILL,SILL+.229,.899)
    glazed(m,(-FRAME/2,fore-.635*k),(FRAME/2,fore-.635*k),TOP-3.531,TOP-.116,
           1.452,'greyblue','anodized',cross=2)
    for j in range(5):
        m.box('pearl',0.,fore-.306*k,TOP-.495-j*.658,FRAME,1.379,.137)
    if k<0:open_book(m,0.,pane_y-.178,(TOP+SILL)/2-.516,3.829,3.897,.061)


def screen(s):
    m=part(s,'library_screen','折窗、带形遮阳与翼端百叶')
    for k in (-1,1):
        front(m,k)
        x=k*(U*.5-1.222)
        glazed(m,(x,-DEPTH+1.929),(x,DEPTH-1.929),SILL,TOP-.128,
               2.153,('greyblue','clear','sky','clear'),'gunmetal',cross=14)
        for j in range(5):
            z=SILL+j*(TOP-SILL)/5
            m.box('stone',x,0.,z+.412,1.056,2*DEPTH-3.847,.964)
            for i in range(4):
                m.box('alum',k*(U/2-.635),0.,z+1.196+i*.627,1.28,2*DEPTH-4.42,.115)
        for j in range(24):
            m.box('gunmetal',x+k*.967,-30.822+2.68*j,(SILL+TOP)/2,.455,.114,TOP-SILL)
        for side in (-1,1):
            m.box('gunmetal',x,side*(DEPTH-2.079),(SILL+TOP)/2,2.285,.464,TOP-SILL)
    for k in (-1,1):
        glazed(m,(k*30.25,-31.11),(k*30.25,31.11),PODIUM,SILL,2.293,'greyblue','anodized',cross=0)
        glazed(m,(-30.25,k*31.11),(30.25,k*31.11),PODIUM,SILL,2.293,'clear','anodized',cross=0)


def eaves(s):
    """Four ruled trapezoids with a depressed perimeter and a real void."""
    m=part(s,'library_roof','内院檐沟、折脊和顶层退台')
    for face in range(4):
        def at(t,d):
            # t runs along the face. d=0 is the external drip,
            # d=1 the inner reveal. Bowed edges can be edited independently.
            a=ROOF*.5 if face%2==0 else SPAN*.5
            b=SPAN*.5 if face%2==0 else ROOF*.5
            u=WELL*.5 if face%2==0 else LENGTH*.5
            v=LENGTH*.5 if face%2==0 else WELL*.5
            X=t*((1-d)*a+d*u)
            Y=(1-d)*(b-(1-t*t)*(.671 if face%2==0 else 2.137))+d*v
            h=CROWN-(1-d)*RISE*(1.-t*t)-.65*d
            if face%2:X,Y=Y,X
            return X*(1 if face in (0,1) else -1),Y*(1 if face in (1,2) else -1),h
        for j in range(32):
            a,b=-1+j/16.,-1+(j+1)/16.
            for r,t,mat in [(0.,.23,'roof'),(.23,.726,'ink'),(.726,1.,'slate')]:
                quad=[at(i,d) for i,d in [(a,r),(b,r),(b,t),(a,t)]]
                m.inclined(mat,[q[:2] for q in quad],[q[2] for q in quad],.941)
                if r==0.:
                    m.beam('slate',at(a,r),at(b,r),.155,.057)
                    for dh,mat,height in [(-.283,'gunmetal',.42),(-.719,'steel',.147)]:
                        m.beam(mat,(*at(a,r)[:2],at(a,r)[2]+dh),
                               (*at(b,r)[:2],at(b,r)[2]+dh),.159,height)
                m.beam('gunmetal',at(a,r),at(a,t),.075,.091)
                m.beam('steel',at(a,t),at(b,t),.091,.059)
            if j%2==0:
                m.beam('alum',at(a,.231),at(a,.72),.117,.135)
        # Small patches of external ventilation grilles beside the inner well.
        if face%2:
            for j in range(12):
                a=-.55+j*.098
                p,q=at(a,.742),at(a,.959)
                m.beam('anodized',(*p[:2],p[2]+.104),(*q[:2],q[2]+.168),.961,.153)
        k=1 if face in (1,2) else -1
        if face%2==0:
            for x in np.linspace(-28.299,28.299,9):
                m.cylinder('stone',x,k*29.118,TOP-.178,CROWN-1.133,.347,12)
            glazed(m,(-28.63,k*27.792),(28.63,k*27.792),TOP,CROWN-1.165,
                   1.873,'bronze','charcoal',cross=0)
            for i in (-1,1):
                for j in range(33):
                    x=i*(3.491+j*.749)
                    m.box('teak',x,k*30.15,TOP+1.589,.297,.321,1.82)
                m.box('brass',i*15.37,k*29.71,TOP+1.511,24.47,.125,1.94)
        else:
            glazed(m,(k*28.63,-27.79),(k*28.63,27.79),TOP,CROWN-1.17,
                   1.927,'graphite','iron',cross=0)
    # The lightwell has a glazed lower cover and a parapet, open to the sky above.
    for i in (-1,1):
        for a,b in [((-WELL/2,i*LENGTH/2),(WELL/2,i*LENGTH/2)),
                    ((i*WELL/2,-LENGTH/2),(i*WELL/2,LENGTH/2))]:
            m.wall('slate',a,b,TOP-.033,CROWN-.65,.319)
            m.wall('alum',a,b,CROWN-.687,CROWN-.602,.347)
    m.box('clear',0.,0.,TOP+.417,WELL,LENGTH,.123)
    for i in range(11):
        m.box('iron',-WELL*.5+WELL*i/10.,0.,TOP+.415,.117,LENGTH,.342)
        m.box('gunmetal',0.,-LENGTH*.5+LENGTH*i/10.,TOP+.431,WELL,.102,.245)
    for j in range(3):
        x=(j-1)*8.556
        m.box('gunmetal',x,0.,TOP-.134,.206,LENGTH,.304)
        for i in range(14):
            y=-LENGTH*.5+i*LENGTH/14
            m.beam('steel',(x,y,TOP+.359),(x,y+LENGTH/28,TOP-.146),.095)
            m.beam('steel',(x,y+LENGTH/28,TOP-.146),(x,y+LENGTH/14,TOP+.359),.095)


def landscape(s,park):
    """Long lawn and two tree-lined parallel paths towards the south gate."""
    m=part(s,'library_walk','草坪、侧廊与南北前庭')
    # Keep the outdoor slab out of the lobby and both hoistway pits.
    m.slab('walk',-51.97,-49.69,51.97,-D/2,-.22,.039)
    m.slab('walk',-51.97,D/2,51.97,D/2+9.38,-.22,.039)
    for k in (-1,1):
        m.slab('walk',k*W/2,-D/2,k*51.97,D/2,-.22,.039)
    m.slab('stone',-12.154,-49.716,12.154,-36.721,-.21,.047)
    # The transverse path is behind the lettering in the southern view.
    for i in range(16):
        a=-35.65+i*71.3/16.
        m.slab(('green_sward','meadow')[i%2],a,-193.55,a+71.3/16.,-64.86,-.184,-.016)
    m.slab('walk',-44.73,-65.063,44.73,-56.159,-.204,.028)
    m.slab('stone',-17.151,-69.207,17.151,-56.128,-.206,.037)
    m.slab('stone',-15.891,-87.411,16.794,-68.988,-.206,.043)
    m.slab('grey_tile',-15.541,-87.219,16.439,-69.183,.024,.051)
    for i in range(16):
        m.box('alabaster',.446,-69.59-i*1.141,.053,31.91,.022,.008)
    m.slab('stone',-35.71,-118.02,35.71,-112.631,-.204,.024)
    m.slab('walk',-35.89,-196.47,35.89,-189.533,-.168,.027)
    for k in (-1,1):
        x=k*39.686
        m.slab('walk',k*35.64,-196.47,k*43.712,-57.33,-.25,.029)
        # Drop the outer kerb at the two entries to the southern research walks.
        opening=-167.822 if k<0 else -172.146
        for a,b in [(-189.481,opening-2.573),(opening+2.573,-118.027),(-112.609,-63.811)]:
            m.slab('step',k*43.53,a,k*43.928,b,.023,.163)
        for j in range(14):
            y=-67.18-j*9.084
            # Interrupt the lawn tree row where paths cross.
            if -121.<y<-110.:continue
            u=x-k*5.194
            m.box('earth',u,y,-.002,1.624,1.6,.129)
            park.local(m,'tree',u,y,.051,.844*j,k=1.012+.225*sin(j*1.627)**2,
                       conf=j%4,mode='sapling')
            for t in (0.,2.094,4.189):
                m.tube('fir',(u+1.052*cos(t),y+1.052*sin(t),-.031),
                       (u+.086*cos(t),y+.086*sin(t),2.463),.054,.036,6)
            m.circlewall('teak',u,y,.193,.193,.063,2.415,2.545,n=11)
            u=k*36.197
            m.box('pearl',u,y+.26,2.164,.547,.546,4.279)
            for a in (-1,1):
                m.box('light',u+a*.288,y+.26,2.166,.045,.534,3.855)
                m.box('light',u,y+.26+a*.288,2.166,.534,.045,3.855)
            m.box('gunmetal',u,y+.26,.125,.55,.553,.204)
        for j,y in enumerate((-70.,-94.,-122.,-142.,-169.)):
            park.local(m,'bench',x-2.81*k,y,.029,pi*.5)
            park.local(m,'human',x+2.225*k,y+1.48,.029,k*pi*.5,conf=(j+2)%6)
    # A separately editable installation observed on G04, absent in V135.
    # Offset each half so the lawn remains crossable beside the inscription.
    text=part(s,'library_motto','草地临时校训装置',deg=-90)
    relief(text,'white','motto',118.877,0.,1.053,.096,1.739,1.105)
    for i in (-1,1):
        for u in (1.56,3.19,4.82,6.45):
            text.box('pearl',118.769,u*1.739*i,.445,.081,.067,.941)
    emblem=part(s,'library_book','草地书页标记')
    open_book(emblem,0.,-118.877,1.078,2.145,2.249,.066)
    emblem.box('pearl',0.,-118.877,.087,.371,.323,.214)
    from library_green import south_plaza
    south_plaza(s)
    s.avoid(m,rect(0.,-74.88,92.36,244.96))


def build(s,park):
    from library_access import flights,plates,lifts
    from library_rooms import furniture
    portal(s,park)
    screen(s)
    eaves(s)
    landscape(s,park)
    plates(s)
    flights(s)
    lifts(s)
    furniture(s,park)

"""Du Xia Library visitor edition. Public mezzanine, screens and reception.

Local storey heights are relative to 2F. Keep the centre path unobstructed.
The paper on the two-storey panel is blank unless --ink explicitly supplies
a private tracing from the verified reference. No source pixels are embedded.
"""
import json
from math import atan2, pi
from pathlib import Path
import sys

import bpy
from mathutils import Matrix
from model import Batch
from detailing import tube
from lending import area
from surface import finish
from stacks import label
from visitor_control import VEST, SILL, SPAN, HEIGHT, SHEET, D, SOURCE, board

VESTIBULE='Du Xia | 2F vestibule'
PANEL='Du Xia | 2F reception'
FORWARD=Matrix.Rotation(pi/2,3,'X')
RIGHT=Matrix.Rotation(pi/2,3,'Z') @ FORWARD


def palette():
    finish('pearwood','b27651',.429,0.,.154,41.)
    finish('anode','c3c8c6',.33,.38,.035,52.)
    finish('mirrorstrip','e2e6e3',.17,.83,.018,44.)
    finish('pinesmoke','adbdbe',.15,.55,glaze=.942)
    finish('acid','b2c9c6',.35,.096,.041,66.,glaze=.565)
    finish('mineral','dedfda',.42,.07,.099,7.)
    finish('sumi','191515',.72,0.,.125,63.)
    finish('pearl','fbf1d7',.8,0,.072,87.)
    finish('journal','843451',.43,0.,.11,89.)
    finish('iron','242527',.27,.65,.05,74.)
    finish('linoleum','c7ad88',.218,.03,.134,44.)
    finish('notice','734776',.62,.02)
    finish('entryblue','2d577a',.409,.041)
    finish('purplefoil','5a295c',.392,.054)


def caption(family, text, key, loc, width, height, colour='sumi', mat=FORWARD, section=VESTIBULE):
    if family:
        label(mat,loc,text,height,'visit_'+key,colour,family,width=width,section=section)


def film_title(path,point):
    """The 15 s keyframe only resolves ~13 px per character.

    Separate, closed solids. Set the mesh origin on the print to avoid
    loss of precision in the tiny white counters of the shield.
    """
    from model import instance
    plate=json.loads(path.read_text())
    if (plate['source']!='https://www.nju.edu.cn/images/footer_logo.svg' or
        plate['sha256']!='9ab63be7c3bf697498a2ba422a5b52ba3d11123f2fa7a1e1c7b3f24e170fd684' or
        plate['title']!='南京大学杜厦图书馆' or len(plate['letters'])!=9):
        raise ValueError('Unverified lettering on the vestibule')
    def press(g,key,shapes,colour,centre,pitch,w,h):
        for k,p in enumerate(shapes):
            i=len(g.v)
            for part in p['parts']:
                g.patch(colour,part,.00007,.00049)
            g.v[i:]=[(t,(k-(len(shapes)-1)*.5)*pitch+u*w,v*h) for u,v,t in g.v[i:]]
        from mathutils import Vector
        mesh=g.finish(key)
        ob=instance(VESTIBULE,key,mesh,Vector(point)+Vector((0.,*centre)))
        is_text=key=='guide_type_visit_inner'
        mesh['private_reference']=plate['typeface']+' · '+SOURCE+' t=15' if is_text else plate['source']
        mesh['sample_sha256']=plate['font_sha256'] if is_text else plate['sha256']
        mesh['usage']='Internal visual study. Do not redistribute.'
        return ob
    ob=press(Batch(),'guide_type_visit_inner',plate['letters'],'entryblue',
             (.12212,1.33911),.125745,.05361,.05727)
    ob['transcription']=plate['title']
    ob['typeface']=plate['typeface']
    ob['font_source_sha256']=plate['font_sha256']
    press(Batch(),'vestibule_shield',[plate['crest']],'purplefoil',
          (-.4746,1.33796),0.,plate['crest']['aspect']*.04583,.04583)


def airlock(family,glass):
    g=Batch()
    left,front,right,back,h=VEST
    z=SILL
    # Matte aluminium returns shelter an inner glass door. The two sky
    # lights run over the through aisle without a second overlapping skin.
    x0,y0=(left+right)/2,(back+front)/2
    for x in (left,right):
        for y,w in ((front+.121,.242),(back-.128,.256)):
            g.box('anode',x-.154,y,z+h/2,.322,w,h)
            g.box('iron',x-.016,y,z+.036,.288,w+.008,.068)
        g.box('anode',x-.154,y0,z+h-.104,.319,back-front-.497,.208)
        title = x == right
        for y in (front+.253,back-.267,y0):
            # The central stile sits behind the lettering in the 15 s
            # observation. Only the east return is visible close up.
            inset = .0795 if title and y == y0 else .043
            g.box('iron',x-inset,y,z+1.281,.067,.022,2.562)
        for side in (-1,1):
            y=y0+side*(.505375 if title else .516)
            span=1.01025 if title else .989
            g.box('pinesmoke',x-.035,y,z+1.286,.022,span,2.552)
            if title:
                # Shared printed film spans the central joint. Frosted
                # band on the hall side, pulls on the other face.
                g.box('acid',x-.023,y,z+1.3399,.002,span,.099)
                g.box('red',x-.023,y,z+1.2711,.002,span,.0201)
                v=y0-.395+side*.092
                a,b=x-.046,x-.129
            else:
                g.box('acid',x-.021,y,z+1.374,.002,.986,.106)
                g.box('red',x-.019,y,z+1.31,.002,.986,.018)
                v=y0+side*.092
                a,b=x-.016,x+.067
            for t in (.974,1.524):
                tube(g,'mirrorstrip',(a,v,z+t),(b,v,z+t),.017,10)
            tube(g,'mirrorstrip',(b,v,z+.916),(b,v,z+1.599),.019,12)
        if title and glass:
            film_title(glass,(x-.022,y0,z))
        elif title and family:
            # 24 px between the nine centres at 1600×900. Keep square
            # glyphs and adjust tracking rather than stretching the type.
            label(RIGHT,(x-.02115,y0+.12212,z+1.33911),'南京大学杜厦图书馆',
                  .05727,'visit_inner','entryblue',family,width=1.05957,
                  section=VESTIBULE,tracking=1.737)
    for x in (left+.173,right-.538):
        g.box('anode',x,y0,z+h-.122,.534,back-front,.184)
    g.box('anode',x0-.154,back-.09,z+h-.143,right-left-.322,.296,.286)
    g.box('rubber',x0-.154,back-.104,z+h-.291,right-left-.322,.307,.016)
    for side in (-1,1):
        # Reading positions of opened leaves match the centre of the
        # original outer portal even though the two return widths differ.
        limit=(-4.75-(left+.054) if side==-1 else (right-.349)+4.75)
        d=(limit-.978)/3
        for j in range(3):
            x=-4.75+side*(.978+(j+.5)*d)
            g.box('iron',x-side*d*.5,back-.03,z+1.241,.031,.069,2.482)
            g.box('pinesmoke',x,back-.044,z+1.235,d-.028,.021,2.449)
            g.box('acid',x,back-.057,z+1.361,d-.042,.003,.094)
            for k in (z+.112,z+2.176):
                g.box('anode',x+side*(d/2-.063),back-.063,k,.078,.057,.142)
            for sign in (-1,1):
                dx=sign*.081
                if j==0:
                    tube(g,'mirrorstrip',(x+dx,back-.145,z+.901),(x+dx,back-.145,z+1.619),.018,12)
                    for t in (.963,1.55):
                        tube(g,'mirrorstrip',(x+dx,back-.145,z+t),(x+dx,back-.05,z+t),.017)
        x=-4.75+side*.986
        g.box('clear',x,back+.434,z+1.24,.019,.925,2.448)
        g.box('anode',x,back+.434,z+2.45,.069,.93,.066)
        for v in (back-.016,back+.901):
            g.box('anode',x,v,z+1.246,.046,.038,2.477)
        g.box('weatherseal',x-side*.016,back+.421,z+1.323,.003,.924,.031)
        tube(g,'mirrorstrip',(x-side*.086,back+.743,z+.921),(x-side*.086,back+.743,z+1.562),.02)
        for t in (1,1.5):
            tube(g,'mirrorstrip',(x,back+.743,z+t),(x-side*.086,back+.743,z+t),.017)
        g.box('brushed',x,back+.012,z+2.493,.262,.137,.083)
        g.box('anode',x,y0,z+h-.071,.071,back-front,.137)
    g.box('pinesmoke',x0-.1,y0,z+h-.145,right-left-.491,back-front-.249,.021)
    for i in range(20):
        g.box('rubber',x0-.11,front+.965+i*.077,z+.006,right-left-.712,.057,.012)
    g.finish('inner_vestibule',VESTIBULE)


def backdrop(ink):
    g=Batch()
    a=atan2(D[1],D[0])
    def wall(tag,u,v,h,w,d,t):
        g.box(tag,*board(u,v,h),d,w,t,a)
    wall('walnut',SPAN/2,-.145,HEIGHT/2,SPAN,.233,HEIGHT)
    step=HEIGHT/39
    for j in range(39):
        for l,r in ((0,.97),(.97,3.821),(3.821,SPAN)):
            wall('pearwood',(l+r)/2,-.015,(j+.5)*step,r-l-.009,.031,step-.008)
    wall('sill',SPAN/2,.006,.063,SPAN,.047,.126)
    left,base,w,h=SHEET
    centre=left+w*.5
    wall('walnut',centre,.036,base+h/2,w,.064,h)
    for k in (-1,1):
        wall('sumi',centre+(w-.083)*.5*k,.079,base+h/2,.083,.052,h)
        wall('sumi',centre,.079,base+h/2+(h-.083)*.5*k,w-.166,.052,.083)
        wall('flax',centre+(w-.177)*.5*k,.077,base+h/2,.012,.022,h-.166)
    wall('pearl',centre,.071,base+h/2,w-.183,.007,h-.167)
    wall('anode',SPAN-.517,.071,2.365,.104,.138,.171)
    wall('light',SPAN-.517,.073,2.256,.099,.096,.057)
    g.finish('two_storey_panel',PANEL)
    if ink:
        data=json.loads(ink.read_text())
        if data['source']!=SOURCE or data['time']!=15:
            raise ValueError('Unexpected drawing source')
        g=Batch()
        for part in data['parts']:
            g.patch('sumi',part,0,.0014)
        if not g.v or any(min(u,v)<0 or max(u,v)>1 for u,v,t in g.v):
            raise ValueError('Drawing exceeds mount')
        g.v=[board(left+.1+u*(w-.2),.075+t,base+.089+v*(h-.178)) for u,v,t in g.v]
        m=g.finish('private_ink',PANEL)
        m['private_reference']=f'{SOURCE} t=15'
        m['sample_sha256']=data['sha256']
        m['usage']='Internal visual study. Do not redistribute.'


def west_wall():
    # Fixed lights into the adjacent west wing. The steel terminal box
    # behind is left in place on the outside of this lined reveal.
    g=Batch()
    x0,y0=-16.107,-10.131
    dx,dy=-12.186-x0,-4.886-y0
    L=(dx*dx+dy*dy)**.5
    a=atan2(dy,dx)
    def box(key,u,d,z,w,b,h):
        g.box(key,x0+(dx*u-dy*d)/L,y0+(dy*u+dx*d)/L,SILL+z,w,b,h,a)
    for base,head in ((0.,.214),(3.411,4.672),(7.349,8.549)):
        box('mineral',L/2,.084,(base+head)/2,L,.46,head-base)
        for j in range(6):
            box('anode',L*j/6,-.144,(base+head)/2,.008,.009,head-base)
    box('mineral',L/2,-.135,4.414,L,.341,.116)
    for j in range(8):
        box('anode',L*j/7,-.046,3.786,.079,.188,7.143)
        if j==7:
            break
        u=L*(j+.5)/7
        box('acid',u,-.001,1.782,L/7-.067,.033,3.255)
        box('slip',u,.109,1.782,L/7,.021,3.255)
        box('clear',u,-.006,5.997,L/7-.065,.025,2.693)
        box('cover',u,.641,5.997,L/7,.028,2.693)
        if j%3==0:
            box('ivory',u,.373,5.997,.152,.222,2.693)
    for z in (4.682,5.643,6.573,7.331):
        box('anode',L/2,-.056,z,L,.161,.066)
    for z in (3.444,7.483):
        box('anode',L/2,-.146,z,L,.024,.023)
    # Adjacent extinguisher and discreet jamb marker.
    x,y=-9.274,-7.516
    g.post('iron',x,y,SILL+.036,.124,.076)
    g.post('red',x,y,SILL+.101,.104,.417)
    g.post('red',x,y,SILL+.518,.104,.074,top=.043)
    g.post('flax',x,y,SILL+.592,.037,.084)
    g.box('iron',x,y+.041,SILL+.686,.059,.187,.028)
    g.box('entryblue',-12.031,-4.673,SILL+1.671,.116,.274,.099)
    g.finish('upper_fixed_lights',PANEL)
    area('west_wall',(-11.72,-7.154,SILL+6.773),124,(3.75,3.7),ray=(-1,.091,-.22))


def reception():
    g=Batch()
    z=SILL
    # Reception desk is separate from the lending counter at the east end.
    for y,w,tag,h in ((-4.644,3.063,'vein',.944),(-2.572,1.065,'shadowline',.723)):
        x=-10.236 if h>.8 else -10.389
        g.box('iron',x-.374,y,z+.066,.63,w-.082,.128)
        g.box(tag,x-.353,y,z+(h+.119)/2,.706,w,h-.13)
        g.box(tag,x-.36,y,z+h,.796,w+.027,.026)
        g.box('mirrorstrip',x+.001,y,z+h-.027,.023,w,.016)
    for i in range(4):
        y=-5.7+i*.677
        g.box('sill',-10.23,y,z+.514,.006,.006,.764)
    g.box('iron',-10.76,-4.721,z+1.033,.134,.406,.197)
    g.box('monitor',-10.786,-4.721,z+1.108,.041,.394,.11)
    g.box('mirrorstrip',-10.462,-5.771,z+.971,.119,.172,.013)
    g.box('entryblue',-10.456,-5.771,z+1.053,.009,.163,.15)
    tube(g,'sumi',(-10.461,-5.151,z+.956),(-10.591,-5.177,z+1.211),.006)
    tube(g,'iron',(-10.591,-5.177,z+1.211),(-10.624,-5.179,z+1.222),.016)
    # Red easel, frame and open shoe-locker modules sit west of the readers.
    for x,m in ((-9.896,'notice'),(-9.328,'white')):
        for j in (-1,1):
            tube(g,'dust',(x+.133,-1.+j*.256,z),(x-.035,-1.+j*.174,z+1.47),.021)
        tube(g,'dust',(x-.247,-1.,z),(x-.021,-1.,z+1.404),.018)
        g.box(m,x+.034,-1.,z+.911,.029,.578,.781)
        for i in range(3):
            g.box('mirrorstrip',x+.05,-1.,z+1.087-i*.052,.006,.263,.014)
    g.box('iron',-8.941,-.482,z+1.083,.553,.879,2.166)
    for i in (-1,1):
        g.box('mineral',-8.926,-.481+i*.437,z+1.086,.582,.037,2.17)
    for j in range(5):
        for i in (-1,1):
            y=-.481+i*.213
            g.box('anode',-8.654,y,z+.257+j*.421,.073,.392,.45)
            g.box('iron',-8.609,y,z+.257+j*.421,.023,.366,.417)
            g.box('mirrorstrip',-8.584,y-.105,z+.313+j*.421,.033,.058,.018)
    for i in range(8):
        x=-10.27+i*2.68
        for j in range(4):
            y=-8.944+j*2.839+(i%2)*1.411
            if y<-.56:
                g.box('console',x,y,z+.002,.132,2.021,.004)
    g.finish('reception_desk',PANEL)


def transom(family):
    g=Batch()
    z=SILL
    x0,x1=-9.44,5.754
    midpoint=(x0+x1)*.5
    span=x1-x0
    g.box('mineral',midpoint,-.148,z+3.79,span,.363,1.582)
    g.box('iron',midpoint,-.341,z+3.189,span-.631,.018,.236)
    for i in range(5):
        g.box('silver',midpoint,-.356,z+3.107+i*.043,span-.611,.021,.012)
    for j in range(6):
        g.box('mineral',x0+.376+j*2.89,-.357,z+3.18,.047,.022,.259)
    g.box('anode',midpoint,-.331,z+3.429,span,.031,.013)
    for i,t in enumerate(('友善','诚信','敬业','爱国','法治','公正','平等','自由','和谐','文明','民主','富强')):
        x=-7.264+.798*i
        if i:
            g.box('red',x-.398,-.334,z+4.,.011,.012,.438)
        for j,ch in enumerate(t):
            caption(family,ch,f'header_{i}_{j}',(x,-.339,z+4.18-.385*j),.242,.242)
    for j in range(14):
        x=x0+(j+.5)*span/14
        g.box('pinesmoke',x,-.241,z+5.137,span/14-.008,.026,1.086)
        for h in (4.718,5.584):
            g.box('anode',x-.476,-.209,z+h,.085,.111,.056)
    for h in (4.592,5.679):
        g.box('anode',midpoint,-.215,z+h,span,.115,.047)
    g.box('mineral',midpoint,-.089,z+7.891,span,.515,1.343)
    g.box('iron',midpoint,-.351,z+7.87,span-.824,.026,.36)
    for i in range(8):
        g.box('silver',midpoint,-.366,z+7.726+i*.041,span-.821,.021,.014)
    g.box('mineral',x0-.553,-.191,z+4.3,1.116,.324,8.6)
    g.box('mineral',x1+.544,-.191,z+4.3,1.093,.324,8.6)
    g.finish('upper_banner',PANEL)
    g=Batch()
    for j in range(56):
        y=-9.691+.167*j
        edge=-12.103+(y+4.737)*(.353 if y>-4.737 else .737)
        length=6.81-edge
        g.box('mineral',edge+length/2,y,z+8.443,length,.043,.217)
        if (j-1)%11==0:
            for i in (-10.,-7.15,-4.3,-1.45,1.4,4.25):
                g.post('shade',i,y+.082,z+8.337,.07,.111,12)
                g.post('diffuser',i,y+.082,z+8.329,.056,.011,12)
    for i in range(11):
        g.box('shade',-9.41+i*1.61,-5.056,z+8.547,.036,9.374,.115)
    g.box('iron',-3.8,-5.026,z+8.608,21.938,9.416,.026)
    g.finish('foyer_blades',PANEL)
    area('entry_ceiling',(-4.,-5.6,z+8.193),624,(13.4,6.2))
    area('entry_east',(-7.,-2.839,z+6.54),197,(3.,4.8),ray=(-1,.215,-.33))


def build(ink):
    palette()
    font=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'landmarks'))
    family=bpy.data.fonts.load(str(font)) if font.is_file() else None
    south_entry(family)
    glass=ink.with_name('glass.json') if ink else None
    airlock(family,glass if glass and glass.is_file() else None)
    backdrop(ink)
    west_wall()
    reception()
    transom(family)
    from seminar import suites
    suites(family)
    import studyline
    studyline.build()
    import folios
    folios.build()
    if family:
        bpy.data.fonts.remove(family)


def south_entry(family):
    """Step edge, portal inscription and lower roof registered to the front."""
    from skin import ENTRY
    finish('vermilion','c96540',.362,.332,.106,45.,lamp=.107)
    finish('course','bdb69f',.649,.041,.25,11.)
    finish('grout','574e42',.71,.012,.33,19.)
    g=Batch()
    # Panorama xl-1-02 f shows red lettering above the aluminium head,
    # separate from the title plaque at the east end of the curved wing.
    g.box('anode',-4.52,-10.995,7.51,8.572,.025,.314)
    for side,text in ((-1,'出口'),(1,'入口')):
        m=-4.52+side*3.11
        for index,ch in enumerate(text):
            caption(family,ch,'lintel_'+str(2*side+index),(m+(index-.5)*.811,-11.041,7.604),
                    .429,.424,'vermilion',section=ENTRY)
    for k in range(9):
        g.box('mirrorstrip',-8.297+k*.942,-11.011,7.518,.013,.008,.254)
    # Preserve the lower passage beneath the west cheek.
    g.box('course',-19.954,-17.271,4.327,4.123,.102,.863)
    for x in (-21.702,-18.241):
        g.box('course',x,-17.203,1.953,.335,.166,3.899)
    # A cut-stone parapet sits above the glazing. It ends below 5F roof,
    # leaving the outline from the upper atrium unobstructed.
    g.box('cap',-2.688,-4.115,19.233,17.34,.291,1.716)
    g.box('cap',-2.688,-4.205,20.096,17.37,.441,.071)
    for i in range(13):
        for j in range(4):
            g.box('course',-10.76+i*1.344,-4.271,17.176+.801*j,1.335,.069,.791)
    for side,x in ((-1,-11.219),(1,5.882)):
        g.line('cap',(x,-4.04,19.182),(x+side*.218,.186,19.182),.376,1.745)
    for k in range(6):
        g.box('fin',-8.411+k*2.113,9.944,18.859,.094,.125,1.13)
    g.box('fin',-2.836,9.944,19.438,13.136,.078,.076)
    g.finish('entry_transom',ENTRY)
    # Paired dark/light bands at the two landings and a thin metal return
    # under each tread. Do not change the rise, run or pedestrian datum.
    g=Batch()
    for i,y in enumerate((-37.25,-30.15,-23.05)):
        for j in range(10):
            t=y+.555*j
            w=29.59-.31*(t+37.25)
            z=(10*i+j+1)*4.75/30
            u=-18.35+w/2
            g.box('course',u,t-.023,z-.028,w-.009,.042,.052)
            g.box('grout',u,t-.011,z-.079,w-.023,.016,.042)
            if j==0 and i:
                g.box('course',u,t-.79,z-4.75/30+.003,w,1.463,.006)
                g.box('grout',u,t-1.534,z-4.75/30+.007,w,.167,.009)
                for k in range(24):
                    g.box('grout',-18.3+k*w/24,t-.79,z-4.75/30+.006,w*.0011,1.408,.003)
            for k in range(10):
                x=-18.339+(k+.431)*w/10.
                g.box('grout',x,t-.046,z-.037,.057,.008,.031)
                g.box('slab',x,t+.241,z+.0005,.109,.268,.001)
    for j in range(12):
        y=-37.25+j*(19.75/12)
        left=11.22-.31*(y+37.25)
        right=32.5-16.28*(1-(1-j/12)**2)
        z=(j+1)*4.75/12
        g.box('grout',(left+right)/2,y-.012,z-.135,right-left,.023,.054)
        g.box('slab',(left+right)/2,y-.02,z-.021,right-left,.041,.042)
    g.finish('stair_contrast',ENTRY)

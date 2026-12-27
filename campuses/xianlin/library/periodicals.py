"""Periodicals study. Case numbers are field transcriptions from DSC_9224.
Visible covers are procedural abstract swatches, not reproductions of periodicals.
"""
from math import pi, sin, cos
from random import Random
from pathlib import Path
import bpy
from mathutils import Matrix, Vector
from model import Batch, place
from detailing import rounded, tube
from observation import PX, PY, PZ, CASE_WIDTH, CASE_PITCH, CASE_HEIGHT
from surface import finish

ROOM = 'Du Xia | Periodicals'


def island():
    g=Batch()
    # Upholstered arc segments meet a triple seat on each long side.
    # The seam is a separate rolled layer recessed between the pads.
    radius=.837
    w=.535
    for side in (-1,1):
        for i in (-1,0,1):
            x=i*w
            for mat,z,width,half,h,r in (('rubber',.02,.523,.803,.07,.053),
                                       ('amber',.073,.531,.831,.178,.037),
                                       ('welt',.249,.533,.83,.012,.03),
                                       ('amber',.26,.531,.831,.141,.029)):
                rounded(g,mat,x,side*radius/2,z,width,half,h,r,5)
            if side==1:
                # Rounded return over the paired backrests. The paired piping
                # follows the sewn seams of the photographed modular seating.
                section=[(-.179,.399),(.179,.399)]
                section += [(.145*cos(pi*j/18),.662+.119*sin(pi*j/18)) for j in range(19)]
                g.solid('amber',[(x-.263,y,z) for y,z in section],
                        [(x+.263,y,z) for y,z in section])
                for j in range(6):
                    z=.447+j*.041
                    dy=.18-.034*(z-.399)/.263
                    for sign in (-1,1):
                        tube(g,'welt',(x-.242,sign*dy,z),(x+.242,sign*dy,z),.0045,8)
                for dx in (-.26,.26):
                    for a,b in zip(section[1:],section[2:]+section[:1]):
                        tube(g,'welt',(x+dx,*a),(x+dx,*b),.004,8)
        for end in (-1,1):
            c=end*w*1.5
            for mat,z,r,h in (('rubber',.02,.799,.07),('amber',.073,.835,.178),
                             ('welt',.249,.837,.012),('amber',.26,.835,.141)):
                arc=[(c,0.,z)]
                for i in range(17):
                    a=.004+(pi/2-.008)*i/16
                    arc.append((c+end*r*cos(a),side*r*sin(a),z))
                if end*side<0:
                    arc.reverse()
                g.solid(mat,arc,[(x,y,z+h) for x,y,z in arc])
    g.finish('reading_island')
    for x in (-1.841,-7.82,-14.18):
        place(ROOM,'reading_island',PX+x,PY-2.95,PZ+.012)


def rack(variant):
    g=Batch()
    r=Random(1219+variant)
    h=CASE_HEIGHT
    for j in range(7):
        y=j*.92
        g.box('ivory',0.,y+.02,h/2,CASE_WIDTH,.04,h)
        if j in (0,6):
            d=1 if j else -1
            u=y+.02+.022*d
            g.box('wine',0.,u,h*.5,CASE_WIDTH-.053,.008,h-.067)
            g.box('index',0.,u+d*.009,1.408,CASE_WIDTH-.058,.012,.38)
            g.box('foilboard',0.,u+d*.005,1.20,CASE_WIDTH-.041,.013,.033)
            g.box('foilboard',0.,u+d*.005,.884,CASE_WIDTH-.041,.013,.013)
            g.box('ivory',0.,u+d*.016,1.465,CASE_WIDTH-.12,.005,.002)
            for x in (-.266,.266):
                for z in (1.246,1.567):
                    tube(g,'silver',(x,u,z),(x,u+.023*d,z),.007,8)
            if d>0:
                g.box('ink',0.,u+.014,1.514,.169,.009,.015)
    g.box('foilboard',0,2.78,.092,CASE_WIDTH-.061,5.47,.184)
    g.box('wine',0,2.78,h-.028,CASE_WIDTH-.009,5.49,.045)
    # Slightly tilted journals on each side, above closed backstock bins.
    for row in range(4):
        z=.218+.343*row
        g.box('foilboard',0,2.78,z,CASE_WIDTH,5.45,.037)
        for d in (-1,1):
            def board(material,y,w,down,up,offset,depth):
                x1,x2 = d*(.29-.39*down+offset), d*(.29-.39*up+offset)
                ring=[(x1+a*depth,y+b*w,z+down) for a,b in
                      [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
                g.solid(material,ring,[(x+x2-x1,v,z+up) for x,v,_ in ring])
            board('slip',2.78,5.46,.018,.33,-.026,.015)
            g.box('white',.309*d,2.78,z+.023,.014,5.46,.076)
            for bay in range(6):
                a=.036+bay*.92
                g.box('ink',.318*d,a+.38,z+.027,.004,.051,.013)
                if r.random()<.23:
                    continue
                for j in range(4):
                    y=a+.126+j*.219
                    if r.random()<.28:
                        continue
                    m=r.choice(('card','wine','amber','dust','ivory','paper','ink','aqua'))
                    height=r.uniform(.228,.319)
                    board(m,y,.201,.022,height,0.,.013)
                    board('white',y,.178,height-.041,height-.021,.008,.004)
                    board(r.choice(('aqua','cover','red','oak','slate')),y+.013,.156,.052,.14,.009,.004)
                    board('paper',y-.017,.139,.17,.176,.009,.004)
    g.finish('magazine_case'+str(variant))


def index():
    from stacks import label
    font_path=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if not font_path.exists():
        return
    font=bpy.data.fonts.load(str(font_path))
    orientation=Matrix.Rotation(pi/2,3,'X')
    for j in range(5):
        x=PX-j*CASE_PITCH
        rows=[
            ['37-48架','37-40 架   图书馆、档案、情报学、科学学','41-43 架   教育','44-46 架   体育','47-48 架   语言学'],
            ['49-60架','49-51 架   语言学','52-54 架   国外文学、文学评论','55-60 架   小说、诗歌'],
            ['61-72架','61-68 架   小说、诗歌'],['73-84架'],['85-96架']][j]
        for k,text in enumerate(rows):
            height=.053 if k==0 else .019
            x0=x if k==0 else x-.224
            z=1.514 if k==0 else 1.48-.045*k
            key=f'journals_{j}_{k}'
            label(orientation,(x0,PY-.02,PZ+z+.013),text,height,key,'ink',font,
                  width=.296 if k==0 else min(.482,len(text)*.021),left=k>0,section=ROOM)
    bpy.data.fonts.remove(font)


def gallery():
    from lending import area
    g=Batch()
    g.box('readingfloor',PX-7.28,PY-5.13,PZ+.006,23.4,9.006,.012)
    g.box('terrazzo',PX-7.28,PY+5.54,PZ+.006,23.4,12.334,.012)
    g.box('shade',PX-7.28,PY-.626,PZ+.011,23.4,.024,.004)
    for j in range(3):
        x=PX-5.55-j*6.22
        for y in (-1.46,6.78):
            g.box('white',x,PY+y,6.84,.681,.729,4.08)
            g.box('ivory',x,PY+y,4.893,.69,.736,.151)
        g.box('sill',x+.357,PY-1.46,6.22,.037,.091,.143)
        g.box('charcoal',x+.374,PY-1.46,6.239,.017,.062,.067)
        g.box('white',x+.173,PY-.985,6.82,.311,.262,4.04)
        g.box('rubber',x+.312,PY-1.107,6.77,.041,.021,3.902)
        g.box('brushed',x+.311,PY-.864,6.77,.047,.033,3.901)
        place(ROOM,'palm',x-.463,PY-2.036,PZ+.012).scale=(.54,.54,.58)
    # A sliding partition head, with rows of transverse fluorescent slots.
    g.box('white',PX-7.29,PY-1.117,8.608,23.46,.368,.427)
    g.box('rubber',PX-7.29,PY-1.011,8.398,23.46,.067,.019)
    for j in range(13):
        x=PX-17.99+j*1.784
        g.box('ceiling',x,PY+.681,8.86,1.58,20.46,.108)
        g.box('frame',x-.892,PY+.681,8.847,.21,20.46,.072)
        for k in range(9):
            y=PY-8.138+k*2.147
            for side in (-1,1):
                g.box('strip',x-.892+.041*side,y,8.80,.067,1.005,.026)
            if k%4==1:
                g.post('white',x+.21,y,8.757,.058,.062,12)
    for x in (-2.45,-12.8):
        area('periodicals',(PX+x,PY-.9,8.64),433.,(8.4,11.2),(.841,.911,1.))
        area('periodical_gallery',(PX+x,PY+7.23,8.65),587.,(9.8,5.32),(.929,.95,1.))
    for x in (-1.59,-6.7,-10.91,-15.11):
        place(ROOM,'study',PX+x,PY+9.33,PZ+.012)
    for j in range(11):
        if j==8:
            continue
        place(ROOM,'magazine_case'+str(j%2),PX-j*CASE_PITCH,PY,PZ+.012)
    g.finish('display_room',ROOM)


def build():
    finish('amber','e25a14',.568,.03,.16,139.)
    finish('welt','a74218',.61,.05,.11,71.)
    finish('wine','8a442f',.44,.16,.24,6.)
    finish('index','e9d07f',.349,.09,.05,31.)
    finish('readingfloor','939ba8',.243,.061,.218,83.)
    island()
    for i in range(2):
        rack(i)
    gallery()
    index()

"""Furnish the former reading rooms in the spirit of A10631 m10 and m11.

No photographic reproductions, no claimed reconstruction of the works.
The screen is an original diagram of the changing profile of the building.
"""
from math import pi,cos,sin,tau
from random import Random
import numpy as np
from kit import COLOURS,Batch,Edge,letters
from halls6 import MUSEUM
from museum6 import F,L,H,COL
import joinery6 as j

COLOURS.update(pedestal='603a23',downbeam='302720',rear_screen='e3d6bf',
               aged_leaf='cbc39f',album='d4c7aa',postmark='843a24',backing='d9d1be',
               shellac='4b2c1e',vine_red='7a2429',lightcase='ece2c8',bamboo_paper='d2c4a3')


def insert(g,x,z,w,h,illustrator,n,colour='archive_ink',y=-.104):
    """Shallow relief of a campus elevation in the page, front = -Y."""
    g.box('album',x,y,z,w,.009,h)
    u=w*.859
    v=h*.794
    l=z-v/2
    g.box('newsprint',x,y-.006,z,u,.009,v)
    g.box(colour,x,y-.013,l+.272*v,u*.928,.009,.023*v)
    for i in range(n):
        p=(i-(n-1)/2)*u*.837/n
        h1=v*(.32+.268*(i==n//2))
        g.box('diorama',x+p,y-.015,l+v*.29+h1*.5,.85*u/n,.009,h1)
        g.box(colour,x+p,y-.021,l+v*.29+h1,.997*u/n,.011,v*.061)
        if h1>v*.5:
            g.rod(colour,(x+p-.478*u/n,y-.027,l+v*.29+h1),(x+p,y-.027,l+v*.943),.015*h,.92,6)
            g.rod(colour,(x+p+.478*u/n,y-.027,l+v*.29+h1),(x+p,y-.027,l+v*.943),.015*h,.92,6)
        for sign in (-1,1):
            for j0 in range(2):
                g.box('arch_paper',x+p+sign*.174*u/n,y-.021,l+v*(.393+.119*j0),.151*u/n,.006,.071*v)
    for i in range(3):
        p=x-u*.456+u*.186*i
        g.box('case_trim',p+u*.077,y-.019,l+v*.104,u*(.162-i*.027),.006,.024*v)
    g.box('postmark',x+u*.343,y-.019,l+v*.131,u*.081,.012,v*.119)


def sheets(g,x,z,w,h,seed,y=-.078,sections=3):
    """Typeset tonal blocks only. There is no pseudo-historical body text."""
    rng=Random(seed)
    g.box(rng.choice(('album','newsprint','bamboo_paper','ivory_paper')),x,y,z,w,.018,h)
    for i in range(sections):
        u=x+((i+.5)/sections-.5)*w*.932
        g.box('accession',u,y-.017,z+h*.402,w*.781/sections,.01,h*.022)
        for j0 in range(12):
            v=w*(.477+.307*rng.random())/sections
            a=u-.373*w/sections+v*.5
            g.box('pencil_drawing',a,y-.015,z+h*(.291-.055*j0),v,.006,h*rng.uniform(.004,.014))
    g.box('postmark',x+w*.302,y-.021,z-h*.405,min(.065,w*.193),.012,h*.058)


def diffuse(w):
    # Recessed and diffuse sources are part of the geometry. Area lights in
    # the inherited rig remain unobstructed at 8.372 m.
    COLOURS.update(ivory_paper='ebe1cf')
    for k,strength in (('lightcase',1.127),('whitebar',2.538),('rear_screen',.391),('bulb',.627)):
        mat=w.p[k]
        node=mat.node_tree.nodes.get('Principled BSDF')
        node.inputs['Emission Color'].default_value=mat.diffuse_color
        node.inputs['Emission Strength'].default_value=strength
    for key in ('coolstone','rosewood','case_trim','walnut_frame','shellac'):
        node=w.p[key].node_tree.nodes.get('Principled BSDF')
        node.inputs['Roughness'].default_value=.34
        node.inputs['Coat Weight'].default_value=.246 if key=='coolstone' else .326
    for tag in ('display_cases','foyer'):
        mesh=w.scene.objects['gulou_bld_museum_01_'+tag].data
        index=next(i for i,m in enumerate(mesh.materials) if m.name=='gulou_mat_museum_pane_01')
        mesh.materials[index]=w.p['clear_glass']


def curved_cases(g,x,y):
    # The 05 timber base is square in section. Use it as the core of the
    # three-lobed curved fret from the 2022 exhibition photograph.
    for s in (-1,1):
        for i in (-1,0,1):
            xx=x+i*1.414
            n=11
            pts=[]
            faces=[]
            for j0 in range(n+1):
                a=j0/n
                d=s*(.592+.116*((a-.471)*1.876)**2)
                h=H+.022+.797*a
                pts.extend([(xx+u,y+v,h) for u,v in ((-.673,s*.514),(.673,s*.514),(.673,d),(-.673,d))])
                if j0:
                    for k in range(4):
                        u,v=(j0-1)*4+k,(j0-1)*4+(k+1)%4
                        faces.append((u,v,v+4,u+4))
            faces.extend([(0,3,2,1),(n*4,n*4+1,n*4+2,n*4+3)])
            g.add('pedestal',pts,[f[::-1] for f in faces] if s<0 else faces)
            g.box('walnut_frame',xx,y+s*.629,H+.074,1.362,.158,.075)
            g.box('case_trim',xx,y+s*.709,H+.841,1.403,.106,.057)
            g.box('burnished',xx,y+s*.763,H+.841,1.322,.007,.009)
            g.box('walnut_frame',xx,y+s*.627,H+.863,1.357,.196,.048)
        for j0 in range(6):
            u=x-1.621+j0*.649
            g.box('ivory_paper',u,y+s*.426,H+.989,.212,.085,.008)
            g.box('postmark',u-.081,y+s*.424,H+.995,.021,.021,.003)
            for t in (-1,1):g.box('pencil_drawing',u+.014,y+s*.429+t*.011,H+.995,.099,.005,.003)
        g.rod('brass',(x+s*2.036,y-.481,H+1.34),(x+s*2.036,y+.481,H+1.34),.009,1.,7)
        g.box('whitebar',x,y+s*.507,H+1.294,4.009,.016,.009)
        g.box('case_trim',x,y+s*.553,H+.915,4.344,.077,.046)
    # Traces of a display model and old volumes over the central spreads.
    for i in range(-2,3):
        u=x+.324+i*.061
        g.box('brass_old',u,y-.06,H+1.112,.05,.091,.106)
        for side in (-1,1):
            g.box('pedestal',u,y-.06+side*.044,H+1.116,.046,.008,.058)
        g.box('diorama',u,y-.06,H+1.175,.056,.109,.021)
    g.frustum('bronze_black',x+.324,y-.059,H+1.189,.166,.102,H+1.261,.085,.034)
    g.append(j.folio(int((x+y)*1841),True),x-.321,y-.009,H+1.059,pi/2.)
    for i in range(3):
        g.append(j.folio(int((x+y)*149+i),False,('buckram','jade_rim','oxblood')[i]),
                 x-1.608,y+.021,H+1.059+.029*i,.083*i)


def panel(g,width,height,seed,depth=.073):
    g.box('case_trim',0,0,height*.5,width,.135,height)
    g.box('lightcase',0,-depth,height*.533,width-.077,.027,height*.873)
    g.box('credenza',0,-depth-.056,.463,width,.232,.906)
    g.box('case_trim',0,-depth-.156,.922,width,.319,.034)
    g.box('burnished',0,-depth-.274,.882,width,.015,.012)
    for t in (-1,1):
        g.box('burnished',t*(width/2-.043),-depth-.019,height*.548,.012,.019,height*.817)
        g.box('walnut_frame',.243*width*t,-.264,.499,width*.461,.037,.703)
        g.rod('brass',(t*.113,-.282,.633),(t*.113,-.319,.633),.018,.84,9)
    g.box('ivory_paper',0,-depth-.035,height-.409,width*.89,.032,.268)
    g.box('ruby',-width*.207,-depth-.053,height-.403,width*.356,.014,.047)
    for i in range(11):
        g.box('archive_ink',width*(-.405+i*.046),-depth-.058,height-.482,.029,.011,.008)
    if seed%2==0:
        insert(g,-.175*width,2.104,.538*width,.756,seed,5,y=-.139)
        sheets(g,.261*width,2.099,.292*width,.741,seed,y=-.136,sections=2)
        sheets(g,0,1.376,.859*width,.493,seed+87,y=-.144,sections=3)
    else:
        sheets(g,0,2.203,.87*width,.501,seed+19,y=-.154,sections=4)
        insert(g,.251*width,1.48,.348*width,.644,seed,3,y=-.139)
        sheets(g,-.193*width,1.475,.493*width,.652,seed,y=-.142,sections=2)
    for sign in (-1,1):
        g.box('whitebar',sign*.243*width,-.246,height-.186,width*.368,.053,.029)
    g.box('clear_glass',0,-.279,1.996,width-.032,.013,2.12)
    # Bright square-key lightbox, with silhouettes clearly readable along
    # both perspective lines of the gallery in A10631 m10.
    g.box('downbeam',0,-.174,height+.117,width,.379,.311)
    g.box('lightcase',0,-.377,height+.122,width-.017,.047,.267)
    for i in range(4):
        u=width*((i+.5)/4-.5)
        for s in (-1,1):
            g.box('shellac',u+s*.143,-.409,height+.126,.019,.026,.172)
            g.box('shellac',u,-.409,height+.126+.084*s,.294,.026,.018)
            g.box('shellac',u+s*(.144+width*.125)/2,-.41,height+.124,
                  width*.125-.141,.021,.019)
            g.box('shellac',u+s*.181,-.411,height+.204,.012,.022,.111)


def centre_panel(seed,s):
    g=Batch()
    g.box('plinth',0,0,.189,4.106,.738,.36)
    g.box('shellac',0,0,.393,4.066,.682,.064)
    g.box('shellac',0,0,2.748,4.109,.645,.316)
    g.box('plinth',0,0,2.928,4.122,.706,.081)
    g.box('walnut_frame',0,0,1.502,3.102,.362,2.256)
    for k in (-1,1):
        g.rod('shellac',(k*1.771,0,.428),(k*1.771,0,2.612),.141,.935,20)
        for z,r,t in ((.481,.168,.067),(.578,.156,.041),(2.538,.146,.071),
                      (2.571,.169,.077),(2.612,.185,.061)):
            g.rod('walnut_frame',(k*1.771,0,z),(k*1.771,0,z+t),r,1,24)
            g.ring('bronze_black',(k*1.771,0,z),r,.012,24)
        q=Batch()
        q.box('rear_screen',0,-.196,1.523,2.855,.039,1.913)
        q.box('carmine',0,-.218,.603,2.848,.018,.084)
        letters(Edge(q,(0,-.211),(1,-.211)),'南京大学校史博物馆',0,2.097,.021,.157,.213,'accession')
        insert(q,0,1.317,1.981,.962,seed,9,y=-.222)
        for i in range(6):
            x=(i-2.5)*.479
            q.rod('smoked',(x,-.298,2.723),(x,-.374,2.611),.049,1.084,9)
            q.rod('whitebar',(x,-.374,2.611),(x,-.381,2.602),.038,1.,9)
        g.append(q,0,0,0,0 if k>0 else pi)
    return g


def gallery(w):
    diffuse(w)
    g=Batch()
    for side in (-1,1):
        x=17.381*side
        g.box('wet_granite_museum',x,.617,H+.003,17.287,14.662,.015)
        for j0 in range(21):
            g.box('coolstone',x+(j0-10)*.817,.617,H+.011,.003,14.612,.003)
        for j0 in range(17):
            g.box('coolstone',x,.617+(j0-8)*.83,H+.011,17.262,.003,.003)
        for u in (11.889,17.392,22.932):
            for v in (-3.08,3.866):
                curved_cases(g,u*side,v)
        for j0 in range(7):
            for y,s in ((-6.128,1),(7.363,-1)):
                q=Batch()
                panel(q,2.248,3.106,119+j0+4*side+s)
                g.append(q,x+(j0-3)*2.251,y,H+.012,pi if s==1 else 0)
        for j0 in range(6):
            q=Batch()
            panel(q,2.147,3.106,45+j0+side)
            g.append(q,25.417*side,.617+(j0-2.5)*2.151,H+.012,-pi*.5*side)
        # Keep the centre station and its through route clear.
        g.append(centre_panel(1902,side),16.08*side,.386,H+.013,side*pi/2)
        # Square lay-in ceiling, paired cassette units, a grid of downlights.
        g.box('smoked',x,.617,8.793,17.384,14.708,.037)
        for i in range(96):
            g.box('rafters',x+(i-47.5)*.181,.617,8.655,.014,14.703,.139)
        for i in range(81):
            g.box('rafters',x,.617+(i-40)*.181,8.654,17.367,.015,.14)
        for dx in (-4.897,4.897):
            g.box('canvas',x+dx,2.13,8.557,1.036,1.037,.091)
            g.box('weather',x+dx,2.13,8.509,.647,.647,.03)
            for j0 in range(3):
                for sign in (-1,1):
                    d=sign*(.359+.032*j0)
                    g.box('rafters',x+dx+d,2.13,8.501,.018,.814,.027)
                    g.box('rafters',x+dx,2.13+d,8.501,.814,.018,.027)
        for i in range(-4,5):
            for k in range(-3,4):
                u=x+i*1.81
                y=.617+k*1.81
                g.rod('bronze_black',(u,y,8.573),(u,y,8.625),.076,n=10)
                g.rod('whitebar',(u,y,8.567),(u,y,8.576),.059,n=12)
    w.add('museum','collection',g,COL,MUSEUM)


def vestibule(w):
    """Side screens, uplight troughs and recessed strips, source A10631 09.
    The second floor desk marks the historic plan. It is not intended as
    a visitor service claim or an account of current exhibit contents.
    """
    g=Batch()
    for o in w.scene.objects:
        if o.type=='LIGHT' and o.name.startswith('museum_area') and o.location.z<4.:
            o.data.color=(1.,.928,.825)
            if o.data.energy<20.:o.data.energy=24.
    for i in range(10):
        y=-9.454+1.371*i
        g.box('infill',0,y,3.867,6.647,1.018,.014)
        for s in (-1,1):
            g.rod('stair_cap',(2.431*s,y,3.866),(2.431*s,y,3.852),.109,.914,12)
            g.rod('whitebar',(2.431*s,y,3.834),(2.431*s,y,3.853),.073,1.,12)
            g.box('whitebar',0,y+.669+s*.123,3.918,6.19,.046,.097)
        # Diffuser. The shallow drop keeps it in view from the doorway.
        g.box('whitebar',0,y+.669,3.874,6.19,.234,.032)
    for s in (-1,1):
        g.box('infill',s*3.242,-3.135,3.791,.185,13.722,.149)
        g.box('whitebar',s*3.097,-3.135,3.819,.132,13.722,.049)
        # Sconces on the two square oak columns.
        x=3.374*s
        for y in (-2.893,2.811):
            g.box('brass_old',x,y,2.897,.147,.048,.323)
            for t in (-1,1):
                g.rod('brass_old',(x,y-.16,2.806),(x+t*.176,y-.076,3.073),.027,.617,8)
            g.frustum('lightcase',x,y-.127,2.815,.038,.067,3.047,.33,.137)
        # Carved foot at both ends of the free standing display screen.
        x=s*2.927
        for y in (-1.843,2.731):
            for h,r in ((.738,.376),(1.01,.284),(1.196,.196),(1.333,.246),(1.514,.183),(1.673,.142)):
                g.ball('rosewood',x,y,h,r,.162,r*.89,14,10)
                g.ring('plinth',(x,y-.137,h),r*.67,.016,16,(0,-1,0))
                g.ball('walnut_frame',x,y-.159,h,.08,.029,.066,8,5)
            g.box('bannister',x,y,3.596,.334,.259,.132)
        g.box('newel',x,.447,3.776,.364,4.913,.124)
        g.box('rosewood',x,.447,3.821,.453,5.022,.055)
        for k in range(16):
            g.box('panel_mark',x-.157*s,-1.666+.279*k,.998,.023,.214,.092)
    # The line of recessed lights above the motto.
    for i in range(5):
        x=1.161*(i-2)
        g.box('case_trim',x,3.188,3.632,.136,.171,.104)
        g.rod('bulb',(x,3.147,3.582),(x,3.147,3.564),.046,.891,10)
    for s in (-1,1):
        g.box('birch',2.284+s*.832,-3.438,1.347,.032,.821,.046)
    # Survey sources agree on two large galleries at level 2. Put the desk
    # in the setback, clear of the visitor crossing from either staircase.
    for ax,ay,bx,by in ((-2.987,3.516,-2.987,2.962),(-2.987,2.962,-2.201,2.151),
            (-2.201,2.151,2.201,2.151),(2.201,2.151,2.987,2.962),(2.987,2.962,2.987,3.516)):
        for z,d,h,k in ((.454,.458,.901,'case_trim'),(.931,.594,.097,'walnut'),
                        (.144,.489,.107,'walnut'),(.751,.472,.028,'brass_old')):
            g.beam(k,(ax,ay),(bx,by),H+z,d,h)
    for i in range(5):
        g.box('column_pine',(i-2)*.863,1.912,H+.455,.799,.028,.491)
        g.box('column_frame',(i-2)*.863,1.889,H+.455,.714,.031,.407)
    for t in range(4):
        g.box('newsprint',-1.637,2.143,H+.992+t*.023,.302,.219,.024,.07*t)
    for s in (-1,1):
        g.box('stair_plaster',s*5.965,3.939,H+2.253,5.342,.221,4.496)
        for i in (-1,0,1):
            q=Batch()
            panel(q,1.535,2.717,48+i+4*s)
            g.append(q,6.022*s+1.568*i,3.726,H+.141)
        g.box('walnut_frame',s*5.959,3.755,H+3.171,5.409,.351,.211)
        g.box('whitebar',s*5.959,3.621,H+3.037,5.067,.136,.057)
        g.box('walnut_frame',s*5.963,3.721,H+.147,5.445,.334,.291)
    # The central floor plate keeps the original height and openings.
    for x in (-6.194,-2.397,2.397,6.194):
        for y in (-8.273,-1.713,3.107):
            g.rod('newel',(x,y,8.867),(x,y,8.737),.203,.771,16)
            g.rod('lightcase',(x,y,8.756),(x,y,8.696),.158,.932,16)
    w.add('museum','vestibule',g,COL,MUSEUM)

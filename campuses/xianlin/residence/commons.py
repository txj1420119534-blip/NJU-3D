"""Student makerspace, northern civic objects and the Hongyu Road junction."""
from math import cos, sin, pi, tau
import numpy as np

from clearance import HUB, SHOPS, SQUARE, CHUANG
from components import Forecourt, canopy, circle, planting_ring, typeface
from mesh import Mesh, pose


def bamboo(m, x, y, foot):
    """Tapered culms with offset nodes, arched twigs and pointed leaves."""
    rng = np.random.default_rng(520)
    for rank in range(20):
        p = np.array([x+rng.uniform(-.6,.6), y+rng.uniform(-.57,.57), foot-.14])
        axis = np.array([rng.uniform(-.29,.29),rng.uniform(-.26,.23),1.])
        tall = rng.uniform(3.4,7.53)
        colour = ('tint_73713d','tint_807943','tint_666735')[rank%3]
        q = p+axis*tall
        m.tube(colour,p,q,.038,.012,6)
        for i in range(2,11):
            base = p+axis*(i*tall/11.)
            m.tube('tint_a19767',base,base+axis*.022,.04-i*.0021,n=6)
            if i<5:
                continue
            a = 2.39*i+rank
            side = np.array([cos(a),sin(a),0.])
            twig = side*rng.uniform(.41,.88)+[0,0,.53]
            m.tube(colour,base,base+twig,.011,.004,4)
            for j in range(11):
                leaf = base+twig*((j+1.)/11)
                b = a + (.73 if j%2 else -.73) + rng.uniform(-.55,.55)
                chord = rng.uniform(.24,.461)*np.array([cos(b),sin(b),rng.uniform(-.65,.31)])
                width = np.array([-sin(b)*.029,cos(b)*.029,.007])
                mid = leaf+chord*.42 + [0,0,.055]
                top = mid+[0,0,.022]
                hue = ('leaf_345224','leaf_4a6227','leaf_546d2c','leaf_6f8237')[j%4]
                m.poly(hue, [leaf,mid-width,top,mid+width,leaf+chord],
                       [[0,1,2],[0,2,3],[2,1,4],[2,4,3]],True)


def makers_sign(c):
    # Ground marker at right angles to the public stair, on the inner side
    # of the kerb. The letters are generated independently of the facade.
    x, y = 8.09,-22.07
    z = c.height(x,y)
    m = Mesh(pose(HUB,x,y,-90.),c.m.z0+z)
    m.tube('border',(0,0,-.42),(0,0,.137),3.078,n=64)
    m.tube('soil',(0,0,-.111),(0,0,.143),2.897,n=64)
    # Follow the surveyed ground trend through the circular kerb, not the
    # granite tablet. The ground falls to the west (local -Y) by about 4%.
    grade = (c.height(x+2.68,y)-c.height(x-2.68,y))/5.36
    m.verts = [(u,v,h+v*grade) for u,v,h in m.verts]
    for j in range(30):
        a = j*tau/30
        m.instance('low_green',2.36*cos(a),2.36*sin(a),.134+2.36*sin(a)*grade,
                   2*a,.37 if j%3 else .28)
        radius = 1.53+.21*sin(8*a)
        if abs(sin(a))>.36:
            m.instance('shrub_gloss' if j%4 else 'shrub_red',radius*cos(a),radius*sin(a),
                       .131+radius*sin(a)*grade,3*a,.27 if j%3 else .36)
    m.box('charcoal',0,0,.117,4.35,.529,.223)
    m.box('granite',0,0,.334,4.199,.342,1.928)
    for sign in (-1,1):
        m.box('bronze',2.143*sign,0,.317,.095,.413,1.96)
    m.box('bronze',0,0,2.26,4.473,.489,.066)
    for x0,z0,sz in ((-1.254,1.801,.397),(-1.55,1.49,.39),(-.952,1.493,.383),
                     (-1.174,1.199,.207)):
        circle(m,'brass_old',x0,-.247,z0,1.381*sz,1.381*sz,.091,n=4)
    for text,z0,w,h in [('南京大学科创之星',1.778,2.54,.281),
                        ('大学生众创空间',1.424,2.39,.283),
                        ('NANJING UNIVERSITY MAKER SPACE',1.111,2.49,.128)]:
        typeface(m,text,.634,-.208,z0,w,h,'brass_old',.049)
    return m


def makers(skin, site):
    c = Forecourt(skin,HUB,site.level['dining11'])
    m = c.m
    c.patch('plaza',-9.3,-25.21,9.76,-18.91)
    c.patch('plaza',-9.3,-18.91,11.26,-8.09)
    c.patch('paving',-9.3,-8.09,-6.15,-.05)
    # Riser detail follows the exact 24-step run already modelled in the library.
    for k in range(24):
        y = -8.29+8.31*k/24.
        z = -.07+4.04*(k+1)/24.
        m.box('granite',0,y+.046,z+.033,11.65,.034,.009)
        if 2<k<12 or 16<k<22:
            for j in range(13):
                t = (j+.21*k)*.47
                col = ('tint_316779','tint_786c48','tint_456851','tint_4a6572')[(j//4+k//7)%4]
                x = 2.68*cos(t)
                m.box(col,x,y-.012,z-.112,.127,.026,.066)
    for s in (-1,1):
        m.box('frame',s*5.995,-8.27,-.174,.119,.192,1.269)
        m.tube('alum',(s*5.995,-8.27,1.054),(s*5.995,.02,5.071),.05,n=12)
        m.tube('alum',(s*5.995,-8.46,1.054),(s*5.995,-8.25,1.054),.05,n=12)
    for y in (-3.3,-6.25):
        bamboo(m,7.47,y,c.height(7.47,y))
    m.instance('tree_camphor_high',-8.211,-8.32,c.height(-8.211,-8.32)-.03,.415,1.271)
    m.instance('tree_camphor_mid',8.008,-5.005,c.height(8.008,-5.005)-.02,2.652,.912)
    canopy(m,-8.211,-8.32,c.height(-8.211,-8.32),11.92,4.72,38)
    canopy(m,8.008,-5.005,c.height(8.008,-5.005),8.52,3.781,45)
    for j in range(8):
        x = -7.729-.138*j
        y = -8.845-.603*j
        m.instance('shrub_gloss',x,y,c.height(x,y)+.012,j*.759,1.123)
    for j in range(4):
        x = 6.785+j*.957
        z = c.height(x,-9.33)+.057
        m.sphere('stone',(x,-9.33,z+.321),(.361,.361,.336),14,8)
        m.tube('granite',(x,-9.33,z-.131),(x,-9.33,z+.111),.244,n=12)
    for j,k in enumerate(('ebike_1','bike_2','ebike_2')):
        x = 7.206+1.32*j
        c.cycle(k,x,-10.96,1.1+j*.175,.067)
    world = c.finish(.067)
    world.merge(makers_sign(c))
    return world


def shops(skin, site):
    # A low 2-window projecting shop occupies only the left side of the
    # west court. Keep a gap behind it at the existing centre doors.
    c = Forecourt(skin,SHOPS,site.level['res24'])
    m = c.m
    c.patch('plaza',-10.68,-19.88,10.41,-.025)
    # West-facing stair core and grocery shop shown on the north return.
    m.box('stone_b6a291',18.423,-10.078,3.57,9.795,.702,18.217)
    m.box('stone_b6a291',-17.651,-10.007,3.57,11.15,.671,18.219)
    for x,k in ((-17.661,-10.458),(18.424,-10.496)):
        m.box('alum',x,k,21.748,10.07,.211,.138)
        for j in range(4):
            m.box('grit_aa9184',x,k+.049,6.966+3.389*j,9.691,.033,.022)
    # The campus directory confirms 教育超市 in the 24 block. Typeset only
    # the category from the map, without a vendor logo or advertising.
    m.box('tint_7eafb6',-16.844,-11.519,2.892,12.707,.445,1.042)
    m.box('frame',-16.83,-11.368,3.929,12.754,.877,.113)
    typeface(m,'教育超市',-16.85,-11.842,3.407,5.225,.694,'navy',.136)
    for j in range(4):
        x = -21.5+3.053*j
        m.bar('cloth_844b44',(x,-13.17,2.171),(x,-11.436,2.934),3.011,.104)
        m.box('paper',x,-13.209,2.093,3.024,.058,.115)
        m.box('glass_green',x,-11.073,.024,2.957,.044,2.903)
        m.box('alum',x,-11.146,1.356,2.978,.086,.045)
        m.box('alum',x,-11.176,.136,.051,.062,2.776)
    for j in range(4):
        x = 10.42+(j-3)*5.21
        for i in range(5):
            h0 = 4.06+3.39*i
            m.box('silt',x-2.62,-.278,h0-.25,5.229,.541,.49)
            m.box('tint_845149',x-2.07+(1 if (i+j)%2 else -1)*.507,-.295,
                  h0+.15,1.068,.592,3.023)
            m.box('alum',x-2.57,-.647,h0+1.126,5.239,.053,.056)
            for k in range(12):
                u=x-(k+.5)*5.146/12.
                m.box('alum',u,-.64,h0+.094,.024,.026,1.037)
    # Paired open pedestrian arches, with the existing interior farther back.
    m.box('stone_7f756e',4.385,-.964,3.136,9.217,2.32,1.085)
    for x in (.06,4.36,8.665):
        m.box('stone_797275',x,-.898,-.143,.496,2.122,3.41)
    mid, y = -5.463,-9.375
    m.box('shale',mid,y+1.892,-.156,8.91,3.77,3.321)
    m.box('joint',mid,y+1.883,3.16,8.977,3.87,.115)
    m.box('cement',mid,y+1.875,3.258,8.952,3.79,.066)
    for k in range(8):
        m.box('flint',mid,y-.003,.336+.349*k,8.88,.052,.012)
    for x in (mid-2.11,mid+2.11):
        m.box('frame',x,y-.06,.299,3.56,.137,1.661)
        m.box('ice',x,y-.151,.371,3.434,.091,1.521)
        m.box('blind',x,y-.218,.432,3.351,.065,1.439)
        m.box('steel',x,y-.27,.369,.046,.046,1.492)
        m.box('steel',x,y-.266,1.094,3.417,.035,.043)
        m.box('stone',x,y-.14,.291,3.61,.407,.075)
        m.box('cloth_774e53',x,y-.67,1.98,3.897,1.367,.195)
        m.bar('cloth_825b61',(x,y-1.37,2.178),(x,y-.028,2.691),3.866,.078)
        for s in (-1,1):
            m.bar('dark',(x+s*1.897,y-1.34,2.126),(x+s*1.897,y-.121,1.681),.053)
        for i in range(11):
            m.box('cloth_703e4b',x+(i-5)*.352,y-1.361,1.97,.35,.048,.085)
    for i in range(5):
        x = 1.189+.92*i
        m.box('steel',x,-7.339,-.21,.092,.128,.892)
        m.tube('post',(x,-7.328,.65),(x+.59,-7.328,.65),.043,n=10)
        m.box('steel',x+.59,-7.339,-.21,.082,.125,.892)
    for j in range(5):
        x = -10.96-.928*j
        y = -15.193-.37*sin(j)
        z = c.height(x,y)
        if np.isfinite(z):
            c.cycle(('bike_1','ebike_1','bike_2')[j%3],x,y,1.18+.123*j,0.)
    # Typical lighting column with a double shade and vertical cage.
    x,y=-4.27,-14.994
    z=c.height(x,y)+.07
    m.box('steel',x,y,z-.178,.411,.411,1.536)
    for a in (.25,.75,1.25,1.75):
        u,v = x+.171*cos(pi*a), y+.171*sin(pi*a)
        m.tube('alum',(u,v,z+1.331),(u,v,z+4.17),.025)
    m.tube('bulb',(x,y,z+3.645),(x,y,z+4.051),.163,n=10)
    for k in range(2):
        m.box('post',x,y,z+4.01+k*.265,.973,.808,.07)
        m.box('steel',x,y,z+4.076+k*.265,.886,.733,.035)
    return c.finish(.071)


def bronze(m):
    """Original low-relief study of a figure passing through an open door."""
    tone='bronze'
    def loft(levels,n=10):
        pts=[]
        for x,y,z,a,b in levels:
            for j in range(n):
                pts.append((x+a*cos(tau*j/n),y+b*sin(tau*j/n),z))
        faces=[list(range(n))[::-1]]
        for k in range(len(levels)-1):
            for j in range(n):
                i=k*n+j
                nxt=k*n+(j+1)%n
                faces.append([i,nxt,nxt+n,i+n])
        faces.append(list(range(len(pts)-n,len(pts))))
        m.poly(tone,pts,faces,True)
    for s in (-1,1):
        ankle=s*.636
        y=-.17-s*.221
        loft([(ankle,y-.089,.445,.128,.245),(ankle,y-.093,.526,.135,.245),
              (ankle,y,.639,.092,.113),(ankle*.888,y,.868,.129,.143),
              (ankle*.788,y-.083,1.139,.104,.129),
              (ankle*.46,-.134-s*.13,1.446,.182,.213),(.126*s,-.121,1.54,.163,.161)])
        m.tube(tone,(s*.224,-.125,2.051),(s*.55,.003,1.946),.136,.081,12)
        m.tube(tone,(s*.539,.003,1.939),(s*.871,.012,1.91),.094,.056,12)
        m.sphere(tone,(s*.883,.02,1.927),(.068,.059,.108))
    loft([(-.038,-.126,1.398,.311,.207),(-.028,-.122,1.555,.246,.189),
          (-.02,-.128,1.727,.19,.171),(.003,-.168,1.927,.296,.201),
          (.009,-.139,2.063,.327,.172),(.024,-.154,2.146,.126,.115),
          (.034,-.183,2.228,.094,.093)],14)
    loft([(.045,-.251,2.186,.059,.086),(.053,-.24,2.258,.122,.132),
          (.064,-.226,2.374,.131,.141),(.057,-.207,2.453,.124,.124),
          (.063,-.21,2.53,.064,.082)],12)
    m.sphere(tone,(.092,-.36,2.304),(.028,.04,.053),6,5)
    for i in range(3):
        z=1.519+.084*i
        m.tube(tone,(-.214,-.218,z),(.19,-.293,z+.115),.033,.02,8)


def chuang(skin, site):
    # The OSM sculpture node is outside the survey's class-filtered vector
    # export. Its registered location is carried by clearance.CHUANG.
    c = Forecourt(skin,SQUARE,0.)
    for j in range(8):
        for i in range(5):
            x,y=2.29+1.317*j,-4.745+1.36*i
            c.patch('paving_light' if (j+i)%4 else 'paving',x,y,x+1.279,y+1.323)
    planting_ring(c.m,4.64,1.497,c.height(4.64,1.497)+.131,.685,'tree_camphor_mid',.677,81)
    for i in range(9):
        x = 5.39+.851*i
        y = -4.016+.46*sin(i*1.94)
        c.m.instance('shrub_gloss' if i%2 else 'shrub',x,y,c.height(x,y)+.012,.137*i,1.631)
    c.m.instance('tree_camphor_mid',11.985,-2.391,c.height(11.985,-2.391),1.14,.91)
    world = c.finish(.049)
    floor = float(skin.height(*CHUANG[:2]))+.061
    m = Mesh(CHUANG,floor)
    m.box('dark',0,0,-.214,3.354,1.656,.329)
    m.box('charcoal',0,0,.113,3.026,1.439,.302)
    m.box('steel',0,0,.407,3.055,1.464,.044)
    typeface(m,'闯',0,-.758,.278,.212,.187,'brass_old',.047,True)
    for s in (-1,1):
        m.box('alum',s*1.039,.062,.442,.271,.321,2.62)
        m.box('steel',s*1.039,.061,.424,.309,.351,.064)
    m.box('alum',0,.061,3.057,2.349,.327,.301)
    bronze(m)
    world.merge(m)
    return world

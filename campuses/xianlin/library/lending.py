"""Second-floor lending hall at the east end of the public lobby.

Follow the gridded 2F / 3F plans and two reciprocal 2009 views. The instruments
and cabinetry are inferred; neither the published plans nor the photos give
joinery specifications. East is positive local X.
"""
from math import pi, cos, sin, tau
from random import Random
from mathutils import Vector
import bpy
from detailing import tube, rounded
from model import Batch, collection, place, MATERIALS
from observation import COLS, ROWS, WEST_FACE, EAST_WALL, SOUTH_FASCIA, NORTH_FASCIA
from plan import xyz, AZ
from surface import finish, tone

HALL = 'Du Xia | Lending hall'
SERVICES = 'Du Xia | Gallery lighting'
Z = 4.8


def polish():
    for key, rough, metal, coat in (
            ('tile', .081, .13, .22), ('black', .086, .17, .30), ('vein', .154, .01, .16),
            ('carpet', .37, .10, .04), ('clear', .069, .44, .1)):
        material = MATERIALS[key]
        material.roughness, material.metallic = rough, metal
        node = material.node_tree.nodes['Principled BSDF']
        node.inputs['Roughness'].default_value = rough
        node.inputs['Metallic'].default_value = metal
        node.inputs['Coat Weight'].default_value = coat
        node.inputs['Coat Roughness'].default_value = rough
    # Limit the specular lobe of broad, hidden fill panels. The visible
    # downlight dots and the actual windows remain on the polished stone.
    for lamp in collection('XL_Library_Lamps').objects:
        if lamp.name.startswith('xl_dx_shelf'):
            lamp.data.energy = 367.
        if lamp.name.startswith('xl_dx_reading_strip') and 12.4 < lamp.location.z < 13.4:
            lamp.data.energy *= .7
    # Paired dark and light calcite veins. Mild lateral shear makes a
    # continuous grain up the height of each cylindrical cut.
    tree = MATERIALS['vein'].node_tree
    scale = next(n for n in tree.nodes if n.type == 'VECT_MATH')
    scale.inputs[1].default_value = (1.05,.83,2.91)
    coord = tree.nodes.new('ShaderNodeVectorRotate')
    coord.rotation_type = 'Y_AXIS'
    coord.inputs['Angle'].default_value = -.772
    coord.location = -1810, 40
    tree.links.new(scale.inputs[0].links[0].from_socket, coord.inputs['Vector'])
    tree.links.new(coord.outputs['Vector'],scale.inputs[0])
    ramp = next(n for n in tree.nodes if n.type == 'VALTORGB').color_ramp
    for pos,col in ((.35,'b8b8b6'),(.369,'8d8d87'),(.38,'ada59d'),(.411,'cfcbbf'),(.478,'e3dfd6')):
        ramp.elements.new(pos).color = tone(col)
    finish('console', '17181a', .068, .16, .14, 20.)
    finish('perforation', '161918', .79)
    finish('frame', '5e6667', .31, .55)
    finish('mulch', '564d44', .98, .01, .34, 67.)
    finish('terrazzo', 'dedcd0', .26, .02, .14, 9.)
    finish('suede', 'd95c21', .68, .015, .18, 84.)
    finish('announcement', '2a608f', .32, .12, .09, 15., lamp=.51)


def shell(visitors=False):
    g = Batch()
    for x in COLS:
        for y in ROWS:
            for i in range(6):
                g.post('vein', x,y,Z+1.415*i,.521,1.412,44)
            for z,r,h in ((0,.601,.061),(.061,.556,.049),(8.386,.547,.091)):
                g.post('vein', x,y,Z+z,r,h,42)
        g.box('white',x,8.8,6.69,.813,.834,3.78)
        g.box('sill',x,8.8,4.864,.835,.859,.128)
        g.box('frame',x,9.229,6.424,.426,.026,.49)
        g.box('ivory',x,9.244,6.424,.369,.011,.433)
    # Inlaid dark stone, deliberately interrupted in alternate rows.
    for i in range(12):
        x = 6.45+i*3.1
        for j in range(8):
            y = 8.17+j*2.936+(1.47 if i%2 else 0.)
            if x > 38.1 or y > 30.3 or (y > 23.4 and x < 8.):
                continue
            g.box('console',x,y,Z+.0019,.13,2.04,.0038)
    for i in range(11):
        x = .26+i*1.65
        for j in range(3):
            g.box('sill', x,2.11+j*2.29,Z+.001,.01,2.29,.002)
    # Display vitrines flanking the open hall, away from the 8 m through-route.
    for y in (9.96,25.64):
        for x in (28.32,30.82,33.32):
            g.box('console',x,y,Z+.452,1.05,1.05,.904)
            g.box('clear',x,y,Z+1.099,1.036,1.036,.392)
            for sign in (-1,1):
                g.box('shade',x+.527*sign,y,Z+.452,.014,.61,.631)
                g.box('silver',x,y+.519*sign,Z+1.288,1.041,.011,.011)
                g.box('silver',x+.519*sign,y,Z+1.288,.011,1.041,.011)
            for j in range(3):
                u=x+.298*(j-1)
                g.box(('paper','flax','cover')[j],u,y-.067,5.523+.204,.24,.392,.045,-.073)
                g.box('slip',u,y+.282,5.718,.213,.084,.019,-.043)
    g.finish('lending_columns',HALL)
    for x,y in ((34.51,9.89),(35.92,9.79),(35.16,9.86),(35.2,24.89),
                (25.7,26.91),(12.48,29.19),(41.49,26.86),(-8.6,-7.),(2.53,2.3)):
        if visitors and x<0:
            x,y=-13.56,-7.82
        ob = place(HALL,'palm',x,y,Z, x*.88)
        if y<10 and x>30:
            ob.scale = (.53,.53,.62)


def gallery():
    g = Batch()
    # The 2F desk sits against the long east wall. The south and north
    # mezzanine fascias are parallel and visible in reciprocal photographs.
    for y,side,lo,hi in ((SOUTH_FASCIA,1,3.78,43.95),(NORTH_FASCIA,-1,22.06,43.95)):
        w = hi-lo
        for z,h,d in ((8.66,.62,.33),(9.414,.888,.206)):
            g.box('white',(lo+hi)/2,y,z,w,d,h)
        g.box('sill',(lo+hi)/2,y,8.93,w,.284,.052)
        g.box('clear',(lo+hi)/2,y,10.147,w,.028,.636)
        g.box('silver',(lo+hi)/2,y,10.485,w,.083,.052)
        for j in range(round(w/1.48)+1):
            x = lo+w*j/round(w/1.48)
            g.post('silver',x,y,9.826,.019,.644,10)
        for x in (6.42,13.91,22.45,30.94,39.45):
            if x-1<lo:
                continue
            for k in range(-2,3):
                u = x+k*.386
                tube(g,'frame',(u,y+.133*side,8.724),(u,y+.187*side,8.724),.087,14)
                tube(g,'perforation',(u,y+.184*side,8.724),(u,y+.194*side,8.724),.066,14)
    # Deep plenum, reflective black cladding and a blank display by the stair.
    g.box('console',18.174,30.95,6.691,8.283,1.49,3.782)
    g.box('black',20.47,30.172,7.273,3.061,.127,1.651)
    g.box('announcement',20.47,30.1,7.273,2.899,.033,1.484)
    for x in (14.61,15.8,16.99,18.18):
        g.box('frame',x,30.189,6.69,.011,.061,3.769)
    g.box('walnut',18.174,30.866,10.976,8.25,.383,4.622)
    for j in range(5):
        g.box('shadowline',18.17,30.668,8.989+j*.989,8.25,.019,.026)
    # Tracks over the gallery stacks, visible from the 3F gallery.
    for i in range(12):
        x = 23.99+i*1.654
        g.box('white',x,1.56,13.341,1.466,13.42,.123)
        g.box('shade',x-.83,1.56,13.31,.172,13.42,.121)
        for j in range(6):
            g.box('strip',x-.83,-4.17+j*2.13,13.246,.147,1.39,.022)
    area('gallery',(33.2,2.5,13.12),1402.,(18.94,10.6),(.89,.965,1.))
    # Components above both corners of the staff room, with a return wall.
    g.box('white',43.87,19.59,9.122,.356,21.63,1.549)
    g.box('clear',43.87,19.59,10.149,.028,21.63,.637)
    g.box('silver',43.87,19.59,10.485,.083,21.63,.052)
    for j in range(15):
        g.post('silver',43.87,8.8+1.527*j,9.826,.019,.645,10)
    # L-shaped open railing follows the edge of the third-floor plate.
    g.box('white',4.069,10.496,9.078,.314,3.095,1.247)
    g.finish('lending_gallery',HALL)
    # The south wing extends under and behind the third-floor gallery.
    # Keep tables clear of the longitudinal route through the hall.
    for j in range(11):
        x=24.84+j*1.652
        for y in (-3.18,1.36):
            place(HALL,'stack'+str(j%5),x,y,9.3,0.)
    for j,x in enumerate((27.6,30.62,33.34,36.26,39.34,42.34)):
        place(HALL,'bench_round',x,6.946,9.30,pi if j%2 else 0.)


def counter():
    rng = Random(20091012)
    g = Batch()
    # A 17.5 m return desk according to the plan and the 2009 rear view.
    x, y0, y1 = WEST_FACE, 8.52, 26.08
    for left,right,a,b in ((x,40.24,y0,y1),(40.24,41.03,y0,9.015),(40.24,41.03,25.585,y1)):
        g.box('console',(left+right)/2,(a+b)/2,5.665,right-left,b-a,.13)
        g.box('console',left+.133,(a+b)/2,5.216,.18,b-a,.832)
    g.box('console',40.295,y0+.109,5.201,1.455,.159,.845)
    g.box('console',40.295,y1-.109,5.201,1.455,.159,.845)
    g.box('shade',x+.061,17.291,4.883,.047,17.458,.166)
    g.box('silver',x+.035,17.291,4.957,.016,17.425,.026)
    # Relief veneer varies by board. All offsets stay on the staff side.
    g.box('walnut', EAST_WALL,17.43,9.04,.289,18.266,8.48)
    for j in range(27):
        y=8.44
        while y<26.316:
            w=min(rng.uniform(1.41,5.63),26.36-y)
            depth=rng.uniform(.044,.246)
            g.box(rng.choice(('walnut','walnut','walnut','oak')),
                  43.177-depth/2,y+w/2,Z+.166+j*.311,depth,w-.011,.297)
            y+=w
    g.box('console',43.004,17.4,4.972,.354,18.11,.344)
    for j in range(4):
        x=39.993
        y=11.367+j*3.961
        g.box('slip',x-.366,y-.629,5.77,.278,.392,.071,.092)
        g.box('frame',x,y,5.74,.229,.411,.018)
        g.box('frame',x,y,5.918,.053,.074,.362)
        g.box('latex',x,y,6.055,.065,.527,.324)
        g.box('monitor',x+.034,y,6.055,.009,.501,.283)
        for k in range(6):
            g.box('shade',x+.086+k*.022,y,5.753,.018,.432,.037)
        for s in (-1,1):
            g.box('frame',40.182,y+s*.61,5.193,.374,.026,.686)
            g.box('silver',39.741,y+s*.909,5.528,.031,.148,.083)
            g.box('console',40.007,y+s*.605,5.743,.244,.248,.022)
            g.box('blueboard',40.007,y+s*.605,5.756,.142,.167,.009)
        for k in range(3):
            g.box('paper',39.665,y+.844,5.756+k*.049,.251,.299,.044,.13)
            g.box('bound',39.665,y+.844,5.78+k*.049,.26,.309,.007,.13)
        # Staff-side power rails, narrow storage trolleys and orange task chairs.
        g.box('frame',40.162,y,5.461,.118,2.04,.214)
        g.box('paper',40.226,y+.292,5.454,.016,.231,.073)
        g.box('sill',40.635,y-.839,5.178,.532,.476,.627)
        for k in range(3):
            g.box('foilboard',40.913,y-.839,4.992+.196*k,.033,.454,.178)
            g.box('shade',40.935,y-.839,5.031+.196*k,.025,.204,.022)
        chair(41.07+rng.uniform(-.11,.14),y+.092)
        for k in range(3):
            g.box('terrazzo',42.814,y,4.852+k*.357,.409,2.113,.028)
        for k in range(4):
            g.box('terrazzo',42.814,y-.992+k*.661,5.207,.409,.027,.72)
            if k<3:
                g.box('paper',42.814,y-.689+k*.661,4.984,.27,.397,.231)
    g.finish('service_counter',HALL)


def chair(x,y):
    place(HALL,'task_chair', x, y, Z, .207*sin(y*1.72))


def chair_mesh():
    g=Batch()
    g.post('silver',0,0,.11,.042,.307,14)
    rounded(g,'suede',0,0,.419,.521,.548,.084,.103)
    rounded(g,'shade',.23,0,.479,.086,.519,.39,.042)
    g.box('suede',.182,0,.678,.048,.454,.307)
    for d in (-1,1):
        tube(g,'frame',(.122,d*.24,.443),(.161,d*.24,.677),.019)
        rounded(g,'latex',-.044,d*.24,.669,.398,.063,.052,.029)
    for i in range(5):
        a=tau*i/5
        p=(.295*cos(a),.295*sin(a),.078)
        tube(g,'silver',(0,0,.173),p,.023)
        g.post('latex',p[0],p[1],.004,.046,.081,12)
    g.finish('task_chair')


def area(name, p, watts, span, colour=(.984,.957,.915), ray=(0.,0.,-1.)):
    lamp = bpy.data.lights.new('xl_dx_area_'+name,'AREA')
    lamp.energy = watts
    lamp.color = colour
    lamp.specular_factor = .065
    lamp.shape = 'RECTANGLE'
    lamp.size,lamp.size_y = span
    ob = bpy.data.objects.new(lamp.name,lamp)
    ob.location = xyz(*p)
    ob.visible_glossy = False
    ob.rotation_euler = Vector(ray).to_track_quat('-Z','Y').to_euler()
    ob.rotation_euler.z += AZ
    collection('XL_Library_Lamps').objects.link(ob)


def ceiling():
    g = Batch()
    for i in range(19):
        x = 5.13+i*2.076
        ylo = 8.44 if i > 2 else 8.71
        yhi = 30.39 if i > 2 else 23.4+i*2.32
        h = yhi-ylo
        g.box('white',x,ylo+h/2,13.359,2.009,h,.178)
        g.box('shadowline',x-.987,ylo+h/2,13.309,.151,h,.109)
        for j in range(9):
            y = 9.47+j*2.341
            if y>yhi-.49:
                continue
            for dy in ((-.21,.21) if (i+j)%3!=0 else (0.,)):
                g.post('white',x-1.034,y+dy,13.033,.091,.277,14)
                g.post('silver',x-1.034,y+dy,13.031,.093,.019,14)
                g.post('light',x-1.034,y+dy,13.023,.081,.016,14)
        for y in (11.6,22.16):
            g.post('ivory',x+.478,y,13.221,.073,.068,12)
    for x in (6.12,14.69,23.26,31.83,40.4):
        area('vault',(x,18.4,12.933),566.,(7.21,16.))
    for x in (3.85,21.56,40.21):
        area('crossing',(x,3.96,8.197),480.,(10.6,5.96),(.89,.954,1.))
    area('woodwash',(41.85,17.18,12.824),320.,(1.51,15.2),(1.,.862,.736),(.486,0.,-1.))
    area('reading',(-38.79,51.2,12.993),205.,(7.21,5.9),(.91,.955,1.))
    # Pale aisle ceiling below the gallery and paired LED slots.
    for i in range(18):
        x = -9.52+i*2.102
        g.box('white',x,4.46,8.652,2.042,8.432,.096)
        g.box('shade',x-1.025,4.46,8.638,.086,8.432,.086)
        for k in range(3):
            g.box('strip',x-.414,1.811+2.546*k,8.593,.173,1.771,.027)
    g.finish('lending_ceiling',SERVICES)


def admissions(visitors=False):
    g = Batch()
    for x in (-8.38,-7.218,-6.095,-3.405,-2.26,-1.12,.026):
        g.box('charcoal',x,-3.11,Z+.442,.223,1.31,.88)
        g.box('silver',x,-3.11,Z+.946,.25,1.42,.13)
        g.box('led',x,-3.614,Z+1.024,.166,.22,.025)
    if visitors:
        g.v=[(x,y+3,z) for x,y,z in g.v]
    g.finish('lending_admissions', HALL)


def build(visitors=False):
    import stacks
    finish('shadowline','24252a',.49,.21)
    polish()
    shell(visitors)
    chair_mesh()
    counter()
    gallery()
    ceiling()
    admissions(visitors)
    stacks.guide()

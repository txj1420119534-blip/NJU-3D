"""Second feature pass. The doors, structural grid, decks and camera path stay fixed."""
from math import atan2, cos, sin, pi, tau
from random import Random
import bpy
from mathutils import Vector
from model import Batch, MATERIALS, TEMPLATES
from surface import finish, tone
from skin import edge
from plan import CS, A, B, LEVEL, AZ, xyz, sw

LOBBY='Du Xia | Desk details'
FABRIC='Du Xia | Textiles and millwork'
HARDWARE='Du Xia | Curtain fittings'


def tube(g,mat,p,q,r,n=8):
    a,b=Vector(p),Vector(q)
    direction=(b-a).normalized()
    u=direction.orthogonal().normalized()*r
    v=direction.cross(u)
    section=[u*cos(i*tau/n)+v*sin(i*tau/n) for i in range(n)]
    g.solid(mat,[tuple(a+t) for t in section],[tuple(b+t) for t in section])


def rounded(g,mat,x,y,z,w,d,h,radius,n=4):
    base=[]
    for i in range(4):
        a=i*pi/2
        u=x+(w/2-radius)*(1 if i in (0,3) else -1)
        v=y+(d/2-radius)*(1 if i<2 else -1)
        for j in range(n+1):
            t=a+j*pi/(2*n)
            base.append((u+radius*cos(t),v+radius*sin(t),z))
    g.solid(mat,base,[(i,j,z+h) for i,j,_ in base])


def finishes():
    finish('frost','cadbdb',.49,.0,.11,16.,.285)
    finish('anodized','818994',.27,.56,.084,29.)
    finish('shade','293538',.246,.71,.17,18.)
    finish('linen','c45224',.63,.0,.195,48.)
    finish('stitch','9f3b1b',.58,.0,.18,63.)
    finish('latex','303639',.521,.08,.104,66.)
    finish('blueboard','256995',.38,.024,.16,29.)
    finish('monitor','496cbd',.35,0,0,1,0,.39)
    finish('slip','e4dcbe',.524,0,.16,31.)
    finish('diffuser','fff3d8',.32,0.,0.,1,0.,3.34)
    # Slender metal vanes reflect bright lateral light, rough mullions keep it broad.
    for key,c,rough,metal in (('fin','7d838b',.301,.45),('silver','a0a6a7',.266,.53),
                              ('foil','656d76',.331,.41)):
        m=MATERIALS[key]
        rgb=tone(c)
        m.diffuse_color=rgb
        m.roughness,m.metallic=rough,metal
        bs=m.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value=rgb
        bs.inputs['Roughness'].default_value=rough
        bs.inputs['Metallic'].default_value=metal
    for key,val in (('window',.716),('clear',.922),('slit',.583)):
        m=MATERIALS[key]
        m.diffuse_color[3]=1-val
        tree=m.node_tree
        bs=tree.nodes['Principled BSDF']
        mix=tree.nodes['Mix Shader']
        # Each pane is a thin closed solid. Let normal rays see the lit rooms,
        # increase reflections towards grazing angles, and vary gloss gently.
        # A two-sided pane must not undergo total internal reflection on the
        # second *straight-through* ray. The view-angle term is symmetric.
        angle=tree.nodes.new('ShaderNodeLayerWeight')
        angle.location=(-858,476)
        angle.inputs[0].default_value=.5
        phase=tree.nodes.new('ShaderNodeMath')
        phase.location=(-557,475)
        phase.operation='POWER'
        phase.inputs[1].default_value=3.8
        tree.links.new(angle.outputs['Facing'],phase.inputs[0])
        weight=tree.nodes.new('ShaderNodeMath')
        weight.location=(-257,472)
        weight.operation='MULTIPLY_ADD'
        weight.inputs[1].default_value=-.45
        weight.inputs[2].default_value=val
        tree.links.new(phase.outputs[0],weight.inputs[0])
        tree.links.new(weight.outputs[0],mix.inputs[0])
        mix.inputs[0].default_value=val
        uv=tree.nodes.new('ShaderNodeTexCoord')
        uv.location=(-1070,-268)
        noise=tree.nodes.new('ShaderNodeTexNoise')
        noise.location=(-780,-265)
        noise.inputs['Scale'].default_value=2.31
        noise.inputs['Detail'].default_value=4.
        rough=tree.nodes.new('ShaderNodeMath')
        rough.location=(-450,-259)
        rough.operation='MULTIPLY_ADD'
        rough.inputs[1].default_value=.11
        rough.inputs[2].default_value=.019
        tree.links.new(uv.outputs['Object'],noise.inputs['Vector'])
        tree.links.new(noise.outputs[0],rough.inputs[0])
        tree.links.new(rough.outputs[0],bs.inputs['Roughness'])
    for key,val in (('light',7.4),('strip',5.3)):
        MATERIALS[key].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=val


def evening():
    # Stand-alone library retains a normal day rig. Link this additional
    # collection together with the base Lamps for the lakeside twilight shot.
    collection=bpy.data.collections.new('XL_Library_Dusk')
    collection.use_fake_user=True
    for src in bpy.data.collections['XL_Library_Lamps'].objects:
        if not src.name.startswith(('xl_dx_window','xl_dx_reading','xl_dx_atrium','xl_dx_portico')):
            continue
        lamp=src.data.copy()
        lamp.energy*=2.15 if 'window' in src.name else 1.66
        lamp.color=(1.,.908,.791)
        ob=bpy.data.objects.new('xl_dx_twilight_'+src.name[6:],lamp)
        collection.objects.link(ob)
        ob.location=src.location
        ob.rotation_euler=src.rotation_euler
    # Wash the high portal and lower vestibule. Lights have no visibility in
    # the daytime assembly unless the additional Dusk collection is linked.
    for key,site,direction,size,power in (
        ('soffit',(-4.9,-7.74,15.1),(0,.46,-.78),(19.,2.86),3660.),
        ('reveal',(-4.8,-9.1,12.26),(0,.8,.49),(16.7,1.82),2620.),
        ('threshold',(-4.72,-8.21,8.71),(0,-.35,-.94),(8.2,2.63),1100.)):
        data=bpy.data.lights.new('xl_dx_twilight_'+key,'AREA')
        data.energy=power
        data.color=(1.,.895,.689)
        data.shape='RECTANGLE'
        data.size,data.size_y=size
        ob=bpy.data.objects.new(data.name,data)
        collection.objects.link(ob)
        ob.location=xyz(*site)
        ob.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
        ob.rotation_euler.z+=AZ


def veil():
    g=Batch()
    for i,(z,t) in enumerate(zip(LEVEL,LEVEL[1:])):
        # Cassettes on both sides of the west bridge, visible at the side entry.
        for path,side in ((A,1),(B,-1)):
            for a,b in zip(path,path[1:]):
                if max(a[0],b[0])>-58.72:
                    continue
                yaw=atan2(b[1]-a[1],b[0]-a[0])
                count=max(1,round((b[0]-a[0])/.39))
                for j in range(count):
                    x=a[0]+(b[0]-a[0])*j/count
                    y=a[1]+(b[1]-a[1])*j/count
                    g.box('fin',x,y-side*.225,(z+t)/2,.086,.47,t-z,yaw)
                    g.box('silver',x,y-side*.45,(z+t)/2,.10,.038,t-z-.02,yaw)
        # Behind the south fins, pale ceiling blades terminate at black reveal
        # joints. Set strips back from the glass so they read as room light.
        for path in (CS,sw(t)):
            soffit=edge(path,.88)
            light=edge(path,1.145)
            for j,(a,b) in enumerate(zip(soffit,soffit[1:])):
                if a[0]<0 and (a[0]>-18. or (not i and a[0]>-22.5)):
                    continue
                g.line('ivory',(*a,t-.447),(*b,t-.447),1.31,.081)
                if j%11<8:
                    g.line('strip',(*light[j],t-.507),(*light[j+1],t-.507),.11,.043)
                if j%4==2:
                    g.line('shade',(*a,t-.489),(*b,t-.489),.21,.013)
        # The east wing has recessed metal blinds and some back-lit rooms.
        for y in (-13.8,-6.2,3.1,38.5,60.7,69.2):
            for j in range(5):
                g.box('slip',62.11,y+j*.46,t-.87-j*.026,.028,.422,.953+j*.047)
            g.box('strip',61.86,y+.92,t-.47,.109,2.5,.071)
    # Small glass spiders and pressure pads along the projecting glazed canopy.
    for z in (7.55,9.78,12.07,14.43):
        f=(z-4.8)/11.6
        l,r,y=-16.6-2*f,7.6+f,-10.48-.21*f
        for j in range(1,18):
            x=l+(r-l)*j/18+.041
            for dx,dz in ((-.109,.091),(.109,.091),(-.109,-.091),(.109,-.091)):
                if z<8 and dz<0 and 6<=j<=12:
                    continue
                tube(g,'anodized',(x,y-.113,z),(x+dx,y-.074,z+dz),.012,6)
                tube(g,'silver',(x+dx,y-.091,z+dz),(x+dx,y-.032,z+dz),.029,9)
    for i in range(8):
        for j in range(3):
            x=-14.32+i*2.7
            y=-9.79+j*1.53
            g.post('shade',x,y,15.602,.134,.127,14)
            g.post('diffuser',x,y,15.594,.091,.013,12)
            if j==0:
                g.box('anodized',x,y+.087,15.559,.049,.049,.428)
    # Fixed leaves either side of the central opening. Hinges, pivots,
    # surface-mounted pull handles and paired caution strips.
    for sign in (-1,1):
        for offset in (1.68,3.12):
            x=-4.75+sign*offset
            for height in (5.46,6.15):
                tube(g,'silver',(x-sign*.59,-10.593,height),
                     (x-sign*.59,-10.475,height),.024,10)
            for height in (5.02,6.94):
                g.box('silver',x+sign*.621,-10.537,height,.108,.077,.197)
            for height in (5.92,5.99):
                g.box('frost',x,-10.489,height,1.34,.004,.043)
        x=-4.75+sign*.949
        for y in (-10.386,-9.54):
            g.post('silver',x,y,4.79,.045,.192,12)
            g.post('silver',x,y,7.21,.045,.214,12)
        for z in (5.92,5.99):
            g.box('frost',x,-9.944,z,.021,.89,.042)
    for i in range(33):
        g.box('latex',-4.71,-10.70+i*.036,4.828,7.94,.021,.009)
    g.finish('veil_fittings',HARDWARE)


def conductor(film=False,visitors=False):
    g=Batch()
    rng=Random(9224)
    # Service desk. Backlit toe recess, brass desk numbers, document readers,
    # work trays, casters and brushed posts under the red chairs.
    z=4.80
    if not film:
        g.box('shade',26.4,13.627,z+.063,26.28,.036,.126)
        g.box('diffuser',26.4,13.607,z+.105,26.24,.017,.009)
    for i in range(0 if film else 8):
        x=15.4+i*3.12
        a=x+.458
        g.box('shade',a,13.943,z+1.025,.209,.245,.079)
        g.box('monitor',a,13.943,z+1.068,.154,.188,.008)
        for j in range(4):
            g.box('aqua',a,13.909+j*.024,z+1.073,.068-.003*j,.01,.005)
        g.box('silver',x,14.713,z+1.,.527,.18,.022)
        for j in range(7):
            g.box('latex',x,14.642+j*.021,z+1.017,.479,.014,.013)
        for side in (-1,1):
            g.box('anodized',x+.195*side,15.77,z+.562,.036,.296,.039)
            g.box('latex',x+.228*side,15.74,z+.666,.062,.376,.041)
            g.post('silver',x+.222*side,15.76,z+.502,.017,.152,9)
        for j in range(5):
            ang=j*tau/5
            u=x+.291*cos(ang)
            v=15.74+.291*sin(ang)
            g.post('latex',u,v,z+.007,.054,.087,10)
            g.line('silver',(x,15.74,z+.171),(u,v,z+.091),.056,.039)
        if i%2==0:
            for j in range(4):
                dx=rng.randrange(-22,22)*.001
                g.box('oak',x+1+dx,14.25,z+.996+.05*j,.277,.377,.012,-.13)
                g.box('slip',x+1+dx,14.25,z+1.017+.05*j,.26,.369,.034,-.13)
        for j in range(3):
            g.box('anodized',x,14.365,z+1.30+j*.031,.317,.028,.011)
        # Shallow indexed pigeonholes to the rear, below the walnut wall.
        g.box('shade',x,17.412,z+.415,2.89,.391,.83)
        for j in range(7):
            u=x-1.433+j*.478
            g.box('anodized',u,17.35,z+.42,.028,.44,.82)
            if j<6 and (i+j)%5:
                g.box(('slip','white','red','paper','dust')[(i+j)%5],u+.21,17.201,z+.184,.275,.22,.31)
        for j in range(3):
            g.box('silver',x,17.323,z+.015+.41*j,2.904,.421,.03)
    for x in (-8.38,-7.218,-6.095,-3.405,-2.26,-1.12,.026):
        g.box('shade',x,-3.783,z+.64,.198,.07,.267)
        for u in (-.054,0,.054):
            tube(g,'led',(x+u,-3.83,z+.62),(x+u,-3.815,z+.62),.013)
        for sign in (-1,1):
            g.line('led',(x,-3.813,z+.949),(x+sign*.048,-3.813,z+.891),.012,.019)
            g.box('anodized',x+sign*.097,-3.413,z+.94,.017,.484,.129)
    for j in range(0 if film else 16):
        a=-6.98+j*2.85
        # Alternating diffusers, narrow returns and dark ceiling reveal joints.
        for y in ((1.72,6.27) if a<4 else (1.72,6.27,10.82,15.37)):
            g.box('anodized',a,y,13.289,1.1,.508,.034)
            g.box('shade',a,y,13.267,.957,.381,.023)
            for k in range(6):
                g.box('silver',a,y+.061*(k-2.5),13.247,.973,.032,.018)
    if visitors:
        g.v=[(x,y+3,z) for x,y,z in g.v]
    g.finish('service_items',LOBBY)


def seating():
    # Upholstery and rolled end cushions stay within the reserved furniture footprint.
    g=Batch()
    rounded(g,'latex',0,0,.04,2.73,.91,.116,.412,5)
    for k in (-1,0,1):
        x=k*.95
        r=.331 if k else .091
        rounded(g,'linen',x,0,.133,.929,.949,.218,r,5)
        rounded(g,'stitch',x,0,.344,.93,.951,.016,r,5)
        rounded(g,'linen',x,0,.357,.929,.949,.113,r,5)
        rounded(g,'linen',x*.91,.267,.469,.847,.311,.376,.129,4)
        for j in range(5):
            g.box('stitch',x*.91,.111,.528+.058*j,.606,.003,.007)
    mesh=g.finish('bench_round')
    for ob in bpy.context.scene.objects:
        if ob.type=='MESH' and ob.data==TEMPLATES['sofa']:
            ob.data=mesh
    bpy.data.meshes.remove(TEMPLATES['sofa'])
    del TEMPLATES['sofa']


def old_guide():
    g=Batch()
    # The small shelving guide and perforations come from the 2009 H–K aisle photograph.
    x,y,z=-38.61,48.889,9.3
    for s in (-1,1):
        g.post('silver',x+s*.349,y,z,.019,1.22,10)
        g.box('silver',x+s*.348,y,z+.036,.072,.48,.067)
    g.box('ivory',x,y,z+.723,.652,.062,.925)
    g.box('blueboard',x,y-.035,z+1.066,.646,.015,.228)
    for dy,w in ((.996,.267),(1.048,.356),(1.123,.201)):
        g.box('white',x,y-.044,z+dy,w,.004,.021)
    for dx in (-.237,-.127,.117):
        g.box('ink',x+dx,y-.036,z+.782,.026,.014,.217)
    g.box('ink',x-.18,y-.036,z+.782,.092,.014,.026)
    for sign in (-1,1):
        g.line('ink',(x+.122,y-.036,z+.783),(x+.246,y-.036,z+.78+sign*.111),.016,.033)
    for i in range(12):
        g.line('ink',(x-.076+.012*i,y-.036,z+.786+.013*sin(i*.52)),
               (x-.064+.012*i,y-.036,z+.786+.013*sin((i+1)*.52)),.016,.015)
    for j in range(4):
        for u in range(5):
            g.box('sill',x-.041+.021*u,y-.036,z+.551-j*.043,.012,.014,.022)
    for sx in (-42.68,-38.6):
        for k in range(3):
            for j in range(8):
                g.box('shade',sx+(j-3.5)*.039,49.672,9.56+k*.056,.015,.008,.015)
        for j in range(5):
            g.box('silver',sx,49.67,9.697+j*.311,.569,.007,.018)
    g.finish('stack_guide',FABRIC)


def reading(film=False):
    if not film:
        old_guide()
    # Interchangeable reading-table hardware. Do not repeat this on every desk.
    for computer in (True,False):
        g=Batch()
        for x in (-.93,0,.93):
            for d in (-1,1):
                for side in (-1,1):
                    g.box('latex',x+.208*side,d*.927,.654,.044,.318,.038)
                    g.post('silver',x+.208*side,d*.858,.48,.016,.156,8)
                g.box('shade',x,d*1.17,.676,.413,.018,.117)
                if computer:
                    g.box('monitor',x,d*.304,1.115,.443,.007,.273)
                    for j in range(6):
                        g.box('anodized',x,d*(.446+.014*j),.836,.396,.009,.01)
                    rounded(g,'latex',x+.314,d*.461,.797,.074,.114,.029,.031,2)
                else:
                    tube(g,'slip',(x+.29,d*.196,.807),(x+.308,d*.362,.807),.008)
                    g.box('latex',x,d*.162,.803,.161,.082,.014)
                    for side in (-1,1):
                        g.box('slip',x+side*.036,d*.161,.812,.038,.024,.005)
        if computer:
            for x in (-1.379,0.,1.379):
                g.box('silver',x,0,1.009,.053,.04,.431)
            for k in range(8):
                g.box('anodized',0,0,.824+k*.053,2.763,.017,.038)
                g.box('frost',0,0,.851+k*.053,2.763,.015,.014)
        else:
            for j in range(4):
                x=.807+j*.018
                g.box(('ink','cover','red','flax')[j],x,-.308,.805+j*.051,.208,.279,.012,.19)
                g.box('slip',x,-.308,.83+j*.051,.20,.268,.037,.19)
        key='computer' if computer else 'study'
        mesh=g.finish(key+'_fittings')
        for ob in list(bpy.context.scene.objects):
            if ob.type!='MESH' or ob.data!=TEMPLATES[key]:
                continue
            if not computer and ob.location.z!=0 and not (ob.location.x<0 and ob.location.y>38):
                continue
            extra=bpy.data.objects.new(ob.name+'_trim',mesh)
            ob.users_collection[0].objects.link(extra)
            extra.location=ob.location
            extra.rotation_euler=ob.rotation_euler


def build(film=False,visitors=False):
    finishes()
    evening()
    veil()
    conductor(film,visitors)
    seating()
    reading(film)

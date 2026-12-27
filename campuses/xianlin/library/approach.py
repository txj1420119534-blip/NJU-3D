"""Recesses, stone finishes and threshold fittings for the close approach."""
from model import MATERIALS


def glazing():
    for key,weight,grazing in [('clear',.979,-.205),('window',.741,-.401),('slit',.638,-.41)]:
        mat=MATERIALS[key]
        tree=mat.node_tree
        mix=tree.nodes['Mix Shader']
        term=mix.inputs[0].links[0].from_node
        term.inputs[1].default_value=grazing
        term.inputs[2].default_value=weight
        mat.diffuse_color[3]=1.-weight
        # Open up the passage of indirect light through the thin shading layer.
        path=tree.nodes.new('ShaderNodeLightPath')
        path.location=(-279,-761)
        shadow=tree.nodes.new('ShaderNodeMath')
        shadow.operation='MULTIPLY_ADD'
        shadow.inputs[1].default_value=.989
        shadow.inputs[2].default_value=0.
        shadow.location=(-60,-543)
        tree.links.new(path.outputs['Is Shadow Ray'],shadow.inputs[0])
        total=tree.nodes.new('ShaderNodeMath')
        total.operation='MAXIMUM'
        total.location=(101,453)
        tree.links.new(shadow.outputs[0],total.inputs[1])
        tree.links.new(term.outputs[0],total.inputs[0])
        tree.links.new(total.outputs[0],mix.inputs[0])


def build():
    glazing()
    panel_finish()
    raised_wall()
    threshold()
    spiders()
    lanterns()
    east_forecourt()


def panel_finish():
    from surface import finish
    # Mixed sawn slab tones and directional streaks following riser edges.
    finish('slab','918a83',.62,.016,.19,3.9)
    finish('ceiling','d4d3d8',.502,.07,.07,8.)
    finish('toe','535353',.76,.02,.25,8.)
    finish('drain','2e3333',.58,.19,.12,28.)
    finish('brass','a9956f',.24,.64,.07,57.)
    finish('brushed','94989a',.29,.72,.16,34.)
    finish('rubber','393939',.81,.06,.19,64.)
    for k,sx,sy,sz,contrast in [('paving',8.1,1.1,.89,.35),('slab',5.3,1.91,1.,.27),
                                ('cap',8.1,1.1,.89,.35),('court',1.7,2.1,1.8,.27)]:
        tree=MATERIALS[k].node_tree
        bs=tree.nodes['Principled BSDF']
        source=bs.inputs['Base Color'].links[0].from_socket
        uv=tree.nodes.new('ShaderNodeTexCoord')
        uv.location=(-2160,750)
        scale=tree.nodes.new('ShaderNodeVectorMath')
        scale.operation='MULTIPLY'
        scale.inputs[1].default_value=(sx,sy,sz)
        scale.location=(-1900,750)
        tree.links.new(uv.outputs['Object'],scale.inputs[0])
        n=tree.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value=1.71
        n.inputs['Roughness'].default_value=.71
        n.inputs['Detail'].default_value=5.1
        n.location=(-1560,750)
        tree.links.new(scale.outputs[0],n.inputs[0])
        ramp=tree.nodes.new('ShaderNodeValToRGB')
        ramp.location=(-1120,750)
        a,b=ramp.color_ramp.elements
        a.position=.323
        a.color=(contrast,contrast*.91,contrast*.84,1.)
        b.position=.477
        tree.links.new(n.outputs[0],ramp.inputs[0])
        mix=tree.nodes.new('ShaderNodeMixRGB')
        mix.blend_type='MULTIPLY'
        mix.location=(-410,735)
        mix.inputs[0].default_value=.76
        tree.links.new(source,mix.inputs[1])
        tree.links.new(ramp.outputs[0],mix.inputs[2])
        tree.links.new(mix.outputs[0],bs.inputs['Base Color'])
    # The sheltered court has square jointed paving. Use the deck UVs so
    # the seams continue through the concave outline at actual metric size.
    tree=MATERIALS['court'].node_tree
    bs=tree.nodes['Principled BSDF']
    source=bs.inputs['Base Color'].links[0].from_socket
    uv=tree.nodes.new('ShaderNodeTexCoord')
    uv.location=(-1900,1307)
    joints=tree.nodes.new('ShaderNodeTexBrick')
    joints.location=(-1420,1307)
    joints.offset=0.
    for name,value in [('Color1',(.991,.985,.96,1.)),('Color2',(.75,.744,.729,1.)),
                       ('Mortar',(.21,.22,.20,1.)),('Scale',1.),('Mortar Size',.006),
                       ('Brick Width',.818),('Row Height',.818)]:
        joints.inputs[name].default_value=value
    tree.links.new(uv.outputs['UV'],joints.inputs['Vector'])
    mix=tree.nodes.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.location=(-160,1250)
    mix.inputs[0].default_value=.92
    tree.links.new(source,mix.inputs[1])
    tree.links.new(joints.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],bs.inputs['Base Color'])


def raised_wall():
    from model import Batch
    from detailing import tube
    from skin import ENTRY
    g=Batch()
    x=-18.629
    def section(a,b,h,t,n):
        # The west cheek is clad down to the forecourt, not a suspended rail.
        ring=[(x+u,y,-.056) for u,y in ((-.28,a),(.28,a),(.28,b),(-.28,b))]
        g.solid('slab',ring,[(u,y,(h if y==a else t)+1.034) for u,y,z in ring])
        g.line('sill',(x,a,h+1.049),(x,b,t+1.049),.621,.069)
        tube(g,'brushed',(x+.414,a,h+.837),(x+.414,b,t+.837),.036,14)
        for j in range(n):
            y=a+(b-a)*j/n
            z=h+(t-h)*j/n
            g.box('toe',x,y,z+1.073,.604,.009,.026)
            for d in (-1,1):
                g.box('toe',x+.28*d,y,(z+1.04)/2,.006,.009,z+1.04)
            if j%2==0:
                tube(g,'brushed',(x+.263,y,z+.713),(x+.414,y,z+.837),.017,10)
                tube(g,'brushed',(x+.267,y,z+.713),(x+.308,y,z+.713),.039,10)

    for i,y in enumerate((-37.25,-30.15,-23.05)):
        h=i*4.75/3
        t=(i+1)*4.75/3
        section(y,y+5.55,h,t,6)
        if i!=2:
            section(y+5.55,y+7.1,t,t,2)
        for j in range(10):
            v=y+j*.555
            z=h+(j+1)*4.75/30
            width=29.59-.31*(v+37.25)
            for offset in (.065,.089):
                g.box('toe',-18.35+width/2,v+offset,z+.001,width-.032,.011,.002)
            # A narrow underside shadow line and fine vertical butt joints.
            g.box('slab',-18.35+width/2,v-.004,z-.031,width,.014,.042)
            g.box('toe',-18.35+width/2,v-.0004,z-.064,width,.006,.013)
            count=round(width/1.23)
            for k in range(1,count):
                u=-18.35+k*width/count
                g.box('toe',u,v+.266,z+.0007,.006,.525,.0014)
                g.box('toe',u,v-.011,z-.078,.006,.003,.149)
    section(-17.5,-13.43,4.75,4.75,4)
    for y,z in ((-30.411,4.75/3),(-23.349,2*4.75/3),(-16.77,4.75)):
        g.box('drain',-4.57,y,z+.003,18.09,.084,.006)
        for j in range(216):
            g.box('brushed',-13.55+j*.0836,y,z+.007,.019,.082,.003)
    g.finish('granite_risers',ENTRY)


def threshold():
    from model import Batch
    from detailing import tube
    from skin import ENTRY
    g=Batch()
    for sign in (-1,1):
        for offset in (1.68,3.12):
            x=-4.75+sign*offset
            for h in (4.856,7.321):
                g.box('brushed',x,-10.476,h,1.319,.082,.096)
                g.box('rubber',x,-10.521,h-.048,1.319,.013,.012)
            g.box('rubber',x,-10.465,4.803,1.374,.051,.018)
            g.box('brushed',x+.31*sign,-10.388,7.23,.444,.126,.115)
            tube(g,'brushed',(x+.337*sign,-10.316,7.248),(x+.071*sign,-10.245,7.366),.017)
            for side in (-1,1):
                g.box('weatherseal',x+.632*side,-10.482,6.102,.015,.047,2.36)
                for h in (5.02,6.95):
                    tube(g,'weatherseal',(x+.607*sign,-10.576,h+.061*side),
                         (x+.607*sign,-10.582,h+.061*side),.009,8)
        x=-4.75+sign*.949
        g.box('brushed',x,-9.927,7.312,.062,.924,.113)
        g.box('brushed',x,-9.927,4.854,.052,.921,.094)
        g.box('brushed',x,-10.214,7.173,.121,.36,.093)
        for side in (-1,1):
            tube(g,'brushed',(x+side*.082,-9.624,5.512),(x+side*.082,-9.624,6.185),.022,14)
            for h in (5.557,6.14):
                tube(g,'brushed',(x,-9.624,h),(x+.083*side,-9.624,h),.019,10)
    g.box('rubber',-4.56,-10.772,7.338,7.93,.096,.019)
    g.box('shade',-4.56,-10.994,7.522,.186,.044,.074)
    g.box('led',-4.56,-11.018,7.518,.106,.012,.015)
    for left,right in ((-14.6,-8.62),(-.404,6.33)):
        for h in (4.872,7.339):
            g.box('foil',(left+right)/2,-10.502,h,right-left,.117,.117)
    # The platform is 50 mm below the indoor finish. A bevel approaches the
    # resill without changing the pre-existing aperture or its position.
    points=[(x,y,4.748) for x,y in [(-8.67,-11.35),(-.78,-11.35),(-.78,-10.736),(-8.67,-10.736)]]
    g.solid('slab',points,[(x,y,4.752 if y<-11. else 4.826) for x,y,_ in points])
    for k in range(5):
        g.box('brushed',-4.723,-11.216+k*.076,4.771+.0092*k,7.822,.016,.003)
    g.finish('threshold_fittings',ENTRY)


def spiders():
    """The external spider fittings sit in front of nine interior ladder trusses."""
    from skin import ENTRY
    from detailing import tube
    from model import Batch
    g=Batch()
    def point(j,z,depth=0.):
        r=(z-4.8)/11.6
        return -16.6-2.*r+(24.2+3.*r)*j/18.,-10.48-.21*r+depth,z
    for j in range(1,18,2):
        lo=7.617 if 6<=j<=12 else 4.812
        for d in (.182,.522):
            tube(g,'brushed',point(j,lo,d),point(j,15.741,d),.042,12)
        n=round((15.741-lo)/.833)
        for k in range(n):
            a=lo+(15.741-lo)*k/n
            b=lo+(15.741-lo)*(k+1)/n
            tube(g,'brushed',point(j,a,.182),point(j,a,.522),.019,10)
            tube(g,'brushed',point(j,a,.182),point(j,b,.522),.014,8)
    for z in (7.55,9.78,12.07,14.43):
        for j in range(1,18):
            tube(g,'silver',point(j,z,.046),point(j,z,.184),.024,9)
    for x in (-13.75,-9.42,-5.08,-.74,3.60):
        g.box('ceiling',x,-7.423,15.686,4.27,6.26,.074)
        for i in range(12):
            g.box('brushed',x,-10.43+i*.518,15.642,4.292,.028,.031)
    g.finish('rain_screen',ENTRY)


def lanterns():
    """Extra uplights in the separate dusk collection. No emissive planes."""
    import bpy
    from mathutils import Vector
    from plan import AZ, LEVEL, xyz, CS, sw
    from skin import edge

    group=bpy.data.collections['XL_Library_Dusk']
    def wash(name,loc,energy,direction,size):
        bulb=bpy.data.lights.new('xl_dx_twilight_'+name,'AREA')
        bulb.energy=energy
        bulb.color=(1.,.875,.697)
        bulb.shape='RECTANGLE'
        bulb.size,bulb.size_y=size
        ob=bpy.data.objects.new(bulb.name,bulb)
        group.objects.link(ob)
        ob.location=xyz(*loc)
        ob.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
        ob.rotation_euler.z+=AZ
        ob.visible_glossy=False
    # Oblique interior bounces light the soffit and the edge of the floor.
    for i,(low,high) in enumerate(zip(LEVEL,LEVEL[1:])):
        for p,indices,spacing in ((CS,(10,34,56,78,100,124),8.08),
                                  (sw(high),(12,33,52),6.81)):
            inset=edge(p,1.613)
            for j in indices:
                x,y=inset[j]
                if x<0 and (x>-16.6 or (not i and x>-22.)):
                    continue
                dx,dy=x-p[j][0],y-p[j][1]
                wash('soffit',(x,y,low+2.37),1677.,(-.47*dx,-.47*dy,.90),(spacing,1.57))
    for z in (8.3,12.415):
        wash('rain',( -4.96,-9.141,z),3970.,(0.,.52,.91),(19.68,2.14))
    # Inside the exhibit and admissions area, not across the visitor lane.
    wash('entrance',(-5.84,-6.36,7.033),2110.,(0.,.43,.86),(13.7,1.79))


def east_forecourt():
    from lending import area
    from model import Batch
    from plan import EAST
    g=Batch()
    for y,w,h in EAST:
        # Downlights inside the lake vestibules. Keep the westward corridor
        # continuous between the two neighbouring teaching rooms.
        g.box('white',60.8,y,4.136,3.604,w+.348,.119)
        g.box('silver',61.89,y,4.058,.181,w-.283,.102)
        g.box('strip',61.89,y,4.004,.129,w-.422,.013)
        for z in (3.094,3.732):
            g.box('silver',62.701,y,z,.092,w,.061)
        for side in (-1,1):
            g.box('rubber',62.658,y+.49*w*side,1.317,.057,.052,2.569)
            g.box('brushed',61.267,y+side*(.5*w-.081),.017,.186,.082,.025)
        area('lake_door',(61.68,y,3.908),83.,(2.59,w*.77),(.922,.959,1.))
    g.finish('east_vestibules','Du Xia | Veil and court')

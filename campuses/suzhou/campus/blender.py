"""Compile the common mesh into fully editable, self-contained Blender files."""
from pathlib import Path
import argparse, json, math, sys, time, resource
import bpy
from mathutils import Vector, Matrix
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import read_model, SCALE, SURVEY, wing, AXIS
from catalog import DEFAULT, bundles, local_pose, local_point, save, select, viewset


def srgb(s):
    col=tuple(int(s[i:i+2],16)/255 for i in range(0,6,2))
    return [((a+.055)/1.055)**2.4 if a>.04045 else a/12.92 for a in col]+[1.]


def shade(params):
    key,hexcol,r,kind=params
    mat=bpy.data.materials.new("suzhou_mat_"+key+"_01")
    mat.diffuse_color=srgb(hexcol);mat.roughness=r
    mat.use_nodes=True
    ns=mat.node_tree.nodes
    link=mat.node_tree.links.new
    def node(op,x,y):
        n=ns.new("ShaderNode"+op);n.location=(x,y);return n
    def tint(f):
        return [min(1,c*f) for c in mat.diffuse_color[:3]]+[1]
    body=ns.get("Principled BSDF")
    body.inputs["Base Color"].default_value=mat.diffuse_color
    body.inputs["Roughness"].default_value=r
    if kind in ("metal","paint","glass","water"):
        body.inputs["Metallic"].default_value={"metal":.72,"paint":.15,"glass":.54,"water":.23}[kind]
    if kind=="lamp":
        body.inputs["Emission Color"].default_value=mat.diffuse_color
        body.inputs["Emission Strength"].default_value=2.2
    if kind=="glass":
        body.inputs["Coat Weight"].default_value=.5
        body.inputs["Coat Roughness"].default_value=.075
    if kind=="clear":
        # Transparent branch keeps low-sample transmission shadows clean.
        glass=node("BsdfTransparent",-210,380)
        glass.inputs['Color'].default_value=(.89,.961,.989,1.)
        mix=node("MixShader",410,372);mix.inputs[0].default_value=.76
        body.inputs['Metallic'].default_value=.64
        if key=="clerestory":
            # A clear overhead pane, each of its two interfaces transmits
            # approximately 95 percent. No floor texture for the sun bands.
            mix.inputs[0].default_value=.954
            glass.inputs['Color'].default_value=(.988,.995,1.,1.)
            body.inputs['Metallic'].default_value=.27
        if key in ('perforated','silver_frit'):
            # Coordinates in the architectural mesh, before placement.
            # A 38 mm pitch at close range, open area at longer distances.
            tc=node("TexCoord",-1850,1060)
            radial=node("CombineXYZ",-896,1190)
            for i,v in enumerate([(1.115,-1.038,0.),(0.,0.,1.)]):
                y=1320-348*i
                dot=node("VectorMath",-1640,y);dot.operation='DOT_PRODUCT'
                link(tc.outputs['Object'],dot.inputs[0])
                dot.inputs[1].default_value=tuple(x/.038 for x in v)
                phase=node('Math',-1440,y);phase.operation='FRACT'
                link(dot.outputs['Value'],phase.inputs[0])
                delta=node('Math',-1220,y);delta.operation='SUBTRACT'
                delta.inputs[1].default_value=.5
                link(phase.outputs[0],delta.inputs[0])
                link(delta.outputs[0],radial.inputs[i])
            radius=node("VectorMath",-671,1190);radius.operation='LENGTH'
            link(radial.outputs[0],radius.inputs[0])
            hole=node("MapRange",-433,1240)
            hole.clamp=True;hole.interpolation_type='SMOOTHSTEP'
            link(radius.outputs['Value'],hole.inputs['Value'])
            radius_fraction=.2035 if key=='silver_frit' else .3715
            for pin,value in [('From Min',radius_fraction-.0225),('From Max',radius_fraction+.0225),
                              ('To Min',1.),('To Max',0.)]:
                hole.inputs[pin].default_value=value
            cam=node('CameraData',-428,797)
            coverage=node('MapRange',-183,1051)
            coverage.clamp=True;coverage.interpolation_type='SMOOTHSTEP'
            link(cam.outputs['View Distance'],coverage.inputs['Value'])
            coverage.inputs['From Min'].default_value=3.
            coverage.inputs['From Max'].default_value=12.
            link(hole.outputs[0],coverage.inputs['To Min'])
            coverage.inputs['To Max'].default_value=.1301 if key=='silver_frit' else .4336
            link(coverage.outputs[0],mix.inputs[0])
            glass.inputs['Color'].default_value=(1.,1.,1.,1.)
        if key=='veilglass':
            # Thin silver control layer. Keep skylight shadows transmissive
            # and separate the bright exterior from views out of the hall.
            geo=node("NewGeometry",-840,745)
            path=node("LightPath",-840,360)
            inner=node("Math",-584,749);inner.operation='MAXIMUM'
            link(geo.outputs["Backfacing"],inner.inputs[0])
            link(path.outputs["Is Shadow Ray"],inner.inputs[1])
            factor=node("Math",-337,734);factor.operation='MULTIPLY_ADD'
            factor.inputs[1].default_value=.546
            factor.inputs[2].default_value=.238
            link(inner.outputs[0],factor.inputs[0])
            link(factor.outputs[0],mix.inputs[0])
            body.inputs["Metallic"].default_value=.81
            body.inputs["Coat Weight"].default_value=.56
            body.inputs["Coat Roughness"].default_value=.047
        link(body.outputs[0],mix.inputs[1]);link(glass.outputs[0],mix.inputs[2])
        link(mix.outputs[0],ns.get("Material Output").inputs[0])
    if kind=="leaf":
        body.inputs['Subsurface Weight'].default_value=.019
        body.inputs['Sheen Weight'].default_value=.125
    if kind in ('brick','paving','tile','lawn','stone','roof','asphalt','water','timber','turf','soil','leaf'):
        tc=node("TexCoord",-1280,20)
        noise=node("TexNoise",-955,-126)
        size={'lawn':.93,'leaf':6.4,'water':2.2,'stone':9.1,'timber':10,'paving':6,'brick':17.}
        noise.inputs['Scale'].default_value=size.get(kind,6.)
        noise.inputs['Detail'].default_value=4
        noise.inputs['Roughness'].default_value=.67
        link(tc.outputs['Object'],noise.inputs['Vector'])
        val=noise.outputs['Fac']
        if kind in ("brick","tile","paving") or key=='terrazzo':
            brick=node('TexBrick',-865,485)
            width,height={'brick':(.53,.17),'tile':(.36,.42),'paving':(1.04,.59),'stone':(1.2,1.2)}[kind]
            if key in ('lightbrick','coalbrick','dovebrick'):
                width,height=.264,.087
            brick.inputs['Scale'].default_value=1.
            brick.inputs['Brick Width'].default_value=width
            brick.inputs['Row Height'].default_value=height
            brick.inputs['Mortar Size'].default_value=.0079 if kind!='paving' else .0058
            if key in ('lightbrick','coalbrick','dovebrick'):
                brick.inputs['Mortar Size'].default_value=.0032
            brick.inputs['Mortar Smooth'].default_value=.49
            brick.inputs['Color1'].default_value=tint(.71)
            brick.inputs['Color2'].default_value=tint(1.36)
            brick.inputs['Mortar'].default_value=tint(.38)
            if key=='terrazzo':
                body.inputs['Roughness'].default_value=.192
                body.inputs['Coat Weight'].default_value=.34
                body.inputs['Coat Roughness'].default_value=.172
                brick.inputs['Mortar Size'].default_value=.00162
                brick.inputs['Color1'].default_value=tint(.91)
                brick.inputs['Color2'].default_value=tint(1.06)
                brick.inputs['Mortar'].default_value=tint(.42)
            brick.offset=.5 if kind=='brick' else 0.
            link(tc.outputs['UV'],brick.inputs[0])
            link(brick.outputs['Color'],body.inputs['Base Color'])
            val=brick.outputs['Fac']
        elif kind!='water':
            mix=node('MixRGB',-602,65)
            a,b=(.19,1.62) if kind in ('lawn','leaf','turf') else (.68,1.24)
            mix.inputs[1].default_value=tint(a)
            mix.inputs[2].default_value=tint(b)
            link(val,mix.inputs[0]);link(mix.outputs[0],body.inputs['Base Color'])
        if kind in ('lawn','leaf','turf','soil'):
            fine=node("TexNoise",-983,-454)
            fine.inputs['Scale'].default_value=36 if kind!='leaf' else 27
            fine.inputs['Roughness'].default_value=.66
            fine.inputs['Detail'].default_value=3.
            link(tc.outputs['Object'],fine.inputs[0])
            mix2=node('MixRGB',-376,67)
            mix2.blend_type='MULTIPLY'
            mix2.inputs[0].default_value=.35 if kind=='leaf' else .24
            link(mix.outputs[0],mix2.inputs[1]);link(fine.outputs['Fac'],mix2.inputs[2])
            link(mix2.outputs[0],body.inputs['Base Color'])
            val=fine.outputs['Fac']
        bump=node("Bump",-435,-208)
        bump.inputs['Distance'].default_value=.023 if kind in ("lawn","leaf") else .008
        bump.inputs['Strength'].default_value=.34 if kind!='water' else .26
        bump.invert=kind in ("brick","tile","paving") or key=='terrazzo'
        if kind=='timber' and key.startswith('court_'):
            fibre=node('VectorMath',-1186,-375)
            fibre.operation='MULTIPLY'
            fibre.inputs[1].default_value=(3.58,.228,.96)
            link(tc.outputs['Object'],fibre.inputs[0])
            link(fibre.outputs[0],noise.inputs['Vector'])
            bump.inputs['Distance'].default_value=.00067
            bump.inputs['Strength'].default_value=.12
            body.inputs['Coat Weight'].default_value=.117
            body.inputs['Coat Roughness'].default_value=.218
        if key=='pond':
            bump.inputs['Distance'].default_value=.00096
            bump.inputs['Strength'].default_value=.114
        if key=='taihu':
            # The individual wavelets are below pixel size even in V195.
            # Keep the angular dependence, roll off glints at grazing angles.
            body.inputs['Metallic'].default_value=.017
            body.inputs['IOR'].default_value=1.333
            body.inputs['Specular IOR Level'].default_value=.166
            body.inputs['Roughness'].default_value=.54
            noise.inputs['Scale'].default_value=.0052
            wave=node('MixRGB',-748,241)
            wave.inputs[1].default_value=tint(.59)
            wave.inputs[2].default_value=tint(1.33)
            link(val,wave.inputs[0]);link(wave.outputs[0],body.inputs['Base Color'])
            bump.inputs['Distance'].default_value=1.52
            bump.inputs['Strength'].default_value=.36
        if key=='terrazzo':
            bump.inputs['Distance'].default_value=.0011
            bump.inputs['Strength'].default_value=.132
        link(val,bump.inputs['Height']);link(bump.outputs['Normal'],body.inputs['Normal'])
    if key in ('taihu','far_wall','far_land','far_roof','distant_window'):
        # Aerial perspective only on the distant geometry. Do not add
        # emission to indirect illumination or to the campus light rig.
        cam=node('CameraData',-452,-637)
        air=node('MapRange',-198,-546)
        air.clamp=True
        air.inputs['From Min'].default_value=1090.
        air.inputs['From Max'].default_value=16150.
        air.inputs['To Max'].default_value=.874
        link(cam.outputs['View Distance'],air.inputs['Value'])
        path=node('LightPath',-211,-817)
        gate=node('Math',68,-541)
        gate.operation='MULTIPLY'
        link(path.outputs['Is Camera Ray'],gate.inputs[0])
        link(air.outputs[0],gate.inputs[1])
        far=node('Emission',238,-372)
        far.inputs[0].default_value=(.625,.847,.973,1.)
        far.inputs[1].default_value=1.381
        mist=node('MixShader',526,16)
        link(gate.outputs[0],mist.inputs[0])
        link(body.outputs[0],mist.inputs[1])
        link(far.outputs[0],mist.inputs[2])
        out=ns.get('Material Output')
        out.location=(786,16)
        link(mist.outputs[0],out.inputs[0])
        mat.cycles.emission_sampling='NONE'
    return mat


def to_mesh(p,v,f,ma,materials):
    # Terrain clipped from a rectangular sample grid can retain points
    # outside the final footprint. Keep the samples in SJ01 but send only
    # referenced vertices to Blender, preserving every ordered face corner.
    used=np.zeros(len(v),bool)
    used[f]=True
    if not used.all():
        f=(np.cumsum(used,dtype=np.int32)-1)[f]
        v=v[used]
    n=len(v); nf=len(f)
    size=(3+(f[:,2]!=f[:,3])).astype(np.int32)
    ind=f[np.arange(4)[None,:]<size[:,None]].astype(np.int32)
    mesh=bpy.data.meshes.new(p['asset_id']+f"_lod{p['lod']}")
    mesh.vertices.add(n)
    mesh.vertices.foreach_set("co",np.ascontiguousarray(v).ravel())
    mesh.loops.add(len(ind))
    mesh.loops.foreach_set("vertex_index",ind)
    mesh.polygons.add(nf)
    mesh.polygons.foreach_set("loop_start",(np.cumsum(size)-size).astype(np.int32))
    # Every mesh gets a compact material slot list. Many have just one slot.
    slots,idx=np.unique(ma,return_inverse=True)
    for j in slots: mesh.materials.append(materials[int(j)])
    mesh.polygons.foreach_set("material_index",idx.astype(np.int32))
    # Direct foreach mesh creation defaults to smooth shading in 4.5. This
    # bent even the normals of the pond into the four sides of the water slab.
    # Match the exchange rule explicitly on every mesh, including mixed parts.
    from geometry import MATS, NAMES, smooth_surface
    smooth=np.array([smooth_surface(n,MATS[n][2]) for n in NAMES],dtype=bool)[ma]
    mesh.polygons.foreach_set('use_smooth',smooth)
    mesh.update(calc_edges=True)
    if mesh.validate(verbose=False):raise ValueError("invalid faces "+p["key"])
    # Metric dominant-plane UV0. Not a packed light map. No implicit camera projection.
    nm=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    main=np.repeat(np.abs(nm).argmax(1),size)
    pos=v[ind]
    u=np.where(main==0,pos[:,1],pos[:,0])
    vaxis=np.where(main==2,pos[:,1],pos[:,2])
    uv=mesh.uv_layers.new(name="UV0_m")
    uv.data.foreach_set("uv",np.column_stack([u,vaxis]).astype('f4').ravel())
    return mesh


def setup(scene,yaw=0.):
    from geometry import rotate
    scene['asset_yaw_rad']=yaw
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1
    scene.render.engine='CYCLES';scene.cycles.device='CPU'
    scene.cycles.samples=32;scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.max_bounces=5;scene.cycles.diffuse_bounces=3
    scene.cycles.glossy_bounces=2;scene.cycles.transparent_max_bounces=8
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1600;scene.render.resolution_y=900
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.075
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.fps=24
    world=bpy.data.worlds.new('Suzhou | 太湖春日')
    world.use_nodes=True;world.color=(.44,.58,.71)
    scene.world=world
    n=world.node_tree.nodes;l=world.node_tree.links.new
    src=n.new('ShaderNodeTexSky');src.location=(-633,12)
    x,y=rotate(612.,-128.,-yaw)
    src.sky_type='NISHITA';src.sun_elevation=math.atan2(499.,math.hypot(x,y))
    src.sun_rotation=math.atan2(x,y);src.sun_disc=False
    src.air_density=1.04;src.dust_density=1.4;src.ozone_density=1.35
    src.altitude=12.
    # Continue the cool boundary layer over the geometric horizon. Only the
    # visible sky changes. Direct, bounced and reflected illumination still
    # use the full daylight model. Dusk replaces the background input.
    tc=n.new('ShaderNodeTexCoord');tc.location=(-1348,-384)
    xyz=n.new('ShaderNodeSeparateXYZ');xyz.location=(-1116,-375)
    l(tc.outputs['Generated'],xyz.inputs[0])
    h=n.new('ShaderNodeMapRange');h.location=(-906,-348)
    h.clamp=True;h.interpolation_type='SMOOTHSTEP'
    h.inputs['From Min'].default_value=-.008
    h.inputs['From Max'].default_value=.108
    h.inputs['To Min'].default_value=.893
    h.inputs['To Max'].default_value=0.
    l(xyz.outputs['Z'],h.inputs['Value'])
    path=n.new('ShaderNodeLightPath');path.location=(-882,-676)
    amount=n.new('ShaderNodeMath');amount.operation='MULTIPLY';amount.location=(-599,-364)
    l(h.outputs[0],amount.inputs[0]);l(path.outputs['Is Camera Ray'],amount.inputs[1])
    air=n.new('ShaderNodeMixRGB');air.location=(-297,-98)
    air.inputs[2].default_value=(2.43,3.107,3.434,1.)
    l(amount.outputs[0],air.inputs[0]);l(src.outputs[0],air.inputs[1])
    l(air.outputs[0],n['Background'].inputs[0])
    n['Background'].inputs['Strength'].default_value=.41
    data=bpy.data.lights.new("明照 | 日光","SUN")
    data.angle=math.radians(2);data.energy=3.7;data.color=(1.,.898,.78)
    sun=bpy.data.objects.new("Sun | southeast",data)
    sun.location=(x,y,499)
    sun.rotation_euler=(-sun.location).to_track_quat('-Z','Y').to_euler()
    scene.collection.objects.link(sun)


def studio(scene):
    """Keep daylight for the geometry and a neutral backdrop below the horizon."""
    ns=scene.world.node_tree.nodes
    links=scene.world.node_tree.links
    primary=ns['Background']
    neutral=ns.new('ShaderNodeBackground');neutral.location=(160,-240)
    neutral.inputs['Color'].default_value=(.788,.813,.855,1.)
    neutral.inputs['Strength'].default_value=.65
    path=ns.new('ShaderNodeLightPath');path.location=(116,260)
    mix=ns.new('ShaderNodeMixShader');mix.location=(440,24)
    links.new(path.outputs['Is Camera Ray'],mix.inputs[0])
    links.new(primary.outputs[0],mix.inputs[1]);links.new(neutral.outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],ns.get('World Output').inputs[0])


def area_rig(scene,anchor,label,root,center=None):
    def point(x,y,z):
        if center is None:return (*wing(x,y),z)
        from civic import xyz
        return xyz(center,x,y,z)
    rig=bpy.data.collections.new(label)
    scene.collection.children.link(rig)
    def area(name,x,y,z,w,d,energy,target=None,sky=False):
        light=bpy.data.lights.new(name,"AREA")
        light.shape="RECTANGLE";light.size=w;light.size_y=d
        light.energy=energy
        light.color=(.951,.982,1.) if sky else (1.,.876,.737)
        obj=bpy.data.objects.new(name,light)
        obj.parent=root
        obj['interior_rig']=label
        obj.location=local_point(point(x,y,z),anchor)
        from geometry import GRID
        obj.rotation_euler.z=(AXIS if center is None else GRID)-anchor[3]
        if target:
            u,v,h=target
            to=Vector(local_point(point(u,v,h),anchor))
            obj.rotation_euler=(to-obj.location).to_track_quat('-Z','Y').to_euler()
        rig.objects.link(obj)
        return obj
    return area


def hall_light(scene,anchor=DEFAULT,number=None,root=None,land=None,*,block=None):
    if number in (None,37):
        meal17_lights(area_rig(scene,anchor,"83_seventeen",root))
    if number in (None,1):
        from civic import OFFICE
        area=area_rig(scene,anchor,"95_office",root,OFFICE)
        for n,y in enumerate((-7.42,-3.31,.85,5.27)):
            for j,x in enumerate((-2.631,2.631)):
                area(f'接待厅.{n+1}.{j+1}',x,y,5.138,4.32,3.27,264.)
        area('门廊反射',0.,-13.41,4.73,3.81,2.34,596.,(0.,-5.22,2.19),True)
        area('门廊',0.,-17.29,5.012,9.95,5.71,377.)
    if number in (None,3):
        from civic import SCHOOL
        teaching_light(area_rig(scene,anchor,"96_teaching",root,SCHOOL))
    if number in (None,4):
        from library_frame import CENTER
        library_light(area_rig(scene,anchor,"97_library",root,CENTER))
    if number in (None,9):
        tianshu_light(area_rig(scene,anchor,"92_tianshu",root))
    if number in (None,10):
        wenzheng_light(area_rig(scene,anchor,"93_wenzheng",root))
    if number in (None,11):
        yuanhe_light(area_rig(scene,anchor,"94_yuanhe",root))
    if number in (None,30):
        from gym_frame import ORIGIN
        arena_light(area_rig(scene,anchor,"85_gym",root,ORIGIN))
    if number in (None,29):
        from aquatic_frame import BASE
        pool_light(area_rig(scene,anchor,"84_pool",root,BASE))
    if number in (None,21,22,35):
        from tech_frame import CENTER
        if number in (None,21):
            science_light(area_rig(scene,anchor,"87_innovation",root,CENTER))
        if number in (None,22):
            zhi_light(area_rig(scene,anchor,"86_zhi",root,CENTER),block)
        if number in (None,35):
            conference_light(area_rig(scene,anchor,"88_forum",root,CENTER))
    if number not in (None,8):return
    from ridge import height
    dusk=area_rig(scene,anchor,"98_road_dusk",root)
    road_dusk(dusk,land)
    bpy.data.collections["98_road_dusk"].hide_render=True
    bpy.data.collections["98_road_dusk"].hide_viewport=True
    emit=area_rig(scene,anchor,"91_interior",root)
    def area(name,x,y,z,w,d,energy,target=None,sky=False):
        emit(name,x,y,z,w,d,energy*(.73 if not sky and y>-62. else 1.),target,sky)
    # Approximate bounce from the sky opening. Keep these separate from
    # the warm fixtures and expose each fill in the editable collection.
    for name,x,d in [('石溪',-40.5,31.),('西中',-40.5,67.),('西南',-40.5,103.),
                     ('东北',30.5,49.),('东南',30.5,121.)]:
        area('院落天光.'+name,x,-d,15.6,13.2,14.1,4300.,sky=True)
        side=1 if x<0 else -1
        area('院落反射.'+name,x-side*2.9,-d,6.25,8.5,7.3,639.,
             (x+side*6.71,-d,2.14),sky=True)
    # Keep sources under the folded ceiling and the suspended classroom.
    # A low, wide bounce illuminates the curve without a hot specular spot.
    area("入口",0,-5.21,4.24,10,8,1260.)
    area("木格屏",-.7,-14.69,4.83,9.,6.7,2350.)
    area("前厅",.42,-23.4,6.46,8.3,7.2,2620.)
    area("吊顶尽头",.35,-33.3,7.84,8.5,8.,1850.)
    area("弧墙洗光",3.8,-33.69,6.27,10.6,3.9,740.,(4.6,-40.,6.45))
    area("架空层",4.05,-49.5,3.93,11.3,14.5,5160.)
    area("视听室",5.16,-49.69,8.79,10.3,14.09,3360.)
    area("西侧阶梯北厅",-56.96,-23.71,6.42,7.4,13.7,2950.)
    area("西侧阶梯南厅",-58.88,-88.18,6.42,7.5,13.8,2160.)
    # The southwest hall has its own folded ceiling above the raked seats.
    for i in range(4):
        area(f"西南阶梯教室.{i+1}",-51.87-4.124*i,-121.16,7.61+.172*i,3.27,15.46,607.)
    area("西南讲台反射",-50.097,-121.16,3.514,6.69,3.77,244.,(-59.,-121.16,2.18),True)
    area("西南前室",-46.294,-121.16,4.293,4.73,11.21,765.)
    area("西廊",-8.46,-42.48,4.55,7.2,17.1,2080.)
    area("梯厅候梯区",-20.08,-46.12,3.93,3.9,3.1,414.)
    area("西北梯段",-28.13,-45.35,5.04,3.44,3.0,375.)
    area("下沉庭院反射",12.61,-86.33,-.73,4.36,2.7,325.)
    area("下沉庭院木檐",15.3,-86.26,-.608,1.87,2.96,324.)
    area("悬梯折顶天光",8.15,-100.19,8.259,3.41,7.26,1150.,(9.63,-103.17,3.84),True)
    area("悬梯白板漫射",7.18,-96.61,6.41,4.36,9.81,1150.,(13.37,-97.32,5.25),True)
    area("悬梯上层漫射",11.81,-80.719,12.76,4.06,7.66,1130.,(8.76,-82.72,8.35),True)
    area("二层回廊",14.31,-100.39,8.876,3.5,11.8,1240.)
    area("中庭候梯区",15.12,-86.63,4.47,2.32,5.11,479.)
    from skywalk import LINKS
    from nanyong import LEVELS
    classroom_lights(area,LEVELS[1:-1])
    for i, (y, level) in enumerate(LINKS):
        for side, x in (('西', -16.55), ('东', 21.33)):
            area(f"桥头.{i+1}.{side}",x,y,LEVELS[level]+3.14,3.2,3.46,510.)
    for i,d in enumerate(range(63,124,12)):
        area(f"光廊.{i+1:02d}",-.1,-d,height(d)-1.25,8.,9.,2450.)
    for i,d in enumerate((60.,73.45,83.71)):
        area(f"狭院天光.{i+1}",-10.43,-d,6.81,6.02,10.63,1970.,
             (-5.11,-d,1.89),sky=True)
    area("报告厅前室",-.51,-123.758,3.54,16.6,2.634,781.)
    area("折屏",-4.,-116.68,3.575,12.8,1.22,487.,(-4.,-119.68,2.36))
    # Hall levels are taken from A32. Keep light planes entirely beneath
    # the suspended ribs, including at the leading edge over the stage.
    for i,d in enumerate((126.991,131.952,136.813,141.908,147.005,151.86)):
        z=1.995 if not i else 2.521-.1538*max(0.,d-131.49)-1.108
        area(f"报告厅.{i+1:02d}",.1,-d,z,22.,3.677,362. if not i else 721.)
    area("报告厅舞台",.15,-147.785,-1.463,13.834,2.338,613.,(.153,-151.741,-6.116))
    area("报告厅银幕反射",.133,-153.442,-3.68,11.654,3.038,377.,(.14,-135.63,-4.313),True)
    area("报告厅梯间",-.63,-122.49,3.31,8.15,2.07,403.)
    area("报告厅地下一层",-7.109,-122.21,-.587,2.582,3.157,354.)
    area("报告厅地下二层",-7.109,-122.21,-4.758,2.582,3.157,289.)
    for i,d in enumerate((121.27,127.74,134.164,140.394,146.651)):
        area(f"报告厅暗廊.{i+1}",-14.288,-d,-4.793,2.54,5.389,281.)
    for i,x in enumerate((-8.192,.123,8.146)):
        area(f"后台.{i+1}",x,-157.728,-3.437,7.752,3.613,492.)
    # Neutral bounced light below the two layers of suspended services.
    for i,x in enumerate((-35.9,-9.,18.8,44.4)):
        for j,d in enumerate((7.13,26.,46.62,61.82,88.63,107.7)):
            if i==2 and j==4:
                area("汽车库.庭院东侧",24.36,-d,-2.893,13.19,10.3,573.,sky=True)
            else:
                area(f"汽车库.{i+1}.{j+1}",x,-d,-2.893,18.57,10.3,819.,sky=True)
    for i,x in enumerate((-13.75,-3.5,3.911)):
        area(f"庭院坡道.{i+1}",x,-85.21,-2.78,10. if i<2 else 3.57,1.59,
             113. if i<2 else 44.,sky=True)
    for i,d in enumerate((93.,104.,114.)):
        area(f"暗廊坡道.{i+1}",-14.24,-d,-2.885,1.987,8.47,181.,sky=True)
    for i,x in enumerate((-23.42,3.96,37.91)):
        for j,d in enumerate((17.947,36.807,54.341,71.688,99.47)):
            if i==1 and j==3:continue
            area(f"停车排反射.{i+1}.{j+1}",x,-d,-2.631,19.765,8.892,483.,sky=True)


def classroom_lights(area,floors):
    from lab_frame import ROOMS,SEMINARS
    from tier_frame import bays,CENTRE
    for i,(d,b,power) in enumerate(((132.62,3.174,419.),(137.029,2.973,301.),(143.69,6.766,518.))):
        area(f'河岸小室.{i}',53.883,-d,3.428,6.194,b,power)
    for i,d in enumerate((107.986,116.179,121.418,126.663)):
        area(f'东侧展台.{i}',53.559,-d,3.241,7.481,4.045,326.)
    for i,d in enumerate((99.691,110.418,121.272,132.267,142.931)):
        area(f'东侧内廊.{i}',45.512,-d,3.542,4.489,9.936,526.)
    for j,i,z,front,rear,sign,rows in bays():
        for n in (-1,0,1):
            area(f'阶梯排座.{j}.{i}.{n}',CENTRE+5.038*n,-(front+rear)*.5,z+3.187,
                 3.945,abs(rear-front)-1.249,459.)
        area(f'写字板.{j}.{i}',CENTRE,-front-sign*.739,z+2.987,8.983,.349,167.,
             (CENTRE,-front,1.468+z))
        area(f'阶梯教室走廊.{j}.{i}',CENTRE,-front+sign*1.093,z+3.195,16.22,1.592,719.)
    for j,z in enumerate(floors,2):
        for i,(a,b,_) in enumerate(ROOMS):
            for n in range(4):
                x=a+(b-a)*(n+.5)/4
                area(f'南翼教学.{j}.{i}.{n}',x,-143.312,z+3.321,3.036,6.196,517.)
        for i,(a,b,_) in enumerate(SEMINARS):
            area(f'南翼研讨.{j}.{i}',(a+b)/2,-132.617,z+3.073,b-a-.785,3.776,76.*(b-a))
        area(f'南翼内廊.{j}',33.24,-137.226,z+3.417,26.71,1.266,1173.)
        area(f'南翼西端.{j}',21.427,-140.683,z+3.37,3.083,12.174,482.)
        area(f'端墙反射.{j}',15.391,-145.743,z+3.385,2.241,3.251,286.)
        for n,x in enumerate((-33.11,-27.31,-21.02)):
            area(f'南翼会议.{j}.{n}',x,-126.889,z+3.178,4.286,3.263,288.)
        area(f'南翼候场.{j}',-42.029,-126.038,z+3.198,9.718,4.236,431.)


def pool_light(area):
    from aquatic_frame import STEP,arch
    for j in (-6,-4,-2,0,2,4,6):
        for i,y in enumerate((-11.83,0.,11.83)):
            area(f'游泳馆.拱顶.{j}.{i}',j*STEP,y,arch(y)-1.719,4.97,5.113,682.,sky=True)
    for j in (-2,-1,0,1,2):
        area(f'游泳馆.过厅.{j}',j*11.76,-24.61,5.704,6.44,5.009,374.)


def arena_light(area):
    from arena_play import C,Y
    # The rectangular sources represent groups of the overhead fixtures.
    for sign in (-1,1):
        for i in range(-1,2):
            for j in range(-1,2):
                area(f'球场.{sign}.{i}.{j}',C+i*14.34,sign*Y+j*11.79,
                     18.439,11.57,8.573,1548.,sky=True)
        for j in range(5):
            area(f'体育馆.侧廊.{sign}.{j}',-35.311,sign*(13.84+j*8.71),
                 3.25,5.218,6.41,332.)
    for i in range(6):
        area(f'体育馆.过厅.{i}',-27.42+9.13*i,0.,6.851,6.376,14.514,684.)
    area('体育馆.西入口',-45.629,0.,3.351,7.052,17.61,881.)
    area('体育馆.西阶',-36.037,0.,6.97,6.233,17.679,889.)


def field_lights(scene,anchor,root):
    from lane_frame import ground
    area=area_rig(scene,anchor,"89_east_track",root)
    for i in range(5):
        for j,x in enumerate((-54.466,-51.12)):
            y=(i-2)*5.18
            h=5.922+(x+59.59)*.0748-.503
            area(f'小看台.{i+1}.{j+1}',*ground(x,y,h),.88,2.72,148.)


def road_dusk(area,land=None):
    """Optional light study for A12 and A14. The daylight rig is separate."""
    from road_frame import line
    from nanyong import LEVELS
    from north_front import BLADE,PITCH,EAVE
    # Individual grazers on the return of each brick pier and spill
    # from the occupied rooms behind the three window courses.
    for j in range(11):
        x=BLADE-PITCH*j
        area(f'北廊洗墙.{j}',x-.228,EAVE[1]+.183,.548,.254,.096,21.7,
             (x-.228,EAVE[1]-.255,2.813))
        if j<10:
            area(f'北廊顶灯.{j}',x-2.176,2.182,9.225,2.819,.238,117.)
    for j,z in enumerate((12.811,17.29,21.872)):
        for i,x in enumerate((28.12,36.11,44.32,52.436,57.42)):
            if (i+2*j)%4!=3:
                area(f'北翼窗灯.{j}.{i}',x,-24.737,z,5.71,3.189,835.,
                     (x,-24.138,z+.671))
    for j,x in enumerate((7.196,14.124,22.987)):
        area(f'门厅反照.{j}',x,-3.421,3.918,4.76,2.32,453.,(x,-6.34,4.736))
    if land:
        for i,(x,y,z,h,d) in enumerate(land['river_lamps']):
            a=(-2.303,.892,-.424)[i]
            area(f'北岸灯杆.{i}',x+.712*math.cos(a),y+.712*math.sin(a),h-.13,.446,.118,75.)
        for i,(x,y,z) in enumerate(land['lawn_terraces']['lamp_xyz']):
            area(f'草阶引灯.{i}',x+.146,y-.104,z+.244,.142,.068,2.73,
                 (x+.372,y-.316,z+.02))
    # Long roof lights throw a shallow wash over the first several courses.
    from south_front import GABLES,RIMS
    for n,(x,X,d,*_) in enumerate(GABLES):
        for i in range(10):
            u=x+(X-x)*(i+.5)/10.
            area(f'南檐.{n}.{i}',u,-d-.573,RIMS[n]-.222,(X-x)*.097,.179,32.,
                 (u,-d-.326,RIMS[n]-.637))
    for j,z in enumerate(LEVELS[1:-1]):
        for k,x in enumerate((26.048,35.756,45.774,54.328)):
            area(f'南翼反照.{j}.{k}',x,-145.597,z+2.12,7.934,2.512,392.,
                 (x,-145.091,z+3.633))
        for k,x in enumerate((-44.3,-38.71,-32.05,-26.14,-20.89,-15.69)):
            area(f'西翼南窗.{j}.{k}',x,-126.685,z+3.33,4.937,4.879,343.)
            area(f'西翼南窗反照.{j}.{k}',x,-128.156,z+2.422,4.038,2.616,84.,
                 (x,-127.334,z+3.656))
        area(f'西翼侧面.{j}',-16.437,-118.12,z+3.257,3.81,9.182,421.)
    for i,d in enumerate((13.2,49.2,85.2)):
        for j,z in enumerate((12.917,17.181,21.47)):
            # Two independent bays on each floor. A few rooms dimmer.
            power=1. if (i+2*j)%5 else .61
            area(f'观山教室.{i}.{j}',-46.715,-d,z,3.11,13.02,1470.*power)
            area(f'山墙教室.{i}.{j}',-40.63,-d-6.23,z,10.5,3.13,989.*power)
    for j,z in enumerate((8.72,12.96,17.23,21.5)):
        area(f'西南明廊.{j}',-32.73,-103.21,z,2.94,16.24,1756.)
    for i,d in enumerate((18.42,25.27,31.54,76.34,83.8,90.67,95.632)):
        x=-65.32 if d<36. else -67.37
        area(f'椭圆厅外缘.{i}',x,-d,3.942,1.457,5.71,221.,(x+2.94,-d,1.67))
    for i,d in enumerate((17.,44.79,71.06,97.34,123.62)):
        area(f'沿山路.{i}',*line(d-.076,3.363),4.689,.487,.236,81.)
    for i,(x,y) in enumerate([(-80.97,-104.352),(-78.21,-107.46),(-72.63,-101.68),
                              (-69.34,-106.789),(-68.45,-50.63)]):
        area(f'地灯.{i}',x-.139,y,.326,.168,.15,4.83,(x-.62,y,.014))


def library_light(area):
    # The top of the atrium and gallery spill are kept separately editable.
    from library_frame import Z,MEZZ,DECK,READING,PITCH
    area('方庭天光',0.,0.,38.71,26.,28.,16670.,sky=True)
    area('中庭漫射',0.,3.21,15.37,18.7,15.2,4236.,sky=True)
    for i,z in enumerate((Z,MEZZ,DECK)+tuple(READING+j*PITCH for j in range(5))):
        h=z+(2.321 if i==2 else 3.95)
        for j,(x,y) in enumerate(((-21.4,0.),(21.4,0.),(0.,-20.7),(0.,20.7))):
            a,b=(10.3,25.5) if j<2 else (30.7,8.97)
            area(f'环廊.{i+1}.{j+1}',x,y,h,a,b,1876. if i!=2 else 973.)
    for j,x in enumerate((-21.129,21.129)):
        for i in range(5):
            area(f'书库.{j+1}.{i+1}',x,-23.86,READING+i*PITCH+3.377,
                 18.48,9.278,1290.)
    for j,x in enumerate((-6.32,6.32)):
        area(f'前台.{j+1}',x,-18.973,3.326,5.41,3.37,461.)
        area(f'门厅.{j+1}',x,-12.349,8.42,9.462,6.487,746.)


def teaching_light(area):
    for j,x in enumerate((-81.,-69.,-57.,-46.)):
        area(f'中厅高窗.{j+1}',x,-2.71,21.63,9.89,12.87,985.,sky=True)
        for n,y in enumerate((14.91,-22.94)):
            area(f'廊下.{j+1}.{n+1}',x,y,4.286,7.665,3.252,264.)
    for i,(x,y) in enumerate(((-61.52,1.71),(-58.26,2.51),(-56.11,3.858))):
        area(f'木亭.{i+1}',x,y,3.282,2.76,2.41,138.)
    area('木格反光',-65.1,-4.6,6.18,6.51,5.2,577.,(-62.,3.3,1.58))
    area('侧窗',-70.,5.29,5.734,6.918,3.82,361.,(-62.714,3.196,1.106),True)
    for i,(x,y) in enumerate(((4.11,33.27),(-10.57,34.73),(-21.57,23.43))):
        for j in range(3):
            area(f'弧厅.{j+1}.{i+1}',x,y,4.658+5.283*j,7.43,8.93,879.,sky=True)
        area(f'后排.{i+1}',x,-y,8.23,6.877,6.231,1250.)
    for i,x in enumerate((-2.67,-10.89,-19.24)):
        area(f'讲堂.{i+1}',x,-28.63,7.94,5.935,3.45,1139.,sky=True)
    area('讲台',-8.46,-28.51,8.345,4.79,2.22,1081.,(-7.89,-23.574,1.93))


def tianshu_light(area):
    for side,label in ((-1,'南'),(1,'北')):
        for i,z in enumerate((4.52,10.04)):
            y=57.+side*30.82
            area('天枢回梯.'+label+str(i+1),-30.43,y,z,5.42,5.7,812.)
            area('天枢阅览.'+label+str(i+1),-30.72,57.+side*20.4,z,12.,12.,2183.)
            area('天枢静读.'+label+str(i+1),-43.18,57.+side*20.4,z,7.,11.,1450.)
        area('天枢楼梯天窗.'+label,-30.16,57.+side*31.25,14.18,5.19,4.28,1274.,sky=True)
    for n,y in enumerate((35.9,46.43,57.,67.57,78.1)):
        for x,label in ((-39.95,'西'),(-27.02,'东')):
            area('天枢顶厅.'+label+str(n+1),x,y,17.29,7.7,8.7,1390.)
        area('天枢天光.'+str(n+1),-33.44,y,21.1,7.2,9.3,1560.,sky=True)
    area('天枢柱廊',-33.86,57.,7.97,13.12,12.42,2010.)


def wenzheng_light(area):
    for y,label in ((111.51,'檐廊'),(121.53,'内廊')):
        for i,x in enumerate((-16.41,-3.04,10.2,22.61)):
            area('文正'+label+str(i+1),x,y,3.93,10.1,2.53,343.)
            if y>119.:
                for j,z in enumerate((8.18,12.52)):
                    area(f'文正内廊.{j+2}.{i+1}',x,y,z,10.1,2.47,408.)
    for x in (-14.47,16.23):
        for z in (6.2,10.8):
            area('文正梯厅',x,128.5,z,3.,3.5,251.)


def yuanhe_light(area):
    for j in range(11):
        a=math.radians(147.1+j*5.81)
        def point(r):
            return 12.876+r*math.cos(a),148.296+r*math.sin(a)
        area(f'十六食堂.窗边.{j+1}',*point(72.81),8.602,4.51,5.11,142.)
        area(f'十六食堂.窗口.{j+1}',*point(66.21),8.465,4.33,4.81,221.,sky=True)
        area(f'十六食堂.底层.{j+1}',*point(69.27),4.666,8.62,5.41,544.)
        area(f'十六食堂.幕墙.{j+1}',*point(75.79),7.756,5.12,2.46,321.,
             (*point(69.13),6.419),sky=True)
    area('十六食堂.扶梯',-53.74,125.11,8.23,4.36,6.27,346.)
    area('中央广场.天光',-29.35,157.9,12.78,15.,16.,1670.,sky=True)
    area('中央广场.屏幕',-40.47,157.87,8.82,7.96,4.84,376.,(-29.,158.,1.18),True)


def science_light(area):
    for i,x in enumerate((89.209,97.417)):
        for j in range(6):
            area(f'科创餐厅.{i+1}.{j+1}',x,-24.3+9.72*j,5.37,6.421,8.871,633.)
    for j in range(5):
        y=-22.731+11.376*j
        area(f'西侧水厅.{j+1}',-89.287,y,6.759,10.871,9.615,812.,sky=True)
    for j,x in enumerate((-53.,-17.,17.,53.)):
        area(f'科创架空层.{j+1}',x,0.,5.553,24.993,5.041,846.,sky=True)


def zhi_light(area,block=None):
    from zhi_frame import origin,DECK,H
    for c,label in zip('abc','甲乙丙'):
        if block is not None and c!=block:continue
        x,y=origin(c)
        for j,z in enumerate((DECK-.492,DECK+H-.457)):
            for i,(u,v) in enumerate(((4.781,6.334),(13.474,5.366),(14.316,16.25))):
                area(f'知园{label}.{j+1}.{i+1}',x+u,y+v,z,4.68,6.806,352.)
        area('知园'+label+'梯间',x+3.18,y+12.96,DECK+H-.549,3.36,4.85,277.,sky=True)
        area('知园'+label+'半平台',x+3.47,y+14.86,DECK+H-.581,2.347,1.441,346.,
             (x+3.923,y+9.621,.73))
    if block is not None:return
    for i,(x,y) in enumerate(((-30.45,159.89),(-33.52,173.41),(-45.379,180.942),
                              (-60.935,187.425),(-73.594,198.73),(-89.56,207.01))):
        area(f'知园柱廊.{i+1}',x,y,3.154,4.781,3.663,103.,sky=True)


def conference_light(area):
    from conference_rooms import HALL,LINE
    for i in range(5):
        for j in (-1,1):
            area(f'多功能厅.{i+1}.{j}',109.712+9.147*i,HALL+6.207*j,9.02,7.635,10.211,173.,sky=True)
    for j in (-1,1):
        a=HALL+4.*j
        area(f'多功能厅.台口.{j}',144.474,a,8.637,5.418,5.289,165.,(150.03,a,4.256),True)
    for j in range(7):
        area(f'交流中心.会谈区.{j+1}',104.046+j*8.184,LINE,5.212,6.545,6.24,714.)
    for j in range(6):
        area(f'交流中心.贯通厅.{j+1}',86.947,-182.12+15.126*j,10.371,9.312,12.672,1284.)
    for j,y in enumerate((-173.189,-156.343,-132.871,-107.438)):
        area(f'交流中心.夹层下.{j+1}',77.935,y,4.651,5.38,9.437,613.)


def meal17_lights(emit):
    """Two canopies of warm indirect light, aligned with the Ren court."""
    from ren_frame import east,ANGLE
    for i,(u,v) in enumerate([(44.48,44.28),(18.42,85.47)]):
        name='十七食堂.'+('北' if i else '南')
        for floor,(z,power) in enumerate([(3.26,181.),(8.394,242.)]):
            for j in range(5):
                x=u+(.94 if i and j==0 else 0.)+1.679
                y=v+2.774+6.109*j
                lamp=emit(f'{name}.{floor+1}F.长桌{j+1}',*east(x,y),z,
                          4.125,5.726,power)
                lamp.rotation_euler.z+=ANGLE
            for j in range(3):
                x=u+11.73-1.97*j
                y=v+3.334+7.471*j
                lamp=emit(f'{name}.{floor+1}F.窗侧{j+1}',*east(x,y),z if not floor else 7.114,
                          4.317,5.937,power*.72)
                lamp.rotation_euler.z+=ANGLE
    for key,x,y,z,power in [('南入口',55.1,41.529,3.216,142.),
                            ('架空路口',35.16,80.66,3.438,200.),
                            ('上层雨廊',37.49,80.66,8.178,191.)]:
        lamp=emit('十七食堂.'+key,*east(x,y),z,5.64,2.58,power)
        lamp.rotation_euler.z+=ANGLE
    for level,z in enumerate((3.18,7.15)):
        emit(f'十七食堂.候梯区{level+1}',*east(20.21,88.67),z,1.68,1.42,63.,
             (*east(18.28,88.67),z-1.58))


def camera_rotation(info):
    """Match the grid-north convention for an almost vertical optical axis."""
    delta=tuple(t-e for e,t in zip(info['eye'],info['target'],strict=True))
    length=math.hypot(*delta)
    if not length:raise ValueError('missing camera direction')
    if abs(delta[2])>=.999999*length:
        # At the pole a few centimetres of horizontal aim can otherwise
        # spin the view by tens of degrees. Match WebGL and pose checks.
        forward=Vector(delta).normalized()
        right=forward.cross(Vector((0.,1.,0.))).normalized()
        up=right.cross(forward)
        axis=Matrix((right,up,-forward)).transposed().to_quaternion()
    else:
        axis=Vector(delta).to_track_quat('-Z','Y')
    if info.get('roll'):
        from mathutils import Quaternion
        axis=axis @ Quaternion((0.,0.,1.),info['roll'])
    return axis


def camera(collection,key,info):
    cam=bpy.data.cameras.new(key)
    cam.clip_start=.068;cam.clip_end=28600
    cam.lens=info['lens'];cam.sensor_width=36
    if 'offset' in info:
        dx,dy=info['offset']
        cam.sensor_fit='HORIZONTAL'
        cam.shift_x=-dx;cam.shift_y=dy
    if info.get('ortho'):
        cam.type='ORTHO';cam.ortho_scale=info['ortho']
    o=bpy.data.objects.new(key,cam)
    o.location=info["eye"]
    o.rotation_euler=camera_rotation(info).to_euler()
    o["label"]=info["label"]
    collection.objects.link(o)
    return o


def sequence(scene,rig,route):
    if not route:return
    first=route[0]
    o=camera(rig,"Suzhou_Walk",dict(label="苏州 | 01",**{k:first[k] for k in ("eye","target","lens")}))
    o.rotation_mode='QUATERNION'
    o.rotation_quaternion=(Vector(first['target'])-o.location).to_track_quat('-Z','Y')
    # Ask Blender to allocate the object and camera action slots. Blender
    # 4.5 stores both slots on the same action. Its legacy fcurves collection
    # only visits the first one, which silently left the lens on Bezier.
    for block,path in [(o,'location'),(o,'rotation_quaternion'),(o.data,'lens')]:
        block.keyframe_insert(path,frame=1)
    n=len(route)
    values={'location':np.empty((n,3)),'rotation_quaternion':np.empty((n,4)),
            'lens':np.empty((n,1))}
    prev=None
    stops=set()
    for i,a in enumerate(route):
        # Subtract at source precision before conversion to mathutils floats.
        v=Vector(tuple(t-e for t,e in zip(a['target'],a['eye'],strict=True)))
        q=v.to_track_quat('-Z','Y')
        if prev is not None and q.dot(prev)<0:q.negate()
        prev=q.copy()
        values['location'][i]=a['eye']
        values['rotation_quaternion'][i]=q
        values['lens'][i,0]=a['lens']
        if 'title' in a:
            scene.timeline_markers.new(a['title'],frame=i+1)
            if i and not a.get('continue_walk'):stops.add(i-1)
    for block in (o,o.data):
        ad=block.animation_data
        if hasattr(ad,'action_slot'):
            curves=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
        else:curves=ad.action.fcurves
        for c in curves:
            co=np.column_stack([np.arange(1,n+1),values[c.data_path][:,c.array_index]])
            points=c.keyframe_points
            points.add(n-1)
            points.foreach_set('co',co.astype(np.float32).ravel())
            for j,k in enumerate(points):
                k.interpolation='CONSTANT' if j in stops else 'LINEAR'
            c.update()
    scene.frame_start=1;scene.frame_end=len(route)
    scene.frame_set(1)
    scene.camera=o


def compile_file(data,streams,file,args,asset=None):
    started=time.monotonic()
    if file.exists():raise FileExistsError(file)
    file.parent.mkdir(parents=True,exist_ok=True)
    anchor=asset['anchor'] if asset else DEFAULT
    keys={q['key'] for q in asset['pieces']} if asset else None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.name="Suzhou 01"
    setup(sc,anchor[3])
    if asset:studio(sc)
    used=None
    if asset:
        used={int(i) for p in data["parts"] if p['key'] in keys for i in np.unique(streams(p)[2])}
    mats=[shade(row) if used is None or i in used else None for i,row in enumerate(data['materials'])]
    groups={}
    parents={}
    for p in data["parts"]:
        key,group=p["key"],p["group"]
        if args.groups and group not in args.groups:continue
        if keys is not None and key not in keys:continue
        if asset:group=asset['id']
        if group not in groups:
            c=bpy.data.collections.new(group)
            sc.collection.children.link(c);groups[group]=c
            parent=bpy.data.objects.new('root_'+group if asset else 'suzhou_'+group,None)
            parent.empty_display_type='PLAIN_AXES'
            if asset:
                parent['asset_id']=asset['id']
                if asset.get('local_only'):parent['local_only']=True
                else:parent['campus_xyza']=list(anchor)
                parent['front_axis']=asset['forward']
                parent['label']=asset['title']
                if 'alternate_of' in asset:
                    parent['alternate_of']=','.join(asset['alternate_of'])
                    parent['source_block']=asset['source_block']
                # Forward axis marker as a true child. No rendering geometry.
                front=bpy.data.objects.new('Forward',None)
                front.parent=parent;front.location=asset['forward']
                c.objects.link(front)
            c.objects.link(parent);parents[group]=parent
        v,f,ma,ins=streams(p)
        ins=select(asset,p,ins)
        mesh=to_mesh(p,v,f,ma,mats)
        for j,pose in enumerate(ins):
            x,y,z,a,t=local_pose(pose,anchor)
            name=p['asset_id']+(f"_{j+1:04}" if len(ins)>1 else "")
            obj=bpy.data.objects.new(name,mesh);groups[group].objects.link(obj)
            obj.parent=parents[group]
            obj.location=(x,y,z);obj.rotation_euler.z=a
            if t!=1:obj.scale=(t,t,t)
            obj["label"]=p["label"];obj["asset_id"]=p['asset_id']
            obj["lod"]=p["lod"]
            offset=asset['ranges'][key][0] if asset and 'ranges' in asset else 0
            obj['source_index']=offset+j
    if not groups: raise RuntimeError("No geometry selected")
    if asset:
        hall_light(sc,anchor,asset['map_id'],parents[asset['id']],block=asset.get('block_code'))
        if asset['map_id']==33:
            field_lights(sc,anchor,parents[asset['id']])
    else:
        if '06_sport' in groups and any(p['key']=='lane_canopy' for p in data['parts']):
            field_lights(sc,anchor,parents['06_sport'])
        for g in ('01_nanyong','02_library','03_central','04_science','05_housing','06_sport','11_innovation'):
            if g not in groups:continue
            for n in sorted({t for p in data['parts'] if p['group']==g for t in p['tags']}):
                land=data['meta'] if '08_land' in groups and 'lawn_terraces' in data['meta'] else None
                hall_light(sc,anchor,n,parents[g],land)
    rig=bpy.data.collections.new('90_views')
    sc.collection.children.link(rig)
    for k,v in (viewset(asset,details=True) if asset else data['cameras']).items():
        o=camera(rig,k,v)
        if asset and k in asset.get('details',{}):
            o.parent=parents[asset['id']]
            o['source_camera']=v['source_camera']
        if sc.camera is None or k in ('EastAir','All'):sc.camera=o
    if not args.groups and not asset:sequence(sc,rig,data["route"])
    if args.active:sc.camera=bpy.data.objects[args.active]
    for k in ("E0","N0","epsg","frame_degrees"):
        sc[k]=data["frame"][k]
    instructions="North door of Nanyong at (0,0,0). Grid East +X, North +Y, Z up."
    if asset:
        instructions=(asset['title']+" | Local asset. Z up.\n"
            +"To place the root in campus space, translate XYZ then set Z Euler rotation in radians.\n"
            +"XYZ and angle = "+str(anchor))
        sc['asset_id']=asset['id']
        if 'alternate_of' in asset:
            instructions+="\nThis building repeats parts of "+', '.join(asset['alternate_of'])
            instructions+=". Do not add alongside these groups or the assembled campus."
    if data['meta'].get('study')=='grove_event':
        instructions="2023 院士林揭牌布置 | Local study only. No campus placement. Z up."
        for k in ("E0","N0","epsg","frame_degrees"):del sc[k]
    bpy.data.texts.new("README.txt").write(
        "南京大学苏州校区 01 | 1 unit = 1 m. "+instructions
        +"\nEstimated heights. No survey warranty.\n\n"+(SURVEY/"NOTICE.txt").read_text())
    # Set portable, useful opening viewport and clipping range.
    for ws in bpy.data.screens:
        for area in ws.areas:
            if area.type=="VIEW_3D":
                sp=area.spaces.active
                sp.clip_end=28600;sp.clip_start=.088
                sp.shading.color_type='MATERIAL'
                sp.region_3d.view_distance=945
                sp.region_3d.view_location=(-216,-182,6)
                if asset:
                    hi,lo=np.array(asset['bounds_m'])
                    sp.region_3d.view_distance=float(np.linalg.norm(hi-lo))*.85
                    sp.region_3d.view_location=tuple((hi+lo)*.5)
                sp.overlay.show_extras=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(file.resolve()),compress=True)
    print('groups',list(groups),'objects',len(sc.objects),'runtime',
          round(time.monotonic()-started,2),'peak MiB',round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1))


def main(args):
    data,streams=read_model(args.model)
    if args.assets is None:
        compile_file(data,streams,args.file,args)
        return
    if args.groups or args.active:raise ValueError('standalone assets have local cameras and root')
    library=bundles(data,streams)
    if args.assets:library={name:library[name] for name in args.assets}
    args.file.mkdir(parents=True,exist_ok=False)
    for k,asset in library.items():
        compile_file(data,streams,args.file/(asset['id']+'.blend'),args,asset)
    save(args.file/'catalog.json',library)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path);ap.add_argument('file',type=Path)
    ap.add_argument('--groups',nargs='+');ap.add_argument('--active')
    ap.add_argument('--assets',nargs='*',help='Output folder for standalone local assets')
    main(ap.parse_args())

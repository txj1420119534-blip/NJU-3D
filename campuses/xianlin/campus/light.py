"""Three editable HDR skies with analytic disc, matching bearings and aerial perspective."""
from math import cos, sin, pi, radians
import bpy
from mathutils import Vector
from surfaces import shader_nodes


# Sun bearing clockwise from grid north. Empirical photographic settings, not a weather record.
MOODS = {
    'day': ('kloofendal_48d_partly_cloudy_puresky', 214.1, 48., 144., .83, 4.4,
            (1., .895, .764), (.52, .65, .74), 4050., .31),
    'gold': ('qwantani_late_afternoon_puresky', 216., 19.2, 243., .72, 4.08,
             (1., .739, .49), (.63, .617, .54), 3640., .37),
    'dusk': ('qwantani_sunset_puresky', 215.9, 6.2, 250., .255, 1.4,
             (1., .495, .201), (.46, .408, .42), 2710., .67),
    'blue': ('qwantani_sunset_puresky', 205., 4.4, 262., .119, .107,
             (.457, .577, .935), (.107, .174, .275), 2150., .87),
}


def build(surfaces, scene, lights):
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.render.fps = 24
    scene.render.fps_base = 1.
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.length_unit = 'METERS'
    scene.frame_start = 1
    scene.frame_end = 4320
    for mood, (k, az, altitude, bearing, gain, watts, tint, fog, depth, exposure) in MOODS.items():
        world = bpy.data.worlds.new('xl_sky_'+mood)
        world.use_nodes = True
        world.use_fake_user = True
        world.mist_settings.start = 25.
        world.mist_settings.falloff = 'LINEAR'
        world.mist_settings.depth = depth
        create, wire, op, mix = shader_nodes(world)
        direction = create('TexCoord', -1150, 0)
        spin = create('VectorRotate', -865, 50, rotation_type='Z_AXIS')
        wire(direction.outputs['Generated'], spin.inputs['Vector'])
        rotation = spin.inputs['Angle']
        offset = radians(180.-az-(90.-bearing))
        rotation.default_value = offset
        rotation.keyframe_insert('default_value', frame=1)
        rotation.default_value = offset+radians(3.5)
        rotation.keyframe_insert('default_value', frame=scene.frame_end)
        env = create('TexEnvironment', -571, 70)
        env.image = surfaces.image(k+'_2k.hdr')
        wire(spin.outputs[0], env.inputs['Vector'])
        # Clip the captured solar spike in every transport path. The analytic
        # disc is the only direct lamp. Restore the spike on camera rays only.
        cap = create('VectorMath', -277, 140, operation='MINIMUM')
        wire(env.outputs['Color'], cap.inputs[0])
        cap.inputs[1].default_value = (5.5, 5.25, 5.)
        rays = create('LightPath', -335, -195)
        colour = mix(cap.outputs[0], env.outputs[0], -17, 24, 'MIX', rays.outputs['Is Camera Ray'])
        # Sky-only HDRs can contain an arbitrary low horizon strip. Bring
        # low-altitude rays toward the same colour as the far terrain haze.
        axes = create('SeparateXYZ', -849, -314)
        wire(direction.outputs['Generated'], axes.inputs[0])
        lift = create('MapRange', -583, -455, interpolation_type='SMOOTHERSTEP')
        wire(axes.outputs['Z'], lift.inputs[0])
        lift.inputs['From Min'].default_value = .006
        lift.inputs['From Max'].default_value = .144 if mood == 'day' else .068
        horizon = (*[c*.965/gain for c in fog], 1.)
        sky = mix(horizon, colour, 160, -124, 'MIX', lift.outputs[0])
        if mood=='blue':
            sky = mix(sky, (.271, .523, 1., 1.), 250, -154, 'MULTIPLY', 1.)
        bg = create('Background', 401, 15)
        wire(sky, bg.inputs['Color'])
        bg.inputs['Strength'].default_value = gain
        out = create('OutputWorld', 643, 15)
        wire(bg.outputs[0], out.inputs[0])
    data = bpy.data.lights.new('xl_sun', 'SUN')
    sun = bpy.data.objects.new(data.name, data)
    lights.objects.link(sun)
    sun.location = (0., 0., 480.)
    data.angle = radians(.79)
    compositor(scene)
    select(scene, 'day')


def select(scene, mood, ev=None):
    k, az, height, bearing, gain, power, colour, fog, depth, expo = MOODS[mood]
    scene.world = bpy.data.worlds['xl_sky_'+mood]
    scene.view_settings.exposure = expo if ev is None else ev
    scene['xl_mood'] = mood
    if scene.get('xl_library_dusk'):
        obj = bpy.data.objects[scene['xl_library_dusk']]
        obj.hide_render = obj.hide_viewport = mood not in ('dusk','blue')
    sun = bpy.data.objects['xl_sun']
    sun.animation_data_clear()
    sun.data.energy = power
    sun.data.color = colour
    for frame, yaw in ((1, bearing), (scene.frame_end, bearing+3.5)):
        a, h = radians(90-yaw), radians(height)
        ray = Vector((cos(h)*cos(a), cos(h)*sin(a), sin(h)))
        sun.rotation_euler = ray.to_track_quat('Z', 'Y').to_euler()
        sun.keyframe_insert('rotation_euler', frame=frame)
    scene.node_tree.nodes['Air'].inputs[2].default_value = (*fog, 1.)
    # Less air mass lies above a high oblique camera than along a ground ray.
    height_agl = max(0., scene.camera.location.z if scene.camera else 0.)
    scene.world.mist_settings.depth = depth + 4.40*height_agl
    if 'AirDepth' in scene.node_tree.nodes:
        scene.node_tree.nodes['AirDepth'].inputs[1].default_value = depth + 4.4*height_agl
    scene.frame_set(scene.frame_current)


def compositor(scene):
    scene.use_nodes = True
    # Sample the first physical surface, even at a transparent pane. Stochastic
    # mist averages can mix the bright sky with the interior wall at low spp.
    scene.view_layers[0].use_pass_mist = False
    scene.view_layers[0].pass_alpha_threshold = .0
    scene.view_layers[0].use_pass_z = True
    tree = scene.node_tree
    tree.nodes.clear()

    def node(kind, x, y):
        n = tree.nodes.new('CompositorNode'+kind)
        n.location = x, y
        return n

    wire = tree.links.new
    user = node('RLayers', -720, -140)
    sky_mask = node('Math', -375, 143)
    sky_mask.operation = 'LESS_THAN'
    wire(user.outputs['Depth'], sky_mask.inputs[0])
    sky_mask.inputs[1].default_value = 16000.
    start = node('Math', -548, -270)
    start.operation = 'SUBTRACT'
    wire(user.outputs['Depth'], start.inputs[0])
    start.inputs[1].default_value = 25.
    scale = node('Math', -335, -241)
    scale.name = 'AirDepth'
    scale.operation = 'DIVIDE'
    wire(start.outputs[0], scale.inputs[0])
    scale.inputs[1].default_value = 4050.
    scale.use_clamp = True
    haze = node('Math', -167, -191)
    haze.operation = 'POWER'
    wire(scale.outputs[0], haze.inputs[0])
    haze.inputs[1].default_value = 1.38
    mul = node('Math', -142, 45)
    mul.operation = 'MULTIPLY'
    wire(haze.outputs[0], mul.inputs[0])
    # Expand only the horizon matte. Denoising mixes the last mountain
    # pixel with the sky, whereas the unfiltered Z pass makes a hard edge.
    grow = node('DilateErode',-127,377)
    grow.mode = 'DISTANCE'
    grow.inputs['Size'].default_value = 2
    far = node('Math',-499,540)
    far.operation = 'GREATER_THAN'
    wire(scale.outputs[0],far.inputs[0])
    far.inputs[1].default_value = .935
    horizon = node('Math',-303,511)
    horizon.operation = 'MULTIPLY'
    wire(sky_mask.outputs[0],horizon.inputs[0])
    wire(far.outputs[0],horizon.inputs[1])
    wire(horizon.outputs[0],grow.inputs[0])
    blur = node('Blur',47,313)
    blur.filter_type = 'GAUSS'
    blur.inputs['Size'].default_value = (3.,3.)
    wire(grow.outputs[0],blur.inputs[0])
    coverage = node('Math',224,357)
    coverage.operation = 'MAXIMUM'
    wire(sky_mask.outputs[0],coverage.inputs[0])
    wire(blur.outputs[0],coverage.inputs[1])
    wire(coverage.outputs[0],mul.inputs[1])
    mix = node('MixRGB', 92, -13)
    mix.name = 'Air'
    wire(mul.outputs[0], mix.inputs[0])
    wire(user.outputs['Image'], mix.inputs[1])
    glow = node('Glare', 347, -63)
    glow.glare_type = 'FOG_GLOW'
    glow.quality = 'HIGH'
    glow.inputs['Threshold'].default_value = 2.45
    glow.inputs['Strength'].default_value = .088
    glow.inputs['Size'].default_value = .44
    wire(mix.outputs[0], glow.inputs[0])
    wire(glow.outputs[0], node('Composite', 603, -119).inputs[0])


def align_entrance(scene, bearing):
    """Fixed profile angle on the foyer wall, with a selectable solar azimuth.

    Only use with the temporary render scene. The authored camera track
    and linked source files are never written back by the preview tool.
    """
    if not 110. <= bearing <= 185.:
        raise ValueError('Choose a southeast or southern bearing from 110 to 185 degrees')
    # Back-project the upper edge of the illuminated patch on the double
    # height wall. registration/shadow.py fits this ratio in plan space.
    from math import atan, degrees

    height = atan(.8457289488 * cos(radians(bearing + 9.88 - 180.)))
    a = radians(90. - bearing)
    sun = bpy.data.objects['xl_sun']
    sun.animation_data_clear()
    sun.rotation_euler = Vector((cos(height) * cos(a), cos(height) * sin(a), sin(height))).to_track_quat('Z', 'Y').to_euler()
    sun.data.energy = 7.25
    scene.view_settings.look = 'AgX - High Contrast'
    sun.data.angle = radians(.534)
    sun.data.color = (1., .812, .706)
    tree = scene.world.node_tree
    tree.animation_data_clear()
    rotation = next(n for n in tree.nodes if n.type=='VECTOR_ROTATE')
    rotation.inputs['Angle'].default_value = radians(90. - MOODS['day'][1] + bearing)
    bg = next(n for n in tree.nodes if n.type=='BACKGROUND')
    bg.inputs['Strength'].default_value = 1.28
    # Keep the practical lamps visible but reduce their diffuse fill.
    # A fresh file is opened for every rendering batch.
    lamps = [o for o in bpy.data.objects if o.type=='LIGHT' and o.name.startswith('xl_dx_')
             and o.data.type=='AREA']
    if not lamps:
        raise ValueError('Library fill lights are absent')
    for data in {o.data for o in lamps}:
        data.energy *= .094

    # In the source frame the far reading room appears dim.
    # Tint the two inner glazing surfaces very slightly toward green.
    for mat in bpy.data.materials:
        if mat.name=='xianlin_mat_duxia_strip_01':
            bs = next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            bs.inputs['Emission Strength'].default_value = .08
        if mat.name=='xianlin_mat_duxia_pinesmoke_01':
            trans = next(n for n in mat.node_tree.nodes if n.type=='BSDF_TRANSPARENT')
            trans.inputs['Color'].default_value = (.917, .965, .982, 1.)
    return dict(grid_azimuth_deg=bearing, elevation_deg=degrees(height),
                gain=1.28, lamp_fraction=.094, strip_emission=.08)


def plaza(scene,ev):
    """Test a clear afternoon on the L10 forecourt. Only for a fresh stills batch.

    Bearing and elevation come from registration/plaza.py. The air, thin-pane
    absorption and daylight lamp intensities are photographic approximations.
    """
    select(scene,'day',.413 if ev is None else ev)
    bearing,height=211.675821,42.718129
    az,alt=radians(bearing),radians(height)
    sun=bpy.data.objects['xl_sun']
    sun.animation_data_clear()
    direction=Vector((sin(az)*cos(alt),cos(az)*cos(alt),sin(alt)))
    sun.rotation_euler=direction.to_track_quat('Z','Y').to_euler()
    sun.data.angle=radians(.534)
    sun.data.color=(1.,.919,.776)
    sun.data.energy=6.48
    world=bpy.data.worlds.new('xl_sky_plaza')
    world.use_nodes=True
    world.mist_settings.depth=scene.world.mist_settings.depth
    tree=world.node_tree
    sky=tree.nodes.new('ShaderNodeTexSky')
    sky.sky_type='NISHITA'
    sky.sun_disc=False  # the Sun above supplies direct irradiance
    sky.sun_elevation=alt
    sky.sun_rotation=az
    sky.dust_density=.278
    sky.ozone_density=1.2
    sky.altitude=50.
    tone=tree.nodes.new('ShaderNodeVectorMath')
    tone.operation='MULTIPLY'
    tone.inputs[1].default_value=(.279,.679,1.264)
    tree.links.new(sky.outputs[0],tone.inputs[0])
    bg=next(n for n in tree.nodes if n.type=='BACKGROUND')
    bg.inputs['Strength'].default_value=.093
    tree.links.new(tone.outputs[0],bg.inputs['Color'])
    scene.world=world
    scene.node_tree.nodes['Air'].inputs[2].default_value=(.48,.622,.741,1.)
    scene.view_settings.look='AgX - High Contrast'

    lamps={o.data for o in bpy.data.objects if o.type=='LIGHT' and o.name.startswith('xl_dx_')
           and o.data.type=='AREA'}
    for lamp in lamps:
        lamp.energy*=.105
    # Very clear windows in the public bridge and cooler glass recessed
    # behind the aluminium fins do not transmit the same spectrum.
    for tag,c in [('clear',(.812,.903,.906)),('pinesmoke',(.829,.915,.942)),
                  ('window',(.881,.94,.961)),('slit',(.943,.977,.98))]:
        m=bpy.data.materials['xianlin_mat_duxia_'+tag+'_01']
        glass=next(n for n in m.node_tree.nodes if n.type=='BSDF_TRANSPARENT')
        glass.inputs['Color'].default_value=(*c,1.)
    for tag in ('light','strip'):
        m=bpy.data.materials['xianlin_mat_duxia_'+tag+'_01']
        mat=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        mat.inputs['Emission Strength'].default_value*=.19
    return dict(grid_azimuth_deg=bearing,elevation_deg=height,source='L10 east board')

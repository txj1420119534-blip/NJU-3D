"""Build the editable Pukou scene from arrays. CLI uses the locked bpy 4.5 LTS interpreter."""
import argparse
import json
from fnmatch import fnmatchcase
from math import sin, cos, radians, pi
from pathlib import Path
import sys
import time

import bpy
import numpy as np
from mathutils import Euler, Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"survey"))
from frame import grid, load, ANGLE
from sun import direction
ZERO=(0,0,0)


def linear(hexadecimal):
    col=np.array(tuple(bytes.fromhex(hexadecimal)),float)/255
    return (*np.where(col<.04045,col/12.92,((col+.055)/1.055)**2.4),1.)


def material(m):
    name="pukou_mat_"+m["name"]+"_01"
    a=bpy.data.materials.new(name)
    color=linear(m["srgb"]);style=m["style"]
    a.diffuse_color=color
    a.use_nodes=True
    n=a.node_tree.nodes; link=a.node_tree.links.new
    shader=n.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=color
    shader.inputs["Roughness"].default_value={
        "alloy":.32,"glass":.136,"water":.155,"window":.265,"leaf":.75,
        "wall":.635,"paver":.777,"grass":.895,"wood":.456,"concrete":.823}.get(style,.76)
    shader.inputs["Specular IOR Level"].default_value=.32
    if style=="curtain":
        # A single layer of glazing. A transparent branch preserves parallel
        # rays through flat architectural glass including the back view.
        shader.inputs["Roughness"].default_value=.114
        shader.inputs["Metallic"].default_value=.43
        shader.inputs["Coat Weight"].default_value=.54
        transparent=n.new("ShaderNodeBsdfTransparent")
        transparent.inputs["Color"].default_value=(.88,.93,.96,1)
        mix=n.new("ShaderNodeMixShader")
        mix.inputs[0].default_value=.62
        link(shader.outputs[0],mix.inputs[1])
        link(transparent.outputs[0],mix.inputs[2])
        link(mix.outputs[0],n.get("Material Output").inputs["Surface"])
        a["alpha_interchange"]=.40
        a.diffuse_color=(*color[:3],.40)
    elif style=="alloy":
        shader.inputs["Metallic"].default_value=.56
        if m["name"]=="mirror":
            shader.inputs["Metallic"].default_value=.83
            shader.inputs["Roughness"].default_value=.222
    elif style=="glass":
        shader.inputs["Transmission Weight"].default_value=.46
        shader.inputs["IOR"].default_value=1.43
        shader.inputs["Coat Weight"].default_value=.45
    elif style=="window":
        shader.inputs["Metallic"].default_value=.29
        shader.inputs["Coat Weight"].default_value=.53
    elif style=="water":
        shader.inputs["Metallic"].default_value=.24
        shader.inputs["Coat Weight"].default_value=.69
        shader.inputs["IOR"].default_value=1.33
    elif style=="leaf":
        shader.inputs["Specular IOR Level"].default_value=.18
    elif style=="beam":
        shader.inputs["Emission Color"].default_value=color
        shader.inputs["Emission Strength"].default_value=3.1
    if style in ("ceramic","courses"):
        # The tile course follows the wall, even on rotated towers and
        # instanced window returns. Horizontals share world-Z datums.
        def node(kind,x,y,op=None):
            value=n.new("ShaderNode"+kind)
            value.location=(x,y)
            if op:value.operation=op
            return value
        g=node("NewGeometry",-1440,42)
        tangent=node("VectorMath",-1210,18,"CROSS_PRODUCT")
        tangent.inputs[1].default_value=(0.,0.,1.)
        link(g.outputs["Normal"],tangent.inputs[0])
        along=node("VectorMath",-987,177,"DOT_PRODUCT")
        link(g.outputs["Position"],along.inputs[0])
        link(tangent.outputs["Vector"],along.inputs[1])
        axis=node("SeparateXYZ",-985,-136)
        link(g.outputs["Position"],axis.inputs[0])
        uv=node("CombineXYZ",-798,62)
        link(along.outputs["Value"],uv.inputs[0])
        link(axis.outputs["Z"],uv.inputs[1])
        tile=node("TexBrick",-573,180)
        link(uv.outputs[0],tile.inputs["Vector"])
        tile.offset=0
        w,h=(.215,.066) if style=="courses" else (.063,.133)
        for title,value in [("Color1",color),("Color2",(*(x*.937 for x in color[:3]),1.)),
                            ("Mortar",(*(x*.566 for x in color[:3]),1.)),
                            ("Brick Width",w),("Row Height",h),("Scale",1.),
                            ("Mortar Size",.0023),("Mortar Smooth",.87)]:
            tile.inputs[title].default_value=value
        # Merge the mortar into its average colour as it goes subpixel.
        ray=node("CameraData",-990,530)
        attenuation=node("MapRange",-730,634)
        link(ray.outputs["View Distance"],attenuation.inputs["Value"])
        attenuation.inputs["From Min"].default_value=4.7
        attenuation.inputs["From Max"].default_value=27.
        mix=node("MixRGB",-225,397)
        link(attenuation.outputs["Result"],mix.inputs[0])
        link(tile.outputs["Color"],mix.inputs[1])
        mix.inputs[2].default_value=(*(x*.934 for x in color[:3]),1.)
        link(mix.outputs[0],shader.inputs["Base Color"])
        shader.inputs["Roughness"].default_value=.453
        shader.inputs["Coat Weight"].default_value=.135
    if style=="wood":
        shader.inputs["Coat Weight"].default_value=.187
        shader.inputs["Coat Roughness"].default_value=.335
    if style in ("leaf","wall","grass","paver","asphalt","water","wood","concrete"):
        coords=n.new("ShaderNodeTexCoord");coords.location=(-1020,80)
        noise=n.new("ShaderNodeTexNoise");noise.location=(-795,80)
        noise.inputs["Scale"].default_value={"wall":5,"leaf":3.8,"water":1.73,"grass":1.95,"asphalt":36,"wood":3.54,"concrete":6.41}.get(style,12)
        noise.inputs["Detail"].default_value=4
        noise.inputs["Roughness"].default_value=.72
        if style=="wood":
            # Stretched grain in local coordinates. Narrower along the boards,
            # wide variation across edges and along the depth of the stage.
            axis=n.new("ShaderNodeVectorMath");axis.operation="MULTIPLY";axis.location=(-1011,-294)
            axis.inputs[1].default_value=(.71,13.2,19.4)
            link(coords.outputs["Object"],axis.inputs[0])
            link(axis.outputs[0],noise.inputs["Vector"])
        else:
            link(coords.outputs["Object"],noise.inputs["Vector"])
        if style!="water":
            variation={"grass":.48,"wall":.086,"paver":.15,"leaf":.36,"concrete":.137,"wood":.177}.get(style,.25)
            ramp=n.new("ShaderNodeValToRGB");ramp.location=(-486,200)
            a1,a2=ramp.color_ramp.elements
            a1.position=.29;a2.position=.69
            a1.color=(*(float(i)*(1-variation) for i in color[:3]),1)
            a2.color=(*(float(i)*(1+variation) for i in color[:3]),1)
            link(noise.outputs["Fac"],ramp.inputs["Fac"]);link(ramp.outputs["Color"],shader.inputs["Base Color"])
        if style!="leaf" or m["name"].startswith("leaf"):
            bump=n.new("ShaderNodeBump");bump.location=(-430,-124)
            bump.inputs["Distance"].default_value={"wall":.003,"grass":.035,"water":.064,"leaf":.11,"concrete":.005,"wood":.0011}.get(style,.009)
            bump.inputs["Strength"].default_value=.58 if style=="leaf" else .27
            link(noise.outputs["Fac"],bump.inputs["Height"])
            link(bump.outputs["Normal"],shader.inputs["Normal"])
    return a


def orchard_lights(scene):
    import orchard
    for i,(cy,z,_) in orchard.ANNEX.items():
        for j in range(3):
            for side in (-1,1):
                lamp=bpy.data.lights.new("Annex","AREA")
                lamp.shape="RECTANGLE"
                lamp.size=.274
                lamp.size_y=1.225
                lamp.energy=55.
                lamp.color=(1.,.973,.911)
                obj=bpy.data.objects.new(f"pukou_lobby_light_{i}_{j}_{side}",lamp)
                obj.location=(*grid(orchard.FRONT-1.613-j*2.353,cy+1.915*side),z+3.233)
                obj.rotation_euler.z=radians(ANGLE)
                scene.collection.objects.link(obj)


def loggia_lights(scene,sites):
    """Nominal proxy for the fluorescent diffuser, 19 mm below its lens."""
    import gables as g
    collection=bpy.data.collections.new("北廊照明 · 假设开灯")
    scene.collection.children.link(collection)
    for i,j,k,x,y,z,_,_ in sites["ports"]:
        name=f"pukou_home_{i:02}_{j+1}_{k+1}"
        src=bpy.data.lights.new(name,"AREA")
        src.shape="RECTANGLE"
        src.size=.788
        src.size_y=.148
        src.energy=22.
        src.color=(1.,.958,.889)
        obj=bpy.data.objects.new(name+"_light",src)
        back=sites["foot"]-7.061
        obj.location=(*grid(x+g.S*back,y-g.C*back),z+2.9355)
        obj.rotation_euler.z=radians(ANGLE)+g.ANGLE
        collection.objects.link(obj)


def lixing_lights(scene):
    """Four temporary lights 19 mm below the four flush fixtures."""
    import lixing as a
    collection=bpy.data.collections.new("力行馆南廊 · 假设开灯")
    scene.collection.children.link(collection)
    for n in range(4):
        name=f"pukou_lixing_{n+1}"
        src=bpy.data.lights.new(name,"AREA")
        src.shape="RECTANGLE"
        src.size=.518
        src.size_y=.47
        src.energy=37.
        src.color=(1.,.956,.897)
        obj=bpy.data.objects.new(name+"_light",src)
        x=.5*a.PIER+a.BAY*(n+.5)
        obj.location=(*grid(*a.world(x,1.348)),a.BEAM-.1695)
        obj.rotation_euler.z=radians(ANGLE)+a.ANGLE
        collection.objects.link(obj)


def atelier_lights(scene):
    # Two existing ceiling discs at -334.19 - 2.762 m. Position area
    # sources just below the diffusers, inside the estimated vestibule.
    for side in (-1,1):
        disk=bpy.data.lights.new("Art vestibule","AREA")
        disk.shape="DISK"
        disk.size=.276
        disk.energy=79.
        disk.color=(1.,.883,.724)
        obj=bpy.data.objects.new("pukou_atelier_light_"+("e" if side>0 else "w"),disk)
        obj.location=(*grid(-241+side*.781,-336.952),1.715)
        scene.collection.objects.link(obj)


def lights(scene):
    world=bpy.data.worlds.new("Pukou · early autumn")
    world.use_nodes=True
    tree=world.node_tree
    sky=tree.nodes.new("ShaderNodeTexSky");sky.location=(-550,110)
    sky.sky_type="NISHITA";sky.sun_disc=False
    sky.sun_elevation=radians(32);sky.sun_rotation=radians(150)
    sky.air_density=1.36;sky.dust_density=1.32;sky.ozone_density=1.32
    bg=tree.nodes.get("Background")
    bg.inputs["Strength"].default_value=.267
    tree.links.new(sky.outputs["Color"],bg.inputs[0])
    scene.world=world
    light=bpy.data.lights.new("Late sun","SUN")
    light.energy=3.8;light.angle=radians(3.4);light.color=(1,.85,.68)
    obj=bpy.data.objects.new("pukou_sun",light)
    obj.rotation_euler=Vector((-.5,.84,-.73)).to_track_quat("-Z","Y").to_euler()
    scene.collection.objects.link(obj)
    # The indoor fit-out is conjectural. Area lights sit below the ceiling blades.
    for i,(x,y,z,w,d,power) in enumerate([
        (0,6.2,11.35,11.4,10,6300),(-11.7,11,3.82,6,4,1760),(20.2,10,3.82,12,7,3150),
        (7.5,22.3,11.33,23,8,4920),(7.5,37.5,11.33,26,10,5710),
        (7.5,53.3,11.33,24,10,5780),(8,65.3,11.39,24,10,10150),
        (-160,-225,4.56,13,3,3690),(-160,-221.3,5.16,18,4.4,2580),
        (-160,-215.4,5.47,17,8.9,3140),(-160,-209,5.43,18,3,1220),
        (-160,-209,.52,16,3.2,510),(-153,-217,4.52,3,10,660),
        (-167,-217,4.52,3,10,660)]):
        label="109" if i>=7 else "hall"
        area=bpy.data.lights.new(f"Room {label} {i}","AREA")
        area.shape="RECTANGLE";area.energy=power*(.54 if label=="109" else 1);area.size=w;area.size_y=d
        area.color=(1,.903,.784) if label=="109" else (1,.83,.64)
        o=bpy.data.objects.new(f"pukou_{label}_light_{i:02}",area)
        o.location=(*grid(x,y),z);o.rotation_euler.z=radians(ANGLE)
        scene.collection.objects.link(o)
    # Separate estimate for the arched gym. These area sources sit below
    # the pendant strips. Keep them out of the portable mesh exports.
    from vault import X,Y,Z,SCALE,place
    for j,(x,y,z,w,d,power) in enumerate(
            [(x,y,10.52,8.,8.,326) for x in (-15.,-5.,5.,15.) for y in (6.,18.,30.,42.,54.)]+
            [(x,-2.47,4.31,7.3,2.71,819) for x in (-24.,-14.,14.,24.)]+
            [(0.,1.855,5.62,9.81,3.21,204)]):
        area=bpy.data.lights.new(f"Fieldhouse {j}","AREA")
        area.shape="RECTANGLE";area.energy=power*SCALE**2;area.size=w*SCALE;area.size_y=d*SCALE
        area.color=(.967,.975,1.)
        obj=bpy.data.objects.new(f"pukou_gym_light_{j:02}",area)
        ax,ay,az=place(X+x,Y+y,Z+z)
        obj.location=(*grid(ax,ay),az);obj.rotation_euler.z=radians(ANGLE)
        scene.collection.objects.link(obj)
    # A low-power, upward soft source over each pair of suspended strips
    # approximates the indirect light missing from the two-bounce preview.
    for j in range(5):
        area=bpy.data.lights.new(f"Fieldhouse bounce {j}","AREA")
        area.shape="RECTANGLE";area.energy=345.*SCALE**2;area.size=32.*SCALE;area.size_y=8.5*SCALE
        area.color=(.729,.879,1.)
        obj=bpy.data.objects.new(f"pukou_gym_bounce_{j:02}",area)
        ax,ay,az=place(X,Y+6.+12*j,Z+11.02)
        obj.location=(*grid(ax,ay),az)
        obj.rotation_euler=(pi,0,radians(ANGLE))
        scene.collection.objects.link(obj)
    # Temporary reading room and classroom lamps under the suspended grid.
    import siyuan
    for j in range(24):
        x,y,z=siyuan.world(-43.19+(j%6)*7.63,34.34+(j//6)*7.53,9.036)
        area=bpy.data.lights.new(f"Reading {j}","AREA")
        area.shape="RECTANGLE";area.energy=184.;area.size=6.18;area.size_y=5.47
        area.color=(.976,.97,.946)
        obj=bpy.data.objects.new(f"pukou_library_light_{j:02}",area)
        obj.location=(*grid(x,y),z)
        obj.rotation_euler.z=radians(ANGLE+siyuan.AZ)
        scene.collection.objects.link(obj)
    # Dining hall ambient panels are aligned to the Jinling grid.
    # The light levels are representative and are not photometry.
    import dining
    for i,x in enumerate((.84,6.117,13.221,20.177,24.37)):
        for j,y in enumerate((0.,6.97,-6.97,14.21,-14.21,20.623,-20.623)):
            if not i and j:continue
            area=bpy.data.lights.new(f"Canteen {i} {j}","AREA")
            area.shape="RECTANGLE"
            area.size=3.647 if i in (0,4) else 6.352
            area.size_y=5.144 if j>=5 else 6.363
            area.energy=151. if i==4 else 205.
            area.color=(1.,.887,.716) if i==4 else (.976,.992,1.)
            obj=bpy.data.objects.new(f"pukou_dining_light_{i:02}_{j:02}",area)
            a,b,k=dining.world(x,y,dining.TOP+3.248)
            obj.location=(*grid(a,b),k)
            obj.rotation_euler.z=radians(ANGLE)+dining.ANGLE
            scene.collection.objects.link(obj)
    # Approximate interior lighting. Make every fixture separately editable.
    import residence
    for i in residence.PAIRS:
        _,_,_,_,_,_,_,_,_,landing=residence.layout(i)
        ceiling=landing+residence.portal(i)[-1]-residence.LIP
        positions=[(1.517,0.),(-3.77,0.)]+[(-3.66,4.377*v) for v in (-2,-1,1,2)]
        for j,(u,v) in enumerate(positions):
            area=bpy.data.lights.new(f"Residence {i} / {j}","AREA")
            area.shape="RECTANGLE"
            area.size=3.831 if j==0 else 5.33
            area.size_y=3.246 if j<=1 else 3.848
            area.energy=136. if j==0 else 193.
            area.color=(1.,.966,.913)
            obj=bpy.data.objects.new(f"pukou_home_light_{i}_{j:02}",area)
            a,b,k=dining.world(*residence.centre(i,u,v,ceiling-.135))
            obj.location=(*grid(a,b),k)
            obj.rotation_euler.z=radians(ANGLE)+dining.ANGLE
            scene.collection.objects.link(obj)
    # Diffuse light through the low side windows in the school's 1-22 front
    # panorama. The illumination is an artistic approximation.
    for side in (-1,1):
        area=bpy.data.lights.new("109 lateral daylight","AREA")
        area.shape="RECTANGLE";area.energy=459;area.size=2.28;area.size_y=6.8
        area.color=(.751,.851,1.)
        obj=bpy.data.objects.new("pukou_109_side_window",area)
        obj.location=(*grid(-160+side*9.79,-211.23),-1.583)
        obj.rotation_euler=(0,side*pi*.5,radians(ANGLE))
        scene.collection.objects.link(obj)


def daylight(scene,when):
    if not when:return
    sun=direction(when,ANGLE)
    source=bpy.data.objects["pukou_sun"]
    source.rotation_euler=(-Vector(sun["grid"])).to_track_quat("-Z","Y").to_euler()
    high=max(0,min(1,(sun["altitude_deg"]-12)/42))
    source.data.energy=2.32+1.91*high
    source.data.color=(1,.762+.163*high,.53+.337*high)
    node=next(n for n in scene.world.node_tree.nodes if n.type=="TEX_SKY")
    node.sun_elevation=radians(sun["altitude_deg"])
    # In 4.5 Nishita 0 is north (+Y) and +90 degrees is east (+X).
    node.sun_rotation=radians(sun["azimuth_grid_deg"])
    scene["sun_approximation"]=json.dumps(sun)
    print("Daylight",sun,flush=True)


def meshdata(name,v,f,ids,materials):
    m=bpy.data.meshes.new(name)
    m.vertices.add(len(v))
    m.vertices.foreach_set("co",np.ascontiguousarray(v,dtype=np.float32).ravel())
    m.loops.add(f.size);m.polygons.add(len(f))
    m.loops.foreach_set("vertex_index",np.ascontiguousarray(f,dtype=np.int32).ravel())
    m.polygons.foreach_set("loop_start",np.arange(0,f.size,3,dtype=np.int32))
    palette,local=np.unique(ids,return_inverse=True)
    for i in palette:m.materials.append(materials[int(i)])
    m.polygons.foreach_set("material_index",np.ascontiguousarray(local,dtype=np.int32))
    # Metric box projection on each face, independent unit scale, no lightmap claim.
    tri=v[f];normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    axis=np.argmax(np.abs(normal),axis=1)
    uv=np.empty((len(tri),3,2),dtype=np.float32)
    for a,axes in enumerate(((1,2),(0,2),(0,1))):
        mask=(axis==a)
        uv[mask]=tri[mask][:,:,axes]
    layer=m.uv_layers.new(name="UV0",do_init=False)
    layer.data.foreach_set("uv",uv.ravel())
    # Bulk polygon allocations default to smooth shading, even on disconnected boxes.
    if not name.startswith(("pukou_veg_", "pukou_prop_copse_", "pukou_prop_city_01_hills")):
        m.polygons.foreach_set("use_smooth",np.zeros(len(f),dtype=np.bool_))
    m.update(calc_edges=True)
    m["source_vertices"]=len(v);m["source_triangles"]=len(f)
    return m


def camera(scene,collection,key,cfg):
    cam=bpy.data.cameras.new(key)
    cam.lens=cfg["lens"];cam.sensor_width=36;cam.clip_start=.046;cam.clip_end=11700
    if cfg["ortho"]:
        cam.type="ORTHO";cam.ortho_scale=cfg["ortho"]
    obj=bpy.data.objects.new("pk_view_"+key,cam)
    collection.objects.link(obj)
    x,y,z=cfg["eye"];u,v,w=cfg["target"]
    obj.location=(*grid(x,y),z)
    delta=Vector((*grid(u-x,v-y),w-z))
    if abs(u-x)+abs(v-y)<.00001:
        obj.rotation_euler=(0,0,0)
    else:
        obj.rotation_euler=delta.to_track_quat("-Z","Y").to_euler()
    obj["location_name"]=cfg["title"]
    return obj


def settings(scene,width,samples,threads):
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1
    scene.render.engine="CYCLES"
    scene.render.threads_mode="FIXED";scene.render.threads=threads
    scene.cycles.device="CPU"
    scene.cycles.samples=samples;scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4;scene.cycles.diffuse_bounces=2;scene.cycles.glossy_bounces=2
    scene.cycles.transmission_bounces=3;scene.cycles.max_subdivisions=2
    scene.cycles.sample_clamp_indirect=4
    scene.cycles.seed=3901
    scene.render.resolution_percentage=100
    scene.render.resolution_x=width;scene.render.resolution_y=round(width*9/16)
    scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
    scene.render.film_transparent=False
    scene.view_settings.view_transform="AgX";scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=0.05


def assemble(root,output,threads,when=None):
    desc=load(root/"scene.json")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="浦口校区 · 中央大道"
    settings(scene,1024,16,threads)
    scene["survey_origin"]=desc["metadata"]["origin"]
    scene["grid_crs"]="EPSG:32650"
    scene["vertical_reference"]="Science hall entrance threshold estimate"
    scene["variant"]=desc["metadata"]["variant"]
    scene["evaluated_triangles"]=desc["evaluated_triangles"]
    bpy.data.texts.new("NOTICE.txt").write(desc["metadata"]["notice"])
    materials=[material(m) for m in desc["materials"]]
    collections={};parents={};layers={}
    for key,group in desc["assets"].items():
        layer=group["kind"]
        if layer not in layers:
            nm={"bld":"01 · Buildings","terrain":"02 · Ground","road":"03 · Routes","veg":"04 · Canopy",
                "prop":"05 · Street","context":"06 · Surroundings"}.get(layer,"07 · Life")
            layers[layer]=bpy.data.collections.new(nm)
            scene.collection.children.link(layers[layer])
        col=bpy.data.collections.new(group["title"]+" | "+key)
        layers[layer].children.link(col);collections[key]=col
        o=bpy.data.objects.new(group["id"],None);col.objects.link(o)
        o.location=(*grid(*group["xy"]),0)
        o.rotation_euler.z=radians(ANGLE)
        o.empty_display_type="PLAIN_AXES"; o.empty_display_size=.7
        o["asset_id"]=group["id"];o["source"]=group["ref"];o["confidence"]=group["confidence"]
        parents[key]=o
    with np.load(root/"meshes.npz",allow_pickle=False) as bundle:
        for part in desc["parts"]:
            k=part["key"];group=part["group"]
            x,y=desc["assets"][group]["xy"]
            v=bundle[k+"v"].copy()
            instances=part["instances"]
            if not instances:v[:,:2]-=(x,y)
            token=desc["assets"][group]["id"]+"_"+part["name"][len(group)+1:].lower()
            mesh=meshdata(token,v,bundle[k+"f"],bundle[k+"m"],materials)
            for i,row in enumerate(instances or [(x,y,0,0,1)]):
                u,t,z,angle,scale=row
                obj=bpy.data.objects.new(token+("_%04d"%i if instances else ""),mesh)
                collections[group].objects.link(obj)
                obj.parent=parents[group]
                obj.location=(u-x,t-y,z);obj.rotation_euler.z=angle;obj.scale=(scale,)*3
                obj["part"]=part["name"];obj["detail"]=part["detail"]
    # Independent photo-stage study. Nothing in this collection is
    # parented to an asset or included in permanent walking geometry.
    stage=desc["metadata"].get("works")
    if stage:
        layer=bpy.data.collections.new("09 · 教学楼 2026-10-30 · 临时防护网推定")
        scene.collection.children.link(layer)
        with np.load(root/stage["file"],allow_pickle=False) as source:
            mesh=meshdata("october_screen",source["v"],source["f"],source["m"],materials)
        obj=bpy.data.objects.new("教学楼防护网 · 范围待核",mesh)
        layer.objects.link(obj)
        obj.rotation_euler.z=radians(ANGLE)
        obj["source"]=stage["source"]
        obj["observed"]=stage["observed"]
        layer["view"]=stage["view"]
        scene["works_layer"]=layer.name
        layer.hide_viewport=True
        layer.hide_render=True
    lights(scene)
    if desc["metadata"].get("atelier"):
        atelier_lights(scene)
    if desc["metadata"].get("orchard"):
        orchard_lights(scene)
    if desc["metadata"].get("student_walk"):
        loggia_lights(scene,desc["metadata"]["student_walk"])
    if "lixing" in desc["assets"]:
        lixing_lights(scene)
    daylight(scene,when)
    col=bpy.data.collections.new("08 · Viewpoints");scene.collection.children.link(col)
    for key,cfg in desc["cameras"].items():camera(scene,col,key,cfg)
    scene.camera=bpy.data.objects.get("pk_view_Orbit") or bpy.data.objects.get("pk_view_ArtRoof")
    for s in bpy.data.screens:
        for area in s.areas:
            if area.type=="VIEW_3D":
                v=area.spaces.active
                v.clip_end=5000
                v.shading.color_type="MATERIAL"
                v.overlay.show_overlays=False
                v.region_3d.view_location=(-285,-18,0);v.region_3d.view_distance=1060
                v.region_3d.view_rotation=Euler((radians(44),0,radians(21))).to_quaternion()
    bpy.context.view_layer.update()
    if output.exists():raise FileExistsError(output)
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()),compress=True,check_existing=True)
    print("Saved",output,len(bpy.data.objects),"objects",flush=True)


# A view-only layer for inspecting actual modeled elevations. The saved blend
# always contains all the geometry. Only the camera sees the neutral background.
TWIN_SITE=("clipped_*","narrow_*","slender*","well_shrubs","tyre","corrugated",
           "car_port","cycle_port","drainage","service_paving",
           "vehicle_*","delivery_cycle*","delivery_pot*")
FACADES={
    "TwinOrtho":("twin",TWIN_SITE+("toe","shop_apron","market_steps","wings","parapets",
                     "flank_windows","market","kitchen","roof_tiles","rooftop","delivery_doors",
                     "notch","tower","court","well_ring","lane_shops","upper_shops",
                     "barrel_roof","air_handling")),
    **{f"Twin{side}Ortho":("twin",TWIN_SITE) for side in ("South","North","East","West")},
    "GateElevation":("south",("island","verge","stela","stone_letters",
                              "inscription_relief","gate_lanes","geometry")),
    "GateOrtho":("south",("island","verge","stela","stone_letters",
                          "inscription_relief","gate_lanes","geometry","guardhouses")),
    "StarOrtho":("star",("apron",)),
    "StarFrontOrtho":("star",("apron",)),
    "StarBackOrtho":("star",("apron",)),
    "HallOrtho":("hall",()),
    **{k:("yuhui",("apron","grooves","planting","yard_accents","yu_willow","yu_elm",
                   "yu_palm","yu_cycle0","yu_cycle1",*(f"shrub{j}" for j in range(10))))
       for k in ("YuhuiOrtho","YuhuiBackOrtho","YuhuiNorthOrtho","YuhuiSouthOrtho")},
    **{k:("siyuan",("parking","paving","court"))
       for k in ("LibraryOrtho","LibraryBackOrtho","LibrarySideOrtho","LibraryEastOrtho")},
    "HallEastOrtho":("hall",()),"HallBackOrtho":("hall",()),
    **{k:("teaching",("tiers","inlay","nosing","flights","lawn","courtyard_detail"))
       for k in ("TeachingOrtho","TeachingBackOrtho","TeachingNorthOrtho","TeachingSouthOrtho")},
    **{k:("gym",("island","palm","parking","verge","boxwood0","boxwood1","boxwood2"))
       for k in ("GymOrtho","GymBackOrtho","GymEastOrtho")},
    **{k:("xiping",("court_paths","garden","palm","shade0","shade1"))
       for k in ("XipingOrtho","XipingBackOrtho","XipingNorthOrtho","XipingSouthOrtho")},
    **{k:("south2",("concourse","paving_joints","rail_fence","shade0","shade1","fir0","fir1"))
       for k in ("SouthTwoOrtho","SouthTwoRearOrtho")},
    "Dorm15Ortho":("home15",()),
    **{f"Gable{i}{k}":(f"home{i:02}",()) for i in range(1,12)
       for k in ("Main","Rear","End","Return")},
    **{f"Hillside{side}Ortho":("century",()) for side in ("North","South","East","West")},
    **{"Orchard"+side+"Ortho":(asset,()) for side,asset in
       (("South","home13"),("Court","home14"),("North","home12"),
        ("West","home12"),("East","home15"),("Door","lobby14"))},
    **{k:("atelier",("body","fittings","portal","portal_trim","screens","backwall","backwall_trim",
                    "garden_walk","brickwork","garden_stone"))
       for k in ("ArtGalleryOrtho","ArtReverseOrtho")},
    "ArtMoonOrtho":("atelier",("body","fittings","gallery","fretwork","inscriptions","backwall",
                              "backwall_trim","garden_walk","brickwork","garden_stone")),
    "ArtSalonOrtho":("salon",("court","ground_trim")),
    "ArtGateOrtho":("porch",()),
    **{"Lixing"+k:("lixing",("hedge_*","tussock_*","sapling","beds"))
       for k in ("South","North","Left","Right")},
    "Dorm25Ortho":("home25",()),
    **{k:("home23",("street_apron","parking",*(f"rotunda_hedge{j}" for j in range(3)),
                   *(f"student_bike_{col}" for col in ("chrome","teal","car_red","blue"))))
       for k in ("DormOrtho","DormNorthOrtho","DormSouthOrtho","DormRearOrtho")},
    **{k:("dining15",("forecourt","drains","fork_lamp","cycle_chrome","cycle_blue","cycle_black"))
       for k in ("DiningOrtho","DiningRearOrtho","DiningSouthOrtho","DiningNorthOrtho")},
}


def elevation_world(world):
    paper=world.copy()
    tree=paper.node_tree
    camera=tree.nodes.new("ShaderNodeLightPath")
    plain=tree.nodes.new("ShaderNodeBackground")
    plain.inputs[0].default_value=(.263,.318,.344,1)
    plain.inputs[1].default_value=1.21
    blend=tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(camera.outputs["Is Camera Ray"],blend.inputs[0])
    tree.links.new(tree.nodes["Background"].outputs[0],blend.inputs[1])
    tree.links.new(plain.outputs[0],blend.inputs[2])
    out=next(n for n in tree.nodes if n.type=="OUTPUT_WORLD" and n.is_active_output)
    tree.links.new(blend.outputs[0],out.inputs["Surface"])
    return paper


def margin(scene,camera,objects):
    """Check the four page margins on the visible layer, in image fractions."""
    from bpy_extras.object_utils import world_to_camera_view
    points=[world_to_camera_view(scene,camera,obj.matrix_world@Vector(corner))
            for obj,_,_ in objects if not obj.hide_render for corner in obj.bound_box]
    if not points or min(v.z for v in points)<camera.data.clip_start:
        raise ValueError("missing layer or behind camera "+camera.name)
    x,y,_=np.asarray(points).T
    margins=[float(x.min()),float(1-x.max()),float(y.min()),float(1-y.max())]
    if min(margins)<.012:
        raise ValueError("cropped orthographic view "+camera.name+" "+str(margins))
    return margins


def render(path,folder,views,width,samples,threads,when=None):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    settings(scene,width,samples,threads)
    daylight(scene,when)
    folder.mkdir(parents=True,exist_ok=False)
    scene.render.use_persistent_data=True
    results=[]
    original=scene.world
    plain=elevation_world(original) if set(views).intersection(FACADES) else None
    objects=[(o,o["part"],o.hide_render) for o in scene.objects if "part" in o]
    prior=None
    for key in views:
        start=time.time()
        if "works_layer" in scene:
            stage=bpy.data.collections[scene["works_layer"]]
            stage.hide_render=key!=stage["view"]
            stage.hide_viewport=stage.hide_render
        cam=bpy.data.objects.get("pk_view_"+key)
        if not cam:raise ValueError(key)
        layer=FACADES.get(key)
        if prior!=layer:
            group,skip=layer or ("",())
            for obj,part,hidden in objects:
                owner,_,detail=part.partition("_")
                # Use families for trees, bicycles and vehicles. A new
                # prototype must not leak through an orthographic opening.
                obj.hide_render=hidden or bool(layer and
                    (owner!=group or any(fnmatchcase(detail,k) for k in skip)))
            scene.world=plain if layer else original
            prior=layer
        if layer and (cam.data.type!="ORTHO" or not any(not o.hide_render for o,_,_ in objects)):
            raise ValueError("Invalid elevation "+key)
        scene.camera=cam
        scene.render.filepath=str((folder/(key+".png")).resolve())
        bpy.context.view_layer.update()
        framing=margin(scene,cam,objects) if layer else None
        if "FINISHED" not in bpy.ops.render.render(write_still=True):raise RuntimeError(key)
        image=bpy.data.images.load(scene.render.filepath)
        pixels=np.empty(image.size[0]*image.size[1]*4,dtype=np.float32)
        image.pixels.foreach_get(pixels)
        rgb=pixels.reshape((-1,4))[:,:3]
        if not np.isfinite(rgb).all() or rgb.std()<.008:raise ValueError(key)
        results.append(dict(camera=key,elevation_layer=layer,bounds_margins=framing,
                            width=image.size[0],height=image.size[1],samples=samples,
                            elapsed=round(time.time()-start,3),std=round(float(rgb.std()),4)))
        print("Measured",results[-1],flush=True)
        bpy.data.images.remove(image)
    scene.world=original
    for obj,_,hidden in objects:obj.hide_render=hidden
    (folder/"render.json").write_text(json.dumps(results,indent=2))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("mode",choices=("build","render"))
    ap.add_argument("input",type=Path)
    ap.add_argument("output",type=Path)
    ap.add_argument("views",nargs="*")
    ap.add_argument("-w","--width",type=int,default=640)
    ap.add_argument("-s","--samples",type=int,default=4)
    ap.add_argument("--threads",type=int,default=2)
    ap.add_argument("--sun",help="Local China time for daylight YYYY-MM-DDTHH:MM")
    a=ap.parse_args()
    if a.mode=="build":assemble(a.input,a.output,a.threads,a.sun)
    elif not a.views:ap.error("specify camera names")
    else:render(a.input,a.output,a.views,a.width,a.samples,a.threads,a.sun)

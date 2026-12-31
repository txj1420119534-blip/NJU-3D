"""Build the editable Pukou scene from arrays. CLI uses the locked bpy 4.5 LTS interpreter."""
import argparse
import json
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
import lecture_site as chamber
import plaza
import octagon
from sun import direction
from elevation_layers import FACADES,shown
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
    if m["name"] in ("terrazzo","gallery_stone"):
        shader.inputs["Roughness"].default_value=.295
        shader.inputs["Coat Weight"].default_value=.25
        shader.inputs["Coat Roughness"].default_value=.318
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
        if m["name"]=="yun_pool":
            shader.inputs["Metallic"].default_value=0.
            shader.inputs["Coat Weight"].default_value=0.
            shader.inputs["Specular IOR Level"].default_value=.5
            shader.inputs["Roughness"].default_value=.133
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
        if m["name"] in ("terrazzo","gallery_stone"):
            noise.inputs["Scale"].default_value=133.
            noise.inputs["Detail"].default_value=2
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
            if m["name"] in ("terrazzo","gallery_stone"):
                bump.inputs["Distance"].default_value=.00016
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


def eighth_lights(scene):
    """Reversible lighting below the porch and behind the street glass."""
    import upper as a
    layer=bpy.data.collections.new("原八食堂东廊 · 假设开灯")
    scene.collection.children.link(layer)
    for i,(u,v,z,w,power) in enumerate([
            *((u,v,a.SOFFIT-.141,.317,47.) for v in (1.361,5.84) for u in (-2.806,2.806)),
            *((6.218+x,2.032,a.FLOOR+2.851,.654,81.) for x in (-.815,.815))]):
        light=bpy.data.lights.new(f"pukou_eighth_{i+1}","AREA")
        light.shape="DISK"
        light.size=w
        light.energy=power
        light.color=(1.,.936,.843)
        obj=bpy.data.objects.new(light.name+"_light",light)
        obj.location=(*grid(*a.world(u,v)),z)
        layer.objects.link(obj)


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


def passage_lights(scene):
    collection=bpy.data.collections.new("B、C 区 · 穿堂灯光推定")
    scene.collection.children.link(collection)
    for lane in plaza.ARCHES:
        for k,e in enumerate(plaza.PASSAGE_LAMPS):
            x,y,z=plaza.world((lane.left+lane.right)/2,-e,2.296)
            light=bpy.data.lights.new("Covered passage","AREA")
            light.shape="RECTANGLE"
            light.energy=(32.,97.,116.,92.,72.,36.)[k]
            light.size=1.087
            light.size_y=.155
            light.color=(1.,.919,.834)
            obj=bpy.data.objects.new(f"pukou_{lane.key}_downlight_{k}",light)
            obj.location=(*grid(x,y),z)
            obj.rotation_euler.z=radians(ANGLE)+plaza.ANGLE
            collection.objects.link(obj)


def atrium_lights(scene):
    collection=bpy.data.collections.new("八角楼 · 天井与廊灯推定")
    scene.collection.children.link(collection)
    inst=[]
    for i in range(4):
        for x,y,h,w,d,power in ((-1.419,4.731,2.586,1.634,1.992,51.),
                                 (-1.819,8.294,2.59,1.981,2.615,42.),
                                 (-1.807,6.41,7.005,2.171,4.317,65.)):
            inst.append((*octagon.in_arm(i,x,y),h,w,d,power,octagon.at_angle(i)))
    inst.extend(((0.,0.,7.968,3.233,3.233,469.,pi/4),
                 (13.281,1.771,4.05,3.16,2.365,42.,0.),
                 (17.679,.834,6.916,3.433,1.146,43.,0.),
                 (20.795,1.782,6.913,3.919,2.086,56.,0.),
                 (12.414,1.686,6.912,3.677,1.875,44.,0.),
                 (-15.481,-1.772,6.983,5.774,2.088,62.,0.),
                 (-17.064,-1.577,3.739,3.113,1.896,39.,0.)))
    for k,(u,v,h,w,d,power,yaw) in enumerate(inst):
        x,y,z=octagon.world(u,v,octagon.FLOOR+h)
        light=bpy.data.lights.new(f"Octagon {k:02}","AREA")
        light.shape="RECTANGLE"
        light.size=w
        light.size_y=d
        light.energy=power
        light.color=(1.,.939,.855) if k!=12 else (.927,.962,1.)
        obj=bpy.data.objects.new(f"pukou_octagon_area_{k:02}",light)
        obj.location=(*grid(x,y),z)
        obj.rotation_euler.z=radians(ANGLE)+plaza.ANGLE+yaw
        collection.objects.link(obj)


def foyer_lights(scene):
    collection=bpy.data.collections.new("二区 109 · 门厅照明推定")
    scene.collection.children.link(collection)
    for k,(u,e,w,d,power) in enumerate(((22.1,31.98,2.,4.012,44.),
                                       (25.246,31.98,2.375,4.401,168.),
                                       (28.34,32.218,4.,4.516,292.),
                                       (28.773,34.621,2.4,1.13,56.))):
        light=bpy.data.lights.new(f"A landing {k}","AREA")
        light.shape="RECTANGLE";light.energy=power
        light.size=w;light.size_y=d;light.color=(1.,.963,.934)
        obj=bpy.data.objects.new(f"pukou_a_foyer_{k:02}",light)
        x,y,z=plaza.world(u,-e,2.219)
        obj.location=(*grid(x,y),z);obj.rotation_euler.z=radians(ANGLE)+plaza.ANGLE
        collection.objects.link(obj)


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
        (*chamber.world(0.,-6.524,6.161),8.,2.21,2480),
        (*chamber.world(0.,-2.916,6.785),15.,3.2,1977),
        (*chamber.world(0.,1.389,6.737),14.,6.1,2661),
        (*chamber.world(0.,7.714,6.859),10.,3.1,1114),
        (*chamber.world(0.,9.094,3.492),8.,1.4,301),
        (*chamber.world(6.78,.069,6.544),2.4,8.2,501),
        (*chamber.world(-6.78,.069,6.544),2.4,8.2,501)]):
        label="109" if i>=7 else "hall"
        area=bpy.data.lights.new(f"Room {label} {i}","AREA")
        area.shape="RECTANGLE";area.energy=power*(.193 if label=="109" else 1);area.size=w;area.size_y=d
        area.color=(1,.903,.784) if label=="109" else (1,.83,.64)
        o=bpy.data.objects.new(f"pukou_{label}_light_{i:02}",area)
        o.location=(*grid(x,y),z)
        o.rotation_euler.z=radians(ANGLE)+(chamber.ANGLE if label=="109" else 0.)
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
            a,b,k=dining.meal_world(x,y,dining.TOP+3.248)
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
        area.shape="RECTANGLE";area.energy=346;area.size=1.829;area.size_y=4.492
        area.color=(.751,.851,1.)
        obj=bpy.data.objects.new("pukou_109_side_window",area)
        x,y,z=chamber.world(side*6.445,7.617,2.36)
        obj.location=(*grid(x,y),z)
        obj.rotation_euler=(0,side*pi*.5,radians(ANGLE)+chamber.ANGLE+side*pi/4)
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


def assemble(root,output,threads,when=None,*,compress=True):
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
    if "room109" in desc["assets"]:foyer_lights(scene)
    if desc["metadata"].get("teaching_bank"):passage_lights(scene)
    if desc["metadata"].get("octagon"):atrium_lights(scene)
    if desc["metadata"].get("atelier"):
        atelier_lights(scene)
    if desc["metadata"].get("orchard"):
        orchard_lights(scene)
    if desc["metadata"].get("student_walk"):
        loggia_lights(scene,desc["metadata"]["student_walk"])
    if "lixing" in desc["assets"]:
        lixing_lights(scene)
    if desc["metadata"].get("eighth"):
        eighth_lights(scene)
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
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()),compress=compress,check_existing=True)
    print("Saved",output,len(bpy.data.objects),"objects",flush=True)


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
    if min(margins)<.012 and camera.data.type=="ORTHO":
        # The avenue-frame bounding box includes empty corners around
        # rotated roofs. For an orthographic view each projected extreme
        # is attained by a vertex. Retain the same clip and margin tests.
        exact=[]
        inv=camera.matrix_world.normalized().inverted()
        for obj,_,_ in objects:
            if obj.hide_render:continue
            if obj.type!="MESH" or obj.modifiers or obj.data.shape_keys:
                raise ValueError("unsupported orthographic bounds "+obj.name)
            coords=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
            obj.data.vertices.foreach_get("co",coords)
            vertices=coords.reshape(-1,3)
            v=vertices@np.asarray(inv@obj.matrix_world)[:3,:3].T
            for j in np.unique(np.r_[v.argmin(axis=0),v.argmax(axis=0)]):
                exact.append(world_to_camera_view(scene,camera,obj.matrix_world@Vector(vertices[j])))
        x,y,z=np.asarray(exact).T
        if not np.isfinite(exact).all() or z.min()<camera.data.clip_start or z.max()>camera.data.clip_end:
            raise ValueError("invalid orthographic depth "+camera.name)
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
            for obj,part,hidden in objects:
                obj.hide_render=hidden or not shown(part,layer)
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
    ap.add_argument("--raw-blend",action="store_true",
                    help="Save an uncompressed project when preparing a solid archive")
    ap.add_argument("--sun",help="Local China time for daylight YYYY-MM-DDTHH:MM")
    a=ap.parse_args()
    if a.raw_blend and a.mode!="build":ap.error("--raw-blend applies to build")
    if a.mode=="build":assemble(a.input,a.output,a.threads,a.sun,compress=not a.raw_blend)
    elif not a.views:ap.error("specify camera names")
    else:render(a.input,a.output,a.views,a.width,a.samples,a.threads,a.sun)

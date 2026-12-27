"""A local metric study of Du Xia Library, with separate datum markers.

Run under the GIS interpreter to project/triangulate. Pass the resulting JSON
to the bpy interpreter to build a new study folder. The three bands are
drawing readings, not verified slabs or facade geometry.
"""
import sys,json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BUILDING=14737621
WATER=608727939
SOUTH=1985941955
EAST=10132414869

def write(path,data):
    with path.open('x') as f:
        json.dump(data,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')

def project(dest):
    import hashlib
    from pyproj import Transformer
    import shapely as sh
    geo=HERE/'metric/library-lake.geojson'
    data=json.loads(geo.read_text())
    raw={o['properties']['id']:o['geometry']['coordinates'] for o in data['features']}
    trans=Transformer.from_crs(4326,32650,always_xy=True)
    origin=trans.transform(*raw[SOUTH])
    def xy(q):
        x,y=trans.transform(*q)
        return x-origin[0],y-origin[1]
    def polygon(k):
        ext,*holes=[[xy(q)for q in ring]for ring in raw[k]]
        p=sh.orient_polygons(sh.Polygon(ext,holes))
        if not p.is_valid:raise ValueError(k)
        return p
    def mesh(p):
        if not p.is_valid:raise ValueError('Invalid polygon')
        triangles=sh.constrained_delaunay_triangles(p)
        if abs(p.area-sum(x.area for x in triangles.geoms))>.0001:raise ValueError('Area drift')
        vertices={}
        def index(points):return [vertices.setdefault(x,len(vertices))for x in list(points.coords)[:-1]]
        loops=[index(x) for x in (p.exterior,*p.interiors)]
        faces=[index(sh.orient_polygons(x).exterior) for x in triangles.geoms]
        return dict(points=list(vertices),loops=loops,faces=faces,area=p.area)
    main=polygon(BUILDING)
    water=polygon(WATER)
    boundary=sh.orient_polygons(sh.box(-100,-73,157,111).difference(water))
    if len(main.interiors)!=1 or len(boundary.interiors)!=1:raise ValueError('Unexpected ring count')
    if not 8<main.distance(water)<8.1:raise ValueError('Shore changed')
    levels=json.loads((HERE/'metric/levels.json').read_text())
    refs=[float(levels[k]['reading']) for k in ['2','3','5']]
    write(dest,dict(attribution=data['attribution'],license=data['license'],crs='EPSG:32650',
                    source_sha256=hashlib.sha256(geo.read_bytes()).hexdigest(),
                    temporary_xy_origin=origin,local_reference='OSM 1985941955, provisional Z0, no vertical datum',
                    building=mesh(main),water=mesh(water),land=mesh(boundary),
                    marks=[xy(raw[k]) for k in [SOUTH,EAST]],levels=refs,
                    closest_m=main.distance(water)))

def build(path,out,width,samples):
    import bpy,bmesh
    from mathutils import Vector
    out.mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='Xianlin | Du Xia | Diagram'
    d=json.loads(path.read_text())
    s.unit_settings.system='METRIC'
    s.unit_settings.length_unit='METERS'
    for key in ['attribution','license','crs','temporary_xy_origin','local_reference','source_sha256']:
        s[key]=d[key]
    s['limits']='Reference mass stops at 5F. The roof, entrance heights and water level are unknown.'
    world=bpy.data.worlds.new('Diffuse sky')
    world.use_nodes=True
    light=world.node_tree.nodes.get('Background')
    light.inputs[0].default_value=(.695,.816,1,1)
    light.inputs[1].default_value=.62
    s.world=world
    def material(name,col,rough=.65,metal=0.):
        m=bpy.data.materials.new('xl_mat_'+name+'_01')
        m.use_nodes=True
        m.diffuse_color=(*col,1)
        node=m.node_tree.nodes.get('Principled BSDF')
        for k,val in [('Base Color',m.diffuse_color),('Roughness',rough),('Metallic',metal)]:
            node.inputs[k].default_value=val
        return m
    card=material('ivory',(.85,.747,.582))
    land=material('paper',(.38,.45,.393))
    water=material('lake',(.021,.216,.275),.255,.24)
    marker=material('vermilion',(.78,.092,.021),.3)
    rim=material('brass',(.74,.369,.13),.33,.46)
    grass=material('base',(.104,.165,.159))
    def extrude(key,patch,low,up,finish,bevel=.07):
        v=patch['points']
        n=len(v)
        co=[(x,y,z)for z in [low,up]for x,y in v]
        f=[list(reversed(t))for t in patch['faces']]+[[i+n for i in t] for t in patch['faces']]
        for ring in patch['loops']:
            for i,j in zip(ring,ring[1:]+ring[:1]):
                f.append([i,j,j+n,i+n])
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata(co,[],f)
        mesh.update()
        if mesh.validate():raise ValueError('Mesh correction '+key)
        ob=bpy.data.objects.new(key,mesh)
        s.collection.objects.link(ob)
        ob.data.materials.append(finish)
        if bevel:
            mod=ob.modifiers.new('Study edge','BEVEL')
            mod.width=bevel;mod.segments=3
        return ob
    extrude('xl_site_paper_01',d['land'],-2,0,land)
    extrude('xl_water_lizhao_01',d['water'],-1.95,-.38,water)
    base=0
    for i,level in enumerate(d['levels']):
        tag=str(i+1)
        block=extrude('xl_mass_duxia_'+tag,d['building'],base,level-.2,card,.1)
        block['study_only']='Same map footprint repeated for reading the height markers.'
        datum=extrude('xl_ref_level_'+tag,d['building'],level-.2,level,rim,.025)
        datum['level_reference_m']=level
        base=level
    for tag,(x,y) in zip(['south','lake'],d['marks']):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.34,depth=24,location=(x,y,12))
        pin=bpy.context.object
        pin.name='xl_ref_'+tag+'_xy'
        pin.data.materials.append(marker)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=1.55,location=(x,y,24))
        head=bpy.context.object
        head.name=pin.name+'_pin'
        head.data.materials.append(marker)
        bpy.ops.object.shade_smooth()
    # Fifty metres, five equal bars, +Y toward grid north.
    for j in range(5):
        bpy.ops.mesh.primitive_cube_add(location=(-81+10*j,-52,.05),scale=(5,.61,.05))
        ob=bpy.context.object
        ob.name=f'xl_ref_10m_{j}'
        ob.data.materials.append([grass,card][j%2])
    bpy.ops.object.light_add(type='SUN',location=(0,0,150))
    key=bpy.context.object
    key.rotation_euler=Vector((-.65,.52,-.86)).to_track_quat('-Z','Y').to_euler()
    key.data.energy=3.4
    key.data.angle=.16
    key.data.color=(1,.879,.741)
    def camera(name,loc,to,wide):
        bpy.ops.object.camera_add(location=loc)
        c=bpy.context.object
        c.name=name
        c.data.type='ORTHO'
        c.data.ortho_scale=wide
        c.data.clip_end=2000.
        c.rotation_euler=(Vector(to)-c.location).to_track_quat('-Z','Y').to_euler()
        return c
    a=camera('site',(26,19,500),(26,19,0),312)
    b=camera('lake',(190,-255,209),(25,20,2.5),358)
    s.camera=b
    s.render.engine='CYCLES'
    s.cycles.samples=samples
    s.cycles.use_denoising=True
    s.render.threads_mode='FIXED'
    s.render.threads=2
    s.render.resolution_percentage=100
    s.render.resolution_x=width
    s.render.resolution_y=round(width/1.5)
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.render.image_settings.file_format='PNG'
    s.render.film_transparent=True
    diagram=out/'duxia.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(diagram),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(diagram),use_scripts=False,load_ui=False)
    s=bpy.context.scene
    checked={}
    for obj in s.objects:
        if obj.type!='MESH':continue
        mesh=bmesh.new()
        mesh.from_mesh(obj.data)
        mesh.transform(obj.matrix_world)
        volume=mesh.calc_volume(signed=True)
        if volume<=0 or any(not e.is_manifold or not e.is_contiguous for e in mesh.edges):raise ValueError(obj.name)
        mesh.free()
        checked[obj.name]=volume
    mass=sum(v for k,v in checked.items()if k.startswith(('xl_mass','xl_ref_level')))
    if abs(mass-d['building']['area']*d['levels'][-1])>.35:raise ValueError('Wrong extruded volume')
    write(out/'verified.json',dict(crs=s['crs'],layers=d['levels'],study_landscape=True,
          mesh_volume_m3=checked,closest_m=d['closest_m'],source_sha256=s['source_sha256'],attribution=s['attribution']))
    for name in ('lake','site'):
        s.camera=s.objects[name]
        s.render.filepath=str(out/(name+'.png'))
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    if len(sys.argv)==2:project(Path(sys.argv[1]))
    elif len(sys.argv)==5:build(Path(sys.argv[1]),Path(sys.argv[2]).resolve(),int(sys.argv[3]),int(sys.argv[4]))
    else:raise SystemExit('block.py METRIC.json [NEW_OUTPUT WIDTH SAMPLES]')

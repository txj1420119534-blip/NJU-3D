"""Verify a packed exterior model and both interchange files in clean Blender scenes."""
import json
from pathlib import Path
import sys
import time
import resource
import bpy
import bmesh
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'tools'))
from exchange import require, triples
from texture_check import source_of

ASSET = 'gulou_bld_north_01'


def texture_maps(materials, fmt):
    maps = {}
    for name in sorted(materials):
        mat = bpy.data.materials[name]
        out = next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
        shader = source_of(out.inputs['Surface'],'BSDF_PRINCIPLED','BSDF')
        for key in ('Base Color','Normal','Roughness'):
            socket = shader.inputs[key]
            if not socket.is_linked:
                continue
            if key=='Normal':
                socket = source_of(socket,'NORMAL_MAP','Normal').inputs['Color']
                # FBX creates an empty Normal Map node even for untextured solids.
                # Missing maps still fail the full (material, channel) key comparison.
                if fmt=='fbx' and not socket.is_linked:
                    continue
            if key=='Roughness' and fmt=='glb':
                socket = source_of(socket,'SEPARATE_COLOR','Green').inputs['Color']
            image = source_of(socket,'TEX_IMAGE','Color').image
            require(image and image.packed_file, f'{name}: missing packed {key}')
            space = 'sRGB' if key=='Base Color' else 'Non-Color'
            require(image.colorspace_settings.name==space, f'{name}: invalid {key} color space')
            w,h = image.size
            data = np.empty((w*h,4),dtype='f')
            image.pixels.foreach_get(data.ravel())
            rgb = data[:,1] if key=='Roughness' else data[:,:3]
            maps[(name,key)] = np.rint(rgb*255).astype('uint8')
    return maps


def surface(mesh):
    # Order each triangle by its smallest position index, preserving winding.
    # UV and normal splits may increase vertex counts in the interchange file.
    co = triples(mesh.vertices,'co')
    pts, inverse = np.unique(co,axis=0,return_inverse=True)
    idx = inverse.ravel()[triples(mesh.loop_triangles,'vertices',np.int32)]
    cyclic = (np.argmin(idx,axis=1)[:,None]+np.arange(3))%3
    tri = np.take_along_axis(idx,cyclic,axis=1)
    order = np.lexsort(tri.T)
    loops = triples(mesh.loop_triangles,'loops',np.int32)
    ids = np.take_along_axis(loops,cyclic,axis=1)[order]
    a,b,c = pts[tri].transpose(1,0,2)
    require(np.all(np.linalg.norm(np.cross(b-a,c-a),axis=1)>2e-10),mesh.name+' degenerate')
    normal = triples(mesh.corner_normals,'vector')
    require(np.allclose(np.linalg.norm(normal,axis=1),1,atol=1e-4),mesh.name+' normals')
    uv = np.empty((len(mesh.loops),2),dtype='f')
    mesh.uv_layers.active.data.foreach_get('uv',uv.ravel())
    require(np.isfinite(uv).all(),mesh.name+' UV')
    projected = uv[ids]
    a,b,c = projected.transpose(1,0,2)
    twice_area = (b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0]
    require(np.min(np.abs(twice_area))>1.e-10,mesh.name+' collapsed UV triangle')
    # Compare assignments per triangle, independent of slot order at import.
    slots = np.empty(len(tri),dtype=np.int32)
    mesh.loop_triangles.foreach_get('material_index',slots)
    labels = [mat.name for mat in mesh.materials]
    ranks = np.array([sorted(labels).index(label) for label in labels],dtype=np.int32)
    return pts,tri[order],normal[ids],projected,ranks[slots[order]]


def snapshot(fmt):
    bpy.context.view_layer.update()
    root = bpy.data.objects[ASSET]
    objects = [root]+list(root.children_recursive)
    if fmt!='source':
        require(len(objects)==len(bpy.context.scene.objects),'Extraneous objects')
    graph, faces, mats, transforms = {}, {}, {}, {}
    stats = dict(meshes=0,vertices=0,triangles=0,sashes=0)
    bounds,cache = [],{}
    if fmt=='source':
        stats['open_edges'] = stats['nonmanifold_edges'] = stats['inconsistent_edges'] = 0
    for o in objects:
        name = o.name
        graph[name] = o.parent.name if o.parent else None
        matrix = np.asarray(o.matrix_world)
        transforms[name] = matrix
        require(np.linalg.det(matrix)>0,name+' transform')
        if o.type=='EMPTY':
            continue
        m = o.data
        if m not in cache:
            cache[m] = surface(m)
            if fmt=='source':
                bm = bmesh.new()
                bm.from_mesh(m)
                stats['open_edges'] += sum(e.is_boundary for e in bm.edges)
                stats['nonmanifold_edges'] += sum(not e.is_manifold for e in bm.edges)
                stats['inconsistent_edges'] += sum(not e.is_contiguous for e in bm.edges)
                bm.free()
        pts,tri,norm,uv,slots = cache[m]
        world = pts @ matrix[:3,:3].T + matrix[:3,3]
        bounds.extend([world.min(axis=0),world.max(axis=0)])
        faces[name] = world,tri,norm,uv,slots
        mats[name] = sorted(mat.name for mat in m.materials)
        stats['meshes'] += 1
        stats['sashes'] += int('_sash' in name)
        stats['vertices'] += len(m.vertices)
        stats['triangles'] += len(tri)
    alpha = {}
    for kind in ('glass','glass_tree','glass_cloud'):
        name = f'gulou_mat_{kind}_01'
        mat = bpy.data.materials[name]
        shader = next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        alpha[kind] = round(shader.inputs['Alpha'].default_value,6)
    stats['pane_opacity'] = alpha
    textures = texture_maps({mat for v in mats.values() for mat in v},fmt)
    stats.update(images=len(textures),materials=len({mat for v in mats.values() for mat in v}),
                 unique_meshes=len(cache),min_m=np.min(bounds,axis=0).tolist(),
                 max_m=np.max(bounds,axis=0).tolist())
    return stats,graph,transforms,faces,mats,textures


def compare(source, result):
    stats,graph,transforms,faces,mats,textures = result
    _,ref_graph,ref_transforms,ref_faces,ref_mats,ref_textures = source
    require(stats['pane_opacity']==source[0]['pane_opacity'],'Pane opacity changed')
    require(graph==ref_graph,'Hierarchy or names changed')
    require(mats==ref_mats,'Material slots changed')
    require(textures.keys()==ref_textures.keys(),'Missing textures')
    for key,pixels in textures.items():
        require(np.array_equal(pixels,ref_textures[key]),str(key)+' texels changed')
    for key,matrix in transforms.items():
        require(np.allclose(matrix,ref_transforms[key],atol=1e-4,rtol=0),key+' matrix')
    pos = delta = chord = 0.
    for name,(world,tri,norm,uv,slots) in faces.items():
        p,t,n,u,ref_slots = ref_faces[name]
        require(np.array_equal(slots,ref_slots), name+' triangle material')
        require(np.array_equal(tri,t),name+' topology or winding')
        pos = max(pos,float(abs(world-p).max()))
        delta = max(delta,float(abs(uv-u).max()))
        chord = max(chord,float(np.linalg.norm(norm-n,axis=2).max()))
    degrees = float(np.degrees(2*np.arcsin(min(chord/2,1.))))
    stats.update(max_coordinate_error_m=pos,max_uv_error=delta,max_normal_deg=degrees,
                 triangle_materials_match=True,texture_bytes_match=True)
    require(pos<.0001 and delta<.00001 and degrees<1, f'Drift exceeds tolerance (m={pos}, uv={delta}, normal={degrees} degrees)')


def export_triangles(mesh):
    """Freeze Blender's evaluated diagonals and loop normals on the export copy."""
    triangles = triples(mesh.loop_triangles,'vertices',np.int32)
    loops = triples(mesh.loop_triangles,'loops',np.int32).ravel()
    data = bpy.data.meshes.new(mesh.name+'_tri')
    data.from_pydata(triples(mesh.vertices,'co').tolist(),[],triangles.tolist())
    for mat in mesh.materials:
        data.materials.append(mat)
    uv = np.empty((len(mesh.loops),2),dtype='f')
    mesh.uv_layers.active.data.foreach_get('uv',uv.ravel())
    slots = np.empty(len(triangles),dtype=np.int32)
    mesh.loop_triangles.foreach_get('material_index',slots)
    data.polygons.foreach_set('material_index',slots)
    layer = data.uv_layers.new(name='UV0',do_init=False)
    layer.data.foreach_set('uv',uv[loops].ravel())
    data.update()
    data.normals_split_custom_set(triples(mesh.corner_normals,'vector')[loops].tolist())
    return data


def plan_measurements(transforms,faces):
    """Read actual world vertices after reopening, excluding the landscape and trims."""

    def points(suffix):
        return faces[ASSET+'_'+suffix][0]

    north = points('north_brick')[:,1].max()
    south = points('south_brick')[:,1].min()
    tower_s = points('tower_s_brick')
    tower_y = transforms[ASSET+'_tower'][1,3]
    roof = np.concatenate([values[0] for name,values in faces.items()
                           if name.startswith(ASSET+'_hallroof_')])
    # The outer step and wall share neither a pivot nor a mesh.
    toe = min(points('tower_s_'+mat)[:,1].min() for mat in ('stone','plinth'))
    balcony = points('tower_s_sill')
    lip = balcony[(balcony[:,2]>6.1)&(balcony[:,2]<6.4),1].min()
    corner = roof[np.abs(roof[:,0])>34.8,2].max()
    values = dict(wing_tip_z=corner, north_wall_to_balcony=north-lip, hall_span=np.ptp(points('south_brick')[:,0]), hall_depth=north-south,
                  tower_width=np.ptp(tower_s[:,0]), tower_y=tower_y,
                  tower_projection=south-tower_y+np.ptp(tower_s[:,0])/2,
                  north_wall_to_south_step=north-toe, step_y=toe,
                  hall_roof_span=np.ptp(roof[:,0]), hall_ridge_z=roof[:,2].max())
    return {k:round(float(v),6) for k,v in values.items()}


def check_dimensions(source):
    # The precision here checks construction against the adopted model datum,
    # not the archival drawing's accuracy or agreement with a field survey.
    target = dict(wing_tip_z=12.02936, hall_span=64.565, hall_depth=18.990, tower_width=10.02,
                  tower_y=-6.69, tower_projection=2.205, north_wall_to_balcony=21.53,
                  north_wall_to_south_step=24.085, step_y=-14.590,
                  hall_roof_span=70., hall_ridge_z=18.915)
    measurements = plan_measurements(source[2],source[3])
    for name,wanted in target.items():
        require(abs(measurements[name]-wanted)<.0001,f'{name} out of model tolerance')
    return measurements


def main(folder):
    start = time.perf_counter()
    target = folder/'exchange'
    target.mkdir()
    bpy.ops.wm.open_mainfile(filepath=str(folder/'north-study.blend'),load_ui=False,use_scripts=False)
    source = snapshot('source')
    stats = source[0]
    print(stats,flush=True)
    require(stats['nonmanifold_edges']==stats['inconsistent_edges']==0,'Bad solid mesh')
    require(abs(stats['max_m'][2]-32.225)<.0001,'Unexpected finial height')
    channels = {(f'gulou_mat_{key}_01', socket)
                for key in ('brick','stone','sill','plinth','tile','ridge','slate','wood','panel')
                for socket in ('Base Color','Normal','Roughness')}
    require(source[5].keys()==channels,'Unexpected texture set '+str(channels ^ source[5].keys()))
    # Windows are counted as framed units, including the two entrance sidelights.
    expected = dict(south=44,north=54,east=2,west=2,tower_s=10,tower_n=5,tower_e=5,tower_w=5)
    for side,count in expected.items():
        prefix = ASSET+'_'+side+'_sash'
        require(sum(n.startswith(prefix) for n in source[3])==count,side+' window count')
    landscape = bpy.data.collections['Landscape'].objects
    report = dict(blender=bpy.app.version_string,source=stats,model_m=check_dimensions(source),
                  landscape=dict(objects=len(landscape),triangles=sum(len(o.data.loop_triangles)
                                 for o in landscape),exported=False))
    bpy.ops.object.select_all(action='DESELECT')
    for name in source[1]:
        o = bpy.data.objects[name]
        o.select_set(True)
        if o.type=='MESH' and ('roof_' in name or any(f.loop_total>4 for f in o.data.polygons)):
            # Curved roofs and lathed stonework contain n-gons unsupported by
            # the glTF tangent generator. Sashes retain their shared data.
            o.data = export_triangles(o.data)
    bpy.context.view_layer.update()
    for fmt in ('glb','fbx'):
        path = target/('north-study.'+fmt)
        if fmt=='glb':
            status = bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',
                        export_yup=True,use_selection=True,export_tangents=True)
        else:
            # The FBX writer in 4.5 cannot register multiple material slots
            # reliably for linked mesh instances. Expand only its transient copy.
            for o in bpy.context.selected_objects:
                if o.type=='MESH' and o.data.users>1:
                    o.data = o.data.copy()
            # Keep hard faces across FBX import. Without smoothing groups the
            # importer merges some roof corner normals before applying custom normals.
            status = bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,
                        apply_unit_scale=True,axis_forward='-Z',axis_up='Y',
                        mesh_smooth_type='FACE',path_mode='COPY',embed_textures=True,bake_anim=False)
        require('FINISHED' in status,fmt+' export')
    for fmt in ('glb','fbx'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        path = target/('north-study.'+fmt)
        if fmt=='glb':
            bpy.ops.import_scene.gltf(filepath=str(path))
        else:
            bpy.ops.import_scene.fbx(filepath=str(path),use_image_search=False)
        result = snapshot(fmt)
        report[fmt] = result[0]
        compare(source,result)
        print(fmt,result[0],flush=True)
    report['elapsed_s'] = round(time.perf_counter()-start,3)
    report['process_peak_mib'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1)
    (target/'report.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    require(bpy.app.background, 'Use a dedicated background job')
    main(Path(sys.argv[1]).resolve())

"""Reopen the portable gate PBR kit and take matched Cycles photographs."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from crossblender6 import setup,camera,survey,sha

# World-space cameras. Reusing the exact same controls demonstrates
# whether the new maps survive conversion into importer shader nodes.
MACRO=[
    ('Gold',(-33.015,-347.487,-3.576),(-31.12,-344.56,-2.734),57),
    ('Red',(-23.54,-346.61,-6.256),(-25.057,-343.89,-5.52),53),
    ('Step',(-33.31,-351.267,-8.785),(-34.277,-349.295,-9.295),43),
    ('Letters',(-27.63,-352.182,-3.871),(-30.043,-344.39,-2.664),43)
]
VIEWS={'Gate':'Gate | Study','Road':'Paint | Inspection',
       **{k:'Surface | '+k for k,*_ in MACRO}}


def cameras(sc):
    for name,pos,target,mm in MACRO:camera(sc,VIEWS[name],pos,target,mm)
    bpy.context.view_layer.update()


def rake(sc):
    """February-like low light, tilted enough to describe the relief
    under the projecting stone cap. A test setup, not historical lighting."""
    sun=sc.objects['Hankou | Low sun']
    sun.rotation_euler=Vector((.604,.802,-.164)).to_track_quat('-Z','Y').to_euler()
    sun.data.angle=.035
    sun.data.energy=3.64
    sun.data.color=(1.,.854,.682)
    sky=sc.world.node_tree.nodes.get('Background')
    sky.inputs['Strength'].default_value=.844
    sky.inputs['Color'].default_value=(.365,.451,.554,1.)
    sc.cycles.use_denoising=True
    sc.cycles.denoiser='OPENIMAGEDENOISE'
    sc.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
    sc.cycles.denoising_prefilter='ACCURATE'


def design(sc,low=False):
    cameras(sc)
    if low:rake(sc)
    sc.name='Gulou VI | Hankou Road | PBR'
    sc.render.filepath='//Gate-PBR/gate_'
    sc.render.use_overwrite=False
    text=bpy.data.texts.new('00 | 校门材质')
    text.write('汉口路校门 · 独立 PBR 工作样片\n\n'
        '场景单位为米。保留鼓楼校区的实际工程坐标。\n'
        '三维校名、两组门柱题字、地面标线与铺地共用同一定位。\n'
        '七台相机已排在时间线上。1、2、3 看入口与漆线，4 到 7 看材质局部。\n'
        '使用主键盘左右键换帧。第 7 帧为校名，第 5 帧为右柱的红字，应在相机视图观看。\n'
        '导入自带规范校验的 GLB。金属、石料、漆、抹灰和铺地的参数为视觉推定。\n'
        '扫描素材经再处理。Poly Haven · CC0 · https://polyhaven.com/license\n'
        'granular_concrete · Dario Barresi / Michael Jenkins\n'
        'grey_plaster · Rob Tuytel\nasphalt_07 · Charlotte Baglioni\n'
        '底图 © OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright\n')
    sc.frame_start=1;sc.frame_end=7
    for i,key in enumerate(['Gate | Study','Paint | Inspection','Stripe | Inspection']+
                           [VIEWS[k] for k,*_ in MACRO],start=1):
        marker=sc.timeline_markers.new(key,frame=i)
        marker.camera=sc.objects[key]
    sc.frame_set(7 if low else 1)
    if low:
        from rig6 import saved_view
        saved_view(sc)
    if any(not im.packed_file for im in bpy.data.images if im.source=='FILE'):
        raise ValueError('Please pack the imported maps')


def inspect(o):
    bpy.ops.wm.open_mainfile(filepath=str(o.out),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    if (bpy.data.libraries or sc['gulou_source_sha256']!=sha(o.glb) or
        len(bpy.data.cameras)!=7 or len(sc.timeline_markers)!=7):
        raise ValueError('PBR gate source or controls')
    coords,_=survey(sc)
    doc=json.loads(o.glb.with_suffix('.json').read_bytes())
    # Identical source data may be packed only once by the importer.
    hashes={}
    for key,digest in doc['images'].items():hashes.setdefault(digest,[]).append(key)
    found=set()
    for im in bpy.data.images:
        if im.source!='FILE':continue
        if not im.packed_file:raise ValueError('Not packed '+im.name)
        for name in hashes[hashlib.sha256(im.packed_file.data).hexdigest()]:
            space='sRGB' if name.endswith('Albedo') else 'Non-Color'
            if im.colorspace_settings.name!=space:raise ValueError((im.name,space,im.colorspace_settings.name))
            found.add(name)
    if (found!=set(doc['images']) or doc['sha256']!=sha(o.glb)
            or len(bpy.data.materials)!=24):raise ValueError((len(found),len(bpy.data.materials)))
    count=Counter()
    for m in bpy.data.materials:
        key=m.get('gulouSurface')
        if not key:continue
        count[key]+=1
        nodes=m.node_tree.nodes
        mat,=[n for n in nodes if n.type=='BSDF_PRINCIPLED']
        if any(not mat.inputs[k].is_linked for k in ['Base Color','Roughness','Normal']):
            raise ValueError(('Disconnected material',m.name))
        if not any(n.type=='NORMAL_MAP' for n in nodes):raise ValueError(('Tangent normals',m.name))
        if any(n.type=='TEX_IMAGE' and (not n.image or not n.image.packed_file) for n in nodes):
            raise ValueError(('Attached images',m.name))
    if count.total()!=doc['materials']:raise ValueError(count)
    total=0
    for ob in sc.objects:
        if ob.type!='MESH':continue
        total+=len(ob.data.polygons)
        if any(m.get('gulouSurface') for m in ob.data.materials) and not ob.data.uv_layers:
            raise ValueError('No coordinates '+ob.name)
    if total!=doc['triangles']:raise ValueError(total)
    for i in range(1,8):
        sc.frame_set(i)
        if sc.camera!=next(m.camera for m in sc.timeline_markers if m.frame==i):
            raise ValueError('Camera timeline')
    sc.frame_set(1)
    print('Verified',total,'triangles',count,len(found),'packed maps',coords['letters'],flush=True)
    return dict(sha256=sha(o.out),bytes=o.out.stat().st_size,source=doc['sha256'],
                cameras=7,placement=coords,materials=dict(count),images=sorted(found),
                version=bpy.app.version_string)


def shoot(o):
    if o.control:
        bpy.ops.wm.open_mainfile(filepath=str(o.control),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        if sc['gulou_source_sha256']!=json.loads(o.glb.with_suffix('.json').read_bytes())['source']:
            raise ValueError('Expected the original corrected gate')
        survey(sc);cameras(sc)
    else:sc=bpy.context.scene
    o.proofs.mkdir()
    sc.render.resolution_x=o.width;sc.render.resolution_y=o.width*9//16
    sc.render.threads=o.threads
    sc.cycles.samples=o.samples
    sc.cycles.seed=61
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.use_denoising=False
    sc.render.engine='CYCLES'
    sc.render.use_overwrite=False
    if o.rake:rake(sc)
    # Keep a fixed view even when the PBR edition has camera markers.
    sc.timeline_markers.clear()
    pictures=[]
    for name in o.views:
        sc.camera=sc.objects[VIEWS[name]]
        file=o.proofs/(name+'.png')
        sc.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
        pictures.append(dict(key=name,camera=[list(v) for v in sc.camera.matrix_world],
            lens=sc.camera.data.lens,sha256=sha(file)))
    sun=sc.objects['Hankou | Low sun']
    sky=sc.world.node_tree.nodes.get('Background')
    book=dict(source=sha(o.control or o.out),width=o.width,samples=o.samples,views=pictures,
        lighting=dict(sun=list(sun.rotation_euler),spread=sun.data.angle,power=sun.data.energy,
            colour=list(sun.data.color),sky=list(sky.inputs['Color'].default_value),
            fill=sky.inputs['Strength'].default_value,denoise=sc.cycles.use_denoising,
            agx=sc.view_settings.view_transform,contrast=sc.view_settings.look))
    with (o.proofs/'angles.json').open('x') as f:json.dump(book,f,indent=2,allow_nan=False)


def compare(folderA,folderB):
    a,b=[json.loads((f/'angles.json').read_bytes()) for f in (folderA,folderB)]
    if (a['source']==b['source'] or a['width']!=b['width'] or a['samples']!=b['samples']
        or a['lighting']!=b['lighting']):
        raise ValueError('Control sizes')
    for left,right in zip(a['views'],b['views'],strict=True):
        x=left.pop('sha256');y=right.pop('sha256')
        if left!=right or x==y:raise ValueError('Unchanged exposure or moved camera')
        if [sha(f/(left['key']+'.png')) for f in (folderA,folderB)]!=[x,y]:
            raise ValueError('Different files')
    print('Matched',len(a['views']),'exposures',a['width'],a['samples'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('glb',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--new',action='store_true')
    p.add_argument('--proofs',type=Path)
    p.add_argument('--rake',action='store_true',help='Low sun with sky fill and identical OIDN settings')
    p.add_argument('--control',type=Path)
    p.add_argument('--compare',type=Path,nargs=2)
    p.add_argument('--samples',type=int,default=8)
    p.add_argument('--width',type=int,default=784)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--views',choices=list(VIEWS),nargs='+',default=list(VIEWS))
    o=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    o.glb=o.glb.resolve();o.out=o.out.resolve()
    if o.compare:compare(*o.compare)
    else:
        receipt=o.out.with_suffix('.blender.json')
        if o.new:
            if o.out.exists() or receipt.exists() or o.out.suffix!='.blend':raise ValueError('Use a new destination')
            before=setup(o,prepare=lambda sc:design(sc,o.rake))
        record=inspect(o)
        if o.new:
            if record['placement']!=before:raise ValueError('Placement changed')
            with receipt.open('x') as f:json.dump(record,f,indent=2,ensure_ascii=False,allow_nan=False)
        if o.proofs:
            o.proofs=o.proofs.resolve();shoot(o)

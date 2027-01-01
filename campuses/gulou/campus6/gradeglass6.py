"""Pack a nondestructive photographic grade from the high-bit-depth print ZIP.

An exposure group mixes the log exposures continuously in antialiased
first-hit coverage. The linear plate and every matte stay embedded.
Run with Blender 4.5's Python. No add-ons, linked files or drivers.
"""
from pathlib import Path
import argparse
import hashlib
import json
import resource
import sys
import zipfile
import bpy
import numpy as np

LABELS=dict(base='原材质',masonry='整片砌体',fired='单块砖',stone='石料',road='路面',bark='树皮',
    wood='木作',tile='瓦',lime='灰泥',stripe='标线',enamel='彩漆',metal='金属',pane='玻璃',
    foliage='树叶',grass='草坪',blade='爬山虎',sky='天空')
GROUP='G06 | Per-material light'
GRADE='G06 | Plate'
COMP='G06 | Finish'
HERO='G06 | Scene linear'
STYLES=[('原光',{},0.,1.,1.),
    ('檐下',dict(stone=-.31,wood=.38,masonry=.02,fired=.01,blade=.04,foliage=-.03,pane=-.09,
               lime=-.22,metal=.03,enamel=.04,sky=-.42),.36,.976,.875),
    ('石阶',dict(stone=.21,wood=.07,blade=-.26,foliage=-.21,lime=-.04,metal=.24,sky=-.49),.04,.91,.94)]


def digest(obj):
    if isinstance(obj,Path):
        with obj.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
    return hashlib.sha256(obj).hexdigest()


def rss():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1)


def node(tree,kind,title,x,y,w=165):
    item=tree.nodes.new(kind)
    item.name=title;item.label=title
    item.width=w;item.location=(x,y)
    return item


def embedded(z,meta,path,name,linear):
    b=z.read(path)
    if digest(b)!=meta['files'][path]['sha256']:raise ValueError(path)
    im=bpy.data.images.new(name,width=1,height=1,alpha=False,float_buffer=linear)
    im.source='FILE';im.filepath_raw='//'+path
    im.pack(data=b,data_len=len(b))
    if not linear:im.colorspace_settings.name='Non-Color'
    im.alpha_mode='NONE';im['gulou_key']=path
    if list(im.size)!=meta['size']:raise ValueError(('Image dimensions',path,list(im.size)))
    return im


def input_socket(tree,name,cls='NodeSocketFloat'):
    key=tree.interface.new_socket(name=name,in_out='INPUT',socket_type=cls)
    if cls=='NodeSocketFloat':
        key.default_value=0.;key.min_value=-3.;key.max_value=3.
        key.description='曝光补偿，单位为挡。0 保持输入亮度'
    return key


def mask_group(mattes):
    tree=bpy.data.node_groups.new(GROUP,'CompositorNodeTree')
    input_socket(tree,'画面','NodeSocketColor')
    for key in mattes:input_socket(tree,LABELS[key])
    tree.interface.new_socket(name='画面',in_out='OUTPUT',socket_type='NodeSocketColor')
    levels=[]
    def socket(k,center):
        n=node(tree,'NodeGroupInput','曝光 / '+str(k),-1050,center,140)
        for i,p in enumerate(n.outputs):p.hide=i!=k
        return n.outputs[k]
    for i,(key,image) in enumerate(mattes.items()):
        y=-i*335
        m=node(tree,'CompositorNodeImage',LABELS[key],-1050,y,188)
        m.image=image;m.show_preview=False
        mult=node(tree,'CompositorNodeMath',LABELS[key]+' × 覆盖',-775,y-35,170)
        mult.operation='MULTIPLY';mult.show_preview=False
        tree.links.new(m.outputs[0],mult.inputs[0])
        tree.links.new(socket(i+1,y-208),mult.inputs[1])
        levels.append((mult.outputs[0],y-35))
    x=-548
    while len(levels)>1:
        row=[]
        for i in range(0,len(levels),2):
            if i+1==len(levels):row.append(levels[i]);continue
            first,second=levels[i:i+2]
            y=(first[1]+second[1])*.5
            t=node(tree,'CompositorNodeMath','合并曝光',x,y)
            t.operation='ADD';t.show_preview=False
            for j,part in enumerate([first,second]):tree.links.new(part[0],t.inputs[j])
            row.append((t.outputs[0],y))
        x+=218;levels=row
    apply=node(tree,'CompositorNodeExposure','分区曝光',x,230)
    tree.links.new(socket(0,322),apply.inputs[0])
    tree.links.new(levels[0][0],apply.inputs[1])
    final=node(tree,'NodeGroupOutput','输出',x+230,230)
    tree.links.new(apply.outputs[0],final.inputs[0])
    return tree


def load_o(o):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name='鼓楼 · 砖石与叶脉'
    sc.render.engine='CYCLES'
    sc.cycles.samples=1;sc.cycles.use_denoising=False
    sc.cycles.device='CPU'
    sc.render.compositor_device='CPU'
    sc.render.use_compositing=True;sc.render.use_sequencer=False
    sc.render.threads_mode='FIXED';sc.render.threads=o.threads
    sc.render.resolution_percentage=100;sc.render.use_overwrite=False
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB';sc.render.image_settings.color_depth='16'
    sc.render.filepath='//Gulou-grade/view_'
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=0.
    sc.render.fps=24
    sc.frame_start=1;sc.frame_end=len(STYLES)
    cam=bpy.data.objects.new('输出 | Compositor',bpy.data.cameras.new('Output'))
    sc.collection.objects.link(cam);sc.camera=cam
    sc.use_nodes=True
    tree=sc.node_tree;tree.nodes.clear()
    source=json.loads(o.zip.with_suffix('.json').read_bytes())
    if digest(o.zip)!=source['sha256']:raise ValueError('Use the matching print ZIP and receipt')
    with zipfile.ZipFile(o.zip) as z:
        meta=json.loads(z.read('Manifest.json'))
        if any(source[k]!=v for k,v in meta.items()):raise ValueError('Receipt mismatch')
        sc.render.resolution_x,sc.render.resolution_y=meta['size']
        linear=meta['linear']
        source_img=embedded(z,meta,linear['exr'],HERO,True)
        layers={e['layer']:embedded(z,meta,e['file'],LABELS[e['layer']],False)
                for e in linear['matte']}
        t=bpy.data.texts.new('01 | 来源与授权')
        t.write(z.read('Readme.txt').decode())
    sc['negative']=source['sha256']
    sc['view']=linear['name']
    print('Embedded',sc['view'],len(layers),source_img.colorspace_settings.name,rss(),flush=True)
    main=node(tree,'CompositorNodeImage','原始线性图像',-740,220,226)
    main.image=source_img;main.show_preview=False
    mix=node(tree,'CompositorNodeGroup',GRADE,-436,220,238)
    mix.node_tree=mask_group(layers)
    mix.label='材质曝光　/　EV'
    mix.use_custom_color=True;mix.color=(.16,.35,.29)
    ev=node(tree,'CompositorNodeExposure','全局曝光',-122,220,183)
    sat=node(tree,'CompositorNodeHueSat','全局饱和度',138,220,193)
    tip=sat
    if 'blade' in layers:
        leaf=node(tree,'CompositorNodeImage','叶片覆盖',100,-70,211)
        leaf.image=layers['blade'];leaf.show_preview=False
        tip=node(tree,'CompositorNodeHueSat','爬山虎饱和度',407,220,187)
        tree.links.new(sat.outputs[0],tip.inputs[0])
        tree.links.new(leaf.outputs[0],tip.inputs['Fac'])
    dest=node(tree,'CompositorNodeComposite',COMP,684,220)
    dest.label='输出　/　AgX'
    for x,y in zip([main,mix,ev,tip],[mix,ev,sat,dest]):tree.links.new(x.outputs[0],y.inputs[0])
    viewer=node(tree,'CompositorNodeViewer','查看',684,0)
    tree.links.new(tip.outputs[0],viewer.inputs[0])
    for item in tree.nodes:item.select=item==mix
    tree.nodes.active=mix
    for frame,(name,weights,exposure,saturation,ivy) in enumerate(STYLES,1):
        sc.timeline_markers.new(name,frame=frame)
        for key in layers:
            inp=mix.inputs[LABELS[key]]
            inp.default_value=float(weights.get(key,0.))
            inp.keyframe_insert('default_value',frame=frame)
        controls=[(ev.inputs['Exposure'],exposure),(sat.inputs['Saturation'],saturation)]
        if tip!=sat:controls.append((tip.inputs['Saturation'],ivy))
        for inp,v in controls:
            inp.default_value=v
            inp.keyframe_insert('default_value',frame=frame)
    sc.frame_set(2)
    t=bpy.data.texts.new('00 | 打开说明')
    t.write('南京大学 · 鼓楼校区 · 第六稿\n\n'
        '单幅调色工程，内嵌本轮三维相机的线性 OpenEXR 和首层材质覆盖。无需解压外部素材。\n'
        '到合成工作区查看节点，按 F12 重算合成。相机用于触发合成。三维几何在另一个工程中。\n'
        '第 1 帧为 AgX 基准，第 2 帧压低石料并提亮木作，第 3 帧强调石阶。三帧均取自同一次拍摄。\n'
        '在「材质曝光」节点组上按挡改变光量，例如 1 加一挡，−1 减一挡。半透明边缘按覆盖率混合曝光值。\n'
        '每个数值都已经插有关键帧。要保存调整，将鼠标指向修改后的数值按 I，另存为新文件。\n'
        '「全局曝光」「全局饱和度」控制整张底片。「爬山虎饱和度」只影响叶片。改变光线方向或粗糙度应返回建模工程重新渲染。\n'
        '玻璃按第一层网格归类。参考样本、技术限制和署名见 01 | 来源与授权。\n')
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type=='VIEW_3D':
                area.type='NODE_EDITOR'
                area.ui_type='CompositorNodeTree'
                space=area.spaces.active
                space.show_region_ui=False;space.show_region_toolbar=False
                space.show_backdrop=False
                region=next((r for r in area.regions if r.type=='WINDOW'),None)
                if region:
                    try:
                        with bpy.context.temp_override(window=window,area=area,region=region):
                            bpy.ops.node.view_all()
                    except RuntimeError:pass
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(o.dest),compress=True,relative_remap=False)


def read_pixels(expected):
    # 16-bit mattes must remain floating point in Blender. Validate full
    # channel agreement, counts and coverage after packing and reopening.
    w,h=expected['size']
    total=np.zeros(w*h,np.float32)
    frame=np.empty(w*h*4,np.float32)
    linear=expected['linear']
    note={m['file']:m for m in linear['matte']}
    info={}
    for im in bpy.data.images:
        if im.source!='FILE':continue
        key=im['gulou_key']
        if not im.is_float:raise ValueError(('Integer decode',key))
        im.pixels.foreach_get(frame)
        if not np.isfinite(frame).all():raise ValueError(('Nonfinite',key))
        rgb=frame.reshape(-1,4)[:,:3]
        if key==linear['exr']:
            if im.colorspace_settings.name!='Linear Rec.709':raise ValueError('EXR primaries')
            if (np.float16(linear['minimum'])!=rgb.min() or np.float16(linear['maximum'])!=rgb.max()):
                raise ValueError('Lost range')
            info.update(low=float(rgb.min()),high=float(rgb.max()),
                above_one=int(np.count_nonzero(rgb.max(axis=1)>1)))
            continue
        mask=rgb[:,0]
        m=note[key]
        if (not np.array_equal(mask,rgb[:,1]) or not np.array_equal(mask,rgb[:,2]) or
            np.min(mask)<0 or np.max(mask)>1 or np.count_nonzero(mask)!=m['pixels'] or
            np.count_nonzero((mask>0)&(mask<1))!=m['fractional']):
            raise ValueError(('Mask colour or edge coverage changed',key))
        total+=mask
    info['max_coverage_error']=float(np.max(abs(total-1.)))
    if info['max_coverage_error']>8e-7:raise ValueError(info)
    return info


def check(o):
    expected=json.loads(o.zip.with_suffix('.json').read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(o.dest),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    if (sc['negative']!=expected['sha256'] or bpy.data.libraries or len(sc.timeline_markers)!=3 or
        not sc.use_nodes or sc.node_tree.animation_data.drivers):
        raise ValueError('Different inputs')
    tree=sc.node_tree
    mix=tree.nodes[GRADE]
    if not tree.nodes[COMP].inputs[0].is_linked:raise ValueError('Missing output')
    lin=expected['linear']
    keys=[e['layer'] for e in lin['matte']]
    names={e['file'] for e in lin['matte']}|{lin['exr']}
    if {img.get('gulou_key') for img in bpy.data.images if img.source=='FILE'}!=names:
        raise ValueError('Missing images')
    for im in bpy.data.images:
        if im.source!='FILE':continue
        key=im['gulou_key']
        if not im.packed_file or digest(im.packed_file.data)!=expected['files'][key]['sha256']:
            raise ValueError('Changed '+key)
        if list(im.size)!=expected['size']:raise ValueError('Different size')
        if key.endswith('.png') and im.colorspace_settings.name!='Non-Color':
            raise ValueError('Wrong mask space')
        if key.endswith('.exr') and not im.is_float:raise ValueError('Missing floating data')
    pixels=read_pixels(expected)
    print('After decoding',pixels,rss(),flush=True)
    table=[]
    for frame,(label,vals,all_ev,saturation,ivy) in enumerate(STYLES,1):
        sc.frame_set(frame)
        actual={k:mix.inputs[LABELS[k]].default_value for k in keys}
        if any(abs(actual[k]-vals.get(k,0.))>1e-5 for k in keys):raise ValueError(('Keys',frame,actual))
        if (abs(tree.nodes['全局曝光'].inputs[1].default_value-all_ev)>1e-5 or
          abs(tree.nodes['全局饱和度'].inputs['Saturation'].default_value-saturation)>1e-5):
            raise ValueError('Global switches')
        if 'blade' in keys:
            op=tree.nodes['爬山虎饱和度']
            if not op.inputs['Fac'].is_linked or abs(op.inputs['Saturation'].default_value-ivy)>1e-5:
                raise ValueError('Missing leaf colour control')
        table.append(dict(frame=frame,name=label,ev=all_ev,saturation=saturation,layers=actual,
                          blade_saturation=ivy if 'blade' in keys else None))
    if o.proofs:
        o.proofs.mkdir()
        sc.render.threads=o.threads
        sc.render.image_settings.color_depth='8'
        seen=set()
        for j in (1,2,3):
            sc.frame_set(j)
            sc.render.filepath=str(o.proofs/f'grade-{j}.png')
            bpy.ops.render.render(write_still=True)
            h=digest(Path(sc.render.filepath))
            seen.add(h)
            print('Proof',j,h,'peak',rss(),flush=True)
        if len(seen)!=3:raise ValueError('Repeated looks')
    print('Grade plate',o.dest.name,'peak',rss(),'MiB',len(names),flush=True)
    return dict(source=sc['negative'],size=expected['size'],file=o.dest.name,
        bytes=o.dest.stat().st_size,sha256=digest(o.dest),grade=table,images=len(names),
        space=bpy.data.images[HERO].colorspace_settings.name,pixels=pixels,version=bpy.app.version_string)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('zip',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('--new',action='store_true')
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--proofs',type=Path)
    o=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    o.dest=o.dest.resolve();o.zip=o.zip.resolve()
    if o.proofs:o.proofs=o.proofs.resolve()
    meta=o.dest.with_suffix('.grade.json')
    if o.new:
        if o.dest.exists() or meta.exists():raise FileExistsError(o.dest)
        load_o(o)
    data=check(o)
    if o.new:
        with meta.open('x') as f:json.dump(data,f,indent=2,ensure_ascii=False)
    elif json.loads(meta.read_bytes())!=data:raise ValueError('Different grade')
    print('Verified',data['bytes'],data['sha256'],data['space'])

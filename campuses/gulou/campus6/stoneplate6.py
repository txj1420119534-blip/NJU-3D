"""Standalone Blender macro set at the southwest date stone of North.

All textures are node graphs. Rebuild, check and photograph in separate
Blender 4.5 processes. No borrowed photographs are distributed or mapped.
"""
import argparse
import hashlib
import json
from math import pi,cos,sin,radians
from pathlib import Path
import resource
import sys
import time
import numpy as np
import bpy
from mathutils import Euler,Vector,Matrix
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import inscribe6 as stone
import tendril6 as ivy
import fossil6 as paint
from bindery6 import linear
from rig6 import saved_view


def sha(path):
    with path.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()


def rect(key,size):
    me=bpy.data.meshes.new(key)
    verts=[(x*size[0]*.5,y*size[1]*.5,z*size[2]*.5)
            for z in (-1.,1.) for x,y in [(-1.,-1.),(1.,-1.),(1.,1.),(-1.,1.)]]
    me.from_pydata(verts,[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    me.update()
    return me


def flat(name,c,rough=.662,shine=.0):
    m=bpy.data.materials.new('19 | '+name);m.use_nodes=True
    m.diffuse_color=(*linear(c),1.)
    p=m.node_tree.nodes.get('Principled BSDF')
    for k,v in [('Base Color',m.diffuse_color),('Roughness',rough),
                ('Coat Weight',shine),('Coat Roughness',.176)]:p.inputs[k].default_value=v
    return m


class Stage:
    def __init__(self,sc):
        self.s=sc
        main=bpy.data.collections.new('1919 | Corner')
        sc.collection.children.link(main)
        root=bpy.data.objects.new('G06 | 1919 · Registration',None)
        main.objects.link(root)
        root.empty_display_size=.16
        root.empty_display_type='ARROWS'
        root.rotation_euler.z=stone.ANGLE
        root.location=Matrix.Rotation(stone.ANGLE,3,'Z')@Vector(stone.REGISTER)
        root['north_local']=stone.REGISTER
        root['datum']='SW date field. Base width from walls.py. Internal ratios estimated.'
        self.root=root
        self.groups=[]
        for i,n in enumerate(('石刻 · Inscription','砌体 · Masonry','老藤 · Ivy',
                    '林下 · Grove','环境 · Surrounding','灯光 · Sun','镜头 · Cameras'),1):
            c=bpy.data.collections.new('%02d | '%i+n)
            main.children.link(c)
            self.groups.append(c)
        self.bin=0

    def add(self,name,mesh,mat=None,loc=None,bevel=0.):
        o=bpy.data.objects.new(name,mesh)
        o.parent=self.root
        self.groups[self.bin].objects.link(o)
        if loc is not None:o.location=loc
        if mat:mesh.materials.append(mat)
        if bevel:
            b=o.modifiers.new('Worn corner','BEVEL')
            b.width=bevel
            b.segments=3
        return o

    def box(self,name,size,at,mat,bevel=0.):
        return self.add(name,rect(name,size),mat,at,bevel)

    def masonry(self,draft):
        self.bin=0
        light=paint.stone('Hand chiselled stone','bcb9b5',True)
        lip=paint.stone('Round moulding','c5c2be',True)
        plate=self.add('North · 1919',stone.carve(draft),light)
        plate['width_m']=stone.W
        plate['source']='study/walls.py · hand drawn 1 and 9'
        self.add('North · bead',stone.bead(),lip)
        self.bin=1
        grout=flat('Lime bed','847867')
        self.box('Lime bed',(2.211,.202,1.851),(1.11,.129,.049),grout,.006)
        greys=[paint.stone('Ashlar '+str(i+1),base,lower=True) for i,base in enumerate(
                ['827d6d','9f9a8f','736e62','a59f96','817a68','756f5e'])]
        left=stone.W+.004
        edge=stone.W+1.08
        def course(k,a,b,t,bounds,indices):
            for j,(u,v) in enumerate(zip(bounds,bounds[1:])):
                n='Ashlar %02d %d'%(k,j)
                m=stone.masonry(n,u+.003,v-.003,a,b,t[j],172+k*33+j,lip=.008)
                self.add(n,m,greys[indices[j]])
        course(1,-.352,-.176,[.006,-.004,.009,.013],[0.,.342,1.05,1.591,edge],[1,3,2,1])
        course(2,-.553,-.364,[.008,.005,.007],[0.,.482,1.329,edge],[4,1,5])
        course(3,-.821,-.558,[.01,.006,.003],[0.,.672,1.38,edge],[0,4,2])
        course(4,-.165,.194,[.013,.014],[left,1.866,edge],[3,2])
        course(5,.2,.357,[.026,.025],[left,1.826,edge],[0,3])
        course(6,.363,.524,[.018,.025],[.0,1.383,edge],[1,3])
        course(7,.528,.844,[.033,.039,.034,.036],[.0,.563,.96,1.56,edge],[2,5,4,0])
        self.box('Return · west wall',(.192,3.3,1.84),(.097,1.806,.081),greys[0],.008)

    def ivy(self):
        self.bin=2
        ivy.garden(self.add,paint.bark(),flat('Winding tendril','57452c'),flat('Rib','847f3a'),
                   [paint.leaf('Shade','284e20'),paint.leaf('Canopy','3b5c29'),paint.leaf('Light','688239')])

    def forest(self,aim):
        self.bin=3
        rng=np.random.default_rng(67033)
        def u(a,b):return rng.uniform(a,b)
        def masses(name,positions,scale,spread):
            pts=[];polys=[];indices=[]
            for pos in positions:
                pivot=Vector(pos)
                rad=scale*u(.65,1.4)
                col=int(rng.integers(4))
                for i in range(int(u(11,25))):
                    centre=pivot+Vector(rng.normal(size=3))*spread
                    basis=Euler((u(-1.,1.),u(-pi,pi),u(-1.2,1.2))).to_matrix()
                    dx=basis@Vector((rad*u(.18,.81),0,0))
                    dz=basis@Vector((0,0,rad*u(.74,1.42)))
                    start=len(pts)
                    if name=='South canopy':
                        n=6
                        pts.extend([centre+dx*cos(k*pi/3.)+dz*sin(k*pi/3.) for k in range(n)])
                    else:
                        # Keep the near edge of the background legible at
                        # a small aperture without hexagonal leaf cards.
                        n=14
                        for k in range(n):
                            a=k*2*pi/n
                            edge=1.+.12*cos(4.*a+start)
                            pts.append(centre+dx*sin(a)*edge*(.89-.29*cos(a))+
                                       dz*cos(a)*(.91+.18*cos(2*a)))
                    polys.append(tuple(range(start,start+n)))
                    indices.append(col)
            mesh=bpy.data.meshes.new('Grove | '+name)
            mesh.from_pydata(pts,[],polys)
            for m in greens:mesh.materials.append(m)
            mesh.polygons.foreach_set('material_index',np.asarray(indices,dtype='i'))
            mesh.update()
            return self.add(name,mesh)
        greens=[paint.background(col) for col in ('325f2b','668436','21481e','5f732b')]
        pos=[]
        for _ in range(332):
            pos.append((u(-3.,.05),u(2.58,7.3),u(.14,2.7)))
        masses('Plane trees',pos,.081,.14)
        pos=[]
        # Real shadow casting, direction shared with the key. The foliage
        # is outside the near-camera cone but inside the cone of sunlight.
        for u0,v0,rx,ry,n in [(-74,436,121,147,32),(204,820,273,149,113),
                    (837,794,245,92,76),(1237,391,77,106,78),(418,-148,338,118,65),
                    (225,124,88,92,14),(1134,612,84,123,29)]:
            for k in range(n):
                x=u0+rx*u(-1,1);y=v0+ry*u(-1,1)
                a=Vector(stone.xyz(x,y))+aim*u(1.088,1.82)
                pos.append(a)
        leaves=masses('South canopy',pos,.032,.058)
        leaves.visible_camera=False
        self.bin=4
        park=flat('Trunk','59402c')
        for i in range(28):
            ob=self.box('Distant branch',(u(.041,.074),.101,u(3.1,5.)),(u(-2.6,-.12),u(2.25,8.),.954),park,.018)
            ob.rotation_euler.y=u(-.35,.47)
        self.box('Path',(36.,36.,.172),(0,3.,-.88),flat('Granite · path','747055'))
        # Low planting at the corner, behind the narrow left field.
        shrubs=[(u(-1.5,-.24),u(1.93,3.67),u(-.62,-.193)) for _ in range(123)]
        masses('Understory',shrubs,.061,.121)
        stone1=flat('Garden wall','b7b6a3')
        self.box('Parapet',(8.1,.46,.947),(-1.,7.06,-.24),stone1,.071)
        self.box('Eave',(8.32,.77,.068),(-1.,7.06,.25),flat('Stone cap','716a5b'),.029)

    def light(self,sun,sky,aim,angle):
        self.bin=5
        sc=self.s
        w=sc.world=bpy.data.worlds.new('19 | Courtyard sky')
        w.use_nodes=True
        bg=w.node_tree.nodes.get('Background')
        bg.inputs['Color'].default_value=(.731,.878,1.,1.)
        bg.inputs['Strength'].default_value=sky
        lamp=bpy.data.lights.new('Afternoon','SUN')
        lamp.energy=sun;lamp.color=(1.,.875,.745)
        lamp.angle=radians(angle)
        key=self.add('Afternoon',lamp,loc=aim*3.68)
        key.rotation_euler=(-aim).to_track_quat('-Z','Y').to_euler()
        light=bpy.data.lights.new('Courtyard','AREA')
        light.shape='RECTANGLE';light.size=3.82;light.size_y=2.15;light.energy=8.4
        light.color=(.78,.891,1.)
        loc=Vector((1.75,-2.16,.341))
        ob=self.add('Courtyard reflection',light,loc=loc)
        ob.rotation_euler=(Vector((.56,0,.18))-loc).to_track_quat('-Z','Y').to_euler()

    def cameras(self):
        self.bin=6
        sc=self.s
        views=[
            ('frame','勒石',(.434,-3.13,.118),(.529,0,.034),75.,4.65),
            ('letter','凹刻',(.152,-1.306,.148),(.282,.004,.002),69.,3.7),
            ('groove','凿痕',(1.515,-1.072,.241),(.737,.0,.003),68.,5.14),
            ('vine','老藤',(.003,-1.31,.477),(.161,-.114,.377),67.,4.5),
            ('edge','叶缘',(1.476,-1.095,.126),(.976,-.171,.037),74.,4.68),
            ('serif','笔画',(.714,-.573,.109),(.487,.004,.006),66.,5.6)]
        for i,(label,desc,loc,target,lens,ap) in enumerate(views,1):
            name='%02d | '%i+desc
            camera=bpy.data.cameras.new(name)
            camera.lens=lens;camera.sensor_width=36.;camera.sensor_fit='HORIZONTAL'
            camera.clip_start=.008;camera.clip_end=80
            cam=self.add(name,camera,loc=loc)
            cam['gulou_cut']=label
            cam['aim']=target
            axis=Vector(target)-Vector(loc)
            cam.rotation_euler=axis.to_track_quat('-Z','Y').to_euler()
            camera.dof.use_dof=True
            camera.dof.focus_distance=axis.length
            camera.dof.aperture_fstop=ap
            camera.dof.aperture_blades=9
            camera.display_size=.066
            sc.timeline_markers.new(desc,frame=i).camera=cam
            if i==1:sc.camera=cam
        sc.frame_start=1;sc.frame_end=len(views)
        sc.frame_set(1)
        return views

def configure(sc,o,saved=False):
    sc.render.engine='CYCLES'
    r=sc.render
    r.resolution_percentage=100
    r.resolution_x=o.width;r.resolution_y=o.width*2//3
    r.pixel_aspect_x=1.;r.pixel_aspect_y=1.
    r.threads_mode='AUTO' if saved else 'FIXED'
    if not saved:r.threads=o.threads
    r.use_motion_blur=False;r.use_persistent_data=True
    r.use_overwrite=False;r.film_transparent=False
    r.image_settings.file_format='PNG' if saved or o.png else 'JPEG'
    r.image_settings.color_mode='RGB'
    if saved or o.png:
        r.image_settings.color_depth='16'
        r.image_settings.compression=34
    else:r.image_settings.quality=98
    r.filepath='//Date/1919_'
    sc.cycles.device='CPU'
    sc.cycles.samples=o.samples
    sc.cycles.max_bounces=5
    sc.cycles.glossy_bounces=3
    sc.cycles.transparent_max_bounces=9
    sc.cycles.diffuse_bounces=3
    sc.cycles.use_adaptive_sampling=saved or o.adaptive
    sc.cycles.adaptive_threshold=.019
    sc.cycles.adaptive_min_samples=12
    sc.cycles.use_denoising=True
    sc.cycles.denoiser='OPENIMAGEDENOISE'
    sc.cycles.sample_clamp_indirect=4.8
    sc.cycles.seed=191907
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    if not o.blend:sc.view_settings.exposure=o.ev
    sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1.


def prepare(o):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name='1919 | 北大楼西南角'
    studio=Stage(sc)
    studio.masonry(o.draft)
    aim=Vector(o.key).normalized()
    if not o.plain:studio.ivy()
    if not o.no_canopy:studio.forest(aim)
    studio.light(o.sun,o.sky,aim,o.angle)
    studio.cameras()
    configure(sc,o,o.save is not None)
    sc['light_source_m']=list(aim)
    sc['art_direction']='Estimated seasonal interpretation, June foliage. Separate from the campus timeline.'
    sc['reference']='https://dawww.nju.edu.cn/info/1201/10711.htm'
    sc['draft']=o.draft
    note=bpy.data.texts.new('00 | 关于勒石')
    note.write('鼓楼校区 · 北大楼 · 西南角\n\n'
        '1 全幅　2 题年　3 凿痕　4 老藤　5 叶缘　6 刻槽\n'
        '每个机位占一帧。按 F12 渲染。以米建模，全部材质由几何和节点生成，不读取外部图像。\n'
        '切换石刻对象的几何属性 cut_mm 查看各点的 V 形刻深。tool_patina 为边缘风化权重。\n'
        '参照南京大学档案馆《筑言·鼓楼》中的照片。宽度取自工程推定，槽深、支脉、凿痕、\n'
        '季节、照明为艺术复原。背景仅用于近景散焦与投影。本局部与校园总装分开保管。\n'
        'https://dawww.nju.edu.cn/info/1201/10711.htm\n')
    saved_view(sc)
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.clip_start=.004
                view.region_3d.view_location=studio.root.location
                view.region_3d.view_distance=2.41
    bpy.context.view_layer.update()
    return sc


def survey(sc):
    plate=sc.objects['North · 1919']
    if bpy.data.libraries or any(im.source=='FILE' for im in bpy.data.images):
        raise ValueError('External resource')
    if any(t.use_module for t in bpy.data.texts):raise ValueError('Autoexec')
    marks={}
    for i in range(1,7):
        sc.frame_set(i)
        c=sc.camera
        q=c.data
        test=c.matrix_world@Vector((0,0,-q.dof.focus_distance))
        actual=c.parent.matrix_world@Vector(tuple(c['aim']))
        if (test-actual).length>.00001 or not q.dof.use_dof:raise ValueError('Focus')
        marks[c['gulou_cut']]=dict(frame=i,position=list(c.location),axis=list(c.rotation_euler),
                               distance=q.dof.focus_distance,aperture=q.dof.aperture_fstop,lens=q.lens)
    sc.frame_set(1)
    counts={}
    dg=hashlib.sha256()
    for ob in sorted(sc.objects,key=lambda x:x.name):
        if ob.type=='MESH':
            m=ob.data
            pos=np.zeros(len(m.vertices)*3,dtype='f')
            ind=np.zeros(len(m.loops),dtype='i')
            m.vertices.foreach_get('co',pos)
            m.loops.foreach_get('vertex_index',ind)
            dg.update(ob.name.encode('utf8'));dg.update(pos);dg.update(ind)
            if not np.isfinite(pos).all():raise ValueError('Nonfinite')
            if m.name.startswith(('North | ','Ashlar | ')) and len(m.vertices)-len(m.edges)+len(m.polygons)!=2:
                raise ValueError('Solid '+m.name)
            counts[ob.name]=(len(m.vertices),len(m.loops)-2*len(m.polygons))
    mesh=plate.data
    cut=np.zeros(len(mesh.vertices),dtype='f')
    mesh.attributes['cut_mm'].data.foreach_get('value',cut)
    if len(marks)!=6 or not 11.<cut.max()<26. or not cut.min()==0.:raise ValueError('Missing cuts')
    mats=sorted([(m.name,len(m.node_tree.nodes)) for m in bpy.data.materials if m.use_nodes])
    return dict(objects=len(sc.objects),meshes=len(counts),triangles=sum(v[1] for v in counts.values()),
                vertices=sum(v[0] for v in counts.values()),materials=len(mats),
                nodes=sum(v[1] for v in mats),geometry=dg.hexdigest(),version=bpy.app.version_string,
                max_cut_mm=float(cut.max()),cut_points=int((cut>0.).sum()),datum=list(plate.parent.location),
                source=sc['reference'],draft=bool(sc['draft']),lights=list(sc['light_source_m']),
                sun=sc.objects['Afternoon'].data.energy,ev=sc.view_settings.exposure,views=marks)


def save_json(p,data):
    with p.open('x') as f:
        json.dump(data,f,ensure_ascii=False,allow_nan=False,indent=2)
        f.write('\n')


def main(o):
    start=time.perf_counter()
    file=o.save or o.blend
    receipt=file.with_suffix('.stone.json') if file else None
    settings=file.with_suffix('.setup.json') if file else None
    if file and file.suffix!='.blend':raise ValueError('Blender file expected')
    if o.save and (o.save.exists() or receipt.exists() or settings.exists() or
                   o.no_canopy or o.draft or o.plain):raise ValueError('Choose new complete scene')
    if o.out:o.out.mkdir()
    if o.blend:
        bpy.ops.wm.open_mainfile(filepath=str(o.blend),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
    else:sc=prepare(o)
    info=survey(sc)
    print('Survey',info['objects'],info['meshes'],info['triangles'],info['geometry'],info['max_cut_mm'],flush=True)
    if o.save:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(o.save),compress=True)
        info.update(file=file.name,sha256=sha(file),bytes=file.stat().st_size)
        save_json(settings,info)
    if o.blend:
        info.update(file=file.name,sha256=sha(file),bytes=file.stat().st_size)
        if json.loads(settings.read_bytes())!=info:raise ValueError('Reopening failed')
        if receipt.is_file():
            if json.loads(receipt.read_bytes())!=info:raise ValueError('Different readback')
        else:save_json(receipt,info)
        print('Reopened',file.name,info['bytes'],info['sha256'],flush=True)
    if o.out:
        configure(sc,o,False)
        exposures={}
        for key in o.names:
            n=info['views'][key]['frame']
            sc.frame_set(n)
            if sc.camera['gulou_cut']!=key:raise ValueError(n)
            output=o.out/(key+('.png' if o.png else '.jpg'))
            sc.render.filepath=str(output)
            bpy.ops.render.render(write_still=True)
            exposures[key]=dict(sha256=sha(output),size=output.stat().st_size)
            print('Exposed',n,key,exposures[key]['size'],flush=True)
        save_json(o.out/'record.json',dict(shot=info,width=o.width,samples=o.samples,
                                           adaptive=bool(o.adaptive),plates=exposures))
    print('Time %.2f s, resident peak %.2f MiB'%(time.perf_counter()-start,
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    files=ap.add_mutually_exclusive_group()
    files.add_argument('--save',type=lambda x:Path(x).resolve())
    files.add_argument('--blend',type=lambda x:Path(x).resolve())
    ap.add_argument('--out',type=lambda x:Path(x).resolve())
    ap.add_argument('--names',nargs='+',default=['frame'])
    ap.add_argument('--threads',type=int,default=2)
    ap.add_argument('--samples',type=int,default=8)
    ap.add_argument('--width',type=int,default=768)
    ap.add_argument('--draft',action='store_true')
    ap.add_argument('--adaptive',action='store_true')
    ap.add_argument('--png',action='store_true')
    ap.add_argument('--plain',action='store_true')
    ap.add_argument('--no-canopy',action='store_true')
    ap.add_argument('--key',nargs=3,type=float,default=[-.64,-1.06,1.25])
    ap.add_argument('--sun',type=float,default=5.76)
    ap.add_argument('--sky',type=float,default=.233)
    ap.add_argument('--ev',type=float,default=.12)
    ap.add_argument('--angle',type=float,default=1.19)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    if args.width%3 or args.width<288:ap.error('Choose a width divisible by three.')
    main(args)

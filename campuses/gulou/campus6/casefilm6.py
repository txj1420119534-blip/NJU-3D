"""Photograph a 1:200 North Hall in the former library's second-floor cases.

An art-directed insert. It does not change the campus, its size or the
existing exhibit in the base release. The room's local-to-ENU transform
is embedded in the stand-alone Blender project. Metres throughout.
"""
import json,sys,argparse,hashlib,time,resource
from pathlib import Path
from itertools import product
from math import sin,cos
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from roomcraft6 import Set,finish
from cabinet6 import PARTS,RATIO,PIVOT

FIT={
 763:'root',764:'elm',765:'moss',766:'spruce',767:'leaf',768:'elm',769:'elm',
 770:'moss',771:'spruce',772:'leaf',773:'amber',774:'moss',775:'moss',
 776:'cedar',777:'deep',778:'celadon',779:'glass',780:'void',781:'gold',
 782:'bone',783:'ivory',784:'clay',785:'glass',786:'biscuit',
 787:'gold',788:'flame',789:'ruby',790:'star',791:'tile',792:'eaves',
 793:'ridge',794:'gold',824:'tile',825:'ridge',826:'clinker',827:'ivory',
 828:'gold',830:'bone',831:'cedar',832:'deep',833:'cedar',834:'clay',
 837:'gold',838:'deep',839:'china',842:'cedar',843:'deep',845:'glass',
 847:'clay',849:'cedar',850:'gold',851:'cedar',852:'cedar',853:'bone',
 854:'gold',855:'gold',871:'biscuit',872:'stone1',873:'stone2',874:'stone3',
 875:'stone4',876:'bone',877:'gold',878:'cedar',879:'gold',880:'ridge',
 881:'tile',927:'celadon'}
COLS={
    'box':'01   北园沙盘   /   Plinth',
    'north':'02   北大楼   /   One to two hundred',
    'garden':'03   小径与植树   /   Garden',
    'case':'04   玻璃展柜   /   Cases',
    'gallery':'05   二层展品   /   Exhibition',
    'shell':'06   墙身和楼板   /   Library',
    'lamp':'07   展厅照明   /   Light plot',
    'cam':'08   取景   /   Lenses'
}


def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def rss():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1)


def primitive(name,v,t,index,materials):
    q=bpy.data.meshes.new(name)
    q.vertices.add(len(v))
    q.vertices.foreach_set('co',np.ascontiguousarray(v,'f').ravel())
    q.loops.add(t.size)
    q.loops.foreach_set('vertex_index',np.ascontiguousarray(t,'i').ravel())
    q.polygons.add(len(t))
    q.polygons.foreach_set('loop_start',np.arange(0,t.size,3,dtype='i'))
    for m in materials:q.materials.append(m)
    q.polygons.foreach_set('material_index',np.ascontiguousarray(index,'i').ravel())
    q.update(calc_edges=True)
    if len(q.polygons)!=len(index):raise ValueError(name)
    return q


def lacquer(name,tone,rough,metal,coat=0.,glow=0.):
    m=finish('Cabinet | '+name,tone,rough,metal,glow=glow)
    n=m.node_tree.nodes['Principled BSDF']
    n.inputs['Coat Weight'].default_value=coat
    n.inputs['Coat Roughness'].default_value=.206
    if glow:m.cycles.emission_sampling='NONE'
    return m


def swatches():
    metal=.62
    patches={
        'bone':('e0cfa9',.48,.08),'ivory':('ffedc6',.393,.08,.187),
        'biscuit':('aea384',.61,.046),'stone1':('af9d7d',.54,.1),
        'stone2':('968566',.59,.093),'stone3':('c9b58d',.61,.081),'stone4':('c2ad88',.54,.072),
        'clay':('7b7363',.64,.041),'cedar':('4b3426',.423,.08,.244),
        'deep':('302722',.466,.127),'void':('1c2021',.66,0.),
        'celadon':('5c9291',.26,.31,.31),'glass':('385563',.215,.44,.5),
        'tile':('244149',.407,.29,.146),'clinker':('3b565a',.347,.228,.211),
        'ridge':('70847b',.371,.451,.198),'eaves':('b59a66',.299,.518,.168),
        'ruby':('7f1213',.32,.12,.413),'star':('e31818',.245,.16,.43,.16),
        'flame':('fc7036',.31,.38,.31),'gold':('efc47a',.292,.764,.181),
        'china':('e8c58d',.42,.164,.181,.73),'ash':('344847',.38,.27,.123),
        'grass':('78846a',.75,0.),'cream':('eddbb4',.537,.066),'rail':('e0bb7b',.299,metal,.241),
        'elm':('425e4d',.68,.126),'spruce':('1d413e',.601,.107),
        'moss':('677843',.68,.073),'leaf':('c78c37',.577,.101),
        'amber':('d6a55a',.61,.132),'root':('765031',.57,.33),
        'band':('17262c',.29,.41,.21),'type':('f5d498',.327,.66,.18,.085)}
    result={k:lacquer(k,*v) for k,v in patches.items()}
    result['plinth']=finish('Cabinet | oiled walnut','603a24',.329,.072,'grain','251610')
    result['bottom']=finish('Cabinet | fore-edge','3b2419',.31,.03,'grain','1c1310')
    result['lawn']=finish('Cabinet | flock','808662',.67,.03,'rag','4e604a')
    return result


def roommat(key,entry):
    label='Museum | '+entry['label'].replace('gulou_heritage06_','').replace('gulou_mat_museum_','')
    if key==548:
        g=finish(label,'b0c1c8',.094,.22,'glass')
        graph=g.node_tree
        mix=next(n for n in graph.nodes if n.type=='MIX_SHADER')
        mix.inputs[0].default_value=.029
        gr=next(n for n in graph.nodes if n.type=='BSDF_TRANSPARENT')
        gr.inputs[0].default_value=(.984,.995,.993,1.)
        return g
    color=np.array(entry['rgb'])
    encoded=np.where(color<=.0031308,12.92*color,1.055*np.maximum(0.,color)**(1/2.4)-.055)
    hexcol=bytes(np.rint(np.clip(encoded*255.,0,255)).astype('uint8')).hex()
    grain=key in (524,547,589,607,608,626,634)
    metal=key in (522,580,581,585,593,609)
    lamp={525:1.46,584:2.67,613:3.33,625:.9,636:.25,498:.057}.get(key,0.)
    rough=.31 if grain else .28 if metal else .269 if key in (498,573) else .59
    m=finish(label,hexcol,rough,.76 if metal else .05 if grain else 0.,
             'grain' if grain else 'stone' if key==573 else None,glow=lamp)
    if lamp:m.cycles.emission_sampling='NONE'
    return m


class Diorama(Set):
    def __init__(self,scene,meta):
        self.scene=scene
        self.meta=meta
        self.swatch=swatches()
        self.groups={}
        self.rooms={}
        self.names=[]

    def section(self,key):self.group(COLS[key])

    def cast(self,package,tag):
        miniature=tag in PARTS or tag=='ivy'
        self.section('north' if miniature else tag)
        v,t,k=[package[tag+suffix] for suffix in ('v','t','m')]
        if self.meta['meshes'][tag]['triangles']!=len(t):raise ValueError('Geometry')
        names={'tower':'塔楼与珐琅红星','roof':'瓦、脊与飞檐','porch':'石阶与门厅','wings':'东翼与西翼',
               'gallery':'二层陈列与灯格','shell':'校史馆楼板与立面','case':'展柜与玻璃'}
        slots=[]
        codes,indices=np.unique(k,return_inverse=True)
        for code in codes.tolist():
            if miniature:m=self.swatch[FIT[code]]
            else:
                if code not in self.rooms:self.rooms[code]=roommat(code,self.meta['swatches'][str(code)])
                m=self.rooms[code]
            slots.append(m)
        names['ivy']='爬山虎 · 正立面'
        name=names[tag]
        data=primitive(name,v,t,indices,slots)
        ob=self.add(name,data)
        ob['stage_component']=tag
        ob['physical_scale']=.005 if miniature else 1.
        self.names.append(name)


def caption(s):
    # Engraved plaque. Fresh, frozen letter contours with no font dependency on reopen.
    from kit import letters
    class Line:
        def __init__(self):
            self.v=[];self.t=[];self.g=self
        def add(self,label,v,t):
            self.t.append(np.asarray(t)+sum(map(len,self.v)))
            self.v.append(np.asarray(v))
        def pos(self,u,d,z):return u,-.117+z,.02336+d
    a=Line()
    letters(a,'北大楼',-.0125,0.,0.,.0095,.0123,'type')
    letters(a,'1:200',.0246,0.,0.,.0058,.0048,'type')
    t=np.concatenate(a.t)
    q=primitive('北大楼 · 铭文',np.concatenate(a.v),t,np.zeros(len(t),'i'),[s.swatch['type']])
    return s.add('北大楼 · 铭文',q)


def base(s):
    s.section('box')
    foot=s.meta['heights']['feet']
    def layer(name,m,z,top,w,d,y=0.,edge=.00064):
        return s.box(name,m,0.,y,(top+z)/2,w,d,top-z,edge)
    layer('底座','bottom',foot,.0038,.393,.277)
    layer('压线','rail',.0038,.0049,.398,.281,edge=.00023)
    layer('木台','plinth',.0049,.0168,.402,.284,edge=.0019)
    layer('木台上口','rail',.0154,.0165,.4027,.2847,edge=.0003)
    layer('底板','band',.0168,.0192,.397,.278)
    layer('地形板','lawn',.0192,.02276,.388,.217,.011)
    layer('地坪','bone',.02271,.023,.353,.107,.021)
    layer('前阶','bone',.02271,.023,.044,.018,-.0415)
    layer('小径','cream',.02271,.023,.021,.048,-.074)
    for sign in (-1,1):
        s.box('前庭铺地','cream',sign*.072,-.042,.02288,.112,.008,.00029,.00004)
        s.box('埋边铜带','rail',sign*.01066,-.074,.02292,.00056,.045,.00034,.00008)
    layer('金边','rail',.0192,.0217,.098,.029,-.117)
    layer('展签','band',.0217,.0232,.095,.026,-.117)
    caption(s)
    for side in (-1,1):
        for k in [-1,1]:
            s.rod('角钉','rail',(side*.043,-.117+.009*k,.02318),
                (side*.043,-.117+.009*k,.02348),.00081,.00062,10)
        s.box('图尺','rail',.111*side,-.118,.0195,.075,.00062,.00054,.00012)
        s.blocks('刻度','rail',[(side*(.0735+.005*i),-.118,.01953,.00049,
            .008 if i%5==0 else .0035,.00052) for i in range(16)],.00008)


def pressings(s,flocks):
    # Fold each paper leaf on four triangles. Group colour and tilt by
    # branch, then punch a few gaps through each canopy.
    rng=np.random.default_rng(1117)
    keys=['amber','leaf','spruce','moss','elm','rail']
    tones={'amber':[0,1,1,0,0,5],'leaf':[1,0,1,3,1,5],
           'spruce':[2,4,2,4,3,2],'elm':[4,3,4,2,4,3],'moss':[3,4,3,4,3,0]}
    out=[];inks=[]
    for center,r,colour in flocks:
        a=round(np.clip(119*(r/.013)**1.43,52,175))
        q=rng.standard_normal((a,3))
        q/=np.linalg.norm(q,axis=1,keepdims=True)
        u=rng.uniform(.04,1.,(a,1))
        p=np.asarray(center)+q*(r*(u**.38))*[.75,.72,.928]
        n=q*.55+[0.,0.,.73]+rng.normal(0,.49,(a,3))
        n/=np.linalg.norm(n,axis=1,keepdims=True)
        t=np.cross(n,rng.standard_normal((a,3)))
        d=rng.uniform(.0008,.00177,(a,1))
        t*=d/np.linalg.norm(t,axis=1,keepdims=True)
        b=np.cross(t,n)*rng.uniform(.53,1.04,(a,1))
        fold=n*d*.271
        layer=np.stack([p,p-t+fold*.684,p+b-fold,p+t*1.257+fold,p-b-fold*.43],axis=1)
        out.append(layer.reshape(-1,3))
        inks.append(rng.choice(tones[colour],size=a,p=[.29,.22,.194,.148,.111,.037]))
    v=np.concatenate(out)
    t=(np.arange(len(v)//5)[:,None,None]*5+np.array([(0,1,2),(0,2,3),(0,3,4),(0,4,1)])).reshape(-1,3)
    data=primitive('折叶',v,t,np.repeat(np.concatenate(inks),4),[s.swatch[k] for k in keys])
    s.add('树冠 · 纸叶',data)


def garden(s):
    s.section('garden')
    from random import Random
    rng=Random(193602)
    woods=[];flocks=[]
    improved='ivy' in s.meta['meshes']
    # Walnut wire armatures, hand-formed foliage in groups. Avoid the steps.
    rows=[(-.161,-.070,.062),(-.111,-.059,.074),(-.143,-.08,.038),
        (-.076,-.077,.029),(.077,-.063,.046),(.13,-.079,.066),(.165,-.058,.082),
        (.158,-.084,.037),(-.177,.097,.069),(-.13,.096,.075),(.112,.095,.072),(.174,.102,.042)]
    for j,(x,y,h) in enumerate(rows):
        k='amber' if j in (1,6) else 'leaf' if j in (2,4) else ('moss','elm','spruce')[j%3]
        foot=.02274
        m=Vector((x+.003*rng.uniform(-1,1),y+.003*rng.uniform(-1,1),foot+h*.395))
        tip=Vector((x,y,foot+h*.906))
        woods.append([(x,y,foot),m,tip])
        r=h*.213
        for a in range(8):
            phi=a*2.397
            t=(a+.5)/8
            arm=Vector((r*cos(phi),r*sin(phi),h*t*.41))
            branch=m+arm
            woods.append([m.lerp(tip,t*.63),branch])
            if improved:
                for sign in (-1,1):
                    sprig=branch+Vector((-.008*sign*sin(phi),.008*sign*cos(phi),.51*r))
                    woods.append([m.lerp(branch,.71),sprig])
                    flocks.append((sprig,r*.736,k))
                continue
            for q in range(2):
                v=branch+Vector((rng.uniform(-.51,.51),rng.uniform(-.44,.44),rng.uniform(.19,.87)))*r
                s.ellipse('树冠',k if rng.random()>.21 else ('amber' if k=='leaf' else 'moss' if k=='elm' else k),
                          *v,r*.66,r*.56,r*.74,7,5)
        if improved:flocks.append((tip,r*.85,k))
        else:s.ellipse('树梢',k,*tip,r*.72,r*.66,r*.87,8,5)
    if improved:pressings(s,flocks)
    s.lines('铜枝','root',woods,.000535)
    for j in (-1,1):
        s.blocks('篱','elm',[(j*(.039+.0129*i),-.051,.0249,.0122,.0039,.0045) for i in range(7)],.0016)
    for x,y,z in ((-.002,-.078,.0087),(.002,-.075,.0086),(.025,-.043,.0084)):
        s.lathe('青铜人像','gold',(x,y,.023),
            [(.001,0.),(.00069,.0038),(.00103,z-.0026),(.00071,z-.0021)],9)
        s.ellipse('人像头部','gold',x,y,.023+z-.00112,.00096,.00093,.00116,9,7)


def lighting(s,o):
    s.section('lamp')
    sc=s.scene
    sc.world=bpy.data.worlds.new('馆内天光')
    sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.29,.47,.74,1)
    bg.inputs[1].default_value=.137
    # Re-use the case-row lights and add a wall wash on each long wall.
    pos=lambda p:tuple(np.array(p)-PIVOT)
    for x in (11.611,17.286,22.746):
        for y in (-3.063,3.481):
            s.light('展厅格栅灯','AREA',pos((x,y,8.372)),89*o.room,(1.,.693,.421),2.419,pos((x,y,4.44)),.611)
        for side in (-1,1):
            s.light('展板洗墙','AREA',pos((x,.617+side*4.7,7.9)),35*o.room,
                (1.,.573,.297),1.2,pos((x,.617+side*6.5,6.08)),.314)
    s.light('展柜轮廓','AREA',(.231,.081,.224),.521*o.edge,(.66,.84,1.),.254,(.022,.016,.06),.051)
    s.light('藏品主光','AREA',(-.194,-.185,.238),1.062*o.key,(1.,.769,.517),.201,(.018,-.018,.065),.103)
    s.light('柜内补光','AREA',(.089,-.373,.181),.244*o.fill,(.672,.817,1.),.416,(0,0,.108),.09)
    s.light('飞檐暖边','AREA',(-.063,.238,.227),.791*o.edge,(1.,.553,.267),.187,(0,0,.117),.052)
    s.light('廊灯','AREA',pos((13.36,.118,7.21)),51*o.room,(.357,.668,1.),1.71,pos((19,1,5.68)),.61)


def camera_pose(n,trim=2):
    # Four paths. Fractions evaluated at frame centres, Blender frames start at 1.
    if n<=96:
        t=(n-1)/95
        a=-.469+.685*t
        r=.773-.136*t
        eye=Vector((sin(a)*r,-.012-cos(a)*r,.222-.036*t))
        target=Vector((-.008+.013*t,-.016,.085+.009*t))
        if trim==2:
            # Hold the star and near corners as the fore-edge turns towards us.
            target.z=.058+.029*t-.023*t*t
            target.x=-.002+.002*t
            return eye,target,39.3+1.76*t-7.25*t*t,9.82,Vector((0.,-.024,.113))
        if trim:
            target.z=.086+.005*t
            return eye,target,44.11+.42*t,9.82,Vector((0.,-.024,.113))
        return eye,target,48.6+1.34*t,8.7,Vector((0.,-.024,.113))
    if n<=168:
        t=(n-97)/71
        eye=Vector((.179-.19*t,-.641+.045*t,.191-.039*t))
        target=Vector((.0005,-.024,.142+.009*t))
        if trim:
            target.z=.148+.006*t
            return eye,target,94.+18.2*t,7.8,Vector((.0,-.024,.1628))
        return eye,target,111.+19*t,8.6,Vector((.0,-.024,.1628))
    if n<=240:
        t=(n-169)/71
        eye=Vector((.045-.127*t,-.348+.15*t,.468+.078*t))
        target=Vector((0.,-.084+.055*t,.035+.025*t))
        if trim:
            target.y=-.091+.026*t
            if trim==2:
                target.x=.014*t*t
                target.y-=.033*t*t
                slide=t*t*(3.-2.*t)
                return eye,target,40.15+1.33*t,12.6,Vector((0.,-.054-.063*slide,.045-.0216*slide))
            return eye,target,40.15+1.33*t,12.6,Vector((0.,-.114+.071*t,.026+.058*t))
        return eye,target,46.73+2.17*t,10.6,Vector((0.,-.112+.089*t,.026+.077*t))
    t=(n-241)/71
    eye=Vector((5.391-1.664*t,4.57-.36*t,.984-.369*t))
    target=Vector((-2.304+.935*t,-.096,.594-.115*t))
    if trim:
        target.y=1.606-.295*t
        target.z=.505
        return eye,target,22.113,4.,target
    return eye,target,25.081,3.2,target


CAMS=[(1,96,'台前  |  200'),(97,168,'红星  |  Enamel'),(169,240,'展签  |  Title'),(241,312,'二层  |  Gallery')]


def film(s,o):
    s.section('cam')
    sc=s.scene
    sc.frame_start=1
    sc.frame_end=CAMS[-1][1]
    sc.render.fps=24
    sc.render.fps_base=1
    for a,b,name in CAMS:
        data=bpy.data.cameras.new(name)
        c=s.add(name,data)
        c.rotation_mode='QUATERNION'
        data.sensor_width=36.
        data.sensor_fit='HORIZONTAL'
        data.clip_start=.002
        data.clip_end=99.
        data.dof.use_dof=True
        data.dof.aperture_blades=9
        data.dof.aperture_rotation=.238
        data.dof.aperture_ratio=1.17
        data.passepartout_alpha=1.
        sc.timeline_markers.new(name,frame=a).camera=c
        for n in range(a,b+1):
            eye,target,mm,f,focus=camera_pose(n,sc['framing'])
            c.location=eye
            q=(target-eye).to_track_quat('-Z','Y')
            if n>a:q.make_compatible(c.rotation_quaternion)
            c.rotation_quaternion=q
            data.lens=mm
            data.dof.aperture_fstop=f*o.iris
            data.dof.focus_distance=(focus-eye).dot((target-eye).normalized())
            for ob,keys in ((c,('location','rotation_quaternion')),(data,('lens','dof.focus_distance'))):
                for key in keys:ob.keyframe_insert(key,frame=n)
        for ob in [data,c]:
            for curve in ob.animation_data.action.fcurves:
                for key in curve.keyframe_points:key.interpolation='LINEAR'
    sc.frame_set(54)
    sc.camera=sc.timeline_markers[0].camera


def paint(sc,o):
    sc.render.engine='CYCLES'
    sc.render.fps=24
    sc.render.threads_mode='FIXED'
    sc.render.threads=o.threads
    sc.render.resolution_x=o.width
    sc.render.resolution_y=o.width*27//64
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='8'
    sc.render.use_file_extension=True
    sc.render.use_overwrite=False
    sc.render.use_placeholder=False
    sc.render.use_motion_blur=o.shutter>0.
    sc.render.motion_blur_shutter=o.shutter
    sc.render.use_persistent_data=True
    sc.cycles.seed=11919
    sc.cycles.device='CPU'
    sc.cycles.samples=o.spp
    sc.cycles.max_bounces=5
    sc.cycles.transparent_max_bounces=12
    sc.cycles.diffuse_bounces=2
    sc.cycles.glossy_bounces=2
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.use_animated_seed=False
    sc.cycles.use_denoising=True
    sc.cycles.sample_clamp_indirect=5.
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=o.ev


def build(o,info):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name='鼓楼  /  校史馆的北大楼'
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=1.
    sc['local_to_ENU']=info['local_to_enu']
    sc['design_model_scale']=RATIO
    sc['source_sha256']=info['stage']
    sc['stage_npz_sha256']=info['sha256']
    sc['camera_iris']=o.iris
    sc['framing']=o.framing if o.framing is not None else 2 if 'ivy' in info['meshes'] else 0
    sc['lighting']=[o.room,o.key,o.fill,o.edge]
    s=Diorama(sc,info)
    base(s)
    garden(s)
    with np.load(o.package,allow_pickle=False) as d:
        for key in info['meshes']:s.cast(d,key)
    lighting(s,o)
    film(s,o)
    sc.render.filepath='//film/shot_'
    note=bpy.data.texts.new('00   北大楼入柜')
    note.write('鼓楼 · 校史博物馆二层原图书馆，一处展柜中的北大楼微缩模型\n\n'
        '保留第六稿展厅的展柜、展板和空间尺度，替换一座简化模型。微缩展陈、植树及照明是艺术创作。\n'
        '按 1 比 200 缩小总装北大楼外部构件，选取正面部分爬山虎。模型省略内部房间，不含加工公差。\n'
        '时间线从 1 开始，1–96 为横移，97–168 为红星，169–240 为铭牌，241–312 为展厅。\n'
        '金属、漆面和台座采用微缩模型的设色。室内坐标以展柜为原点，米制，Z 轴向上。\n'
        '场景属性 local_to_ENU 给出展厅现场坐标到校园坐标的 3×4 变换。\n'
        '本文件仅含单侧展厅和邻接楼板，不能代替校史馆单体。\n'
        '南京大学档案馆 https://dawww.nju.edu.cn/info/1201/10631.htm\n'
        '底图 © OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright\n')
    print('Built',len(sc.objects),'peak MiB',rss())
    return sc


def subjects(sc,core):
    # Project the actual model meshes, including their object transforms.
    # For the three inserts use conservative envelopes around the star,
    # the brass plate and the front set of nine raised glyphs on the screen.
    def corners(x,y,z):return np.asarray(list(product(x,y,z)),dtype='f')
    body=[]
    for section in ['box','north','garden']:
        for ob in bpy.data.collections[COLS[section]].all_objects:
            if ob.type!='MESH':continue
            pts=np.empty((len(ob.data.vertices),3),'f')
            ob.data.vertices.foreach_get('co',pts.ravel())
            m=np.asarray(ob.matrix_world,dtype='f')
            body.append(pts@m[:3,:3].T+m[:3,3])
    if len(body)<len(PARTS):raise ValueError('No miniature')
    sign=core['gallery'].data
    p=np.empty((len(sign.vertices),3),'f')
    sign.vertices.foreach_get('co',p.ravel())
    glyphs=p[(p[:,0]>-1.411)&(p[:,0]<-1.397)&(p[:,1]>2.59)&(p[:,1]<4.46)&
             (p[:,2]>.972)&(p[:,2]<1.13)]
    if len(glyphs)<900 or np.ptp(glyphs[:,1])<1.85:raise ValueError('Screen changed')
    return [np.concatenate(body),corners([-.0061,.0061],[-.0254,-.0227],[.157,.1687]),
        corners([-.049,.049],[-.1315,-.1025],[.0192,.02351]),
        corners([-1.411,-1.397],[2.59,4.46],[.972,1.13])]


def border(c,points):
    # Fit to a 64:27, square-pixel, unshifted horizontal gate. No inference
    # about occlusion, postprocessing, bokeh or the time between frame centres.
    if (c.data.type!='PERSP' or c.data.shift_x or c.data.shift_y or c.data.sensor_fit!='HORIZONTAL'
        or c.data.sensor_width!=36.):raise ValueError('Lens changed')
    m=np.asarray(c.matrix_world.inverted(),dtype='f')
    q=points@m[:3,:3].T+m[:3,3]
    if -q[:,2].max()<=c.data.clip_start or -q[:,2].min()>=c.data.clip_end:
        raise ValueError('Clipped subject')
    x,y,z=q.T
    gain=c.data.lens/(-36*z)
    u=x*gain
    v=y*gain*(64/27)
    return [.5+u.min(),.5-u.max(),.5-v.max(),.5+v.min()]


def check(sc,info,full=True):
    if (bpy.data.libraries or len(bpy.data.scenes)!=1 or len(sc.timeline_markers)!=4
         or any(t.use_module for t in bpy.data.texts) or sc['stage_npz_sha256']!=info['sha256']
         or sc['source_sha256']!=info['stage'] or sc.frame_start!=1 or sc.frame_end!=312
         or sc.unit_settings.scale_length!=1. or np.abs(np.asarray(sc['local_to_ENU'])-info['local_to_enu']).max()>2.e-5):
        raise ValueError('Reopen this stand-alone issue')
    core={v.get('stage_component'):v for v in sc.objects if v.get('stage_component')}
    if set(core)!=set(info['meshes']):raise ValueError('Missing scene elements')
    for k,r in info['meshes'].items():
        v=core[k]
        if len(v.data.vertices)!=r['vertices'] or len(v.data.polygons)!=r['triangles']:
            raise ValueError(k)
    roof=max(p.co.z for p in core['roof'].data.vertices)
    if abs(roof-.023-32.225/RATIO)>1.e-6:raise ValueError('Roof scale')
    trace=[]
    bodies=subjects(sc,core)
    borders=[]
    for i,(a,b,name) in enumerate(CAMS):
        m=sc.timeline_markers[i]
        if m.frame!=a or m.name!=name:raise ValueError('Camera cut')
        bounds=[]
        for n in range(a,b+1) if full else [a,(a+b)//2,b]:
            sc.frame_set(n)
            eye,target,f,stop,q=camera_pose(n,sc['framing'])
            c=sc.camera
            gaze=c.matrix_world.to_quaternion()@Vector((0.,0.,-1.))
            trace.append([(eye-c.matrix_world.translation).length,abs(c.data.lens-f),
                          (gaze-(target-eye).normalized()).length,
                          abs((q-eye).dot(gaze)-c.data.dof.focus_distance)])
            if c!=m.camera:raise ValueError(('Camera',n))
            bounds.append(border(c,bodies[i]))
        margins=np.min(np.asarray(bounds,dtype=float),axis=0)
        if sc['framing']==2 and margins.min()<.042:raise ValueError(('Framing',name,margins))
        borders.append(dict(shot=name,points=len(bodies[i]),left_right_top_bottom=margins.tolist()))
    error=np.max(trace,axis=0)
    if np.any(error>[.00001,.00003,.00001,.00002]):raise ValueError(('Camera check',error))
    sc.frame_set(54)
    return dict(frames=len(trace),framing=sc['framing'],error=error.tolist(),peak_mib=rss(),objects=len(sc.objects),
        lamps=len([ob for ob in sc.objects if ob.type=='LIGHT']),roof=float(roof),core_meshes=len(core),
        borders=borders,surfaces=sum(1 for m in bpy.data.materials if m.users),version=bpy.app.version_string)


def save(sc,o,info):
    path=o.save.resolve()
    if path.exists() or path.suffix!='.blend' or path.with_suffix('.json').exists():raise FileExistsError(path)
    sc.frame_set(54)
    paint(sc,o)
    sc.render.resolution_x=3840
    sc.render.resolution_y=1620
    sc.render.threads_mode='AUTO'
    sc.render.use_motion_blur=True
    sc.render.motion_blur_shutter=132/360
    sc.cycles.samples=48
    sc.render.use_persistent_data=False
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.region_3d.view_perspective='CAMERA'
                view.region_3d.view_camera_zoom=9.
                view.clip_start=.002
                view.clip_end=100.
                view.overlay.show_overlays=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False,compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    data=dict(model=info,sha256=sha(path),file=path.name,bytes=path.stat().st_size,check=check(bpy.context.scene,info))
    with path.with_suffix('.json').open('x') as f:json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
    print('Saved',data['sha256'],data['bytes'],data['check'],flush=True)


def run(o):
    info=json.loads(o.package.with_suffix('.json').read_text())
    if info['version']!='cabinet-06' or info['sha256']!=sha(o.package):raise ValueError('Model ID')
    if o.load:
        md=json.loads(o.load.with_suffix('.json').read_text())
        if md['model']!=info or sha(o.load)!=md['sha256']:raise ValueError('Model change')
        bpy.ops.wm.open_mainfile(filepath=str(o.load.resolve()),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
    else:sc=build(o,info)
    metrics=check(sc,info,full=o.reopen)
    print('Cameras',metrics,flush=True)
    if o.save:return save(sc,o,info)
    if o.reopen:return
    paint(sc,o)
    o.out.mkdir(parents=True,exist_ok=False)
    results=[]
    for n in o.frames:
        if not 1<=n<=sc.frame_end:raise ValueError('Unknown frame')
        sc.frame_set(n)
        path=(o.out/('F%04d.png'%n)).resolve()
        sc.render.filepath=str(path)
        start=time.monotonic()
        bpy.ops.render.render(write_still=True)
        row=dict(frame=n,sha256=sha(path),seconds=round(time.monotonic()-start,3),
            peak_mib=rss(),lens=sc.camera.data.lens,distance=sc.camera.data.dof.focus_distance,
            eye=list(sc.camera.matrix_world.translation),stop=sc.camera.data.dof.aperture_fstop)
        results.append(row)
        print('Exposed',n,row['seconds'],row['peak_mib'],row['sha256'],flush=True)
    with (o.out/'plates.json').open('x') as f:json.dump(dict(entries=results,check=metrics,
        width=o.width,samples=o.spp,shutter=o.shutter,iris=sc['camera_iris'],lighting=list(sc['lighting']),
        ev=o.ev,stage=info['stage'],package=info['sha256']),f,indent=2,allow_nan=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('package','out'):p.add_argument(k,type=Path)
    for k in ('save','load'):p.add_argument('--'+k,type=Path)
    p.add_argument('--reopen',action='store_true')
    p.add_argument('--framing',type=int,choices=[0,1,2])
    p.add_argument('--frames',nargs='+',type=int,default=[1,54,96,124,168,204,278])
    for name,n in [('width',640),('spp',4),('threads',1)]:p.add_argument('--'+name,type=int,default=n)
    for name,n in [('key',1.),('room',1.),('edge',1.),('fill',1.),('iris',1.),('ev',-.72),('shutter',0.)]:
        p.add_argument('--'+name,type=float,default=n)
    o=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    if (o.width<64 or o.width%64 or o.spp<1 or o.threads<1 or o.iris<=0
            or not 0<=o.shutter<=1 or (o.load and o.save)):
        p.error('Use a 64:27 gate, positive samples and iris, shutter in [0,1] and one source')
    run(o)

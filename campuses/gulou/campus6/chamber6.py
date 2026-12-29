"""The window bays of Jia-Yi and Wu-Ji-Geng. Two stand-alone Cycles sets.

Derive local metre coordinates from each building's own exterior and validate the
glass openings before making joinery or adding the original exterior trees.
All furnishing decisions are interpretive. Read the camera track unchanged.
"""
from pathlib import Path
import sys,math,hashlib,json,argparse
import numpy as np
import bpy
from mathutils import Matrix,Vector
from math import cos,sin,pi,tau
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from roomcraft6 import Set
from travelling6 import digest

SPEC={
    'jia':('bottle',2700,90,2300,-14.202,1.578,5.98,
           (453,452,10345,10346,10341,10343,1956,2007,379)),
    'wu':('office',2790,78,2293,-21.,1.5,6.24,
          (1567,1568,1566,1565,10283,10284,10281,10280))
}


def arrange(o,stage):
    key,start,n,i,x,w,d,trees=SPEC[o.which]
    edit=json.loads((o.take/'edit.json').read_text())
    script=o.take/'camera.txt'
    audit=json.loads((o.take/'sweep.json').read_text())
    if (digest(script)!=edit['hash'] or edit['hash']!=audit['poses_sha256'] or
        audit['failures'] or edit['fps']!=24 or len(edit['shots'])!=52):
        raise ValueError('Edit must match clearance check')
    if 'gulou_bld_'+o.which+'_envelope_01'!=stage.objects[i][1]:raise ValueError('Campus revision')
    shot,=[q for q in edit['shots'] if q['name']==key]
    if (shot['first'],shot['frames'])!=(start,n):raise ValueError(key)
    rows=np.loadtxt(script,skiprows=start,max_rows=n)
    if np.ptp(rows[:,5])>2.e-6:raise ValueError('Unexpected lens')
    a=stage.instances[i]
    m=a[:,:3]
    angle=math.atan2(m[1,0],m[0,0])
    u,v=cos(angle),sin(angle)
    R=np.array([[u,-v,0.],[v,u,0.],[0.,0.,1.]])
    if np.max(abs(R-m))>2.e-5:raise ValueError('Facade scale or lean')
    local=np.array([x,0.,.48])
    origin=a[:,3]+m@local
    T=np.column_stack((R,origin))
    points,t,j=stage.geo[stage.ids[i]]
    pick=np.array([r['label'].endswith('_pane_01') for r in stage.palette],bool)[j]
    q=points[t[pick]]-local
    inside=((q.min(1)>[-w,1.2,.699])&(q.max(1)<[w,d,3.2])).all(1)
    glass=q[inside]
    ends=[(d*2.-1.72)/3,0.]
    gaps=[]
    for face,axis,dist,other,at in [('main',1,d,0,0.),('end',0,-w,1,ends[0])]:
        plane=glass[abs(glass[:,:,axis].mean(1)-dist)<.18].reshape(-1,3)
        low,high=plane.min(0),plane.max(0)
        if face=='main':near,far=dist-.155,dist-.14
        else:near,far=dist+.14,dist+.155
        delta=np.max(np.abs([low[axis]-near,high[axis]-far,low[other]-at+.61,
                             high[other]-at-.61,low[2]-.86,high[2]-2.96]))
        if delta>.00002:raise ValueError((face,low,high))
        gaps.append(float(delta))
    eye=(rows[:,:3]-origin)@R
    poses=np.column_stack([eye,rows[:,3]-math.degrees(angle),rows[:,4:]])
    if (np.abs(eye[:,0]).max()>.94 or eye[:,1].min()<1.41 or eye[:,1].max()>2.
            or eye[:,2].min()<1.25):raise ValueError('Camera bay')
    return poses,dict(source_id=i,shot=key,first=start,frames=n,source=audit['geometry_sha256'],
                     script=edit['hash'],aperture_error_m=gaps,
                     local_to_ENU=T.tolist(),axial_span_m=2*w,rear_distance_m=d,
                     eye_min=eye.min(0).tolist(),eye_max=eye.max(0).tolist(),
                     trees=list(trees),basis='south court plan from prior metric block, source A10641')


def outside(s,stage,meta):
    s.group('01   窗外  ·  Grove')
    T=np.asarray(meta['local_to_ENU'])
    mats={}
    used={}
    for i in meta['trees']:
        j=stage.ids[i]
        title=stage.parts[j]['name']
        if 'grove' not in title:raise ValueError((i,title))
        if j not in used:
            data,faces,index=stage.geo[j]
            me=bpy.data.meshes.new(title)
            me.from_pydata(data.tolist(),[],faces.tolist())
            ids,inv=np.unique(index,return_inverse=True)
            for n in ids:
                if n not in mats:
                    item=stage.palette[n]
                    m=mats[n]=bpy.data.materials.new(item['label'])
                    m.use_nodes=True
                    c=(*item['rgb'],1.)
                    m.diffuse_color=c
                    bs=m.node_tree.nodes.get('Principled BSDF')
                    bs.inputs['Base Color'].default_value=c
                    bs.inputs['Roughness'].default_value=.73
                    if 'bark' not in item['label']:
                        bs.inputs['Emission Color'].default_value=c
                        bs.inputs['Emission Strength'].default_value=.239
                me.materials.append(mats[n])
            me.polygons.foreach_set('material_index',np.ascontiguousarray(inv.ravel(),'i'))
            me.update(calc_edges=True)
            used[j]=me
        ob=s.add(title,used[j])
        a=stage.instances[i].copy()
        a[:,3]-=T[:,3]
        ob.matrix_world=Matrix(np.vstack([T[:,:3].T@a,[0.,0.,0.,1.]]))
        ob['source_index']=i
    # The nearest measured trees remain at their true instance coordinates.
    # A simple distant ground plane and shaded canopy close the far field.
    h=-.498 if s.tag=='jia' else -3.62
    s.box('Garden · foreground','moss',0.,0.,h-.132,260.,260.,.257,0.)
    s.box('Footpath','sill',0.,8.64,h+.016,49.,1.56,.043,0.)
    for i in range(52):
        x=s.rng.uniform(-59.,31.)
        y=s.rng.uniform(27.,56.)
        z=s.rng.uniform(2.,5.4)
        s.ellipse('Garden · distant crown',s.rng.choice(['tea','moss','leaf','sap']),
                  x,y,z+h,4.2,4.7,s.rng.uniform(3.5,6.7),14,8)
    meta['real_background_triangles']=sum(len(stage.geo[stage.ids[i]][1]) for i in meta['trees'])


def camera(s,poses):
    s.group('02   摄影机  ·  Window move')
    cam=bpy.data.cameras.new(s.tag+' 36 mm gate')
    cam.type='PERSP'
    cam.sensor_width=36.
    cam.sensor_fit='HORIZONTAL'
    cam.lens=float(poses[0,5])
    cam.dof.use_dof=True
    cam.dof.aperture_fstop=float(poses[0,7])
    cam.dof.aperture_blades=9
    cam.clip_start=.024
    cam.clip_end=720.
    ob=s.add('G06 '+SPEC[s.tag][0],cam)
    s.cam=ob
    s.scene.camera=ob
    s.scene.frame_start=1
    s.scene.frame_end=len(poses)
    for i,p in enumerate(poses,1):
        ob.location=p[:3]
        ob.rotation_euler=(math.radians(90.+p[4]),0.,math.radians(p[3]))
        cam.dof.focus_distance=float(p[6])
        cam.keyframe_insert(data_path='dof.focus_distance',frame=i)
        for k in ('location','rotation_euler'):ob.keyframe_insert(data_path=k,frame=i)
    for data in [cam,ob]:
        for curve in data.animation_data.action.fcurves:
            for k in curve.keyframe_points:k.interpolation='LINEAR'


def frame(s,w,d,side=False):
    B=s.box
    off=s.tag=='wu'
    key='side' if side else 'end'
    s.group('04   侧窗  ·  Sash' if side else '05   正窗  ·  Sash')
    def position(x,y,z):
        return (-w-y,(2*d-1.72)/3+x,z) if side else (x,d+y,z)
    def part(name,mat,x,y,z,l,b,h,r=.003):
        ob=B(key+' · '+name,mat,*position(x,y,z),l,b,h,r)
        if side:ob.rotation_euler.z=pi*.5
        return ob
    light='leg' if off else 'sash'
    across='oak' if off else 'sash2'
    # Inward side of each reveal remains at 390 mm from the outer face.
    for a in [-1,1]:
        part('Frame',light,a*.626,-.17,1.91,.073,.161,2.17,.005)
        part('Back stop',across,a*.653,-.268,1.927,.048,.042,2.21)
        part('Inside trim',light,a*.68,-.406,1.939,.069,.033,2.206)
        part('Rebate',across,a*.646,-.406,1.939,.014,.041,2.16)
    part('Head',across,0,-.2,2.941,1.245,.148,.07,.004)
    part('Drip',across,0,-.416,3.031,1.482,.098,.044,.004)
    part('Stone sill','sill',0.,-.251,.827,1.443,.625,.068,.008)
    part('Apron',across,0.,-.421,.746,1.334,.078,.098)
    part('Sill nosing',across,0.,-.533,.851,1.448,.077,.04,.004)
    for j in range(2):
        y=-.218+j*.065
        z=1.385+j*1.05
        sheet=part('Window glass','glass',0.,y+.008,z,1.205,.0013,1.047,0.)
        sheet.visible_shadow=False
        for i in range(5):
            x=-.61+.305*i
            b=(.056 if i==2 else .019) if i%2==0 else .024
            part('Stile',light,x,y,z,b,.069,1.08)
            part('Putty','base',x-.5*b,y+.008,z,.009,.052,1.065,.001)
        for i in range(4):
            h=z+(i-1.5)*.35
            part('Rail',across,0.,y-.002,h,1.204,.073,.027 if i in (1,2) else .067)
            part('Rebate',across,0.,y-.041,h-.014,1.205,.013,.012,.001)
    for t in (-.412,.412):
        part('Latch plate','bronze',t,-.265,1.907,.092,.023,.041)
        part('Latch','gold',t+.008,-.284,1.925,.06,.035,.017)
        part('Catch','bronze',t,-.274,.982,.089,.024,.026)
        for a in [-1,1]:
            s.rod('Fastener','gold',position(t+a*.032,-.272,.984),position(t+a*.032,-.303,.984),.006)
        s.rod('Sash lift','gold',position(t-.036,-.303,.984),position(t+.036,-.303,.984),.007)


def shell(s,w,d):
    s.group('03   墙地与窗井  ·  Shell')
    B=s.box
    off=s.tag=='wu'
    hue='pale' if off else 'milk'
    trim='shell' if off else 'base'
    ceiling=3.286
    rear=d-.39
    left=-w+.39
    right=4.44 if off else w-.068
    out=right+.075
    mid=(out-w)*.5
    span=out+w
    B('Hall wall',hue,mid,.96,ceiling*.5,span,.21,ceiling)
    B('Door','oak',0.,1.086,1.238,.91,.035,2.476)
    B('Ceiling',hue,mid,(d+1.)*.5,ceiling+.091,span,d-.87,.184)
    B('Slab','apron',mid,(d+1.)*.5,-.088,span,d-.87,.156)
    B('Interior wall',hue,right+.048,(d+1.)*.5,ceiling*.5,.097,d-1.,ceiling)
    rail=(2*d-1.72)/3
    # Build a pair of solid leaves around each surveyed reveal. The office
    # shares its end bay with the next bay, including its second opening.
    for side,parts,ends in [(True,[rail],(1.,d)),(False,[0.,3.] if off else [0.],(left,out))]:
        def wall(a,b,low,high):
            if b-a<.001:return
            n=(a+b)*.5
            h=(low+high)*.5
            if side:B('Gable return',hue,-w+.195,n,h,.39,b-a,high-low,.001)
            else:B('Outer wall',hue,n,d-.195,h,b-a,.39,high-low,.001)
        prev=ends[0]
        for k in parts:
            wall(prev,k-.61,0,ceiling)
            wall(k-.61,k+.61,0,.786)
            wall(k-.61,k+.61,2.96,ceiling)
            prev=k+.61
        wall(prev,ends[1],0,ceiling)
    B('Baseboard',trim,mid,rear-.024,.085,span,.05,.186)
    B('End baseboard',trim,left+.021,(d+1)*.5,.085,.045,d-1.,.181)
    B('Baseboard',trim,right-.021,(d+1)*.5,.085,.045,d-1.,.181)
    if not off:
        B('Limewash','apron',right-.005,(d+1.)*.5,.459,.01,d-1.,.923)
        B('Limewash','apron',left+.004,(d+1.)*.5,.385,.01,d-1.,.766)
        B('Rail','base',right-.016,(d+1.)*.5,.972,.041,d-1.,.039,.004)
        B('Switch','china',right-.023,2.97,1.294,.049,.083,.112,.008)
        B('Toggle','iron',right-.053,2.971,1.293,.028,.019,.033)
    for j in range(43):
        y=1.086+j*.12
        if y>=d-.1:break
        B('Raised timber floor',s.rng.choice(['oak','desk','base']) if not off else
          s.rng.choice(['ash','pine','ash']),mid,y,-.008,span,.1192,.016,.0006)
    frame(s,w,d,True)
    frame(s,w,d)
    if off:
        last=s.current
        before=set(last.objects.keys())
        frame(s,w,d)
        for ob in s.current.objects:
            if ob.name not in before:ob.location.x+=3.
        # Paint-grade boards run horizontally in the Wu renovation.
        for j in range(34):
            z=.049+j*.097
            for a,b in [(left,-.724),(.724,2.276),(3.724,right)]:
                B('Salvaged slats','pale',(a+b)*.5,rear-.011,z,b-a,.021,.096,.0011)
            if z<.728 or z>3.04:
                for a in [0.,3.]:B('Salvaged slats','pale',a,rear-.011,z,1.449,.021,.096,.0011)
        for j in range(34):
            x=left+.07+.168*j
            B('Slatted ceiling','plastic',x,(rear+1.)*.5,3.18,.031,rear-1.,.155)
        for x in [0.,2.932]:
            B('Beam','plastic',x,1.85,3.01,.085,1.54,.102)
            B('LED strip','cold',x,1.85,2.956,.073,1.54,.016)


def illuminate(s):
    s.group('08   天光与灯光  ·  Lighting')
    sky=bpy.data.worlds.new('Gulou · high sky')
    sky.use_nodes=True
    node=sky.node_tree.nodes.get('Background')
    node.inputs['Color'].default_value=(.574,.773,1.,1.)
    node.inputs['Strength'].default_value=1.9
    s.scene.world=sky
    office=s.tag=='wu'
    _,_,_,_,_,w,d,_=SPEC[s.tag]
    Sun=(-3.91,15.,6.44) if not office else (-6.49,15.,5.91)
    s.light('Sun','SUN',Sun,8.82 if not office else 6.71,
            (1.,.643,.321) if not office else (1.,.738,.443),.023,(0.,0.,0.))
    # Portal fills approximate the diffuse part of the sky. They lie in
    # the reveals to avoid the blown, unshaded rectangle of a luminous window.
    s.light('Sky at end','AREA',(0.,d-.301,1.932),51. if office else 38.,(.67,.794,1.),1.13,
            (0.,2.,.974),1.93)
    s.light('Side window','AREA',(-w+.285,(d*2.-1.72)/3.,1.94),68. if office else 30.,(.746,.872,1.),1.106,
            (1.01,3.16,1.),1.96)
    if office:
        s.light('North window','AREA',(3.,d-.301,1.932),58.,(.734,.857,1.),1.14,(2.7,1.4,1.),1.94)
        s.light('Office fill','AREA',(1.245,2.48,2.995),46.,(.928,.984,1.),2.41,(1.,3.1,.78),.88)
    else:
        s.light('Paper bounce','AREA',(-.581,1.32,2.099),7.52,(1.,.801,.597),.819,(.616,4.28,.98),.667)


def check(scene,poses):
    ob=scene.camera
    gaps=[]
    for i,p in enumerate(poses,1):
        scene.frame_set(i)
        m=np.asarray(ob.matrix_world)
        front=(Matrix.Rotation(math.radians(p[3]),3,'Z') @ Matrix.Rotation(math.radians(p[4]+90.),3,'X'))
        axis=ob.data
        gaps.append([np.linalg.norm(m[:3,3]-p[:3]),abs(m[:3,:3]-np.asarray(front)).max(),
                     abs(axis.lens-p[5]),abs(axis.dof.focus_distance-p[6]),abs(axis.dof.aperture_fstop-p[7])])
    err=np.asarray(gaps).max(0)
    if max(err)>1.e-5:raise ValueError(('Camera deviation',err))
    scene.frame_set(1+len(poses)//2)
    return err.tolist()


def create(o):
    stage=Stage(o.stage)
    poses,meta=arrange(o,stage)
    aperture=meta['axial_span_m']*.5
    d=meta['rear_distance_m']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system='METRIC'
    sc.name='Gulou · '+('甲乙楼' if o.which=='jia' else '戊己庚楼')
    s=Set(sc,o.which)
    shell(s,aperture,d)
    if o.which=='jia':
        from lodging6 import dormitory
        dormitory(s)
    else:
        from deskset6 import office
        office(s)
    outside(s,stage,meta)
    illuminate(s)
    camera(s,poses)
    sc['shot']=meta['shot']
    sc['first']=meta['first']
    sc['survey']=meta['source']
    sc['camera_table']=meta['script']
    sc['local_to_ENU']=np.array(meta['local_to_ENU']).flatten().tolist()
    sc['evidence']='A10641. Reconstructed bay, conjectural staging. Original geometry and metric camera.'
    sc['credit']='© OpenStreetMap contributors · https://www.openstreetmap.org/copyright · ODbL 1.0'
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=48
    sc.cycles.use_denoising=True
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.max_bounces=5
    sc.cycles.diffuse_bounces=3
    sc.cycles.glossy_bounces=2
    sc.cycles.sample_clamp_indirect=5.
    sc.render.use_motion_blur=True
    sc.render.motion_blur_shutter=.413
    sc.render.resolution_x=2048
    sc.render.resolution_y=864
    sc.render.resolution_percentage=100
    sc.render.fps=24
    sc.render.fps_base=1.
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=-.19 if o.which=='wu' else .182
    meta['camera_error']=check(sc,poses)
    meta['meshes']=len(bpy.data.meshes)
    meta['objects']=len(sc.objects)
    meta['units']='m'
    meta['film_lens']=float(sc.camera.data.lens)
    meta['version']=bpy.app.version_string
    meta['view']=[sc.view_settings.look,sc.view_settings.exposure]
    txt=bpy.data.texts.new('01 · 相机与坐标.txt')
    txt.write('鼓楼校区  /  '+sc.name+'\n\n窗边摄影布景。家具、色彩、室外远景和光线含推定。'
              '\n摄影机、两扇窗、近景树木来自鼓楼第六稿。文件中以首开间轴线与地面的交点作为原点。'
              '\n场景自定义项 local_to_ENU 是回到鼓楼坐标的 3×4 矩阵，按行存放。单位米。'
              '\n第 1 帧对应影片 F%04d。\n\n'%meta['first']+sc['credit']+'\n')
    sc.frame_set(1+len(poses)//2)
    for screen in bpy.data.screens:
        for space in screen.areas:
            if space.type!='VIEW_3D':continue
            view=space.spaces.active
            view.region_3d.view_perspective='CAMERA'
            view.overlay.show_overlays=False
            view.shading.color_type='MATERIAL'
            view.clip_start=.021
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(o.out.resolve()),compress=True,check_existing=True)
    bpy.ops.wm.open_mainfile(filepath=str(o.out.resolve()),load_ui=False)
    result=bpy.context.scene
    meta['reopened']=check(result,poses)
    if len(result.objects)!=meta['objects'] or len(bpy.data.libraries):raise ValueError('External data')
    meta.update(blend=o.out.name,sha256=digest(o.out),bytes=o.out.stat().st_size)
    with o.out.with_suffix('.json').open('x') as f:json.dump(meta,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(meta['blend'],meta['bytes'],meta['objects'],meta['reopened'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('stage','take','out'):p.add_argument(arg,type=Path)
    p.add_argument('which',choices=list(SPEC))
    o=p.parse_args()
    if o.out.exists() or o.out.with_suffix('.json').exists() or o.out.suffix!='.blend':
        raise ValueError('A new .blend file is required')
    o.out.parent.mkdir(exist_ok=True,parents=True)
    create(o)

"""Measure the same two components in three pictures under frozen camera models.

The marker coordinates below are small independent measurements. Reproduction
does not require downloading the (copyrighted) photographs.
"""
from pathlib import Path
import sys,json
from math import cos,sin,atan2,radians
import numpy as np

# The last observation is a rectilinear krpano front face (90-degree square).
# Choose distributed controls. Do NOT fit the scrolls, plinth corners or star.
VR59=[
    ('west',[-28.05,0,18.915],[2934,4468],26),
    ('east',[28.05,0,18.915],[5712,4469],26),
    ('finial',[0,-6.69,32.225],[4312,3777],12),
    ('west_eave',[-6.35,-13.04,26.512],[3908,4103],16),
    ('east_eave',[6.35,-13.04,26.512],[4710,4106],16),
    ('shaft_w',[-5.01,-11.7,24.9],[3995,4190],27),
    ('shaft_e',[5.01,-11.7,24.9],[4639,4190],27)]
# x brackets of each upper scroll, y slab and grey-level cutoff. Pixel-centre
# ranges digitised on the original images, half open. VR is a crop at 3785,3624.
PROFILES={'archive':([(458,489),(587,613)],(73,80),137,130.,155.),
          'autumn':([(688,717),(807,826)],(189,196),138,110.,136.),
          'vr59':([(348,396),(661,704)],(224,242),131,313.75,384.)}


def estimate_photo(k,f):
    from PIL import Image
    a=np.asarray(Image.open(f).convert('L'))
    boxes,ys,t,*_=PROFILES[k]
    if a.shape!=dict(archive=(699,1080),autumn=(860,1530),vr59=(502,964))[k]:
        raise ValueError('Unexpected image grid')
    levels={}
    for cutoff in range(t-22,t+23,11):
        edges=[]
        for x0,x1 in boxes:
            points=[]
            for y in range(*ys):
                u=np.flatnonzero(a[y,x0:x1]<cutoff)+x0+.5
                if len(u):points.append((u[0],u[-1]))
            edges.append(np.median(points,axis=0))
        edges=np.asarray(edges)
        levels[cutoff]=float(np.diff(edges.mean(axis=1))[0])
    return levels


def cast(params,shape,xyz):
    x,y,z,a,b,c,f=params
    r=np.array([cos(a),-sin(a),0.])
    d=np.array([sin(a)*cos(b),cos(a)*cos(b),sin(b)])
    h=np.cross(r,d)
    q=np.asarray(xyz)-[x,y,z]
    u,v=(q@np.array([r,h]).T/(q@d)[:,None]*shape[0]*f/36).T
    return np.stack([shape[0]/2+u*cos(c)-v*sin(c),shape[1]/2-u*sin(c)-v*cos(c)],axis=1)


def vr_camera():
    from scipy.optimize import least_squares
    names,xyz,uv,w=zip(*VR59)
    xyz,uv,w=map(np.array,(xyz,uv,w))
    def errors(p):return cast([*p,18.],(8320,8320),xyz)-uv
    def target(p):return (errors(p)/w[:,None]).ravel()
    opt=least_squares(target,[-1.3,-80.,25.,-.024,.002,.0],loss='soft_l1',f_scale=1.,
        bounds=([-9.,-115.,17.,-.28,-.21,-.08],[9.,-60.,47.,.23,.28,.08]))
    if not opt.success:raise ValueError(opt.message)
    return [*opt.x,18.],dict(zip(names,errors(opt.x).round(2).tolist()))


def views(fit,p):
    archive=[0.,-63.67,26.346,0.,atan2(20.37-26.346,63.67-6.8),0.,50.26]
    return {'archive':(archive,(1080,699)), 'autumn':(fit,(1530,860)), 'vr59':(p,(8320,8320))}


def photograph(roofs,cameras):
    results={}
    for k,(cam,frame) in cameras.items():
        span=[]
        scroll=[]
        for s,sign in [('w',-1),('e',1)]:
            slate=roofs[s+'_slate']
            cap=slate[np.abs(slate[:,2]-30.513)<.0001]
            outer=cap[np.abs(cap[:,0])>=abs(cap[:,0]).max()-.0006]
            if len(outer)!=2:raise ValueError((k,s,len(outer)))
            span.append(float(cast(cam,frame,outer)[:,0].mean()))
            p=roofs[s+'_tile']
            # The turned part of the scroll projects above the plinth.
            # Intersect actual triangles with scanlines across the upper curl.
            faces=roofs[s+'_tile-f']
            local=(p[:,2]>30.611)&(abs(p[:,1]+6.69)<.224)
            patch=p[faces[local[faces].all(axis=1)]]
            pix=cast(cam,frame,patch.reshape(-1,3)).reshape(-1,3,2)
            y0=pix[:,:,1].min()
            top=patch[:,:,2].max()
            zproj=cast(cam,frame,[[0,-6.69,top],[0,-6.69,top-.4]])
            yc=zproj[1,1]-zproj[0,1]
            a=pix.reshape(-1,2)
            b=np.roll(pix,-1,axis=1).reshape(-1,2)
            rows=[]
            for j in np.linspace(.28,.91,11):
                y=y0+j*yc
                ok=(a[:,1]<y)!=(b[:,1]<y)
                t=(y-a[ok,1])/(b[ok,1]-a[ok,1])
                x=a[ok,0]+t*(b[ok,0]-a[ok,0])
                rows.append([x.min(),x.max()])
            scroll.append(float(np.median(rows,axis=0).mean()))
        star=cast(cam,frame,roofs['s_red'])
        results[k]=dict(scroll=round(scroll[1]-scroll[0],3),base=round(span[1]-span[0],3),
                        star=round(float(np.ptp(star[:,0])),3),
                        top=round(float(star[:,1].min()),3))
    return results


def roof_arrays(scene):
    out={}
    prefix='gulou_bld_north_01_towerroof_'
    for obj in scene.objects:
        if not obj.name.startswith(prefix):continue
        key=obj.name[len(prefix):]
        m=obj.data
        p=np.empty((len(m.vertices),3),'f')
        f=np.empty((len(m.loop_triangles),3),'i4')
        m.vertices.foreach_get('co',p.ravel())
        m.loop_triangles.foreach_get('vertices',f.ravel())
        M=np.asarray(obj.matrix_world)
        out[key]=p@M[:3,:3].T+M[:3,3]
        out[key+'-f']=f
    return out

def evaluate(raw,cameras):
    result=photograph(raw,cameras)
    for k,row in result.items():
        star={'archive':68,'autumn':54,'vr59':154}[k]
        scroll,base=PROFILES[k][3:]
        row.update(photo_scroll=scroll,photo_base=base,photo_star=star,
                  error_scroll=round(row['scroll']-scroll,3),
                  error_base=round(row['base']-base,3),
                  star_scaled_scroll_error=round(row['scroll']*star/row['star']-scroll,3),
                  star_scaled_base_error=round(row['base']*star/row['star']-base,3))
    return result


def adjust(p,name,cap,curl):
    """Separate the circular crest from the underlying slate shoulder."""
    q=p.copy()
    x=np.abs(q[:,0])
    d=np.abs(q[:,1]+6.69)
    z=q[:,2]
    def smooth(t):
        u=np.clip(t,0,1)
        return u*u*(3.-u*2.)
    # Apply continuously across each seam. Above the seat, turn the volute
    # slightly towards the finial. Do not shift either axial ridge or star.
    arm=smooth((x-1.62)/.806)*smooth((1.314-d)/.929)*smooth((z-29.3)/.68)
    tip=smooth((z-30.353)/.398)
    if name in ('w_tile','e_tile','w_ivory','e_ivory'):
        # Include the low neck under the pierced region, preserving shape.
        tip=smooth((z-30.216)/.431)
    q[:,0]+=np.sign(q[:,0])*arm*(cap+(curl-cap)*tip)
    return q


TRIALS={'prior':(0.,0.),'broad':(-.044,-.117),'inset':(-.047,-.222),'seated':(-.047,-.164)}


def revise(scene,tag):
    prefix='gulou_bld_north_01_towerroof_'
    settings=TRIALS[tag]
    changed={}
    for ob in scene.objects:
        if not ob.name.startswith(prefix):continue
        name=ob.name[len(prefix):]
        m=ob.data
        p=np.empty((len(m.vertices),3),'f')
        m.vertices.foreach_get('co',p.ravel())
        M=np.array(ob.matrix_world)
        orig=p@M[:3,:3].T+M[:3,3]
        new=adjust(orig,name,*settings)
        if not np.allclose(orig,new,atol=.000001,rtol=0):
            coords=(new-M[:3,3])@np.linalg.inv(M[:3,:3]).T
            count=int((abs(new[:,0]-orig[:,0])>.00001).sum())
            if count:changed[name]=count
            m.vertices.foreach_set('co',np.ascontiguousarray(coords,dtype='f').ravel())
            m.update()
    if 's_red' in changed:raise ValueError('Star shifted')
    return changed


def fit(fit_path,out):
    from scipy.optimize import least_squares
    vr,residual=vr_camera()
    old=json.loads(fit_path.read_text())
    data=dict(cameras=views(old['camera'],vr),vr_controls=VR59,vr_errors=residual,
              photos=PROFILES,measure='upper curl centre separation / outside of slate seat')
    with out.open('x') as fp:
        json.dump(data,fp,indent=2)
        fp.write('\n')


def trial(source,calibration,out):
    import bpy
    from mathutils import Matrix,Vector
    sys.path.insert(0,str(Path(__file__).parent))
    from district import light,aim,shoot
    out.mkdir(parents=True,exist_ok=False)
    cameras=json.loads(calibration.read_text())['cameras']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    with bpy.data.libraries.load(str(source),link=False) as (a,b):
        b.objects=[k for k in a.objects if k.startswith('gulou_bld_north_01_towerroof_')]
    for o in b.objects:sc.collection.objects.link(o)
    light(sc)
    sc.cycles.max_bounces=2
    bpy.context.view_layer.update()
    baseline=roof_arrays(sc)
    mesh={o.name:np.asarray([v.co[:] for v in o.data.vertices],'f') for o in sc.objects if o.type=='MESH'}
    report={}
    for tag in TRIALS:
        for k,val in mesh.items():
            m=sc.objects[k].data
            m.vertices.foreach_set('co',val.ravel())
            m.update()
        revise(sc,tag)
        bpy.context.view_layer.update()
        sample=roof_arrays(sc)
        report[tag]=evaluate(sample,cameras)
        for k in baseline:
            if k.endswith('-f') and not np.array_equal(baseline[k],sample[k]):raise ValueError('Topology')
            if not k.endswith('-f') and not np.allclose(baseline[k][:,1:],sample[k][:,1:],atol=2.e-6):
                raise ValueError(k)
        print(tag,report[tag],flush=True)
        aim(sc,(0,-63.67,26.346),(0,-6.69,29.85),176.)
        shoot(sc,out/(tag+'.png'),682,374,5)
    with (out/'measurements.json').open('x') as fp:json.dump(report,fp,indent=2)


if __name__=='__main__':
    if sys.argv[1]=='fit':fit(*[Path(a).resolve() for a in sys.argv[2:]])
    elif sys.argv[1]=='trial':trial(*[Path(a).resolve() for a in sys.argv[2:]])
    else:raise SystemExit('Use fit or trial')

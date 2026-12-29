"""One student cycling away from the camera in the avenue shot.

An illustrated everyday action, unrelated to a specific person. Metric hard
parts, articulated clothing and two-link leg and arm constraints. The same
component poses are used by the editable file and the negative.
"""
from pathlib import Path
from math import sin,cos,pi,tau,acos,atan2,sqrt
import argparse,json,sys,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))

INK=dict(
    coat='c4763f',cloth='dc8a4a',pocket='995135',flap='b25f37',wrist='633e34',
    tape='e0af75',pack='23353d',hem='1b2834',zip='787269',canvas='2e444c',
    strap='293638',tag='d8b988',ring_label='b9623c',cap='dfd7bb',trim='283338',
    skin='d29572',warm='c1795a',brow='4b342b',lip='a46151',eye='30262a',
    bang='292322',hair='211f21',braid='342c2b',ribbon='8c3933',sock='eddfc6',
    trouser='353b4a',knee='424655',denim='383d4b',fold='2a3242',seam='515765',
    outsole='897361',shoe='ece5d5',laces='fbf6ed',heel='9d7462',shoe_in='b4ac96',
    page='e8dbbe',book='8b3d30',khaki='b9a780',paperback='ece6d4',bottle='93a197')


def axis(a,i):
    m=np.eye(4)
    u,v=(i+1)%3,(i+2)%3
    m[u,u]=m[v,v]=cos(a)
    m[u,v]=-sin(a)
    m[v,u]=sin(a)
    return m


def shift(p):
    m=np.eye(4)
    m[:3,3]=p
    return m


def around(p,theta):return shift(p)@axis(theta,1)@shift(-np.array(p))


def unit(x):return x/np.linalg.norm(x)


def bone(a,b):
    z=unit(b-a)
    x=unit(np.cross([0.,1.,0.],z))
    y=np.cross(z,x)
    q=np.eye(4)
    q[:3,:3]=np.stack([x,y,z],axis=1)
    q[:3,3]=a
    return q


def point(m,p):return m[:3,:3]@p+m[:3,3]


def hinge(a,b,length,span,guide):
    d=b-a
    c=np.linalg.norm(d)
    if not abs(length-span)<c<length+span:raise ValueError(('IK extension',length,span,c))
    direction=d/c
    u=(length**2-span**2+c**2)/(2*c)
    reach=sqrt(max(0.,length**2-u**2))
    joint=a+u*direction+unit(np.array(guide)-np.dot(guide,direction)*direction)*reach
    angle=np.degrees(acos(np.clip((length**2+span**2-c*c)/(2*length*span),-1,1)))
    return joint,angle


def loft(g,mat,rows,n=20,fabric=.0,power=1.):
    # Each ring is (z, radius X/Y, offset X/Y, optional colour).
    rings=[]
    for j,(h,rx,ry,x,y,*_) in enumerate(rows):
        ring=[]
        for i in range(n):
            a=tau*i/n
            def oval(x):return np.copysign(abs(x)**power,x)
            r=1+fabric*(.46*cos(5*a-.8*j)+.213*sin(3.6*j+8*a)+.324*sin(7*a+.716*j))
            ring.append((x+rx*r*oval(cos(a)),y+ry*r*oval(sin(a)),h+.0031*fabric*oval(sin(a+.7*j))))
        rings.append(ring)
    for j in range(1,len(rings)):
        side=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
        g.add(rows[j][-1] if len(rows[j])>5 else mat,rings[j-1]+rings[j],side)
    g.add(mat,rings[0],[tuple(reversed(range(n)))])
    g.add(mat,rings[-1],[tuple(range(n))])


def sleeve(g,L,upper):
    if upper:
        profile=[(-.048,.018),(-.032,.058),(.0,.071),(.039,.073),(.075,.069),(.108,.065),(.13,.066),
                 (.153,.061),(.185,.059),(.205,.056),(.219,.058),(.241,.053),(.256,.054),(.277,.052),
                 (L,.054),(L+.018,.046),(L+.037,.018)]
        loft(g,'coat',[(h,w*1.03,w,.004*sin(h*19),.0) for h,w in profile],18,.051)
    else:
        profile=[(-.036,.018),(-.018,.044),(.01,.053),(.036,.058),(.061,.056),
                 (.113,.051),(.144,.049),(.169,.044),(.184,.047),(.211,.042),
                 (L-.036,.042),(L-.025,.043),(L-.019,.033),(L,.031)]
        loft(g,'cloth',[(h,w,w,.0,.0,'wrist' if h>L-.026 else 'coat') for h,w in profile],18,.052)


def jeans(g,L,upper):
    if upper:
        profile=[(-.072,.016),(-.055,.064),(-.023,.086),(0,.095),(.045,.098),(.094,.095),
            (.157,.092),(.218,.086),(.274,.079),(.314,.071),(.361,.066),(.382,.069),
            (.404,.062),(L,.064),(L+.031,.049),(L+.048,.026)]
        loft(g,'denim',[(h,w*1.055,w,.0,.0) for h,w in profile],20,.027)
    else:
        profile=[(-.048,.017),(-.031,.046),(-.011,.061),(.021,.064),(.076,.063),
                 (.139,.062),(.173,.058),(.203,.057),(.258,.052),(.295,.047),
                 (.341,.044),(L-.064,.048),(L-.053,.044),(L-.046,.046),(L-.02,.045)]
        loft(g,'trouser',[(h,w,w*.912,.006*sin(15*h),.0,'fold' if h>L-.05 else 'trouser')
                           for h,w in profile],18,.063)
        g.rod('sock',(0,0,L-.039),(0,0,L+.019),.034,.94,14)


def pack(g):
    # Soft day pack with a raised lid, zipper piping and small front pocket.
    loft(g,'canvas',[(.113,.043,.101,-.142,0),(.124,.061,.125,-.157,0,'hem'),
        (.139,.069,.137,-.158,0,'hem'),(.197,.073,.143,-.155,0),
        (.357,.079,.139,-.15,0),(.438,.065,.127,-.146,0),
        (.468,.054,.108,-.137,0),(.482,.031,.082,-.122,0)],28,.015,.71)
    loft(g,'pack',[(.144,.012,.084,-.216,0),(.152,.021,.108,-.223,0),
                   (.188,.023,.118,-.225,0),(.256,.023,.117,-.224,0),
                   (.276,.021,.112,-.222,0,'hem'),(.283,.014,.097,-.219,0)],22,.017,.64)
    g.box('tag',-.229,0,.391,.007,.044,.025)
    g.box('ring_label',-.233,0,.391,.003,.032,.009)
    g.box('zip',-.246,.074,.262,.007,.006,.029)
    for s in (-1,1):
        loop=[(-.124,.067*s,.438),(-.133,.093*s,.5),(-.061,.121*s,.532),
              (.03,.132*s,.529),(.089,.135*s,.478),(.099,.139*s,.368),
              (.054,.168*s,.282),(-.09,.149*s,.239),(-.173,.121*s,.158)]
        for a,b in zip(loop,loop[1:]):g.rod('strap',a,b,.016,1.,10)
        g.rod('zip',(-.217,.098*s,.326),(-.214,.092*s,.414),.0023,1.,7)
    g.rod('hem',(-.159,0,.498),(-.13,0,.463),.012,1.,7)
    g.rod('bottle',(-.173,-.139,.203),(-.178,-.138,.323),.031,.86,12)
    g.rod('trim',(-.178,-.138,.323),(-.178,-.138,.34),.021,1.,12)
    g.ball('hem',-.178,-.133,.207,.043,.041,.072,14,6)


def jacket(g):
    loft(g,'coat',[(-.044,.107,.144,.001,0),(-.022,.123,.162,-.002,0,'pocket'),
        (.003,.124,.165,-.005,0),(.035,.119,.157,-.005,0),(.062,.123,.153,-.007,0),
        (.086,.115,.149,-.009,0),(.118,.121,.148,-.008,0),(.158,.11,.147,-.006,0),
        (.185,.116,.15,-.003,0),(.213,.119,.153,.0,0),(.262,.122,.158,.005,0),
        (.335,.128,.167,.007,0),(.401,.123,.177,.005,0),(.437,.115,.19,.005,0),
        (.468,.109,.194,0.,0),(.496,.098,.179,0.,0),(.526,.076,.134,.0,0),
        (.539,.064,.093,.012,0)],26,.052)
    # Turned-down collar, folds and a hood between neck and shoulders.
    g.ball('flap',-.063,0,.482,.1,.158,.064,22,9)
    g.ball('cloth',-.043,0,.527,.097,.116,.042,21,8)
    g.rod('wrist',(.123,0,.02),(.128,0,.447),.004,.92,6)
    for s in (-1,1):g.rod('tape',(.097,s*.056,.517),(.137,s*.052,.392),.002,.947,5)
    g.rod('warm',(.008,0,.503),(.019,0,.614),.049,.933,14)
    pack(g)


def head(g):
    # Local zero is near the base of the skull. Profile only in film.
    loft(g,'skin',[(-.015,.037,.039,.031,0),(.0,.066,.061,.013,0),
        (.026,.084,.068,.006,0),(.053,.091,.073,.005,0),(.093,.099,.078,-.001,0),
        (.142,.096,.079,-.004,0),(.178,.086,.065,-.009,0),(.206,.048,.038,-.006,0)],24)
    g.ball('warm',.094,0,.069,.014,.016,.019,15,7)
    g.rod('lip',(.092,-.017,.038),(.092,.017,.038),.0021,.87,8)
    for s in (-1,1):
        g.ball('warm',-.008,s*.078,.075,.014,.011,.025,12,6)
        g.ball('eye',.09,s*.031,.092,.0046,.008,.003,12,6)
        g.rod('brow',(.094,s*.018,.107),(.081,s*.047,.109),.0034,.87,7)
    g.ball('hair',-.052,0,.106,.066,.086,.106,24,14)
    g.ball('bang',-.084,0,.093,.041,.074,.075,21,11)
    g.ball('braid',-.099,0,.059,.037,.046,.062,15,9)
    g.rod('ribbon',(-.104,0,.057),(-.126,0,.049),.03,.96,12)
    # Light commuting helmet with a lip, top vents and buckle.
    g.ball('trim',-.007,0,.154,.134,.098,.062,22,9)
    g.ball('cap',-.008,0,.173,.136,.101,.078,28,14)
    g.ball('trim',.073,0,.144,.073,.094,.009,18,6)
    for s in (-1,1):
        for r,start in ((.044,.237),(.078,.213)):
            g.ball('trim',-.022,s*r,start,.052,.008,.008,18,6)
        g.rod('trim',(.032,s*.087,.146),(.013,s*.067,.009),.0047,1.,7)
        g.rod('trim',(-.043,s*.086,.138),(.008,s*.072,.049),.0041,1.,6)
        g.rod('trim',(.013,s*.067,.009),(.034,0,-.018),.0035,1.,6)


def shoe(g):
    loft(g,'shoe',[(-.083,.105,.042,-.032,0),(-.077,.129,.048,-.037,0,'outsole'),
        (-.066,.133,.05,-.038,0,'shoe_in'),(-.057,.131,.051,-.037,0),
        (-.031,.127,.05,-.037,0),(-.02,.107,.045,-.051,0),
        (.005,.069,.044,-.078,0),(.017,.059,.039,-.09,0,'heel')],22,.014,.794)
    for i in range(4):
        g.rod('laces',(.01-.018*i,-.031,-.016+.007*i),(.012-.018*i,.031,-.016+.007*i),.0029,1.,7)
    g.box('heel',-.162,0,-.038,.008,.042,.023)


def stages(style):
    import bpy  # register mathutils before cycle6 imports it
    from cycle6 import Batch,cycle
    moving={}
    frame=cycle(style,moving)
    parts={'frame':frame}
    for k in ('rear','front','crank','pedal_l','pedal_r'):parts[k]=moving[k]
    if style in (0,1,2,5,6):
        frame.box('book',.641,0,.757,.182,.217,.069,-.08)
        frame.box('page',.641,0,.757,.186,.212,.054,-.08)
    for k in ['torso','pelvis','head']:parts[k]=Batch()
    jacket(parts['torso'])
    parts['pelvis'].ball('fold',0.,0.,-.008,.116,.138,.09,22,11)
    head(parts['head'])
    for side in ('l','r'):
        for k in ('thigh','shin','arm','fore','shoe','hand'):
            key=k+'_'+side
            g=parts[key]=Batch()
            if k=='thigh':jeans(g,.431,True)
            if k=='shin':jeans(g,.426,False)
            if k=='arm':sleeve(g,.304,True)
            if k=='fore':sleeve(g,.267,False)
            if k=='shoe':shoe(g)
            if k=='hand':
                g.ball('skin',0,0,0,.046,.041,.033,14,8)
                g.ball('warm',.026,0,-.014,.021,.036,.019,12,6)
    return parts,moving


def poses(route,parts,moving):
    values=[]
    joints=[[],[]]
    height=[]
    for j,(grid,s,roll) in enumerate(zip(route['grid'],route['metres'],route['roll'])):
        root=np.eye(4)
        root[:3]=grid
        base=root@axis(roll,0)
        turn=s/.331
        drive=turn*20./39.
        phase=moving['phase']-drive
        crank=around((-.094,0,.294),drive)
        body=np.array([-.244,.007*sin(phase),moving['saddle']+.076+.003*cos(2*phase)])
        torso=shift(body)@axis(-.012*sin(phase),2)@axis(.013*cos(phase),0)@axis(.354+.011*sin(2*phase),1)
        head=shift(point(torso,[.018,0,.572]))@axis(-.004-.22*roll,0)@axis(.082+.009*cos(2*phase),1)@axis(.052*sin(.328*s),2)
        local=dict(frame=np.eye(4),rear=around((-.535,0,.331),turn),front=around((.535,0,.331),turn),
                   crank=crank,torso=torso,head=head,pelvis=shift(body))
        for side,sgn in (('l',1),('r',-1)):
            angle=moving['phase']+(0 if sgn>0 else pi)
            old=np.array([-.094+.163*cos(angle),sgn*.145,.294+.163*sin(angle)])
            pad=point(crank,old)
            shoe_at=shift(pad)@axis(.048+.106*cos(angle-drive),1)
            local['pedal_'+side]=shoe_at@shift(-old)
            shoe=local['shoe_'+side]=shoe_at@shift([0,0,.094])
            ankle=point(shoe,[-.084,0,.0])
            hip=body+[0,sgn*.094,0]
            knee,k=hinge(hip,ankle,.431,.426,[1.,sgn*.104,.08])
            local['thigh_'+side]=bone(hip,knee)
            local['shin_'+side]=bone(knee,ankle)
            shoulder=point(torso,[0,sgn*.181,.445])
            hand=np.array([.273,sgn*.226,moving['bar']+.012])
            wrist=hand+[-.039,0,.02]
            elbow,e=hinge(shoulder,wrist,.304,.267,[-.5,sgn*.58,-1])
            local['arm_'+side]=bone(shoulder,elbow)
            local['fore_'+side]=bone(elbow,wrist)
            local['hand_'+side]=shift(hand)
            joints[0].append(k)
            joints[1].append(e)
            if np.max(abs(point(local['pedal_'+side],old)-pad))>1e-7:raise ValueError('pedal')
        height.append(point(head,[0,0,.251])[2])
        values.append([(base@local[name])[:3] for name in parts])
    m=np.array(values)
    ortho=m[:,:,:3,:3]
    if not np.all(np.isfinite(m)) or np.max(abs(np.linalg.det(ortho)-1))>2.e-6:raise ValueError('rotation')
    def limits(a):return [float(min(a)),float(max(a))]
    return m,dict(knee_deg=limits(joints[0]),elbow_deg=limits(joints[1]),top_m=limits(height),
                  kmh=limits(route['kmh']),rpm=limits(np.array(route['kmh'])/3.6*60/ (.331*tau)*20/39))


def sha(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def load_rig(path):
    meta=json.loads(path.with_suffix('.json').read_text())
    if meta['rider']!=sha(path):raise ValueError('Wrong rider hash')
    with open(path,'rb') as f:
        if f.read(8)!=b'RIDE0601':raise ValueError('format')
        def read(t,*s):return np.fromfile(f,t,int(np.prod(s))).reshape(s)
        nv,nt,nb,nf,start=map(int,read('<u4',5))
        if (nv,nt,nb,nf,start)!=(meta['vertices'],meta['triangles'],len(meta['parts']),
                                 meta['stop']-meta['rollin'],meta['rollin']):raise ValueError('header')
        v=read('<f4',nv,3)
        part=read('<u4',nv)
        t=read('<u4',nt,3)
        rgb=read('<f4',nt,3)
        poses=read('<f4',nf,nb,3,4)
        if f.read(1) or np.ptp(part[t],axis=1).any():raise ValueError('ownership')
    return meta,v,part,t,rgb,poses


def assemble(routefile,path,style):
    data=json.loads(routefile.read_text())
    parts,moving=stages(style)
    from kit import COLOURS
    colours={**COLOURS,**INK}
    m,ranges=poses(data,parts,moving)
    vertices=[]
    triangles=[]
    part=[]
    pigment=[]
    for i,g in enumerate(parts.values()):
        start=len(vertices)
        vertices.extend(g.v)
        part.extend([i]*len(g.v))
        for face,k in zip(g.f,g.m):
            colour=bytes.fromhex(colours[k])
            for j in range(1,len(face)-1):
                triangles.append((start+face[0],start+face[j],start+face[j+1]))
                pigment.append(tuple(colour))
    v,t=np.array(vertices),np.array(triangles)
    a,b,c=v[t].transpose(1,0,2)
    use=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1.e-11
    rgb=(np.array(pigment)[use]/255.)**2.2
    t=t[use]
    if path.with_suffix('.json').exists():raise FileExistsError(path.with_suffix('.json'))
    first=data['first']-1
    if list(range(first,data['stop']))!=data['frames']:raise ValueError('Frame continuity')
    with open(path,'xb') as f:
        f.write(b'RIDE0601')
        for val,dtype in [([len(v),len(t),len(parts),len(m),first],'<u4'),
                          (v,'<f4'),(part,'<u4'),(t,'<u4'),(rgb,'<f4'),(m,'<f4')]:
            np.asarray(val,dtype=dtype).tofile(f)
    meta=dict(rider=sha(path),route=sha(routefile),track=data['track'],style=style,
        vertices=len(v),triangles=len(t),parts=list(parts),rollin=first,stop=data['stop'],
        travel_m=data['metres'][-1]-data['metres'][1],wheel_fit_max_m=data['wheel_fit_max_m'],**ranges)
    with open(path.with_suffix('.json'),'x') as f:json.dump(meta,f,indent=2,allow_nan=False)
    if np.max(abs(load_rig(path)[-1]-m))>.00004:raise ValueError('pose precision')
    print(json.dumps(meta,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('route',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--style',type=int,choices=range(8),default=1)
    opt=p.parse_args()
    assemble(opt.route,opt.output,opt.style)

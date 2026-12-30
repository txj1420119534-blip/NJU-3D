"""Five removable faces, in metres, fitted over the old museum title cards.

VR34, A10631 and the Archive's own institutional pages. The rear returns
enclose the earlier stub inscriptions without modifying the linked library.
The 05 frame and the old mounting hardware remain under the insert.
"""
from pathlib import Path
from math import pi,cos,sin
import sys,json,argparse
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from summer6 import Wardrobe,Mesh,Stage,digest
from oak6 import door


FRAME='gulou_bld_museum_patina_05'
MOUNT='gulou_bld_museum_01_portal'
DOOR='gulou_bld_museum_portal_06'
TEXT=[['南京大学','校史研究室'],['全国档案系统先进集体'],['南京大学','档案馆'],
      ['科技事业单位档案管理','国家一级'],['江苏省','爱国主义教育基地']]
WIDTH=.694
FACE=11.459
# East and west labels here refer to the view from the outside. Heading is
# near south so x>0 is on screen left. Keep all five faces addressable.
OFFSETS=[(2.207,2.2415,.468),(2.207,2.7295,.468),(2.207,3.2175,.468),
         (-2.207,2.9095,.452),(-2.207,2.3505,.452)]
METAL=31
LEO=['platform','guard_left','guard_left_trim','guard_right','guard_right_trim','portal']


def mount(a):
    mats=[]
    for name,count in ((MOUNT,320),(FRAME,160),(DOOR,8296)):
        i,=[k for k,(ob,geom,_) in enumerate(a.objects) if geom==name and ob=='gulou_bld_museum_02']
        p=a.geo[a.ids[i]][0]
        mask=(abs(abs(p[:,0])-2.207)<.363)&(p[:,1]>11.35)&(p[:,1]<11.56)&(p[:,2]>1.975)&(p[:,2]<3.49)
        face=p[mask]
        if len(face)!=count:raise ValueError(('Mounting has changed',i,len(face)))
        if not mats:
            marks=face[(abs(face[:,1]-11.393)<.0002)&(abs(abs(face[:,0])-2.207)<.248)]
            if len(marks)!=60:raise ValueError('Fifteen original rules')
        near=float(11.448-face[:,1].max())
        if near<.00128 or near>.055:raise ValueError(('Front surface',near))
        # The outer shell is 3 mm thick, clear of the lettering it covers.
        if np.max(abs(abs(face[:,0])-2.207))>=.347:raise ValueError('Side return')
        for x,z,h in ((2.207,2.7295,1.478),(-2.207,2.9095,.47),(-2.207,2.3505,.47)):
            if (np.any((abs(face[:,0]-x)<.347)&(abs(abs(face[:,2]-z)-h*.5)<.005))):
                raise ValueError('End return')
        mats.append(a.instances[i])
    for i,s in enumerate(LEO,2460):
        if a.objects[i][1]!='gulou_bld_museum_'+s+'_06':raise ValueError('Lion shading ID')
        mats.append(a.instances[i])
    if not np.allclose(mats,mats[0]) or not np.allclose(mats[0][:,:3].T@mats[0][:,:3],np.eye(3)):
        raise ValueError('All elements must share the reference system')
    return mats[0]


def rounded(x,z,r,n=8):
    ring=[]
    for j in range(4):
        u=(x-r)*(1 if j in (0,3) else -1)
        v=(z-r)*(1 if j<2 else -1)
        for a in np.linspace(j*pi/2,(j+1)*pi/2,n):
            ring.append((u+r*cos(a),v+r*sin(a)))
    return np.array(ring)[::-1]


def edge(x,z,y,r):
    return np.insert(rounded(x,z,r),1,y,axis=1)


def back(book):
    g=Mesh(book,'Museum | Three back trays')
    for x,z,h in ((2.207,2.7295,1.478),(-2.207,2.9095,.47),(-2.207,2.3505,.47)):
        # Actual capping plate, jacket around the edges, and open back.
        tr=np.array([x,0.,z])
        wide=.353
        high=h*.5
        tube=[(0.,11.359),(0.,11.45),(.001,11.4512),(.002,11.4514),(.003,11.4514),
              (.003,11.448),(.003,11.359),(0.,11.359)]
        g.loop(np.stack([edge(wide-a,high-a,y,.008-a)+tr for a,y in tube]),'705135/31',caps=False)
        g.loop(np.stack([edge(wide-.003,high-.003,y,.005)+tr for y in (11.448,11.4514)]),'868176/21')
    g.finish()


def shape(book,typeface,k):
    name=('Research','Archive award','Archives','Archive services','Education')[k]
    top='Museum | '+name+' | '
    x,z,h=OFFSETS[k]
    w=WIDTH*.5
    v=h*.5
    offset=np.array([x,FACE,z])
    g=Mesh(book,top+'Surface')
    rim=np.stack([edge(w-a,v-a,b,.00725-a) for a,b in
                 [(.0028,-.0078),(.0,-.0062),(.0,-.0022),(.0005,-.0012),(.00148,-.00029),(.00247,0.)]])
    g.loop(rim,('b78f42/31','977232/31','ac893e/31','c39a45/31','e5dbca/21')[k])
    g.loop(np.stack([edge(w-.006-a,v-.006-a,b,.005-a) for a,b in
                     [(.0,.00015),(.0005,.00065),(.0015,.00065),(.002,.00015)]]),
           'e1bd77/31' if k<4 else 'dacbb0/21',caps=False)
    if k==3:
        # A separate circular carrier for the award's mark. The sightline
        # only resolves its gold edge and red ground. No invented insignia.
        a=np.arange(60)[::-1]*pi/30.
        def disk(y,r):
            return np.stack([r*np.cos(a),np.full_like(a,y),.127+r*np.sin(a)],1)
        g.loop(np.stack([disk(.0,.056),disk(.002,.056),disk(.0035,.053)]),'d9ac5e/31')
        g.loop(np.stack([disk(.0034,.047),disk(.0046,.0465)]),'9f4226')
    g.finish(shift=offset)
    g=Mesh(book,top+'Fasteners')
    for i in (-1,1):
        for j in (-1,1):
            a=np.arange(24)[::-1]*pi/12.
            cx,cz=i*(w-.02),j*(v-.0197)
            def ring(y,r):return np.stack([cx+r*np.cos(a),np.full_like(a,y),cz+r*np.sin(a)],1)
            g.loop(np.stack([ring(y,r) for y,r in [(0.,.0078),(.0008,.0078),(.0015,.0071),
                                                    (.0018,.0054),(.0028,.0047),(.0033,.0028)]]),'be965a/31')
            d=.31+i*.69+j*.43+i*j*.175+k*.958
            t=np.array([[cos(d),-sin(d)],[sin(d),cos(d)]])
            side=rounded(.0047,.00073,.00066,4)@t
            side+=np.array([cx,cz])
            g.loop(np.stack([np.insert(side,1,y,axis=1) for y in (.0024,.00337)]),'3d342c')
    g.finish(shift=offset)
    g=Mesh(book,top+'Enamel')
    with np.load(typeface,allow_pickle=False) as f:
        p,t=f[str(k)+'p'],f[str(k)+'t']
        if list(f[str(k)+'words'])!=TEXT[k] or np.max(abs(p[:,0]))>.307 or np.max(abs(p[:,2]))>.161:
            raise ValueError('Writing outside plate')
        g.add(p,t,('251f1c','ba4627','191816','281e16','832d21')[k])
    g.finish(shift=offset)


def build(o):
    a=Stage(o.scene)
    ref=mount(a)
    plan=json.loads((o.cut/'edit.json').read_text())
    sweep=json.loads((o.cut/'sweep.json').read_text())
    if (plan['hash']!=digest(o.cut/'camera.txt') or sweep['poses_sha256']!=plan['hash']
        or sweep['failures'] or sweep['geometry_sha256']!=digest(o.scene/'survey.geo')
        or plan['rig']!=digest(o.scene/'rig.json') or any(j in a.mode for j in (METAL,32,33))):
        raise ValueError('Stage')
    grid=np.array(json.loads((o.scene/'rig.json').read_text())['frames']['museum'])[:3]
    if np.max(abs(ref-grid))>.00001:raise ValueError('Museum coordinates')
    book=Wardrobe()
    back(book)
    for k in range(len(TEXT)):shape(book,o.letters,k)
    door(book)
    for entry in book.palette:entry['label']=entry['label'].replace('summer_','gulou_nameplate_')
    for j,(name,k,_) in enumerate(book.draw):book.draw[j]=(name,k,ref.copy())
    # Ray clearance lower bound for every shot and quarter-frame between
    # neighbouring poses in the same shot. Include the full return depth.
    frames=np.loadtxt(o.cut/'camera.txt')
    cam=frames[:,:3]
    lines=frames[:-1,-1]==frames[1:,-1]
    sub=np.concatenate([cam]+[(cam[:-1]+t*np.diff(cam,axis=0))[lines] for t in (.25,.5,.75)])
    local=(sub-ref[:,3])@ref[:,:3]
    guard=1.e3
    for x,low,high in ((2.207,1.987,3.472),(-2.207,2.112,3.148)):
        delta=local-np.clip(local,[x-.355,11.351,low],[x+.355,11.467,high])
        guard=min(guard,float(np.linalg.norm(delta,axis=1).min()))
    distances={}
    for title,vertices,_,_ in book.meshes:
        delta=local-np.clip(local,vertices.min(0)-.0001,vertices.max(0)+.0001)
        distances[title]=float(np.linalg.norm(delta,axis=1).min())
    nearest=min(distances.values())
    if nearest<.42:raise ValueError(('New obstacle near camera',distances))
    book.save(o.out,dict(base=sweep['geometry_sha256'],edit=plan['hash'],text=TEXT,
        local=OFFSETS,width_m=WIDTH,estimated=True,ref=ref.tolist(),face_y=FACE,probes=len(local),
        bounds_m=nearest,plates_bounds_m=guard,by_mesh=distances,
        typeface=digest(o.letters),front_gap_m=.0014,shot=['lion','lintel'],
        sources=['VR34','A10631','MH01','MH02','MH03']),manifest='brass.json')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('scene','cut','letters','out'):cli.add_argument(key,type=Path)
    build(cli.parse_args())

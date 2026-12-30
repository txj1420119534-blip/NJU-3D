"""A10671-08 rephotography. Two surrounds and three parts per moving leaf.

The 06 walkway keeps a pair of glass doors at 86 degrees. This alternate
exterior exposure closes the inner pair about their actual pivots, then
rebuilds the print behind the glass. All references are in metres.
"""
from pathlib import Path
import argparse,sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from summerforms6 import Mesh
from travelling6 import digest

WORDS=['团结奋斗','争先进位','坐言起行','应势而动','南京大学']
SITE='gulou_bld_east_02'
NAMES=['01_Inscription','01_Inscription.001','01_portal','vestibule_06']
IDS=[2366,2367,2368,2405]
ROT=np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])
AXIS=-11.887
FACE=-11.890
SHADE='64476d/46'
GLASS='d5e9ea/45'
BRIGHT='abafb1/47'
IRON='686563/47'


def basis(a):
    ref=a.instances[2368]
    for i,name,j,n in zip(IDS,NAMES,[364,365,366,403],[1524,3234,776,5902]):
        if (list(a.objects[i])!=[SITE,'gulou_bld_east_'+name,j] or len(a.geo[j][0])!=n or
                len(a.users[j])!=1 or np.max(abs(ref-a.instances[i]))>1.e-6):
            raise ValueError(('Unexpected object or mesh order',i))
    return ref


def set_up(book,a):
    # Keep the complete stone, coping, mahogany and the threshold together.
    # Only the 40 + 224 vertices enclosed by the surveyed glass lights move.
    palette={}
    def remap(k):
        if k not in palette:
            palette[k]=len(book.palette)
            book.palette.append(dict(a.palette[k],label='Art | Base %03d'%k))
        return palette[k]
    results=[]
    for source,j,lift,name in ((2368,366,slice(736,776),'Mahogany'),
                                (2405,403,slice(0,224),'Masonry')):
        v,t,m=a.geo[j]
        moving=np.zeros(len(v),dtype=bool)
        moving[lift]=True
        hits=moving[t]
        choose=hits.all(1)
        if not np.array_equal(choose,hits.any(1)):raise ValueError('Split face')
        for flag in [False,True]:
            idx=np.flatnonzero(moving==flag)
            faces=t[choose==flag]-idx[0]
            colors=m[choose==flag]
            if faces.max()>=len(idx) or np.ptp(idx)!=len(idx)-1:raise ValueError('Index')
            original=v[idx].astype(float)
            if flag:results.append((source,original@ROT,faces,colors))
            else:
                materials=np.array([remap(k) for k in colors])
                if source==2368:
                    for start,hand in ((352,-1),(696,1)):
                        # The vertical strip at -13.2535 was shared with a
                        # 44 mm glass proxy. Glaze into the timber rebate.
                        glazing=original[start:start+8]
                        if (abs(glazing[:,0].min()+13.2535)>.00001
                            or abs(glazing[:,0].max()+12.3965)>.00001
                            or abs(glazing[:,1].mean()+1.015*hand)>.00001):
                            raise ValueError('Unexpected outer door')
                        glazing[:,0]=np.clip(glazing[:,0],-13.2195,-12.4185)
                        glazing[:,1]=.012/.044*(glazing[:,1]+1.015*hand)-1.015*hand
                        group=((faces>=start)&(faces<start+8)).all(1)
                        if group.sum()!=12 or (colors[group]!=365).any():raise ValueError('Outer glass')
                        materials[group]=book.material('e8f4f7/19')
                book.mesh('Arts | '+name,original,faces,materials)
    return results


def rotate(p,side,opening):
    radians=np.radians(-side*opening)
    s,c=np.sin(radians),np.cos(radians)
    pivot=(.955*side,AXIS)
    return (p-pivot)@np.array([[c,s],[-s,c]])+pivot


def close(p,indices,m,side):
    # The complete connected pieces for a single side, no outer frames.
    signed=side*p[:,0]>0
    mask=signed[indices]
    if not np.array_equal(mask.all(1),mask.any(1)):raise ValueError('Across the seam')
    if not mask.any():return None
    keep=mask.all(1)
    use,compact=np.unique(indices[keep],return_inverse=True)
    faces=compact.reshape(-1,3)
    pts=p[use].copy()
    old=pts[:,:2].copy()
    pts[:,:2]=rotate(old,side,-86)
    error=float(abs(rotate(pts[:,:2],side,86)-old).max())
    if error>1.e-6:raise ValueError('Hinge inversion')
    colors=m[keep]
    for slot in (365,429):
        if slot not in colors:continue
        disk=pts[np.unique(faces[colors==slot])]
        xy=disk.copy()
        xy[:,0]*=side
        bounds=np.stack([xy.min(0),xy.max(0)])
        if np.max(abs(bounds-[[.012,-11.8975,.1],[.965,-11.8765,2.709]]))>1.e-5:
            raise ValueError(('Pane',side,bounds))
    # Retain the two jambs. Place the printed band just behind the front
    # interface. Pull the loose channel and centre stay onto the glass.
    for slot in (386,430):
        idx=np.unique(faces[colors==slot])
        if not len(idx):continue
        pts[idx,1]=np.interp(pts[idx,1],[pts[idx,1].min(),pts[idx,1].max()],[FACE,FACE+.003])
        pts[idx,2]=np.interp(pts[idx,2],[pts[idx,2].min(),pts[idx,2].max()],[1.532,2.212])
        pts[idx,0]=side*np.interp(abs(pts[idx,0]),[.012,.936],[.019,.947])
    centre=(abs(pts[:,0])<.029)&(pts[:,1]<-11.96)
    pts[centre,1]+=.0745
    return pts,faces,colors,error


def ironwork(book,side,name):
    # Ferrules and rounded ends for the pair of standoff door pulls.
    g=Mesh(book,'Arts | '+name+' fittings')
    for z in (.853,1.472):
        for y in (-11.8975,-11.8765):
            g.tube([(side*.071,y+v,z) for v in [-.0058,-.004,-.0015,.004]],
                   [.018,.025,.026,.022],BRIGHT,24)
    for z in (1.476,.848):
        g.ball((side*.071,-11.945,z),(.012,.024,.019),IRON,18,10)
    for z in (.148,2.646):
        for x in (.052,.093,.868):
            g.tube([(side*x,-11.904+v,z) for v in [.002,0,-.001,-.002]],
                   [.005,.006,.005,.003],BRIGHT,12)
    g.finish(ROT)


def lettering(book,f,side,name):
    g=Mesh(book,'Arts | '+name+' transfer')
    ink=np.array([book.material('e7e9df/48'),book.material('dfb66d/49')])
    for i in ([0,2,4] if side<0 else [1,3]):
        j=str(i)
        v,t,ids=f[j+'p'].astype(float),f[j+'t'],f[j+'ink']
        if str(f[j+'legend'])!=WORDS[i] or ids.shape!=(len(t),) or ids.max()>1:
            raise ValueError('Check text')
        v[:,1]+=FACE
        u=v[:,0]*side
        if u.min()<.096 or u.max()>.9 or v[:,2].min()<1.57 or v[:,2].max()>2.176:
            raise ValueError('Caption outside print')
        if v[:,1].min()<AXIS-.010 or v[:,1].max()>FACE+.001:raise ValueError('Ink depth')
        g.add(v,t,ink[ids])
    g.finish(ROT)


def build(o):
    from summer6 import Wardrobe
    a=Stage(o.stage)
    ref=basis(a)
    plan=json.loads((o.take/'edit.json').read_text())
    sweep=json.loads((o.take/'sweep.json').read_text())
    grid=np.array(json.loads((o.stage/'rig.json').read_text())['frames']['east'])[:3]
    if (plan['hash']!=digest(o.take/'camera.txt') or sweep['poses_sha256']!=plan['hash']
            or sweep['failures'] or sweep['geometry_sha256']!=digest(o.stage/'survey.geo')
            or plan['rig']!=digest(o.stage/'rig.json') or any(m in a.mode for m in range(45,50))
            or np.max(abs(ref-grid))>.00001):raise ValueError('Different stage or take')
    book=Wardrobe()
    pieces=set_up(book,a)
    remap={365:GLASS,429:GLASS,386:SHADE,430:SHADE,387:BRIGHT,431:IRON,
           432:'92724d/47',433:BRIGHT}
    tally={};err=0.
    with np.load(o.letters,allow_pickle=False) as f:
        for side,name in [(-1,'Left'),(1,'Right')]:
            door=Mesh(book,'Arts | '+name+' inner door')
            for src,p,t,m in pieces:
                val=close(p,t,m,side)
                if val is None:continue
                pts,tri,colors,e=val
                tally[f'{name}-{src}']=len(pts)
                err=max(err,e)
                door.add(pts,tri,[book.material(remap[k]) for k in colors])
            door.finish(ROT)
            lettering(book,f,side,name)
            ironwork(book,side,name)
    if sum(tally.values())!=264:raise ValueError(tally)
    for m in book.palette:m['label']=m['label'].replace('summer_','Art | ')
    for i,(k,j,_) in enumerate(book.draw):book.draw[i]=(k,j,ref.copy())
    # Test the footprint of the moving doors against all camera centres
    # and every quarter step on each shot. These doors block navigation.
    pos=np.loadtxt(o.take/'camera.txt')
    cam=pos[:,:3]
    valid=pos[:-1,-1]==pos[1:,-1]
    pts=np.vstack([cam]+[(cam[:-1]+x*np.diff(cam,axis=0))[valid] for x in (.25,.5,.75)])
    frame=(pts-ref[:,3])@ref[:,:3]
    delta=frame-np.clip(frame,[-11.99,-1,.095],[-11.80,1,2.72])
    nearest=float(np.linalg.norm(delta,axis=1).min())
    if nearest<.5:raise ValueError('Camera at doorway')
    book.save(o.out,dict(base=sweep['geometry_sha256'],edit=plan['hash'],letters=digest(o.letters),
        caption=WORDS,estimated=True,source=['A10671-08','EA01'],moved=tally,
        reverse_error_m=err,probes=len(pts),bounds_m=nearest,ref=ref.tolist(),
        site=SITE,omit=IDS,originals=['gulou_bld_east_'+n for n in NAMES],
        shot=['east','inscription'],hinge_x=.955,hinge_y=AXIS,rotation_deg=-86,
        opening_m=[1.93,2.609],film_z=[1.532,2.212]),manifest='arts.json')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ['stage','take','letters','out']:cli.add_argument(key,type=Path)
    build(cli.parse_args())

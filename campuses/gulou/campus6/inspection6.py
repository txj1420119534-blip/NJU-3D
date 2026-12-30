"""Bind motion, exposure and contact prints to the selected, decoded negatives.

Same shot name does not imply same exposure. Only reuse proof records with
the selected media digest. Missing views/measurements are made from the
actual movie. The contacts directory is local and uses relative links.
Its JSON index contains no machine paths. First frame is zero.
"""
from pathlib import Path
import argparse,json,os,sys,math
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import gather,rd,FPS,SIZE,digest
import dailies6,cadence6


def check_movement(source,shot,media):
    m=rd(source)
    left,right=shot['first'],shot['stop']
    checks={'name':shot['name'],'title':shot['title'],'count':shot['frames'],
            'start':left,'frames_sha256':media,'rate':FPS,
            'size':[cadence6.W,cadence6.H],'measurement':'p50 p90 p95'}
    if any(m[key]!=v for key,v in checks.items()):raise ValueError(('Wrong take',source))
    rows=m['measurements']
    if [v['index'] for v in rows]!=list(range(left+1,right-1)):
        raise ValueError(('Lost measurement',source))
    for k in ('light','speed','second_difference'):
        for v in rows:
            if v['count']<15 and k not in v:continue
            a,b,c=v[k]
            if not (0<=a<=b<=c and math.isfinite(c) and v['candidates']>=v['count']>=15):
                raise ValueError((source,'Invalid quantiles',k,v))
        if cadence6.pack(rows,k)!=m[k]:raise ValueError((source,'Wrong aggregate',k))
    if (m['points']!=sum(v['count'] for v in rows if 'light' in v) or
        m['sparse']!=[v['index'] for v in rows if 'light' not in v] or
        any(not left<i<right for i in m['repeats'])):
        raise ValueError(('Invalid point count or frame',source))
    return {key:v for key,v in m.items() if key not in (*checks,'measurements')}


def lookup(roots,name,record,key,value):
    for root in roots:
        item=root/name
        path=item/record if record else item
        if path.is_file() and rd(path)[key]==value:return item.resolve()
    return None


def relative(f,d):
    os.symlink(os.path.relpath(f,d.parent),d,target_is_directory=f.is_dir())
    if not f.samefile(d):raise OSError(d)


def run(o):
    size=[3840,1620] if o.road else SIZE
    count=o.count or len(rd(o.take/'edit.json')['shots'])
    negatives,cut,n=gather(o.folders,o.take,count,size=size)
    if o.output.exists() or o.out.exists():raise FileExistsError('Use two new output paths')
    o.output.mkdir(parents=True)
    track=o.output/'motion'
    track.mkdir()
    book=[]
    watched=sparse=points=0
    flags={}
    for ii,(f,m) in enumerate(negatives,1):
        sha=m['media']['sha256']
        shot=m['source']['shot']
        first,stop=shot['first'],shot['stop']
        dest=o.output/f.stem
        ready=lookup(o.contacts,f.stem,'review.json','clip_sha256',sha)
        if ready:relative(ready,dest)
        review=dailies6.check(f,m,o.output)
        if (review['clip']!=f.name or review['first']!=first or review['stop']!=stop or
            review['frames']!=stop-first or review['title']!=shot['title'] or
            review['plate_frame']!=first+(stop-first)//2 or review['samples'][0]!=first or
            review['samples'][-1]!=stop-1 or len(review['samples'])!=(6 if stop-first<180 else 18)
            or review['samples']!=sorted(set(review['samples']))):
            raise ValueError(('Bad contact sheet',f.stem))
        with Image.open(dest/'middle.jpg') as photo:
            if list(photo.size)!=size:raise ValueError(('Size',dest))
            photo.verify()
        target=track/(f.stem+'.json')
        old=lookup(o.motion,target.name,None,'frames_sha256',sha)
        if old:relative(old,target)
        else:cadence6.audit(f,f.with_suffix('.json'),target,size)
        movement=check_movement(target,shot,sha)
        points+=movement['points']
        watched+=len(review['samples'])
        sparse+=len(movement['sparse'])
        if review['attention'] or movement['sparse'] or movement['repeats']:
            flags[f.stem]=dict(exposure=review['attention'],no_track=movement['sparse'],
                               repeated=movement['repeats'])
        book.append(dict(index=ii,engine=m['source'].get('engine','campus'),
                    review=review,motion=movement,review_sha256=digest(dest/'review.json'),
                    motion_sha256=digest(target)))
        print(f.name,'positions',movement['points'],'examine',str(flags.get(f.stem,{}))[:140],flush=True)
    repeats=sum(len(item['motion']['repeats']) for item in book)
    log=dict(trajectory=cut['hash'],camera_frames=n,fps=FPS,picture=size,track_size=[cadence6.W,cadence6.H],
             shots=count,triplets=n-2*count,sparse=sparse,points=points,
             strip_views=watched,repeat_frames=repeats,attention=flags,details=book)
    with o.out.open('x',encoding='utf8') as h:
        json.dump(log,h,ensure_ascii=False,indent=2,allow_nan=False)
    if rd(o.out)!=log:raise ValueError('Readback')
    print('Camera positions',n,'triplets',n-2*count,'tracked features',points,'sparse',sparse,
          'strip panels',watched,'flags',list(flags),'repeats',repeats,digest(o.out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('take',type=Path)
    p.add_argument('output',type=Path,help='Fresh local directory of selected dailies')
    p.add_argument('out',type=Path,help='New portable JSON index')
    p.add_argument('folders',type=Path,nargs='+',help='One negative per shot')
    p.add_argument('--count',type=int)
    p.add_argument('--road',action='store_true')
    p.add_argument('--contacts',type=Path,nargs='+',default=[])
    p.add_argument('--motion',type=Path,nargs='+',default=[])
    run(p.parse_args())

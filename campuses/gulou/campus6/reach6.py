"""Audit connected walking surfaces with the same step limit as the viewer.

Only ground-level connectivity between samples is tested. Inner courtyards,
stairs and further floors may form other components. This result is for
model review and cannot be used as pedestrian or accessibility guidance.
"""
from pathlib import Path
import argparse,json,zlib,sys,math,subprocess
import numpy as np
from scipy.ndimage import label
sys.path.insert(0,str(Path(__file__).resolve().parent))
from view6 import catalogue
from travelling6 import digest


def decode(path):
    b=zlib.decompress(path.read_bytes())
    x,y,w,h,rate,units=map(int,np.frombuffer(b,'<i4',6))
    heights=np.cumsum(np.frombuffer(b,'<i2',offset=24).reshape(h,w),axis=1,dtype='i2')
    return x,y,rate,units,heights


def components(floor,step):
    # Insert a cell between each pair of samples and independently test
    # every edge. The four-neighbour flood cannot cut through corners.
    h,w=floor.shape
    available=floor!=-32768
    edges=np.zeros((h*2-1,w*2-1),dtype=bool)
    edges[::2,::2]=available
    for k in (0,1):
        a=np.swapaxes(floor,k,0)
        free=np.swapaxes(available,k,0)
        np.swapaxes(edges,k,0)[1::2,::2]=(free[1:]&free[:-1]&
            (np.abs(a[1:]-a[:-1])<=step))
    groups,n=label(edges)
    components=groups[::2,::2].copy()
    del groups
    count=np.bincount(components.ravel())
    main=np.argmax(count[1:])+1
    print('Components',n,'largest',int(count[main]),'free',int(available.sum()),flush=True)
    return components,int(main),count


def route_views(assets,grid,ground,mask,check,stage,folder):
    """Choose an approach actually connected to the largest ground surface.

    Test separate directions and distances using the film renderer's scene
    probes. For each candidate inspect the eye, body and full framing. Keep
    the same aperture and clipping criteria for ordinary and heritage roots.
    """
    from scipy.ndimage import minimum_filter,maximum_filter
    x,y,k,units=grid
    h,w=ground.shape
    sites=minimum_filter(mask,size=3,mode='constant')
    sites&=maximum_filter(ground,size=3)-minimum_filter(ground,size=3)<=int(.254*units)
    rows=[];parts=[]
    folder.mkdir(exist_ok=False)
    for idx,b in enumerate(assets['buildings']):
        ex,ey=b['entry'];dx,dy=b['outward']
        length=np.hypot(dx,dy)
        if abs(length-1)>.002:raise ValueError('Entrance normal')
        ix=round((ex-x)*k);iy=round((ey-y)*k)
        x0,x1=max(0,ix-35*k),min(w,ix+35*k)
        y0,y1=max(0,iy-35*k),min(h,iy+35*k)
        j,i=np.nonzero(sites[y0:y1,x0:x1])
        i+=x0;j+=y0
        px=x+i/k;py=y+j/k;pz=ground[j,i]/units
        along=dx*(px-ex)+dy*(py-ey)
        side=dx*(py-ey)-dy*(px-ex)
        z0=b['place'][2]
        radius=np.hypot(along,side)
        angle=np.arctan2(side,along)*180/np.pi
        # Broad foreground for taller blocks. Keep the target close to
        # the entry axis, even when the actual landing is off to one side.
        ideal=np.clip(2.15*(b['levels'] or 5),6,18)
        if b['code']=='north':ideal=14
        rel=np.abs(pz-z0)
        weight=np.abs(radius-ideal)*.58+abs(angle)*.073+rel*1.29
        classes=np.searchsorted([4.8,8.9,14.2,20,26],radius)*50+np.rint(angle/14.)
        eligible=(radius<34)&(radius>1.8)&(along>-.1)&(rel<4.)
        use=np.flatnonzero(eligible)
        if not len(use):
            use=np.flatnonzero((radius>1.8)&(radius<34)&(rel<4.))
        if not len(use):raise ValueError(('No public approach',b['name']))
        order=use[np.argsort(weight[use],kind='stable')]
        _,sel=np.unique(classes[order],return_index=True)
        start=len(rows)
        for t in order[np.sort(sel)[:31]]:
            dist=math.hypot(px[t]-ex+.86*dx,py[t]-ey+.86*dy)
            a=math.degrees(math.atan2(px[t]-ex+.86*dx,ey-py[t]-.86*dy))
            high=z0+max(2.44,min(5.35,dist*.226+1.43))
            pitch=math.degrees(math.atan2(high-pz[t]-1.61,dist))
            rows.append((px[t],py[t],pz[t]+1.61,a,pitch,21.,dist,4.,0,0,1,0,1,1,1,len(rows)))
        parts.append((start,len(rows),weight[order[np.sort(sel)[:31]]]))
    probe=folder/'landings.txt'
    path=folder/'rays.csv'
    with probe.open('x') as fd:np.savetxt(fd,rows,fmt=['%.8f']*15+['%d'])
    cmd=[check.resolve(),stage/'survey.geo',probe,path]
    print('Testing',len(rows),'ground views',flush=True)
    subprocess.run(cmd,check=True)
    results=np.genfromtxt(path,delimiter=',',names=True,dtype=None,encoding='ascii')
    if not np.array_equal(results['frame'],np.arange(len(rows))):raise ValueError('Beam order')
    instances=json.loads((stage/'survey.parts.json').read_text())['instances']
    out=[]
    for b,(start,stop,weight) in zip(assets['buildings'],parts):
        rays=results[start:stop]
        direct=np.array([i>=0 and instances[i][0]==b['asset'] for i in rays['centre_id']])
        good=(rays['clear']>.235)&(rays['body_id']<0)&(rays['near_pixels']==0)&(rays['front']>.35)
        score=weight+np.maximum(0,1.22-rays['clear'])*1.7+rays['mask_pixels']*.069
        score+=np.where(direct,0,47.)+np.where(good,0,1000.)
        j=int(score.argmin())
        use=start+j
        item=dict(asset=b['asset'],name=b['name'],row=use,view=list(rows[use][:6]),
                  direct=bool(direct[j]),clear=bool(good[j]),mask=int(rays['mask_pixels'][j]),
                  gap=float(rays['clear'][j]),centre=int(rays['centre_id'][j]))
        out.append(item)
        if not direct[j] or not good[j]:print('Check view',item,flush=True)
    return dict(candidates=len(rows),sheet=digest(probe),survey=digest(stage/'survey.geo'),
                rays=digest(path),confirmed=sum(t['direct'] for t in out),
                clear=sum(t['clear'] for t in out),selection=out)


def assess(nav,src,out,check=None,stage=None):
    header=json.loads(nav.with_suffix('.json').read_text())
    assets=catalogue(src)
    if digest(nav)!=header['sha256'] or assets['camera']!=header['camera']:
        raise ValueError('Bake version')
    x,y,k,units,floor=decode(nav)
    h,w=floor.shape
    edges,main,count=components(floor,math.floor(.254*units))
    def get(p,q):
        i,j=math.floor((p-x)*k+.5),math.floor((q-y)*k+.5)
        if not (0<=i<w and 0<=j<h) or floor[j,i]==-32768:return None
        return (i,j,float(floor[j,i])/units,int(edges[j,i]))
    def nearest(px,py,radius):
        for i in range(math.floor(radius*k)+1):
            n=max(1,math.ceil(i*math.tau))
            for j in range(n):
                a=math.tau*j/n
                p=px+i*math.cos(a)/k
                q=py+i*math.sin(a)/k
                test=get(p,q)
                if not test:continue
                z=test[2]
                probes=[get(p+du,q+dv) for du,dv in ((.16,.16),(-.16,.16),(-.16,-.16),(.16,-.16))]
                if all(t and abs(t[2]-z)<.255 for t in probes):return test
    from_site=[]
    for b in assets['buildings']:
        history=dict(north=31.85,hall=21,museum=17,east=24,west=23,jia=15,wu=14,bing=14,xin=14,se=15,sw=14)
        height=history.get(b['code'],(b['levels'] or 4)*3.41+1.8)
        ux,uy=b['entry'];dx,dy=b['outward']
        options=[]
        for distance in (min(17,max(5,.54*height)),6,4,12,2,1):
            trial=nearest(ux+dx*distance,uy+dy*distance,min(distance*.72,4.9))
            if trial:
                i,j,z,index=trial
                options.append(dict(pos=[x+i/k,y+j/k,z],component=index,cells=int(count[index])))
        if not options:
            print('No entry',b['name'])
        elif options[0]['component']!=main:
            print('Isolated',b['name'],options[0]['cells'],[q['component'] for q in options])
        from_site.append(dict(asset=b['asset'],name=b['name'],options=options))
    choice=sum(bool(b['options']) and b['options'][0]['component']==main for b in from_site)
    valid=sum(any(t['component']==main for t in b['options']) for b in from_site)
    summary=dict(nav=header['sha256'],camera=header['camera'],geometry=digest(src),components=len(count)-1,
                 max_step_m=math.floor(.254*units)/units,main=main,connected_cells=int(count[main]),
                 free=int(count[1:].sum()),connected_area_m2=round(int(count[main])/k**2,1),
                 total=len(from_site),preferred=choice,entrances=valid)
    print(summary,flush=True)
    if check:
        result=route_views(assets,(x,y,k,units),floor,edges==main,check,stage,out.with_suffix('.views'))
        print('Clear',result['clear'],'centre on target',result['confirmed'],flush=True)
        summary.update(result)
    with out.open('x',encoding='utf8') as f:
        json.dump(dict(**summary,fronts=from_site),f,ensure_ascii=False,indent=1)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('nav','mesh','out'):p.add_argument(name,type=Path)
    p.add_argument('--check',type=Path)
    p.add_argument('--stage',type=Path)
    a=p.parse_args()
    if bool(a.check)!=bool(a.stage):p.error('Pass --check and --stage together.')
    assess(a.nav,a.mesh,a.out,a.check,a.stage)

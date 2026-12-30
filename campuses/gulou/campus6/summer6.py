"""Independent W47 summer reconstruction. All edits are additive or reversible.

The source geometry, film, navigation surfaces and the autumn field study
remain read-only. This file exports only a small accessory layer, relative
transforms and an alternate planting table, in east/north/up metres.
"""
import argparse,sys,math,json,struct,csv
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from summerforms6 import Mesh,student,unit
from lawnfit6 import Ground,BASIS,Camera
from geometry6 import Stage
from summerneedles6 import pines,hedge
from summergarden6 import trim,soil,larch
from travelling6 import digest


def linear(hexcode):
    v=np.frombuffer(bytes.fromhex(hexcode),dtype='u1').astype(float)/255.
    return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)


class Wardrobe:
    def __init__(self):
        self.palette=[]
        self.slot={}
        self.meshes=[]
        self.draw=[]
        self.mods=[]
        self.feet=[]

    def material(self,tag):
        if tag not in self.slot:
            ref,*typeid=tag.split('/')
            rgb=linear(ref).tolist()
            mode=int(typeid[0]) if typeid else 0
            self.slot[tag]=len(self.palette)
            self.palette.append(dict(label='summer_'+ref+'_'+str(mode),rgb=rgb,mode=mode))
        return self.slot[tag]

    def mesh(self,name,v,t,m,instanced=False):
        if not (len(t)==len(m) and len(v) and len(t)):raise ValueError(name)
        idx=len(self.meshes)
        self.meshes.append((name,v.astype('<f4'),t.astype('<u4'),m.astype('<u4')))
        if not instanced:self.place(name,idx,np.eye(3),np.zeros(3))
        return idx

    def place(self,name,idx,orientation,translation):
        tr=BASIS.T@np.column_stack([orientation,translation])
        self.draw.append((name,idx,tr))

    def save(self,out,origin,manifest='summer.json'):
        out.mkdir(exist_ok=False,parents=True)
        header=dict(meshes=[],instances=[],materials=self.palette)
        geo=out/'survey.geo'
        with geo.open('xb') as f:
            f.write(struct.pack('<II',len(self.meshes),len(self.draw)))
            for name,v,t,m in self.meshes:
                f.write(struct.pack('<III',len(v),len(t),0))
                v.tofile(f);t.tofile(f);m.tofile(f)
                header['meshes'].append(dict(name=name,vertices=len(v),faces=len(t),wind=0))
            for name,k,tr in self.draw:
                nt=np.linalg.inv(tr[:,:3]).T
                f.write(struct.pack('<I',k))
                tr.astype('<f4').tofile(f)
                nt.astype('<f4').tofile(f)
                header['instances'].append([name,self.meshes[k][0],k])
            f.write(struct.pack('<I',len(self.palette)))
            for mat in self.palette:f.write(struct.pack('<fffI',*mat['rgb'],mat['mode']))
        side=geo.with_suffix('.parts.json')
        with side.open('x',encoding='utf8') as f:json.dump(header,f,ensure_ascii=False)
        ref=Stage(out)
        if not np.isfinite(ref.instances).all():raise ValueError('Undefined placement')
        with (out/'trees.txt').open('x') as f:
            for move in self.mods:
                vals=list(np.array(move['matrix'])[:,3])
                if 'growth' in move:vals.append(move['growth'])
                f.write(str(move['id'])+' '+' '.join('%.9f'%v for v in vals)+'\n')
        if hasattr(self,'underlay'):
            with (out/'bed.bin').open('xb') as f:f.write(self.underlay)
            origin['bed_sha256']=digest(out/'bed.bin')
        ntri=sum(len(k[2]) for k in self.meshes)
        info=dict(**origin,layer=digest(geo),index=digest(side),planting=digest(out/'trees.txt'),
                  trees=self.mods,contacts=self.feet,objects=len(ref.objects),forms=len(ref.parts),
                  triangles=ntri,drawn=sum(len(ref.geo[k][1]) for k in ref.ids))
        with (out/manifest).open('x',encoding='utf8') as f:json.dump(info,f,ensure_ascii=False,allow_nan=False,indent=2)
        print('Pieces',len(self.draw),'forms',len(self.meshes),'triangles',ntri,'visible input',info['drawn'],
              'relocations',len(self.mods),'bytes',geo.stat().st_size,'SHA256',info['layer'])


def centre(y):
    return -.263+.005*(y+63.)


KNOTS=(-74.8,-72.,-70.,-68.,-66.,-63.,-61.,-59.,-58.,-55.,-54.,-51.,-49.,-46.,-41.)


def height(y):
    # Observed 4.05 m paving hypothesis where y<-59 m. Blend into existing
    # grade near the cross path. No changes to the actual route or campus DTM.
    return np.interp(y,KNOTS,
                     (-3.39,-2.672,-2.483,-2.445,-2.407,-2.382,-2.364,-2.335,-2.302,-2.252,
                      -2.209,-2.135,-2.035,-1.935,-1.966))


def surf(x,y):
    # A subtle camber and slightly raised grass.
    dx=np.abs(x-centre(y))
    return height(y)+np.where(dx>2.081,.072,.009-.0028*dx)


def clearance(ground,verify=True):
    # Exact extrema of the paving above each of the existing ground
    # triangles, including kerb faces. First shear x to align to the walk.
    # On a strip between grade knots the camber is a concave roof with its
    # highest line in the middle. Its minimum above each linear facet lies
    # on a vertex of the clipped facet. The 2 mm margin covers float export.
    def clip(p,i,limit,sign):
        if not len(p):return []
        out=[]
        for a,b in zip(p,p[1:]+p[:1]):
            u=sign*(a[i]-limit)
            v=sign*(b[i]-limit)
            if u>=0.:out.append(a)
            if (u<0.)!=(v<0.):out.append(a+(b-a)*(u/(u-v)))
        return out
    vertices=[]
    candidate=np.flatnonzero((ground.hi[:,0]>=-2.39)&(ground.lo[:,0]<=1.96)&
                             (ground.lo[:,1]<=-41.)&(ground.hi[:,1]>=-72.))
    for tri in ground.faces[candidate]:
        p=tri.copy()
        p[:,0]-=centre(p[:,1])
        poly=clip(clip(list(p),0,-2.025,1),0,2.025,-1)
        if not poly:continue
        for a,b in zip(KNOTS[1:],KNOTS[2:]):
            if tri[:,1].min()>b or tri[:,1].max()<a:continue
            vertices.extend(clip(clip(poly,1,a,1),1,b,-1))
    dx,y,z=np.asarray(vertices).T
    gap=height(y)+.009-.0028*np.abs(dx)-z
    i=int(np.argmin(gap))
    result=dict(bounds=[-72.,-41.],width=4.05,candidates=len(candidate),checks=len(gap),
                least=float(gap[i]),local=[float(dx[i]+centre(y[i])),float(y[i]),float(z[i])])
    if verify and gap[i]<.002:raise ValueError(('Base grade reaches summer paving',result))
    return result


def panel(g,rows,tag):
    r=np.asarray(rows)
    ny,nx,_=r.shape
    p=(nx*np.arange(ny-1)[:,None]+np.arange(nx-1))
    t=np.stack([p,p+1,p+nx+1,p,p+nx+1,p+nx],axis=2).reshape(-1,3)
    g.add(r,t,tag)


def lot(data):
    g=Mesh(data,'summer_lawn_grade')
    y=np.unique(np.r_[np.arange(-74.8,-41.,.20),list(KNOTS)].round(4))
    # Cover the inferred foreground by a separately removable real mesh.
    def strip(x0,x1,tag,raised=False,count=6):
        u=np.linspace(x0,x1,count)
        dx,py=np.meshgrid(u,y)
        px=centre(py)+dx
        z=height(py)+(.072 if raised else .009-.0028*np.abs(dx))
        if raised:
            z+=np.maximum(0,np.abs(dx)-2.15)*(.00072+.0013*np.sin(px*2+py))
            z+=np.maximum(0,np.abs(dx)-12.)*(-.152)
        panel(g,np.stack([px,py,z],axis=2),tag)
    strip(-2.025,2.025,'afa897/35',False,9)
    strip(-16.,-2.025,'47672f/5',True,33)
    strip(2.025,16.,'47672f/5',True,33)
    for side in (-1,1):
        # Individual blocks with 5 mm joint and chamfered top edge.
        for start in np.arange(-73.,-42.,.83):
            end=min(start+.825,-41.)
            cross=np.array([[2.004,.003],[2.004,.075],[2.008,.087],[2.019,.094],
                            [2.146,.094],[2.155,.081],[2.155,.041],[2.151,.002]])
            pts=[]
            for t in [start,end]:
                pts.append(np.column_stack([centre(t)+cross[:,0]*side,
                          np.full(len(cross),t),height(t)+cross[:,1]]))
            g.loop(np.asarray(pts),'958c75/36')
    g.finish()


def turf(data,seed,full):
    # One folded, curved blade has five unique positions. Tilt instance
    # matrices with the path grade. Keep a clear strip along the kerb.
    rng=np.random.default_rng(seed)
    colors=[data.material(x+'/18') for x in ('3b561b','334b17','25431b','5b7524','596b27','789138','536127','7b7f3e')]
    types=[]
    for v in range(4):
        n=5100 if full else 2300
        x=rng.uniform(0,1,n);y=rng.uniform(0,1,n)
        z=rng.uniform(-.008,-.003,n)
        h=rng.uniform(.031,.083,n)
        w=rng.uniform(.0022,.0048,n)
        s=rng.uniform(0,2*np.pi,n)
        u=np.stack([w*np.cos(s),w*np.sin(s),w*0],1)
        d=np.stack([np.sin(s),-np.cos(s),np.ones(n)],1)
        d[:,:2]*=rng.uniform(.24,.94,n)[:,None]
        d*=h[:,None]
        p=np.stack([x,y,z],1)
        b=p+d*np.array([.20,.20,.574])
        vertices=np.stack([p-u,p+u,b+u*.63,p+d,b-u*.63],1)
        faces=(np.arange(n)[:,None,None]*5+np.array([[0,1,2],[0,2,4],[4,2,3]])[None,:,:])
        m=rng.choice(colors,n,p=[.16,.24,.09,.138,.117,.141,.071,.043])
        types.append(data.mesh('early_grass_%d'%v,vertices.reshape(-1,3),faces.reshape(-1,3),np.repeat(m,3),True))
    for sign in (-1,1):
        for j,y in enumerate(np.arange(-71.,-42.)):
            n=min(14,max(2,round((y+75)*.69-1)))
            for i in range(n):
                x=i+2.144 if sign>0 else -(i+3.144)
                z=height(y)+.072
                dz=height(y+1)-height(y)
                rot=np.array([[1.,.005,0],[0.,1.,0],[0.,dz,1.]])
                if i>11:rot[2,0]-=sign*.149
                p=np.array([x+centre(y),y,z-max(0.,abs(x)-12)*.149])
                key='tuft_%s%02d_%02d'%('e' if sign>0 else 'w',j,i)
                tile=trim(data,key,int(rng.choice(types)),rot,p)
                if tile is not None:data.place(key,tile,rot,p)


def relocate(data,s,grade,gap=False):
    # Branches that frame the archival view stand outside the foreground
    # path. Move only inferred 06 additions inside this study. Positions
    # address object names because the numeric order is export dependent.
    loc={
        'gulou_court_tree_24_06':(-9.02,-68.8),
        'gulou_court_tree_25_06':(8.68,-67.2),
        'gulou_veg_tree_0074':(11.83,-67.84),
        'gulou_court_tree_23_06':(-11.55,-68.55),
        'gulou_court_tree_27_06':(20.33,-70.28),
        'gulou_court_tree_12_06':(-2.87,-26.17),
        'gulou_court_tree_13_06':(1.80,-23.58),
        'gulou_court_tree_14_06':(7.06,-27.32)
    }
    # The last spire and two cypress-like crowns fall on the far lawn.
    # Keep their crowns above the original CAD and the surveyed curb.
    if gap:
        # With the late key, two western trees block the whole path.
        # Leave a break in this inferred line of trees. Keep neighbouring
        # stems clear of one another and of the two edges of the new grade.
        for i,(x,y) in enumerate([(-26.03,-70.42),(-22.24,-73.07),
                                   (-17.46,-72.17),(-12.12,-70.71)],20):
            loc[f'gulou_court_tree_{i:02d}_06']=(x,y)
            for a in np.arange(36)*(math.pi/18):
                _,slot=grade.point(x+.57*math.cos(a),y+.57*math.sin(a),True)
                if s.palette[slot]['label']!='gulou_mat_site_lawn_01':
                    raise ValueError('West root collar')
    for name,(x,y) in loc.items():
        i,=[j for j,(ob,_,k) in enumerate(s.objects) if ob==name]
        prev=s.instances[i].copy()
        if not s.parts[s.ids[i]]['wind']:raise ValueError(('Unexpected tree',name))
        tr=prev.copy()
        z=surf(x,y) if y<-41 and (not gap or abs(x-centre(y))<16.) else grade.point(x,y)
        tr[:,3]=BASIS.T@np.array([x,y,z-.075])
        data.mods.append(dict(id=int(i),name=name,mesh=s.parts[s.ids[i]]['name'],
                         before=prev.tolist(),matrix=tr.tolist()))


def visitors(data,ground,tailored=False,gesture=False):
    # The first four adults stand approximately at the scale references
    # in W47. Clothing, profiles, gestures and positions are invented.
    _,v,t,_=data.meshes[0]
    triangles=v[t].astype(float)
    lo,hi=triangles.min(1),triangles.max(1)
    def floor(x,y):
        f=ground.point(x,y)
        m=(lo[:,0]<=x)&(lo[:,1]<=y)&(hi[:,0]>=x)&(hi[:,1]>=y)
        for tri in triangles[m]:
            b=np.column_stack([tri[:,:2],np.ones(3)])
            if abs(np.linalg.det(b))<1.e-9:continue
            w=np.linalg.solve(b.T,[x,y,1.])
            if w.min()>=-.000001:f=max(f,float(w@tri[:,2]))
        return f
    def add(n,x,y,h,heading,step,scheme,**options):
        z=surf(x,y) if -71<y<-41.1 else ground.point(x,y)
        style=dict(palette=scheme.split(),tailored=tailored,gesture=gesture,**options)
        student(data,n,x,y,z-.001,h,heading,step,style,floor)
    add(1,-.922,-54.53,1.716,-10.,-.205,'617387 657582 e9e3cf 29211e 2d3544 b27754',
        sidebag=True,carry=True,loose=True)
    add(2,-.089,-54.31,1.758,6.,.157,'343849 263450 e2dccb 221d1a 292a30 b8805f',
        long=True,turn=-.117)
    add(3,1.41,-58.12,1.669,63.,-.077,'e2d9c8 8f8291 e3e1c8 30211b 4c2f29 d6a284',
        short=True,tie=True,carry=True)
    add(4,1.706,-60.86,1.786,10.,-.248,'202936 3d4644 93543b 1d1c1b 253549 a66b46',
        pack=True,stripe=True,lean=.046)
    add(5,6.18,-43.59,1.749,11.,.124,'e6e4d9 e5dbaf 514235 32221c 765b40 c48967',
        short=True,sidebag=True)
    add(6,7.77,-43.71,1.63,37.,-.181,'7895ac b8ab93 cccab9 422e25 46567c dbb095',
        carry=True,bob=True)
    add(7,-.29,-36.71,1.68,-13.,.171,'c1c8d3 787067 8d6859 2c211c 2f3439 d7a687',
        pack=True)
    add(8,.445,-35.94,1.77,-12.,-.214,'2c3241 a1b1b2 65584e 1f1d20 484041 c69068',
        short=True)


def make(o):
    asset=Stage(o.stage)
    grade=Ground(asset)
    fits=json.loads(o.fits.read_text(encoding='utf8'))
    selected,=[q for q in fits['solutions'] if q['id']=='eye']
    if fits['scene']!=digest(o.stage/'survey.geo'):raise ValueError('Not the calibrated scene')
    reg=json.loads(o.levels.read_text(encoding='utf8'))
    if reg['resection']!=digest(o.fits):raise ValueError('Unregistered grade')
    layer=Wardrobe()
    check=clearance(grade)
    relocate(layer,asset,grade,o.sun_gap)
    lot(layer)
    if o.gesture and not o.tailor:raise ValueError('Use --gesture together with --tailor')
    visitors(layer,grade,o.tailor,o.gesture)
    turf(layer,8702,o.full)
    soil(layer,height,centre)
    pines(layer,height,o.full)
    larch(layer,height)
    hedge(layer,grade)
    info=dict(source=fits['scene'],height=selected['height'],fit=digest(o.fits),
              survey=digest(o.levels),pose=selected['pose'],full=o.full,
              small_units='metre',camera='W47_eye',reference=fits['reference'],pavement=check,
              scope='Independent summer planting, path and fictional people. Do not replace the campus DTM.')
    if o.shade_tree:
        from summerwest6 import shade_tree
        info['west_tree']=shade_tree(layer,grade)
    if o.tailor:
        info['tailored']={title:dict(vertices=len(v),triangles=len(t))
                          for title,v,t,m in layer.meshes if title.startswith('summer_walk_')}
        if len(info['tailored'])!=8:raise ValueError('Summer cast')
    if o.gesture:info['gestures']=layer.gestures
    if o.spire:
        from spire6 import align
        info['screening']=align(layer,asset,grade,Camera(selected['pose']))
    if o.trails:
        from spire6 import trails
        info['runners']=trails(layer,asset)
    if o.sun_gap:info['west_opening']=[20,21,22,23]
    if o.bed:
        import bed6
        layer.underlay,info['underlay']=bed6.build(asset,centre,clearance)
    layer.save(o.out,info)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('stage','fits','levels','out'):p.add_argument(name,type=Path)
    p.add_argument('--full',action='store_true')
    p.add_argument('--tailor',action='store_true',help='subdivide clothing, add hands and individual trim')
    p.add_argument('--gesture',action='store_true',help='aim the walking poses, eyes and phones')
    p.add_argument('--shade-tree',action='store_true',help='test broken shade from the west')
    p.add_argument('--spire',action='store_true',help='fit the line of garden crowns to W47')
    p.add_argument('--trails',action='store_true',help='summer ivy attached to the tower stems')
    p.add_argument('--sun-gap',action='store_true',help='leave a light gap in the hypothesized western row')
    p.add_argument('--bed',action='store_true',help='lower the old curb, grass and verges under the summer walk')
    make(p.parse_args())

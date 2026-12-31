"""Leaf litter and low shoots, evaluated against the two triangulated grades."""
from math import tau

import numpy as np
import shapely as sh

import dining as d
import glade as g
from materials import MAT


def verge(bed,faces,u,v,hue):
    """Refine only the colour transition near the north hairpin.

    Keep every original terrain node in place and in order. Bisect a
    long edge on both its triangles, sharing the same new midpoint. All
    children remain in their parent planes, including at the DEM seams.
    """
    midpoints={}
    select=(u>54.)&(u<85.)&(v>136.)&(v<186.)
    indices=np.flatnonzero(select[faces].any(1))
    coords={int(i):(u[i],v[i]) for i in np.unique(faces[indices])}
    def divide(a,b,c):
        choices=[]
        for i,j,k in ((a,b,c),(b,c,a),(c,a,b)):
            x,y=coords[i]
            f,g=coords[j]
            m,n=.5*(x+f),.5*(y+g)
            if not (58.2<m<80. and 143.<n<176.51):continue
            if (x-f)**2+(y-g)**2<.418:continue
            choices.append(((x-f)**2+(y-g)**2,i,j,k,m,n))
        if choices:
            _,i,j,k,m,n=max(choices)
            edge=min(i,j),max(i,j)
            if edge not in midpoints:
                midpoints[edge]=len(bed.vertices)
                bed.vertices.append(tuple(.5*(r+s) for r,s in zip(bed.vertices[i],bed.vertices[j])))
                coords[midpoints[edge]]=m,n
            h=midpoints[edge]
            yield from divide(i,h,k)
            yield from divide(h,j,k)
            return
        yield a,b,c
    # Bisect the longest eligible edge first. Splitting successive
    # adjacent sides without this rule can produce sliver triangles.
    layers=[]
    for idx in indices:
        tri=tuple(map(int,faces[idx]))
        pieces=list(divide(*tri))
        if len(pieces)==1:continue
        bed.faces[idx]=pieces[0]
        layers.append((idx,pieces[0]))
        for piece in pieces[1:]:
            layers.append((len(bed.faces),piece))
            bed.faces.append(piece)
            bed.materials.append(int(hue[idx]))
    if not layers:return
    ids=np.array([row[0] for row in layers])
    x,y=np.mean([[coords[k] for k in f] for i,f in layers],axis=1).T
    fluct=.438*np.sin(2.12*x+.933*y)+.358*np.cos(.735*x-2.433*y)+.21*np.sin(3.*x+3.1*y)
    grade=np.minimum.reduce([x-58.88,78.4-x,y-146.55,174.2-y])
    mask=grade+fluct>0.
    for k,t in zip(ids[mask],fluct[mask]):
        bed.materials[k]=MAT["hill_mulch"+str(0 if t<-.699 else 2 if t>.742 else 1)]


def tone(c,s):
    # Soil and the continuous campus terrain meet on both edges. Use
    # related hues on either side of this seam, especially on the foot
    # of the north stairs where the camera sees very little green turf.
    p=c.parts["hillPaths_soil"][0]
    rng=np.random.default_rng(6663)
    fit=np.asarray(p.vertices)[np.asarray(p.faces)[:,0]]
    x,y=d.local(*fit[:,:2].T)
    q=np.array(s.c.hill_guide["banks"]["South"])
    delta=np.abs(y-np.interp(x,q[:,0],q[:,1]))
    colors=np.array(p.materials)
    grass=(y<0.)&((x<85.)|(delta>2.59))|(y>7.)&(y<130.)&(x<84.)
    colors[grass]=rng.choice([MAT["hill_moss"+str(i)]for i in range(3)],grass.sum(),
                             p=(.18,.59,.23))
    colors[y>140.]=rng.choice([MAT["hill_mulch"+str(i)]for i in range(3)],(y>140.).sum(),
                               p=(.21,.61,.18))
    p.materials[:]=colors.tolist()
    bed=c.parts["land_terrain"][0]
    F=np.asarray(bed.faces)
    V=np.asarray(bed.vertices)
    u,v=d.local(*V[:,:2].T)
    mask=(u>62.)&(u<123.)&(v>-89.)&(v<184.)
    ix=np.flatnonzero(mask[F].any(1))
    i,j=u[F[ix]].mean(1),v[F[ix]].mean(1)
    hue=np.asarray(bed.materials)
    local=(i>=68.)&(i<96.1)&(j>153.37)&(j<174.884)
    hue[ix[local]]=rng.choice([MAT["hill_mulch"+str(k)]for k in range(3)],local.sum(),
                              p=(.1,.84,.06))
    south=(i>68.)&(i<117.)&(j>-75.)&(j< -47.36)
    bend=(i>69.)&(i<111.6)&(j>32.)&(j<61.)
    hue[ix[south|bend]]=MAT["hill_moss1"]
    bed.materials[:]=hue.tolist()
    verge(bed,F,u,v,hue)


def spread(c,s):
    # Local densities, interpreted from foreground scale. Keep leaves
    # sparse on the approach and denser at the edge of each thicket.
    r=np.random.default_rng(6654)
    pieces=[]
    for k,x0,x1,radius,count in (("North",68.53,89.3,8.71,12900),
                                   ("South",66.32,98.4,8.52,8975),
                                   ("Bend",67.88,91.8,6.46,8295)):
        axis=np.array(c.hill_guide["banks"][k])
        u=r.uniform(x0,x1,count)
        offset=r.uniform(-radius,radius,count)
        v=np.interp(u,axis[:,0],axis[:,1])+offset
        a=r.uniform(0,tau,count)+.52*np.sin(u*1.15)+.403*np.sin(v*2.31)
        patches=.56+.247*np.sin(2.616*v-1.809*u)+.15*np.cos(u*.831+v*3.321)
        keep=(patches+r.random(count)>.646)&(np.abs(offset)>1.)
        grass=(r.random(count)<(.051 if k=="North" else .289))
        pieces.append(np.stack([u,v,a,grass],axis=1)[keep])
    # Scattered dry leaves below the whitewashed trunks at house 21.
    count=2543
    pieces.append(np.stack([r.uniform(60.625,74.8,count),r.uniform(148.,165.17,count),
                            r.uniform(0.,tau,count),r.random(count)<.032],axis=1))
    items=np.vstack(pieces)
    u,v,a,grass=items.T
    reserve=g.paving().buffer(.04)
    sh.prepare(reserve)
    u,v,a,grass=items[~sh.contains_xy(reserve,u,v)].T
    # One long folded blade per fallen leaf. Several narrower blades
    # with different lengths and a shared root per patch of grass.
    p=c.part(g.YARD,"fallen",1)
    grade=g.Grade(s)
    with p.at(d.X,d.Y,d.Z,d.ANGLE):
        for live,width in ((False,.184),(True,.093)):
            i=grass.astype(bool)==live
            root=np.array([u[i],v[i]]).T
            n=len(root)
            for spray in range(3 if live else 1):
                th=a[i]+spray*2.431
                side=np.array([-np.sin(th),np.cos(th)]).T
                length=r.uniform(.058,.157,(n,1))*(.552 if live else 1.)
                vec=np.array([np.cos(th),np.sin(th)]).T*length
                half=side*width*length
                ring=np.stack([root,root+.41*vec-half*.517,root+vec,
                               root+.46*vec+half*.476],axis=1)
                diag=(root+.44*vec)[:,None,:]
                off=np.concatenate([ring,diag],axis=1).reshape(-1,2)
                z=grade.points(*off.T).reshape(n,5)
                if live:
                    z=z[:,:1]+r.uniform(.038,.13,(n,1))*np.array([-.157,.464,1.,.475,.53])
                else:
                    z+=r.uniform(.65,1.33,(n,1))*np.array([.003,.009,.012,.008,.014])
                data=np.c_[off,z.ravel()].reshape(-1,5,3)
                palette=("leaf0_1","leaf2_3","leaf0_2","leaf1_2","leaf4_2") if live else (
                    "litter0","litter1","litter2","litter3","litter4")
                keys=r.choice(5,n,p=(.161,.199,.253,.213,.174))
                for k,name in enumerate(palette):
                    group=data[keys==k]
                    f=np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4]])
                    f=f+np.arange(len(group)).reshape(-1,1,1)*5
                    p.add(group.reshape(-1,3).tolist(),f.reshape(-1,3).tolist(),name)


def build(c,s):
    tone(c,s)
    spread(c,s)

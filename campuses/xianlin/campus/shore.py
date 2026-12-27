"""Lilies, stepped planting and an irregular soft edge along the east of Lizhao Lake.

Hard edges remain at the library, at the canal and beneath the access bridges.
The shape of the planted shallows, season and plant species are interpretations.
"""
from math import atan2, ceil, cos, sin, pi, tau
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from ground import GULF, RIVER, SOUTH, EAST, WEST, GRID, parser, Site, water_z, read, write, rect
from mesh import Mesh, vector, xy, lines, polygons, pose
from groves import samples, hit, residential_entry
from cartography import width, load, CENTRAL, LAKE_FOOT
from drape import Skin


def path_lantern(dst):
    # Narrow white pole and dark slotted lantern at the landing in the
    # 2026 film. The long timber railing deliberately remains below the lamp.
    m = Mesh()
    m.tube('ivory',(0.,0.,-.317),(0.,0.,.037),.241,.214,16)
    m.tube('post',(0.,0.,.022),(0.,0.,.164),.132,.083,16)
    m.tube('post',(0.,0.,.157),(0.,0.,1.33),.072,.068,16)
    m.tube('post',(0.,0.,1.27),(0.,0.,3.31),.051,.047,14)
    m.box('dark',0.,0.,3.107,.314,.311,.447)
    m.box('bulb',0.,0.,3.126,.316,.318,.047)
    m.tube('alum',(0.,0.,3.554),(0.,0.,3.702),.069,n=10)
    m.sphere('inlay',(0.,0.,3.734),(.084,.084,.084),12,6)
    m.save(dst,'bank_lamp','Fixtures',prototype=True)


def pond_edge(site,rng,props,plants,avoid):
    coords = np.array(site.geo[GULF].exterior.coords)
    # Use geometric extrema, not a winding-dependent ring offset.
    north = coords[np.argmin(np.abs(coords[:,0]-59.63)+np.abs(coords[:,1]-80.44))]
    south = coords[np.argmin(np.abs(coords[:,0]-130.36)+np.abs(coords[:,1]+40.56))]
    g = sh.orient_polygons(site.geo[GULF]).exterior
    s0,s1 = g.project(sh.Point(south)),g.project(sh.Point(north))
    if s1<s0:
        s1 += g.length
    length = s1-s0
    if not 140.<length<233.:
        raise ValueError('Check lake topology')
    count = ceil(length/.373)
    dist = np.linspace(0.,length,count+1)
    def pts(step):
        return sh.get_coordinates(sh.line_interpolate_point(g, (dist+s0+step)%g.length))
    t = pts(.677)-pts(-.677)
    normal = t[:,::-1]*[-1.,1.]/np.linalg.norm(t,axis=1)[:,None]
    origin = pts(0.)
    x,y = origin.T
    h = site.height(x,y)
    water = water_z(site.grid,x,y)
    width = (1.923+.313*np.sin(dist*.617)+.175*np.sin(dist*1.44)+.613*np.cos(dist*.141))
    width = np.minimum(width,np.minimum(dist+.23,length+.23-dist))
    land = []
    colours = []
    count = len(dist)
    # Shoulders and a wetter toe taper away before reaching each hard quay.
    for j,(s,fall,rough) in enumerate([(-.066,.0,.0),(.051,.048,.011),(.32,.165,.043),
                                        (.68,.443,.068),(.84,.708,.049),(1.,.965,.034),(1.18,1.221,.028)]):
        uv = origin+normal*(width*s)[:,None]
        high = h+.043+fall*(water-h)+rng.normal(0.,rough,len(h))
        land.append(np.column_stack([uv,high]))
        if j:
            col = 'grass' if j<=3 else ('dry' if j<6 else 'mud')
            strip = np.arange(count-1)+(j-1)*count
            f = np.vstack([np.stack([strip,strip+1,strip+count],1),
                           np.stack([strip+count,strip+1,strip+count+1],1)])
            colours.append((col,f))
    vertex = np.vstack(land)
    props.batch(np.concatenate([np.full(len(f),props.id(m)) for m,f in colours]),
                vertex,np.concatenate([f for _,f in colours]),True)
    # Scatter on actual bank triangles, not the hidden vertical quay below it.
    for j,(tag,f) in enumerate(colours):
        if j==5:
            continue
        points = vertex[f]
        for row in points:
            centre = (row[0]+row[1]+row[2])/3
            if sh.contains_xy(avoid,*centre[:2]):
                continue
            if rng.random()<.194 and j>2:
                plants.instance('boulder_'+str(rng.integers(7)),*centre,rng.uniform(-pi,pi),rng.uniform(.32,.689))
            if rng.random()<.619:
                name = 'grass_shade' if j<=2 else 'grass_sward'
                plants.instance(name,*centre,rng.uniform(-pi,pi),rng.uniform(.78,1.319))
            if rng.random()<.106 and 2<=j<=4:
                plants.instance('reed_sedge',*centre,rng.random()*tau,rng.uniform(.49,.936))
    return length


def rafts(site,rng,plants,avoid):
    # The date of the university VR reference (note 2) predates the new
    # walk. Leave open water below the bridges and the mid-basin sightline.
    basin = site.geo[GULF].buffer(-1.367,join_style='round').difference(avoid)
    x0,y0,x1,y1 = basin.bounds
    cloud = samples(.995,(x0,y0,x1,y1),rng)
    cloud = cloud[hit(basin,cloud)]
    x,y = cloud.T
    value = .353*np.sin(x*1.536-y*.784)+.35*np.cos(y*.667)+.272*np.cos(x*.984+y*.371)
    zones = [(98.,-37.2,15.,6.1),(118.,-33.2,8.3,6.4),
             (92.,-17.,9.24,5.2),(118.,4.8,10.1,7.3),(126.,-17.,6.13,12.71),
             (92.,24.,7.56,6.182),(73.,73.,12.94,6.19),
             (98.,77.,8.39,5.63),(80.,61.,7.1,11.73)]
    weight = np.max([1-((x-u)/sx)**2-((y-v)/sy)**2 for u,v,sx,sy in zones],axis=0)
    keep = weight+.423*value+rng.normal(0.,.142,len(x))>.06
    x,y = x[keep],y[keep]
    for u,v,h in zip(x,y,water_z(site.grid,x,y)):
        scale = rng.uniform(.75,1.191)
        t = rng.random()
        tag = 'lotus_bloom' if t<.061 else ('lotus_bloom2' if t<.137 else
                                           ('lotus_bud' if t<.191 else 'lotus_green'))
        plants.instance(tag,
                        u,v,h+.006,rng.random()*tau,scale)


def rushes(site,rng,plants,avoid):
    # Limiting the strips to specific reaches leaves the long concrete
    # parapets and deep water visible beside the library and classroom bridges.
    garden = site.geo['w608727860'].buffer(1.918)
    for k in (GULF,RIVER,'w99814416','w608727919','w882820203','w882820204'):
        water = site.geo[k]
        for lake in polygons(water):
            g = sh.orient_polygons(lake).exterior
            d = np.arange(0.,g.length,.34 if k==GULF else .597)
            s = sh.line_interpolate_point(g,d)
            v = sh.get_coordinates(s)
            tang = sh.get_coordinates(sh.line_interpolate_point(g,d+.132))-v
            normal = tang[:,::-1]*[-1.,1.]/np.maximum(.001,np.linalg.norm(tang,axis=1)[:,None])
            u = rng.uniform(.45,1.21,len(s))
            if k==GULF:
                u += rng.uniform(.94,1.39,len(s))
            q = v+normal*u[:,None]
            x,y = q.T
            mask = hit(water,q)&~hit(avoid,q)&~hit(garden,q)
            if k==GULF:
                mask &= (((x>103.) & (y>-33.)) | (y>56.) | ((x>87.) & (y<-37.)))
            elif k==RIVER:
                mask &= x<-71.
            else:
                mask &= y>-.4
            gaps = .375*np.cos(.331*x)+.36*np.sin(.216*y)-.21*np.cos(.437*y-.412*x)
            mask &= (gaps+rng.normal(0.,.116,len(s))>-.1 if k==GULF else gaps>.287)
            for a,b,h in zip(x[mask],y[mask],water_z(site.grid,x[mask],y[mask])):
                t = rng.random()
                if t<.39:
                    name = 'boulder_'+str(rng.integers(7))
                    scale = rng.uniform(.483,1.436)
                    # Submerged rock plinth beneath the exposed boulder.
                    plants.instance(name,a,b,h-.719,rng.uniform(-pi,pi),(scale*.96,scale*.91,2.23))
                    plants.instance(name,a,b,h-rng.uniform(.018,.263),rng.uniform(-pi,pi),scale)
                else:
                    plants.instance('reed_sedge' if t<.808 else 'reed_plume',
                                    a,b,h-.14,rng.uniform(-pi,pi),rng.uniform(.724,1.13))


def shade(site,data,base,src,rng):
    """Groundcover distributed on measured faces, with irregular patch edges."""
    skin = Skin(src,{'grass','woods','lawn'})
    out = Mesh()
    ground = data['understory']
    core = site.geo['w89910837']
    q = samples(2.08,core.bounds,rng)
    keep = hit(core,q)&hit(ground,q)
    shores = data['water'].buffer(13.74)
    focus = sh.union_all([shores,rect(SOUTH,0.,160.,112.,433.),rect(LAKE_FOOT,-5.,-88.,259.,100.),
                          rect(WEST,0.,-2.,91.,61.),rect(EAST,0.,0.,64.,67.),
                          sh.box(-303.,-78.,-107.,82.)])
    borrowed = site.geo['w608727860'].buffer(2.1)
    overhang = [site.geo[k].buffer(width(site,k)*.5+1.161) for k in site.keys('bridge')]
    gate = rect((-641.,573.,17.7),-11.,-70.5,29.,12.)
    excluded = sh.union_all([borrowed,gate,residential_entry(),*overhang,rect(SOUTH,0.,159.,37.,247.),
                       rect(LAKE_FOOT,-4.67,-73.,35.7,18.),rect(CENTRAL,0.,-5.,37.,82.),
                       rect((280.2583,-200.1764,9.88),-2.,-37.,73.,47.)])
    keep &= ~hit(excluded,q)
    hit_focus = hit(focus,q)
    keep &= rng.random(len(q)) < np.where(hit_focus,.439,.082)
    q0 = q[keep]
    pts = []
    with (base/'stems.jsonl').open() as f:
        import json
        for line in f:
            x,y,*_ = json.loads(line)
            pts.append((x,y))
    shade = cKDTree(pts) if pts else None
    q1 = samples(1.003,(-140.,-103.,167.,117.),rng)
    q1 = q1[hit(ground,q1)&~hit(excluded,q1)&hit(focus,q1)]
    q = np.vstack([q0,q1])
    x,y = q.T
    t = rng.random(len(q))
    d = shade.query(q)[0] if shade else np.zeros(len(q))
    near = hit(focus,q)
    mass = .31*np.cos(.144*x)+.193*np.sin(.235*y)+.31*np.sin(.116*x+.151*y)
    shrub = (d>1.2)&(d<6.)&(mass>.31)&(t<.438)
    fine = near & ((t>.49)|(d<3.38))
    z = skin.height(x,y)
    for j in np.flatnonzero(np.isfinite(z)):
        x,y = q[j]
        if shrub[j]:
            a = sin(x*.071+y*.163)
            tag = 'shrub' if a<-.62 else ('shrub_gloss' if a<.19 else
                                           'shrub_gold' if a<.82 else 'shrub_red')
            out.instance(tag,x,y,z[j],rng.uniform(-pi,pi),rng.uniform(.84,1.61))
            if .18<a<.21 and near[j]:
                out.instance('ruby_flower',x+.181,y-.239,z[j],rng.random()*tau,1.14)
        elif fine[j]:
            tag = 'grass_shade' if d[j]<2.8 else 'grass_sward'
            out.instance(tag,x,y,z[j],rng.random()*tau,rng.uniform(.872,1.36))
        else:
            out.instance('tufts_green',x,y,z[j],rng.random()*tau,rng.uniform(.92,1.65))
    # An eye-height shot at the entrance sees the cut edges of the short turf.
    uv = samples(.531,(50.,-445.,90.,-406.),rng)
    take = hit(data['isles'].buffer(-.352),uv)
    uv = uv[take]
    h = skin.height(*uv.T)
    for (x,y),z0 in zip(uv,h):
        if np.isfinite(z0):
            r = rng.uniform(.601,.806)
            out.instance('tufts_green',x,y,z0,rng.random()*tau,(r,r,r*.473))
    frame = (280.2583,-200.1764,9.88)
    uv = samples(.56,(244.,-247.,326.,-211.),rng)
    uv = uv[hit(ground.buffer(-.206).intersection(rect(frame,-2.,-31.,74.,17.)),uv)]
    h = skin.height(*uv.T)
    for (x,y),z0 in zip(uv,h):
        if np.isfinite(z0):
            out.instance('tufts_green',x,y,z0,rng.random()*tau,(.71,.75,rng.uniform(.24,.49)))
    return out


def build(site,base,src,dst):
    rng = np.random.default_rng(20260721)
    path_lantern(dst)
    props,plants,lotus = Mesh(),Mesh(),Mesh()
    spans = sh.union_all([site.geo[k].buffer(width(site,k)*.5+1.062) for k in site.keys('bridge')])
    from promenade import exclude
    spans = spans.union(exclude())
    reach = pond_edge(site,rng,props,plants,spans)
    rafts(site,rng,lotus,spans.buffer(.361))
    rushes(site,rng,plants,spans)
    for x,y in [(111.913,46.78),(61.084,62.845),(115.514,70.104),(138.518,4.691),
                (132.829,-22.96),(137.546,-13.847),(121.487,-47.644),(82.794,-53.796)]:
        if not spans.contains(sh.Point(x,y)):
            props.instance('bank_lamp',x,y,site.point(x,y))
    herbs = shade(site,load(base),base,src,rng)
    results = []
    for batch,key,group in [(props,'Inlets','Wetlands'),(plants,'Rushes','Wetlands'),
                            (lotus,'Lotus','Lotus'),(herbs,'Groundcover','Understorey')]:
        results.append(batch.save(dst,key,group))
    report = dict(soft_shore_m=round(reach,3),counts={a['name']:a.get('points',{})for a in results})
    write(base/'shore.json',report)
    print(report)


if __name__=='__main__':
    p=parser(__doc__)
    p.add_argument('surface',type=Path)
    p.add_argument('output',type=Path)
    opt=p.parse_args()
    build(Site(opt.vectors,opt.library,opt.landmarks,opt.base),opt.base,opt.surface,opt.output)

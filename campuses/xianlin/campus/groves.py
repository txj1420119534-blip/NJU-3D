"""Plant the connected campus, not a different forest for each camera.

Fixed avenues are read as rows from reference views. Water, door clearances,
sport, public circulation, rail and service space take priority. A 2018 winter
CHM and 2021 WorldCover help break up the *density* of the surrounding forest.
None of the points constitute a tree inventory.
"""
from collections import Counter, defaultdict
import json
from math import cos, floor, pi, sin, tau
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from ground import GRID, SURVEY, SOUTH, WEST, EAST, Site, dem, terrain, parser, rect, read, write
from mesh import Mesh, lines, polygons, xy, pose
from botany import TREES
from cartography import load, width, LAKE_FOOT, CENTRAL
from crossings import sample
from drape import Skin

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'residence'))
sys.path.insert(0,str(HERE.parent/'east'))
from avoidance import conference_ring
BOTH = ('dawn','camphor','plane','maidenhair','willow')
GARDEN = ('maple','plum','myrtle')
AXIS = sh.LineString([xy(SOUTH,-1.,j) for j in (-40.,0.,355.)]+[(-6.,-19.)])
PROMENADE = sh.LineString([(75.,-117.),(104.,-91.),(147.,-8.),(133.,78.),(62.,128.),
                            (-58.,94.),(-118.,17.),(-171.,-51.),(-331.,22.)])


def names(kind,lod,alt):
    if kind=='maple' and lod=='mid':
        return 'maple_green'
    return f'tree_{kind}_{lod}'+('2' if alt and kind in BOTH else '')


def samples(gap, bounds, rng, noise=.4):
    x0,y0,x1,y1 = bounds
    y,x = np.mgrid[y0:y1:gap*.866,x0:x1:gap]
    x[1::2] += gap*.5
    cloud = np.column_stack([x.ravel(),y.ravel()])
    cloud += rng.uniform(-gap*noise,gap*noise,cloud.shape)
    return cloud


def hit(g,pts):
    if not sh.is_prepared(g):
        sh.prepare(g)
    return sh.contains_xy(g,pts[:,0],pts[:,1])


def hinterland():
    # Build a bbox tree instead of buffer-unioning the distant city.
    buildings = []
    for row in read(HERE.parent/'skyline'/'far.json')['items']:
        rr = row['rings']
        if rr:
            buildings.append(sh.Polygon(rr[0],rr[1:]))
    return sh.STRtree(buildings)


def residential_entry():
    from clearance import exclude
    return exclude()


class Orchard:
    def __init__(self,site,base):
        self.site = site
        self.map = load(base)
        self.rng = np.random.default_rng(19021888)
        self.basin = site.geo['w89910837']
        self.district = sh.box(*GRID)
        self.trees = []
        self.groups = defaultdict(list)
        self.used = defaultdict(list)
        self.exclusions = Counter()
        self.city = hinterland()
        track = [site.geo[k] for k in site.keys('rail',where='context')]
        self.metro = sh.union_all(track).buffer(9.3)
        wet = [site.geo[k].buffer(1.5) for k in site.keys('stream',where='all')]
        spans = [site.geo[k].buffer(.5*width(site,k)+1.5) for k in site.keys('bridge',where='all')]
        # Willows have long hanging shoots. Keep the whole low canopy
        # outside the two boardwalks, not only the trunk centreline.
        spans.extend(site.geo[k].buffer(6.35) for k in ('w1518652371','w1518652372'))
        garden = site.geo['w608727860']
        south = next(g for g in site.groups if g['key']=='office')
        forecourt = rect((*south['anchor'],9.88),-2.,-37.,73.,47.)
        toolshed = rect((-641.,573.,17.7),-11.,-70.5,29.,12.)
        astronomy = sh.union_all([
            site.geo['w188142629'].buffer(6.67),
            site.geo['w188142630'].buffer(6.71),
            sh.LineString([(71.61,878.66),(39.81,897.18)]).buffer(7.21),
            sh.LineString([(14.121,881.34),(16.13,890.6),(27.,896.)]).buffer(10.14),
            sh.box(-3.,905.,18.,918.8),
            site.geo['w187494656'].buffer(5.947),
            sh.LineString([(-208.4,483.7),(-224.52,498.34)]).buffer(6.31)])
        self.always = sh.union_all([self.metro,*wet,residential_entry(),
                                   sh.Polygon(conference_ring()).buffer(3.),
                                   rect(LAKE_FOOT,64.,14.,19.,122.),
                                   rect(LAKE_FOOT,-4.,-49.8,107.,5.8),*spans,garden.buffer(1.84),forecourt,
                                   astronomy,toolshed,rect(SOUTH,0.,6.,76.,35.)])
        # Keep the main vista and the dry square free of random infill.
        self.central = sh.union_all([
            rect(SOUTH,0.,152.,77.,326.),
            rect(LAKE_FOOT,-4.75,-75.,119.,30.),
            rect(CENTRAL,0.,.6,55.,77.),
            rect(LAKE_FOOT,0.,-31.,103.,63.),
            rect(WEST,1.,6.,38.,53.),
            rect(EAST,1.,-2.,23.,27.),
        ])
        self.barrier = self.map['canopy_block']
        furniture = read(base/'street.json')
        self.lamps = cKDTree(furniture['poles'])
        self.cars = cKDTree(furniture['vehicles'])
        self.visual = self.basin.buffer(164.)
        self.upland = sh.union_all([sh.Point(32.,896.).buffer(107.),
                                    sh.Point(-224.,498.).buffer(66.31)])
        self.sides = sh.union_all([AXIS.buffer(73.),PROMENADE.buffer(57.),self.upland,
                                   self.map['water'].buffer(22.),
                                   rect(WEST,0.,0.,57.,92.),rect(EAST,0.,0.,58.,59.)])
        self.cover = np.asarray(Image.open(SURVEY/'context/cover.png'))
        self.winter = ndi.gaussian_filter(np.array(Image.open(SURVEY/'context/canopy.png'),dtype='f'),1.52)
        self.levels = Counter()
        for q in (self.basin,self.central,self.barrier,self.always,self.sides,self.visual):
            sh.prepare(q)

    def environmental(self,x,y):
        cls = self.cover[np.clip(np.floor((8000.-y)/10.).astype(int),0,1599),
                         np.clip(np.floor((x+8000.)/10.).astype(int),0,1599)]
        k = ndi.map_coordinates(self.winter,[(2380.-y)*.5-.5,(x+2200.)*.5-.5],
                                order=1,mode='constant',cval=0.)
        return cls, np.clip(k*.135,0.,1.)

    def available(self,v,margin=3.,override=False):
        if not len(v):
            return np.array([],dtype=bool)
        ok = ~hit(self.always,v)
        ok &= self.cars.query(v)[0]>2.2
        ok &= self.lamps.query(v)[0]>1.69
        if not override:
            ok &= ~hit(self.barrier,v)
        ids,_ = self.city.query(sh.points(v),predicate='dwithin',distance=margin)
        ok[ids] = False
        return ok

    def put(self,p,kind,group,scale,det,dmin):
        x,y = p
        a,b = floor(x/6.),floor(y/6.)
        for k in range(a-1,a+2):
            for j in range(b-1,b+2):
                for u,v,r in self.used[k,j]:
                    if (u-x)**2+(v-y)**2 < (.5*(r+dmin))**2:
                        self.exclusions['spacing'] += 1
                        return
        self.used[a,b].append((x,y,dmin))
        self.trees.append((x,y,kind,group,scale,det))
        self.groups[group].append((x,y))

    def garden(self,frame,items,group='Arboretum',override=False):
        if not items:
            return
        p = np.array([xy(frame,x,y) for x,y,*_ in items])
        ok = self.available(p,override=override)
        self.exclusions['fixed row clearance'] += int(sum(~ok))
        for pt,row,go in zip(p,items,ok):
            if go:
                self.put(pt,row[2],group,*row[3:])

    def avenues(self):
        # Two flanking, regularly spaced lines. Do not plant through the
        # pedestrian crossings: gaps at the two transversal streets are real.
        r = self.rng
        for i in [-1,1]:
            line = []
            for y in np.arange(-2.2,331.,7.28):
                line.append((i*31.34-.0052*y+r.normal(0.,.156),y+r.normal(0.,.201),
                             'plane' if y>28. else 'camphor',r.uniform(.908,1.097),'high',4.31))
                if y>22.:
                    line.append((i*37.24-.0052*y,y+2.94,'camphor' if y<100. else 'maidenhair',
                                 r.uniform(.812,1.041),'high' if y<130. else 'mid',3.44))
            # South gate shoulders behind the road islands. Keep the name
            # stones unoccluded and leave a gap at each wicket.
            for x in (38.21,44.95,51.22):
                for y in (-7.51,1.29,10.48,17.9):
                    # Retain the dark evergreen silhouette at the left of
                    # the close shot. The species and heights are estimates.
                    conifer = i == -1 and (x,y) in ((38.21,10.48),(44.95,17.9))
                    species = 'cedar' if conifer else ('plane' if y>3. else 'camphor')
                    scale = r.uniform(.88,1.19)*(1.18 if conifer else 1.)
                    line.append((i*x,y,species,scale,'high',4.36))
            self.garden(SOUTH,line,'Avenue')
            # Inner flanking rows from the registered winter footage. Close
            # to the LED panel is the only doublet inside the carriageways.
            self.garden(SOUTH,[(i*x,y,'plane',r.uniform(.915,1.108),'high',3.8)
                               for x in [11.1,15.52] for y in (56.,61.15)],'Avenue')
            self.garden(SOUTH,[(i*15.4-.55,y,'plane',r.uniform(.908,1.167),'high',4.26)
                               for y in np.arange(69.38,127.,8.45)],'Avenue')
            # The inside strip by the paths is lawn with alternating hedges.
            # Two short rows of ginkgo north of the classroom crossing.
            self.garden(SOUTH,[(i*16.-.0036*y,y,'maidenhair',r.uniform(.878,.98),'high',4.87)
                               for y in np.arange(153.1,255.,9.6)],'Avenue')
        # This is a row of clipped domes, not trees. The 421661 oblique
        # and 2026 486971 film both show clear sight of the entry stairs.
        # The actual topiary geometry is placed in forecourt.py.
        for frame in [EAST,WEST]:
            self.garden(frame,[(i*18.61,y,'camphor',r.uniform(.837,1.028),'high',5.72)
                               for y in np.arange(-24.,49.,7.7) for i in [-1,1]],'GateGroves')

    def waterside(self):
        rng = self.rng
        all_pts = []
        for poly in polygons(self.map['water']):
            outer = sh.orient_polygons(poly).exterior
            d = np.arange(3.,outer.length-1.,6.423)
            if len(d)==0:
                continue
            pts,n = sample(outer,d)
            for shift in (2.76,6.11):
                q = pts-n*rng.normal(shift,.475,(len(pts),1))
                all_pts.extend(q)
        q = np.asarray(all_pts)
        ok = self.available(q) & (~hit(self.central,q))
        x,y = q.T
        for pt in q[ok]:
            x,y = pt
            a = sin(.05*x+.055*y)+.152*cos(.169*y)+.233*rng.normal()
            if x>65. or (x>-195. and y<66.):
                name = 'willow' if a>.21 else ('dawn' if a<-.427 else 'camphor')
                z,det = rng.uniform(.773,1.057),'high'
            else:
                name = 'willow' if a>.518 else ('camphor' if a<-.21 else 'dawn')
                z,det = rng.uniform(.683,.985),'mid'
            self.put(pt,name,'WaterGardens',z,det,5.1 if name!='dawn' else 3.71)
        # Thicker gallery of trees behind the eastern shore.
        rows = [(x+i*5.48,y+2.39*i,'dawn' if j%5!=4 else 'willow',
                 rng.uniform(.69,.97),'high',3.87)
                for j,y in enumerate(np.arange(-61.,114.,5.46)) for i in [0,1]
                for x in [132.-(y+6)*.102+3.46*sin(y*.072)]]
        self.garden((0.,0.,0.),rows,'WaterGardens')

    def kerbs(self):
        rng = self.rng
        candidates = []
        for k in self.site.keys('road',where='all'):
            g,t = self.site.geo[k],self.site.tags[k]
            if g.geom_type!='LineString' or g.length<24.:
                continue
            hw = t.get('highway','')
            if hw not in ('primary','secondary','tertiary','residential','living_street','service','trunk'):
                continue
            d = width(self.site,k)*.5+(1.54 if hw in ('service','living_street') else 2.671)
            for side in [-1,1]:
                p,n = sample(g,np.arange(5.74+(side>0)*2.01,g.length-1.,rng.uniform(6.342,8.471)))
                q = p+n*side*(d+rng.normal(0.,.194,(len(p),1)))
                candidates.extend(q)
        q = np.asarray(candidates)
        ok = self.available(q)&~hit(self.central,q)&hit(self.district,q)
        ok &= hit(self.visual,q)|(self.environmental(*q.T)[0]!=50)|(rng.random(len(q))<.574)
        for pt,hero,near in zip(q[ok],hit(self.sides,q[ok]),hit(self.visual,q[ok])):
            x,y = pt
            chunk = np.sin((x+1.73*y)*.0272)
            kind = 'plane' if chunk<-.48 else ('maidenhair' if chunk>.62 else 'camphor')
            scale = rng.uniform(.803,1.032)
            self.put(pt,kind,'Boulevard',scale,
                     'high' if hero else ('mid' if near else 'far'),4.53)

    def infill(self):
        rng = self.rng
        # Density is modulated at two independent scales. The old CHM cannot
        # veto new planting and is intentionally downweighted in the built area.
        q = samples(5.34,GRID,rng)
        ok = hit(self.district,q)&self.available(q)&~hit(self.central,q)
        q = q[ok]
        x,y = q.T
        cls,proxy = self.environmental(x,y)
        inside = hit(self.basin,q)
        woods = hit(self.map['woodland'],q)
        peak = hit(self.upland,q)
        corridor = hit(self.sides,q)
        # Restrict to positive tree cover or mapped forest in the wider district.
        tree_class = cls==10
        f = (np.sin(.053*x+.037*y)+np.sin(.029*x-.069*y)+np.cos(.041*x)+
             np.sin(.12*x+.156*y)*.59)*.219
        density = np.where(inside,.189+.196*f,0.)+.163*tree_class
        density = np.where(woods,.794+f*.331,density)
        density += proxy*np.where(woods,.156,.311)
        density[~inside & ~woods & ~tree_class & (proxy<.24)] = 0.
        density[(cls==80)&~inside&~woods] = 0.
        density[inside & ~woods & corridor] *= .813
        good = rng.random(len(q))<density
        near = hit(self.visual,q)
        for i in rng.permutation(np.flatnonzero(good)):
            u = .142*rng.normal()+.32*np.sin(x[i]*.02+y[i]*.031)+.28*np.cos(y[i]*.037)+.49
            if not inside[i] or woods[i]:
                size = rng.uniform(.626,1.1)*(.91+proxy[i]*.183)
                name = 'cedar' if u>.788 else ('plane' if u<.32 else 'camphor')
                lod = 'mid' if corridor[i] or near[i] and rng.random()<.181 else 'far'
                if peak[i]:
                    lod = 'high' if rng.random()<.307 else 'mid'
                self.put(q[i],name,'MountainWood',size,lod,2.62 if name=='cedar' else 3.18)
            else:
                if u>.82:
                    name = 'camphor'
                elif u>.64:
                    name = 'maidenhair'
                elif u>.28:
                    name = 'plane'
                elif u>.13:
                    name = 'maple'
                else:
                    name = 'myrtle' if rng.random()>.32 else 'plum'
                size = rng.uniform(.764,1.123)
                self.put(q[i],name,'Courtyards',size,'high' if corridor[i] else 'mid',4.12)

    def far_field(self):
        # Low-poly ridgelines inside a 2.9 km radius. Additional terrain runs
        # out to 8 km using the same colour atlas to hide the LOD transition.
        rng = self.rng
        q = samples(12.4,(-2900.,-2900.,2900.,2900.),rng,.361)
        q = q[(np.linalg.norm(q,axis=1)<2900.) & ~hit(self.district.buffer(2.),q)]
        cls,proxy = self.environmental(*q.T)
        mask = (cls==10)|(proxy>.42)
        q = q[mask]
        ok = np.ones(len(q),bool)
        ix,_ = self.city.query(sh.points(q),predicate='dwithin',distance=5.)
        ok[ix] = False
        for x,y in q[ok]:
            name = 'cedar' if sin(x*.012-y*.017)+rng.normal(0.,.3)>.587 else 'camphor'
            self.trees.append((x,y,name,'Ridgeline',rng.uniform(1.234,1.632),'far'))

    def forecourt_trees(self):
        """Crown groups bordering the lawns in the L5 view.

        Back-project the 486971 aerial at 30 s to a canopy ~8.6 m above
        the model. Keep the two access lanes, stairs and centre open.
        Candidate stems are estimates snapped to plantable surfaces, not
        individually identified trees. Plant last to keep all other seeds.
        """
        pts = np.array([
            (-53.06, -53.02), (-80.87, -56.8), (-94.91, -58.69), (-66.56, -82.99),
            (-49.82, -77.05), (-43.88, -73.54), (-37.13, -74.62), (-30.11, -75.7),
            (-48.47, -82.72), (-41.72, -80.02), (-32.81, -80.83), (-43.88, -94.06),
            (-37.13, -92.98), (-28.22, -91.9), (-21.74, -90.28), (-111.65, -86.23),
            (-101.39, -88.66), (-107.87, -121.87), (-111.11, -128.89),
            (-90.05, -121.06), (-89.24, -132.13), (-86.81, -125.92), (-77.9, -117.01),
            (-70.34, -124.03), (-65.48, -118.9), (-62.78, -127.0), (-70.61, -134.56),
            (-81.95, -140.23), (-53.33, -116.2), (-47.93, -126.19), (-42.26, -117.28),
            (-45.77, -135.1), (-35.24, -138.34), (-39.83, -110.8), (-31.46, -115.12),
            (-24.44, -107.56), (-18.77, -104.59), (61.96, -63.82), (64.39, -76.51),
            (53.59, -78.13), (65.2, -94.06), (71.14, -94.06),
        ])
        keep = self.available(pts, margin=3.75)
        species = ('camphor', 'plane', 'camphor', 'maidenhair', 'plane')
        for j, point in enumerate(pts):
            if not keep[j]:
                continue
            tall = point[0] < -35.
            size = (.994 if tall else .837) + .129 * sin(j*1.92+.63)
            self.put(point, species[j % len(species)], 'ForecourtGroves', size,
                     'high' if j < 13 or j >= 37 else 'mid', 4.62)

    def output(self,folder,skin,base):
        rng = self.rng
        q = np.array([row[:2]for row in self.trees])
        interior = hit(self.district,q)
        x,y = q.T
        z = np.zeros(len(x))
        z[interior] = skin.height(x[interior],y[interior])
        outside = ~interior
        horizon = terrain.load(SURVEY/'context/horizon.json')
        z[outside] = dem(horizon,x[outside],y[outside])-1.87
        batches = defaultdict(Mesh)
        counts = Counter()
        details = []
        for row,pt,level in zip(self.trees,q,z):
            x,y,kind,group,scale,lod = row
            if not np.isfinite(level):
                self.exclusions['hardscape or missed terrain'] += 1
                continue
            name = names(kind,lod,rng.random()<.5)
            dims = (scale*rng.uniform(.861,1.163),scale*rng.uniform(.873,1.157),scale*rng.uniform(.94,1.053))
            if group=='GateGroves':
                # Correct an automatic row on the hard forecourt north
                # of West Gate. Both 2013 and xl-5-14 show unobstructed
                # paving up to the first return of the perimeter wall.
                # Consume this stem's pose draws to preserve all later trees.
                a = np.deg2rad(WEST[2])
                dx,dy = x-WEST[0],y-WEST[1]
                u,v = dx*np.cos(a)+dy*np.sin(a),dy*np.cos(a)-dx*np.sin(a)
                if -20.<u<-17. and -12.<v<10.:
                    rng.uniform(-pi,pi)
                    rng.normal(0.,.029)
                    rng.normal(0.,.033)
                    self.exclusions['west gate paved return'] += 1
                    continue
            counts[group] += 1
            self.levels[lod] += 1
            target = batches[group]
            if group=='Avenue':
                # Match the first three canopy bays against the two registered
                # views from 490641. Do not move a trunk, kerb or parking bay.
                a = np.deg2rad(SOUTH[2])
                u = (x-SOUTH[0])*np.cos(a)+(y-SOUTH[1])*np.sin(a)
                v = (y-SOUTH[1])*np.cos(a)-(x-SOUTH[0])*np.sin(a)
                if kind=='cedar' and abs(u+38.21)<.1 and abs(v-10.48)<.1:
                    # At the measured depth of the nearest row a ~14.5 m
                    # crown reaches the dark silhouette in frame 490641/1.
                    dims = 1.23,1.45,1.274
                if 29.<abs(u)<32.3 and 30.<v<60.:
                    dims = dims[0], dims[1], dims[2]*1.173
                if 36.<abs(u)<38. and 30.<v<60.:
                    dims = dims[0], dims[1], dims[2]*1.18
            target.instance(name,x,y,level-.043,rng.uniform(-pi,pi),dims,
                            tilt=rng.normal(0.,.029),pitch=rng.normal(0.,.033))
            if group!='Ridgeline':
                details.append([round(float(x),3),round(float(y),3),round(float(level),3),name,group])
        for group,batch in batches.items():
            batch.save(folder,'Grove_'+group,group,note='Procedural tree stand · not an inventory')
        data = dict(groups=counts,lod=self.levels,skipped=self.exclusions)
        print(data)
        write(base/'groves.json',data)
        return details


def grow(opt):
    site = Site(opt.vectors,opt.library,opt.landmarks,opt.base)
    orchard = Orchard(site,opt.base)
    orchard.avenues()
    orchard.waterside()
    orchard.kerbs()
    orchard.infill()
    orchard.far_field()
    orchard.forecourt_trees()
    skin = Skin(opt.surface,{'grass','rural','woods','lawn'})
    details = orchard.output(opt.output,skin,opt.base)
    with (opt.base/'stems.jsonl').open('x')as out:
        for row in details:
            out.write(json.dumps(row,separators=(',',':'))+'\n')


if __name__=='__main__':
    p = parser(__doc__)
    p.add_argument('surface',type=Path)
    p.add_argument('output',type=Path)
    grow(p.parse_args())

"""Metric local mesh builder used for all four Suzhou deliverables.

One source of vertices and transforms for Blender, the CPU film, the WebGL
walk and exchange. Parts use metres, local +z up and counterclockwise faces.
"""
from array import array
from collections import defaultdict
import csv
import json
from math import atan2, cos, sin, radians, pi, hypot, sqrt
from pathlib import Path
import random

import numpy as np

BASE = Path(__file__).resolve().parent
SURVEY = BASE.parent / "survey"
FIT = json.loads((SURVEY/"fit.json").read_text())
HOME = FIT["anchor"]
GRID = radians(FIT["grid"]["rotation"])
SCALE = FIT["grid"]["scale_m"]
AXIS = radians(FIT["frame_degrees"])
PLACES = {int(p["id"]):p for p in csv.DictReader((SURVEY/"places.csv").open())}


def rotate(x,y,a):
    c,s = cos(a),sin(a)
    return x*c-y*s, x*s+y*c


def mapxy(u,v):
    return rotate(SCALE*(u-HOME[0]),SCALE*(HOME[1]-v),GRID)


def uv(x,y):
    u,v=rotate(x,y,-GRID)
    return HOME[0]+u/SCALE, HOME[1]-v/SCALE


def wing(x,y):
    return rotate(x,y,AXIS)


def mapped(id):
    p = PLACES[id]
    return mapxy(float(p["u"]),float(p["v"]))


def ring(x,y,rx,ry,n=32,a=0,b=2*pi):
    return [(x+rx*cos(a+(b-a)*i/n), y+ry*sin(a+(b-a)*i/n)) for i in range(n)]


def ellipse(x,y,rx,ry,n=32):
    return ring(x,y,rx,ry,n)


def arc(x,y,rx,ry,a,b,n=32):
    return [(x+rx*cos(a+(b-a)*i/n),y+ry*sin(a+(b-a)*i/n)) for i in range(n+1)]


def center(pts):
    return tuple(sum(q)/len(pts) for q in zip(*pts))


def area(poly):
    return .5*sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(poly,poly[1:]+poly[:1]))


def ccw(poly):
    return poly if area(poly)>0 else list(reversed(poly))


def cap_faces(pts):
    """Index a CCW simple loop. Use a fan only if it stays in the outline."""
    n=len(pts)
    u,v=pts[0]
    if all((x-u)*(Y-v)>(X-u)*(y-v) for (x,y),(X,Y) in zip(pts[1:],pts[2:])):
        return [(0,i,i+1) for i in range(1,n-1)]
    # Concave housing wings have occluded diagonals. Keep the same loop
    # indices, including vertices shared by sidewalls. GIS build only.
    import shapely as sh
    poly=sh.Polygon(pts)
    if not poly.is_valid:raise ValueError(sh.is_valid_reason(poly))
    lookup={tuple(p):i for i,p in enumerate(pts)}
    triangles=[]
    for t in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
        loop=list(sh.orient_polygons(t).exterior.coords)[:-1]
        triangles.append(tuple(lookup[p] for p in loop))
    if len(triangles)!=n-2:raise ValueError(('cap',n,len(triangles)))
    return triangles


def rect(x,y,w,d,angle=0):
    return [(x+i,y+j) for i,j in [rotate(a*w/2,b*d/2,angle)
            for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]]


def lerp(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def unit(d):
    r = sqrt(sum(i*i for i in d))
    return tuple(i/r for i in d)


def cross(a,b):
    x,y,z=a; X,Y,Z=b
    return y*Z-z*Y,z*X-x*Z,x*Y-y*X


# sRGB, roughness, material response. Stone and brick dimensions are metres.
# Source observations concern hue groups. Colour values are authored.
MATS = {
    'mist': ('c2beb6',.77,'plain'), 'dust': ('97999a',.78,'plain'),
    'shell': ('d7d3cc',.73,'plain'), 'alloy': ('bec5ca',.81,'plain'),
    'distant_window': ('788690',.66,'plain'), 'estate': ('a7aaa0',.85,'plain'),
    'crop': ('78945f',.96,'lawn'), 'meadow': ('8b9e6e',.88,'lawn'),
    'ochre_grass': ('a6a472',.92,'lawn'), 'fallow': ('b59d74',.89,'soil'),
    'amber': ('e95c27',.49,'plain'), 'terrazzo': ('d5d6d3',.27,'stone'),
    'cloud': ('e9e8e3',.62,'stone'), 'white': ('f8f7f0',.5,'plain'),
    'ivory': ('dfd8cd',.60,'stone'), 'limestone': ('c5b7a9',.63,'stone'),
    'sand': ('b5a494',.65,'stone'), 'slate': ('515660',.61,'stone'),
    'bluebrick': ('77777d',.74,'brick'), 'lightbrick': ('929399',.72,'brick'),
    'coalbrick': ('525359',.76,'brick'), 'base': ('92908a',.72,'stone'),
    'stone': ('bab7af',.72,'stone'), 'walk': ('d6d2c8',.77,'paving'),
    'lintel': ('888780',.67,'stone'), 'step': ('d8d5cf',.70,'paving'),
    'joint': ('595652',.77,'plain'), 'shadow': ('25262a',.7,'plain'),
    'clay': ('ab6451',.78,'brick'), 'scarlet': ('c22739',.35,'paint'),
    'vermilion': ('ad202e',.4,'paint'), 'rouge': ('9e3040',.4,'paint'),
    'winery': ('883445',.48,'paint'), 'lilac': ('63376e',.43,'paint'),
    'redwood': ('853c32',.5,'timber'), 'cedar': ('c58b57',.59,'timber'),
    'oak': ('d8aa73',.54,'timber'), 'teak': ('986438',.6,'timber'),
    'paper': ('f6e9d7',.68,'plain'), 'pearl': ('d9d7d3',.36,'metal'),
    'steel': ('777c82',.36,'metal'), 'alum': ('afb6b8',.3,'metal'),
    'iron': ('353b42',.4,'metal'), 'brass': ('ba8645',.4,'metal'),
    'charcoal': ('202934',.36,'metal'), 'roof': ('454c55',.73,'roof'),
    'tar': ('727679',.82,'stone'), 'tile': ('4e5458',.65,'tile'),
    'vision': ('486277',.18,'glass'), 'clear': ('85a9bc',.10,'clear'),
    'graphite': ('364552',.20,'glass'), 'bronze': ('635f58',.21,'glass'),
    'jade': ('547376',.16,'glass'), 'sky': ('708da1',.17,'glass'),
    'screen': ('405270',.15,'glass'), 'inside': ('30343c',.87,'plain'),
    'water': ('507e79',.18,'water'), 'pond': ('1d3039',.039,'water'),
    'lake': ('5b8888',.22,'water'), 'asphalt': ('595e62',.91,'asphalt'),
    'line': ('f2efe2',.69,'plain'), 'ochre': ('dca34d',.73,'plain'),
    'fern': ('637d42',.87,'lawn'), 'lawn': ('799542',.84,'lawn'),
    'spring': ('61843d',.83,'leaf'), 'pale': ('a5ad68',.87,'leaf'),
    'grass_dark': ('4e7239',.91,'leaf'), 'gravel': ('9c9586',.97,'soil'),
    'lime': ('a6b75b',.87,'lawn'), 'moss': ('788d4a',.86,'lawn'),
    'woods': ('465f39',.94,'lawn'), 'hill': ('5a7443',.92,'lawn'),
    'earth': ('846e53',.87,'soil'), 'bark': ('6f5643',.83,'timber'),
    'fir': ('305b41',.89,'leaf'), 'box': ('456835',.87,'leaf'),
    'gan': ('58803c',.84,'leaf'), 'flax': ('7e983e',.84,'leaf'),
    'linden': ('89a848',.84,'leaf'), 'green': ('6b923f',.84,'leaf'),
    'leaf': ('a2ba5b',.85,'leaf'), 'maple': ('ad5337',.86,'leaf'),
    'ginkgo': ('c59c40',.87,'leaf'), 'reed': ('8da373',.88,'leaf'),
    'bloom': ('e2afc4',.84,'leaf'), 'flower': ('9e6b93',.81,'leaf'),
    'grass': ('539a5a',.84,'turf'), 'turf': ('4b9456',.84,'turf'),
    'field_green': ('6e9d32',.86,'turf'), 'field_lawn': ('739f38',.86,'turf'),
    'blue': ('5684ae',.8,'sport'), 'track': ('7c79b1',.8,'sport'),
    'jog': ('b24c51',.84,'sport'),
    'court': ('419e89',.81,'sport'), 'rust': ('a55749',.8,'sport'),
    'light': ('ffe1ac',.38,'lamp'), 'opal': ('d5ecf2',.28,'lamp'),
    'denim': ('486887',.86,'plain'), 'hair': ('352d2b',.78,'plain'),
    'peach': ('c69171',.74,'plain'), 'shirt': ('deab48',.7,'plain'),
    'ink': ('203651',.14,'glass'), 'anodized': ('263844',.34,'metal'),
    'bluecoat': ('345476',.17,'metal'), 'smoke': ('252d34',.28,'metal'),
    'claret': ('5a3541',.83,'leaf'), 'young': ('899944',.84,'leaf'),
    'grey_tile': ('656975',.46,'paving'), 'alabaster': ('c5c3bf',.52,'stone'),
    'dovebrick': ('b8afa7',.73,'brick'), 'oxblood': ('842e2c',.47,'paint'),
    'gunmetal': ('41464c',.43,'metal'), 'greyblue': ('41536d',.18,'glass'),
    'upholstery': ('a51422',.83,'plain'), 'wine_seam': ('741522',.78,'plain'),
    'merlot': ('662746',.19,'glass'), 'rosemetal': ('a52755',.41,'paint'),
    'roof_plant': ('457b55',.79,'lawn'),
    'green_sward': ('53812f',.93,'lawn'), 'meadow': ('568430',.94,'lawn'),
    'yellow': ('ffdd13',.53,'plain'),
    'veilglass': ('8ba6b6',.077,'clear'),
    'perforated': ('76787a',.49,'clear'),
    'silver_frit': ('a5abb1',.43,'clear'),
    'lane_blue': ('216092',.78,'sport'), 'infield': ('3288ad',.8,'sport'),
    'display': ('1b303d',.44,'plain'), 'lcd': ('408ca7',.47,'plain'),
    'court_pale': ('98b6dc',.85,'sport'), 'court_mid': ('6891c5',.8,'sport'),
    'post_green': ('299c7a',.47,'paint'), 'post_dark': ('25534d',.44,'paint'),
    'carbon': ('525660',.49,'metal'), 'titanium': ('66686d',.46,'metal'),
    'cherry': ('c22236',.33,'paint'),
    'walnut': ('493438',.52,'timber'), 'darkwood': ('30252a',.46,'timber'),
    'carpet': ('b19a99',.97,'plain'), 'mist_rose': ('ad9699',.96,'plain'),
    'screen_light': ('b3dddf',.57,'lamp'),
    'clerestory': ('a4b7c5',.093,'clear'),
    'taihu': ('397e80',.42,'water'),
    'canopy': ('2d5142',.88,'leaf'), 'haze_wood': ('3c594b',.87,'leaf'),
    'shadow_leaf': ('254439',.89,'leaf'), 'reedbed': ('6c824b',.87,'leaf'),
    'far_wall': ('858880',.78,'plain'), 'far_roof': ('76807b',.86,'plain'),
    'far_land': ('667959',.92,'plain'),
    'court_maple': ('d7a162',.31,'timber'), 'court_honey': ('cf9857',.32,'timber'),
    'court_light': ('dfac70',.31,'timber'), 'court_wine': ('a53448',.36,'sport'),
    'court_maroon': ('762541',.39,'sport'), 'net_floor': ('2c986f',.63,'sport'),
    'net_edge': ('22635e',.71,'sport'), 'net_strand': ('172c31',.71,'plain'),
    'east_pale': ('d2b7a3',.49,'paint'), 'east_copper': ('ba705a',.52,'paint'),
    'east_coral': ('ad4541',.49,'paint'), 'east_red': ('93282c',.46,'paint'),
    'pool_paving': ('dcdbcf',.44,'tile'), 'lagoon': ('6cb5c6',.39,'tile'),
    'indoor_pool': ('409db2',.131,'water'), 'lane_depth': ('206782',.131,'water'),
    'pool_cyan': ('16798c',.35,'paint'), 'pool_green': ('12936a',.38,'sport'),
    'pool_gold': ('ffc236',.35,'sport'),
    'lab_mesh': ('586b79',.56,'metal'), 'lab_cap': ('72818e',.53,'metal'),
    'lab_rib': ('4d626e',.54,'metal'), 'lab_bay': ('2c4153',.24,'glass'),
    'lab_band': ('efeee8',.63,'stone'), 'lab_mull': ('94a4a9',.47,'metal'),
    'two_joint': ('38434f',.61,'stone'), 'two_pane': ('567691',.16,'glass'),
    'two_stone': ('897e79',.66,'stone'), 'two_slate': ('736669',.69,'stone'),
    'two_shade': ('615861',.69,'stone'), 'two_limestone': ('a4988c',.73,'stone'),
    'two_sill': ('908984',.47,'metal'), 'two_silver': ('d2d0c7',.41,'metal'),
    'net_hem': ('eeeeda',.63,'plain'),
    'court_margin': ('285581',.82,'sport'), 'court_key': ('21799e',.79,'sport'),
    'court_small': ('233c87',.8,'sport'), 'court_apron': ('65b3ad',.8,'sport'),
    'court_ochre': ('d8a268',.81,'sport'), 'backstop': ('256052',.77,'plain'),
    'back_seam': ('22493d',.68,'paint'),
    'track_west': ('828bdd',.78,'sport'), 'violet_west': ('7352bb',.77,'sport'),
    'fresh_west': ('337c39',.84,'turf'), 'mow_west': ('37823d',.86,'turf'),
    'edge_west': ('226437',.85,'turf'), 'sector_west': ('b89856',.84,'soil'),
    'ash_west': ('704e35',.78,'soil'),
    'service_ink': ('193056',.36,'glass'), 'service_tint': ('4a809e',.28,'glass'),
    'service_metal': ('a0b7bd',.39,'metal'), 'service_light': ('a2bec9',.31,'glass'),
    'service_dim': ('25345a',.32,'glass'), 'service_fin': ('f2f5f8',.37,'paint'),
    'service_plant': ('b1c7c6',.47,'paint'), 'service_pv': ('284369',.16,'glass'),
    'club_fold': ('f5f6f7',.46,'paint'), 'club_red': ('ac123f',.28,'paint'),
    'club_lip': ('c02554',.33,'paint'), 'club_tile': ('b87978',.71,'paving'),
    'club_pane': ('2d3541',.28,'glass'), 'club_post': ('8d2537',.41,'metal'),
    'club_veil': ('853749',.32,'paint'), 'club_pond': ('366573',.095,'water'),
    'club_wall': ('c2ad91',.63,'paint'), 'club_deck': ('ded2be',.69,'paving'),
    'quay_water': ('347d84',.171,'water'), 'quay_cap': ('ded8c6',.56,'stone'),
    'quay_panel': ('43505c',.36,'roof'), 'quay_deep': ('34455b',.252,'glass'),
    'lab_rose': ('a45466',.52,'paint'), 'lab_pink': ('c87a8c',.48,'paint'),
    'lab_base': ('683145',.42,'metal'), 'lab_screen': ('afb8c2',.56,'metal'),
    'lab_ash': ('d1ceca',.73,'stone'), 'lab_lip': ('f0edf0',.38,'paint'),
    'lab_red': ('8a4159',.35,'metal'), 'lab_blue': ('293b50',.18,'glass'),
    'rosebrick': ('e1d0cd',.72,'stone'), 'marl': ('c4b8ba',.65,'stone'),
    'mulberry': ('682238',.48,'metal'), 'rush': ('af405d',.41,'metal'),
    'notice': ('78acab',.59,'paint'), 'sage': ('648572',.63,'paint'),
    'porphyry': ('3c4246',.55,'stone'), 'gilt': ('e8ba68',.42,'metal'),
    'raspberry': ('9c2f50',.46,'paint'), 'parchment': ('e9dfd7',.59,'stone'),
    'green_lane': ('50827c',.73,'asphalt'), 'brick_lane': ('aa5260',.71,'asphalt'),
    'hall_zinc': ('677587',.49,'metal'),
    'porcelain19': ('f8f9fd',.31,'paint'), 'brim19': ('dbdfe4',.49,'metal'),
    'seam19': ('a1aeb6',.48,'metal'), 'opal19': ('f7f3e9',.66,'paint'),
    'pier19': ('41596b',.23,'metal'), 'rail19': ('254359',.26,'metal'),
    'lunch19': ('537982',.5,'paint'), 'lounge19': ('dba465',.56,'timber'),
    'lime19': ('94b858',.71,'leaf'),
    'lacquer57': ('4e3031',.41,'timber'), 'panel57': ('633a32',.57,'timber'),
    'ribbon17': ('edece2',.38,'paint'), 'zinc17': ('868d92',.47,'metal'),
    'joint17': ('565e62',.42,'metal'), 'plinth17': ('999797',.67,'plain'),
    'blue17': ('384745',.14,'glass'), 'amber17': ('605a41',.18,'glass'),
    'green17': ('495e53',.17,'glass'), 'felt17': ('7a776e',.72,'plain'),
    'renochre': ('b34830',.66,'plain'), 'renblue': ('345fa6',.57,'paint'),
    'renjade': ('324f59',.16,'glass'), 'renash': ('a5a6a4',.64,'stone'),
    # Deliberately separate matte fabric from the metal, stone and paint
    # swatches used in buildings. These small figures have rounded normals.
    'fig_ink': ('292630',.82,'plain'), 'fig_umber': ('4d3531',.77,'plain'),
    'fig_black': ('221e23',.71,'plain'), 'fig_brown': ('302427',.78,'plain'),
    'fig_skin': ('dba384',.74,'plain'), 'fig_tan': ('c38b70',.74,'plain'),
    'fig_warm': ('e3b095',.74,'plain'), 'fig_lip': ('a26054',.72,'plain'),
    'fig_navy': ('2c3546',.89,'plain'), 'fig_graphite': ('444550',.87,'plain'),
    'fig_linen': ('eee3d2',.92,'plain'), 'fig_white': ('f8f5ef',.86,'plain'),
    'fig_jeans': ('496888',.91,'plain'), 'fig_red': ('ac303b',.88,'plain'),
    'fig_yellow': ('daaa48',.86,'plain'), 'fig_lilac': ('743c7b',.88,'plain'),
    'fig_rust': ('9c4d3f',.88,'plain'), 'fig_oat': ('bb9363',.85,'plain'),
}


def smooth_surface(name,kind):
    return kind=='leaf' or name.startswith('fig_')


NAMES = list(MATS)
COLOR = {n:i for i,n in enumerate(NAMES)}
FACES = ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))


def category(group,key):
    if group.startswith('12_'):
        if key=='city_routes':return 'road'
        if key.startswith('taihu_green'):return 'veg'
        if key.startswith('taihu_') and key!='taihu_town':return 'terrain'
        if key in ('fields','south_hills','yards'):return 'terrain'
    if key=='ridge_grass':return 'veg'
    if group.startswith('07_'):
        return 'veg' if key.startswith(('leaf','shrub','reed')) else 'prop'
    if group.startswith('08_') or key in ('sample_base','court_paths','gate_garden','ridge_garden'):
        return 'terrain'
    if group.startswith('09_'):return 'road'
    if group.startswith('10_') or key in ('atrium_study','ridge_furniture'):return 'prop'
    return 'bld'


class Part:
    """One editable mesh with many material slots and optional repeated placements."""
    def __init__(self, scene, group, key, label, place, level=0, tags=()):
        self.scene=scene; self.group=group; self.key=key; self.label=label
        self.xyz=array('f'); self.faces=array('I'); self.mat=array('H')
        self.transforms=[] if place is None else [place]
        self.level=level; self.tags=list(tags)
        self._open=[]
        scene.parts.append(self)

    def add(self,x,y,z=0,a=0,s=1):
        self.transforms.append((x,y,z,a,s))

    def verts(self,points):
        base=len(self.xyz)//3
        for v in points: self.xyz.extend(v)
        return base

    def index(self,base,faces,mat):
        for i,f in enumerate(faces):
            self.mat.append(COLOR[mat if isinstance(mat,str) else mat[i]])
            if len(f)==4:
                a,b,c,d=f
                self.faces.extend((base+a,base+b,base+c,base+d))
            else:
                a,b,c=f
                self.faces.extend((base+a,base+b,base+c,base+c))

    def poly(self,mat,points):
        assert len(points) in (3,4)
        self.index(self.verts(points),[tuple(range(len(points)))],mat)

    def solid(self,mat,points):
        """Hexahedron with bottom and top corners ordered CCW viewed from above."""
        self.index(self.verts(points),FACES,mat)

    def box(self,mat,x,y,z,w,d,h,a=0):
        """Centred box. Non-positive dimensions indicate an upstream bug."""
        if min(w,d,h)<=1e-5: raise ValueError((self.key,x,y,z,w,d,h))
        u=w*.5;v=d*.5;lo=z-h*.5;hi=z+h*.5
        if a:
            xy=rect(x,y,w,d,a)
            self.solid(mat,[(X,Y,Z) for Z in (lo,hi) for X,Y in xy])
        else:
            self.solid(mat,((x-u,y-v,lo),(x+u,y-v,lo),(x+u,y+v,lo),(x-u,y+v,lo),
                            (x-u,y-v,hi),(x+u,y-v,hi),(x+u,y+v,hi),(x-u,y+v,hi)))

    def slab(self,mat,x0,y0,x1,y1,z0,z1):
        self.box(mat,(x0+x1)/2,(y0+y1)/2,(z0+z1)/2,abs(x1-x0),abs(y1-y0),z1-z0)

    def path(self,mat,points,w,h,top,closed=False):
        """Straight trimmed boards or copings, top level given."""
        for a,b in zip(points,points[1:]+([points[0]] if closed else [])):
            self.wall(mat,a,b,top-h,top,w)

    def wall(self,mat,p,q,z0,z1,d,extra=0):
        x,y=p; X,Y=q
        self.box(mat,(x+X)/2,(y+Y)/2,(z0+z1)/2,hypot(X-x,Y-y)+extra,d,z1-z0,atan2(Y-y,X-x))

    def beam(self,mat,p,q,width,height=None):
        """Rectangular section with one edge horizontal even on a sloped ramp."""
        if height is None:height=width
        x,y,z=p; X,Y,Z=q
        if hypot(X-x,Y-y)<.000001:
            self.box(mat,x,y,(z+Z)/2,width,height,abs(Z-z));return
        d=unit((X-x,Y-y,Z-z))
        e=unit((-d[1],d[0],0));f=cross(d,e)
        v=[]
        for pt in (p,q):
            for k,l in ((-1,-1),(1,-1),(1,1),(-1,1)):
                v.append(tuple(pt[i]+k*e[i]*width/2+l*f[i]*height/2 for i in range(3)))
        self.solid(mat,v)

    def tube(self,mat,p,q,r,end=None,n=8,cap=True):
        v=tuple(Y-y for y,Y in zip(p,q));d=unit(v)
        e=(1,0,0) if abs(d[2])>.999999 else unit((-d[1],d[0],0))
        f=cross(d,e)
        if end is None:end=r
        coords=[]
        for j in range(n):
            a=2*pi*j/n
            a,b=cos(a),sin(a)
            coords.append(tuple(a*x+b*y for x,y in zip(e,f)))
        base=self.verts([tuple(x+k*y for x,y in zip(pt,o))
                         for pt,k in ((p,r),(q,end)) for o in coords])
        faces=[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)]
        if cap:
            faces.extend([(0,j+1,j) for j in range(1,n-1)])
            faces.extend([(n,n+j,n+j+1) for j in range(1,n-1)])
        self.index(base,faces,mat)

    def cylinder(self,mat,x,y,z0,z1,r,n=20):
        self.tube(mat,(x,y,z0),(x,y,z1),r,n=n)

    def prism(self,mat,pts,z0,z1):
        """Simple prism. Landscape with holes uses triangulated areas instead."""
        pts=ccw(list(pts));n=len(pts)
        base=self.verts([(x,y,z) for z in (z0,z1) for x,y in pts])
        faces=[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)]
        cap=cap_faces(pts)
        faces.extend((a,c,b) for a,b,c in cap)
        faces.extend((n+a,n+b,n+c) for a,b,c in cap)
        self.index(base,faces,mat)

    def inclined(self,mat,xy,z,thick):
        """Four-corner plate with explicit vertical thickness."""
        if area(xy)<0: xy,z=list(reversed(xy)),list(reversed(z))
        self.solid(mat,[(x,y,h-d) for d in (thick,0) for (x,y),h in zip(xy,z)])

    def circlewall(self,mat,x,y,rx,ry,thick,h0,h1,lo=0,hi=2*pi,n=48):
        a=arc(x,y,rx,ry,lo,hi,n); b=arc(x,y,rx-thick,ry-thick,lo,hi,n)
        for i in range(n):
            self.prism(mat,[a[i],a[i+1],b[i+1],b[i]],h0,h1)

    def stair(self,mat,x,y,z,run,width,rise,n,angle=0,ledge=None,thick=None):
        """x,y = first riser centre, positive run direction. Returns top landing."""
        dw=run/n;dh=rise/n
        for i in range(n):
            height=(i+1)*dh
            h=height+.14 if thick is None else thick
            X,Y=rotate((i+.5)*dw,0,angle)
            self.box(mat,x+X,y+Y,z+height-h/2,dw,width,h,angle)
            if ledge:
                X,Y=rotate(i*dw+.03,0,angle)
                self.box(ledge,x+X,y+Y,z+height+.002,.05,width-.15,.004,angle)
        X,Y=rotate(run,0,angle)
        return x+X,y+Y,z+rise

    def rail(self,p,q,h=1.1,step=1.45,mat='steel',glass=False):
        x,y,z=p; X,Y,Z=q; n=max(1,round(hypot(x-X,y-Y)/step))
        self.beam(mat,(x,y,z+h),(X,Y,Z+h),.056,.047)
        for i in range(n+1):
            u,v,w=lerp(p,q,i/n)
            self.box(mat,u,v,w+h/2,.039,.039,h)
        if glass:
            self.beam('clear',(x,y,z+h/2),(X,Y,Z+h/2),.019,h-.09)
        else:
            for r in (.28,.56,.83):
                self.beam(mat,(x,y,z+h*r),(X,Y,Z+h*r),.022,.022)


class Scene:
    def __init__(self,seed=202612):
        self.parts=[];self.cameras={};self.rng=random.Random(seed)
        self.seed=seed;self.route=[];self.anchors={};self.text=[]
        self.meta={}; self.exclusion=[]; self.coverage=[]; self.overhangs=[]

    def part(self,group,key,label,base=(0,0,0),theta=0,level=0,tags=(),proto=False):
        p=None if proto else (*base,theta,1.)
        return Part(self,group,key,label,p,level,tags)

    def east(self,key,label,**kw):
        places={"east_forecourt":(44,), "east_arcade":(9,44), "tianshu":(9,),
                "tianshu_pleats":(9,), "wenzheng":(10,), "yuanhe":(11,36),
                "field_canopy":(8,33), "gate_garden":(9,44)}
        kw.setdefault("tags",places.get(key,(8,)))
        return self.part("01_nanyong",key,label,theta=AXIS,**kw)

    def site(self,group,key,label,u,v,z=0,deg=0,**kw):
        return self.part(group,key,label,(*mapxy(u,v),z),GRID+radians(deg),**kw)

    def avoid(self,part,xy,*,overhead=False):
        x,y,z,a,s=part.transforms[0]
        polygon=[(x+X,y+Y) for X,Y in [rotate(i*s,j*s,a) for i,j in xy]]
        if overhead:
            self.overhangs.append(polygon)
        else:
            self.exclusion.append(polygon)
            self.coverage.append((part.key,polygon))

    def camera(self,key,label,p,q,lens=35,ortho=0,*,offset=None,roll=0.):
        if key in self.cameras: raise ValueError(key)
        self.cameras[key]=dict(label=label,eye=p,target=q,lens=lens,ortho=ortho)
        # Principal point relative to image centre. Both components use the
        # full sensor width and image axes (right, down), independent of crop.
        if offset is not None:
            assert not ortho and len(offset)==2
            self.cameras[key]['offset']=offset
        # Camera-local +Z in radians. Positive rotates the scene clockwise
        # on the image, about the optical axis rather than the crop centre.
        if roll:
            assert not ortho and -pi<=roll<=pi
            self.cameras[key]['roll']=roll

    def save(self,path):
        path.mkdir(parents=True,exist_ok=False)
        report = []
        summary=defaultdict(int)
        keys=set()
        with (path/"mesh.bin").open("xb") as f:
            for p in self.parts:
                if not p.mat or not p.transforms:raise ValueError(("empty part",p.key))
                if p.key in keys:raise ValueError(("duplicate",p.key))
                keys.add(p.key)
                v=np.frombuffer(p.xyz,dtype='<f4').reshape(-1,3)
                faces=np.frombuffer(p.faces,dtype='<u4').reshape(-1,4)
                if not np.isfinite(v).all() or int(faces.max())>=len(v):
                    raise ValueError(("invalid",p.key))
                tri=int(len(faces)+(faces[:,2]!=faces[:,3]).sum())
                nv,nf=len(v),len(p.mat)
                cnt=len(p.transforms)
                a=np.asarray(p.transforms,dtype='<f4')
                aid=f'suzhou_{category(p.group,p.key)}_{p.key}_01'
                desc=dict(group=p.group,key=p.key,asset_id=aid,label=p.label,tags=p.tags,lod=p.level,
                          offset=f.tell(),vertices=nv,faces=nf,triangles=tri,instances=cnt,
                          bounds=[v.min(0).tolist(),v.max(0).tolist()])
                v.tofile(f);faces.tofile(f)
                np.asarray(p.mat,dtype='<u4').tofile(f);a.tofile(f)
                report.append(desc)
                summary["parts"]+=1;summary["polygons"]+=nf*cnt
                summary["instances"]+=cnt
                summary["unique_triangles"]+=tri
                summary["triangles"]+=tri*cnt
        data=dict(format=1,source="NJU-3D Suzhou 01",seed=self.seed,summary=summary,
                  frame=FIT,materials=[(name,*m) for name,m in MATS.items()],
                  parts=report,cameras=self.cameras,meta=self.meta,route=self.route)
        (path/"campus.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n")
        print(dict(summary),flush=True)
        return data


def read_model(path):
    data=json.loads((path/"campus.json").read_text())
    raw=np.memmap(path/"mesh.bin",dtype=np.uint8,mode='r')
    def streams(p):
        o,n,f,c=p["offset"],p["vertices"],p["faces"],p["instances"]
        return (np.ndarray((n,3),'<f4',raw,o),
                np.ndarray((f,4),'<u4',raw,o+12*n),
                np.ndarray((f,),'<u4',raw,o+12*n+16*f),
                np.ndarray((c,5),'<f4',raw,o+12*n+20*f))
    return data,streams

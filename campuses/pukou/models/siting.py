"""Keep illustrative planting and street furniture out of circulation.

This is a layout filter. It tests points and projected clearance radii against
mapped traffic strips, approximate building boxes and their Z ranges. It
does not infer exact footpaths, trunk taper, curb heights or vehicle motion.
"""
from collections import Counter
from math import cos, sin, hypot, tau
from shapely import STRtree
from shapely.geometry import Point, LineString, box
from shapely.affinity import rotate
from fields import apron
import court_planting
import lanshan_row
import siyuan
import plaza
import yu
import yu_lawn
import avenue_bays
import dining
import service_green
import rear_lane
import trail
import glade
import vine_walk
import bath
import seven_rise
import yun_trees
import end_path
import wood_pole
import northeast
import star_lane
import humanities

STREET = {"grove", "copse", "bamboo", "garden", "lighting", "bikes"}
TESTED = STREET | {"cars", "walkers"}


class Limits:
    def __init__(self, lanes, barriers):
        import lion_site
        self.knoll=LineString(lion_site.TRAIL[9:20])
        self.lanes = lanes
        self.barriers = barriers
        self.court=None
        self.oval=any(b[0]=="track" for b in barriers)
        self.library=any(b[0]=="siyuan" for b in barriers)
        self.teaching=any(b[0]=="teaching" for b in barriers)
        self.yuhui=any(b[0]=="yuhui" for b in barriers)
        self.dining=any(b[0]=="dining15" for b in barriers)
        self.xiping=any(b[0]=="xiping" for b in barriers)
        self.gallery=any(b[0]==vine_walk.KEY for b in barriers)
        self.clinic=any(b[0]=="clinic" for b in barriers)
        self.yun=any(b[0]=="yunAvenue" for b in barriers)
        self.mast=any(b[0]==wood_pole.KEY for b in barriers)
        self.quad=any(b[0]==humanities.KEY for b in barriers)
        self.bath=any(b[0] in (bath.KEY,bath.GARDEN) for b in barriers)
        self.seven=any(b[0]==seven_rise.STEP_GROUP for b in barriers)
        self.xinghu=any(b[0]=="xinghu" for b in barriers)
        self.palms=any(b[0]=="palmcourt" for b in barriers)
        self.minghu=any(b[0]=="minghu" for b in barriers)
        self.residence=any(b[0]=="jinling" for b in barriers)
        self.traffic = STRtree([LineString(q["points"]).buffer(q["width"]*.5) for q in lanes])
        walls = [rotate(box(x-w/2,y-d/2,x+w/2,y+d/2),a,use_radians=True)
                 for k,x,y,w,d,z,h,a in barriers]
        self.walls = STRtree(walls)

    def conflict(self, group, name, instance):
        if group not in TESTED or "lotus" in name:
            return None
        x,y,z,a,scale=instance
        if self.quad and humanities.within(x,y):
            return humanities.KEY
        if self.mast and wood_pole.within(x,y):
            return wood_pole.KEY
        if self.gallery and vine_walk.renew(x,y):return vine_walk.KEY
        if self.clinic and (-650.31<x<-566.422 and 57.96<y<114.317):
            return "clinic"
        if self.yun and end_path.within(x,y):
            return "home25"
        if self.yun and yun_trees.within(x,y):
            return "yunAvenue"
        if self.seven and seven_rise.within(x,y):
            return seven_rise.STEP_GROUP
        if self.bath and bath.within(x,y):
            return bath.KEY
        if self.minghu and -173.<x<-17.65 and -384.75<y<-320.:
            return "minghu"
        if self.palms and (-429.<x<-373. and -4.74<y<48.85 and x+.992*y>-404.95
                           or -392.1<x<-380. and 48.8<y<64.2):
            return "palmcourt"
        center=Point(x,y)
        pad={"grove":.25,"copse":.21,"bamboo":1.24,"garden":.42,"bikes":.53,
             "cars":1.01,"lighting":.14,"walkers":.26}[group]*scale
        if "bench" in name:pad=.71
        if self.teaching and -202.-pad<x<-167.+pad and -152.-pad<y<-147.+pad:
            return "yuying_parking"
        if self.teaching and -219.-pad<x<-199.+pad and -155.-pad<y<-140.+pad:
            return "yuying_outer_bays"
        if self.teaching and -233.1-pad<x<-216.7+pad and -167.7-pad<y<-149.4+pad:
            return "yuying_screen"
        if self.teaching and -255.2-pad<x<-247.9+pad and -157.-pad<y<-145.2+pad:
            return "yuying_path"
        if self.teaching and -245.<x<-171. and -141.<y<-105. and group in STREET:
            space=3.988 if group in {"grove","copse","bamboo"} else 1.413
            if self.knoll.distance(Point(x,y))<space+pad:return "knoll"
        if self.teaching and -190.-pad<x<-158.+pad and -149.4-pad<y<-116.+pad:
            return "stone_garden"
        if self.teaching and (-213.-pad<x<-170.9+pad and -172.8-pad<y<-158.+pad or
                              -177.5-pad<x<-170.9+pad and -190.-pad<y<-172.+pad):
            return "yuying_notice"
        if self.teaching and -177<x<-7 and -316<y<-164:
            u,v=plaza.local(x,y)
            if 76.-pad<v<79.5+pad and (11.-pad<abs(u)<18.46+pad or
                  37.-pad<u<40.8+pad or 69.1-pad<u<73.45+pad):
                return "xingzhi_access"
            if plaza.SIDEWAY.hi-.67-pad<u<plaza.NORTH_TOE+pad and -73.36-pad<v<-56.:return "teaching_apron"
            if 31.-pad<u<plaza.NORTH_TOE+pad and -56.-pad<v<-6.9+pad:return "teaching_garden"
            if -35.-pad<u<35.+pad and -57.-pad<v<78.+pad:return "teaching_courts"
            if 31.-pad<u<98.+pad and 6.9-pad<v<78.35+pad:return "teaching_west"
            if -6.62-pad<u<7.5+pad and -78.-pad<v<-56.:return "plaza_entry"
        if self.court is not None and group!="walkers":
            if len(self.court.query(center,predicate="dwithin",distance=pad)):return "ball"
        if self.oval and group!="walkers" and apron(x,y,pad+.45):
            return "track"
        if self.library and -253.<x<-112. and -42.<y<56.:
            u,v=siyuan.local(x,y)
            if -.24<u<18.22 and -29.3<v<16.79 and group!="cars":return "siyuan_parking"
            if -84.<u<-.27 and -32.91<v<1.1 and group in ("cars","lighting"):return "siyuan_apron"
            if -65.<u<-12.27 and -2.1<v<32.18:return "siyuan_steps"
            if -109.48<u<17.94 and 9.58<v<61.96:return "siyuan_rooms"
        if self.yuhui and 2.<x<119. and -325.<y<-168.:
            u,v=yu.local(x,y)
            if 122.-pad<u<201.+pad and -49.77-pad<v<-25.:return "yuhui_drive"
            if 92.-pad<u<196.+pad and -31.-pad<v<98.+pad:
                return "yuhui_courts"
        if self.dining and -662.<x<-548. and -192.<y<-101.:
            u,v=dining.meal_local(x,y)
            if dining.PEDESTRIAN-.204-pad<u<58.79+pad and -39.121-pad<v<46.85+pad:
                return "dining15"
        if self.xinghu and -642.<x<-495. and -425.<y<-320.:
            u,v=dining.local(x,y)
            if -18.<u<119. and -277.<v<-178.5:return "xinghu_banks"
        if self.xiping and -777.<x<-627. and -451.<y<-139.:
            u,v=dining.local(x,y)
            if -139.-pad<u<-44. and -259.-pad<v<-7.:
                return "xiping"
            if -56.-pad<u<-16.+pad and -296.<v<-161.:
                return "south2"
        if self.residence and rear_lane.replaces(x,y):return "rear_lane"
        if self.residence and trail.clear(x,y):return "hillPaths"
        if self.residence and glade.renew(x,y):return "hillBamboo"
        if self.residence and -773.<x<-540. and -318.<y<62.:
            u,v=dining.local(x,y)
            if (-53.-pad<u<-38.9 and -54.<v<49.8 or
                -23.<u<-9.2 and (-58.82<v<-28.82 or 22.71<v<42.59)):
                return "jinling_crossing"
            if (-136.-pad<u<64.+pad and 48.-pad<v<168.+pad or
                -52.-pad<u<62.+pad and -165.-pad<v<-51.+pad or
                -47.-pad<u<-21.+pad and -161.-pad<v<174.+pad):
                return "jinling"
        if group in STREET:
            hits=self.traffic.query(center,predicate="dwithin",distance=pad)
            if len(hits):return self.lanes[hits[0]]["name"]
        height={"walkers":1.73,"cars":1.5,"bikes":1.19,"garden":1.1,
                "grove":4.63,"bamboo":5.9,"copse":4.7,"lighting":.85 if "bench" in name else 1.32}[group]
        for k in self.walls.query(center,predicate="dwithin",distance=pad):
            key,_,_,_,_,base,h,_=self.barriers[k]
            if z+height*scale>base+.02 and z<base+h:
                return key
        return None


def place(c,s):
    import courtshade
    import fieldgarden
    import bays,eight_lane
    import frontscreen
    # Preserve the seeded nursery and good locations. Correct only inferred
    # dressing, never move a surveyed building, plinth, road or water body.
    limits=Limits(c.lanes,c.barriers)
    import hillwood
    grove=hillwood.old_stock() if hillwood.KEY in c.groups else None
    # Resetting distance along a lane can shift a light post into the
    # rotated volleyball pitches. Derive reservations from the ground
    # meshes, including any future changes to the outer run-off area.
    if "ball_surfaces" in c.parts:
        import numpy as np
        from shapely import polygons
        from materials import MAT
        p,_=c.parts["ball_surfaces"]
        keep=np.isin(p.materials,[MAT[m] for m in ("rubber","turf","dirt","clay","runoff")])
        tri=np.asarray(p.vertices)[np.asarray(p.faces)[keep]]
        top=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]>1.e-8
        planes=tri[top,:,:2]
        if "nets_bed" in c.parts:
            g,_=c.parts["nets_bed"]
            surface=np.asarray(g.vertices)[np.asarray(g.faces)]
            mask=np.cross(surface[:,1]-surface[:,0],surface[:,2]-surface[:,0])[:,2]>1.e-8
            planes=np.vstack([planes,surface[mask,:,:2]])
        limits.court=STRtree(polygons(planes))
    removed=Counter()
    moved=Counter()
    used={}
    for name,(part,points) in list(c.parts.items()):
        group=part.group
        if group not in TESTED or not points:continue
        good=[]
        marked=group in {"grove","garden"}
        measured=court_planting.KEY in c.groups and marked
        fixed=courtshade.KEY in c.groups and marked
        avenue=lanshan_row.KEY in c.groups and group in {"grove","garden","copse"}
        paths=fieldgarden.KEY in c.groups and marked
        hillside=bays.KEY in c.groups and group in {"grove","garden","copse","bamboo"}
        screen=frontscreen.KEY in c.groups and group in {"grove","copse","garden"}
        shoulder=northeast.KEY in c.groups and group in STREET
        park=yu_lawn.KEY in c.groups and group in {"grove","copse","garden"}
        junction=bool(getattr(c,"avenue_road",None))
        island=star_lane.KEY in c.groups
        def replanted(x,y):
            return ((island and star_lane.replace(group,x,y)) or
                    (park and yu_lawn.within(x,y)) or
                    (junction and avenue_bays.renew(group,x,y)) or
                    (limits.quad and humanities.within(x,y)) or
                    (shoulder and northeast.renew(x,y)) or
                    (grove and group in ("grove","copse","bamboo","garden","lighting") and grove(x,y)) or
                    (limits.xiping and service_green.replace(x,y)) or
                    (limits.residence and rear_lane.replaces(x,y)) or
                    (limits.residence and (trail.clear(x,y) or glade.renew(x,y))) or
                    (limits.bath and bath.within(x,y)) or
                    (limits.seven and seven_rise.within(x,y)) or
                    (limits.yun and (yun_trees.within(x,y) or end_path.within(x,y))) or
                    (limits.gallery and vine_walk.renew(x,y)) or
                    (limits.clinic and -650.31<x<-566.422 and 57.96<y<114.317) or
                    (screen and frontscreen.replace(x,y)) or
                    (hillside and eight_lane.planted(x,y)) or
                    (measured and court_planting.replace(x,y)) or (fixed and courtshade.replace(x,y)) or
                    (paths and fieldgarden.replace(x,y)) or (avenue and lanshan_row.replace(x,y)))
        for q in points:
            if replanted(*q[:2]):
                removed[group]+=1
                continue
            # Replace all illustrative stock in the measured garden,
            # including the old loop of willows. Do not shift it into the road.
            if limits.minghu and -173.<q[0]<-17.65 and -384.75<q[1]<-320.:
                removed[group]+=1
                continue
            if not limits.conflict(group,name,q):
                good.append(q)
                continue
            x,y,z,angle,scale=q
            ok=False
            # Where the line is measured, prefer dropping an illustrative
            # sample over inventing another row across an intersection.
            if group in {"grove","lighting","bikes","walkers","garden"}:
                radii=(.65,1.34,2.45,3.25,4.81) if group!="bikes" else (.79,1.58,2.31)
                for r in radii:
                    for j in (0,4,2,6,1,5,3,7):
                        a=j*tau/8
                        u,v=x+r*cos(a),y+r*sin(a)
                        h=s.z(u,v)
                        if replanted(u,v):continue
                        if abs(h-s.z(x,y))>.41 or any(w.covers(Point(u,v)) for w in s.water):continue
                        if not s.boundary.contains(Point(u,v)):continue
                        trial=(round(u,4),round(v,4),round(h+z-s.z(x,y),4),angle,scale)
                        if limits.conflict(group,name,trial):continue
                        spacing={"grove":3.15,"lighting":.78,"bikes":.62,"walkers":.66,"garden":.79}[group]
                        if any(hypot(u-b[0],v-b[1])<spacing for b in used.get(group,[])+good+points):continue
                        ok=True;good.append(trial);moved[group]+=1
                        break
                    if ok:break
            if not ok:removed[group]+=1
        used.setdefault(group,[]).extend(good)
        if good:points[:]=good
        else:
            del c.parts[name]
            c.groups[group]["parts"].remove(name)
    # Keep readers and their bench together even when one was moved to
    # clear an aisle. Both use exactly the same local origin and yaw.
    if 'lighting_bench' in c.parts:
        benches=c.parts['lighting_bench'][1]
        for name,(part,points) in list(c.parts.items()):
            if not name.startswith('walkers_reader_'):continue
            x,y,z,a,scale=points[0]
            nearby=[q for q in benches if abs(q[3]-a)<.02 and hypot(q[0]-x,q[1]-y)<5.3]
            nearby=[q for q in nearby if not limits.conflict('walkers',name,q)]
            if nearby:
                points[0]=min(nearby,key=lambda q:hypot(q[0]-x,q[1]-y))
            else:
                del c.parts[name]
                c.groups['walkers']['parts'].remove(name)
                removed['walkers']+=1
    return dict(moved=dict(moved),omitted=dict(removed))

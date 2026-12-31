"""Independent reprojection of Pukou 16–24 and two circular entrances.

The calibrated 2-03, 2-06 and 2-17 camera centres stay fixed. Moving the
residences may not shift the cafeteria, the road or the reference grid.
x east, y north, z above Jinling Avenue, in metres. Camera second coordinate
is south. No source photograph is required to solve the numerical model.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import dining as d
from platform_fit import camera_matrix,project,backproject
from dining_fit import EYE
from yuhui_fit import Observation,station,fit

# Pixel dimensions for the working crops. 2-06 f/b start at y=4096
# on the 8448 cube. The east and west views of 3-04 start at y=512
# on a 4224 cube. The low views have 1056 sides before the crop.
N=(745.,745.*128/4224,745.)
B=(1394.,1394.*128/4224,1394.)
H=(128.*1076/1792,2176.*1076/1792,2176.*1076/1792)
UP=(697.,528.,697.)
BOTH=(528.,272.,528.)
DOWN=(528.,528.,528.)
NAMES=station("drone")+(
 "face18 y18 face19 y19 face22 y22 separation_s separation_e separation_w "
 "width depth eave18 eave19 eave22 turret top radius west_width line24 delta17 delta20 delta23 tip_s tip_e").split()
START=[-38.61,-128.478,11.49,-7.1,.06,.31,
       -1.85,-64.45,-1.61,63.8,-73.32,66.5,42.51,42.75,42.85,
       52.17,18.41,19.74,20.01,20.51,9.06,3.34,2.516,55.8,2.7,.29,.35,.49,-.645,-.615]
LOW=[-43.,-139.,8.2,-12.,-4.,-4.,
     -5.,-69.,-5.,58.,-79.,60.,38.,38.,38.,
     48.,15.,18.,18.,18.,6.,1.8,1.76,50.,-3.4,-1.8,-1.8,-1.8,-2.46,-2.46]
HIGH=[-34.,-119.,15.,-2.,4.,4.,
      2.,-59.,2.,69.,-68.,73.,47.,47.,47.,
      57.,21.,21.9,22.,22.6,11.99,4.4,3.72,62.,6.52,2.42,2.42,2.42,1.6,1.6]


def row(v,i):
    """x of the front eave corner, y centreline, clear eave height and
    direction toward the far end, indexed by the guide of September 2024."""
    if i<=18:g,s,j=0,1,i-18
    elif i<=21:g,s,j=1,1,i-19
    else:g,s,j=2,-1,i-22
    raised=v[25+g] if j else 0.
    return v[6+g*2]+(v[24] if i==24 else 0.),v[7+g*2]+j*v[12+g],v[17+g]+raised,s


def corner(v,i,k,end=False):
    x,y,h,s=row(v,i)
    return x+s*(v[23] if i>=22 else v[15])*end,y+k*v[16]*.5,h


def tangent(v,i,cam):
    """Appropriate silhouette of the circular stair, not its centre."""
    x,y,h,s=row(v,i)
    length,dh,r=v[20:23]
    c=np.array([x-s*(length-r),y])
    e=np.asarray(cam[:2])*[1,-1]
    delta=e-c
    dsq=delta@delta
    offsets=(np.array([delta[1],-delta[0]])*(r/dsq*np.sqrt(dsq-r*r)))
    a,b=c+delta*r*r/dsq+offsets,c+delta*r*r/dsq-offsets
    u=a if s*a[0]<s*b[0] else b
    return (*u,h+dh+(v[28] if i<=18 else v[29] if i<=21 else 0.))


def block(v):
    drone=v[:6]
    hs,he,hw,tip,cap,r,ww,offset=v[17:25]
    left=camera_matrix(d.EYE,"left",EYE)
    right=camera_matrix(d.EYE,"right",EYE)
    front=camera_matrix(d.AIR,"front",N)
    back=camera_matrix(d.AIR,"back",B)
    hill=camera_matrix(d.HILL,"floor",H)
    west,east=[camera_matrix(drone,face,UP) for face in ("left","right")]
    road=camera_matrix(drone,"back",BOTH)
    o=Observation()
    pt=o.points
    n=np.nan
    # Junction of eaves and external corner. Independent end window
    # pediments identify the same tower from ground level and above.
    for i,m,u,t,peak,w in (
        (18,right,(263,217),(414,207),(311,245),1.64),
        (19,left,(1140,194),(978,183),(1087,223),1.43)):
        a,b,h,s=row(v,i)
        pt(f"eye.{i}",m,[corner(v,i,1 if i==18 else -1),tangent(v,i,d.EYE)],
           [u,t],w)
        pt(f"eye.pediment.{i}",m,[(a,b+(r if i==18 else -r),h)], [peak],3.14,True)
    pt("air.north.eaves",front,[corner(v,i,-1,e) for i,e in
        [(19,0),(20,0),(21,0),(22,0),(23,0),(23,1),(24,0),(24,1)]],
        [(1286,324),(1048.5,181.5),(951.,127.),(262.4,291.2),
         (493.3,165.8),(86.,166.),(595.,118.4),(294,120)],3.04)
    pt("air.south.eaves",back,[corner(v,i,1,e) for i,e in
       [(18,0),(17,0),(17,1),(16,0),(16,1)]],
       [(667.3,497.1),(991.,304.),(305.,298.),(1138.,223.),(630.,220.)],4.81)
    pt("air.east.towers",front,[tangent(v,i,d.AIR) for i in (19,20,21)],
       [(1093.,227.),(956.,125.6),(904.,99.)],3.33)
    pt("air.west.towers",front,[tangent(v,i,d.AIR) for i in (22,23,24)],
       [(444.,188.),(583.,129.),(640.,94.)],3.16)
    pt("air.south.towers",back,[tangent(v,i,d.AIR) for i in (18,17,16)],
       [(940.,362.),(1133.,223.),(1219.,180.)],5.27)
    # Distinguish coping heights by series. Use the near corner where
    # the raised curved stair roof starts. Further eaves serve as checks.
    for id,m,first,duo,mode in (
        ("S",back,18,[(751.,370.),(1021.,224.),(1140.,182.)],d.AIR),
        ("E",front,19,[(1220.,236.),(1029.,126.),(953.,101.)],d.AIR),
        ("W",front,22,[(324.,194.),(511.,131.),(596.,98.)],d.AIR)):
        corners=[]
        for j in range(3):
            i=first+(-j if id=="S" else j)
            x,y,h,s=row(v,i)
            corners.append((x,y+(r if id=="S" else -r),tangent(v,i,mode)[2]))
        pt("air."+id+".cap",m,corners,duo,4.14)
    for i,m,u in [(18,right,(309.,200.)),(19,left,(1087.,176.))]:
        x,y,h,s=row(v,i)
        pt("eye.cap."+str(i),m,[(x,y+(r if i==18 else -r),tangent(v,i,d.EYE)[2])],[u],2.15)
    # 2-17_d. Opposite corners of the tiled field, plus the curved cap.
    pt("hill.south.roofs",hill,[corner(v,i,k,e) for i,k,e in
       [(18,-1,1),(18,-1,0),(18,1,0),(17,1,1),(17,1,0),(17,-1,1)]],
       [(251,592),(817,320),(910,516),(125,327),(688,55),(42,n)],4.43)
    # The high oblique view sees the full curve. The extreme in plan
    # is not a tangent of a vertical wall in a near-ground view.
    x,y,h,s=row(v,18)
    ring=backproject(d.HILL,"floor",H,[(959,328),(986,341),(983,365),(968,378)],2,h+cap+v[28])
    o.add("hill.south.crown",np.hypot(ring[:,0]-(x-tip+r),ring[:,1]-y)-r,.375,True)
    # Adjacent inward faces of the open courtyard. Height of a white
    # fascia included in the uncertainty, not in the wall height.
    for name,m,a,edges,far,apex,top in (
        ("west",west,23,[(499.,345.),(1083.,320.)],[(686.,455.),(891.,453.)],
         [(353.,351.),(1282.,309.)],(135.,187.)),
        ("east",east,21,[(579.,381.),(1044.,370.)],[(706.,459.),(893.,456.)],
         [(458.,380.),(1200.,358.)],(312.,265.))):
        pair=[(23,1),(24,-1)] if name=="west" else [(21,-1),(20,1)]
        pt(name+".front",m,[corner(v,i,k) for i,k in pair],edges,3.31)
        pt(name+".far",m,[corner(v,i,k,True) for i,k in pair],far,4.83)
        pt(name+".drum",m,[tangent(v,a,drone)],[top],4.51)
        heights=[]
        for i,k in pair:
            x,y,h,s=row(v,i)
            heights.append((x,y+k*r,h-.039))
        pt(name+".balcony",m,heights,apex,4.42)
    pt("back.towers",road,[tangent(v,i,drone) for i in (19,22)],
       [(371,182),(788.,158.)],4.41)
    # Local lane directions from 3-04_d, without assuming that a drawn
    # stripe coincides with a traffic-lane surface or the road centre.
    data=backproject(drone,"floor",DOWN,
        [(542,0),(516,200),(407,195),(1033,275),(340,708),(998,797),
         (1002,0),(959,317),(374,531),(1010,590),(575,220),(503,730)],2,0.)
    o.add("down.parallel",[data[i,k]-data[i+1,k] for i,k in
              [(0,0),(2,1),(4,1),(6,0),(10,0)]],.038)
    o.add("down.road",[(data[8,0]+data[9,0])/2+35.97,
                        data[9,0]-data[8,0]-14.39],[.38,.48])
    o.add("bay.pitch",[v[12]-v[13],v[13]-v[14]],.73)
    o.add("levels",[he-hs,hw-he-.35,hs-19.66,cap-3.35],[.33,.35,.453,.239])
    o.add("circle",[r-2.485],.49)
    o.add("caps",[v[28]-v[29],v[28],v[29]],[.35,.765,.765])
    o.add("envelope.steps",v[25:28],.635)
    o.add("width",[ww-55.],2.5)
    o.add("offset",[offset-2.15],1.79)
    return o

# Left / right crops of 3-04 and front / back crops of 3-02. In the
# close shots, pixel origins can be far outside the cropped photograph.
W=(604*1180/1620,-421*1180/1620,2112*1180/1620)
E=(532*1180/1610,-362*1180/1610,2112*1180/1610)
LIP_W=(640*820/2560,-1920*820/2560,4224*820/2560)
LIP_E=(640*820/2560,-896*820/2560,4224*820/2560)
ROAD=(-203.,265.,1015.)
CENTRE_SLICES=[
    [(245,[99.,121.4,145.4,169.8,194.4,220.4,246.3,272.9,299.2]),
     (366,[111.8,135.2,158.2,182.6,206.9,233.2,260.1,286.4,312.9]),
     (465,[111.8,135.2,158.6,183.2,207.9,234.5,261.7,289.2,316.1]),
     (575,[97.4,122.,146.4,171.4,197.3,223.9,251.1,279.6,308.1])],
    [(307,[238.3,252.1,266.2,280.3,294.7,310.7]),
     (435,[251.8,266.2,280.3,294.,308.5,323.8]),
     (547,[248.6,263.3,277.7,291.8,306.9,322.9])]]
GROUND_SLICES=[
    [(374,[389.,396.9,405.2,413.1,421.9,431.,440.1,448.8,457.5]),
     (485,[385.8,396.9,405.6,414.3,423.,432.6,442.1,451.6,460.3]),
     (628,[387.4,396.1,404.8,414.3,423.4,433.8,444.1,454.,463.5])],
    [(348,[376.3,383.8,391.3,399.3,407.2,416.7]),
     (517,[372.7,382.2,390.1,398.9,407.6,417.5]),
     (663,[369.1,378.6,387.8,396.5,406.,416.3])]]
HEADS=station("walk")+(
    "west_x west_y east_x east_y canopy posts glazing spread wide step "
    "going rise_w rise_e roof_w roof_e plinth door angle grade_w grade_e").split()
DOORS=[-36.7,-128.,1.61,-123.7,-.81,-.44,
       -70.,128.5,-3.21,128.7,6.53,5.886,5.262,17.,52.,8.55,
       .355,.158,.161,4.23,4.23,.873,1.065,34.,.45,.45]
MIN_D=[-41.,-134.,.736,-132.,-7.,-4.,
       -75.,123.,-8.,123.,5.,4.12,3.75,10.,37.,6.1,
       .233,.122,.123,3.1,3.1,.48,.74,23.,-.275,-.275]
MAX_D=[-31.,-123.,1.96,-117.,6.,4.,
       -63.,134.,1.,134.,8.63,7.84,6.72,24.,64.,11.2,
       .43,.19,.19,5.1,5.1,1.33,1.29,44.,.86,.86]


def circle(m,x,y,h,r,side,u):
    """Pixel ordinate of the outer arc, intersecting each given column u.

    The plane projecting onto u cuts the circle in a pair of points.
    Keep the one facing the street. This measures the projected curve
    without taking post centres for tangent points of a coping.
    """
    u=np.asarray(u)
    a=m[0]-u[...,None]*m[2]
    dx,dy=a[...,0],a[...,1]
    c=dx*x+dy*y+a[...,2]*h+a[...,3]
    length=dx**2+dy**2
    t=c/length
    disc=np.sqrt(np.maximum(0.,r*r/length-t*t))
    f=disc*np.where(dy*side>0,-1.,1.)
    ax=x-dx*t-dy*f
    ay=y-dy*t+dx*f
    return project(m,np.stack((ax,ay,np.broadcast_to(h,ax.shape)),axis=-1))[...,1]


def arcs(v,dims,grid=True):
    drone=v[:6]
    eye=dims[:6]
    (xw,yw,xe,ye,roof,r,glass,small,wide,top,go,rw,re,hw,he,lip,gate,arc,zw,ze)=dims[6:]
    out=Observation()
    pt,add=out.points,out.add
    n=np.nan
    angles=np.deg2rad([-wide,-small,small,wide])
    for j,(name,x,y,side,m,high,stairs,floor,count,rise,height,columns,frame,cap,ends,front,hinges,
           crown) in enumerate([
        ("W",xw,yw,1,"left",W,LIP_W,"front",9,rw,hw,
        [(325,349),(477,421),(733,441),(902,378)],
        [(545,405),(607,406),(668,408)],
        [(246,65),(995,88)],[(311,450),(921,489)],
        [(266,n),(378,246),(578,246),(730,n)],
        [(430,244),(472,245),(522,246)],
        [(252,83),(365,65),(503,51),(665,43),(762,44)]),
        ("E",xe,ye,-1,"right",E,LIP_E,"back",6,re,he,
        [(413,251),(541,295),(715,304),(849,275)],
        [(585,282),(629,282),(674,282)],
        [(343,38),(925,58)],[(395,308),(869,332)],
        [(294,228),(415,230),(604,227),(768,221)],
        [(471,228),(517,228),(558,226)],
        [(281,70),(396,51),(515,36),(650,23),(770,16)])]):
        a=camera_matrix(drone,m,high)
        b=camera_matrix(drone,m,stairs)
        c=camera_matrix(eye,floor,ROAD)
        z=rise*count+dims[24+j]
        def points(angles,d,h):
            return [(x+side*d*np.cos(theta),y+side*d*np.sin(theta),h) for theta in angles]
        def rr(m,p,h,radius):
            u,w=np.array(p,float).T
            return circle(m,x,y,h,radius,side,u)-w
        pt(name+".pillars",a,points(angles,r,z),columns,3.6)
        pt(name+".doors",a,[(x+side*glass,y+side*i*gate,z) for i in (-1,0,1)],frame,2.6)
        pt(name+".canopy",a,points([-.5*np.pi,.5*np.pi],roof,z+height),cap,4.37)
        pt(name+".edges",a,points(np.deg2rad([-arc,arc]),top,z),ends,4.7)
        pt(name+".ground.pillars",c,points(angles,r,z),front,5.6)
        pt(name+".ground.doors",c,[(x+side*glass,y+side*i*gate,z) for i in (-1,0,1)],hinges,3.61)
        add(name+".ground.crown",rr(c,crown,z+height,roof),2.)
        for t,(cam,slices,margin,offset) in enumerate(((b,CENTRE_SLICES[j],1.39,0.),
                                                        (c,GROUND_SLICES[j],1.04,141.))):
            u,w=zip(*slices)
            h=np.arange(count)
            difference=circle(cam,x,y,z-h*rise,top+h*go,side,np.array(u)[:,None])-np.array(w)+offset
            tag=name+(".ground.noses" if t else ".noses")
            add(tag,difference[1:],margin)
            add(tag+".outside",difference[0],margin,True)
        if not j:
            edge=[(331,142),(445,168),(556,181),(617,184),(707,183),(845,169),(935,147)]
            low=[(294,190),(475,247),(611,260),(810,250),(938,213)]
        else:
            edge=[(371,67),(501,101),(638,112),(747,110),(854,98),(901,84)]
            low=[(411,135),(545,162),(632,170),(741,168),(864,148)]
        add(name+".coping",rr(a,edge,z+height,roof),3.99)
        add(name+".soffit",rr(a,low,z+height-lip,roof-.17),6.4)
    add("bases",[rw-re,hw-he],[.008,.074])
    add("walk.height",[eye[2]-1.443],.259)
    add("grade",[zw-ze],.18)
    # Two pairs of road drains tie the common datum to 3-02. Recover
    # ground-camera height independently of the elevated entrances.
    for side,px,centres in (("front",[(374,531),(377,503)],[(1072,782),(1157,791)]),
                            ("back",[(1014,575),(1010,603)],[(981,748),(1054,757)])):
        a=backproject(drone,"floor",DOWN,px,2,0.)
        pt("drain."+side,camera_matrix(eye,side,(640.,640.,640.)),a,centres,6.8)
    add("risers",[rw-.157,re-.157,go-.349],[.011,.011,.024])
    add("column.plot",[small-18.,wide-54.,gate-1.,arc-31.],[1.3,2.7,.12,3.7])
    if grid:
        add("grid.x",[xw-v[10]-1.3,xe-v[8]+1.3],1.6)
        add("grid.y",[yw-v[11]-1.5*v[14],ye-v[9]-1.5*v[13]],1.21)
    return out

# Independent winter check from 2-20. Solve this camera only, then
# inspect the northern end blocks without changing the courtyard fit.
LONG=(1320./18,1320./18,1320.*17/18)
DISTANT=[-34.,258.,73.,-22.8,-.35,.28]
DL=[-78.,180.,35.,-32.,-8.,-9.]
DH=[15.,370.,146.,-14.,8.,9.]


def avenue(t,v):
    o=Observation()
    m=camera_matrix(t,"front",LONG)
    def e(i,side=-1):
        return [corner(v,i,side),corner(v,i,side,True)]
    o.points("south.near",m,e(18)+[corner(v,17,-1)],
             [(824,469),(1234,511),(880,563)],3.03)
    o.points("south.crown",m,[tangent(v,i,t) for i in (17,18)],
             [(792,500),(759,425)],3.65)
    def crop(q):
        return (np.array(q)*702/1090+[935,381])*1320/1843
    for label,p,q in [
        ("side",[(x,y,d.SIDE_Z) for x in (d.SIDE_X,d.SIDE_END) for y in (-d.SIDE_Y,d.SIDE_Y)],
         [(383,305),(286,154),(905,357),(685,190)]),
        ("front",[(d.LATTICE,y,d.CROWN) for y in (-d.GRILLE,d.GRILLE)],
         [(194,266),(152,164)]),
        ("room",[(x,y,d.CAB_TOP) for x in (d.CABIN,9.041) for y in (-d.CAB_HALF,d.CAB_HALF)],
         [(229,235),(199,176),(371,245),(319,186)])]:
        o.points("roof."+label,m,p,crop(q),2.8)
    o.points("utility",m,[(d.BACK_X,-d.BACK_Y,d.BACK_Z)],[crop([(951,284)])[0]],4.,True)
    o.points("near.wings",m,e(19)+e(22),[(744,322),(988,337),(471,300),(286,286)],2.9)
    o.points("far.wings",m,e(20)+e(21)+e(23)+e(24),
             [(727,294),(944,305),(716,269),(906,279),(485,272),(316,264),(496,252),(343,247)],3.,True)
    o.points("drums",m,[tangent(v,i,t) for i in (19,20,21,22,23,24)],
             [(705,296),(692,273),(686,257),(504,270),(516,254),(527,238)],3.,True)
    return o


END_NAMES="east south length depth eave summit slot drop bias fall".split()
END_SEED=[-55.,188.,64.,17.8,20.1,22.35,2.4,.21,.1,.3]


def endhouse(p,drone,winter):
    """The wing behind No. 24 has neither a drum nor an open end balcony.
    Use the paired ridges at its east end. Leave 2-06 out as a check.
    The pixel systems are unscaled 512-pixel tiles with crop offsets.
    """
    x,y,l,w,h,top,split,lower,bias,fall=p
    a=y+w*.5-split*.5+bias
    b=a+split
    pts=[(x,y,h),(x,a,top),(x,b,top-lower),(x,y+w,h-fall),
         (x-l,a,top),(x-l,y,h)]
    side=camera_matrix(drone,"front",(1204.,762.,4224.))
    over=camera_matrix(d.AIR,"front",(788.,-222.,4224.))
    long=camera_matrix(winter,"front",(-669.,-299.,4352.))
    o=Observation()
    o.points("3-04",side,pts[:4],[(292.,233.),(467.,137.),(519.,207.),(621.,345.)],4.3)
    o.points("2-06",over,pts[:4],
             [(354.,202.),(385.,117.),(np.nan,np.nan),(411.,162.)],3.1,True)
    o.points("2-06w",over,pts[4:5],[(-1038.,119.)],4.3,True)
    o.points("2-20",long,pts[:2]+pts[4:5],[(924.,298.),(924.,263.),(334.,231.)],8.1)
    o.add("prior",np.array(p)-END_SEED,[5.,7.,4.,2.1,1.8,1.5,1.,.88,.91,.68])
    return o


def solve():
    a,_=fit(block,NAMES,START,LOW,HIGH)
    b,_=fit(lambda u:arcs(a,u),HEADS,DOORS,MIN_D,MAX_D)
    n=len(NAMES)
    def joined(t):
        v,u=t[:n],t[n:]
        obs=block(v)
        obs.items.update(arcs(v,u).items)
        return obs
    params,bundle=fit(joined,NAMES+HEADS,np.r_[a,b],LOW+MIN_D,HIGH+MAX_D)
    v,u=params[:n],params[n:]
    t,check=fit(lambda p:avenue(p,v),station("winter"),DISTANT,DL,DH)
    # Compare to the values consumed by both the geometry and the viewer.
    import residence as c
    np.testing.assert_allclose(np.r_[v[:6],u[:6],t],np.r_[c.DRONE,c.GRADE,c.WINTER],atol=.0001)
    end,roof=fit(lambda z:endhouse(z,v[:6],t),END_NAMES,END_SEED,
                 [-77,168,53,12,17,20,1,-1,-3,-2],[-49,208,75,23,24,27,5,2,3,2])
    np.testing.assert_allclose(end,c.END25,atol=.0001)
    grid={}
    for i in range(16,25):
        line=[*row(v,i),tangent(v,i,d.AIR)[2],v[23 if i>=22 else 15],v[16]]
        np.testing.assert_allclose(line,c.survey_wing(i),atol=.0001)
        grid[i]=np.round(line,6).tolist()
    np.testing.assert_allclose(np.r_[v[20],v[22],u[6:]],
        [c.TIP,c.RADIUS,*c.W,*c.E,c.CANOPY,c.POSTS,c.GLASS,c.SPREAD,c.WIDE,
         c.HEAD,c.GO,c.RISE_W,c.RISE_E,c.CAP_W,c.CAP_E,c.LIP,c.DOOR,c.ARC,c.GRADE_W,c.GRADE_E],
        atol=.0001)
    portals={i:c.survey_portal(i) for i in c.PAIRS}
    return dict(bundle=bundle,independent=check,endhouse=roof,
        wing_columns=["front_x","north","eave","sign","crown","length","depth"],
        wings=grid,door_columns=["centre_x","north","outward","count","rise","grade","height"],
        portals=portals,transferred_portals=[16,17,19,22])


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("output",type=Path)
    opts=arg.parse_args()
    result=solve()
    with opts.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,allow_nan=False,indent=2)
        f.write("\n")
    for tag in ("bundle","independent","endhouse"):
        print(tag,result[tag]["cost"])
        for k,x in result[tag]["observations"].items():
            if x["held"]:print(k,x)

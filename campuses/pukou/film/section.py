"""Fixed views corresponding to independent Pukou photographs and VR faces.

No photographic assets are required or embedded. A 'back' view preserves
the same cube's pitch and roll. Never silently fit it as a separate pose.
"""
from pathlib import Path
from math import sin,cos,radians
import argparse
import sys
import json

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"survey")]
from align import write_cases
from forecourt import PHOTO,VANTAGE
from aster import LAWN,DRONE,AVENUE,EAST,X,Y,Z,COLLAR
import vault
import fields
import siyuan
import plaza
import yu
import dining
import east_grid
import residence
import xiping
import minghu
import atelier
import orchard
import century
import lawn
import twin
import laneway
import gables
import lixing
import upper
import fieldgarden


def pose(key,camera,back=False,width=640):
    x,south,z,h,p,r,*f=camera
    u,v=radians(h),radians(p)
    eye=(x,-south,z)
    forward=(cos(v)*sin(u),cos(v)*cos(u),sin(v))
    signed=-1 if back else 1
    aim=[x+signed*35*d for x,d in zip(eye,forward)]
    lens=(f[0] if f else width*.5)*36/width
    return (key,key,eye,aim,lens),signed*radians(r)


def court_eye():
    # Register the camera with the surface of the sloping approach.
    import banks
    x,s,z,*angles=vault.campus(vault.EYE)
    return x,s,z+banks.drop(-s),*angles


def cube_pose(key,eye,axis,right,sky):
    from math import atan2
    import numpy as np
    base=np.cross(axis,[0.,0.,1.])
    if np.linalg.norm(base)<.001:raise ValueError("nadir needs a different up vector")
    base/=np.linalg.norm(base)
    vertical=np.cross(base,axis)
    r=atan2(float(right@vertical),float(right@base))
    np.testing.assert_allclose(vertical*cos(r)-base*sin(r),sky,atol=1e-7)
    return (key,key,tuple(eye),tuple(eye+axis*50.),18.),r


def sports():
    # The historic P21 fit remains in fields_fit. All the fieldhouse
    # comparisons below now use the shared P32/P33 cube centres.
    return (east_views("3-05",upper.WEST,("dd","ff"),None)
            +east_views("3",gables.GYM,("rr",),None))


def toward(key,camera,height,lens):
    x,south,z,*angles=camera
    return ((key,key,(x,-south,z),vault.place(vault.X,vault.Y,vault.Z+height),lens),0.)


def books(name,camera):
    from fields_fit import axes
    station=siyuan.campus(camera)
    e,r,f,u=axes(station,False)
    return [pose(name+"_f",station),cube_pose(name+"_l",e,-r,f,u)]


def roof():
    from fields_fit import axes
    e,r,f,u=axes(fields.MUSIC,False)
    return [pose("3-12_r",siyuan.campus(siyuan.DORM)),pose("3-05_b",fields.MUSIC,True),
            cube_pose("3-05_d",e,-u,r,f),cube_pose("3-05_r",e,r,-f,u)]


def plaza_views(prefix,camera,faces):
    from fields_fit import axes
    e,r,f,u=axes(plaza.campus(camera),False)
    directions={"w":(f,r,u),"n":(r,-f,u),"e":(-f,-r,u),"s":(-r,f,u),
                "d":(-u,-f,r)}
    return [cube_pose(prefix+"_"+letter,e,*directions[face]) for letter,face in faces]


def east_views(prefix,camera,faces,frame=yu):
    from fields_fit import axes
    e,r,f,u=axes(frame.campus(camera) if frame else camera,False)
    d={"f":(f,r,u),"r":(r,-f,u),"b":(-f,-r,u),"l":(-r,f,u),"d":(-u,r,f),"u":(u,r,-f)}
    return [cube_pose(prefix+"_"+name,e,*d[k]) for name,k in faces]


def west_street():
    rig=east_views("2-10",laneway.JUNCTION,("ll","ff","bb","rr"),None)
    for key,(x,y,z,*_),aim,lens in (
            ("2-17_l",dining.campus(dining.HILL),(-353.,-143.,7.53),104.),
            ("2-08_l",century.COMMERCIAL,(-360.,-140.,7.131),34.765),
            ("2_f",orchard.GARDEN,(-359.,-130.,6.657),39.539)):
        rig.append(((key,key,(x,-y,z),aim,lens),0.))
    return rig


def service_yard():
    # Increasing the focal length at each *existing* station brings a
    # small group at the edge of the cube into view. Preserve the eye.
    return [((name,name,(x,-south,z),centre,lens),0.) for name,(x,south,z,*_),centre,lens in (
            ("2-17_l",dining.campus(dining.HILL),(-323.,-166.,10.3),87.4),
            ("2_d",orchard.GARDEN,(-333.,-171.,7.1),31.3),
            ("2-04_f",orchard.ORCHARD,(-319.,-172.,11.),37.8),
            ("2-08_b",century.COMMERCIAL,(-322.,-179.,9.1),33.74))]


def inner_garden():
    # The first two use existing VR stations, with tighter framing.
    # The free-walk screenshot stopped near (0.42, 19.56) on the landing.
    t=twin
    x,y,z=t.EYE[:3]
    a,b,h=century.COMMERCIAL[:3]
    return [((key,label,eye,target,f),0.) for key,label,eye,target,f in [
        ("2-02_f","由街面看左右树干",(x,-y,z),t.station(0.,16.28,8.283),92.8),
        ("2-08_d","由双亭园上空看采光院",(a,-b,h),t.station(0.,26.5,7.24),88.219),
        ("half","实走转角",t.station(.424,19.56,t.MID+1.66),t.station(.729,32.,11.855),23.),
        ("inside","转角平视",t.station(.36,19.387,t.MID+1.66),t.station(0.,31.51,9.423),24.761),
        ("back","内院向门厅",t.station(.574,32.41,t.DECK+1.66),t.station(.026,15.121,9.647),23.32),
        ("porch","回望两侧门窗",t.station(4.727,16.22,t.UPPER+1.66),t.station(.016,30.31,8.863),21.177)]]


SECTIONS={
    "palms":((1408,1408),east_views("3-06",upper.DRIVE,("rr",),None)+
             east_views("3-01",lixing.EYE,("bb","ll","rr"),None)+
             east_views("3-13",upper.AIR,("ff","dd"),None)+
             east_views("3-05",upper.WEST,("ll",),None)+
             east_views("2-17",gables.BAMBOO,("bb",),None)),
    "upper":((1120,1120),east_views("3-13",upper.AIR,("ff","dd"),None)+
             east_views("3-05",upper.WEST,("ll",),None)+
             east_views("3-06",upper.DRIVE,("ff","rr","ll","bb"),None)+
             east_views("3-01",lixing.EYE,("bb",),None)+
             east_views("2-17",gables.BAMBOO,("bb",),None)+
             east_views("3-12",gables.WINTER,("ll",),None)),
    "lixing":((1056,1056),east_views("3-01",lixing.EYE,("ff","ll","rr","bb"),None)),
    "gables":((1256,1256),east_views("3-12",gables.WINTER,("dd","ll","ff","rr","bb"),None)),
    "northtiles":((1200,1200),east_views("3",gables.GYM,("bb","ll","dd"),None)+
                  east_views("3-11",gables.COURTS,("bb","dd"),None)+
                  east_views("3-05",fields.MUSIC,("bb","ll"),None)),
    "southtiles":((1120,1120),east_views("2-08",gables.LANE,("ff","ll","rr"),None)+
                  east_views("2",gables.HILLTOP,("ff",),None)+
                  east_views("2-17",gables.BAMBOO,("bb",),None)+
                  east_views("2-07",gables.OCTAGON,("ff",),None)),
    "inner":((992,558),inner_garden()),
    "laneway":((1152,1152),west_street()),
    "backcourt":((1216,684),service_yard()),
    "shuang":((1152,1152),east_views("2-02",twin.EYE,("ff","ll","rr","bb","dd"),None)),
    "commercial":((1408,1408),east_views("2-08",century.COMMERCIAL,("dd",),None)+
                                east_views("2",orchard.GARDEN,("dd","rr"),None)),
    "kongzi":((896,896),east_views("2-14",orchard.KONGZI,("ff","ll","bb","rr","dd"),None)),
    "meadow":((1120,1120),east_views("2-04",orchard.MEADOW,("ff","dd","bb","rr","ll"),None)+
                             east_views("2",orchard.GARDEN,("dd",),None)),
    "hillroads":((1408,1408),east_views("2-09",century.JUNCTION,("ff","bb"),None)+
                               east_views("2-08",century.COMMERCIAL,("bb","dd"),None)+
                               east_views("2-04",orchard.ORCHARD,("dd",),None)),
    "twostairs":((1376,774),[
        (("street","路口向亭",(-337.089133,-195.885061,8.800278),(-298,-228,13.44),43.),0.),
        (("slope","双亭园向坡地",(-307.555052,-127.622489,51.558311),(-296,-209,10.3),58.),0.)]),
    "century":((1232,1232),east_views("2-09",century.ROAD,("ff",),None)+
                          east_views("2-04",orchard.ORCHARD,("rr",),None)+
                          east_views("2",orchard.GARDEN,("rr",),None)),
    "pavilions":((1120,630),century.views()),
    "pavilion2012":((1200,800),[pose("xqfj2012",lawn.ARCHIVE,width=799)]),
    "orchard":((1248,1248),east_views("2-04",orchard.ORCHARD,("ll","ff"),None)+
                          east_views("2",orchard.GARDEN,("ll","bb","dd"),None)),
    "orchardcheck":((1344,1344),east_views("2-17",dining.HILL,("dd","ll"),dining)+
                           east_views("2-20",residence.WINTER,("rr",),dining)),
    "atelier":((1216,684),[(v,0.) for v in atelier.views()]),
    "artsky":((1280,1280),[pose("2-04_b",atelier.AIR,True)]),
    "minghu":((1312,1312),east_views("1-10",minghu.FLIGHT,("ff","ll","rr","bb","dd"),None)),
    "mingwing":((2208,2208),plaza_views("1-11",plaza.AIR,("lw",))),
    "mingcheck":((1376,1376),plaza_views("1-11",plaza.AIR,("bs",))+
                             plaza_views("1",plaza.AXIS,("bs",))+
                             east_views("1-07",yu.HILL,("bb",))+
                             east_views("1-05",yu.PARK,("ll",))),
    "xinghu":((1824,1824),east_views("2-20",residence.WINTER,("rr","dd"),dining)+
                          east_views("2-17",dining.HILL,("ff",),dining)),
    "southwest":((1600,1600),east_views("2-16",xiping.STREET,("ff","ll","rr","bb"),dining)),
    "westentry":((1632,1632),east_views("2-20",residence.WINTER,("dd",),dining)),
    "xiping":((1744,1744),east_views("2-20",residence.WINTER,("ff",),dining)),
    "westyard":((1200,1200),east_views("2-06",dining.AIR,("bb","ll"),dining)+
                           east_views("2-17",dining.HILL,("ff","rr"),dining)),
    "westroad":((1024,1024),east_views("2-03",dining.EYE,("rr","bb"),dining)),
    "terraces":((1056,1056),east_views("3-04",east_grid.LIFTED,("ll","rr","dd","ff","bb"),dining)),
    "rounddoors":((1280,1280),east_views("3-02",east_grid.LOW,("ff","bb","ll","rr"),dining)),
    "avenuewest":((1088,1088),east_views("2-20",residence.WINTER,("ff","dd"),dining)),
    "dining":((1408,1408),east_views("2-03",dining.meal_camera(dining.EYE),("ff","ll","rr","bb"),None)),
    "jinling":((1056,1056),east_views("2-06",dining.meal_camera(dining.AIR),("rr","dd","ff","bb","ll"),None)),
    "bamboo":((1088,1088),east_views("2-17",dining.HILL,("dd","bb","ff"),dining)),
    "yuhui":((1312,1312),east_views("1-04",yu.ROAD,("fb","bf","lr","rl"))),
    "atrium":((1056,1056),east_views("1-06",yu.SKY,("dd","ff","bb","ll","rr"))),
    "laboratory":((1280,1280),east_views("1-23",yu.LAB,("ff","bb","ll","rr"))),
    "ring":((1056,1056),east_views("1-05",yu.PARK,("ff",))+
            east_views("1-07",yu.HILL,("bb","ll"))+[pose("1-08_b",AVENUE,True)]),
    "platform":((1280,1280),plaza_views("1-15",plaza.EYE,("fw","rn","be"))),
    "flag":((1056,1056),plaza_views("1-11",plaza.AIR,("lw","dd","fn","bs","re"))),
    "crossing":((1312,1312),plaza_views("1",plaza.AXIS,("lw","fn","bs","re","dd"))),
    "courtyard":((1280,1280),plaza_views("1-02",plaza.YARD,("fw","be","ls","rn"))),
    "books":((1216,1216),books("1-19",siyuan.STREET)),
    "reading":((1680,1680),books("1-09",siyuan.AIR)),
    "spine":((1280,1280),roof()),
    "fields":((1024,1024),sports()),
    "gymfront":((640,640),east_views("3-03",court_eye(),("ff",),None)),
    "gymroad":((640,640),east_views("3-03",court_eye(),("ll","ff","rr","bb"),None)),
    "gymverge":((640,640),east_views("3-03",fieldgarden.EYE,("ll","ff","rr","bb"),None)),
    "gymroof":((1024,1024),east_views("3",gables.GYM,("ff","dd"),None)),
    "rink":((1280,720),[toward("3-03",court_eye(),10.5,40.),
                        toward("3",gables.GYM,13.,48.)]),
    "hall":((640,640),[pose("1-18_f",VANTAGE),pose("1-18_b",VANTAGE,True)]),
    "terrace":((1280,720),[pose("NJU421611",PHOTO,width=1280)]),
    "star":((640,640),[pose("1-03_f",LAWN),pose("1-03_b",LAWN,True)]),
    "high":((1024,1024),[pose("1-08_f",AVENUE),pose("1-07_l",EAST)]),
    "sculpture":((1280,720),[pose("NJU421451",DRONE,width=1280)]),
    # Two closer framing checks. These are model views, not recovered photos.
    "close":((1280,720),[
        (("south","草坪南望点向北",(LAWN[0],-LAWN[1],LAWN[2]),(X,Y,Z+COLLAR),49.),0.),
        (("north","会堂台阶方向",(X+2.3,Y+29.7,Z+1.73),(X,Y,Z+COLLAR),34.),0.)])
}


def write(source,out,key,compact=False):
    size,views=SECTIONS[key]
    out.mkdir(parents=True,exist_ok=False)
    rig,roll=zip(*views)
    write_cases(source,out/("rig.pkv" if compact else "rig.pk4"),rig,roll,compact=compact)
    (out/"rig.json").write_text(json.dumps(dict(size=size,cameras=rig,roll_radians=roll),
                                         indent=2,ensure_ascii=False))
    print(*size,len(rig))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("source",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("name",choices=SECTIONS)
    ap.add_argument("--compact",action="store_true")
    opt=ap.parse_args()
    write(opt.source,opt.out,opt.name,opt.compact)

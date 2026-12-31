"""Render fixed sensor windows for checking details against the campus VR.

All coordinates come from the current Pukou survey. No photographs are
loaded. VR raster dimensions are pixels of a square 90 degree face.
photo1280 uses a calibrated 16:9 photograph (focal length at width 1280).
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import sys
import subprocess

from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
from section import court_eye,east_views,gables,lixing,upper,write_cases,pose as photo_pose
import fieldgarden
import octagon
import lion_site
import gate_house
import clinic
import bath
import seven
import seven_rise
import yun
import end_house
import wood_pole
import hillwood
import twin
import lecture_site as hall
import plaza
import avenue_register
import jinling_green
import service_green
import rear
import glade
import vine_walk
import refectory_east
import crown
import northeast
import meridian
import star_lane
import humanities
import avenue_cross

# Label, station, face, pose, full width, x, y, width, height
WINDOWS={
    **avenue_cross.windows(),
    **humanities.windows(),
    **star_lane.windows(),
    **meridian.windows(),
    **avenue_register.windows(),
    **jinling_green.windows(),
    **service_green.windows(),
    **rear.windows(),
    **glade.windows(),
    **vine_walk.windows(),
    **vine_walk.service_windows(),
    **refectory_east.windows(),
    **crown.windows(),
    **northeast.windows(),
    **gate_house.windows(),
    **clinic.windows(),
    **bath.windows(),
    **seven.windows(),
    **seven_rise.windows(),
    **yun.windows(),
    **end_house.windows(),
    **wood_pole.windows(),
    **hillwood.windows(),
    # 3-11 left. Average stair width on the source is below 150 px.
    "woodFlight":("3-11","l",gables.COURTS,5309,395,3458,907,1188),
    "woodLanding":("3-11","l",gables.COURTS,5658,0,4817,1242,804),
    "woodLamp":("3-11","l",gables.COURTS,6441,1189,3854,932,821),
    "woodJoin":("3-11","l",gables.COURTS,3830,0,2491,1117,1090),
    # Photo 198-2, front face of a fitted pinhole. Half the source size.
    "teachingEast":("198-2","f",plaza.campus((93.672364,123.831117,19.030741,-24.168032,
                        -5.003301,-1.56245)),1792,377,525,1038,742),
    "teachingNorth":("1-11","r",plaza.campus(plaza.AIR),2112,157,1042,1880,1000),
    "teachingLane":("1-11","b",plaza.campus(plaza.AIR),2112,0,1280,1280,768),
    "teachingRoof":("1-11","r",plaza.campus(plaza.AIR),2112,1280,1280,832,768),
    **{"aud"+k.upper():("1-22",k,hall.camera(),640,0,0,640,640) for k in "frblud"},
    **{"old109"+k.upper():("1-22",k,hall.legacy(),640,0,0,640,640) for k in "frblud"},
    "octReturn":("209-1","f",octagon.STATION,2240,696,817,848,606),
    "octAir":("2-07","d",octagon.AIR,2112,804,731,1072,1144),
    "octSite":("2-07","d",octagon.AIR,2112,768,256,1344,1792),
    "xingzhi":("2-07","d",octagon.AIR,2112,0,0,1280,2112),
    "stoneField":("2-01","f",lion_site.CAM,2560,512,768,1536,1024),
    "stonePlate":("2-01","f",lion_site.CAM,5120,1536,2048,1536,832),
    "stoneLeft":("2-01","l",lion_site.CAM,2560,1152,896,1408,784),
    "stoneAir":("2-07","d",octagon.AIR,4224,1024,0,1664,896),
    "noticeLine":("2-01","l",lion_site.CAM,2560,0,768,1280,768),
    "noticeEnd":("2-01","b",lion_site.CAM,2560,1280,768,1280,768),
    "noticeAir":("2-07","d",octagon.AIR,4224,0,256,2048,1024),
    "turnRoad":("2-01","l",lion_site.CAM,2560,384,896,1792,896),
    "turnScreen":("2-01","l",lion_site.CAM,5120,2160,2120,832,528),
    "turnEdge":("2-07","d",octagon.AIR,4224,0,0,1216,864),
    "turnShop":("2-07","l",octagon.AIR,4224,2560,2560,1664,1664),
    "turnReturn":("2-02","l",twin.EYE,5184,602,2212,1832,841),
    **{"stone"+k.upper():("2-01",k,lion_site.CAM,640,0,0,640,640) for k in "flrb"},
    "underWest":("1-02","f",plaza.campus(plaza.YARD),2432,726,1016,1012,464),
    "scholarCourt":("1-02","f",plaza.campus(plaza.YARD),4864,1771,1654,1504,1073),
    "scholarGown":("1-02","f",plaza.campus(plaza.YARD),4864,2147,1759,740,913),
    "scholarBack":("2-07","b",octagon.AIR,8448,1952,7064,919,1044),
    "scholarRoof":("2-07","b",octagon.AIR,4224,256,3072,1792,1152),
    "underSouth":("1-02","f",plaza.campus(plaza.YARD),4864,1440,2112,624,448),
    "underNorth":("1-02","f",plaza.campus(plaza.YARD),4864,3072,2112,624,448),
    "octGrass":("2-07","r",octagon.AIR,2112,512,1792,1280,320),
    "octSE":("2-07","r",octagon.AIR,2112,163,1152,1744,960),
    "room109":("1-11","r",plaza.campus(plaza.AIR),2112,128,1071,1788,1041),
    "roomSouth":("1-15","r",plaza.campus(plaza.EYE),1280,0,328,1280,720),
    **{"oct"+k.upper():("1-24",k,octagon.EYE,640,0,0,640,640) for k in "frblud"},
    "yardS":("3-11","l",gables.COURTS,2176,650,1472,1526,704),
    "yardD":("3-11","d",gables.COURTS,2176,0,0,672,2176),
    "yardG":("3","l",gables.GYM,8448,4720,5720,2048,1168),
    "yardZ":("3-05","l",upper.WEST,8448,5440,6340,1440,992),
    "yardB":("3-11","b",gables.COURTS,2176,1516,1532,660,644),
    "woodS":("3-11","f",gables.COURTS,4352,990,2576,1312,936),
    "polyZ":("3-05","f",upper.WEST,8448,2640,5652,1408,1008),
    "polyG":("3","f",gables.GYM,8448,3664,4768,1648,608),
    "polyS":("3-11","f",gables.COURTS,8704,5296,4704,1824,560),
    "polyW":("3-12","f",gables.WINTER,8704,4160,4752,864,512),
    "netsZ":("3-05","f",upper.WEST,4224,0,2816,1536,768),
    "netsS":("3-11","f",gables.COURTS,4352,768,2304,2304,640),
    "fans":("3","f",gables.GYM,8448,5576,6816,1200,1120),
    "fronds":("3-03","f",fieldgarden.EYE,2560,1624,948,672,452),
    "forkend":("3","f",gables.GYM,8448,4864,4836,1238,948),
    "avenueend":("3-05","f",upper.WEST,8448,2960,6872,1024,644),
    "pressback":("3-11","r",gables.COURTS,8704,2512,5320,1472,596),
    "presswing":("3-12","f",gables.WINTER,8704,4336,5128,672,744),
    "pressroof":("3-05","d",upper.WEST,8448,2320,228,832,1256),
    "westscroll":("3-05","d",upper.WEST,4224,1056,0,576,2112),
    "westnorth":("3-05","f",upper.WEST,4224,1408,3504,583,720),
    "northwall":("3-05","f",upper.WEST,4224,1408,2792,1712,592),
    "towngate":("3-05","f",upper.WEST,8448,5816,6080,1536,1024),
    "rimgate":("3-12","f",gables.WINTER,8704,4904,4856,2176,768),
    "shield":("3-11","r",gables.COURTS,8704,1492,4556,1600,544),
    "eastwall":("3","r",gables.GYM,4224,136,2224,1088,596),
    "ovalwide":("3-05","d",upper.WEST,2112,464,0,1472,1200),
    "northbend":("3-05","f",upper.WEST,2112,776,1696,1008,416),
    "jump":("3-05","d",upper.WEST,4224,1176,932,668,1016),
    "trackside":("3-12","f",gables.WINTER,4352,1860,2520,768,616),
    "firststep":("3-05","d",upper.WEST,4224,1120,0,526,998),
    "halfcircle":("3-12","f",gables.WINTER,4352,2140,2500,1480,810),
    "cornerpit":("3-05","d",upper.WEST,4224,2920,60,888,832),
    "elbow":("3","d",gables.GYM,2112,1152,0,960,1280),
    "bend":("3","d",gables.GYM,2112,768,1280,1280,640),
    "risers":("3-05","d",upper.WEST,4224,1024,0,576,1728),
    **{"lane"+k:("3-03",k,court_eye(),640,0,0,640,640) for k in "lfrb"},
    **{"verge"+k:("3-03",k,fieldgarden.EYE,640,0,0,640,640) for k in "lfrb"},
    "islet":("3-05","d",upper.WEST,2112,0,0,768,896),
    "arch":("3","f",gables.GYM,2112,512,1280,1024,768),
    "oblique":("3-11","r",gables.COURTS,2176,0,1280,768,512),
    "marker":("3-05","d",upper.WEST,2112,0,0,768,512),
    "upperlip":("3-05","f",upper.WEST,2112,0,1546,858,566),
    "pitch":("3","r",gables.GYM,2112,0,1356,1002,604),
    "eastrow":("3-11","f",gables.COURTS,2176,0,1536,2176,640),
    "ninth":("3-01","l",lixing.EYE,2272,531,763,896,504),
    "west":("3-05","l",upper.WEST,4224,1184,3204,896,924),
    "south":("3-13","f",upper.AIR,4352,1360,2730,896,756),
    "eighth":("3","b",gables.GYM,2112,0,1280,896,504),
    "sheds8":("3","b",gables.GYM,4224,0,3072,1792,768),
    "sheds11":("3-11","b",gables.COURTS,4352,1536,3072,2304,1024),
    "eleventh":("3-11","b",gables.COURTS,2176,776,1360,1120,688),
    "bank":("3-01","r",lixing.EYE,1488,352,424,1136,639),
    "below":("3","d",gables.GYM,2112,440,1452,1232,660),
    "row":("3-05","l",upper.WEST,2112,740,1510,896,588),
    "basket":("3-11","b",gables.COURTS,2176,392,1713,1308,463),
    "paint":("3-11","d",gables.COURTS,1152,192,0,960,1152),
    "high":("3-11","f",gables.COURTS,2176,634,1189,1104,987),
    "net":("3","l",gables.GYM,4224,1328,3242,922,982),
    "runs":("3-11","r",gables.COURTS,4352,2672,3067,1232,995),
    "square":("3","d",gables.GYM,2112,472,463,992,1080),
    "hinge":("3","d",gables.GYM,2112,0,855,768,592),
}


def run(cpu,source,out,keys,samples,threads,single=False,strata=False):
    if len(keys)!=len(set(keys)):raise ValueError("Duplicate sensor windows")
    out.mkdir(parents=True,exist_ok=False)
    selected=[]
    frames=[]
    for name in keys:
        tag,letter,cam,side,x,y,w,h=WINDOWS[name]
        if letter=="photo1280":
            if side%16 or len(cam)!=7:raise ValueError("Expected a 16:9 calibrated sensor")
            pose,roll=photo_pose(tag,cam,width=1280)
        elif letter=="plaza_d":
            from section import plaza_views
            pose,roll=plaza_views(tag,cam,("dd",))[0]
        else:
            pose,roll=east_views(tag,cam,[letter*2],None)[0]
        selected.append(((name,*pose[1:]),roll))
        frames.append(dict(name=name,face=pose[0],side=side,window=[x,y,w,h],
                           camera=list(cam),roll=roll))
        if letter=="photo1280":frames[-1]["sensor_height"]=side*9//16
    rig=out/"rig.pkv"
    write_cases(source,rig,*zip(*selected),compact=True)
    def save(frame,data):
        w,h=frame["window"][2:]
        if len(data)!=w*h*3:raise ValueError("Incorrect frame length")
        frame["raw_sha256"]=sha256(data).hexdigest()
        picture=Image.frombytes("RGB",(w,h),data)
        picture.save(out/(frame["name"]+".jpg"),quality=94,subsampling=0)
    if single:
        for i,frame in enumerate(frames):
            side=frame["side"]
            x,y,w,h=frame["window"]
            args=[cpu,source,w,h,samples,threads,i,i+1,24,"--rig",rig,
                  "--window",side,frame.get("sensor_height",side),x,y]
            if strata:args.append("--strata")
            save(frame,subprocess.run(list(map(str,args)),check=True,stdout=subprocess.PIPE).stdout)
    else:
        args=[cpu,"--details",source,rig,samples,threads]
        if strata:args.append("--strata")
        # Send a bounded list of jobs, close stdin, and stream one image
        # at a time. A frame is never written to the build as raw RGB.
        with subprocess.Popen(list(map(str,args)),stdin=subprocess.PIPE,stdout=subprocess.PIPE) as job:
            try:
                for frame in frames:
                    side=frame["side"]
                    x,y,w,h=frame["window"]
                    rows=frame.get("sensor_height",side)
                    job.stdin.write(f"{w} {h} {side} {rows} {x} {y}\n".encode("ascii"))
                job.stdin.close()
                for frame in frames:
                    w,h=frame["window"][2:]
                    save(frame,job.stdout.read(w*h*3))
                if job.stdout.read(1):raise ValueError("Trailing renderer output")
                if job.wait():raise subprocess.CalledProcessError(job.returncode,args)
            except BaseException:
                if job.poll() is None:job.terminate()
                raise
    with (out/"views.json").open("x") as f:
        json.dump(dict(rig_sha256=sha256(rig.read_bytes()).hexdigest(),samples=samples,
                       frames=frames,stratified=strata or samples>4),f,indent=1)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("cpu",type=Path)
    ap.add_argument("source",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("views",nargs="+",choices=WINDOWS)
    ap.add_argument("--samples",type=int,choices=(1,2,3,4,8,16),default=2)
    ap.add_argument("--threads",type=int,default=2)
    ap.add_argument("--single",action="store_true",help="Render each crop with a separate process")
    ap.add_argument("--strata",action="store_true",help="Balance the subpixel samples, as in render.py")
    opt=ap.parse_args()
    run(opt.cpu,opt.source,opt.out,opt.views,opt.samples,opt.threads,opt.single,opt.strata)

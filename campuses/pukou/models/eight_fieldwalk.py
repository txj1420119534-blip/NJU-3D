"""Worn grass, sloping gravel loop and wire beside Dormitory 8."""
from math import atan2,hypot
from random import Random

import numpy as np
import shapely as sh

import bays as b
import eight_lane as a
import eight_field as f
import student_paths as e
from bay_room import base
from bay_walk import paving
from entry_walk import grade
from ribbons import lane,cover,ground
from eight_street import KEY
from eight_wood import KEY as PLANTS,plot


def loop(c,s):
    lines,shape,area=f.plans()
    roads=e.patches()[0]
    for k,line in enumerate(lines):
        lane(s,["思源南 · 西径","北坡小环","八舍 · 东径"][k],line,f.WIDTH)
    from eight_walk import long_sections
    # Retain the same break in the crossfall as the upper edge of lane 8.
    xy,tri=long_sections(s,shape.segmentize(.654),[-327.002])
    z=ground(s,xy)
    north=sh.distance(sh.points(xy),roads)<.00005
    d=sh.distance(sh.points(xy),a.outline())
    south=d<.00005
    h=z+e.LEVEL+np.maximum(0.,.091-d*.034)
    for j in np.flatnonzero(south):
        x,y=xy[j]
        h[j]=base(s,x,y-.00028)
    h=grade(xy,tri,z,h,north|south,.094)
    xyz=np.c_[xy,h]
    paving(c,s,"ring8",xyz,tri,z,north|south,"aggregate")


def posts(c,s):
    p=c.part(KEY,"second")
    k=c.part(KEY,"mesh",1)
    for j,(x,y) in enumerate(f.GREEN):
        z=s.z(x,y)
        p.cyl(x,y,z-.283,.125,.32,"stone",8)
        p.cyl(x,y,z,.043,1.342,"rig_green",8)
        p.tube((x,y,z+1.295),(x-.071,y-.328,z+1.721),.032,"rig_green",6)
        k.box(x,y,z+1.304,.146,.123,.03,"slate")
        c.obstacle(KEY,x,y,.129,.126,z-.271,2.017)
        s.free(x,y,.747,.774)
        if not j:continue
        u,v=f.GREEN[j-1]
        h=s.z(u,v)
        def point(t,r):
            return (x+t*(u-x),y+t*(v-y),z+t*(h-z)+r)
        for i in range(10):
            t=.132+.13*i
            k.tube(point(0.,t),point(1.,t),.007 if i in (0,9) else .004,"rig_green",4)
        for t in np.linspace(.021,.979,33):
            k.tube(point(t,.129),point(t,1.311),.004,"rig_green",4)
        for i in (1,2):
            off=np.array([-.033*i,-.159*i,.207*i])
            k.tube(point(0.,1.294)+off,point(1.,1.294)+off,.009,"rig_dark",5)
        c.obstacle(KEY,.5*(x+u),.5*(y+v),hypot(u-x,v-y),.091,min(z,h)-.095,
                   abs(z-h)+1.717,atan2(v-y,u-x))


def life(c,s):
    # White/soil patches in X. Broken bands by the fence are not a
    # declared athletics track. Leave the route around the ring open.
    surface=c.part(KEY,"soil",1)
    noise=Random(389932)
    for i in range(4):
        row=[]
        for x in np.linspace(-376.287+i*.331,-367.224+i*.125,34):
            y=74.953+i*.763-.041*(x+375)+noise.uniform(-.021,.021)
            row.append((x,y))
        mark=sh.LineString(row).buffer(noise.uniform(.054,.132))
        mark=mark.difference(f.plans()[1].buffer(.117))
        cover(s,surface,mark,"base" if i!=2 else "turf_straw",.013,False)
    for x,y,width,depth in [(-341.118,66.928,1.279,.921),(-361.346,74.645,1.664,.509)]:
        soil=sh.Polygon([(x+width*np.cos(v)*noise.uniform(.62,1.),
                          y+depth*np.sin(v)*noise.uniform(.78,1.)) for v in np.linspace(0.,6.037,19)])
        cover(s,surface,soil,"turf_dust",.012,False)
    trees=[("tree1",-377.346,68.989,1.413),("plant2",-378.612,72.686,1.072),
           ("mound2",-371.682,69.103,.704),("bush1",-369.373,72.805,.621),
           ("plant3",-365.782,77.194,.628),("tree0",-356.829,83.461,.918),
           ("bush2",-354.631,81.713,.967),("plant1",-356.731,80.478,.691)]
    for tag,x,y,k in trees:
        p=c.parts[PLANTS+"_"+tag][0]
        plot(c,s,p,x,y,s.z(x,y),noise.uniform(-.284,.452),k,.214*k)


def build(c,s):
    loop(c,s)
    posts(c,s)
    life(c,s)
    def camera(tag,title,x,y,u,v,k=1.653,t=1.647):
        c.camera("BankEight"+tag,"八舍 · "+title,
                 (x,y,base(s,x,y)+k),(u,v,s.z(u,v)+t),23.)
    camera("Circle","从树下望宿舍",-360.798,85.847,-354.247,70.413)
    camera("Mouth","坡脚回头",-327.194,66.067,-336.182,76.410)
    camera("Upper","草径与西侧坡顶",-369.296,84.048,-360.486,79.588)
    camera("Fence","两排短网",-364.113,76.273,-361.615,65.117)
    camera("Fork","环路与力行馆",-344.778,91.021,-356.448,81.675,31.117,1.051)

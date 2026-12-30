"""West shops on Yuying Road, bicycle bays and two bollard groups.

Reread the two street stations separately. The western set of stones
had different arrangements in the aerial and street photographs.
"""
import argparse
from pathlib import Path
import sys
from math import sin,cos,radians
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import project,backproject,camera_matrix
from frame import dump
from yuhui_fit import fit,Observation,station
from backcourt_fit import crop,A
import orchard as o
import orchard_fit as of
import century as c
import twin as t

XR=crop(t.EYE,"right",5184,0,2048,.32)
CF=crop(o.GARDEN,"front",8448,2048,6144,.54)
CL=crop(c.COMMERCIAL,"left",8448,4096,6144,.52)
F=crop(o.GARDEN,"front",8448,2560,5632,.43)
L=crop(c.COMMERCIAL,"left",8448,0,6144,.34)
W=crop(of.HILL,"left",8704,0,6656,.49)


def pix(cam,xyz):
    return project(camera_matrix(*cam),xyz)


def junction(cam):
    return crop(cam,"left",5120,1024,1536,.35)


DOWN=[(884.,191.),(892.,164.),(896.,146.),(909.,141.),(918.,95.)]
RIGHT=[(509.,230.),(605.,225.),(662.,221.),(706.,221.),(814.,216.)]
E0=np.r_[4.87,.007,.256,.076,backproject(*A,DOWN,2,5.206)[:,:2].ravel()]
SE=np.r_[.862,.101,.117,.162,np.ones(10)*1.519]


def east(v):
    a=Observation()
    z,s,r,foot=v[:4]
    xy=v[4:].reshape(5,2)
    dots=np.c_[xy,z+s*(xy[:,1]+121.7)+r+foot]
    a.add("2-08",pix(A,dots)-DOWN,2.01)
    a.add("2-02",pix(XR,dots)-RIGHT,1.56)
    a.add("radii",pix(XR,dots)[:,1]-pix(XR,dots+[0.,0.,r])[:,1]-[17.,15.,14.6,14.,13.7],1.)
    a.add("feet",pix(XR,dots-[0.,0.,r+foot])[:,1]-[252.,247.,241.,242.,231.],2.19,True)
    a.add("prior",[(z-4.832)/.262,(r-.251)/.026,(foot-.087)/.034,s/.035],1.)
    return a


W0=np.r_[6.867,.268,.094,-381.062,-129.09,-.413,2.611,1.592]
SW=np.r_[1.71,.119,.083,2.661,2.74,.582,1.585,1.057]


def west(v):
    a=Observation()
    z,r,t,x,y,s,north,south=v
    b=np.array([(x+s*d,y+d,z+r+t) for d in (-south,0.,north)])
    a.add("2",pix(CF,b)-[(885,498),(885,481),(877,445)],4.87)
    a.add("2-08",pix(CL,b)-[(519,348),(566,343),(634,333)],5.31)
    a.add("feet",pix(CF,b-[0,0,r+t])[:,1]-[505,489,455],4.79,True)
    a.add("prior",(v-W0)/SW*2.89,1.)
    return a


# Aerial tie. 2-08 left and 2 front directly see the low pink awning.
# Register the adjacent higher blue barrel from 2-08 and 2-17.
ROOF=("x y angle length depth top pink_length pink_width pink "
      "barrel_x barrel_y barrel_w barrel_d barrel_h "
      "stall_x stall_y stall_w stall_d stall_h").split()
P0=np.r_[-375.,-135.927,2.89,19.77,5.939,11.13,15.81,4.896,11.706,
         -345.595,-153.734,3.87,7.214,12.92,-342.705,-128.5,3.784,14.594,10.061]
SP=np.r_[2.1,1.72,3.4,1.248,.917,.82,1.427,.94,.89,
         1.7,1.375,.877,1.417,.718,1.353,1.77,.826,1.112,.782]


def landmarks(v):
    x,y,a,w,d,z,span,depth,top,u,r,b,l,h,xx,yy,rr,ll,hh=v
    c,s=cos(radians(a)),sin(radians(a))
    def end(i,j,k):return x+c*i+s*j,y+s*i-c*j,k
    part=[end(0,0,z),end(w,0,z),end(w,d,z),end(span,d,z),
          end(0,d-.908,top),end(span,d-.908,top),end(span,d-.908+depth,top),
          end(0,d-.908+depth,top)]
    barrel=[(u+sx*b*.5,r+sy*l*.5,h) for sx,sy in [(1,-1),(-1,-1),(-1,1),(1,1)]]
    stall=[(xx,yy,hh),(xx+rr,yy,hh),(xx+rr,yy-ll,hh),
           (xx-1.581,yy-ll,hh),(xx-1.581,yy-2.329,hh)]
    return np.array(part+barrel+stall)


def roofs(v):
    a=Observation()
    q=landmarks(v)
    def pts(name,cam,ids,readings,sigma,held=False):
        a.add(name,pix(cam,q[ids])-readings,sigma,held)
    pts("north.2",F,[0,1,2,3],[(554,634),(976,687),(975,776),(883,762)],6.468)
    pts("north.2-08",L,[0,1,2,3],[(1611,194),(1572,532),(1386,505),(1403,421)],6.194)
    pts("north.2-17",W,[1,0],[(434,728),(375,984)],14.82,True)
    pts("pink.2",F,[4,5,6,7],[(524,708),(886,731),(884,824),(511,769)],9.681)
    pts("pink.2-08",L,[4,5,6,7],[(1502,180),(1451,427),(1311,369),(1399,161)],8.491)
    pts("blue.2-08",L,[8,9,10,11],[(752,639),(834,535),(1034,584),(966,692)],6.091)
    pts("blue.2-17",W,[8,10,11],[(871,477),(751,541),(759,504)],5.471)
    pts("blue.hold",W,[9],[(858,512)],7.273,True)
    pts("shop.2-08",A,[12,13,14,15,16],[(129,72),(198,89),(135,361),(38,338),(87,111)],5.3)
    pts("shop.2",F,[12,13,16],[(1274,657),(1352,673),(1240,686)],8.4)
    a.add("shop.corner",pix(F,[q[12]-[0,2.329,0]])-[(1276,684)],9.,True)
    pts("shop.2-17",W,[12,13,14,15],[(391,635),(404,595),(645,523),(621,579)],12.8,True)
    a.add("prior",(v-P0)/SP,1.)
    return a


J0=np.r_[-390.6,130.76,8.496,147.251,.41,-1.032,-381.21,-129.2,-.532,2.999,-.081,5.599,9.839,14.041,.749,.395,0.]
SJ=np.r_[2.664,1.904,.188,3.498,1.018,1.689,1.191,1.389,.296,1.13,1.622,.826,.864,.689,.184,.392,.022]
STONES=[(439,508),(500,498),(556,494),(619,486),(1400,505)]


def group(d):
    _,_,z,az,elev,b1,x,y,a,u,f,low,roof,upper,step,xshift,zs=d
    p=np.r_[np.r_[1.5,.5,-.5,-1.5]*step+u,f-3.711]
    return np.c_[x+p*a+np.r_[-1.5,-.5,.5,1.5,0.]*xshift,y+p,7.264+p*zs]


def street(d):
    cam=junction(d[:6])
    a=Observation()
    p=group(d)
    a.add("stones",pix(cam,p)-STONES,9.779)
    a.add("bases",pix(cam,p-[0,0,.36])[:,1]-[554,536,532,518,540],5.991,True)
    a.add("radii",pix(cam,p)[:,1]-pix(cam,p+[0.,0.,.267])[:,1]-[31.,27.,25.,22.,25.],3.051)
    high=[(-329.631,q,d[13]) for q in (-128.26,-131.73,-134.21,-138.83)]
    a.add("upper",pix(cam,high)-[(1105,282),(1179,282),(1240,281),(1331,282)],10.)
    fac=[(-342.22,-128.687,d[12]),(-342.22,-128.687,d[11])]
    a.add("annex",pix(cam,fac)-[(1097,318),(1097,453)],8.7)
    a.add("far",pix(cam,[(-303.057,-124.26,5.215),(-302.451,-118.55,5.19)])-
          [(997,421),(954,425)],17.,True)
    a.add("angle",(d[8]+.46)/.063,1.)
    a.add("prior",(d-J0)/SJ,1.)
    a.add("eye",d[2]-6.93-1.589,.084)
    return a


def solve():
    names="z rate radius foot".split()+[a+str(i) for i in range(5) for a in "xy"]
    e,r1=fit(east,names,E0,E0-SE,E0+SE)
    w,r2=fit(west,"z radius foot x y slope north south".split(),W0,W0-SW,W0+SW)
    q,r3=fit(roofs,ROOF,P0,P0-SP*3.5,P0+SP*3.5)
    n=station("junction")+"line_x line_y slope top bottom apron awning upper north_step north_dx z_rate".split()
    d,r4=fit(street,n,J0,J0-3*SJ,J0+3*SJ)
    r3["xyz"]=landmarks(q).round(5).tolist()
    r4["xyz"]=group(d).round(5).tolist()
    return dict(east=r1,west=r2,roofs=r3,street=r4)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    result=solve()
    dump(parser.parse_args().out,result)
    for key,d in result.items():print(key,d["values"])

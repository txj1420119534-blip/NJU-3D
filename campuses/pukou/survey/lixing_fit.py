"""Recover the forecourt eye and Lixing Hall from three panoramas.

VR 3-01 looks toward the front from the first landing. Blocks 9, 10
and 8 to its left and right tie the view to the slope network. VR 3
and 3-12 give opposing oblique views. Reserve the north elevation
on 3-11 for checking. Masks, glass reflections and car tops excluded.
"""
from pathlib import Path
from math import radians,cos,sin
import sys
import argparse

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from backcourt_fit import crop
from platform_fit import project,camera_matrix
from frame import dump
import gables as g

# Crop origin in the source face, then the retained scale. A and S
# adjoin in the same face, without any change of pitch or field.
A=crop(g.WINTER,"front",8704,1620,5566,1.)
S=crop(g.WINTER,"front",8704,1092,6340,1.)
G=crop(g.GYM,"back",4224,1736,3034,.81)
Y=crop(g.GYM,"floor",2112,0,0,.44)
N=crop(g.COURTS,"back",4352,0,2277,.62)
FRAME=(2560,0,0,.38)
FRONT=(5120,0,1536,.37)
LEFT=(5120,0,512,.32)

# Left edge and southern datum at the south-west outside corner. The
# porch occupies two of the original half bays between each support.
START=np.array([-411.6,-56.6,5.07,.84,.05,.0,
    -422.34,68.63,-.45,6.196,.662,9.382,14.804,15.162,
    24.4,40.16,30.56,32.39,21.986,24.655,18.228,
    10.04,12.44,10.06,8.128,14.55,.68])
SIGMA=np.array([3.,3.,1.61,3.,.569,.486,
    1.79,1.49,.83,.252,.122,.73,.96,.95,
    1.31,1.48,1.38,1.828,1.31,1.394,1.1,
    1.626,1.854,.63,.638,1.12,.19])


def place(v,x,y,z):
    a=radians(v[8])
    return v[6]+x*cos(a)-y*sin(a),v[7]+x*sin(a)+y*cos(a),z


def outlines(v):
    ww,dep,width,returning,step,high,top=v[14:21]
    low=v[12]
    return [place(v,x,y,z) for x,y,z in (
        (0.,0.,low),(0.,dep,low),(ww,dep,low),(width,returning,low),
        (step,0.,top),(width,0.,top),(width,high,top),(step,high,top))]


def rooflights(v):
    """Five by four pyramids, arranged on the perimeter alone."""
    x,y,w,h,z,r=v[21:27]
    corners=[place(v,x+u*w,y+q*h,z) for u,q in ((1.,0.),(0.,0.),(0.,1.),(1.,1.))]
    tips=[place(v,x+(i+.5)*w/5.,y+(j+.5)*h/4.,z+r)
          for j in range(4) for i in reversed(range(5)) if j in (0,3) or i in (0,4)]
    return corners,tips


def residuals(v):
    c=v[:6]
    m={k:camera_matrix(*rig) for k,rig in {
        "A":A,"G":G,"Y":Y,"N":N,
        "F":crop(c,"front",*FRAME),"L":crop(c,"left",*FRAME),
        "R":crop(c,"right",*FRAME),"D":crop(c,"front",*FRONT)}.items()}
    data=[]
    def point(key,station,xyz,u,w,sd=2.,test=False):
        xy=project(m[station],xyz)
        for j,a in enumerate((u,w)):
            if a is not None:data.append((key,station,j,xy[j]-a,sd,test))
    # Gables, end walls, the blue sign and one higher stair tower.
    i=10
    end=g.ENDS[-1]
    point("east","L",g.place(i,1,g.WIDTH,0.,0.),691,25)
    point("ridge","L",g.place(i,1,g.WIDTH,g.RUN,g.RISE),785,None)
    point("rear","L",g.place(i,1,end,g.HIGH_Y[0],0.),836,None,4.)
    point("rear","L",g.place(i,1,end,g.EAVE_Y[0],0.),918,None,6.)
    point("blue","L",g.place(i,1,end+.046,5.055,4.074-g.height(i)),820,361,4.,True)
    i=9
    point("rear","L",g.place(i,1,end,g.HIGH_Y[0],0.),61,None)
    point("rear","L",g.place(i,1,end,g.EAVE_Y[0],0.),143,None)
    point("core","L",g.place(i,1,g.ENDS[3],g.EAVE_Y[1],g.EAVE_Z[1]),256,111,3.)
    i=8
    point("west","R",g.place(i,0,0.,0.,0.),668,213)
    point("ridge","R",g.place(i,0,0.,g.RUN,g.RISE),609,192)
    point("rear","R",g.place(i,0,g.ENDS[0],g.HIGH_Y[0],g.HIGH_Z[0]),597,185,3.)
    point("rear","R",g.place(i,0,g.ENDS[0],g.EAVE_Y[0],g.EAVE_Z[0]),549,203,4.,True)
    point("tower","R",g.place(i,0,g.ENDS[2],g.HIGH_Y[1],g.HIGH_Z[1]+g.TOWER),579,178)
    point("tower","R",g.place(i,0,g.ENDS[2],g.EAVE_Y[1],g.EAVE_Z[1]+g.TOWER),517,199)
    # Near and opposite corners. The roof on the east is higher
    # in both views. Its north face steps down to the main terrace.
    outline=outlines(v)
    for j,pt in enumerate([(128,511),(921,160),(1395,214),(1431,293),
                           (651,489),(856,515),(1316,271),(1128,255)]):
        point("outline","A",outline[j],*pt,5.8 if j in (1,2) else 4.2)
    for j,pt in enumerate([(981,166),(445,79),(239,81),(171,506),(476,509)]):
        point("outline","G",outline[[0,4,5,6,7][j]],*pt,4.5)
    point("check","N",outline[1],867,387,3.,True)
    point("check","N",outline[2],429,366,3.,True)
    # The tiled coping at the north is also visible in the nadir.
    point("coping","Y",place(v,14.,v[15],v[12]),None,838,4.,True)
    bay,pier,clear,high,sign=v[9:14]
    for x,u,y,a,b in [
        (0.,98,45,127,667),(bay,581,52,265,692),(bay+pier,631,52,295,698),
        (2*bay,1061,54,403,715),(2*bay+pier,1113,54,437,719),
        (3*bay,1535,54,547,738),(3*bay+pier,1589,54,573,743)]:
        pt=place(v,x,0.,clear)
        point("pier","D",pt,u,y,3.7)
        point("pier","A",pt,a,b,7.,True)
    for x,z,u,w in [(0.,high,49,100),(bay,sign,298,85),(2*bay+pier,sign,572,86),
                    (3*bay,high,791,105),(3*bay+pier,high,816,105)]:
        point("crest","F",place(v,x,0.,z),u,w,2.3)
    point("crest","A",place(v,bay,0.,sign),266,521,5.)
    point("crest","A",place(v,2*bay+pier,0.,sign),424,542,5.)
    corners,tips=rooflights(v)
    for p,obs in zip(corners,[(512,357),(805,360),(869,537),(532,531)]):
        point("skylight","G",p,*obs,3.82)
    for j,p in enumerate([(543,348),(602,350),(661,351),(721,352),(782,354),
                          (549,387),(797,391),(556,429),(811,434),
                          (561,475),(628,476),(695,478),(762,479),(829,480)]):
        point("apex","G",tips[j],*p,2.23,j in (2,6,7,11))
    # Part of the south-east rim is hidden behind the tall wing.
    for j,p in [(4,(679,393)),(3,(726,402)),(6,(717,375)),(8,(755,356)),(13,(795,339))]:
        point("apex","A",tips[j],*p,4.3)
    return data


def model():
    def f(x):
        data=[r/s for k,eye,j,r,s,test in residuals(x) if not test]
        return np.r_[data,(x-START)/SIGMA]
    res=least_squares(f,START,loss="soft_l1",f_scale=1.7)
    if not res.success:raise ValueError(res.message)
    return res.x

# Read nosings in the 5120 px source. F1 is the western end of the
# main flight, F2 the eastern end of the smaller flight. Both front
# flights face south. In F1, heights are read through x = 820.
F1=[(254,602),(256,579),(286,548),(316,518),(348,493),
    (375,469),(398,446),(421,425),(442,405),(460,386)]
F2=[(840,355),(837,332),(781,308),(750,285),(702,260),
    (651,239),(604,214),(552,191),(502,168),(452,146)]
# West photograph of the shared arris. Three more steps lead west
# after the south and west flights meet in a mitred corner.
EDGE=[(711,767),(682,782),(643,801),(611,820),(571,839),(527,863),
      (483,888),(432,915),(376,944),(320,975)]
WEST=[(761,750),(761,734),(760,723)]
# Back of the landing, on the east side of the ridged incline.
RAMP=[(452,91),(412,104),(372,117),(332,134),(296,154),(249,182),(191,219)]
STAIRS=np.array([3.744,6.13,12.34,-5.744,.338,.156,24.02,-5.628,.334,.163,
                 .1,.308,.156,5.285,-.17,-13.427,.359,.332,.163,-12.784,.148,12.44])
SCALE=np.array([.185,.32,.32,.496,.038,.014,.52,.338,.046,.014,
                 .228,.033,.013,.144,.63,.213,.043,.035,.021,.18,.018,.373])


def steps(w):
    base,left,right,y,d,h,east,edge,t,r=w[:10]
    a,b,c,upper,x0,y0,xstep,ystep,rise,north,last,limit=w[10:]
    west=[(x0-(i+1)*xstep,north,base+(i+1)*last) for i in range(3)]
    south=[(x0+i*xstep,y0-i*ystep,base-i*rise) for i in range(10)]
    def flight(x,y,dz,go):
        return [(x,y+max(0,i-1)*go,base+i*dz) for i in range(10)]
    return dict(main=flight(left,y,h,d),small=flight(east,edge,r,t),
                upper=[(left+.61,a+j*b,upper+(j+1)*c) for j in range(3)],
                west=west,south=south,ramp=[(limit,y,h) for x,y,h in reversed(south)])


def crossings(w,v):
    mats={k:camera_matrix(*pose) for k,pose in {
        "main":crop(v[:6],"front",*FRONT),"small":crop(v[:6],"right",2560,86,1179,1.48),
        "west":crop(v[:6],"left",*LEFT),"ramp":crop(v[:6],"back",2560,0,1999,.58),"S":S}.items()}
    mats["upper"]=mats["main"]
    mats["south"]=mats["west"]
    data=[]
    def compare(label,key,coords,uv,sx,sy,hold=()):
        xy=project(mats[key],[place(v,*pt) for pt in coords])
        for i,p in enumerate(uv):
            for j,sd in enumerate((sx,sy)):
                if sd and p[j] is not None:
                    data.append((label,key,j,xy[i,j]-p[j],sd,i in hold))
    q=steps(w)
    compare("outer","main",q["main"],F1,4.8,1.45,(3,7))
    compare("second","small",q["small"],F2,6.,1.92,(2,6))
    compare("wall","main",[(w[2],y,z) for _,y,z in q["main"]],
        [(1192,605),(1186,580),(1174,549),(1167,520),(1157,493),
                       (1146,469),(1135,447),(1128,426),(1124,406),(1113,388)],7.,2.6,(4,8))
    compare("threshold","upper",q["upper"],[(626,360),(633,347),(642,336)],5.,1.67)
    compare("threshold","upper",[(v[9],0.,w[13])],[(580,374)],None,1.4)
    compare("arris","south",q["south"],EDGE,4.,1.84,(4,7))
    compare("end","west",q["west"],WEST,4.,2.14)
    compare("incline","ramp",q["ramp"][:7],RAMP,9.,4.12,(2,4))
    # Foreshortened winter view. Keep it independent of the pedestrian
    # stair solution. Report its own units and the original frame width.
    first=q["main"]
    compare("winter","S",[first[0],(w[2],*first[0][1:]),first[-1],
            (w[2],*first[-1][1:]),q["south"][0],q["south"][-1]],
            [(639,148),(769,168),(702,84),(837,106),(340,236),(312,332)],1.,1.,range(6))
    return data


def foot(v):
    def f(x):
        items=[r/s for k,key,j,r,s,test in crossings(x,v) if not test]
        return np.r_[items,(x-STAIRS)/SCALE]
    result=least_squares(f,STAIRS,loss="soft_l1",f_scale=1.75,
                         bounds=(STAIRS-2.41*SCALE,STAIRS+2.41*SCALE))
    if not result.success:raise ValueError(result.message)
    return result.x

def metrics(rows):
    def summary(values):
        a=np.asarray(values,float)
        return dict(n=len(a),rms=float(np.sqrt(np.mean(a*a))),maximum=float(np.max(np.abs(a))))
    def entry(data):
        return {name:summary([r for key,station,j,r,sd,test in data if test==skip])
                for skip,name in [(False,"fit"),(True,"check")] if any(q[-1]==skip for q in data)}
    frames={name:entry([row for row in rows if row[1]==name]) for name in sorted(set(r[1] for r in rows))}
    return dict(resized=entry([row for row in rows if row[1]!="S"]),frames=frames)


def verify():
    import lixing as site
    v=model()
    w=foot(v)
    if min(*v[9:],w[4],w[8],w[16])<=0:raise ValueError("Reversed extent")
    np.testing.assert_allclose(v,site.EYE+site.BUILDING,atol=.0002,rtol=0.)
    np.testing.assert_allclose(w,site.STAIRS,atol=.0002,rtol=0.)
    station=metrics(residuals(v))
    terrace=metrics(crossings(w,v))
    if (station["resized"]["fit"]["rms"]>3. or station["resized"]["check"]["rms"]>5.
            or terrace["resized"]["fit"]["rms"]>5. or terrace["resized"]["check"]["rms"]>7.
            or terrace["frames"]["S"]["check"]["maximum"]>45.):
        raise ValueError("Review image residuals")
    return dict(eye=v[:6].tolist(),hall=v[6:].tolist(),stairs=w.tolist(),
                station=station,terrace=terrace)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    result=verify()
    dump(ap.parse_args().out,result)
    for k in ("station","terrace"):print(k,result[k]["resized"])
    print("Winter comparison",result["terrace"]["frames"]["S"])
